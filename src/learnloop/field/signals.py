"""Read-only interaction derivation. No model, evidence, or repository writes.

``interaction-signals-v1`` chooses a conservative 0.3 mass per subject/LO/UTC
day (D12 does not specify a number). ``interaction-signals-v2`` adds the
learner-text gap targets (available from when the gap was read, one per
attempt; read behind the sooner check's switch, :func:`learner_gap_targets`). Missing
timing is NOT evidence of help
before work: only an explicitly logged zero, or the practice screen's explicit
"no work yet" marker (``attempt_progress = "no_draft"``), qualifies.

A stuck answer (``mvp-0.13``) whose CURRENT grader reading (its
``stuck_reading`` judgment, blind or joint) describes confusion is one more
signal of the same kind: a ``stuck_confusion`` row on
the item's LO. It is already graded as an attempt, so it carries no outcome
and no mass (no double counting); it only blocks fast-track, like a confused
question.

RW2d (successor ``WORKBENCH_FIELD_SIGNALS_ALGORITHM_VERSION``, behind
``workbench.field_signals_enabled``): a mid-work workbench stuck step with
text and help asked for before the first step are two more zero-mass rows
(:mod:`learnloop.field.workbench_signals`), appended after this derivation so
every row it produces is unchanged. Below the tag or switched off they are
not read.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
import logging
import math
from typing import Any

from learnloop.attempts.stuck import stuck_answers
from learnloop.db.stores.reveal_verdicts import knowledge_for, watermarks
from learnloop.field.types import AttemptRow, SignalRow
from learnloop.field.workbench_signals import is_workbench_signal, load_workbench_signals
from learnloop.hint_window import ITEM_WINDOW_QUESTION_CONTEXTS, following_attempt, workbench_bound

#: v2: learner-text gap targets (implementation_handoffs §4) join the
#: derivation, each available from the gap's own read time (Codex review F6)
#: and at most one per attempt (F14).
SIGNAL_VERSION = "interaction-signals-v2"
DAILY_SIGNAL_MASS_CAP = 0.3
#: A named prerequisite gap's weak observation: the same mass a typed
#: prerequisite question carries (the daily cap still applies).
LEARNER_GAP_SIGNAL_MASS = 0.15
QUESTION_TYPES = frozenset({
    "prerequisite", "mechanism", "clarification", "strategy", "verification", "other",
})
# question_events.attempt_progress as the practice screen logs it: the learner
# had typed nothing when they asked ("no_draft") or had started a draft
# ("draft_started"). The screen logs elapsed time in fractional seconds, so an
# exact zero almost never holds; this marker is the explicit "no work yet".
ATTEMPT_PROGRESS_NO_WORK = "no_draft"
#: A stuck answer the grader read as describing confusion (mvp-0.13).
STUCK_CONFUSION_SIGNAL = "stuck_confusion"
#: A workbench-bound Reader question's attribution to the attempt its item
#: window gives it (RW1c fix round 5, R3): report strata only, never mass.
BOUND_QUESTION_SIGNAL = "bound_question"
logger = logging.getLogger(__name__)


def instant(value: str) -> datetime:
    """Normalize ISO timestamps, including legacy naive UTC values."""
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return result.replace(tzinfo=timezone.utc) if result.tzinfo is None else result.astimezone(timezone.utc)


def _list(value: Any) -> list[str]:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return []
    return list(dict.fromkeys(x for x in (value or []) if isinstance(x, str) and x)) if isinstance(value, (list, tuple)) else []


def normalize_question(event: Mapping[str, Any], *, reader: bool = False) -> dict[str, Any]:
    """Flatten logged reader payloads without inventing a type or LO mapping."""
    row = dict(event)
    payload = row.get("payload", row.get("payload_json")) or {}
    if isinstance(payload, str):
        payload = json.loads(payload)
    row = {**payload, **row}
    source = row.get("source_context") or row.get("source_context_json") or {}
    if isinstance(source, str):
        source = json.loads(source)
    if not (row.get("lo_ids") or row.get("lo_ids_json") or row.get("lo_id")):
        row["lo_ids"] = _list(source.get("candidate_learning_object_ids"))
    # Question-time facet -> LO mapping, persisted with the tutor's answer
    # (review F4) and grounded in the question's own item, note or declared
    # prerequisites (review F11). Immutable once logged; never today's facet
    # membership. Each mapped target carries its subject as of the question.
    mapping = source.get("facet_learning_object_ids")
    row["_question_time_facet_los"] = (
        {str(f): _list(los) for f, los in mapping.items()} if isinstance(mapping, Mapping) else {}
    )
    subjects = source.get("learning_object_subject_ids")
    row["_question_time_lo_subjects"] = (
        {str(lo): str(subject) for lo, subject in subjects.items() if isinstance(subject, str) and subject}
        if isinstance(subjects, Mapping) else {}
    )
    row["event_kind"] = "interaction_event" if reader or row.get("kind") == "learner_question_asked" else "question_event"
    row["context"] = row.get("context") or ("library" if row["event_kind"] == "interaction_event" else "")
    return row


def _question_time_targets(row: Mapping[str, Any], facets: Iterable[str]) -> list[str]:
    """LOs a logged facet mapped to when the question was asked (sorted)."""
    mapping = row.get("_question_time_facet_los") or {}
    return sorted({lo for facet in facets for lo in mapping.get(facet, ())})


def classification_input(event: Mapping[str, Any]) -> dict[str, Any]:
    """Whitelist question-time inputs; never include tutor answers/later grades.

    ``lo_ids`` are the logged targets: explicit LO ids, else the LOs the logged
    facets mapped to at question time. Empty means the LO mapping is missing.
    """
    row = normalize_question(event)
    facets = _list(row.get("facets_json", row.get("facets")))
    return {
        "id": row["id"], "event_kind": row["event_kind"],
        "question_md": row.get("question_md", ""),
        "context": row["context"],
        "question_type": row.get("question_type"),
        "facets": facets,
        "lo_ids": (
            _list(row.get("lo_ids_json", row.get("lo_ids")))
            or ([row["lo_id"]] if row.get("lo_id") else [])
            or _question_time_targets(row, facets)
        ),
        "source_id": row.get("source_id"),
        "extraction_id": row.get("extraction_id"),
        "span_id": row.get("span_id"),
    }


def input_hash(event: Mapping[str, Any]) -> str:
    return hashlib.sha256(json.dumps(classification_input(event), sort_keys=True).encode()).hexdigest()


def _facet_los(mapping: Mapping[str, Any], facet: str) -> tuple[str, ...]:
    value = mapping.get(facet, ())
    return (value,) if isinstance(value, str) else tuple(value)


def derive_interaction_signals(
    question_events: Iterable[Mapping[str, Any]],
    interaction_events: Iterable[Mapping[str, Any]],
    attempts: Iterable[AttemptRow],
    *,
    facet_to_lo: Mapping[str, str | tuple[str, ...]],
    cached_classifications: Iterable[Mapping[str, Any]] = (),
    daily_mass_cap: float = DAILY_SIGNAL_MASS_CAP,
    lo_to_subject: Mapping[str, str] | None = None,
    diagnostics: dict[str, Any] | None = None,
    stuck_confusions: Iterable[Mapping[str, Any]] = (),
    learner_gaps: Iterable[Mapping[str, Any]] = (),
) -> tuple[SignalRow, ...]:
    """Derive immutable rows using logged data and already-paid classifications.

    ``learner_gaps`` are learner-text gap rows with a prerequisite target
    (implementation_handoffs §4): the target the tutor named and a judge
    matched, persisted with its subject when the gap was read. A tutor
    question's gap target replaces its grounded facet mapping (a weak
    ``prerequisite`` observation on that LO), observed no earlier than the
    gap was read (like a paid classification: never back-dated to the
    question). A stuck answer's or a diagnosis's gap adds one, at most one per
    attempt: the first read (its stuck text and its diagnosis are the same
    answer). Without one, the grounded rule applies.

    Classifications supply ONLY missing fields. Their availability is their
    creation time, not the historical question time. Feedback dependent on a
    correct grade is available no earlier than that grade. Prerequisite targets
    come from mapped question facets, never from the item's own LO by fallback.
    Multi-target questions split one question's mass across their target LOs.
    ``facet_to_lo`` may contain only immutable historical mapping evidence,
    never current vault membership. Explicit targets override facet mappings.
    ``lo_to_subject`` is retained for compatibility but cannot retarget history.
    ``stuck_confusions`` are :func:`learnloop.attempts.stuck.stuck_answers`
    rows; each one whose current reading describes confusion becomes a
    ``stuck_confusion`` row on the attempt's own LO, available once the
    reading existed, with no outcome and no mass.
    """
    if not math.isfinite(daily_mass_cap) or daily_mass_cap < 0:
        raise ValueError("daily_mass_cap must be finite and nonnegative")
    attempts = tuple(attempts)
    by_attempt = {a.attempt_id: a for a in attempts}
    cache: dict[tuple[str, str, str], Mapping[str, Any]] = {}
    for raw in sorted(cached_classifications, key=lambda c: (instant(c["created_at"]), c["id"])):
        c = dict(raw)
        kind = "question_event" if c.get("question_event_id") else "interaction_event"
        event_id = c.get("question_event_id") or c.get("interaction_event_id")
        # First paid proposal is the historical input. A later rerun/model
        # must not retroactively replace what was available to an earlier arm.
        cache.setdefault((kind, event_id, c["input_hash"]), c)
    events = [normalize_question(e) for e in question_events]
    events += [normalize_question(e, reader=True) for e in interaction_events if e["kind"] == "learner_question_asked"]
    signals: list[SignalRow] = []
    question_gaps: dict[str, Mapping[str, Any]] = {}
    answer_gaps: set[str] = set()
    for gap in sorted(learner_gaps, key=lambda g: (instant(str(g["created_at"])), str(g["id"]))):
        if gap.get("source_kind") == "tutor_question":
            question_gaps[str(gap["source_id"])] = gap
            continue
        if gap.get("attempt_id"):
            # One answer, one observation (field §3.1: no double counting).
            if str(gap["attempt_id"]) in answer_gaps:
                continue
            answer_gaps.add(str(gap["attempt_id"]))
        signals.append(SignalRow(
            signal_id=f"learner_gap:{gap['id']}", lo_id=str(gap["target_id"]),
            observed_at=str(gap["created_at"]), signal_type="prerequisite", outcome=0.0,
            effective_mass=LEARNER_GAP_SIGNAL_MASS, subject_id=str(gap.get("target_subject_id") or "default"),
            attempt_id=gap.get("attempt_id"),
        ))
    unmapped = 0
    for event in events:
        event_id = event["id"]
        kind = event["event_kind"]
        observed = event.get("received_at") or event["created_at"]
        logged_at = observed
        qtype = event.get("question_type")
        no_work_yet = _logged_no_work_yet(event)
        # The question-time assistance row reads logged facts only: the logged
        # type, never a gap read later (re-review F2) nor a paid classification.
        logged_before = no_work_yet and (
            bool(event.get("hint_equivalent")) or qtype in {"prerequisite", "mechanism", "clarification", "strategy"}
        )
        gap = question_gaps.get(str(event_id)) if kind == "question_event" else None
        if gap is not None:
            # The tutor named the gap and a judge matched it: the question's
            # target, with its subject as of the question (F4 contract).
            event = {**event, "lo_ids": [str(gap["target_id"])],
                     "_question_time_lo_subjects": {
                         **event["_question_time_lo_subjects"],
                         str(gap["target_id"]): str(gap.get("target_subject_id") or "default"),
                     }}
            qtype = "prerequisite"
            # Read (and possibly judged) after the question: available from
            # then, never back-dated (F6).
            observed = max((observed, str(gap["created_at"])), key=instant)
        facets = _list(event.get("facets_json", event.get("facets")))
        los = _list(event.get("lo_ids_json", event.get("lo_ids")))
        if event.get("lo_id"):
            los.append(event["lo_id"])
        if not los:
            # Logged facets resolve through the mapping persisted at question
            # time; only an unresolved mapping is left to a paid classification.
            los = _question_time_targets(event, facets)
        lookup = {**facet_to_lo, **event["_question_time_facet_los"]}
        classification = cache.get((kind, event_id, event.get("_classification_input_hash") or input_hash(event)))
        if classification and (not qtype or not los):
            qtype = qtype or classification["question_type"]
            if not los:
                facets = facets or _list(classification["facets_json"])
                los = _list(classification["lo_ids_json"])
            observed = max((observed, classification["created_at"]), key=instant)
        los = sorted(set(los) if los else {lo for f in facets for lo in _facet_los(lookup, f)})
        if not los:
            unmapped += 1
        attempt = by_attempt.get(event.get("attempt_id"))
        help_requested = bool(event.get("hint_equivalent")) or qtype in {
            "prerequisite", "mechanism", "clarification", "strategy",
        }
        before = help_requested and no_work_yet
        leak = bool(event.get("leak_suspected") or event.get("answer_revealed"))
        verdict = event.get("_reveal_verdict")
        if verdict is not None and attempt is not None and verdict[1] <= verdict[2].get(attempt.attempt_id, 0):
            # The reply's reveal verdict, when the attempt it is linked to recorded knowing it (by sequence, never a
            # clock), says whether it gave the answer away; with none, the stored 0.8 flag.
            leak = bool(verdict[0] or event.get("answer_revealed"))
        if attempt is not None and event.get("context") == "practice" and (
            leak or logged_before or event.get("hint_equivalent")
        ):
            # Explicit pre-result provenance survives coarse timestamp ties.
            # Only logged facts belong here, never a later paid classification.
            signals.append(SignalRow(
                signal_id=f"{kind}:{event_id}:assistance", lo_id=attempt.lo_id,
                observed_at=logged_at, signal_type="practice_assistance",
                subject_id=attempt.features.subject_id, attempt_id=attempt.attempt_id,
                help_before_work=logged_before,
                leak_suspected=leak,
            ))
        outcome, mass = None, 0.0
        signal_type = qtype or "unclassified"
        if qtype == "prerequisite":
            outcome, mass = 0.0, 0.15
        elif qtype in {"mechanism", "clarification"}:
            if event.get("context") == "feedback" and attempt is not None and attempt.outcome == 1:
                outcome, mass = 0.5, 0.1
                observed = max((observed, attempt.observed_at), key=instant)
            elif event.get("context") in {"library", "reader"}:
                signal_type = "reader_confusion"
        elif qtype == "strategy" and before:
            signal_type = "hint"
        # Preserve assistance/leak telemetry even when there is no target
        # classification. This is not a prerequisite mapping fallback.
        if not los and attempt is not None and (before or leak or event.get("hint_equivalent")):
            los = [attempt.lo_id]
            outcome, mass = None, 0.0
        for lo in los:
            signals.append(SignalRow(
                signal_id=f"{kind}:{event_id}:{lo}", lo_id=lo,
                observed_at=observed, signal_type=signal_type, outcome=outcome,
                effective_mass=mass / len(los),
                subject_id=_target_subject(event, lo, attempt),
                facet_id=next((f for f in facets if lo in _facet_los(lookup, f)), None),
                attempt_id=event.get("attempt_id"), help_before_work=before,
                leak_suspected=leak,
            ))
        window = by_attempt.get(event.get("_window_attempt_id"))
        if window is not None:
            # RW1c fix round 5 (R3): a bound Reader question precedes the
            # attempt its item window gives it (``_link_practice_questions``),
            # whatever the cold practice row's flag. Attribution only: no
            # outcome, no mass, no attempt link (so coldness and assistance
            # are unchanged) and a type that blocks nothing. Always emitted
            # (fix round 6, R2): the question's own row on the same LO may
            # carry another subject (none was recorded with the question), so
            # it does not attribute; this row carries the attempt's.
            signals.append(SignalRow(
                signal_id=f"{kind}:{event_id}:window:{window.attempt_id}", lo_id=window.lo_id,
                observed_at=logged_at, signal_type=BOUND_QUESTION_SIGNAL,
                subject_id=window.features.subject_id,
            ))
    for attempt in attempts:
        if attempt.hints_used > 0:
            before = attempt.help_before_work or any(
                s.attempt_id == attempt.attempt_id and s.help_before_work
                and _available_for_attempt(s, attempt) for s in signals
            )
            outcome = min(attempt.outcome, max(0.2, 1.0 - 0.2 * attempt.hints_used))
            if before:
                outcome = min(outcome, 0.3)
            signals.append(SignalRow(
                signal_id=f"hint:{attempt.attempt_id}", lo_id=attempt.lo_id,
                observed_at=attempt.observed_at, signal_type="hint", outcome=outcome,
                subject_id=attempt.features.subject_id, attempt_id=attempt.attempt_id,
                help_before_work=before,
            ))
    stuck_rows = 0
    for stuck in stuck_confusions:
        if not stuck.get("describes_confusion"):
            continue
        stuck_rows += 1
        observed = max(
            (str(stuck["created_at"]), str(stuck.get("graded_at") or stuck["created_at"])),
            key=instant,
        )
        signals.append(SignalRow(
            signal_id=f"stuck:{stuck['attempt_id']}", lo_id=str(stuck["learning_object_id"]),
            observed_at=observed, signal_type=STUCK_CONFUSION_SIGNAL,
            subject_id=str(stuck.get("subject_id") or "default"),
            attempt_id=str(stuck["attempt_id"]),
        ))
    used: dict[tuple[str, str, str], float] = defaultdict(float)
    result = []
    for signal in sorted(signals, key=lambda s: (instant(s.observed_at), s.signal_id)):
        key = signal.subject_id, signal.lo_id, instant(signal.observed_at).date().isoformat()
        mass = min(signal.effective_mass, max(0.0, daily_mass_cap - used[key]))
        used[key] += mass
        result.append(replace(signal, effective_mass=mass))
    logger.info(
        "Interaction mapping: %d questions, %d unmapped", len(events), unmapped,
        extra={"interaction_questions": len(events), "interaction_unmapped": unmapped},
    )
    if diagnostics is not None:
        diagnostics.update(
            version=SIGNAL_VERSION, questions=len(events), unmapped_questions=unmapped,
            signal_rows=len(result), weak_observations=sum(s.effective_mass > 0 for s in result),
            cache_entries_considered=len(cache), daily_mass_cap=daily_mass_cap,
            stuck_confusion_rows=stuck_rows,
        )
    return tuple(result)


def _logged_no_work_yet(event: Mapping[str, Any]) -> bool:
    """A practice question logged as asked before any work (spec §3.1).

    Only explicit logging counts: an exact zero ``seconds_into_attempt`` or the
    practice screen's ``no_draft`` marker. Missing or late timing does not."""
    return event.get("context") == "practice" and (
        event.get("seconds_into_attempt") == 0
        or event.get("attempt_progress") == ATTEMPT_PROGRESS_NO_WORK
    )


