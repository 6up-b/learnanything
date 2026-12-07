"""Teacher v2 TE6: a lesson's delayed retention check, generated (spec_teacher_v2 §7.2-§7.3; owner 2026-11-20).

On the owner's vault every delayed check went missing: the vault had no unseen question on the LOs lessons land. From
mvp-0.80 a landed node's retention check is a **commitment** made when the node lands, whatever exists yet, with a
visible state (``being_written``, ``ready``, ``missing``, ``exposed``, ``answered``), recorded event by event in
``lesson_delayed_checks`` (migration 279; read by the receipt, the brief and the delivery reader):

1. **The source is a logged draw, not a rule** (§7.2, owner Q2). Where the delayed picker has a vault item for the
   node, a fair coin (:data:`VAULT_SHARE`) chooses between that item and a generated question, its seed, draw and
   propensity on the commitment; where it has none, generated (propensity 1). The draw is a function of the lesson and
   the node alone, so the node's retention forecast, its check's mass and the close read the same source.
2. **Generated from landing.** A durable job (``followup_generation_jobs`` kind ``lesson_delayed``, key
   ``lesson_delayed:<lesson>:<node>:retention``) authors the question through FG1's operation (the plan route only: a
   metered client is sent nothing). The author gets the LO and its taught facets as the target, never the lesson's
   transcript. FG1's output checks admit it and it is **sealed** (``db.stores.lesson_delayed_sealed``): no practice
   item, no file, no row an item reader queries holds it until it is served. While the plan route is down the job
   waits for it, until the check's date.
3. **Screened against the whole lesson** at its close (or, when written after the close, as it is admitted), three
   gates beyond admission (:func:`screen`): the question's word pairs and lineage against everything the lesson
   displayed (``teacher.delayed.question_overlap`` at the house exposure threshold, reused); the lesson's own checks
   as the comparator (a question whose answer one of the lesson's checks already gave is the same check); and whether
   the answer appears in what the lesson showed. That last is the Decider's shared reveal judgment in the spec; that
   judgment is not built yet, so its lexical stand-in decides (``span_answer_overlap`` at the tutor's leak threshold,
   recorded as :data:`REVEAL_JUDGE`). Where that stand-in cannot establish independence (an answer it cannot
   measure, an object the lesson displayed) the verdict is ``uncertain``, never ``passed``. A question that fails or
   is uncertain is withdrawn and the check is ``missing`` with the gate.
4. **Ready:** a Check once commitment (``test_me_later``) on the question, dated by retrievability as the vault path
   is. On or after its date, the first serving build of Today makes it an ordinary parked item with FG1's
   single-use identity in the transaction that records it ``served`` (``scheduling.lesson_delayed_serve``); from then
   it is served only as its own Check once (:func:`serve_refusal`), cold, burned at first open. An LO re-taught or an
   answer shown since its commitment makes it ``exposed`` instead (recorded, never served). Once answered it is never
   served again (the burn), never a practice item and never a delayed-check candidate (``delayed_checks.candidates``
   leaves out every generated question).
5. **Fail honestly:** a question still not written at the date (route down, refusals, a failed screen) is ``missing``
   with its reason, and the commitment stays on the lesson's record.

Transfer checks stay the vault picker's (TE6b generates them).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from learnloop.clock import Clock
from learnloop.db.stores import lessons as store
from learnloop.scheduling.lesson_delayed import (
    ADMITTED,
    ANSWERED,
    BEING_WRITTEN,
    COMMITTED,
    EXPOSED,
    GENERATED,
    MISSING,
    PURPOSE,
    READY,
    STATES,
    VAULT,
    DelayedCheck,
    check_of,
    checks,
    past,
    state,
    write_event,
)
from learnloop.teacher.delayed_draw import DRAW_VERSION, VAULT_SHARE, source_draw

#: The screen's gates and their order.
SCREEN_VERSION = "lesson_delayed_screen_v2"
#: What an admitted question's event records.
ADMISSION_VERSION = "lesson_delayed_admission_v1"
#: The reveal judgment that decided gate 3: the Decider's shared judgment is not built, so its lexical stand-in.
REVEAL_JUDGE = "lexical_stand_in:span_answer_overlap"
#: How the author is told where the question goes (data, never instructions; FG1's ``router_decision`` slot).
DECISION = {"origin": "lesson_delayed", "chosen": "delayed_retention_check", "timing": "days_later",
            "note": "a lesson taught this topic; days later the learner answers one question on it alone, cold"}

#: The practice mode and attempt types of a generated check: answered as an ordinary Check once on your own.
CHECK_MODE = "short_answer"
CHECK_ATTEMPT_TYPES = ("independent_attempt",)


def on(vault: Any) -> bool:
    from learnloop.algorithm_versions import delayed_generated_on

    return delayed_generated_on(vault.config.algorithms.algorithm_version)


def _write(repository: Any, vault: Any, **event: Any) -> bool:
    return write_event(repository, algorithm_version=vault.config.algorithms.algorithm_version, **event)


# =============================================================================
# A node lands, the lesson closes (the lesson's side)
# =============================================================================


def commit_at_landing(vault: Any, repository: Any, *, lesson_id: str, node_id: str, learning_object_id: str,
                      draw: Mapping[str, Any], clock: Clock | None = None) -> None:
    """The node's retention commitment as it lands: the draw recorded, and a generated question's job queued at once
    (the author needs only the LO, so nothing waits for the close). Idempotent (one ``committed`` per check)."""

    from learnloop.followup_serve import queue

    with repository.atomic():
        job_id = None
        if draw.get("source") == GENERATED:
            queue.enqueue_lesson_delayed(repository, lesson_id, node_id, clock=clock)
            job = queue.delayed_job(repository, lesson_id, node_id)
            job_id = str(job["id"]) if job else None
        _write(repository, vault, lesson_id=lesson_id, node_id=node_id, learning_object_id=learning_object_id,
               event=COMMITTED, source=str(draw["source"]), job_id=job_id, detail={"draw": dict(draw)}, clock=clock)


def at_close(vault: Any, repository: Any, *, lesson_id: str, entries: Sequence[dict[str, Any]],
             exposure: "Exposure", clock: Clock | None = None, screened_until: str | None = None) -> list[str]:
    """The close's part (in its transaction): each retention entry of the receipt (``teacher.delayed.commit_checks``)
    gets its commitment and events. A vault item's check is ``ready`` now; a generated one is screened now if its
    question was admitted, else it stays ``being_written`` and the job screens it when it lands. The entries are
    updated in place with each check's state; returns warnings for the receipt.

    ``screened_until`` (teacher v2 TE8a): a partial receipt's session end, when the lesson stays open: ``exposure``
    is what the lesson displayed by then, and the instant is recorded on the ``ready`` event, so the lesson's own
    later displays count as exposure of the check (``attempts.delayed_check_exposure.topic_exposure``)."""

    from learnloop.followup_serve import queue

    warnings: list[str] = []
    for entry in entries:
        if entry.get("purpose") != PURPOSE or not entry.get("node_id") or "draw" not in entry:
            # No draw: a node closed below the tag keeps its predecessor's check and writes no ledger row.
            continue
        node, lo = str(entry["node_id"]), str(entry["learning_object_id"])
        draw = dict(entry.get("draw") or {})
        source = str(entry.get("source") or VAULT)
        _write(repository, vault, lesson_id=lesson_id, node_id=node, learning_object_id=lo, event=COMMITTED,
               source=str(draw.get("source") or source), detail={"draw": draw}, clock=clock)
        if source == VAULT:
            _write(repository, vault, lesson_id=lesson_id, node_id=node, learning_object_id=lo, event=READY,
                   source=VAULT, item_id=entry.get("item_id"), commitment_id=entry.get("commitment_id"),
                   due=entry.get("due"), detail={"dated_by": entry.get("dated_by"),
                                                 **_screened(screened_until)}, clock=clock)
            entry["state"] = READY
            continue
        queue.enqueue_lesson_delayed(repository, lesson_id, node, clock=clock)
        check = check_of(repository, lesson_id, node)
        assert check is not None
        if ADMITTED in check.events and not ({READY, MISSING, EXPOSED} & set(check.events)):
            screen_and_commit(vault, repository, check, exposure=exposure, due=str(entry["due"]),
                              dated_by=entry.get("dated_by"), clock=clock, screened_until=screened_until)
            check = check_of(repository, lesson_id, node)
            assert check is not None
        shown = state(repository, check, due=entry.get("due"))
        entry.update(state=shown["state"], item_id=shown["item_id"], commitment_id=shown["commitment_id"],
                     **({"reason": shown["reason"]} if shown["reason"] else {}))
        if shown["state"] == MISSING:
            warnings.append(f"the generated question for a cold check on {lo} did not pass its screen")
    return warnings


# =============================================================================
# The screen
# =============================================================================


@dataclass(frozen=True)
class Exposure:
    """Everything the lesson displayed (its words, cited passages and recap), the lineage of the vault items it
    showed, and its own checks' questions and solutions."""

    texts: tuple[str, ...]
    lineage: frozenset[str]
    check_prompts: tuple[str, ...]
    check_solutions: tuple[str, ...]


