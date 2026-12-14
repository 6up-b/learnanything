"""A lesson's delayed retention check, generated.

A vault often has no unseen question on the LOs a lesson lands, so a retention check left to the vault would go
missing. From mvp-0.80 a landed node's retention check is a **commitment** made when the node lands, whatever exists
yet, with a visible state (``being_written``, ``ready``, ``missing``, ``exposed``, ``answered``), recorded event by
event in ``lesson_delayed_checks`` (migration 279; read by the receipt, the brief and the delivery reader):

1. **The source is a logged draw, not a rule.** Where the delayed picker has a vault item for the
   node, a fair coin (:data:`VAULT_SHARE`) chooses between that item and a generated question, its seed, draw and
   propensity on the commitment; where it has none, generated (propensity 1). The draw is a function of the lesson and
   the node alone, so the node's retention forecast, its check's mass and the close read the same source.
2. **Generated from landing.** A durable job (``followup_generation_jobs`` kind ``lesson_delayed``, key
   ``lesson_delayed:<lesson>:<node>:retention``) authors the question through follow-up generation's operation (the
   plan route only: a metered client is sent nothing). The author gets the LO and its taught facets as the target,
   never the lesson's transcript. Follow-up generation's output checks admit it and it is **sealed**
   (``db.stores.lesson_delayed_sealed``): no practice item, no file, no row an item reader queries holds it until it is
   served. While the plan route is down the job waits for it, until the check's date.
3. **Screened against the whole lesson** at its close (or, when written after the close, as it is admitted), three
   gates beyond admission (:func:`screen`): the question's word pairs and lineage against everything the lesson
   displayed (``teacher.delayed.question_overlap`` at the house exposure threshold, reused); the lesson's own checks
   as the comparator (a question whose answer one of the lesson's checks already gave is the same check); and whether
   the answer appears in what the lesson showed. That last is decided by a lexical stand-in for the Decider's shared
   reveal judgment (``attempts.reveal_judgment``, which this screen does not call): ``span_answer_overlap`` at the
   tutor's leak threshold, recorded as :data:`REVEAL_JUDGE`. Where that stand-in cannot establish independence (an
   answer it cannot measure, an object the lesson displayed) the verdict is ``uncertain``, never ``passed``. A question
   that fails or is uncertain is withdrawn and the check is ``missing`` with the gate.
4. **Ready:** a Check once commitment (``test_me_later``) on the question, dated by retrievability as the vault path
   is. On or after its date, the first serving build of Today makes it an ordinary parked item with follow-up
   generation's single-use identity in the transaction that records it ``served`` (``scheduling.lesson_delayed_serve``);
   from then it is served only as its own Check once (:func:`serve_refusal`), cold, burned at first open. An LO
   re-taught or an answer shown since its commitment makes it ``exposed`` instead (recorded, never served). Once
   answered it is never served again (the burn), never a practice item and never a delayed-check candidate
   (``delayed_checks.candidates`` leaves out every generated question).
5. **Fail honestly:** a question still not written at the date (route down, refusals, a failed screen) is ``missing``
   with its reason, and the commitment stays on the lesson's record.

**From the open-lessons tag, a check a partial receipt committed is screened when it is served.**
Its lesson may go on after the receipt, so no screen before the check's date can know what the lesson will show. The
job writes its question and does not screen it (:func:`partial_commitment`). On or after its date the serving build
asks for the screen (``scheduling.lesson_delayed_serve``), and the job runs it in one write transaction
(``followup_run.lesson_delayed``): the lesson's whole journal as it stands (``teacher.displays.screen_exposure``) and
:func:`screen`, each screen recorded with the lesson turn it read (``lesson_delayed_screens``). A first pass makes it
``ready``; a failure records ``exposed`` with the gate. The serving build alone publishes it, and only while the lesson's
latest turn is the turn of its latest passing screen; a display after that screen sends it back to the job for another
screen, recorded the same way. From publication on, its item exists, and what the lesson displays is accounted against
it as against any of the lesson's items (``teacher.service._record_reveals``): a display that gives its answer away is
an item-specific reveal, so a later answer is not cold. While it waits for its screen the check is neither ``missing``
nor served (``scheduling.lesson_delayed.waits_for_serve_screen``).

Transfer checks are always the vault picker's.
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
    SERVED,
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
#: The reveal judgment that decided gate 3: a lexical stand-in, since this screen does not call the Decider's.
REVEAL_JUDGE = "lexical_stand_in:span_answer_overlap"
#: How the author is told where the question goes (data, never instructions; follow-up generation's
#: ``router_decision`` slot).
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
             exposure: "Exposure | None", clock: Clock | None = None) -> list[str]:
    """The close's part (in its transaction): each retention entry of the receipt (``teacher.delayed.commit_checks``)
    gets its commitment and events. A vault item's check is ``ready`` now; a generated one is screened now if its
    question was admitted, else it stays ``being_written`` and the job screens it when it lands. The entries are
    updated in place with each check's state; returns warnings for the receipt. ``exposure`` None (a partial
    receipt): a generated check is screened when it is served, never here."""

    from learnloop.followup_serve import queue

    warnings: list[str] = []
    for entry in entries:
        if entry.get("purpose") != PURPOSE or not entry.get("node_id") or "draw" not in entry:
            # No draw: a node closed below the tag keeps its vault-only check and writes no ledger row.
            continue
        node, lo = str(entry["node_id"]), str(entry["learning_object_id"])
        draw = dict(entry.get("draw") or {})
        source = str(entry.get("source") or VAULT)
        _write(repository, vault, lesson_id=lesson_id, node_id=node, learning_object_id=lo, event=COMMITTED,
               source=str(draw.get("source") or source), detail={"draw": draw}, clock=clock)
        if source == VAULT:
            _write(repository, vault, lesson_id=lesson_id, node_id=node, learning_object_id=lo, event=READY,
                   source=VAULT, item_id=entry.get("item_id"), commitment_id=entry.get("commitment_id"),
                   due=entry.get("due"), detail={"dated_by": entry.get("dated_by")}, clock=clock)
            entry["state"] = READY
            continue
        queue.enqueue_lesson_delayed(repository, lesson_id, node, clock=clock)
        check = check_of(repository, lesson_id, node)
        assert check is not None
        if exposure is not None and ADMITTED in check.events and not ({READY, MISSING, EXPOSED} & set(check.events)):
            screen_and_commit(vault, repository, check, exposure=exposure, due=str(entry["due"]),
                              dated_by=entry.get("dated_by"), clock=clock)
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
    showed, and its own checks' questions and solutions. ``unrecoverable``: items the lesson displayed whose
    content could not be read back; the screen refuses on any (fail closed)."""

    texts: tuple[str, ...]
    lineage: frozenset[str]
    check_prompts: tuple[str, ...]
    check_solutions: tuple[str, ...]
    unrecoverable: tuple[str, ...] = ()
    #: Where the inputs came from (:data:`FROM_JOURNAL`, :data:`FROM_CLOSE`, :data:`FROM_CLOSE_RECEIPT`), and the
    #: texts among ``texts`` that are not the lesson's own words (cited passages, served probes' questions, an item's
    #: question read back from the vault): both only feed the inputs' fingerprint (:func:`inputs_fingerprint`).
    source: str = ""
    material: tuple[str, ...] = ()


