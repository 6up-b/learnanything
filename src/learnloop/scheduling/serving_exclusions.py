"""Items routine serving never offers, shared by Today's queue, the quick check
and ``find_practice``.

These exclusions keep an item out of every routine selection, whatever ranks it:

- **exam reservations**: an item reserved for a goal's held-out exam stays
  unseen so the exam remains an honest, uncontaminated test;
- **held-out material**: an item made from material held out for evaluation
  (its canonical exercise or a block-level source ref in the one held-out
  partition, ``content.sources.exam_material``), whenever the unit was marked:
  held-out exam material is never leaked into practice (exam protection,
  Codex review F1; kill switch ``goals.held_out_selection``);
- **pending-variant holds**: the learner asked for an easier or harder sibling
  of this exact card and it is still being authored;
- **pending cold checks**: ordinary practice would spend the question kept
  for an open remediation retry or certification check (from ``mvp-0.64``,
  for every open remediation episode that has chosen its cold item);
- **staged-controller ownership**: during the dual-controller cutover the
  staged policy owns these commitments' items (design §A.2 rule 3);
- **"Not right now" deferrals** (from ``NOT_RIGHT_NOW_ALGORITHM_VERSION``): an
  item the learner put off stays out of serving for its backoff, or until the
  learner attempts it.

A selector that picks an item *outside the scheduler's timing* (the optional
quick check of learner field F2, a ``find_practice`` proposal of the Phase 5b
practice index) also honours two rules the scheduler enforces through timing
(:func:`out_of_timing_serving_exclusions`):

- **reserved cold checks**: the selected item of an open cold follow-up task is
  a single-use measurement; serving it early would spend it;
- **recent reveals**: an item whose answer was revealed within the cold
  retrieval delay is not offered (the scheduler defers a revealed cold task
  for the same window).

Callers pass the cold follow-up task kinds
(``attempts.attempts.COLD_FOLLOWUP_TASK_KINDS``) and that window
(``diagnosis.remediation.COLD_RETRIEVAL_DELAY``): this module may not add
edges from ``scheduling`` to ``attempts`` or ``diagnosis`` (the frozen
cross-package cycle contract and function-local edge inventory).

Item-level blocks that are pure reads of the vault (a dormant or resolved LO,
and a card the reader's reference-question sweep adopted while
``tutor_qa.adopt_reference_questions`` is off) live in
``vault.lifecycle.practice_item_serving_block``; every selector asks it too.

Nothing withholds an item because of a Slice 1 M2 diagnosis: a queued or
running diagnosis only delays the next routine queue build (the bounded wait
in the sidecar's ``get_today_queue``), and a held one (split switched off)
serves nothing.

``serve_due_queue``, the quick check and ``find_practice`` read these sets
from here, so a selector cannot forget one of them.

:func:`routine_withhold_reason` is the scheduler's per-item routine gate
(lifecycle, item state, these sets, single-use and unservable surfaces, the
learner-set LO lifecycle), in its order. :func:`admission_reason` is the
scheduler's WHOLE per-item admission: the routine gate, then the build's own
gates (:class:`BuildGates`: the diagnostic freshness reserve, placement, the
cold-start gate and the probe-episode gates), in ``serve_due_queue``'s order
and with its reason codes (:data:`ADMISSION_GATES`). ``serve_due_queue`` asks
it for every item, and a daily-loop DL2 "Check once" asks it for every
candidate before it prefers a cold one over practice, so an item the build
would not serve never decides a check (DL2 Codex re-review F11, orchestrator
ruling R1: one admission predicate).
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from collections.abc import Callable, Iterable
from typing import Any, Protocol

from learnloop.algorithm_versions import not_right_now_on, untaken_episode_end_on
from learnloop.clock import Clock
from learnloop.content.sources.exam_material import held_out_items, held_out_selection_active
from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop.goals.exam_pool import reserved_item_ids
from learnloop.scheduling import controller_ownership
from learnloop.serve_eligibility import COLD_FOLLOWUP_TASK_KINDS, FollowupTask
from learnloop.substrate.instrument_serving import unservable_reason
from learnloop.vault.lifecycle import practice_item_servable


@dataclass(frozen=True)
class ServingExclusions:
    reserved_exam_item_ids: frozenset[str]
    rung_variant_hold_ids: frozenset[str]
    staged_owned_item_ids: frozenset[str]
    #: Routine serving holds pending remediation retries (from ``mvp-0.64`` every open episode's chosen cold item)
    #: and unexpired open certification checks;
    #: :func:`out_of_timing_serving_exclusions` widens it to the open
    #: cold tasks' items and every live episode's chosen item (``open_remediation_cold_item_ids``).
    cold_check_reserved_item_ids: frozenset[str] = frozenset()
    revealed_recently_item_ids: frozenset[str] = frozenset()
    #: Items made from held-out material (empty with ``goals.held_out_selection`` off).
    held_out_item_ids: frozenset[str] = frozenset()
    #: FG1 §4.2: generated probes already served or retired. The ledger, not the switch,
    #: says so: burns persist after a rollback.
    generated_probe_closed_ids: frozenset[str] = frozenset()
    #: FG1 §4.2: generated probes reserved for their workflow, unserved. No selector
    #: offers one; only that workflow's own door opens it.
    generated_probe_reserved_ids: frozenset[str] = frozenset()
    #: FG1 §4.2: every generated probe. A request (a "Check once", a learner pick) never
    #: gets one, even unserved: it is never a practice item.
    generated_probe_ids: frozenset[str] = frozenset()
    #: Items the learner put off with "Not right now", inside their backoff and not attempted since. Empty below
    #: ``NOT_RIGHT_NOW_ALGORITHM_VERSION``.
    learner_deferred_item_ids: frozenset[str] = frozenset()
    #: Teacher TE6: the generated delayed checks whose own Check once may serve them now (ready, on or after their
    #: date, unanswered, not exposed). They stay in the reserved set for every other selector; only a request for
    #: them (their check) passes the reservation (:func:`admission_reason`).
    lesson_delayed_due_ids: frozenset[str] = frozenset()

    @property
    def item_ids(self) -> frozenset[str]:
        """What routine serving never offers."""

        return (self.reserved_exam_item_ids | self.rung_variant_hold_ids | self.staged_owned_item_ids
                | self.held_out_item_ids | self.generated_probe_closed_ids | self.generated_probe_reserved_ids
                | self.cold_check_reserved_item_ids | self.learner_deferred_item_ids)

    @property
    def out_of_timing_item_ids(self) -> frozenset[str]:
        """What a selector outside the scheduler's timing never offers."""

        return self.item_ids | self.cold_check_reserved_item_ids | self.revealed_recently_item_ids


