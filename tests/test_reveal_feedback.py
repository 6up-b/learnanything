"""What an attempt's feedback carries about what tutor help gave away (``feedback_bundle.helpReveals``).

Per tutor reply shown in the attempt's window, oldest first: the verdict per criterion with its quote (``ok``), a
"no answer" status (the count decided), or ``pending`` (its input was recorded and no verdict has come yet: the count
decided). Each entry says whether its shown text stated the key exactly (``keyStated``: its own rows decide whatever
the verdict says) and the length of the shown text its quotes index (``shownLength``: a quote from 0 to it is the whole
reply). ``revealPrimedBy`` names what made the attempt practice with help: the verdict, the count, or nothing. Below the
tag none of this is sent. Every Decider here is the in-process :class:`tests.reveal_verdict_fakes.RevealDecider`.
"""

from __future__ import annotations

import pytest

from learnloop.attempts import reveal_judgment as RJ
from learnloop.attempts import reveal_verdict_job as RV
from learnloop.clock import utc_now_iso
from learnloop.db.stores import reveal_verdicts as store

from tests.reveal_verdict_fakes import (
    ITEM,
    SVD_ITEM,
    SVD_KEY,
    RevealDecider,
    Verdict,
    ask,
    at,
    judge,
    reveal_vault,
    submit,
)

PARAPHRASE = "Count the aces, then divide that count by how many cards there are in total."
TWO_SENTENCES = "Start by counting. Then divide the aces by all the cards."
SECOND = "Then divide the aces by all the cards."


def _feedback(vault, repository, attempt_id: str) -> dict:
    from learnloop_sidecar.handlers.serializers import feedback_bundle

    return feedback_bundle(vault, repository, attempt_id)


def _no_answer(repository, event_id: str, status: str, *, minutes: float) -> None:
    """A stored "no answer" verdict on a display, as the job stores one."""

    with repository.atomic():
        store.insert_verdict(repository.connection(), {
            "display_kind": RV.DISPLAY_KIND, "display_id": event_id, "practice_item_id": ITEM,
            "shown_hash": "h", "input_hash": f"i-{event_id}", "displayed_at": utc_now_iso(at(1)), "status": status,
            "criteria": [], "judgment_ids": [], "question_set_version": RJ.QUESTION_SET_VERSION,
            "known_at": utc_now_iso(at(minutes)),
        })