def _target_subject(event: Mapping[str, Any], lo: str, attempt: AttemptRow | None) -> str:
    """A mapped target keeps its own subject, not the asking item's (review F11).

    The linked attempt's own LO keeps the attempt's subject, so its rows meet the
    attempt rows. Another target uses the subject recorded with the question's
    mapping. Without one (an explicit or classifier-supplied LO), the logged
    fallback is unchanged: the linked attempt's subject, else the event's own.
    """
    if attempt is not None and lo == attempt.lo_id:
        return attempt.features.subject_id
    recorded = event["_question_time_lo_subjects"].get(lo)
    if recorded:
        return recorded
    return attempt.features.subject_id if attempt else (
        event.get("learner_subject_id") or event.get("subject_id") or "default"
    )


def load_interaction_signals(
    connection: Any, vault: Any, attempts: Iterable[AttemptRow],
    *, diagnostics: dict[str, Any] | None = None, include_workbench: bool = True,
) -> tuple[SignalRow, ...]:
    """Read logged mappings and paid outputs, never today's authored model.

    Current facets, aliases, subjects and source provenance are mutable, even
    when an object's updated_at predates an event. Without an immutable mapping
    snapshot they cannot resolve historical questions. Unmapped questions are
    counted in the derivation log, not guessed from present-day content.

    At the RW2d successor with its switch on, the workbench's rows
    (:func:`learnloop.field.workbench_signals.load_workbench_signals`) are
    merged in after the derivation, which never sees them, so every row it
    produces is the predecessor's; the predecessor's output is exactly the
    result without :func:`is_workbench_signal` rows. ``include_workbench``
    false leaves them out (a rebuild never reads the workbench tables; the
    rows it reads, ``enrich_attempts``'s, do not depend on them).
    """
    def rows(table: str) -> list[dict[str, Any]]:
        cursor = connection.execute(f"SELECT * FROM {table}")
        names = [c[0] for c in cursor.description]
        return [dict(zip(names, row, strict=True)) for row in cursor]

    questions = _link_practice_questions(connection, rows("question_events"))
    if knowledge_for(getattr(getattr(getattr(vault, "config", None), "algorithms", None), "algorithm_version",
                             None)).reads:
        known = watermarks(connection)
        verdicts = {str(row[0]): (bool(row[1]), int(row[2]), known) for row in connection.execute(
            "SELECT display_id, gave_away_answer, seq FROM reveal_verdicts WHERE status = 'ok' AND key_stated = 0 "
            "AND display_kind = 'tutor_answer'")}
        if verdicts:
            questions = [{**question, "_reveal_verdict": verdicts.get(str(question.get("id")))}
                         if str(question.get("id")) in verdicts else question for question in questions]
    readers = [r for r in rows("interaction_events") if r["kind"] == "learner_question_asked"]
    # Read-only reports also open pre-classifier vaults; never migrate them just
    # to discover that no paid classifications are available.
    has_cache = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='question_classifications'"
    ).fetchone()
    cached = rows("question_classifications") if has_cache else ()
    derived = derive_interaction_signals(
        questions, readers, attempts,
        facet_to_lo={}, cached_classifications=cached, diagnostics=diagnostics,
        # mvp-0.13: graded stuck answers the grader read as confusion. Read
        # from the persisted flag and the reading's judgment, never config.
        stuck_confusions=stuck_answers(connection),
        learner_gaps=learner_gap_targets(connection, vault),
    )
    workbench = load_workbench_signals(connection, vault, diagnostics=diagnostics) if include_workbench else ()
    if not workbench:
        return derived
    # Zero mass: the daily cap the derivation applied is unchanged by them.
    return tuple(sorted((*derived, *workbench), key=lambda s: (instant(s.observed_at), s.signal_id)))