def routine_serving_exclusions(vault: Any, repository: Repository, *, now: datetime) -> ServingExclusions:
    """The shared exclusion sets, each read once at the caller's instant."""

    from learnloop.followup_serve.identity import door_sets

    closed, reserved = door_sets(repository)
    from learnloop.followup_serve.identity import generated_probe_ids as all_generated_probe_ids

    # From mvp-0.64 an untaken episode has an end (the sweep's), so its cold item is withheld from the moment the
    # episode chooses it; below the tag only an open cold retry withholds it, since nothing would ever release it.
    remediation_reserved = (
        repository.open_remediation_cold_item_ids() if untaken_episode_end_on(getattr(vault, "config", None))
        else repository.pending_remediation_cold_item_ids()
    )
    cold_reserved = remediation_reserved | {
        str(task["selected_item_id"])
        for task in repository.open_followup_tasks_of_kind("certification_cold_probe")
        # Not yet due still reserves; past expiry cannot be administered, even before housekeeping.
        if task.get("selected_item_id") and FollowupTask.from_row(task).unexpired(_iso(now))
    }
    return ServingExclusions(
        reserved_exam_item_ids=frozenset(reserved_item_ids(repository)),
        rung_variant_hold_ids=frozenset(repository.rung_variant_pending_source_ids()),
        generated_probe_closed_ids=closed,
        generated_probe_reserved_ids=reserved,
        generated_probe_ids=all_generated_probe_ids(repository),
        lesson_delayed_due_ids=_lesson_delayed_due(repository, now),
        staged_owned_item_ids=frozenset(controller_ownership.staged_owned_practice_item_ids(vault, repository)),
        held_out_item_ids=held_out_items(vault, repository) if held_out_selection_active(vault) else frozenset(),
        cold_check_reserved_item_ids=frozenset(cold_reserved),
        learner_deferred_item_ids=_learner_deferred(vault, repository, now),
    )