def exposure_of(vault: Any, texts: Iterable[str], minted_items: Iterable[str], shown_items: Iterable[str]) -> Exposure:
    from learnloop.delayed_checks import lineage

    shown = [vault.practice_items[i] for i in sorted(set(shown_items) | set(minted_items)) if i in vault.practice_items]
    minted = [vault.practice_items[i] for i in sorted(set(minted_items)) if i in vault.practice_items]
    return Exposure(texts=tuple(text for text in texts if text),
                    lineage=frozenset(set().union(*(lineage(item) for item in shown)) if shown else set()),
                    check_prompts=tuple(str(item.prompt or "") for item in minted),
                    check_solutions=tuple(_answer_text(item.expected_answer) for item in minted))


def _answer_text(value: Any) -> str:
    import json

    return value if isinstance(value, str) else json.dumps(value, sort_keys=True)


#: The screen's verdict when its lexical stand-in cannot establish independence (never a cold measurement).
UNCERTAIN = "uncertain"
UNCERTAIN_GATE = "screen_uncertain"
#: A bracketed numeric object (a matrix ``[[2,0],[0,5]]``, a vector ``(1, 0)``): the thing a worked example is about.
_LITERAL_OBJECT = re.compile(r"\[\s*\[[^\[\]]*\](?:\s*,\s*\[[^\[\]]*\])*\s*\]|\(\s*-?[\d.]+(?:\s*,\s*-?[\d.]+)+\s*\)")


