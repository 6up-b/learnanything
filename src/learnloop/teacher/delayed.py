"""Delayed cold and transfer checks (spec_teacher_v1 §13): code picks the items and the dates, never the model.

One mechanism (W13): DL2's Check once (``test_me_later`` commitments, the path
RW1b's reconstruct already uses), served cold in Today with no source, hint or
tutor; the answer is an ordinary attempt with full evidence and FSRS.

* **Retention:** one per landed node that has an LO: a vault item of that LO
  that was never attempted, has no reveal row from this lesson (nor exposure
  elsewhere reaching the auto-prime threshold: it could not be taken cold), was
  never shown in this lesson and shares no lineage with an item the lesson
  showed (its family, its contrast pair, its shared stimulus, its source
  exercise: §13's "a family the lesson didn't show"; review F7), is not
  withheld (exam, held-out, reserved, a pending check) and is servable (no
  lesson item: those stay in their lesson). An item the lesson "showed" is one
  whose question its displayed text reproduces (:func:`shown_vault_items`: a
  vault question reused as a check, or quoted in teaching).
* **Transfer:** one per lesson (§13; review F8), only where the relation is
  established: an item on an LO downstream of a landed one whose rubric
  measures a taught facet (a criterion's facet targets, else the item's
  facets, meet a landed LO's facets), else an item on a goal LO whose recorded
  presentation (``evidence_fingerprint.representation``) differs from that of
  every item the lesson showed and every check already picked. Otherwise the
  transfer check is reported unavailable, never filled by a look-alike.
* **The pick** among candidates is the item whose predicted success is nearest
  the middle of adaptive difficulty's band (the house pitch prior, §10 item 7).
  RW6b's valuation replaces this picker when it lands (one producer). The
  prediction is the item's own (data capture A6, mvp-0.44), and an exact tie is a
  uniform draw whose seed, draw and probability 1/n are on the check's receipt
  (:func:`pick_with_receipt`).
* **Dates from retrievability** (owner, 2026-10-24): the first day the LO's
  predicted retrievability falls to ``R*`` (``teacher.delayed.target_retrievability``,
  a seeded prior, basis ``published``), by FSRS from the stability the lesson's
  own checks left on the LO; with no FSRS state, the seeded fallbacks (3 days for
  retention, 7 for transfer, basis ``legacy``); never later than
  ``teacher.delayed.max_wait_days`` (``keep``).
* **No fitting item:** below mvp-0.80, recorded on the receipt as missing (the existing need step may generate one as
  an ordinary item). From mvp-0.80 (teacher v2 TE6) the retention check is not left to the vault: where a vault item
  exists, a logged draw chooses between it and a generated question, and where none exists the check is generated
  (:mod:`learnloop.teacher.delayed_generated`: authored by FG1's operation, never by the teacher, and reserved for its
  check). The transfer check stays this picker's (TE6b).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import timedelta
from typing import Any

from learnloop.clock import Clock, parse_utc, utc_now_iso
from learnloop.delayed_checks import PICK_VERSION, candidates, due_days, lineage, pick_with_receipt
from learnloop.delayed_checks import attempted_items as _attempted
from learnloop.delayed_checks import revealed_items as _revealed
from learnloop.teacher.brief import downstream_learning_objects

PURPOSES = ("retention", "transfer")
#: A plan slot whose check is generated (TE6): no vault item is committed for it.
GENERATED_SLOT = object()
#: The fallback policy when a node drawn to the vault has no vault item left by the close (TE6).
VAULT_ITEM_GONE = "vault_item_gone"  # scheduling.lesson_delayed.VAULT_ITEM_GONE
DEPTH_PRESET = "keep_in_touch"
VIA = "lesson"


def _bigrams(text: str) -> set[tuple[str, str]]:
    tokens = re.sub(r"[^\w]+", " ", str(text).lower()).split()
    return set(zip(tokens, tokens[1:], strict=False))


def question_overlap(shown: str, question: str) -> float:
    """The share of a question's word pairs (numbers kept: a matrix is part of the question) that the
    shown text contains, in 0..1: 1 for a question reproduced as it stands, near 0 for teaching that
    only shares its topic's vocabulary."""

    wanted = _bigrams(question)
    if not wanted:
        return 0.0
    return len(wanted & _bigrams(shown)) / len(wanted)