def _learner_deferred(vault: Any, repository: Repository, now: datetime) -> frozenset[str]:
    # Below the tag a deferral removed nothing from the support the router draws its exploration and its randomized
    # check over: holding it there would change those draws for a vault whose records promise the old ones.
    if not not_right_now_on(getattr(vault, "config", None)):
        return frozenset()
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        return learner_deferred_item_ids(connection, now_iso=_iso(now))


def learner_deferred_item_ids(connection: sqlite3.Connection, *, now_iso: str) -> frozenset[str]:
    """Items whose latest "Not right now" deferral is still inside its backoff at ``now_iso``, with no attempt
    since it. An attempt ends the deferral at once: the learner chose to answer it after all."""

    return frozenset(learner_deferrals(connection, now_iso=now_iso))


def learner_deferrals(connection: sqlite3.Connection, *, now_iso: str) -> dict[str, str]:
    """:func:`learner_deferred_item_ids` with each item's deferral time (its latest deferral's ``created_at``)."""

    if connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'item_deferrals'").fetchone() is None:
        return {}
    rows = connection.execute(
        "SELECT d.practice_item_id, d.created_at FROM item_deferrals AS d "
        "INNER JOIN (SELECT practice_item_id, MAX(rowid) AS max_rowid FROM item_deferrals GROUP BY practice_item_id) "
        "AS latest ON latest.practice_item_id = d.practice_item_id AND latest.max_rowid = d.rowid "
        "WHERE d.backoff_until > ?",
        (now_iso,),
    ).fetchall()
    deferred: dict[str, str] = {}
    for item_id, deferred_at in rows:
        attempted = connection.execute(
            "SELECT 1 FROM practice_attempts WHERE practice_item_id = ? AND created_at >= ? "
            "AND COALESCE(attempt_type, '') <> 'skip' LIMIT 1",
            (str(item_id), str(deferred_at)),
        ).fetchone()
        if attempted is None:
            deferred[str(item_id)] = str(deferred_at)
    return deferred


def hold_deferred_followups(pending: list[dict[str, Any]], exclusions: ServingExclusions,
                            withheld: Callable[[str, str], None]) -> list[dict[str, Any]]:
    """The follow-up door's "Not right now": a deferred item's follow-up is withheld for the backoff, except a cold
    measurement (a cold retry, a certification check). A check is never put off (``deferrals.NOT_DEFERRABLE``): one
    due when the learner pressed refused the deferral, and one falling due later is served when it does, inside its
    window, whatever the ordinary question's backoff. Nothing is written: a withheld task keeps the status the due
    read gave it and is offered again when the backoff ends."""

    deferred = exclusions.learner_deferred_item_ids
    kept = []
    for task in pending:
        if str(task["practice_item_id"]) in deferred and str(task.get("action_type") or "") not in COLD_FOLLOWUP_TASK_KINDS:
            withheld("learner_deferred", str(task["practice_item_id"]))
        else:
            kept.append(task)
    return kept


