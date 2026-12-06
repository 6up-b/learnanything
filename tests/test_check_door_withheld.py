"""The desktop's door over the surfaces that are not a book's own text (``learnloop_sidecar.check_door.WITHHELD``):
while a check can still be answered cold they always answer, with every id, place and status and no words; an opening
costs what it cost before (a named exchange is measured, and its measured words are then sent; a thread or a note is
unmeasured, which makes the answer practice and sends everything); the answer or "not now" sends everything; another
origin and a restarted desktop read as their device always did."""
from __future__ import annotations

import pytest

from learnloop.serve_eligibility import AUTO_PRIME_REVEAL_THRESHOLD
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.request_origin import RequestOrigin
from tests.check_door_helpers import BOOK, EXCHANGE, texts_of, veil_vault
from tests.workbench_help_fakes import call


@pytest.fixture(autouse=True)
def grader(monkeypatch):
    import learnloop_sidecar.handlers.practice as practice
    from tests.split_live_helpers import ReadyRuntime
    from tests.stuck_prompt_helpers import StuckFake

    monkeypatch.setattr(practice, "ready_grading_provider",
                        lambda vault, override=None: ("fake", ReadyRuntime(), StuckFake()))


def _context(paths, origin: RequestOrigin | None = None) -> SidecarContext:
    ctx = SidecarContext()
    ctx.load(paths.root)
    ctx.post_attempt_worker.autostart = False
    ctx.request_origin = origin
    return ctx


def _thread(ctx) -> list[dict]:
    return call(ctx, "reader.ask_history", {"extractionId": BOOK})["exchanges"]


def test_while_cold_a_thread_keeps_its_exchanges_places_and_sends_no_words(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    before = _thread(vault.ctx)
    vault.begin()
    [exchange] = _thread(vault.ctx)
    assert exchange["checkHidden"] is True and EXCHANGE not in texts_of(exchange)
    assert (exchange["questionMd"], exchange["answerMd"], exchange["citations"]) == ("", "", [])
    # Its ids, its reading, its place and its status are what the thread's renderers need.
    kept = ("eventId", "parentExchangeId", "extractionId", "spanId", "createdAt", "answerMode", "questionEventId")
    assert {key: exchange.get(key) for key in kept} == {key: before[0].get(key) for key in kept}
    # Another origin, and the desktop after a restart with the check open.
    assert EXCHANGE in texts_of(_thread(_context(vault.paths, RequestOrigin(device_id="dev_phone"))))
    assert EXCHANGE not in texts_of(_thread(_context(vault.paths)))


def test_a_named_exchange_opened_shows_exactly_its_measured_words_and_costs_what_it_did(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    token = vault.begin()
    status = vault.open_ref(token, {"kind": "companion", "exchange_ids": ["qe_veil"]})
    # Measured as before: these words say nothing of the answer, so nothing is charged and the answer stays cold.
    assert status["measured"] is True and status["coldNow"] is True and vault.reveals() == []
    [exchange] = _thread(vault.ctx)
    assert "checkHidden" not in exchange and EXCHANGE in exchange["answerMd"]


def test_opening_a_thread_window_is_unmeasured_as_before_and_everything_returns(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    token = vault.begin()
    status = vault.open_ref(token, {"kind": "window", "window_id": "w_thread", "window_kind": "thread"})
    assert status["measured"] is False and status["coldNow"] is False
    assert [row[3] for row in vault.reveals()] == [AUTO_PRIME_REVEAL_THRESHOLD]
    assert EXCHANGE in texts_of(_thread(vault.ctx)) and "checkHidden" not in texts_of(_thread(vault.ctx))


def test_not_now_and_the_answer_send_everything(tmp_path, monkeypatch):
    from learnloop.intent import inline_administration as IA

    vault = veil_vault(tmp_path, monkeypatch)
    token = vault.begin()
    vault.call("check.abandon_inline", {"administrationToken": token})
    assert EXCHANGE in texts_of(_thread(vault.ctx)) and vault.reveals() == []
    token = vault.begin()
    assert EXCHANGE not in texts_of(_thread(vault.ctx))
    revision = IA.veils(vault.repository, token)["revision"]
    vault.call("check.submit_inline", {"administrationToken": token, "submissionId": "sub_withheld",
                                       "answerMd": "F(x) = x^2, so 1/4.", "veilsRevision": revision})
    assert EXCHANGE in texts_of(_thread(vault.ctx))