def shown_vault_items(vault: Any, texts: Iterable[str]) -> list[str]:
    """Vault items whose question the lesson's displayed text reproduces (a vault question reused as a
    check, or quoted in teaching), at the house exposure threshold (the auto-prime rule), in id order."""

    from learnloop.serve_eligibility import AUTO_PRIME_REVEAL_THRESHOLD

    shown = "\n".join(text for text in texts if text)
    if not shown.strip():
        return []
    out = []
    for item in sorted(vault.practice_items.values(), key=lambda value: value.id):
        extra = getattr(item.provenance, "model_extra", None) or {}
        if extra.get("mechanism") == "teacher_lesson_v1":
            continue
        if question_overlap(shown, str(item.prompt or "")) >= AUTO_PRIME_REVEAL_THRESHOLD:
            out.append(item.id)
    return out


def taught_facets(vault: Any, learning_object_ids: Iterable[str]) -> set[str]:
    from learnloop.vault.models import learning_object_facet_union

    out: set[str] = set()
    for lo in learning_object_ids:
        learning_object = vault.learning_objects.get(lo)
        if learning_object is not None:
            out |= {vault.canonical_facet_id(str(f)) for f in learning_object_facet_union(learning_object)}
    return out


def measures_facet(vault: Any, item: Any, facets: set[str]) -> bool:
    """Whether a criterion of the item's rubric measures one of ``facets`` (its targets, else the item's
    declared facets: KM §9.3's "a criterion that visibly exercises it")."""

    from learnloop.attempts.grading import resolved_rubric

    if not facets:
        return False
    fallback = {vault.canonical_facet_id(str(f)) for f in item.evidence_facets}
    try:
        rubric = resolved_rubric(vault, item)
    except Exception:  # noqa: BLE001 - an unreadable rubric establishes nothing
        return False
    for criterion in rubric.criteria:
        measured = ({vault.canonical_facet_id(str(t.facet)) for t in criterion.targets} if criterion.targets
                    else fallback)
        if measured & facets:
            return True
    return False


def presentation(item: Any) -> str | None:
    fingerprint = getattr(item, "evidence_fingerprint", None)
    value = getattr(fingerprint, "representation", None) if fingerprint is not None else None
    return str(value) if value else None


def pick(vault: Any, repository: Any, items: Sequence[Any], *, seed_key: str = "") -> Any | None:
    """The candidate pitched nearest the band's middle (the house prior); module docstring."""

    return pick_with_receipt(vault, repository, items, seed_key=seed_key)[0] if items else None


def retention_seed_key(lesson_id: str, learning_object_id: str, node_id: str | None = None) -> str:
    """The retention check's draw: its commit and the lesson forecast about it share it (§12.2). From the corrections'
    tag (mvp-0.73) each landed node's check has its own (``node_id``): two nodes on one LO sharing one draw would make the
    second pick a function of the first, its recorded propensity not its real one."""

    base = f"lesson:{lesson_id}:retention:{learning_object_id}"
    return base if node_id is None else f"{base}:node:{node_id}"


def node_seed(vault: Any, node_id: Any) -> str | None:
    """The node's identity in its retention seed from the corrections' tag (mvp-0.73); None below it."""

    from learnloop.algorithm_versions import forecast_scoring_fixed

    return str(node_id) if forecast_scoring_fixed(vault.config.algorithms.algorithm_version) else None