def _lesson_delayed_due(repository: Repository, now: datetime) -> frozenset[str]:
    """Teacher TE6's due generated checks (``scheduling.lesson_delayed.due_items``), read at the caller's instant."""

    from learnloop.followup_serve.identity import LESSON_DELAYED_SOURCE, ids_of_source

    if not ids_of_source(repository, LESSON_DELAYED_SOURCE):
        return frozenset()
    from learnloop.scheduling.lesson_delayed import due_items

    return due_items(repository, now=_iso(now))


def routine_withhold_reason(vault: Any, item: Any, state: Any, exclusions: ServingExclusions, *,
                            own_check: bool = False) -> str | None:
    """Why routine serving never offers ``item`` now, or None.

    The checks ``serve_due_queue`` runs first for every item, in its order and
    with its reason codes (``withheld(reason, item_id)``): a retired item, an
    inactive state, an exam reservation, held-out material, a pending-variant
    hold, staged ownership, a dialogue-turn instance, an administered
    diagnostic probe, a stimulus the practice surface cannot render, no
    learning object, and a put-away LO or adopted reference card.

    ``own_check``: the item is a due generated delayed check asked for by its own Check once (teacher TE6). Its
    question stays parked (inactive) and reserved for everything else, so only those two gates let it through."""

    item_id = item.id
    # Learner-retired items are never served, independent of sync ordering.
    if item.status != "active":
        return "retired"
    if state is not None and not state.active and not own_check:
        return "inactive_state"
    if item_id in exclusions.reserved_exam_item_ids:
        return "reserved_exam"
    if item_id in exclusions.held_out_item_ids:
        return "held_out_material"
    # A reserved cold item: ordinary practice before its check would spoil it. The check itself
    # reaches the queue as a follow-up task, which does not ask this gate.
    if item_id in exclusions.cold_check_reserved_item_ids:
        return "cold_check_reserved"
    # Pending-variant hold: the learner asked for an easier/harder sibling of
    # this exact card and it is still being authored; re-serving the very card
    # the learner stepped away from inverts the variant-first ordering.
    if item_id in exclusions.rung_variant_hold_ids:
        return "rung_variant_hold"
    # P4 §14.2 step 3: a staged-owned commitment's items are the staged
    # policy's to schedule, never the legacy queue's (design §A.2 rule 3).
    if item_id in exclusions.staged_owned_item_ids:
        return "staged_owned"
    # FG1 §4.2: single use, by one durable identity, before any mode or attempt rule.
    if item_id in exclusions.generated_probe_closed_ids:
        return "generated_probe_closed"
    if item_id in exclusions.generated_probe_reserved_ids and not own_check:
        return "generated_probe_reserved"
    # "Not right now": serving it again at once would ignore the learner's answer to this very question.
    if item_id in exclusions.learner_deferred_item_ids:
        return "learner_deferred"
    # Ephemeral dialogue-turn instances (§8.1) exist only to carry their one
    # committed diagnostic attempt; they are never ordinary practice.
    if item.practice_mode == "diagnostic_microprobe":
        return "diagnostic_microprobe"
    # Vault-authored diagnostic probes are single-use surfaces: once the item
    # has carried an attempt, re-serving it would conflate memorization of the
    # question with understanding (also for vaults whose administration
    # predates the deactivation on attempt).
    if item.practice_mode == "diagnostic_probe" and state is not None and state.last_attempt_at is not None:
        return "diagnostic_probe_administered"
    # Meas §3.A2/§3.A3: an item whose stimulus the practice surface cannot
    # render is not schedulable (``learnloop.substrate.instrument_serving``).
    if unservable_reason(item) is not None:
        return "unservable_stimulus"
    if vault.learning_object_for_item(item) is None:
        return "no_learning_object"
    # Learner-set LO lifecycle: a dormant or resolved Learning Object has been
    # put away; nor is a card the reference sweep adopted while that sweep's
    # kill switch is off served (vault.lifecycle).
    if not practice_item_servable(vault, item):
        return "lifecycle_put_away"
    return None


