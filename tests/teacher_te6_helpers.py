"""Shared by the teacher TE6 tests (generated delayed retention checks, spec_teacher_v2 §7.2): a lesson whose node
lands and closes, an FG1 author double that answers the way the live model does, and the draw pinned to one arm."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest

from learnloop.clock import FrozenClock
from learnloop.followup_run.jobs import process_next_job
from learnloop.scheduling import lesson_delayed as LD

from tests.structured_ai import StructuredClientFake
from tests.teacher_te2_probes_helpers import _Lesson

T0 = datetime(2026, 11, 6, 15, 0, tzinfo=UTC)
#: The question the double writes by default: on the lesson's LO, in words no lesson script uses.
QUESTION = "For the matrix [[4,0],[0,9]], which nonzero vector does it only stretch, and by what factor?"
KEY = "kestrel heron: the vector (1, 0), stretched by four"


def force_arm(monkeypatch: Any, source: str) -> None:
    """Pin the vault-or-generated draw to one arm (a test whose subject is not the draw)."""

    from learnloop.teacher import delayed_draw

    def lands(seed: str) -> bool:
        draw = delayed_draw.source_draw("l", "n", vault_item_id="i")
        return draw["source"] == source if draw["seed"] == seed else False

    # A seed whose draw falls on the arm: the draw itself stays production's, only its seed is chosen.
    seeds = (f"te6-arm-{index}" for index in range(256))
    with pytest.MonkeyPatch.context() as probe:
        chosen = None
        for seed in seeds:
            probe.setattr(delayed_draw, "seed_for", lambda lesson_id, node_id, seed=seed: seed)
            if lands(seed):
                chosen = seed
                break
    assert chosen is not None
    monkeypatch.setattr(delayed_draw, "seed_for", lambda lesson_id, node_id: chosen)


class DelayedAuthor(StructuredClientFake):
    """FG1's author for a delayed check, answering as the live model can: each queued answer is a dict of overrides on
    a well-formed question (``prompt``, ``key``, ``criteria``, ``predictions``), so a test can send an empty question,
    a blank criterion id or the lesson's own worked example, and the next answer serves a correction."""

    model = "fake-frontier"
    provider_name = "fake_author"
    provider_type = "chatgpt_plan"

    def __init__(self, *answers: dict[str, Any], error: Exception | None = None) -> None:
        self.answers = list(answers)
        self.calls = 0
        self.contexts: list[Any] = []
        self.prompts: list[str] = []
        self.error = error

    def complete(self, request: Any) -> Any:
        self.prompts.append(str(getattr(request, "prompt", "")))
        return super().complete(request)

    def run_followup_probe_authoring(self, context: Any) -> Any:
        from learnloop.diagnosis.ai_contracts import (
            FollowupProbeAuthored,
            FollowupProbeCriterion,
            FollowupProbeManipulation,
            FollowupProbePrediction,
        )

        self.calls += 1
        self.contexts.append(context)
        if self.error is not None:
            raise self.error
        answer = self.answers.pop(0) if self.answers else {}
        refs = [row["hypothesis_ref"] for row in context.hypotheses]
        criteria = answer.get("criteria", [("names_vector", 2), ("names_factor", 2)])
        return FollowupProbeAuthored(
            prompt_md=answer.get("prompt", f"On {context.learning_object_title}: {QUESTION}"),
            expected_answer_md=answer.get("key", KEY),
            surface_suffix=f"delayed_{self.calls}",
            criteria=[FollowupProbeCriterion(id=cid, description="A criterion.", points=points)
                      for cid, points in criteria],
            predictions=answer.get("predictions", [FollowupProbePrediction(hypothesis_ref=ref,
                                                                           fails_criteria=["names_factor"])
                                                   for ref in refs]),
            intended_manipulations=[FollowupProbeManipulation(axis=axis, rationale="A fresh question.")
                                    for axis in ("surface_wording", "answer_contract", "rubric")],
        )


class DelayedLesson(_Lesson):
    """A lesson on ``lo_eigen`` with its own generation loop and a clock that can move days ahead."""

    def __init__(self, tmp_path: Any, turns: list[Any], *, author: DelayedAuthor | None = None, **kwargs: Any) -> None:
        self.days = 0
        self.delayed_author = author or DelayedAuthor()
        super().__init__(tmp_path, turns, **kwargs)

    def clock(self):  # noqa: D401 - the parent's clock, moved by whole days when a test says so
        self.minute += 1
        return FrozenClock(T0 + timedelta(days=self.days, minutes=self.minute))

    def run_jobs(self, client: Any = None):
        outcomes = []
        while True:
            outcome = process_next_job(self.vault(), self.repository, owner="test",
                                       clients=SimpleNamespace(author=client or self.delayed_author),
                                       clock=self.clock())
            if outcome is None:
                return outcomes
            outcomes.append(outcome)

    def check(self, node: str = "n1") -> LD.DelayedCheck | None:
        return LD.check_of(self.repository, self.lesson_id, node)

    def receipt_entries(self) -> list[dict[str, Any]]:
        import json

        raw = self.rows("SELECT receipt_json FROM lesson_receipts WHERE lesson_id = ?", (self.lesson_id,))
        return json.loads(raw[0][0])["delayed_checks"] if raw else []


def is_sealed(lesson: DelayedLesson, item_id: str) -> bool:
    """The question exists only in the sealed store: a sealed row, and no file, identity or state row anywhere."""

    vault = lesson.vault()
    return (lesson.rows("SELECT COUNT(*) FROM lesson_delayed_sealed WHERE item_id = ?", (item_id,)) == [(1,)]
            and item_id not in vault.practice_items
            and lesson.rows("SELECT COUNT(*) FROM generated_probe_items WHERE practice_item_id = ?", (item_id,)) == [(0,)]
            and lesson.repository.practice_item_state(item_id) is None)


def due_clock(check: LD.DelayedCheck, days: int = 0) -> FrozenClock:
    """Noon on the check's date (``days`` after it)."""

    day = datetime.fromisoformat(f"{str(check.due)[:10]}T12:00:00+00:00")
    return FrozenClock(day + timedelta(days=days))


def serve_today(lesson: DelayedLesson, clock: Any, *, session_id: str | None = None) -> list[Any]:
    """Today's serving build at ``clock`` (the build that serves a due delayed check and so publishes it)."""

    from learnloop.scheduling.scheduler import SchedulerSession, serve_due_queue

    return serve_due_queue(lesson.vault(), lesson.repository, clock=clock,
                           session=SchedulerSession(session_id=session_id))


def answer_check(lesson: DelayedLesson, item_id: str, clock: Any, *, answer: str = "(1, 0), by four") -> str:
    """The Check once answered on your own, graded by the scripted grader double, through ``apply_attempt``."""

    from learnloop.attempts.attempts import ApplyAttemptInput, AttemptDraft, apply_attempt
    from learnloop.attempts.grading import vault_grading_calibration_identity
    from learnloop.ids import new_ulid
    from learnloop.teacher.checks import grade_answer

    vault = lesson.vault()
    attempt_id = new_ulid()
    grade = grade_answer(vault, lesson.repository, lesson.fake, item=vault.practice_items[item_id],
                         attempt_id=attempt_id, answer=answer)[0]
    apply_attempt(vault, lesson.repository, ApplyAttemptInput(
        draft=AttemptDraft(practice_item_id=item_id, learner_answer_md=answer, attempt_type="independent_attempt",
                           hints_used=0),
        attempt_id=attempt_id, grade=grade, grading_source="ai",
        grader_identity=vault_grading_calibration_identity()), clock=clock)
    return attempt_id