def learner_gap_targets(connection: Any, vault: Any) -> list[dict[str, Any]]:
    """Prerequisite gap targets the pipeline persisted (the learner-text gap successor, mvp-0.16).

    A target is a weak ``prerequisite`` observation on its LO, and placement's
    fast-track rule reads these signals (``placement.signals``), so it changes
    what is served: it belongs to the learner-text gap successor. It is read
    only with the pipeline (``learner_text_gaps.enabled``) and the
    successor's kill switch (``learner_text_gaps.sooner_check_enabled``) on.
    Switched off, or for a vault with no config to read, the F11 grounded rule
    applies exactly as at mvp-0.15. Undone creations are left out, and so are gaps
    read from a source whose gaps stay content only
    (``NON_SERVING_SOURCE_KINDS``: a missed active-reading answer, RW1b review
    F1), which has no successor to change serving.
    """

    from learnloop.diagnosis.text_gaps.contract import NON_SERVING_SOURCE_KINDS

    section = getattr(getattr(vault, "config", None), "learner_text_gaps", None)
    if section is None or not (section.enabled and section.sooner_check_enabled):
        return []
    if connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='learner_text_gaps'"
    ).fetchone() is None:
        return []
    cursor = connection.execute(
        f"""
        SELECT g.id, g.source_kind, g.source_id, g.attempt_id, g.target_id, g.target_subject_id, g.created_at
          FROM learner_text_gaps g
         WHERE g.kind = 'prerequisite' AND g.target_kind = 'learning_object' AND g.target_id IS NOT NULL
           AND g.action IN ('matched_prerequisite', 'created_prerequisite')
           AND g.source_kind NOT IN ({",".join("?" for _ in NON_SERVING_SOURCE_KINDS)})
           AND NOT EXISTS (SELECT 1 FROM learner_text_gap_reversals r
                            WHERE r.gap_id = g.id AND r.reversal = 'undo_creation')
         ORDER BY g.created_at, g.id
        """,
        NON_SERVING_SOURCE_KINDS,
    )
    names = [column[0] for column in cursor.description]
    return [dict(zip(names, row, strict=True)) for row in cursor]