def retention_picks(vault: Any, repository: Any, *, lesson_id: str, nodes: Sequence[Mapping[str, Any]],
                    exclude: Iterable[str], withheld: Any, attempted: set[str], revealed: set[str],
                    excluded_lineage: set[str], fixed: Mapping[str, str | None] | None = None,
                    ) -> list[tuple[Mapping[str, Any], str, Any | None, dict[str, Any]]]:
    """Each landed node's retention pick, in landing order: ``(node, lo, item or None, pick receipt)``. A pick is
    excluded from every later node's candidates, so two nodes on one LO never receive one item. The one allocation
    the commitment (:func:`commit_checks`) and each node's retention forecast (``teacher.checks.cold_reference``, from
    the outcome fixes' tag, FR3-15) read, so a forecast names the item and the propensity its check is committed.

    ``fixed`` (teacher v2 TE8a): the nodes whose checks a partial receipt already committed, each with the vault item
    it holds (its committed item, or a generated check's would-be vault pick recorded in its draw; None: none). Such
    a node is not picked again: its item is the one it holds, taken before any later node's pick, so an answer to that
    item since (which drops it from the candidates) never moves a later node's allocation. Every held item is excluded
    from every new pick, including a held node that is not among ``nodes`` or comes after a new one. Its receipt is
    ``{"fixed": True}``. Empty, this is the allocation as it always was."""

    held = dict(fixed or {})
    # Every held item is out of every new pick from the start, whatever the nodes' order or the nodes given: a node
    # finished by a right answer alone sorts after the forecast ones, and a forecast's nodes are only those before it.
    used = set(exclude) | {str(item_id) for item_id in held.values() if item_id}
    out: list[tuple[Mapping[str, Any], str, Any | None, dict[str, Any]]] = []
    for node in nodes:
        lo = node.get("lo_id")
        if not lo or lo not in vault.learning_objects:
            continue
        if str(node.get("id")) in held:
            item_id = held[str(node.get("id"))]
            out.append((node, str(lo), vault.practice_items.get(str(item_id)) if item_id else None, {"fixed": True}))
            continue
        item, receipt = pick_with_receipt(vault, repository, candidates(
            vault, repository, str(lo), exclude=used, withheld=withheld, attempted=attempted, revealed=revealed,
            excluded_lineage=excluded_lineage), seed_key=retention_seed_key(lesson_id, str(lo),
                                                                           node_seed(vault, node.get("id"))))
        if item is not None:
            used.add(item.id)
        out.append((node, str(lo), item, receipt))
    return out


def reserved_check_items(vault: Any, repository: Any, *, at: str | None = None) -> frozenset[str]:
    """Teacher v2 TE8a: every item an unanswered lesson check is committed on, whichever lesson committed it (a final
    receipt's or a partial receipt's, ``db.stores.lessons.pending_delayed_checks``), as of ``at`` (default now). The
    allocation and the forecast's reference never pick one for another check, so two lessons never commit one pending
    item and one answer never settles two checks. Empty below the open-lessons tag (the candidate rule as before)."""

    from learnloop.algorithm_versions import open_lessons_on
    from learnloop.db.stores.lessons import pending_delayed_checks

    if not open_lessons_on(vault.config.algorithms.algorithm_version):
        return frozenset()
    with repository.connection() as connection:
        rows = pending_delayed_checks(connection, at=at or utc_now_iso(), config=vault.config)
    return frozenset(str(row["item_id"]) for row in rows if row.get("item_id"))


def held_item(entry: Mapping[str, Any]) -> str | None:
    """Teacher v2 TE8a: the vault item a retention entry a partial receipt committed holds in the lesson's allocation:
    its committed item, or for a generated check the vault pick its draw recorded (none when it had none)."""

    if entry.get("source") == "generated":
        candidate = (entry.get("draw") or {}).get("vault_candidate")
        return str(candidate) if candidate else None
    return str(entry["item_id"]) if entry.get("item_id") else None