def literal_objects(text: str) -> frozenset[str]:
    """The bracketed numeric objects a text names, without spaces."""

    return frozenset(re.sub(r"\s+", "", match) for match in _LITERAL_OBJECT.findall(str(text or "")))


def screen(item: Any, exposure: Exposure) -> tuple[str | None, dict[str, Any]]:
    """The three gates, in order, then the stand-in's limits; ``(None, receipt)`` when the question passes, else the
    first refusing gate.

    1. ``restates_lesson``: its word pairs are in the lesson's displayed text at the house exposure threshold (the
       auto-prime rule ``teacher.delayed.shown_vault_items`` uses), or it shares lineage with an item the lesson showed.
    2. ``same_as_lesson_check``: the comparator audit with the lesson's own checks: one of their questions reproduces
       it at that threshold, or one of their solutions gives its answer away.
    3. ``answer_shown``: its answer is in what the lesson showed (:data:`REVEAL_JUDGE`).
    4. :data:`UNCERTAIN_GATE`: none of the three refused it, but the lexical stand-in cannot establish that it is
       independent of the lesson: its answer is one the stand-in cannot measure (``tutor_qa.span_answer_measurable``:
       ``0``, ``No``), or it asks about a numeric object the lesson displayed (a worked example restated in other
       words keeps its matrix; word pairs miss it). The receipt says ``uncertain``, never ``passed``, and the check
       is not a cold measurement. Neither test is a tuned number: the first is the stand-in's own domain, the second
       a shared object; both only make the screen stricter (an owner's call until the Decider's reveal judgment
       replaces the stand-in)."""

    from learnloop.delayed_checks import lineage
    from learnloop.serve_eligibility import AUTO_PRIME_REVEAL_THRESHOLD
    from learnloop.teacher.delayed import question_overlap
    from learnloop.tutor.tutor_qa import span_answer_measurable, span_answer_overlap, span_leaks_expected

    prompt = str(item.prompt or "")
    answer = _answer_text(item.expected_answer)
    joined = "\n".join(exposure.texts)
    overlap = question_overlap(joined, prompt) if joined.strip() else 0.0
    kin = sorted(lineage(item) & exposure.lineage)
    check_overlap = max((question_overlap(text, prompt) for text in exposure.check_prompts if text), default=0.0)
    solution_gives = any(span_leaks_expected(text, answer) for text in exposure.check_solutions if text)
    reveal = max((span_answer_overlap(text, answer) for text in (*exposure.texts, joined) if text), default=0.0)
    receipt: dict[str, Any] = {
        "version": SCREEN_VERSION, "question_overlap": round(overlap, 6), "threshold": AUTO_PRIME_REVEAL_THRESHOLD,
        "lineage": kin, "comparator": {"checks": len(exposure.check_prompts), "question_overlap": round(check_overlap, 6),
                                       "solution_gives_answer": solution_gives},
        "reveal": {"judge": REVEAL_JUDGE, "overlap": round(reveal, 6),
                   "leaks": any(span_leaks_expected(text, answer) for text in (*exposure.texts, joined) if text)},
    }
    measurable = span_answer_measurable(answer)
    shared = sorted(literal_objects(prompt) & literal_objects("\n".join((joined, *exposure.check_prompts))))
    receipt["independence"] = {"key_measurable": measurable, "shared_objects": shared}
    gate = None
    if overlap >= AUTO_PRIME_REVEAL_THRESHOLD or kin:
        gate = "restates_lesson"
    elif check_overlap >= AUTO_PRIME_REVEAL_THRESHOLD or solution_gives:
        gate = "same_as_lesson_check"
    elif receipt["reveal"]["leaks"]:
        gate = "answer_shown"
    elif not measurable or shared:
        gate = UNCERTAIN_GATE
    receipt["verdict"] = UNCERTAIN if gate == UNCERTAIN_GATE else gate or "passed"
    return gate, receipt


