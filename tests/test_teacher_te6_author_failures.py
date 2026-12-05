"""Teacher TE6: a delayed check's author failing leaves no word of its draft anywhere (spec_teacher_v2 §7.2).

The author's answer is the sealed question, so its receipts keep no text. A malformed answer fails validation, and a
validator's error quotes what it rejected: the failure that reaches the worker's log, the job's row and the check's
ledger is its kind, never that message or the error chained under it.
"""

from __future__ import annotations

import json
import logging

from learnloop.scheduling import lesson_delayed as LD
from tests.teacher_fakes import landed_turn, plan_turn
from tests.teacher_te6_helpers import DelayedAuthor, DelayedLesson, force_arm

SENTINEL = "ZQDRAFTQUESTION"


def _malformed() -> Exception:
    """What the plan transport raises on a malformed answer: AIInvalidOutput, the validator's error chained under it."""

    from pydantic import ValidationError

    from learnloop.ai.errors import AIInvalidOutput
    from learnloop.diagnosis.ai_contracts import FollowupProbeAuthored

    try:
        FollowupProbeAuthored.model_validate_json(json.dumps({
            "prompt_md": f"{SENTINEL}: which vector does [[4,0],[0,9]] stretch by four?",
            "expected_answer_md": {"key": f"{SENTINEL} (1, 0)"}}))
    except ValidationError as invalid:
        error = AIInvalidOutput("walk_author returned invalid FollowupProbeAuthored JSON")
        error.__cause__ = invalid
        return error
    raise AssertionError("the draft should not validate")


def test_a_malformed_author_answer_leaves_no_word_of_it_in_logs_rows_or_ledger(tmp_path, monkeypatch, caplog):
    force_arm(monkeypatch, "generated")
    error = _malformed()
    assert SENTINEL in str(error.__cause__)
    lesson = DelayedLesson(tmp_path, [plan_turn], author=DelayedAuthor(error=error))
    caplog.set_level(logging.DEBUG)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    outcomes = lesson.run_jobs()
    assert lesson.delayed_author.calls >= 1 and outcomes
    formatter = logging.Formatter("%(name)s %(message)s")
    logged = [formatter.format(record) for record in caplog.records]
    assert any("AIInvalidOutput" in line for line in logged), logged
    assert not [line for line in logged if SENTINEL in line]
    with lesson.repository.connection() as connection:
        tables = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
        holding = [table for table in tables
                   if SENTINEL in json.dumps([list(row) for row in connection.execute(f'SELECT * FROM "{table}"')],
                                             default=str)]
    assert not holding
    [(last_error,)] = lesson.rows("SELECT last_error FROM followup_generation_jobs")
    assert last_error == "AIInvalidOutput"
    assert LD.MISSING in lesson.check().events