def _link_practice_questions(connection: Any, questions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Link a practice-screen question to the attempt it preceded (review F5).

    The practice screen asks before the attempt exists, so its row carries the
    item and session but no ``attempt_id``. Submission counts such a question
    as a hint equivalent of the NEXT attempt on the item when that attempt is
    in the question's session (``tutor_qa.hint_equivalents_for_submission``:
    after the previous attempt on the item, at or before this one). The same
    window over the two immutable ledgers supplies the link here
    (``hint_window.following_attempt``, the count's own session rule).
    Explicit links and other contexts are left as logged.

    A Reader question a workbench session bound to the item (RW1c; a context
    in ``hint_window.ITEM_WINDOW_QUESTION_CONTEXTS``) is found the same way,
    in the item's window whatever its session, but recorded apart, as
    ``_window_attempt_id`` (fix round 5, R3): it attributes the question to
    that attempt for the report's question strata only. Its ``attempt_id``
    stays as logged, so it changes neither the attempt's coldness nor its
    assistance (the hint is counted by the submit, ``hints_used``).
    """
    pending = [
        q for q in questions
        if not q.get("attempt_id") and q.get("practice_item_id") and (
            q.get("context") == "practice" or q.get("context") in ITEM_WINDOW_QUESTION_CONTEXTS)
    ]
    if not pending or connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='practice_attempts'"
    ).fetchone() is None:
        return questions
    by_item: dict[str, list[tuple[datetime, str, str | None]]] = defaultdict(list)
    for attempt_id, item_id, session_id, created_at in connection.execute(
        "SELECT id, practice_item_id, session_id, created_at FROM practice_attempts"
    ):
        by_item[item_id].append((instant(created_at), attempt_id, session_id))
    for attempts in by_item.values():
        attempts.sort()
    pending_ids = {id(q) for q in pending}
    linked = []
    for question in questions:
        if id(question) in pending_ids:
            following = following_attempt(
                instant(question["created_at"]), context=question.get("context"),
                question_session_id=question.get("session_id"),
                attempts=by_item.get(question["practice_item_id"], ()),
                # Codex re-review F13: a workbench-bound practice question
                # is the item window's, as the submit counts it.
                bound=workbench_bound(question.get("source_context_json", question.get("source_context"))),
            )
            if following is not None:
                key = "attempt_id" if question.get("context") == "practice" else "_window_attempt_id"
                question = {**question, key: following}
        linked.append(question)
    return linked


def _available_for_attempt(signal: SignalRow, attempt: AttemptRow) -> bool:
    """At tied timestamps only linked, logged practice assistance precedes the result."""
    observed, completed = instant(signal.observed_at), instant(attempt.observed_at)
    return observed < completed or (
        observed == completed and signal.attempt_id == attempt.attempt_id
        and signal.signal_type == "practice_assistance"
    )


def enrich_attempts(attempts: Iterable[AttemptRow], signals: Iterable[SignalRow]) -> tuple[AttemptRow, ...]:
    """Add predictor-only covariates without future-question leakage.

    Grade-time hint counts are an outcome covariate, not a prediction feature.
    Only linked, already-available signals change this attempt's assistance and
    cold flags. Questions on the same LO can mark the chronological split.
    """
    signals = tuple(signals)
    result = []
    for attempt in attempts:
        available = [s for s in signals if _available_for_attempt(s, attempt)]
        prior = [s for s in available if s.lo_id == attempt.lo_id and s.subject_id == attempt.features.subject_id]
        linked = [s for s in available if s.attempt_id == attempt.attempt_id]
        leaked = any(s.leak_suspected for s in linked)
        result.append(replace(
            attempt,
            features=replace(attempt.features, cold=False) if leaked else attempt.features,
            # A suspected answer leak also voids the strict memory coldness.
            retrieval_cold=attempt.retrieval_cold and not leaked,
            help_before_work=attempt.help_before_work or any(s.help_before_work for s in linked),
            # A stuck answer is an attempt, not a question: it never marks a
            # later attempt as preceded by one (report strata stay as before).
            # Nor does RW2d's workbench row (a step or a help request, linked
            # to no attempt): it routes, it never changes an attempt's row.
            preceded_by_question=attempt.preceded_by_question or any(
                not s.signal_id.startswith(("hint:", "stuck:")) and not is_workbench_signal(s) for s in prior
            ),
        ))
    return tuple(result)


# Help or confusion on an LO: it is taught first and never fast-tracked on early
# answers alone (spec §3.1). Curiosity (`other`, `verification`) never blocks.
# A stuck answer that says what is confusing (mvp-0.13) is confusion too.
FAST_TRACK_BLOCKING_TYPES = frozenset({
    "prerequisite", "mechanism", "clarification", "strategy", "reader_confusion", "hint",
    STUCK_CONFUSION_SIGNAL,
})


def blocks_fast_track(signal: SignalRow) -> bool:
    """The one report-2 blocking rule, shared by the harness and the helper below."""
    return bool(
        signal.help_before_work or signal.leak_suspected
        or signal.signal_type in FAST_TRACK_BLOCKING_TYPES
    )


def confusion_blocks_fast_track(
    signals: Iterable[SignalRow], *, lo_id: str, as_of: str,
    subject_id: str = "default", self_report_known: bool = False,
) -> bool:
    """Pure report-2 eligibility only; does not implement or mutate F2 routing."""
    if self_report_known:
        return False
    return any(
        s.lo_id == lo_id and s.subject_id == subject_id
        and instant(s.observed_at) <= instant(as_of)
        and blocks_fast_track(s)
        for s in signals
    )
