"""Where the desktop's door applies while an inline check is open (``learnloop_sidecar.check_door``): only on the
device that owns the administration; every other origin answers as before, also after the desktop process is gone.
On the owning device: cancellation and polling stay usable, an abandoned check is always reachable after a restart,
and a released administration never locks again (a hold that lapses does not re-arm it)."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from learnloop.clock import FrozenClock
from learnloop.intent import check_view as CV
from learnloop.vault.loader import load_vault
from learnloop_sidecar import check_door as D
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.request_origin import RequestOrigin
from tests.check_door_helpers import BLOCK, BOOK, COVERED, EXCHANGE, GIVE, PAD, UNRELATED, texts_of, veil_vault
from tests.workbench_help_fakes import call


@pytest.fixture(autouse=True)
def grader(monkeypatch):
    import learnloop_sidecar.handlers.practice as practice
    from tests.split_live_helpers import ReadyRuntime
    from tests.stuck_prompt_helpers import StuckFake

    monkeypatch.setattr(practice, "ready_grading_provider",
                        lambda vault, override=None: ("fake", ReadyRuntime(), StuckFake()))


def _phone(paths) -> SidecarContext:
    ctx = SidecarContext()
    ctx.load(paths.root)
    ctx.post_attempt_worker.autostart = False
    ctx.request_origin = RequestOrigin(device_id="dev_phone")
    return ctx


def test_another_origin_reads_as_before_while_a_desktop_check_is_cold_even_with_the_desktop_gone(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    vault.begin()
    assert _closed(vault.ctx, "pad.export_markdown", {"padId": PAD})
    # The desktop process is gone; its open administration stays. The phone's reads are untouched.
    del vault.ctx
    phone = _phone(vault.paths)
    assert COVERED in texts_of(call(phone, "passage.content", {"extractionId": BOOK, "fromSpanId": "s_cov",
                                                               "toSpanId": "s_give"}))
    assert BLOCK in texts_of(call(phone, "pad.get", {"padId": PAD}))
    assert EXCHANGE in texts_of(call(phone, "reader.ask_history", {"extractionId": BOOK}))
    assert not _closed(phone, "pad.export_markdown", {"padId": PAD})
    assert D.current_view(phone) is CV.NO_CHECK


def _closed(ctx, method, params=None) -> bool:
    try:
        call(ctx, method, params or {})
    except SidecarError as error:
        return error.code == D.CHECK_OPEN
    return False


def test_on_the_owning_device_drafts_submits_sessions_polls_and_cancellations_answer_while_cold(tmp_path, monkeypatch):
    from tests.approach_map_fakes import ITEM

    vault = veil_vault(tmp_path, monkeypatch)
    vault.begin()
    for method, params in (("cancel_ingest", {"jobId": "job_none"}), ("companion.ask_cancel", {"requestId": "q_none"}),
                           ("get_ingest_jobs", {}), ("get_daily_plan", {}),
                           ("save_practice_draft", {"sessionId": vault.session, "practiceItemId": ITEM,
                                                    "answerMd": "a draft"}),
                           ("get_session", {"sessionId": vault.session})):
        assert not _closed(vault.ctx, method, params), method


def test_an_abandoned_check_is_reachable_after_a_restart_and_resolves(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    token = vault.begin()
    restarted = SidecarContext()
    restarted.load(vault.paths.root)
    restarted.post_attempt_worker.autostart = False
    card = call(restarted, "check.open_inline", {})["administration"]
    assert card["administrationToken"] == token
    call(restarted, "check.expose", {"administrationToken": token, "kind": "opened_veil", "exposureId": "after_restart",
                                     "ref": {"kind": "span", "extraction_id": BOOK, "span_id": "s_plain"}})
    call(restarted, "check.abandon_inline", {"administrationToken": token})
    assert call(restarted, "check.open_inline", {})["administration"] is None
    assert not _closed(restarted, "pad.export_markdown", {"padId": PAD})


def test_a_released_administration_stays_released_after_its_hold_lapses(tmp_path, monkeypatch):
    # A measured opening with some of the key (under the cutoff) puts the check on its hold for one cold delay. When
    # the hold lapses the item could be served cold again, but this administration's answer is not cold: the release
    # is read from its own exposure record, so nothing locks again.
    vault = veil_vault(tmp_path, monkeypatch, give_text=f"{GIVE} {UNRELATED} Therefore walkers came.")
    token = vault.begin()
    vault.open_ref(token, {"kind": "span", "extraction_id": BOOK, "span_id": "s_give"})
    loaded = load_vault(vault.paths.root)
    admin = CV.open_administration(vault.repository)
    assert CV.released(admin)
    later = FrozenClock(datetime.now(UTC) + timedelta(days=5))
    assert CV.check_state(loaded, vault.repository, vault.commitment, clock=later).eligible
    view = CV.view(loaded, vault.repository, covered=lambda los: {}, host_places=lambda repository, los: (set(), set()),
                   clock=later, admin=admin)
    assert view.state == CV.PRACTICE and not _closed(vault.ctx, "pad.export_markdown", {"padId": PAD})


def test_a_release_caused_by_a_sibling_under_the_same_learning_object_survives_the_holds_lapse(tmp_path, monkeypatch):
    """The administered item scores nothing, a sibling candidate under the same learning object is charged: the
    reveal holds the learning object, so no candidate can be answered cold and the administration is released. The
    release is written then, so when the hold lapses the same administration does not lock again."""

    from learnloop.intent import inline_administration as IA
    from tests.approach_map_fakes import EXPECTED as KEY

    sibling_words = "A matrix factorization into U, Sigma, and V transpose."
    assert IA.revealed(f"{GIVE} {sibling_words}", KEY) == 0.0
    vault = veil_vault(tmp_path, monkeypatch, give_text=f"{GIVE} {sibling_words}", sibling=True)
    token = vault.begin()
    status = vault.open_ref(token, {"kind": "span", "extraction_id": BOOK, "span_id": "s_give"})
    administered = CV.open_administration(vault.repository)["practice_item_id"]
    charged = {row[0]: row[3] for row in vault.reveals()}
    assert "pi_svd_define_002" in charged and administered not in charged and status["coldNow"] is False
    admin = CV.open_administration(vault.repository)
    loaded = load_vault(vault.paths.root)
    later = FrozenClock(datetime.now(UTC) + timedelta(days=5))
    assert CV.check_state(loaded, vault.repository, vault.commitment, clock=later).eligible
    view = CV.view(loaded, vault.repository, covered=lambda los: {}, host_places=lambda repository, los: (set(), set()),
                   clock=later, admin=admin)
    assert view.state == CV.PRACTICE
    assert any(event.get("kind") == "released" for event in admin["exposure"])