def reachable_withhold_reason(vault: Any, item: Any, state: Any, exclusions: ServingExclusions) -> str | None:
    """The routine gate as the build's reachable set asks it: a due generated delayed check (teacher TE6) passes its
    reservation and parking here, so it reaches the admission, which serves it only as its own Check once (a
    request) and refuses it to every routine path."""

    return routine_withhold_reason(vault, item, state, exclusions,
                                   own_check=item.id in exclusions.lesson_delayed_due_ids)


#: The routine gate's reason codes, in the order :func:`routine_withhold_reason` asks.
ROUTINE_GATES: tuple[str, ...] = (
    "retired",
    "inactive_state",
    "reserved_exam",
    "held_out_material",
    "cold_check_reserved",
    "rung_variant_hold",
    "staged_owned",
    "generated_probe_closed",
    "generated_probe_reserved",
    "learner_deferred",
    "diagnostic_microprobe",
    "diagnostic_probe_administered",
    "unservable_stimulus",
    "no_learning_object",
    "lifecycle_put_away",
)
#: A phone's build holds back what its device cannot answer (mobile PR-6). The
#: build still ranks such an item, to tell one waiting for the desktop from one
#: not due, so it is the one reason the candidate loop does not act on at once.
DEVICE_INELIGIBLE = "device_ineligible"
#: The build's own gates (:class:`BuildGates`), in the order
#: :func:`admission_reason` asks them after the routine gate.
BUILD_GATES: tuple[str, ...] = (
    "diagnostic_freshness_reserve",
    "placement_assumed_withheld",
    "placement_maintained_withheld",
    "cold_start_unattempted",
    "voi_value_below_minutes_cost",
    "diagnostic_reserved",
    # Mobile PR-6: only a build given a device filter (a phone request) can say it.
    DEVICE_INELIGIBLE,
)
#: Every reason :func:`admission_reason` can give: every per-item gate of
#: ``serve_due_queue`` (a test enumerates the build's ``withheld`` reasons
#: against it). Intent's own reasons (``intent_*``) are the check's, and
#: ``zero_priority`` is ranking: a request (every check candidate is one)
#: carries the requested floor, so it never meets it.
ADMISSION_GATES: tuple[str, ...] = ROUTINE_GATES + BUILD_GATES
#: The probe-episode gates: a diagnostic surface of an in-progress episode
#: that is not a probe this build (the build annotates it on the slate).
PROBE_RESERVED_GATES: frozenset[str] = frozenset({"voi_value_below_minutes_cost", "diagnostic_reserved"})


class BuildGates(Protocol):
    """The build's per-item gates after the routine one. The scheduler
    implements them (``scheduler._BuildAdmission``) over one build's reads;
    each returns a reason from :data:`BUILD_GATES` or None."""

    def freshness_gate(self, item: Any, state: Any) -> str | None:
        """A diagnostic_probe surface outside an in-progress, unblocked episode."""

    def device_gate(self, item: Any, state: Any) -> str | None:
        """An item this build's device cannot answer (mobile PR-6, a phone's build)."""

    def placement_gate(self, item: Any, state: Any) -> str | None:
        """Placement's withholding of an unrequested item (assumed, maintained)."""

    def cold_start_gate(self, item: Any, state: Any) -> str | None:
        """An unrequested item on a never-practised LO with nothing to start it."""

    def probe_gate(self, item: Any, state: Any) -> str | None:
        """A diagnostic_probe surface of an in-progress episode that is not a
        probe this build (surface seen, no binding, its value below its
        minutes, no information)."""


