"""Exam pool: reserve existing items for a goal's held-out practice exam.

A goal's exam is a *held-out* test — items the learner has never practiced, set
aside so ordinary practice cannot contaminate them before the exam measures
whether the mastery model's projections were true. This module reserves those
items (``reserve_exam_pool``), quarantines them from the scheduler
(``reserved_item_ids`` — the scheduler skips them), and releases them back into
practice once the exam is finished (``release_exam_pool``).

Selection blueprint (``reserve_exam_pool``), all deterministic given DB state:

  * **Scope coverage** — cover the goal's scope facets (``resolve_goal_scope``).
    Greedy: each pick maximizes newly covered scope facets.
  * **Never attempted** — only items with zero recorded attempts are reservable
    (a practiced item is not held-out).
  * **At most one unreleased pool** — an item already reserved for another goal
    is not reservable (enforced by a partial unique index too).
  * **Novel surface groups** — ties prefer a ``surface_group_id`` distinct from
    the items the learner has already practiced, so the exam is genuinely
    transfer, not a restatement of drilled surfaces.
  * **Below the exam strata retirement's tag only: stratified across the
    difficulty label** — ties then prefer a label stratum not yet represented in
    the reservation. At the tag the label is not read: ties go to a surface group
    not yet used in the reservation, then the item id, and the row records no
    stratum (``algorithm_versions.exam_strata_retired``).

``uncovered_facets`` reports scope facets that no reservable item can test — a
content gap to surface to the learner (they cannot be examined on it yet).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from learnloop.algorithm_versions import exam_strata_retired
from learnloop.clock import Clock, SystemClock, utc_now_iso
from learnloop.content.sources.exam_material import exposed_items
from learnloop.db.repositories import Repository
from learnloop.ids import new_ulid
from learnloop.goals.goal_projection import resolve_goal_scope
from learnloop.substrate.canonical_projection import surface_group_id
from learnloop.substrate.instrument_serving import unservable_reason
from learnloop.vault.models import Goal, LoadedVault, PracticeItem

# The predecessor's strata over the difficulty label (item.difficulty, 0..1), below the exam strata retirement only.
_DIFFICULTY_STRATA = ("low", "mid", "high", "unknown")


def _difficulty_stratum(item: PracticeItem) -> str:
    difficulty = item.difficulty
    if difficulty is None:
        return "unknown"
    if difficulty < 0.34:
        return "low"
    if difficulty < 0.67:
        return "mid"
    return "high"


@dataclass(frozen=True)
class _Candidate:
    item_id: str
    facets: frozenset[str]      # canonical scope facets this item can test
    stratum: str | None         # the label stratum below the retirement; None at its tag
    #: The item's independent-evidence group (``surface_group_id``), NOT its raw
    #: authored ``surface_family``. Named for continuity; augmentation §8 makes
    #: the group the one primitive, and dedup/novelty below both key on it, so a
    #: near-clone sharing a stimulus or solution template can neither read as
    #: novel nor be selected twice in one sitting.
    surface_family: str | None
    novel_surface: bool         # surface group unseen among practiced items
    # (facet, capability) blueprint components this item can testify to. An exam
    # that covers every scope facet at ONE capability still cannot demonstrate an
    # LO whose readiness conjoins several capabilities, so coverage is tracked
    # over components rather than bare facets.
    components: frozenset[tuple[str, str]] = frozenset()


#: Practice items that must remain unreserved for a reservation to be worth
#: making. Holding out an exam from a pool that barely covers it leaves the
#: learner with a measurement and nothing to prepare on — the failure the goal
#: wizard's "starter practice" checkbox existed to paper over.
PRACTICE_FLOOR = 5


@dataclass(frozen=True)
class ExamPoolReport:
    goal_id: str
    reserved_item_ids: list[str]
    covered_facets: list[str]
    uncovered_facets: list[str]
    requested_item_count: int
    strata: dict[str, int]
    already_reserved: bool
    #: True when reservation was declined because the pool is too thin to hold
    #: an exam out of. Not an error and not terminal: every call site is
    #: idempotent, so the pool forms by itself once material accrues.
    deferred: bool = False
    deferred_reason: str | None = None
    candidate_count: int = 0
    #: Reserved items withdrawn because the learner has seen them since
    #: (``[{"practice_item_id", "reasons"}]``; :func:`withdraw_exposed_reservations`).
    withdrawn: list[dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "goal_id": self.goal_id,
            "reserved_item_ids": list(self.reserved_item_ids),
            "covered_facets": list(self.covered_facets),
            "uncovered_facets": list(self.uncovered_facets),
            "requested_item_count": self.requested_item_count,
            "strata": dict(self.strata),
            "already_reserved": self.already_reserved,
            "deferred": self.deferred,
            "deferred_reason": self.deferred_reason,
            "candidate_count": self.candidate_count,
            "withdrawn": [dict(entry) for entry in self.withdrawn],
            "withdrawn_note": withdrawn_note(self.withdrawn),
        }


def reserved_item_ids(repository: Repository) -> set[str]:
    """All practice item ids currently reserved (unreleased) across all goals.

    The scheduler calls this once per build to skip reserved items so a held-out
    exam pool cannot leak into ordinary practice.
    """

    return repository.reserved_exam_pool_item_ids()


def release_exam_pool(repository: Repository, goal_id: str, *, clock: Clock | None = None) -> list[str]:
    """Release every unreleased reservation for ``goal_id``.

    Returns the freed practice item ids. Idempotent: a second call finds nothing
    unreleased and returns ``[]``.
    """

    return repository.release_exam_pool(goal_id, clock=clock)


def reserve_exam_pool(
    vault: LoadedVault,
    repository: Repository,
    goal: Goal,
    *,
    item_count: int | None = None,
    defer_if_insufficient: bool = False,
    practice_floor: int = PRACTICE_FLOOR,
    clock: Clock | None = None,
) -> ExamPoolReport:
    """Reserve up to ``item_count`` held-out items covering the goal's scope.

    Idempotent per goal: if the goal already has an unreleased reservation, the
    existing reservation is returned unchanged (``already_reserved=True``).

    ``defer_if_insufficient`` declines to reserve at all while fewer than
    ``item_count + practice_floor`` candidates exist, reporting ``deferred=True``
    instead. Reserving from a thin pool is worse than waiting: the first
    reservation is frozen by the idempotence guard above, so a goal that reserved
    3 items on day one would still hold a 3-item exam after its pool grew to 40,
    and would have had nothing to practise in the meantime.

    It is opt-in because deferral is a property of the AUTOMATIC call site, not
    of reservation itself. ``get_exam_status`` — the background hook that now
    forms the pool, since ``create_goal`` no longer reserves eagerly — passes
    ``True``. Anything acting on an explicit request (``start_exam``, ``learnloop
    exam reserve``, a caller naming its own ``item_count``) reserves what exists.
    """

    clock = clock or SystemClock()
    now_iso = utc_now_iso(clock)
    requested = int(item_count if item_count is not None else goal.exam.item_count)

    scope = resolve_goal_scope(vault, goal, repository)
    scope_facets = set().union(*scope.values()) if scope else set()
    stratify = not exam_strata_retired(vault.config.algorithms.algorithm_version)

    # An item shown to the learner since it was reserved is no longer held
    # out: it leaves the standing pool first (its row released, with the
    # reason), and a pool left empty is reserved afresh (Codex review F5).
    withdrawn = withdraw_exposed_reservations(vault, repository, goal.id, clock=clock)
    existing = repository.reserved_exam_pool_items(goal.id)
    own_reserved_ids = {row["practice_item_id"] for row in existing}

    candidates = _candidates(vault, repository, scope, own_reserved_ids, stratify=stratify)
    coverable = set().union(*(candidate.facets for candidate in candidates)) if candidates else set()
    uncovered = sorted(scope_facets - coverable)

    if existing:
        # Idempotent re-call: return the standing reservation unchanged.
        reserved = [row["practice_item_id"] for row in existing]
        covered = sorted(
            {facet for candidate in candidates if candidate.item_id in own_reserved_ids for facet in candidate.facets}
        )
        # The strata as the rows recorded them. A row reserved at the retirement's tag recorded none, and
        # counting it as "unknown" would claim a label stratum it never had.
        strata: dict[str, int] = {}
        for row in existing:
            if not stratify and not row.get("difficulty_stratum"):
                continue
            stratum = str(row.get("difficulty_stratum") or "unknown")
            strata[stratum] = strata.get(stratum, 0) + 1
        return ExamPoolReport(
            goal_id=goal.id,
            reserved_item_ids=reserved,
            covered_facets=covered,
            uncovered_facets=uncovered,
            requested_item_count=requested,
            strata=strata,
            already_reserved=True,
            candidate_count=len(candidates),
            withdrawn=withdrawn,
        )

    if defer_if_insufficient and len(candidates) < requested + max(practice_floor, 0):
        return ExamPoolReport(
            goal_id=goal.id,
            reserved_item_ids=[],
            covered_facets=[],
            uncovered_facets=uncovered,
            requested_item_count=requested,
            strata={},
            already_reserved=False,
            deferred=True,
            deferred_reason="insufficient_pool",
            candidate_count=len(candidates),
            withdrawn=withdrawn,
        )

    selected = _select(candidates, requested, stratify=stratify)
    # Dual-authority mutual exclusion (design §A.2 rule 3), asserted at reserve time:
    # _candidates already dropped staged-owned items, so a hit here means a staged
    # ownership assignment raced the reservation -- refuse with a typed error rather than
    # quarantine a staged-owned item into a held-out pool.
    from learnloop.scheduling.controller_ownership import staged_owned_practice_item_ids

    _staged_owned = staged_owned_practice_item_ids(vault, repository)
    _conflict = {candidate.item_id for candidate in selected} & _staged_owned
    if _conflict:
        from learnloop.scheduling.controller_ownership import ExamReservationOwnershipConflict

        raise ExamReservationOwnershipConflict(
            f"exam reservation for goal {goal.id} would cover staged-owned items: "
            f"{sorted(_conflict)}"
        )
    covered = sorted({facet for candidate in selected for facet in candidate.facets})
    strata = {}
    for candidate in selected:
        if candidate.stratum is not None:
            strata[candidate.stratum] = strata.get(candidate.stratum, 0) + 1

    rows = [
        {
            "id": new_ulid(),
            "goal_id": goal.id,
            "practice_item_id": candidate.item_id,
            "facet_id": next(iter(sorted(candidate.facets)), None),
            "difficulty_stratum": candidate.stratum,
            "reserved_at": now_iso,
            "released_at": None,
        }
        for candidate in selected
    ]
    if rows:
        repository.insert_exam_pool_items(rows)

    # P0.4 §3.4 pin wiring: when the goal has a CONFIRMED terminal contract, dual-write
    # an activity_surface_reservation carrying target_contract_version_id +
    # target_support_hash (the 065 columns) alongside the legacy exam_pool_items,
    # so the assessment reserve pins the exact version + support hash at reservation.
    # Fully inert for unconfirmed goals (legacy exam path unchanged).
    from learnloop.goals.goal_contracts import resolve_head

    head = resolve_head(repository, goal.id)
    if head is not None:
        from learnloop.substrate.activities import (
            SurfaceAlreadyReserved,
            reserve_surface,
            resolve_legacy_item,
        )

        for candidate in selected:
            item = vault.practice_items.get(candidate.item_id)
            if item is None:
                continue
            resolved = resolve_legacy_item(
                vault, repository, item, purpose="assessment", clock=clock
            )
            try:
                reserve_surface(
                    repository,
                    surface_id=resolved.surface_id,
                    purpose="assessment",
                    goal_id=goal.id,
                    target_contract_version_id=head.id,
                    target_support_hash=head.support_hash,
                    clock=clock,
                )
            except SurfaceAlreadyReserved:
                continue

    return ExamPoolReport(
        goal_id=goal.id,
        reserved_item_ids=[candidate.item_id for candidate in selected],
        covered_facets=covered,
        uncovered_facets=uncovered,
        requested_item_count=requested,
        strata=strata,
        already_reserved=False,
        candidate_count=len(candidates),
        withdrawn=withdrawn,
    )


def _unverified_imports(vault: LoadedVault, repository: Repository) -> set[str]:
    from contextlib import closing

    from learnloop.db.connection import connect
    from learnloop.db.stores.source_service import unverified_import_ids

    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        return unverified_import_ids(connection, vault.practice_items.values())


def _shown_items(vault: LoadedVault, repository: Repository) -> set[str]:
    """Items whose own material the learner has already been shown (exam
    protection, owner default 2026-10-13: such material never becomes an exam
    item): a reveal of the answer, the canonical exercise or its book solution
    read in a source, or the prompt rendered in a proposal, ever. Empty with
    ``goals.held_out_selection`` off (``exam_material.exposed_items``)."""

    return set(exposed_items(vault, repository, [item for item in vault.practice_items.values()
                                                 if item.status == "active"]))


#: What the learner is told when exam items they have since seen are set aside.
WITHDRAWN_NOTE = ("{count} exam item(s) were set aside because you've already seen them since they were held out "
                  "({reasons}), so they would no longer be a fair test.")

_WITHDRAWN_REASONS = {"revealed": "an answer revealed", "source_exposed": "its exercise or solution read",
                      "seen_in_proposal": "shown in a suggestion"}


def withdrawn_reasons_text(reasons: Any) -> str:
    """How the learner saw withdrawn exam items, in words ("an answer revealed, ...")."""

    return ", ".join(_WITHDRAWN_REASONS.get(reason, reason) for reason in sorted(set(reasons)))


def withdrawn_note(withdrawn: list[dict[str, Any]]) -> str | None:
    """The learner-facing line for withdrawn exam items, or None."""

    if not withdrawn:
        return None
    return WITHDRAWN_NOTE.format(count=len(withdrawn),
                                 reasons=withdrawn_reasons_text(reason for entry in withdrawn
                                                                for reason in entry["reasons"]))


def withdraw_exposed_reservations(
    vault: LoadedVault,
    repository: Repository,
    goal_id: str,
    *,
    clock: Clock | None = None,
) -> list[dict[str, Any]]:
    """Release this goal's reserved exam items the learner has been shown since
    (or before) they were reserved, and say why (Codex review F5).

    Shown material is no longer held out, so it is never administered as the
    exam's independent check: a reveal of its answer, its exercise or book
    solution read in a source, its prompt in a proposal. The rows are released
    (``released_at``), never deleted, so the reservation history stays; the
    item rejoins practice as a finished exam's items do. Nothing is released
    while the goal's exam is in progress: its frozen order and reservations
    stay, and ``exam_session.session_withdrawn_items`` sets aside the
    sitting's own unanswered items instead (Codex re-review F5). Nothing is
    withdrawn with ``goals.held_out_selection`` off.

    Returns ``[{"practice_item_id", "reasons"}]``, in reservation order.
    """

    if repository.exam_session_in_progress_for_goal(goal_id) is not None:
        return []
    pooled = repository.reserved_exam_pool_items(goal_id)
    items = [vault.practice_items[row["practice_item_id"]] for row in pooled
             if row["practice_item_id"] in vault.practice_items]
    exposed = exposed_items(vault, repository, items)
    withdrawn = [{"practice_item_id": row["practice_item_id"], "reasons": exposed[row["practice_item_id"]]}
                 for row in pooled if row["practice_item_id"] in exposed]
    if withdrawn:
        repository.release_exam_pool_items(goal_id, [entry["practice_item_id"] for entry in withdrawn], clock=clock)
    return withdrawn


def _candidates(
    vault: LoadedVault,
    repository: Repository,
    scope: dict[str, set[str]],
    own_reserved_ids: set[str],
    *,
    stratify: bool,
) -> list[_Candidate]:
    """Reservable items: active, never attempted, never shown, not reserved elsewhere.

    ``own_reserved_ids`` (this goal's standing reservation) are treated as
    reservable so the idempotent branch can recompute their facet coverage.
    ``stratify``: below the exam strata retirement, each candidate carries its label stratum.
    """

    attempted = repository.attempted_practice_item_ids()
    reserved_elsewhere = repository.reserved_exam_pool_item_ids() - own_reserved_ids
    item_states = repository.practice_item_states()
    practiced_surfaces = _practiced_surface_families(vault, attempted)
    # P4 §14.2 step 3 dual-authority (design §A.2 rule 3): the held-out exam is an
    # administration surface. A staged-owned P2 commitment's items are never reservable --
    # exam reservation and staged ownership are mutually exclusive. Empty (no-op) for a
    # vault with no ownership rows, so the legacy exam pool is byte-identical.
    from learnloop.scheduling import controller_ownership as _ownership

    staged_owned = _ownership.staged_owned_practice_item_ids(vault, repository)
    # Canonical sources S1 (C3): an imported exercise whose answer key is not
    # verified never enters a held-out exam.
    unverified = _unverified_imports(vault, repository)
    # Exam protection (2026-10-13): material the learner has already been
    # shown is not held out, so it never becomes an exam item.
    shown = _shown_items(vault, repository)
    # FG1 §4.2: reservations don't exclude diagnostic_probe, so the identity must.
    from learnloop.followup_serve.identity import generated_probe_ids

    generated = generated_probe_ids(repository)

    candidates: list[_Candidate] = []
    for item in vault.practice_items.values():
        if item.status != "active" or item.id in generated:
            continue
        scope_facets = scope.get(item.learning_object_id)
        if not scope_facets:
            continue
        if item.id in attempted or item.id in reserved_elsewhere:
            continue
        if item.id in staged_owned or item.id in unverified:
            continue
        if item.id in shown and item.id not in own_reserved_ids:
            continue
        state = item_states.get(item.id)
        if state is not None and not state.active:
            continue
        # Meas §3.A2/§3.A3: same servability rule as the practice queue. An exam
        # is the last place to serve an item whose stimulus cannot be rendered.
        if unservable_reason(item) is not None:
            continue
        item_facets = {vault.canonical_facet_id(str(facet)) for facet in item.evidence_facets}
        covered = item_facets & scope_facets
        if not covered:
            continue
        candidates.append(
            _Candidate(
                item_id=item.id,
                facets=frozenset(covered),
                stratum=_difficulty_stratum(item) if stratify else None,
                surface_family=surface_group_id(item),
                novel_surface=surface_group_id(item) not in practiced_surfaces,
                components=_item_components(vault, item, covered),
            )
        )
    return candidates


def _item_components(vault: LoadedVault, item: PracticeItem, covered: set[str]) -> frozenset[tuple[str, str]]:
    """The (facet, capability) blueprint components ``item`` can testify to.

    An item observes its facets at the capability it was authored at, so the same
    facet probed at two capabilities is two distinct pieces of evidence toward a
    blueprint that conjoins them.

    Meas §3.A1: with authored criterion targets that is no longer one capability
    per item — a laddered or conjunctive item observes different facets at
    different rungs, and reading only ``item.capability`` would hide every cell
    but one from the greedy selector, i.e. would price A1's whole gain at zero.
    Authored targets are therefore read through the same compile path the ledger
    uses (``compile_criterion_targets``, the authority per
    ``contract_reachability``); an item whose rubric authors none falls back to
    the declared-capability behaviour byte-for-byte.

    ``supporting`` targets are excluded. This function answers "which contract
    cells can this item *close*", and §5.3 says embedded credit never certifies a
    component on its own — counting them here would let the exam pool believe a
    cell is reachable when no instrument can actually close it.
    """

    from learnloop.learner.capability_mapping import (
        compile_criterion_targets,
        default_capability_for,
        is_valid_capability,
    )

    declared = getattr(item, "capability", None)
    capability = (
        str(declared)
        if declared and is_valid_capability(str(declared))
        else default_capability_for(item.practice_mode)
    )
    rubric = vault.rubric_for_item(item)
    authored: set[tuple[str, str]] = set()
    # Every facet the rubric names, at any role. `targeted` and `authored` are
    # deliberately different sets: a facet the rubric targets ONLY as
    # `supporting` must appear in neither, or the untargeted fallback below
    # would re-admit it at the item's declared capability and the exam pool
    # would believe a cell is reachable that no instrument on this item can
    # close.
    targeted: set[str] = set()
    if rubric is not None:
        for criterion in rubric.criteria:
            if not getattr(criterion, "targets", None):
                continue
            for target in compile_criterion_targets(item, criterion, resolved_rubric=rubric):
                facet = vault.canonical_facet_id(str(target.facet))
                targeted.add(facet)
                if target.role == "primary" and facet in covered:
                    authored.add((facet, str(target.capability)))
    if not targeted:
        return frozenset((facet, capability) for facet in covered)
    # Facets the rubric never mentions still testify at the item's own rung: the
    # authored targets are additive detail, not a replacement contract.
    return frozenset(
        authored | {(facet, capability) for facet in covered if facet not in targeted}
    )


def _practiced_surface_families(vault: LoadedVault, attempted: set[str]) -> set[str]:
    """Independent-evidence groups the learner has already been served.

    ``surface_group_id`` rather than the raw ``surface_family`` string: this set
    decides which exam candidates count as NOVEL, and an exam whose novelty test
    reads authored family names will happily reserve a near-clone of an item the
    learner already practised — the leakage the held-out pool exists to prevent.
    One primitive, everywhere (augmentation §8: "six errors on six near-clones of
    one item are one observation, everywhere, from one code path").

    An unresolvable item contributes nothing, which is the conservative
    direction: a group we cannot name must not silently mark unrelated
    candidates as practised.
    """

    families: set[str] = set()
    for item_id in attempted:
        item = vault.practice_items.get(item_id)
        if item is not None:
            families.add(surface_group_id(item))
    return families


def _select(candidates: list[_Candidate], item_count: int, *, stratify: bool) -> list[_Candidate]:
    """Greedy blueprint-coverage selection with surface novelty.

    Deterministic: each pick maximizes newly covered (facet, capability) blueprint
    components, then newly covered scope facets; ties break to a novel surface
    family, then (``stratify``, below the exam strata retirement only) an
    under-represented difficulty label stratum, then a surface group not yet used
    in this reservation, then item id.

    Components lead facets because readiness conjoins them: an exam that touches
    every scope facet at a single capability leaves the rest of each blueprint
    unexamined, which is how a 15-item sitting could be answered near-perfectly
    and still move nothing.
    """

    if item_count <= 0:
        return []
    remaining = list(candidates)
    selected: list[_Candidate] = []
    covered: set[str] = set()
    covered_components: set[tuple[str, str]] = set()
    stratum_counts: dict[str | None, int] = {}
    used_surfaces: set[str] = set()

    while remaining and len(selected) < item_count:
        def sort_key(candidate: _Candidate) -> tuple:
            new_components = len(candidate.components - covered_components)  # noqa: B023  called within this iteration, before the loop rebinds it
            new_facets = len(candidate.facets - covered)  # noqa: B023  called within this iteration, before the loop rebinds it
            surface_new = (
                candidate.surface_family is not None and candidate.surface_family not in used_surfaces
            )
            strata = (stratum_counts.get(candidate.stratum, 0),) if stratify else ()
            return (
                -new_components,
                -new_facets,
                0 if candidate.novel_surface else 1,
                *strata,
                0 if surface_new else 1,
                candidate.item_id,
            )

        remaining.sort(key=sort_key)
        pick = remaining.pop(0)
        selected.append(pick)
        covered |= pick.facets
        covered_components |= pick.components
        stratum_counts[pick.stratum] = stratum_counts.get(pick.stratum, 0) + 1
        if pick.surface_family is not None:
            used_surfaces.add(pick.surface_family)
    return selected
