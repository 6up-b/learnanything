"""The phone's ``get_feedback`` through the real mobile host at the reveal verdicts' tag, with a real judgment input
and verdict: the reply carries what the phone's feedback reads of what tutor help showed (``helpReveals`` with its
nested fields, ``revealPrimedBy``), and a follow-up's held response carries none of it. Removing the sidecar's
additions fails here, not only in the phone's own tests (which inject the fields into a fake host).
"""

from __future__ import annotations

import pytest

from tests.reveal_feedback_helpers import PARAPHRASE, hold_feedback, judged_attempt


@pytest.fixture
def phone_feedback(tmp_path):
    pytest.importorskip("starlette")
    from starlette.testclient import TestClient

    from learnloop_mobile.host import create_app
    from tests.mobile_host_helpers import HOSTNAME, Phone, config_for, pair

    paths, _vault, repository, attempt = judged_attempt(tmp_path)
    device = pair(repository)
    app = create_app(config_for(paths.root).model_copy(update={"page_cache_dir": tmp_path / "pages"}))
    with TestClient(app, base_url=f"https://{HOSTNAME}") as client:
        phone = Phone(client, device)
        yield phone, repository, attempt


def test_the_phone_reads_each_reply_with_its_criteria_and_quote(phone_feedback):
    phone, _repository, attempt = phone_feedback
    reply = phone.rpc("get_feedback", {"attemptId": attempt["id"], "recordOpen": False})
    (shown,) = reply["helpReveals"]
    assert {"displayId", "displayedAt", "status", "gaveAwayAnswer", "criteria", "inForceAtSubmit",
            "arrivedAfterSubmit", "keyStated", "shownLength", "matchingCriteria"} <= set(shown)
    assert shown["status"] == "ok" and shown["gaveAwayAnswer"] is True and shown["inForceAtSubmit"] is True
    assert shown["keyStated"] is False and shown["shownLength"] == len(PARAPHRASE)
    assert shown["matchingCriteria"] == ["setup", "result"]
    (setup,) = [row for row in shown["criteria"] if row["criterionId"] == "setup"]
    assert setup == {"criterionId": "setup", "revealed": "true", "quote": PARAPHRASE, "start": 0, "end": len(PARAPHRASE)}
    assert reply["revealPrimedBy"] == "verdict"


def test_a_held_response_on_the_phone_carries_nothing_help_showed(phone_feedback):
    phone, repository, attempt = phone_feedback
    hold_feedback(repository, attempt["id"])
    reply = phone.rpc("get_feedback", {"attemptId": attempt["id"], "recordOpen": False})
    assert reply["followup"]["held"] is True
    assert reply["helpReveals"] == [] and reply["revealPrimedBy"] is None
    assert PARAPHRASE not in repr(reply)