#: The screen's inputs read from the lesson's journal as it stands (a screen at serve).
FROM_JOURNAL = "journal"
#: Read from the journal by the lesson's close, recap included, and kept on its receipt.
FROM_CLOSE = "close"
#: Read back from the close's receipt (a question written after the close): frozen texts, current vault items.
FROM_CLOSE_RECEIPT = "close_receipt"
#: The fingerprint's own version: a change to what it covers is a new version, never comparable with an older one.
INPUTS_FINGERPRINT_VERSION = "screen_inputs_v1"


def inputs_fingerprint(payload: Mapping[str, Any], exposure: Exposure) -> dict[str, str]:
    """A versioned fingerprint of what a screen compared besides the lesson's own words: the candidate question (its
    sealed payload), the lineage of the items the lesson showed, its own checks' questions and solutions, the passage
    and probe material, and the items it could not read back, each as a content hash, with their digest and where
    the inputs came from. Hashes of ids and content only, never text. Two screens of a check with the same digest
    compared the same inputs, so a pass then a refusal between them was decided by the lesson's text alone."""

    import hashlib
    import json

    def digest(value: Any) -> str:
        return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:32]

    parts = {"candidate": digest(dict(payload)), "lineage": digest(sorted(exposure.lineage)),
             "comparator": digest([list(exposure.check_prompts), list(exposure.check_solutions)]),
             "material": digest(list(exposure.material)), "unrecoverable": digest(list(exposure.unrecoverable))}
    return {"version": INPUTS_FINGERPRINT_VERSION, "source": exposure.source or "unknown", **parts,
            "digest": digest(parts)}


