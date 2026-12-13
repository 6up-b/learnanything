""""Not right now" settles everything the put-off question left behind, and is refused where a workflow has its own
way out (from the successor tag; below it every deferral is accepted and recorded, as the predecessor records it).

The defects: below the tag a deferral also cleared the session's checkpoint and settled its self-grade disclosure (a
reveal written, later attempts primed) where the predecessor wrote the deferral's row alone; a newer draft of the same
question saved in another window, or a new key's second save in the deferral's second, was refused after an older
draft was put off, so its words were lost on the next start; and a probe or a teach-back accepted the deferral
through the `d` key and the classic button, with no server check, so a generated probe was held instead of abandoned
by its own skip.
"""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

import learnloop.clock as clock_module
import learnloop_sidecar.handlers  # noqa: F401 -- populate METHOD_REGISTRY
from learnloop.db.connection import connect
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.registry import METHOD_REGISTRY
from learnloop.algorithm_versions import (
    DELAYED_GENERATED_ALGORITHM_VERSION,
    PROBE_ROUTER_FIXES_ALGORITHM_VERSION,
    REVISED_PROBE_READING_ALGORITHM_VERSION,
)
from tests.helpers import create_daily_plan_vault
from tests.ih2_lessons_compete_helpers import NO_CHECKS
from tests.not_right_now_helpers import stored_rows
from tests.router_model_fakes import never_stop_or_offer_draws

DAY1 = datetime(2026, 10, 12, 9, 0, tzinfo=UTC)
ITEMS = {"lo_extra": [("pi_extra_1", 2.0), ("pi_extra_2", 2.0)]}


def _call(ctx: SidecarContext, name: str, params: dict):
    spec = METHOD_REGISTRY[name]
    return spec.handler(ctx, spec.params_model.model_validate(params))


def _ctx(root) -> SidecarContext:
    ctx = SidecarContext()
    ctx.load(root)
    ctx.grading_provider_override = "manual"
    return ctx


def _at(monkeypatch, moment: datetime) -> None:
    monkeypatch.setattr(clock_module.SystemClock, "now", lambda _self: moment)