def screen_and_commit(vault: Any, repository: Any, check: DelayedCheck, *, exposure: Exposure, due: str,
                      dated_by: Any = None, clock: Clock | None = None, screened_until: str | None = None,
                      snapshot_seq: int | None = None) -> str:
    """Screen the admitted question, read from its seal (this screen is one of the sealed store's three readers); on a
    pass its Check once commitment and ``ready``, else the check is ``missing`` with the gate and the question stays
    sealed for good (only a ``ready`` check is ever served). Returns the state. ``screened_until``: :func:`at_close`'s
    (a lesson still open, screened against everything it displayed by then).

    ``snapshot_seq`` (TE8a: the job screening from a partial receipt's inputs): the screen runs only while the lesson,
    read under the write lock, is open with no turn after that one, so ``exposure`` is everything it displayed up to the
    moment the question becomes ready; otherwise the question stays admitted and the lesson's own process screens it
    against all of its displays (``teacher.service.settle_partial_checks``)."""

    with repository.atomic():
        # Read again under the write lock: a caller's check may be stale (a job retried across the close read it as
        # still being written, and the close screened it since). A check screened once is never screened again.
        current = check_of(repository, check.lesson_id, check.node_id, check.purpose)
        if current is None or {READY, MISSING, EXPOSED} & set(current.events):
            return current.recorded_state()[0] if current is not None else MISSING
        if snapshot_seq is not None:
            if _shown_since(repository, check.lesson_id, snapshot_seq):
                return current.recorded_state()[0]
            from learnloop.clock import utc_now_iso

            # The lesson's later displays count as this check's exposure from the moment it is screened.
            screened_until = screened_until or utc_now_iso(clock)
        return _screen_and_commit(vault, repository, current, exposure=exposure, due=due, dated_by=dated_by,
                                  clock=clock, screened_until=screened_until)