def commit_checks(vault: Any, repository: Any, *, lesson_id: str, landed: Sequence[Mapping[str, Any]],
                  goal_learning_object_ids: Sequence[str], lesson_items_by_lo: Mapping[str, Sequence[str]],
                  shown_items: Iterable[str], taught_learning_objects: Sequence[str] = (),
                  forecast_items: Mapping[str, str] | None = None,
                  draw_for: Callable[[str, Any | None], Mapping[str, Any]] | None = None,
                  clock: Clock | None = None, fixed: Mapping[str, Mapping[str, Any]] | None = None,
                  dated_from: str | None = None, with_transfer: bool = True,
                  ) -> tuple[list[dict[str, Any]], list[str]]:
    """Commit one retention check per landed node with an LO and one transfer check; returns
    ``(delayed_checks, warnings)`` for the receipt. ``shown_items``: the lesson's own check items and
    the vault items it showed (excluded with their lineage). ``forecast_items``: per node, the cold item its
    check's retention forecast (``checks.cold_reference``) named; when the allocation commits another (the item was
    answered meanwhile), the entry records the forecast's item and the mismatch (the check's mass stands).

    ``draw_for(node id, vault pick or None)`` (TE6, from mvp-0.80): the node's vault-or-generated draw, or None for a
    node whose allocation is its predecessor's (landed before the tag). A node drawn generated, or drawn vault with no
    vault item left by the close, commits no vault item: its entry says ``source: generated`` with its date and its
    draw as it was made, plus ``realized`` (the source, its propensity and the fallback policy) when the fallback
    decided, and ``teacher.delayed_generated.at_close`` gives it its question. Its would-be pick is not given to
    another node, so the allocation stays the one each node's forecast read.

    Teacher v2 TE8a: ``fixed`` maps the landed nodes a partial receipt already committed to their entries there (the
    vault item each holds, :func:`held_item`): they keep their allocation, commit nothing here, and their LOs still
    count for the transfer check. ``dated_from``: the instant the checks are dated from (a partial receipt's session end;
    default now). ``with_transfer=False`` commits no transfer check (a partial receipt: the lesson's one transfer check is
    its close's)."""

    from learnloop.curriculum import commitments as C
    from learnloop.learner_protection import withheld_items

    withheld = withheld_items(vault, repository)
    attempted, revealed = _attempted(repository), _revealed(repository, lesson_id)
    used: set[str] = set(shown_items)
    shown_vault = [vault.practice_items[i] for i in sorted(used) if i in vault.practice_items]
    shown_lineage: set[str] = set().union(*(lineage(item) for item in shown_vault)) if shown_vault else set()
    shown_presentations = {p for p in (presentation(item) for item in shown_vault) if p}
    # TE8a: an item another check is committed on and still waits on is no candidate (by id: its lineage stays open).
    used |= reserved_check_items(vault, repository, at=utc_now_iso(clock))
    fixed_entries = {str(node_id): dict(entry) for node_id, entry in (fixed or {}).items()}
    held = {node_id: held_item(entry) for node_id, entry in fixed_entries.items()}
    held_items: list[Any] = []
    out: list[dict[str, Any]] = []
    warnings: list[str] = []
    now = parse_utc(dated_from or utc_now_iso(clock))
    assert now is not None
    plan: list[tuple[str, str | None, str, Any]] = []
    landed_los: list[str] = []
    item_picks: dict[str, dict[str, Any]] = {}
    generated: dict[str, dict[str, Any]] = {}
    drawn: dict[str, dict[str, Any]] = {}

    def picked_for(found: Sequence[Any], seed_key: str) -> Any | None:
        """The pick among ``found``; its receipt is kept for the check's row."""

        item, receipt = pick_with_receipt(vault, repository, found, seed_key=seed_key)
        if item is not None:
            item_picks[item.id] = receipt
        return item

    for node, lo, item, receipt in retention_picks(vault, repository, lesson_id=lesson_id, nodes=landed, exclude=used,
                                                   withheld=withheld, attempted=attempted, revealed=revealed,
                                                   excluded_lineage=shown_lineage, fixed=held):
        landed_los.append(lo)
        if str(node.get("id")) in held:
            # Committed by a partial receipt: its vault item stays its own, never the transfer check's, and the
            # transfer check avoids its presentation and lineage as it avoids every retention check's of the lesson (a
            # generated check's would-be pick is no check's item, as at a close).
            entry = fixed_entries[str(node.get("id"))]
            if item is not None and entry.get("source") != "generated" and entry.get("item_id") == item.id:
                used.add(item.id)
                held_items.append(item)
            continue
        assigned = draw_for(str(node.get("id")), item) if draw_for is not None else None
        if assigned is not None:
            draw = dict(assigned)
            if draw.get("source") != "vault" or item is None:
                realized = None
                if item is None and draw.get("source") == "vault":
                    # The assignment stays as it was drawn; what was served is the fallback's, which made a
                    # generated question certain for this node (both arms now give one).
                    realized = {"source": "generated", "propensity": 1.0, "policy": VAULT_ITEM_GONE}
                generated[str(node.get("id"))] = {"draw": draw, **({"realized": realized} if realized else {})}
                plan.append(("retention", str(node.get("id")), lo, GENERATED_SLOT))
                continue
            drawn[str(node.get("id"))] = draw
        if item is None:
            warnings.append(f"no unseen question for a cold check on {lo}")
            plan.append(("retention", str(node.get("id")), lo, None))
            continue
        item_picks[item.id] = receipt
        used.add(item.id)
        plan.append(("retention", str(node.get("id")), lo, item))
    if landed_los and with_transfer:
        transfer = None
        facets = taught_facets(vault, [*landed_los, *taught_learning_objects])
        picked = [*held_items, *(entry[3] for entry in plan if entry[3] is not None and entry[3] is not GENERATED_SLOT)]
        avoid = shown_presentations | {p for p in (presentation(item) for item in picked) if p}
        for lo in downstream_learning_objects(vault, landed_los):
            found = [item for item in candidates(vault, repository, lo, exclude=used, withheld=withheld,
                                                 attempted=attempted, revealed=revealed,
                                                 excluded_lineage=shown_lineage)
                     if measures_facet(vault, item, facets)]
            transfer = picked_for(found, f"lesson:{lesson_id}:transfer")
            if transfer is not None:
                break
        if transfer is None:
            picked_lineage = set().union(*(lineage(item) for item in picked)) if picked else set()
            for lo in goal_learning_object_ids:
                found = [item for item in candidates(vault, repository, lo, exclude=used, withheld=withheld,
                                                     attempted=attempted, revealed=revealed,
                                                     excluded_lineage=shown_lineage | picked_lineage)
                         if presentation(item) is not None and presentation(item) not in avoid]
                transfer = picked_for(found, f"lesson:{lesson_id}:transfer")
                if transfer is not None:
                    break
        if transfer is None:
            warnings.append("no question that applies what was taught in a new situation, so no transfer check")
            plan.append(("transfer", None, landed_los[0], None))
        else:
            used.add(transfer.id)
            plan.append(("transfer", None, transfer.learning_object_id, transfer))
    for purpose, node_id, lo, item in plan:
        if item is GENERATED_SLOT:
            days, basis = due_days(vault, repository, purpose=purpose,
                                   lesson_item_ids=list(lesson_items_by_lo.get(lo, ())))
            out.append({"purpose": purpose, "node_id": node_id, "learning_object_id": lo, "item_id": None,
                        "commitment_id": None, "due": (now + timedelta(days=days)).strftime("%Y-%m-%d"),
                        "dated_by": basis, "days": round(days, 3), "source": "generated",
                        **generated[str(node_id)]})
            continue
        if item is None:
            out.append({"purpose": purpose, "node_id": node_id, "learning_object_id": lo, "item_id": None,
                        "commitment_id": None, "due": None, "missing": True})
            continue
        days, basis = due_days(vault, repository, purpose=purpose,
                               lesson_item_ids=list(lesson_items_by_lo.get(lo, ())))
        due = (now + timedelta(days=days)).strftime("%Y-%m-%d")
        picked = {"pick": item_picks[item.id]} if item.id in item_picks else {}
        commitment = C.create_commitment(
            repository,
            action="test_me_later",
            intent_text=f"one question on your own after a lesson ({purpose})",
            targets=[{"target_kind": "legacy_practice_item", "target_ref": item.id, "role": "required"}],
            depth_preset=DEPTH_PRESET,
            client_idempotency_key=f"lesson:{lesson_id}:{purpose}:{node_id or 'lesson'}",
            due_hint=due,
            reason=f"lesson_{purpose}_check",
            provenance={"via": VIA, "lesson_id": lesson_id, "node_id": node_id, "purpose": purpose,
                        "dated_by": basis, **picked},
            clock=clock,
        )
        out.append({"purpose": purpose, "node_id": node_id, "learning_object_id": lo, "item_id": item.id,
                    "commitment_id": commitment.id, "due": due, "dated_by": basis, "days": round(days, 3), **picked,
                    **({"source": "vault", "draw": drawn[str(node_id)]} if str(node_id) in drawn else {})})
    for entry in out:
        forecast = (forecast_items or {}).get(str(entry["node_id"])) if entry["purpose"] == "retention" else None
        if forecast and forecast != entry["item_id"]:
            entry.update(forecast_item_id=forecast, forecast_item_mismatch=True)
            warnings.append(f"the retention forecast of a check on {entry['learning_object_id']} named another "
                            "item, answered before the lesson closed")
    return out, warnings


__all__ = ["PICK_VERSION", "PURPOSES", "candidates", "commit_checks", "due_days", "held_item", "lineage",
           "measures_facet", "pick",
           "node_seed", "pick_with_receipt", "presentation", "retention_picks", "retention_seed_key", "shown_vault_items",
           "taught_facets"]
