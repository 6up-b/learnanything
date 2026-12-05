"""The own-disclosure tag's scenario (``tests/test_own_disclosure_tag.py``), also built by
``scripts/rebuild_against_base.py`` as recorded history: a repair's cold retry falling due, a primed attempt before it,
and an intervention on the cold item a day before it falls due, in a vault at ``version``."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

from learnloop.clock import FrozenClock
from learnloop.db.repositories import Repository
from learnloop.diagnosis.remediation import prescribe_remediation, start_remediation_episode, start_remediation_treatment
from learnloop.instructional.interventions import record_need_served
from learnloop.vault.loader import load_vault
from tests.helpers import NOW, add_followup_item, create_basic_vault, seed_due_item
from tests.not_right_now_helpers import call, sidecar

LO_ID = "lo_svd_definition"
ANSWER = "U Sigma V transpose."
SELF_GRADE = {"criterionPoints": {"correctness": 4}, "confidence": 4}


def repair_scenario(root: Path, version: str, set_now: Callable[[datetime], None]) -> SimpleNamespace:
    """The vault with its cold retry due now (two days after ``NOW``), a session started; ``set_now`` moves the
    clock the sidecar reads."""

    paths = create_basic_vault(root)
    seed_due_item(paths, version=version)
    add_followup_item(paths.root)
    vault = load_vault(paths.root)
    assert vault.config.algorithms.algorithm_version == version
    repository = Repository(paths.sqlite_path)
    misconception_id = repository.insert_misconception(
        learning_object_id=LO_ID, statement="Confuses SVD with eigendecomposition.",
        correction_statement="SVD applies to any matrix.", facet_ids=["recall"], target_facet="recall",
        confused_with_facet="application", severity=0.8, clock=FrozenClock(NOW),
    )
    episode = start_remediation_episode(repository, misconception_id, clock=FrozenClock(NOW))
    prescribe_remediation(vault, repository, episode["id"], clock=FrozenClock(NOW))
    treatment = start_remediation_treatment(vault, repository, episode["id"], clock=FrozenClock(NOW))
    set_now(NOW)
    ctx = sidecar(paths.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    call(ctx, "submit_attempt", {"sessionId": session_id, "practiceItemId": treatment["primed_item_id"],
                                 "answerMd": "a primed answer", "attemptType": "independent_attempt",
                                 "submissionId": "primed", "primed": True, "selfGrade": SELF_GRADE})
    intervention_id = record_need_served(vault, repository, {"id": "need-1", "learning_object_id": LO_ID},
                                         practice_item_id=treatment["cold_item_id"],
                                         clock=FrozenClock(NOW + timedelta(days=1)))
    with repository.connection() as connection:
        task_id = str(connection.execute("SELECT id FROM followup_tasks WHERE kind = 'cold_retry'").fetchone()[0])
    set_now(NOW + timedelta(days=2))
    ctx = sidecar(paths.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    return SimpleNamespace(ctx=ctx, vault=vault, repository=repository, session_id=session_id,
                           item_id=treatment["cold_item_id"], task_id=task_id, intervention_id=intervention_id,
                           root=paths.root)
