"""The learner-text gap queue: one job per learner text, run off the request path.

A tutor answer, an applied live diagnosis and a recorded stuck answer each
enqueue a job (idempotent per source); the sidecar's post-attempt worker
drains them in its ``gaps`` slot and ``learnloop gaps run`` drains them from
the CLI (with a dry run). Leases are fenced like the post-attempt queue: a
worker whose lease was re-claimed publishes nothing. A job that fails is
retried with backoff up to :data:`MAX_ATTEMPTS` (``retry_later``: the drain
goes on to the next text, re-review F3); after that its learner text is
logged as ``failed`` (no target: the grounded rule applies).

A spend stop never finalizes a text (Codex review F2): under a command's
shared budget the job is released with its attempt refunded and the run
stops; the next run reads it. On the live path (one budget per text) the
daily cap ``learner_text_gaps.max_calls_per_day`` (F12) defers jobs to the
next UTC day once the pipeline's calls today reach it.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from contextlib import closing, nullcontext
from dataclasses import dataclass
from datetime import timedelta
import logging
from pathlib import Path
from typing import Any

from learnloop.ai.errors import AIInterrupted
from learnloop.ai.execution import gate_model_requests
from learnloop.clock import Clock, parse_utc, utc_now_iso
from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop.db.stores import learner_gaps as store
from learnloop.db.writer_fence import writing_under
from learnloop.substrate.passage_spans import write_through_gap
from learnloop.db.stores import provenance as decision_store
from learnloop.diagnosis.text_gaps.contract import (
    NOTE_SOURCE_KINDS,
    NOTE_UNCHECKPOINTED_FIELDS,
    LearnerText,
)
from learnloop.diagnosis.text_gaps.judges import TextBudget
from learnloop.diagnosis.text_gaps.pipeline import (
    NoteReadingStopped,
    PipelineClients,
    ReadingDeferred,
    failed_row,
    process_learner_text,
)
from learnloop.diagnosis.text_gaps.sources import (
    SourceWithheld,
    StuckTextSource,
    attempt_grade_held,
    figures_enabled,
    is_figure_prediction,
    formative_row,
    learner_note_ids,
    learner_notes_enabled,
    hint_feedback_ids,
    hint_feedback_row,
    learner_text,
    missed_formative_ids,
    stuck_text_for,
    stuck_texts,
    workbench_text_ids,
    workbench_text_row,
)
from learnloop.figure_admission import FiguresChanged, FiguresGate, text_key
from learnloop.vault.loader import load_vault
from learnloop.vault.models import LoadedVault

LOG = logging.getLogger(__name__)

#: A creation (draft, vault writes, the seed's promotion) can take minutes.
LEASE_SECONDS = 1_800
MAX_ATTEMPTS = 3
BACKOFF_SECONDS = 60


@dataclass
class GapJobOutcome:
    job_id: str
    source_kind: str
    source_id: str
    #: done | skipped | retry_later (this text backs off; the run goes on) |
    #: deferred (a spend stop or the daily cap: the run stops) | released
    #: (``cancelled``: the worker stopped; the run stops) | failed | lease_lost
    state: str
    gap_id: str | None = None
    action: str | None = None
    error: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {"job_id": self.job_id, "source_kind": self.source_kind, "source_id": self.source_id,
                "state": self.state, "gap_id": self.gap_id, "action": self.action, "error": self.error}


def pipeline_enabled(vault: LoadedVault) -> bool:
    return bool(vault.config.learner_text_gaps.enabled)


def enqueue(repository: Repository, *, source_kind: str, source_id: str, clock: Clock | None = None) -> str | None:
    with repository.atomic():
        return store.enqueue_job(repository.connection(), source_kind=source_kind, source_id=source_id,
                                 now=utc_now_iso(clock))


def enqueue_lesson_gap(vault: LoadedVault, repository: Repository, source_id: str, *,
                       clock: Clock | None = None) -> str | None:
    """Teacher TE2 (spec_teacher_v1 §11.7): a teacher's ``propose_gap`` (its ``lesson_turns`` entry) queued with
    ``source_kind = 'lesson'`` (switch on only); idempotent per entry."""

    if not pipeline_enabled(vault):
        return None
    return enqueue(repository, source_kind="lesson", source_id=source_id, clock=clock)


def enqueue_tutor_question(vault: LoadedVault, repository: Repository, event_id: str, *,
                           clock: Clock | None = None) -> str | None:
    """After the tutor answered: queue the question (switch on only)."""

    if not pipeline_enabled(vault):
        return None
    return enqueue(repository, source_kind="tutor_question", source_id=event_id, clock=clock)


def enqueue_after_diagnosis(
    vault: LoadedVault, repository: Repository, *, attempt_id: str, diagnosis: Mapping[str, Any],
    clock: Clock | None = None,
) -> list[str]:
    """After a live diagnosis is applied: queue it.

    A stuck answer is queued when it is recorded (:func:`enqueue_stuck_answer`),
    whether or not it is ever diagnosed (Codex review F8). A diagnosis of a
    grade the proofs route check holds for review (mvp-0.17) is not queued: it
    would be read as a wrong answer, and nothing validated the grade.
    """

    if not pipeline_enabled(vault):
        return []
    if attempt_grade_held(repository, attempt_id):
        return []
    queued: list[str] = []
    if diagnosis.get("mode", "live") == "live" and diagnosis.get("id") and diagnosis.get("status", "completed") == "completed":
        job = enqueue(repository, source_kind="diagnosis", source_id=str(diagnosis["id"]), clock=clock)
        if job:
            queued.append(job)
    return queued


def enqueue_stuck_answer(
    vault: LoadedVault, repository: Repository, *, attempt_id: str, clock: Clock | None = None,
    stuck_source: StuckTextSource | None = None,
) -> str | None:
    """When an attempt is recorded: queue it if it is a non-empty stuck answer.

    Read through the stuck marker (:class:`StuckTextSource`), for every
    stuck answer with text: graded right or wrong, diagnosed or not, with the
    split on or off (F8). Before ``practice/stuck-prompt`` merges the default
    source has no stuck answers, so this queues nothing.
    """

    if not pipeline_enabled(vault):
        return None
    if stuck_text_for(repository, attempt_id, stuck_source) is None:
        return None
    return enqueue(repository, source_kind="stuck_answer", source_id=attempt_id, clock=clock)


def enqueue_reader_formative(
    vault: LoadedVault, repository: Repository, *, question_id: str, clock: Clock | None = None,
) -> str | None:
    """RW1b: a missed next-step, why-step or assumption answer (``reader_formative``).

    Queued only with the pipeline (``learner_text_gaps.enabled``) and the
    Reader's switch (``reader_formative.enabled``) on, and only for a missed
    answer the learner wrote (:func:`~.sources.formative_row`); a match, or a
    "show me" with no answer, queues nothing. Idempotent per question."""

    if not pipeline_enabled(vault):
        return None
    if not bool(getattr(getattr(vault.config, "reader_formative", None), "enabled", False)):
        return None
    if formative_row(repository, question_id) is None:
        return None
    return enqueue(repository, source_kind="reader_formative", source_id=question_id, clock=clock)


def enqueue_figure_prediction(
    vault: LoadedVault, repository: Repository, *, prediction_id: str, clock: Clock | None = None,
) -> str | None:
    """Reader RW5a: a missed figure prediction (its answer and "what
    changed?" text) as a ``reader_formative`` text, on RW1b's rule: only with
    ``learner_text_gaps.enabled`` and ``reader_formative.enabled`` on, only a
    missed one with an answer; a matched prediction queues nothing.
    Idempotent per prediction (its "what changed?": :func:`enqueue_figure_explanation`)."""

    if not figures_enabled(vault):
        return None  # figures off: nothing figure-derived is queued (fix round 4)
    return enqueue_reader_formative(vault, repository, question_id=prediction_id, clock=clock)


def enqueue_figure_explanation(
    vault: LoadedVault, repository: Repository, *, prediction_id: str, clock: Clock | None = None,
) -> str | None:
    """RW5a: a missed figure prediction's "what changed?", once written.

    While the prediction's own job is still queued, nothing more is queued:
    its reading reads the text as it is then, explanation included. Once
    that reading has started or finished (or never had a job), the
    explanation is its own text, ``<prediction id>`` +
    :data:`~.figure_inputs.FIGURE_EXPLANATION_SUFFIX` (the answer with the
    explanation): a later reading that may name or clear a different gap,
    the earlier one kept as it was read (Codex review F5). Same switches as
    the prediction."""

    from learnloop.diagnosis.text_gaps.figure_inputs import FIGURE_EXPLANATION_SUFFIX

    if not pipeline_enabled(vault) or not figures_enabled(vault):
        return None
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        job = store.job_for_source(connection, "reader_formative", prediction_id)
        read = store.gap_for_source(connection, "reader_formative", prediction_id)
    if job is None and read is None:
        return enqueue_figure_prediction(vault, repository, prediction_id=prediction_id, clock=clock)
    if job is not None and job.get("state") == "queued" and not _reading_checkpointed(job):
        return None
    if job is not None and ((job.get("payload") or {}).get("markers") or {}).get("explanation_read") is True:
        return None
    return enqueue_reader_formative(vault, repository, question_id=prediction_id + FIGURE_EXPLANATION_SUFFIX,
                                    clock=clock)


def enqueue_hint_feedback(
    vault: LoadedVault, repository: Repository, *, assist_id: str, clock: Clock | None = None,
) -> str | None:
    """Adaptive hints H2b: text written back to a hint on the practice screen
    (``hint_feedback``): a "doesn't connect" reply's text or an answer to a
    discriminating question, queued when its ``help_assists`` row is written,
    so a gap named mid-attempt can join the next hint's rivals (spec §9).

    Queued only with the pipeline (``learner_text_gaps.enabled``) and
    adaptive hints (``hints.adaptive_enabled``) on, and only for a row with
    text (:func:`~.sources.hint_feedback_row`); an empty reply queues
    nothing. Idempotent per row."""

    if not hint_feedback_enabled(vault):
        return None
    if hint_feedback_row(repository, assist_id) is None:
        return None
    return enqueue(repository, source_kind="hint_feedback", source_id=assist_id, clock=clock)


def enqueue_workbench_text(
    vault: LoadedVault, repository: Repository, *, source_id: str, clock: Clock | None = None,
) -> str | None:
    """Reader workbench RW2b (spec §5.2 "in-session updates", §5.6): text the
    learner wrote while working in steps (``workbench_text``), queued when it
    is written or sent: a reply or a discriminating answer when its row is
    written, a stuck step's newest version when Help, Check, Leave or Submit
    sends it. Queued only with the pipeline (``learner_text_gaps.enabled``)
    and the workbench's help (``workbench.help_enabled``) on, and only for a
    text (:func:`~.sources.workbench_text_row`). Idempotent per source."""

    if not workbench_text_enabled(vault):
        return None
    if workbench_text_row(repository, source_id) is None:
        return None
    return enqueue(repository, source_kind="workbench_text", source_id=source_id, clock=clock)


def workbench_text_enabled(vault: LoadedVault) -> bool:
    section = getattr(vault.config, "workbench", None)
    return pipeline_enabled(vault) and bool(getattr(section, "enabled", True)) and bool(
        getattr(section, "help_enabled", True))


def hint_feedback_enabled(vault: LoadedVault) -> bool:
    """Whether ``hint_feedback`` texts are queued: the pipeline and adaptive hints both on."""

    return pipeline_enabled(vault) and bool(getattr(getattr(vault.config, "hints", None), "adaptive_enabled", False))


def reconcile_hint_feedback(vault: LoadedVault, repository: Repository, *, clock: Clock | None = None) -> int:
    """Queue every ``hint_feedback`` text whose job was never written (H2b
    review F4): the reply or discriminating answer committed, and the process
    ended, or the enqueue failed, before its job did. Called when the sidecar
    opens a vault; idempotent (a text with a job or a gap is left alone), and
    it reads no text and calls no model. Returns how many it queued."""

    return sweep_backlog(vault, repository, clock=clock, kinds=("hint_feedback",))["hint_feedback"]


#: The kinds :func:`sweep_backlog` sweeps (all of them unless told).
BACKLOG_KINDS = ("stuck_answer", "tutor_question", "diagnosis", "reader_formative", "hint_feedback",
                 "workbench_text")
#: Curriculum C5: linked notes, swept only with the learner's opt-in
#: (``notes.gaps_enabled``); counted only then, so a sweep switched off is
#: today's exactly.
NOTE_BACKLOG_KINDS = ("learner_note",)


def enqueue_learner_notes(vault: LoadedVault, repository: Repository, *, clock: Clock | None = None) -> int:
    """Curriculum C5: queue every linked note's current snapshot that has no reading yet
    (and queue again one whose job was skipped while it was not linked or switched off,
    now that it is linked again). Called when a link run ends, when the learner links a
    note, hides or keeps a link, and when the sidecar opens a vault; idempotent, no model
    call. Follow-ups Nov 2: first, the gaps read from a snapshot no longer linked are set
    aside (:func:`retract_unlinked_notes`). Switched off it reads no note row, queues
    nothing and sets nothing aside. Returns how many it queued."""

    retract_unlinked_notes(vault, repository, clock=clock)
    return sweep_backlog(vault, repository, clock=clock, kinds=NOTE_BACKLOG_KINDS).get("learner_note", 0)


#: Follow-ups Nov 2 (C5 ruling R2, migration 235): the reversal that sets aside a gap
#: read from a note whose snapshot is no longer linked.
UNLINKED = "unlinked"


def retract_unlinked_notes(vault: LoadedVault, repository: Repository, *, clock: Clock | None = None) -> int:
    """Follow-ups Nov 2 (C5 ruling R2): every gap read from a linked note's snapshot
    (``source_kind = 'learner_note'``) whose snapshot is not linked now (C2's one rule,
    :func:`learner_note_ids`, C2b's link model over the vault's own notes: the learner
    hid the link, the proposal was superseded, or the note changed into a new snapshot)
    gets one ``unlinked`` reversal: the gap row is append-only and stays, and every
    reader that leaves out a reversed gap leaves it out. Idempotent (one per gap); a hidden link
    kept again later does not bring the gap back (the snapshot is read again only as a
    new snapshot). Switched off (the opt-in, the notes or the pipeline) it reads no
    note row and writes nothing, so notes switched off never set every note gap aside.
    Returns how many it set aside."""

    if not learner_notes_enabled(vault):
        return 0
    now = utc_now_iso(clock)
    written = 0
    # Codex review F2: the links, the gaps, the reversals and the writes in ONE
    # ``BEGIN IMMEDIATE`` transaction on the repository's pinned connection, so a
    # second sidecar that links a note and writes its gap cannot land between the
    # read of the links and the read of the gaps (its gap would be set aside for
    # good, its note never unlinked): its write waits for this one.
    with repository.atomic():
        connection = repository.connection()
        linked = set(learner_note_ids(vault, repository))
        rows = store.gaps(connection, source_kind="learner_note")
        retracted = {row["gap_id"] for row in store.reversals(connection, [row["id"] for row in rows])
                     if row["reversal"] == UNLINKED}
        stale = [row for row in rows if str(row["source_id"]) not in linked and row["id"] not in retracted]
        for row in stale:
            if store.insert_reversal(connection, gap_id=str(row["id"]), reversal=UNLINKED, actor="learner",
                                     created_at=now, detail={"note_id": str(row["source_id"]),
                                                             "why": "the note is no longer linked"}):
                written += 1
    if written:
        repository.bump_queue_revision(clock=clock)
    return written


def sweep_backlog(vault: LoadedVault, repository: Repository, *, clock: Clock | None = None,
                  stuck_source: StuckTextSource | None = None, include_history: bool = False,
                  dry_run: bool = False, kinds: tuple[str, ...] = BACKLOG_KINDS + NOTE_BACKLOG_KINDS
                  ) -> dict[str, int]:
    """Queue unread learner texts (``learnloop gaps run --backlog``).

    Stuck answers always, missed active-reading answers while
    ``reader_formative.enabled`` is on (RW1b review F7: one whose job was never
    written; and a figure prediction's "what changed?" saved after its reading,
    while nothing queued it: :func:`_unread_figure_explanations`), and replies
    to hints and discriminating answers while adaptive hints are on (``hint_feedback``, H2b review F4); with ``include_history``
    also answered tutor questions that carry a tutor reading and completed
    live diagnoses. ``kinds`` narrows the sweep (the sidecar's start-up
    reconciliation sweeps ``hint_feedback`` only). ``dry_run`` counts what
    would be queued and writes nothing.
    """

    counts = {kind: 0 for kind in BACKLOG_KINDS}
    if not pipeline_enabled(vault):
        return counts
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        job_rows = {(job["source_kind"], job["source_id"]): job for job in store.jobs(connection)}
        gap_rows = {(row["source_kind"], row["source_id"]): row for row in store.gaps(connection)}
    known = set(job_rows) | set(gap_rows)

    def queue(source_kind: str, source_id: str) -> bool:
        if (source_kind, source_id) in known:
            return False
        known.add((source_kind, source_id))
        return True if dry_run else bool(enqueue(repository, source_kind=source_kind, source_id=source_id, clock=clock))

    if "stuck_answer" in kinds:
        for row in stuck_texts(repository, stuck_source):
            if queue("stuck_answer", row.attempt_id):
                counts["stuck_answer"] += 1
    if "reader_formative" in kinds and bool(getattr(getattr(vault.config, "reader_formative", None), "enabled",
                                                    False)):
        figures = figures_enabled(vault)
        for question_id in missed_formative_ids(repository, figures=figures):
            if queue("reader_formative", question_id):
                counts["reader_formative"] += 1
        # Figure explanations only while figures are on (fix round 4).
        for source_id in (_unread_figure_explanations(repository, job_rows, gap_rows) if figures else ()):
            if queue("reader_formative", source_id):
                counts["reader_formative"] += 1
    if "hint_feedback" in kinds and hint_feedback_enabled(vault):
        for assist_id in hint_feedback_ids(repository):
            if queue("hint_feedback", assist_id):
                counts["hint_feedback"] += 1
    if "workbench_text" in kinds and workbench_text_enabled(vault):
        for assist_id in workbench_text_ids(repository):
            if queue("workbench_text", assist_id):
                counts["workbench_text"] += 1
    if "learner_note" in kinds and learner_notes_enabled(vault):
        # Curriculum C5: the notes linked now (never a hidden link or an unlinked note).
        counts["learner_note"] = 0
        for note_id in learner_note_ids(vault, repository):
            if queue("learner_note", note_id):
                counts["learner_note"] += 1
            elif (job := job_rows.get(("learner_note", note_id))) is not None and job.get("state") == "skipped" \
                    and ("learner_note", note_id) not in gap_rows:
                # Skipped while it was hidden or switched off; linked again now.
                if dry_run or _requeue(repository, str(job["id"]), clock=clock):
                    counts["learner_note"] += 1
    if include_history and {"tutor_question", "diagnosis"} & set(kinds):
        with closing(connect(repository.sqlite_path, read_only=True)) as connection:
            questions = [str(row[0]) for row in connection.execute(
                "SELECT id FROM question_events WHERE answer_status = 'answered' "
                "AND source_context_json LIKE '%\"learner_gap\"%' ORDER BY created_at, id"
            )]
            diagnoses = [str(row[0]) for row in connection.execute(
                "SELECT id FROM attempt_diagnoses WHERE mode = 'live' AND status = 'completed' ORDER BY created_at, id"
            )]
        for event_id in questions if "tutor_question" in kinds else ():
            if queue("tutor_question", event_id):
                counts["tutor_question"] += 1
        for diagnosis_id in diagnoses if "diagnosis" in kinds else ():
            if queue("diagnosis", diagnosis_id):
                counts["diagnosis"] += 1
    return counts


def _requeue(repository: Repository, job_id: str, *, clock: Clock | None) -> bool:
    with repository.atomic():
        return store.requeue_skipped_job(repository.connection(), job_id, now=utc_now_iso(clock))


def _reading_checkpointed(job: Mapping[str, Any]) -> bool:
    """Whether a job already holds a reading (its markers are checkpointed
    with it, fix round 4): a retry reuses that reading, so a later
    explanation is its own text."""

    return isinstance((job.get("payload") or {}).get("markers"), Mapping)


def _unread_figure_explanations(repository: Repository, job_rows: Mapping[tuple[str, str], Mapping[str, Any]],
                                gap_rows: Mapping[tuple[str, str], Mapping[str, Any]]) -> list[str]:
    """The ``<prediction id>:explained`` sources the backlog owes (fix round
    2, F5): a "what changed?" saved after its prediction's reading started
    or finished, while nothing queued it (gap reading was off then).

    Left out: a prediction whose own reading has not run (no job and no
    gap: the sweep queues the prediction, and its one reading reads the
    explanation too) or is queued or running now (it may still read it); a
    reading that already read the explanation (its job's ``markers`` say
    ``explanation_read``, recorded when it was done, fix round 3: never a
    search of the text, which an explanation may repeat); and an explained
    source already queued or read (the caller's ``known``). ``job_rows`` and
    ``gap_rows`` are read before this sweep queued anything."""

    from learnloop.diagnosis.text_gaps.figure_inputs import FIGURE_EXPLANATION_SUFFIX
    from learnloop.diagnosis.text_gaps.sources import explained_predictions

    owed: list[str] = []
    for prediction_id, _explanation in explained_predictions(repository):
        key = ("reader_formative", prediction_id)
        job, gap = job_rows.get(key), gap_rows.get(key)
        if job is None and gap is None:
            continue
        if job is not None and job.get("state") in ("queued", "leased") and not _reading_checkpointed(job):
            continue
        if job is not None and ((job.get("payload") or {}).get("markers") or {}).get("explanation_read") is True:
            continue
        owed.append(prediction_id + FIGURE_EXPLANATION_SUFFIX)
    return owed


def _later(seconds: float, clock: Clock | None) -> str:
    return (parse_utc(utc_now_iso(clock)) + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z")


def _next_day(clock: Clock | None) -> str:
    today = parse_utc(utc_now_iso(clock)).replace(hour=0, minute=0, second=0, microsecond=0)
    return (today + timedelta(days=1)).isoformat().replace("+00:00", "Z")


def calls_today(repository: Repository, *, clock: Clock | None = None) -> int:
    """The pipeline's logical model calls since today's UTC midnight (receipts)."""

    day = parse_utc(utc_now_iso(clock)).strftime("%Y-%m-%d")
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        return store.pipeline_calls_since(connection, day)


class GapLeaseLost(RuntimeError):
    """The paid reading belongs to a worker that no longer owns publication."""


def process_next_gap_job(
    root: Path,
    repository: Repository,
    *,
    owner: str,
    clients: PipelineClients | None = None,
    budget_factory: Callable[[LoadedVault], TextBudget] | None = None,
    clock: Clock | None = None,
    source: tuple[str, str] | None = None,
    stuck_source: StuckTextSource | None = None,
    cancelled: Callable[[], bool] | None = None,
) -> GapJobOutcome | None:
    """Lease and run the next runnable gap job (or ``source``'s); None when none is.

    ``cancelled`` (the sidecar worker's shutdown, test-thread-leak review F2)
    is asked before the lease and, on the live path, before every request the
    text's budget admits: once true, no further request is sent and the job is
    released ``released`` with its checkpoint, its attempt refunded, for the
    next start. The live daily cap is checked as without it."""

    if cancelled is not None and cancelled():
        return None
    with repository.atomic():
        job = store.lease_next_job(repository.connection(), owner=owner, now=utc_now_iso(clock),
                                   lease_seconds=LEASE_SECONDS, source=source)
    if job is None:
        return None
    job_id, epoch = str(job["id"]), int(job["lease_epoch"])
    # The reading continues the trace that queued the text (a diagnosis, a stuck answer, a lesson turn).
    decision_store.continue_job_trace(repository, job_id)
    outcome = GapJobOutcome(job_id, str(job["source_kind"]), str(job["source_id"]), "done")
    vault = load_vault(root)
    progress: dict[str, Any] = dict(job.get("payload") or {})
    if outcome.source_kind in NOTE_SOURCE_KINDS and any(field in progress for field in NOTE_UNCHECKPOINTED_FIELDS):
        # Curriculum C5 landing step 0: a note job never reuses a checkpointed reading or
        # decision (one written before that rule): dropped here and from the stored
        # payload, so the retry prepares the note from its current links and reads it
        # again, and the note's words do not stay in the checkpoint.
        for field in NOTE_UNCHECKPOINTED_FIELDS:
            progress.pop(field, None)
        with repository.atomic():
            store.save_job_payload(repository.connection(), job_id, progress, owner=owner, epoch=epoch,
                                   now=utc_now_iso(clock))

    def finish(state: str, error: str | None = None) -> bool:
        with repository.atomic():
            return store.finish_job(repository.connection(), job_id, state=state, owner=owner, epoch=epoch,
                                    now=utc_now_iso(clock), error=error)

    def release(*, not_before: str | None, error: str, refund: bool) -> bool:
        with repository.atomic():
            return store.release_job(repository.connection(), job_id, owner=owner, epoch=epoch,
                                     now=utc_now_iso(clock), not_before=not_before, error=error,
                                     refund_attempt=refund)

    def stopped() -> GapJobOutcome | None:
        """The job released for the next start when ``cancelled`` stopped it."""

        if cancelled is None or not cancelled():
            return None
        released = release(not_before=None, error="cancelled: the worker stopped", refund=True)
        outcome.state = "released" if released else "lease_lost"
        outcome.error = "cancelled"
        return outcome

    def skip(reason: str, text: LearnerText | None) -> GapJobOutcome:
        return _skip(repository, job, text, vault, progress, owner=owner, epoch=epoch, clock=clock,
                     outcome=outcome, reason=reason)

    if not pipeline_enabled(vault):
        return skip("learner_text_gaps.enabled is off", None)
    if budget_factory is None:
        # The live path: one budget per text, so a daily cap across texts
        # (F12). Checked before any call; the overshoot is at most one text's
        # own cap (max_calls_per_text).
        limit = int(vault.config.learner_text_gaps.max_calls_per_day)
        if calls_today(repository, clock=clock) >= limit:
            released = release(not_before=_next_day(clock), error=f"daily_cap: max_calls_per_day {limit}",
                               refund=True)
            outcome.state = "deferred" if released else "lease_lost"
            outcome.error = "daily_cap"
            return outcome
    try:
        text = learner_text(vault, repository, outcome.source_kind, outcome.source_id, stuck_source=stuck_source)
    except SourceWithheld as exc:
        # Held-out context (fix round 2, F1): nothing is built or sent, and
        # the job ends skipped, so no sweep or retry reads it again.
        return skip(f"held out: {exc}"[:500], None)
    if text is None:
        return skip("nothing to read", None)

    def owner_guard() -> None:
        if not store.holds_job(repository.connection(), job_id, owner=owner, epoch=epoch):
            raise GapLeaseLost(job_id)

    def save_progress(payload: Mapping[str, Any]) -> None:
        payload = dict(payload)
        if "markers" not in payload and text.markers:
            # The markers are checkpointed with the reading they describe
            # (fix round 4): the first checkpoint of this text holds them, and
            # a retry that reuses that reading keeps them, whatever the text
            # says now.
            payload["markers"] = dict(text.markers)
        with repository.atomic():
            owner_guard()
            if not store.save_job_payload(repository.connection(), job_id, payload, owner=owner, epoch=epoch,
                                          now=utc_now_iso(clock)):
                raise GapLeaseLost(job_id)
        progress.clear()
        progress.update(payload)

    # A figure prediction's reading runs under the one figure gate (RW5a):
    # before each of its physical requests (the reader, the Decider, any
    # action call) the switch is read as configured now, and a change stops
    # the reading with no further call. The gate's first refusal leaves a
    # ``figure_admission`` record in the job's trace: the job row keeps only prose.
    figure_gate = (FiguresGate(vault, text_key, repository=repository)
                   if outcome.source_kind == "reader_formative" and is_figure_prediction(outcome.source_id) else None)
    try:
        if budget_factory is not None:
            budget = budget_factory(vault)
        else:
            # The live path's own per-text budget (as process_learner_text
            # builds it), asking ``cancelled`` before each request it admits.
            budget = TextBudget.for_text(vault, cancelled=cancelled) if cancelled is not None else None
        with writing_under(repository.sqlite_path, vault.config.algorithms.algorithm_version), \
                gate_model_requests(figure_gate) if figure_gate is not None else nullcontext():
            row = process_learner_text(
                root, repository, text, clients=clients, budget=budget, clock=clock,
                progress=dict(progress), save_progress=save_progress, owner_guard=owner_guard,
                capture_owner_id=job_id, capture_owner_revision=str(epoch),
            )
    except GapLeaseLost:
        outcome.state = "lease_lost"
        return outcome
    except FiguresChanged as exc:
        # Released with its checkpoint, attempt refunded: the next run reads
        # it as main would (switched off, it has nothing to read).
        released = release(not_before=None, error=f"figures changed: {exc}"[:500], refund=True)
        outcome.state = "retry_later" if released else "lease_lost"
        outcome.error = "figures_changed"
        return outcome
    except NoteReadingStopped as exc:
        # Curriculum C5 (Codex review F3): the learner withdrew what let this note be
        # read (the opt-in or the notes off, the link hidden, its passage protected,
        # its links changed after it was prepared: Codex re-review F3) before a request
        # or the write: nothing more was sent or written. Skipped; still (or again) linked, the sweep queues it again.
        return skip(f"stopped: {exc}"[:500], text)
    except ReadingDeferred as exc:
        if exc.spend and (cancelled_outcome := stopped()) is not None:
            return cancelled_outcome
        if exc.spend and budget_factory is not None:
            # The command's shared budget ran out, not this text: released
            # untouched (attempt refunded) for the next run; the run stops.
            released = release(not_before=None, error=f"deferred: {exc.reason}"[:500], refund=True)
            outcome.state = "deferred" if released else "lease_lost"
            outcome.error = exc.reason
            return outcome
        return _retry_or_fail(repository, job, text, vault, progress, owner=owner, epoch=epoch, clock=clock,
                              outcome=outcome, error=f"{type(exc).__name__}: {exc}"[:500])
    except Exception as exc:  # noqa: BLE001 - retried with backoff, then logged as failed
        if isinstance(exc, AIInterrupted) and (cancelled_outcome := stopped()) is not None:
            return cancelled_outcome
        LOG.warning("learner-text gap job %s failed", job_id, exc_info=True)
        return _retry_or_fail(repository, job, text, vault, progress, owner=owner, epoch=epoch, clock=clock,
                              outcome=outcome, error=f"{type(exc).__name__}: {exc}"[:500])
    if row is None:
        return skip("learner_text_gaps.enabled is off", text)
    if text.markers and "markers" not in progress:
        # A reading that never checkpointed: its markers are this text's
        # (fix round 3); otherwise the checkpoint's stand (fix round 4).
        save_progress(dict(progress))
    if not finish("done"):
        outcome.state = "lease_lost"
    outcome.gap_id, outcome.action = str(row["id"]), str(row["action"])
    return outcome


def _retry_or_fail(
    repository: Repository, job: Mapping[str, Any], text: Any, vault: LoadedVault, progress: Mapping[str, Any], *,
    owner: str, epoch: int, clock: Clock | None, outcome: GapJobOutcome, error: str,
) -> GapJobOutcome:
    """Back off and retry; after the last attempt log the text as ``failed``,
    naming whatever its earlier attempts already wrote (F3)."""

    job_id = str(job["id"])
    if int(job["attempt_count"]) >= MAX_ATTEMPTS:
        with repository.atomic():
            connection = repository.connection()
            if store.holds_job(connection, job_id, owner=owner, epoch=epoch) and store.gap_for_source(
                connection, text.source_kind, text.source_id
            ) is None:
                gap_id = store.insert_gap(connection, failed_row(text, vault=load_vault(vault.root), error=error,
                                                                 now_iso=utc_now_iso(clock), progress=progress))
                write_through_gap(connection, vault, gap_id)
            store.finish_job(connection, job_id, state="failed", owner=owner, epoch=epoch,
                             now=utc_now_iso(clock), error=error)
        outcome.state, outcome.error = "failed", error
        return outcome
    with repository.atomic():
        released = store.release_job(repository.connection(), job_id, owner=owner, epoch=epoch,
                                     now=utc_now_iso(clock),
                                     not_before=_later(BACKOFF_SECONDS * int(job["attempt_count"]), clock),
                                     error=error)
    outcome.state = "retry_later" if released else "lease_lost"
    outcome.error = error
    return outcome


#: ``context_judge`` of each source (a text gone since it was queued is
#: logged with an empty text).
_CONTEXT_JUDGE = {"tutor_question": "tutor", "diagnosis": "diagnoser", "stuck_answer": "gap_reader",
                  "reader_formative": "gap_reader", "workbench_text": "gap_reader", "hint_feedback": "gap_reader",
                  "learner_note": "gap_reader", "lesson": "tutor", "pad_text": "gap_reader"}


def _skip(
    repository: Repository, job: Mapping[str, Any], text: LearnerText | None, vault: LoadedVault,
    progress: Mapping[str, Any], *, owner: str, epoch: int, clock: Clock | None, outcome: GapJobOutcome,
    reason: str,
) -> GapJobOutcome:
    """The job reads nothing more: the pipeline is switched off, or the text
    is gone.

    When an earlier attempt already wrote to the vault (its progress names a
    created LO or an edge that is on disk), the text is logged ``failed``
    naming the write (re-review F1): the daily creation cap counts it and
    ``learnloop gaps undo`` reaches it. No paid call finishes it while the
    switch is off. Otherwise the job is ``skipped``.
    """

    job_id, now = str(job["id"]), utc_now_iso(clock)
    row = None
    if (progress.get("created") or {}).get("learning_object_id") or (progress.get("edge") or {}).get("edge_id"):
        logged = text or LearnerText(
            source_kind=outcome.source_kind, source_id=outcome.source_id, text="",
            context_judge=_CONTEXT_JUDGE[outcome.source_kind], created_at=now,
        )
        row = failed_row(logged, vault=load_vault(vault.root), error=reason, now_iso=now, progress=progress)
        if not (row["created_learning_object_id"] or row["edge_id"]):
            row = None  # recorded, never written
    logged_failed = False
    with repository.atomic():
        connection = repository.connection()
        if row is not None and store.holds_job(connection, job_id, owner=owner, epoch=epoch) and store.gap_for_source(
            connection, outcome.source_kind, outcome.source_id
        ) is None:
            outcome.gap_id, outcome.action = store.insert_gap(connection, row), "failed"
            write_through_gap(connection, vault, outcome.gap_id)
            logged_failed = True
        finished = store.finish_job(connection, job_id, state="failed" if logged_failed else "skipped",
                                    owner=owner, epoch=epoch, now=now, error=reason)
    if not finished:
        outcome.state = "lease_lost"
    elif logged_failed:
        outcome.state, outcome.error = "failed", f"{reason} after an earlier attempt wrote to the vault"
    else:
        outcome.state = "skipped"
    return outcome


def run_pending(
    root: Path, repository: Repository, *, owner: str, max_jobs: int = 50, **kwargs: Any,
) -> list[GapJobOutcome]:
    outcomes: list[GapJobOutcome] = []
    while len(outcomes) < max_jobs:
        result = process_next_gap_job(root, repository, owner=owner, **kwargs)
        if result is None:
            break
        outcomes.append(result)
        # One text backing off (``retry_later``) never stops the drain
        # (re-review F3); a spend stop or the daily cap does.
        if result.state in ("deferred", "lease_lost"):
            break
    return outcomes


def pending_jobs(repository: Repository) -> list[dict[str, Any]]:
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        return store.jobs(connection, states=("queued", "leased"))


def plan(vault: LoadedVault, repository: Repository) -> dict[str, Any]:
    """A no-call plan of the queue: what would be read and the call ceiling."""

    jobs = pending_jobs(repository)
    config = vault.config.learner_text_gaps
    by_source: dict[str, int] = {}
    for job in jobs:
        by_source[job["source_kind"]] = by_source.get(job["source_kind"], 0) + 1
    from learnloop.ai.routing import provider_for_task

    routes = {
        task: provider_for_task(vault.config, task).provider_name
        for task in ("learner_gap_judge", "learner_gap_reader", "learner_gap_decider", "authoring", "tutor_qa")
    }
    return {
        "queued": len(jobs),
        "by_source": by_source,
        "enabled": bool(config.enabled),
        "chooser": config.chooser,
        "decider_enabled": bool(config.decider_enabled),
        "routes": routes,
        "embedding_enabled": bool(vault.config.embedding.enabled),
        "per_text_caps": {"max_calls": int(config.max_calls_per_text), "max_usd": float(config.max_usd_per_text)},
        "live_daily_cap": {"max_calls_per_day": int(config.max_calls_per_day),
                           "calls_today": calls_today(repository)},
        "max_calls_ceiling": len(jobs) * int(config.max_calls_per_text),
        "max_metered_usd_ceiling": round(len(jobs) * float(config.max_usd_per_text), 4),
        "note": "a ceiling, not an estimate: most texts are 'none' and make two calls (the reading, the Decider)",
    }


__all__ = [
    "GapJobOutcome",
    "LEASE_SECONDS",
    "MAX_ATTEMPTS",
    "UNLINKED",
    "calls_today",
    "enqueue",
    "enqueue_figure_explanation",
    "enqueue_figure_prediction",
    "enqueue_after_diagnosis",
    "enqueue_learner_notes",
    "enqueue_stuck_answer",
    "enqueue_tutor_question",
    "enqueue_workbench_text",
    "pending_jobs",
    "pipeline_enabled",
    "plan",
    "process_next_gap_job",
    "run_pending",
    "reconcile_hint_feedback",
    "retract_unlinked_notes",
    "sweep_backlog",
    "workbench_text_enabled",
]