def exposure_of(vault: Any, texts: Iterable[str], minted_items: Iterable[str], shown_items: Iterable[str], *,
                unrecoverable: Iterable[str] = (), source: str = "", material: Iterable[str] = ()) -> Exposure:
    from learnloop.delayed_checks import lineage

    shown = [vault.practice_items[i] for i in sorted(set(shown_items) | set(minted_items)) if i in vault.practice_items]
    minted = [vault.practice_items[i] for i in sorted(set(minted_items)) if i in vault.practice_items]
    return Exposure(texts=tuple(text for text in texts if text),
                    lineage=frozenset(set().union(*(lineage(item) for item in shown)) if shown else set()),
                    check_prompts=tuple(str(item.prompt or "") for item in minted),
                    check_solutions=tuple(_answer_text(item.expected_answer) for item in minted),
                    unrecoverable=tuple(sorted(str(item_id) for item_id in unrecoverable)),
                    source=source, material=tuple(text for text in material if text))


def _answer_text(value: Any) -> str:
    import json

    return value if isinstance(value, str) else json.dumps(value, sort_keys=True)


#: The gate when content the lesson displayed cannot be read back (a probe item gone): nothing can be judged.
UNRECOVERABLE_GATE = "displayed_content_unrecoverable"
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
       a shared object; both only make the screen stricter."""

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
    if exposure.unrecoverable:
        receipt["unrecoverable"] = list(exposure.unrecoverable)
        gate = UNRECOVERABLE_GATE
    elif overlap >= AUTO_PRIME_REVEAL_THRESHOLD or kin:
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
                      dated_by: Any = None, clock: Clock | None = None) -> str:
    """Screen the admitted question, read from its seal (this screen is one of the sealed store's three readers); on a
    pass its Check once commitment and ``ready``, else the check is ``missing`` with the gate and the question stays
    sealed for good (only a ``ready`` check is ever served). Returns the state."""

    with repository.atomic():
        # Read again under the write lock: a caller's check may be stale (a job retried across the close read it as
        # still being written, and the close screened it since). A check screened once is never screened again.
        current = check_of(repository, check.lesson_id, check.node_id, check.purpose)
        if current is None or {READY, MISSING, EXPOSED} & set(current.events):
            return current.recorded_state()[0] if current is not None else MISSING
        return _screen_and_commit(vault, repository, current, exposure=exposure, due=due, dated_by=dated_by,
                                  clock=clock)


def screen_at_serve(vault: Any, repository: Any, check: DelayedCheck, *, exposure: Exposure, turn: int, due: str,
                    dated_by: Any = None, clock: Clock | None = None) -> str:
    """A check a partial receipt committed, screened when it is served (module docstring), in the caller's write
    transaction: ``exposure`` is everything its lesson displayed up to its latest turn ``turn``. The screen is recorded
    with that turn (``lesson_delayed_screens``); a first pass makes the check ``ready`` (its commitment), a failure
    ``exposed`` with the gate. Returns the state. It never claims or publishes: the serving build alone does."""

    with repository.atomic():
        current = check_of(repository, check.lesson_id, check.node_id, check.purpose)
        if current is None or {MISSING, EXPOSED, SERVED} & set(current.events):
            return current.recorded_state()[0] if current is not None else MISSING
        return _screen_and_commit(vault, repository, current, exposure=exposure, due=due, dated_by=dated_by,
                                  clock=clock, at_turn=turn)


def _screen_and_commit(vault: Any, repository: Any, check: DelayedCheck, *, exposure: Exposure, due: str,
                       dated_by: Any, clock: Clock | None, at_turn: int | None = None) -> str:
    from learnloop.curriculum import commitments as C
    from learnloop.db.stores import lesson_delayed_sealed as sealed
    from learnloop.teacher.delayed import DEPTH_PRESET, VIA
    from learnloop.vault.models import PracticeItem

    item_id = check.item_id
    with repository.connection() as connection:
        content = sealed.sealed_content(connection, str(item_id)) if item_id else None
    if content is None:
        _write(repository, vault, lesson_id=check.lesson_id, node_id=check.node_id,
               learning_object_id=check.learning_object_id, event=MISSING, source=GENERATED, item_id=item_id,
               reason="question_lost", clock=clock)
        return MISSING
    item = PracticeItem.model_validate(content["payload"])
    gate, receipt = screen(item, exposure)
    # On every screen, passing or not, so a refusal can be compared with the check's latest pass. A fingerprint that
    # cannot be made leaves the receipt as it was: the screen's verdict never waits on it.
    from learnloop.attempts import check_end_records as CE

    inputs = CE.quietly(lambda: inputs_fingerprint(content["payload"], exposure))
    if inputs is not None:
        receipt = {**receipt, "inputs": inputs}
    if gate == UNRECOVERABLE_GATE:
        # Nothing could be compared, so nothing is decided and nothing is recorded: the check stays unserved and is
        # screened again (an unreadable item may be back by then). No screen row either: the rows are one per lesson
        # turn and append-only, so one written now would keep a later passing screen at the same turn from counting.
        return check.recorded_state()[0]
    if at_turn is not None:
        # Every screen at serve is its own record, with the lesson turn it read (the serving build publishes the
        # check only while that turn of its latest passing screen is still the lesson's latest).
        from learnloop.clock import utc_now_iso

        store.insert_delayed_screen(repository.connection(), lesson_id=check.lesson_id, node_id=check.node_id,
                                    item_id=item.id, turn=at_turn, verdict=gate or store.SCREEN_PASSED, screen=receipt,
                                    algorithm_version=vault.config.algorithms.algorithm_version,
                                    created_at=utc_now_iso(clock))
        if gate is not None:
            if _write(repository, vault, lesson_id=check.lesson_id, node_id=check.node_id,
                      learning_object_id=check.learning_object_id, event=EXPOSED, source=GENERATED, item_id=item.id,
                      commitment_id=check.commitment_id, due=check.due, reason=gate,
                      detail={"screen": receipt, "at": "serve"}, clock=clock):
                _record_screen_end(vault, repository, check, gate, receipt, event=EXPOSED, turn_read=at_turn)
            return EXPOSED
        if READY in check.events:
            return READY  # screened again: its record above is what the serving build reads
    if gate is not None:
        if _write(repository, vault, lesson_id=check.lesson_id, node_id=check.node_id,
                  learning_object_id=check.learning_object_id, event=MISSING, source=GENERATED, item_id=item.id,
                  reason=gate, detail={"screen": receipt}, clock=clock):
            _record_screen_end(vault, repository, check, gate, receipt, event=MISSING, turn_read=None)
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
               commitment_id=commitment.id, due=due, detail={"screen": receipt, "dated_by": dated_by}, clock=clock)
    return READY


def _record_screen_end(vault: Any, repository: Any, check: DelayedCheck, gate: str, receipt: Mapping[str, Any], *,
                       event: str, turn_read: int | None) -> None:
    """The record of a screen's refusal (``attempts.check_end_records``), in the end's transaction, at the end event's
    instant: the gate, the turn the screen read (at serve, the turn its screens row keeps; at the close, the lesson's
    latest turn as the screen ran, before the close's own last turns), the check's latest passing screen (its turn
    and its inputs' fingerprint, one row) and how the two fingerprints compare. Never raises: argument building
    included, all of it runs quietly."""

    from learnloop.attempts import check_end_records as CE
    from learnloop.scheduling.lesson_delayed import write_end

    def common() -> dict[str, Any]:
        return {"writer": CE.SCREEN_AT_SERVE if turn_read is not None else CE.SCREEN_AT_CLOSE, "gate": gate,
                "item_id": check.item_id, "lesson_id": check.lesson_id, "node_id": check.node_id,
                "learning_object_id": check.learning_object_id, "receipt": receipt,
                "algorithm_version": vault.config.algorithms.algorithm_version}

    def build() -> Any:
        import json

        with repository.connection() as connection:
            passing = connection.execute(
                "SELECT turn_seq, screen_json FROM lesson_delayed_screens WHERE lesson_id = ? AND node_id = ? "
                "AND purpose = 'retention' AND verdict = ? ORDER BY turn_seq DESC LIMIT 1",
                (check.lesson_id, check.node_id, store.SCREEN_PASSED)).fetchone()
            read = turn_read if turn_read is not None else int(connection.execute(
                "SELECT COALESCE(MAX(seq), 0) FROM lesson_turns WHERE lesson_id = ?", (check.lesson_id,)).fetchone()[0])
        passing_inputs = (json.loads(passing[1] or "{}").get("inputs") or {}) if passing is not None else {}
        return CE.screen_end(**common(), turn_read=read, last_passing_turn=passing[0] if passing is not None else None,
                             last_passing_inputs=passing_inputs)

    write_end(repository, check, event, build, lambda error: CE.screen_end(**common(), turn_read=turn_read,
                                                                           error=error))


# =============================================================================
# The job (a follow-up generation worker slot)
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


def deferred_commitment(repository: Any, lesson_id: str, node_id: str) -> dict[str, Any] | None:
    """The closed lesson's retention entry (its date) for a generated check whose question was written and that no
    screen has decided, else None. A closed lesson's written question is screened at its close or as soon as it is
    written, so such a check is one those screens could not compare (a served probe's item unreadable then): it is
    screened at serve, against the lesson's journal, as a partial receipt's check is."""

    from learnloop.algorithm_versions import open_lessons_on

    check = check_of(repository, lesson_id, node_id)
    if check is None or ADMITTED not in check.events or {READY, MISSING, EXPOSED, SERVED} & set(check.events):
        return None
    with repository.connection() as connection:
        lesson = store.lesson(connection, lesson_id) or {}
    # Only where screens at serve exist (a lesson opened at the open-lessons tag): below it a written question whose
    # job runs after its date is missing.
    if not lesson.get("closed_at") or not open_lessons_on(lesson.get("algorithm_version")):
        return None
    return receipt_entry(repository, lesson_id, node_id)


def partial_commitment(repository: Any, lesson_id: str, node_id: str) -> dict[str, Any] | None:
    """The node's retention entry (its date) when a partial receipt committed its check, else None: such a check
    is screened when it is served, never when its question is written or its lesson closes."""

    with repository.connection() as connection:
        partials = store.partial_receipts(connection, lesson_id)
    return next((dict(entry) for partial in partials for entry in partial["receipt"].get("delayed_checks") or ()
                 if entry.get("purpose") == PURPOSE and str(entry.get("node_id")) == str(node_id)), None)


def closed_exposure(vault: Any, receipt: Any) -> Exposure:
    """The closed lesson's screen inputs, as its close kept them on the receipt (never re-read from its journal)."""

    inputs = (receipt or {}).get("delayed_screen") or {}
    # An item the close could not read is unrecoverable only while it still cannot be read: back in the vault, its
    # solution and lineage join the comparison, and its question joins the texts (an older row recorded none).
    frozen = [str(item_id) for item_id in inputs.get("unrecoverable") or ()]
    back = [vault.practice_items[item_id] for item_id in frozen if item_id in vault.practice_items]
    returned = [str(item.prompt) for item in back if item.prompt]
    texts = [*(inputs.get("texts") or ()), *returned]
    return exposure_of(vault, texts, inputs.get("minted") or (), inputs.get("shown") or (),
                       unrecoverable=[item_id for item_id in frozen if item_id not in vault.practice_items],
                       source=FROM_CLOSE_RECEIPT, material=returned)


def closed_entry(repository: Any, lesson_id: str, node_id: str) -> tuple[Any, dict[str, Any] | None]:
    """The closed lesson's receipt and the node's retention entry, or (None, None) while the lesson is open."""

    with repository.connection() as connection:
        lesson = store.lesson(connection, lesson_id)
    receipt = lesson_receipt(repository, lesson_id) if lesson and lesson.get("closed_at") else None
    return receipt, (receipt_entry(repository, lesson_id, node_id) if receipt is not None else None)


__all__ = [
    "ADMISSION_VERSION", "ADMITTED", "ANSWERED", "BEING_WRITTEN", "CHECK_ATTEMPT_TYPES", "CHECK_MODE", "COMMITTED",
    "DECISION", "DRAW_VERSION", "DelayedCheck", "EXPOSED", "Exposure", "FROM_CLOSE", "FROM_CLOSE_RECEIPT",
    "FROM_JOURNAL", "INPUTS_FINGERPRINT_VERSION", "GENERATED", "MISSING", "PURPOSE", "READY",
    "REVEAL_JUDGE", "SCREEN_VERSION", "SERVED", "STATES", "VAULT", "VAULT_SHARE", "at_close", "check_of", "checks",
    "closed_entry", "closed_exposure",
    "commit_at_landing", "deferred_commitment", "exposure_of", "inputs_fingerprint", "lesson_receipt", "on", "parse_key", "partial_commitment", "past",
    "receipt_entry", "refuse", "screen", "screen_and_commit", "screen_at_serve", "source_draw", "state", "write_event",
]