def _shown_since(repository: Any, lesson_id: str, seq: int) -> bool:
    """Whether the lesson is closed, or has a turn after ``seq`` (it may have shown something the inputs never saw)."""

    with repository.connection() as connection:
        lesson = store.lesson(connection, lesson_id)
        row = connection.execute("SELECT MAX(seq) FROM lesson_turns WHERE lesson_id = ?", (lesson_id,)).fetchone()
    return lesson is None or lesson.get("closed_at") is not None or int(row[0] or 0) > int(seq)


def _screened(screened_until: str | None) -> dict[str, str]:
    """The ``ready`` event's record of a screen made while the lesson stayed open (TE8a); {} otherwise."""

    return {"screened_until": str(screened_until)} if screened_until else {}


def expose_if_given_away(vault: Any, repository: Any, check: DelayedCheck, *, exposure: Exposure,
                         reason: str, clock: Clock | None = None) -> bool:
    """Teacher v2 TE8a: a ready, unanswered generated check screened again against what its lesson has displayed since
    (the lesson stayed open after the partial receipt that committed it); one the lesson has given away is recorded
    ``exposed`` with ``reason`` (TE6's terminal state: never served cold, an answer to it not cold). True when exposed.
    The screen is this module's one reader of the seal (:func:`_screen_and_commit`)."""

    with repository.atomic():
        current = check_of(repository, check.lesson_id, check.node_id, check.purpose)
        if current is None or current.recorded_state()[0] != READY or EXPOSED in current.events:
            return False
        return _screen_and_commit(vault, repository, current, exposure=exposure, due=str(current.due or ""),
                                  dated_by=None, clock=clock, rescreen_reason=reason) == EXPOSED


def _screen_and_commit(vault: Any, repository: Any, check: DelayedCheck, *, exposure: Exposure, due: str,
                       dated_by: Any, clock: Clock | None, screened_until: str | None = None,
                       rescreen_reason: str | None = None) -> str:
    from learnloop.curriculum import commitments as C
    from learnloop.db.stores import lesson_delayed_sealed as sealed
    from learnloop.teacher.delayed import DEPTH_PRESET, VIA
    from learnloop.vault.models import PracticeItem

    item_id = check.item_id
    with repository.connection() as connection:
        content = sealed.sealed_content(connection, str(item_id)) if item_id else None
    if rescreen_reason is not None:
        # A ready check screened again (``expose_if_given_away``): exposed or left as it was, never re-committed.
        if content is None:
            return READY
        gate, receipt = screen(PracticeItem.model_validate(content["payload"]), exposure)
        if gate is None:
            return READY
        _write(repository, vault, lesson_id=check.lesson_id, node_id=check.node_id,
               learning_object_id=check.learning_object_id, event=EXPOSED, source=GENERATED, item_id=check.item_id,
               commitment_id=check.commitment_id, due=check.due, reason=rescreen_reason,
               detail={"screen": receipt, "at": "lesson"}, clock=clock)
        return EXPOSED
    if content is None:
        _write(repository, vault, lesson_id=check.lesson_id, node_id=check.node_id,
               learning_object_id=check.learning_object_id, event=MISSING, source=GENERATED, item_id=item_id,
               reason="question_lost", clock=clock)
        return MISSING
    item = PracticeItem.model_validate(content["payload"])
    gate, receipt = screen(item, exposure)
    if gate is not None:
        _write(repository, vault, lesson_id=check.lesson_id, node_id=check.node_id,
               learning_object_id=check.learning_object_id, event=MISSING, source=GENERATED, item_id=item.id,
               reason=gate, detail={"screen": receipt}, clock=clock)
        return MISSING
    with repository.atomic():
        commitment = C.create_commitment(
            repository, action="test_me_later",
            intent_text=f"one question on your own after a lesson ({PURPOSE})",
            targets=[{"target_kind": "legacy_practice_item", "target_ref": item.id, "role": "required"}],
            depth_preset=DEPTH_PRESET, client_idempotency_key=f"lesson:{check.lesson_id}:{PURPOSE}:{check.node_id}",
            due_hint=due, reason=f"lesson_{PURPOSE}_check",
            provenance={"via": VIA, "lesson_id": check.lesson_id, "node_id": check.node_id, "purpose": PURPOSE,
                        "dated_by": dated_by, "source": GENERATED, "draw": check.draw},
            clock=clock)
        _write(repository, vault, lesson_id=check.lesson_id, node_id=check.node_id,
               learning_object_id=check.learning_object_id, event=READY, source=GENERATED, item_id=item.id,
               commitment_id=commitment.id, due=due,
               detail={"screen": receipt, "dated_by": dated_by, **_screened(screened_until)}, clock=clock)
    return READY


