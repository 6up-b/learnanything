"""Builders shared by the modelling-paper findings' fail-first tests (``tests/test_modelling_findings_*.py``).

The triage is ``docs/reviews/modelling-paper-findings-triage.md``; each test there names its observation number. A
test file never imports another (``tests/test_test_layout.py``), so what two of them share lives here.
"""

from __future__ import annotations

from datetime import datetime

from learnloop.clock import FrozenClock
from learnloop.db.stores.learner_model import ItemMisconceptionDiscrimination

from tests.helpers import NOW_ISO


def insert_exam_pair(repository, *, learning_object_id: str, session_id: str, index: int, predicted: float,
                     outcome: float) -> str:
    """One frozen exam prediction with its applied exam attempt and answer (the shape ``calibration_report`` pairs)."""

    item_id = f"pi_{session_id}_{index}"
    attempt_id = f"att_{session_id}_{index}"
    repository.insert_exam_predictions([{
        "id": f"pred_{session_id}_{index}", "session_id": session_id, "practice_item_id": item_id,
        "predicted_correctness": predicted, "facet_projection": None, "created_at": NOW_ISO,
    }])
    with repository.connection() as connection:
        connection.execute(
            "INSERT INTO practice_attempts(id, practice_item_id, learning_object_id, practice_mode, attempt_type, "
            "rubric_score, correctness, created_at) VALUES (?, ?, ?, 'short_answer', 'exam_attempt', ?, ?, ?)",
            (attempt_id, item_id, learning_object_id, int(round(outcome * 4)), outcome, NOW_ISO),
        )
        connection.commit()
    repository.upsert_exam_answer({
        "session_id": session_id, "practice_item_id": item_id, "answer_md": "x",
        "rubric_score": int(round(outcome * 4)), "correctness": outcome, "attempt_id": attempt_id,
    })
    return item_id


def insert_completed_exam_session(repository, session_id: str, item_ids: list[str]) -> None:
    repository.insert_exam_session({
        "id": session_id, "goal_id": "goal_linear_algebra_ml", "status": "completed", "item_order": item_ids,
        "report": None, "started_at": NOW_ISO, "updated_at": NOW_ISO, "completed_at": NOW_ISO,
    })


def registry_misconception(repository, *, learning_object_id: str, concept_id: str, severity: float,
                           at: datetime) -> str:
    """One registry row (``misconceptions``) on the LO, entered at ``at``."""

    return repository.insert_misconception(
        learning_object_id=learning_object_id, statement="treats U and V as interchangeable",
        concept_id=concept_id, severity=severity, clock=FrozenClock(at),
    )


def discriminating(misconception_id: str, item_id: str) -> ItemMisconceptionDiscrimination:
    """A discrimination row making ``item_id`` informative about the belief: sensitivity 0.9, specificity 0.95."""

    return ItemMisconceptionDiscrimination(
        practice_item_id=item_id, misconception_id=misconception_id, sensitivity_alpha=9.0, sensitivity_beta=1.0,
        specificity_alpha=19.0, specificity_beta=1.0, n_planted_trials=10, n_clean_trials=20, source="sim",
        updated_at=NOW_ISO,
    )


def history_presentation_vault(tmp_path):
    """A plan vault with one served presentation, its own answer, and both ``llm_history_v1`` forecasts of it (the
    anchor H3 and the drawn rung) recorded by the background job with a fake model: the shape the history report's
    and the forecast audit's calibration slopes read. Returns ``(paths, start)``."""

    from datetime import timedelta

    from learnloop.adaptive_difficulty.history_forecast import forecast_history_presentation
    from learnloop.adaptive_difficulty.outside import Clients
    from learnloop.daily_plan.engine import advance, build_plan
    from learnloop.db.repositories import Repository
    from learnloop.vault.loader import load_vault

    from tests.ad_fakes import ForecastLLM, ad_plan_vault, plan_env, rows
    from tests.ro2_history_resolve_helpers import _attempt, _iso

    paths = ad_plan_vault(tmp_path)
    env, clock = plan_env(paths)
    build_plan(env, kind="normal", budget=10.0, remembered=10, minutes_source="chip")
    _record, step = advance(env, serve=True)
    pid = step["presentation_id"]
    presentation = rows(paths.sqlite_path, "SELECT * FROM plan_presentations WHERE id = ?", (pid,))[0]
    start = clock.now()
    _attempt(paths, "att_block", presentation["practice_item_id"], _iso(start + timedelta(minutes=2)), presentation=pid)
    outcomes = forecast_history_presentation(load_vault(paths.root), Repository(paths.sqlite_path), pid,
                                             clients=Clients(llm=ForecastLLM(p_correct=0.4)),
                                             clock=FrozenClock(start + timedelta(minutes=10)))
    assert {o.status for o in outcomes} == {"ok"}
    return paths, start