def admission_reason(
    vault: Any,
    item: Any,
    state: Any,
    exclusions: ServingExclusions,
    gates: BuildGates | None,
    *,
    requested: bool,
    intent_gate: Any = None,
) -> str | None:
    """Why the build does not serve ``item`` now, or None: THE per-item
    admission predicate (orchestrator ruling R1).

    In ``serve_due_queue``'s order: the routine gate
    (:func:`routine_withhold_reason`); ``intent_gate(item_id)`` when given
    (the build's intent gate, which is the check's own decision, so the check
    selection passes none); then the build's gates: the diagnostic freshness
    reserve, placement and the cold-start gate (a request is exempt from
    both: the learner asked for it), the probe-episode gates, and the
    device's (last, so every other reason keeps its own code). ``gates``
    None asks the routine gate only (a selector outside the build)."""

    # Teacher TE6: a due generated delayed check, asked for as a request (its Check once is the only request that
    # names it: no other selector lists a reserved question), passes its reservation and its parking.
    own_check = requested and item.id in exclusions.lesson_delayed_due_ids
    reason = routine_withhold_reason(vault, item, state, exclusions, own_check=own_check)
    if reason is not None:
        return reason
    if requested and item.id in exclusions.generated_probe_ids and not own_check:
        # FG1 §4.2: shared admission, so "Check once" and its standing assignments too.
        return "generated_probe_reserved"
    if intent_gate is not None and (reason := intent_gate(item.id)) is not None:
        return reason
    if gates is None:
        return None
    probe_surface = item.practice_mode == "diagnostic_probe"
    # Freshness reserve: a diagnostic surface carries one diagnostic
    # administration; outside an in-progress episode it is never served.
    if probe_surface and (reason := gates.freshness_gate(item, state)) is not None:
        return reason
    if not requested:
        if (reason := gates.placement_gate(item, state)) is not None:
            return reason
        if (reason := gates.cold_start_gate(item, state)) is not None:
            return reason
    if probe_surface and (reason := gates.probe_gate(item, state)) is not None:
        return reason
    return gates.device_gate(item, state)


def _iso(value: Any) -> str:
    return value.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def out_of_timing_serving_exclusions(
    vault: Any,
    repository: Repository,
    *,
    cold_followup_kinds: Iterable[str],
    reveal_window: timedelta,
    clock: Clock,
    exclude_reveal_ids: Iterable[str] | None = None,
) -> ServingExclusions:
    """The routine sets plus the items reserved by unexpired open cold follow-up tasks of
    ``cold_followup_kinds`` and the items revealed within ``reveal_window``
    (the cold retrieval delay), read once at the caller's clock.

    ``exclude_reveal_ids``: reveal rows the caller may not read (adaptive
    difficulty's material view withholds them); None reads every row, as the
    scheduler does."""

    from learnloop.db.stores.practice_index import items_revealed_between

    now = clock.now()
    cold_reserved = {
        str(task["selected_item_id"])
        for kind in sorted(set(cold_followup_kinds))
        for task in repository.open_followup_tasks_of_kind(kind)
        if task.get("selected_item_id") and FollowupTask.from_row(task).unexpired(_iso(now))
    } | repository.open_remediation_cold_item_ids()
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        revealed = items_revealed_between(
            connection, since=_iso(now - reveal_window), until=_iso(now),
            exclude_ids=exclude_reveal_ids,
        )
    routine = routine_serving_exclusions(vault, repository, now=now)
    return ServingExclusions(
        reserved_exam_item_ids=routine.reserved_exam_item_ids,
        rung_variant_hold_ids=routine.rung_variant_hold_ids,
        staged_owned_item_ids=routine.staged_owned_item_ids,
        cold_check_reserved_item_ids=frozenset(cold_reserved) | routine.cold_check_reserved_item_ids,
        revealed_recently_item_ids=frozenset(revealed),
        held_out_item_ids=routine.held_out_item_ids,
        generated_probe_closed_ids=routine.generated_probe_closed_ids,
        generated_probe_reserved_ids=routine.generated_probe_reserved_ids,
        generated_probe_ids=routine.generated_probe_ids,
        learner_deferred_item_ids=routine.learner_deferred_item_ids,
    )