def _iso(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


@pytest.fixture
def vault(tmp_path, monkeypatch):
    never_stop_or_offer_draws(monkeypatch)
    _at(monkeypatch, DAY1)
    return create_daily_plan_vault(tmp_path / "vault", learning_objects=ITEMS, plan_toml=NO_CHECKS)


def _served(ctx: SidecarContext) -> tuple[str, str]:
    session_id = _call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    step = _call(ctx, "next_plan_item", {"sessionId": session_id, "serve": True})["step"]
    return session_id, step["practiceItemId"]


def _draft(ctx: SidecarContext, session_id: str, item_id: str, submission_id: str) -> None:
    _call(ctx, "save_practice_draft", {"sessionId": session_id, "practiceItemId": item_id,
                                       "answerMd": "half an answer", "submissionId": submission_id})


def test_the_put_off_questions_draft_is_not_restored_after_a_restart(vault):
    ctx = _ctx(vault.root)
    session_id, item_id = _served(ctx)
    _draft(ctx, session_id, item_id, "sub_1")
    assert ctx.require_vault()[1].fetch_session_checkpoint(session_id) is not None

    reply = _call(ctx, "practice.defer_not_now",
                  {"practiceItemId": item_id, "sessionId": session_id, "submissionId": "sub_1"})

    assert reply["draftCleared"] is True
    restarted = _ctx(vault.root)
    assert restarted.require_vault()[1].fetch_session_checkpoint(session_id) is None


def test_a_deferral_without_the_retry_key_clears_only_this_items_draft(vault):
    ctx = _ctx(vault.root)
    session_id, item_id = _served(ctx)
    _draft(ctx, session_id, item_id, "sub_1")

    _call(ctx, "practice.defer_not_now", {"practiceItemId": item_id, "sessionId": session_id})

    assert _ctx(vault.root).require_vault()[1].fetch_session_checkpoint(session_id) is None


def test_a_newer_drafts_checkpoint_is_left_alone(vault):
    ctx = _ctx(vault.root)
    session_id, item_id = _served(ctx)
    _draft(ctx, session_id, item_id, "sub_newer")

    reply = _call(ctx, "practice.defer_not_now",
                  {"practiceItemId": item_id, "sessionId": session_id, "submissionId": "sub_older"})

    assert reply["draftCleared"] is False
    assert ctx.require_vault()[1].fetch_session_checkpoint(session_id) is not None


def _disclose(ctx: SidecarContext, session_id: str, item_id: str, submission_id: str) -> None:
    _call(ctx, "record_self_grade_disclosure", {"sessionId": session_id, "practiceItemId": item_id,
                                                "submissionId": submission_id, "answerMd": "half an answer"})


def _reveals(root) -> list[tuple]:
    with connect(root / "state.sqlite", read_only=True) as connection:
        return [tuple(row) for row in connection.execute(
            "SELECT practice_item_id, source_kind, amount, basis, attempt_id FROM reveal_events ORDER BY created_at, id")]


@pytest.mark.parametrize("version", [PROBE_ROUTER_FIXES_ALGORITHM_VERSION, REVISED_PROBE_READING_ALGORITHM_VERSION,
                                     DELAYED_GENERATED_ALGORITHM_VERSION])
def test_below_the_tag_a_deferral_writes_its_row_and_nothing_else(tmp_path, monkeypatch, version):
    never_stop_or_offer_draws(monkeypatch)
    _at(monkeypatch, DAY1)
    older = create_daily_plan_vault(tmp_path / "older", learning_objects=ITEMS, plan_toml=NO_CHECKS, version=version)
    ctx = _ctx(older.root)
    session_id, item_id = _served(ctx)
    _draft(ctx, session_id, item_id, "sub_1")
    _disclose(ctx, session_id, item_id, "sub_1")
    checkpoint = ctx.require_vault()[1].fetch_session_checkpoint(session_id)
    before = stored_rows(older.root)

    reply = _call(ctx, "practice.defer_not_now", {"practiceItemId": item_id, "sessionId": session_id,
                                                  "submissionId": "sub_1"})

    assert reply["draftCleared"] is False and reply["planSkipped"] is False
    after = stored_rows(older.root)
    assert [row for row in after["item_deferrals"] if row not in before["item_deferrals"]] == [
        (reply["deferralId"], item_id, session_id, 1, reply["backoffUntil"], None, reply["createdAt"])]
    assert {**after, "item_deferrals": before["item_deferrals"]} == before
    assert _ctx(older.root).require_vault()[1].fetch_session_checkpoint(session_id) == checkpoint


def test_a_draft_that_showed_no_answer_is_cleared_without_a_reveal(vault):
    ctx = _ctx(vault.root)
    session_id, item_id = _served(ctx)
    _draft(ctx, session_id, item_id, "sub_1")
    before = _reveals(vault.root)

    _call(ctx, "practice.defer_not_now", {"practiceItemId": item_id, "sessionId": session_id, "submissionId": "sub_1"})

    assert _reveals(vault.root) == before


def test_a_draft_that_showed_its_answer_is_settled_as_skip_settles_it(tmp_path, monkeypatch):
    never_stop_or_offer_draws(monkeypatch)
    _at(monkeypatch, DAY1)
    settled = {}
    for action in ("skip", "defer"):
        paths = create_daily_plan_vault(tmp_path / action, learning_objects=ITEMS, plan_toml=NO_CHECKS)
        ctx = _ctx(paths.root)
        session_id, item_id = _served(ctx)
        _draft(ctx, session_id, item_id, "sub_1")
        _disclose(ctx, session_id, item_id, "sub_1")
        if action == "skip":
            _call(ctx, "skip_practice_item", {"sessionId": session_id, "practiceItemId": item_id})
        else:
            _call(ctx, "practice.defer_not_now", {"practiceItemId": item_id, "sessionId": session_id,
                                                  "submissionId": "sub_1"})
        settled[action] = _reveals(paths.root)

    assert settled["defer"] == settled["skip"] and len(settled["defer"]) == 1


def _save(ctx: SidecarContext, session_id: str, item_id: str, submission_id: str, words: str) -> dict:
    return _call(ctx, "save_practice_draft", {"sessionId": session_id, "practiceItemId": item_id, "answerMd": words,
                                              "submissionId": submission_id})


def _restored_answer(root, session_id: str) -> tuple[str | None, str | None]:
    checkpoint = _ctx(root).require_vault()[1].fetch_session_checkpoint(session_id)
    if checkpoint is None:
        return None, None
    practice = (checkpoint.get("focus_block_state") or {}).get("practice") or {}
    return practice.get("submissionId"), checkpoint["current_answer"]


def test_a_newer_draft_in_another_window_keeps_saving_after_an_older_one_is_put_off(vault):
    ctx = _ctx(vault.root)
    session_id, item_id = _served(ctx)
    _save(ctx, session_id, item_id, "sub_window_a", "A began")
    _save(ctx, session_id, item_id, "sub_window_b", "B began")

    reply = _call(ctx, "practice.defer_not_now",
                  {"practiceItemId": item_id, "sessionId": session_id, "submissionId": "sub_window_a"})
    assert reply["draftCleared"] is False

    assert _save(ctx, session_id, item_id, "sub_window_b", "B went on") == {"ok": True}
    assert _save(ctx, session_id, item_id, "sub_window_b", "B went on, and on") == {"ok": True}
    assert _restored_answer(vault.root, session_id) == ("sub_window_b", "B went on, and on")


def test_a_question_opened_again_after_it_was_put_off_keeps_every_save_in_the_same_second(vault):
    ctx = _ctx(vault.root)
    session_id, item_id = _served(ctx)
    _draft(ctx, session_id, item_id, "sub_1")
    _call(ctx, "practice.defer_not_now", {"practiceItemId": item_id, "sessionId": session_id, "submissionId": "sub_1"})
    assert _restored_answer(vault.root, session_id) == (None, None)

    # The clock has not moved: the new key's first save, its deferral and its second save share one second.
    assert _save(ctx, session_id, item_id, "sub_2", "opened again") == {"ok": True}
    assert _save(ctx, session_id, item_id, "sub_2", "opened again, answered further") == {"ok": True}
    assert _restored_answer(vault.root, session_id) == ("sub_2", "opened again, answered further")


def test_a_generated_probe_is_not_put_off_and_the_screen_is_told(vault, monkeypatch):
    import learnloop.followup_serve.identity as identity

    monkeypatch.setattr(identity, "is_generated_probe", lambda _repository, item_id: item_id == "pi_extra_1")
    ctx = _ctx(vault.root)
    session_id = _call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]

    served = _call(ctx, "get_practice_item", {"practiceItemId": "pi_extra_1", "sessionId": session_id})
    assert served["notRightNow"]["offered"] is False
    assert served["notRightNow"]["refusal"] == "probe"
    with pytest.raises(SidecarError) as refused:
        _call(ctx, "practice.defer_not_now", {"practiceItemId": "pi_extra_1", "sessionId": session_id})

    assert refused.value.code == "not_deferrable"
    with connect(vault.root / "state.sqlite", read_only=True) as connection:
        assert connection.execute("SELECT COUNT(*) FROM item_deferrals").fetchone()[0] == 0