# =============================================================================
# The job (FG1's worker slot)
# =============================================================================


def parse_key(dedupe_key: str) -> tuple[str, str, str] | None:
    """``(lesson id, node id, purpose)`` from a ``lesson_delayed`` job's key."""

    parts = str(dedupe_key).split(":")
    if len(parts) != 4 or parts[0] != "lesson_delayed" or not all(parts[1:]):
        return None
    return parts[1], parts[2], parts[3]


def _receipt_entry(repository: Any, lesson_id: str, node_id: str) -> dict[str, Any] | None:
    with repository.connection() as connection:
        receipt = store.receipt(connection, lesson_id)
    for entry in (receipt or {}).get("delayed_checks") or ():
        if entry.get("purpose") == PURPOSE and str(entry.get("node_id")) == str(node_id):
            return dict(entry)
    return None


def refuse(vault: Any, repository: Any, job: Mapping[str, Any], reason: str, *, clock: Clock | None) -> None:
    """The job ended with no question (its runs exhausted, or a typed refusal): the check is ``missing``."""

    key = parse_key(str(job.get("dedupe_key") or ""))
    if key is None:
        return
    check = check_of(repository, key[0], key[1], key[2])
    if check is None or {READY, MISSING, EXPOSED} & set(check.events):
        return
    # A question sealed before this ending stays sealed: it was never served, and nothing serves a missing check.
    _write(repository, vault, lesson_id=check.lesson_id, node_id=check.node_id,
           learning_object_id=check.learning_object_id, event=MISSING, source=GENERATED, item_id=check.item_id,
           reason=reason, job_id=str(job.get("id") or "") or None, clock=clock)



def lesson_receipt(repository: Any, lesson_id: str) -> dict[str, Any] | None:
    with repository.connection() as connection:
        return store.receipt(connection, lesson_id)


def receipt_entry(repository: Any, lesson_id: str, node_id: str) -> dict[str, Any] | None:
    """The closed lesson's receipt entry for the node's retention check (its date), or None (still open)."""

    return _receipt_entry(repository, lesson_id, node_id)


def partial_entry(repository: Any, lesson_id: str, node_id: str) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """Teacher v2 TE8a: for an open lesson's node whose retention check a partial receipt committed, the newest partial
    receipt with screen inputs (``delayed_screen``) and the node's entry with ``snapshot_seq``: the lesson's last turn
    those inputs saw (:func:`screen_and_commit` screens from them only while the lesson has shown nothing since, so a
    later boundary's receipt makes an owed screen current); None when no partial receipt committed it."""

    with repository.connection() as connection:
        partials = store.partial_receipts(connection, lesson_id)
    committed = next((entry for partial in partials for entry in partial["receipt"].get("delayed_checks") or ()
                      if entry.get("purpose") == PURPOSE and str(entry.get("node_id")) == str(node_id)), None)
    screens = [partial for partial in partials if partial["receipt"].get("delayed_screen")]
    if committed is None or not screens:
        return None
    newest = screens[-1]
    return newest["receipt"], {**committed, "snapshot_seq": int(newest["seq"])}


__all__ = [
    "ADMISSION_VERSION", "ADMITTED", "ANSWERED", "BEING_WRITTEN", "CHECK_ATTEMPT_TYPES", "CHECK_MODE", "COMMITTED",
    "DECISION", "DRAW_VERSION", "DelayedCheck", "EXPOSED", "Exposure", "GENERATED", "MISSING", "PURPOSE", "READY",
    "REVEAL_JUDGE", "SCREEN_VERSION", "STATES", "VAULT", "VAULT_SHARE", "at_close", "check_of", "checks",
    "commit_at_landing", "expose_if_given_away", "exposure_of", "lesson_receipt", "on", "parse_key", "partial_entry",
    "past", "receipt_entry",
    "refuse", "screen",
    "screen_and_commit", "source_draw", "state", "write_event",
]