def test_a_reply_not_yet_judged_is_listed_pending(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    attempt, _debug = submit(vault, repository, minutes=2)
    (shown,) = _feedback(vault, repository, attempt["id"])["helpReveals"]
    assert shown["displayId"] == event and shown["status"] == RV.PENDING
    assert shown["criteria"] == [] and shown["gaveAwayAnswer"] is None
    assert shown["inForceAtSubmit"] is False and shown["arrivedAfterSubmit"] is False
    assert shown["keyStated"] is False and shown["shownLength"] == len(PARAPHRASE)


def test_a_pending_reply_that_is_judged_later_is_listed_once_marked(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    attempt, _debug = submit(vault, repository, minutes=2)
    judge(vault, repository, event, RevealDecider(Verdict(gave_away=True, criteria={"setup": ("true", PARAPHRASE)})),
          minutes=3)
    (shown,) = _feedback(vault, repository, attempt["id"])["helpReveals"]
    assert shown["status"] == RJ.OK and shown["arrivedAfterSubmit"] is True and shown["inForceAtSubmit"] is False


@pytest.mark.parametrize("status", [RJ.UNAVAILABLE, RJ.REFUSED, RJ.FAILED, RJ.INVALID, RJ.NO_RUBRIC,
                                    RJ.TOO_MANY_CRITERIA, RV.NO_INPUT, RJ.BUDGET_SPENT])
def test_each_no_answer_status_is_listed_with_no_criteria(tmp_path, status):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    _no_answer(repository, event, status, minutes=1.5)
    attempt, _debug = submit(vault, repository, minutes=2)
    (shown,) = _feedback(vault, repository, attempt["id"])["helpReveals"]
    assert shown["status"] == status and shown["criteria"] == [] and shown["gaveAwayAnswer"] is None
    assert shown["inForceAtSubmit"] is False and shown["arrivedAfterSubmit"] is False


def test_a_quote_of_the_whole_reply_ends_at_the_shown_length(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    whole = ask(vault, repository, PARAPHRASE, minutes=1)
    part = ask(vault, repository, TWO_SENTENCES, minutes=2)
    judge(vault, repository, whole, RevealDecider(Verdict(criteria={"setup": ("true", PARAPHRASE)})), minutes=3)
    judge(vault, repository, part, RevealDecider(Verdict(criteria={"result": ("partial", SECOND)})), minutes=4)
    attempt, _debug = submit(vault, repository, minutes=5)
    first, second = _feedback(vault, repository, attempt["id"])["helpReveals"]
    (setup,) = [row for row in first["criteria"] if row["revealed"] != "false"]
    assert (setup["start"], setup["end"]) == (0, first["shownLength"])
    (result,) = [row for row in second["criteria"] if row["revealed"] != "false"]
    assert result["quote"] == SECOND and result["end"] == second["shownLength"] and result["start"] > 0


def test_judged_and_pending_replies_are_listed_oldest_first(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    older = ask(vault, repository, PARAPHRASE, minutes=1)
    newer = ask(vault, repository, TWO_SENTENCES, minutes=2)
    judge(vault, repository, newer, RevealDecider(Verdict()), minutes=3)
    attempt, _debug = submit(vault, repository, minutes=4)
    listed = _feedback(vault, repository, attempt["id"])["helpReveals"]
    assert [(row["displayId"], row["status"]) for row in listed] == [(older, RV.PENDING), (newer, RJ.OK)]


def test_a_reply_before_the_previous_attempt_is_not_listed(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    ask(vault, repository, PARAPHRASE, minutes=1)
    submit(vault, repository, minutes=2)
    attempt, _debug = submit(vault, repository, minutes=3)
    assert _feedback(vault, repository, attempt["id"])["helpReveals"] == []


def test_a_reply_stating_a_long_key_exactly_says_so(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, f"The answer: {SVD_KEY}", minutes=1, item=SVD_ITEM)
    judge(vault, repository, event, RevealDecider(Verdict()), minutes=2)
    attempt, _debug = submit(vault, repository, minutes=3, item=SVD_ITEM, answer="U Sigma V transpose")
    (shown,) = _feedback(vault, repository, attempt["id"])["helpReveals"]
    assert shown["keyStated"] is True and shown["status"] == RJ.OK


def test_what_made_the_attempt_practice_with_help_is_named(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    by_verdict = ask(vault, repository, PARAPHRASE, minutes=1)
    judge(vault, repository, by_verdict, RevealDecider(Verdict(gave_away=True, criteria={
        "setup": ("true", PARAPHRASE)})), minutes=2)
    first, _debug = submit(vault, repository, minutes=3)
    assert first["primed"] == 1 and _feedback(vault, repository, first["id"])["revealPrimedBy"] == "verdict"

    ask(vault, repository, "It is 2/13.", minutes=4)  # pending: the count primes
    second, _debug = submit(vault, repository, minutes=5)
    assert second["primed"] == 1 and _feedback(vault, repository, second["id"])["revealPrimedBy"] == "count"

    third, _debug = submit(vault, repository, minutes=6)
    # No help in its window: no judgment input, so the bundle is stage 1a's (no ``revealPrimedBy`` key).
    assert third["primed"] == 0 and "revealPrimedBy" not in _feedback(vault, repository, third["id"])


def test_below_the_tag_nothing_about_help_reveals_is_sent(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path, version="mvp-0.85")
    ask(vault, repository, "It is 2/13.", minutes=1)
    attempt, _debug = submit(vault, repository, minutes=2)
    bundle = _feedback(vault, repository, attempt["id"])
    assert "helpReveals" not in bundle and "revealPrimedBy" not in bundle