def test_the_predicate_refuses_a_teach_back_a_microprobe_and_an_open_probe_presentation(tmp_path):
    from learnloop.daily_plan.adherence.deferrals import deferral_refusal

    vault = create_daily_plan_vault(tmp_path / "vault", learning_objects=ITEMS, plan_toml=NO_CHECKS)
    with connect(vault.root / "state.sqlite") as connection:
        connection.execute("PRAGMA foreign_keys = OFF")
        connection.execute(
            "INSERT INTO probe_presentations (id, probe_episode_id, practice_item_id, state_segment_id, status, "
            "created_at, updated_at) VALUES ('pp_1', 'ep_1', 'pi_open_probe', 'seg_1', 'served', ?, ?)",
            (_iso(DAY1), _iso(DAY1)),
        )
        ordinary = SimpleNamespace(id="pi_extra_1", practice_mode="recall")

        assert deferral_refusal(connection, SimpleNamespace(id="pi_tb", practice_mode="teach_back"),
                                generated_probe=False) == "teach_back"
        assert deferral_refusal(connection, SimpleNamespace(id="pi_mp", practice_mode="diagnostic_microprobe"),
                                generated_probe=False) == "probe"
        assert deferral_refusal(connection, SimpleNamespace(id="pi_open_probe", practice_mode="recall"),
                                generated_probe=False) == "probe"
        assert deferral_refusal(connection, ordinary, generated_probe=True) == "probe"
        assert deferral_refusal(connection, ordinary, generated_probe=False) is None
