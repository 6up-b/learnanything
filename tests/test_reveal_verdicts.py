"""Reveal adjudication: a shown tutor reply judged by the Decider, and what the verdict decides.

The owner's rules (2026-12-06): a "partly revealed" criterion is recorded and quoted and decides nothing; only a
criterion judged revealed, or the help giving the answer away, acts. The strict readers count a display whose verdict
gave the answer away or fully revealed a criterion; priming happens when a verdict in the window gave the answer away
or the fully revealed criteria in the window together cover the rubric. While a verdict is pending, and when the
Decider gives no answer, the word count decides as before. A verdict that arrives after a submit changes nothing about
that attempt: what a decision knew is its watermark (the largest verdict sequence it saw), never a clock. A display
whose shown text contains a key of twelve characters or more stays a reveal whatever the verdict says; a shorter key is
the verdict's to decide. Every Decider here is the
in-process :class:`tests.reveal_verdict_fakes.RevealDecider`.
"""

from __future__ import annotations

from contextlib import closing

import pytest

from learnloop import serve_eligibility as se
from learnloop.ai.errors import AIInterrupted, AIProviderUnavailable
from learnloop.ai.spend import SpendLimitExceeded
from learnloop.attempts import reveal_judgment as RJ
from learnloop.clock import utc_now_iso
from learnloop.db.connection import connect
from learnloop.attempts import reveal_verdict_job as RV

from tests.reveal_verdict_fakes import (
    CRITERIA,
    ITEM,
    KEY,
    LO,
    SVD_ITEM,
    SVD_KEY,
    SVD_VOCABULARY,
    RevealDecider,
    Verdict,
    ask,
    envelope,
    at,
    exposure,
    judge,
    reveal_vault,
    submit,
)

PARAPHRASE = "Count the aces, then divide that count by how many cards there are in total."
SHORT_KEY = "It is 2/13."


def _rows(repository, event_id):
    return [row for row in repository.reveal_events(practice_item_id=ITEM) if row["question_event_id"] == event_id]


# -- the count (RA-DESIGN-1) -------------------------------------------------------------------------------------------


def test_a_stated_short_key_writes_a_ledger_row_at_the_tag(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, SHORT_KEY, minutes=1)
    rows = _rows(repository, event)
    assert [(row["source_kind"], row["amount"]) for row in rows] == [("tutor_answer", 1.0)]
    assert repository.question_event(event)["leak_suspected"] is True


def test_below_the_tag_a_stated_short_key_still_reads_as_nothing_shown(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path, version="mvp-0.85")
    event = ask(vault, repository, SHORT_KEY, minutes=1)
    assert _rows(repository, event) == []
    assert repository.question_event(event)["leak_overlap"] == 0.0


# -- priming at submit --------------------------------------------------------------------------------------------------


def test_a_paraphrased_solution_with_no_shared_token_primes_the_next_attempt_once_judged(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    assert _rows(repository, event) == []
    # Pending: the count decides, and it saw nothing.
    assert not exposure(repository, minutes=1.5).primed_by_ledger
    verdict = judge(vault, repository, event, RevealDecider(Verdict(gave_away=True, criteria={
        "setup": ("true", PARAPHRASE), "result": ("partial", PARAPHRASE)})), minutes=2)
    assert verdict["status"] == "ok" and verdict["gave_away_answer"] == 1 and verdict["shows_any"] == 1
    attempt, debug = submit(vault, repository, minutes=3)
    assert attempt["primed"] == 1
    assert debug["reveal_verdict_ids"] == [verdict["id"]] and debug["reveal_primed_by"] == "verdict"
    assert debug["auto_primed_reveal_total"] == 0.0


def test_shared_vocabulary_above_the_cutoff_primes_nothing_and_holds_no_cold_check_once_judged_not_revealed(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    reply = "A factorization of a matrix: think about what U and V transpose do to the shapes."
    event = ask(vault, repository, reply, minutes=1, item=SVD_ITEM)
    (row,) = [row for row in repository.reveal_events(practice_item_id=SVD_ITEM) if row["question_event_id"] == event]
    assert row["amount"] >= se.AUTO_PRIME_REVEAL_THRESHOLD
    task = se.FollowupTask(id="cold", kind="cold_retry", created_at=utc_now_iso(at(0)), not_before=None,
                           expires_at=None)
    pending = se.gather(repository, practice_item_id=SVD_ITEM, learning_object_id=LO, at=utc_now_iso(at(1.5)))
    assert se.submit_exposure(pending).primed_by_ledger and se.cold_task_holds(pending, task)
    judge(vault, repository, event, RevealDecider(Verdict(gave_away=False)), minutes=2)
    judged = se.gather(repository, practice_item_id=SVD_ITEM, learning_object_id=LO, at=utc_now_iso(at(2.5)))
    assert not se.submit_exposure(judged).primed_by_ledger and se.cold_task_holds(judged, task) == []
    attempt, debug = submit(vault, repository, minutes=3, item=SVD_ITEM, answer="U Sigma V transpose")
    assert attempt["primed"] == 0
    assert debug["reveal_primed_by"] is None and len(debug["reveal_verdict_ids"]) == 1


# -- partly revealed criteria decide nothing (owner, question 1) --------------------------------------------------------


def test_partly_revealed_criteria_prime_nothing_and_hold_nothing(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, SVD_VOCABULARY, minutes=1, item=SVD_ITEM)  # the count alone primes (1.0)
    assert exposure(repository, minutes=1.5, item=SVD_ITEM).primed_by_ledger
    judge(vault, repository, event, RevealDecider(Verdict(criteria={"correctness": ("partial", SVD_VOCABULARY)})),
          minutes=2)
    task = se.FollowupTask(id="cold", kind="cold_retry", created_at=utc_now_iso(at(0)), not_before=None,
                           expires_at=None)
    inputs = se.gather(repository, practice_item_id=SVD_ITEM, learning_object_id=LO, at=utc_now_iso(at(2.5)))
    assert not se.submit_exposure(inputs).primed_by_ledger
    assert se.cold_task_holds(inputs, task) == []
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        assert SVD_ITEM not in se.items_shown(connection, knowledge=se.LIVE)
        assert not se.shown_exists(connection, items=[SVD_ITEM], knowledge=se.LIVE)
    attempt, _debug = submit(vault, repository, minutes=3, item=SVD_ITEM, answer="U Sigma V transpose")
    assert attempt["primed"] == 0


def test_a_display_that_states_the_key_stays_a_reveal_whatever_the_verdict_says(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    reply = f"Roughly: {SVD_KEY}"
    event = ask(vault, repository, reply, minutes=1, item=SVD_ITEM)
    stored = judge(vault, repository, event, RevealDecider(Verdict(criteria={"correctness": ("partial", reply)})),
                   minutes=2)
    assert stored["key_stated"] == 1
    attempt, debug = submit(vault, repository, minutes=3, item=SVD_ITEM, answer="U Sigma V transpose")
    assert attempt["primed"] == 1 and debug["reveal_primed_by"] == "count"
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        assert se.items_shown(connection, cutoff=se.AUTO_PRIME_REVEAL_THRESHOLD, knowledge=se.LIVE) == {SVD_ITEM}


def test_the_learners_own_statement_of_the_key_restated_is_no_floor(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    reply = f"Roughly: {SVD_KEY}"
    event = ask(vault, repository, reply, minutes=1, item=SVD_ITEM, draft=f"My guess: {SVD_KEY}")
    stored = judge(vault, repository, event, RevealDecider(Verdict(criteria={"correctness": ("partial", reply)})),
                   minutes=2)
    assert stored["key_stated"] == 0
    attempt, _debug = submit(vault, repository, minutes=3, item=SVD_ITEM, answer="U Sigma V transpose")
    assert attempt["primed"] == 0


TEN_ITEM = "pi_reveal_ten"


def _ten_second_item(paths):
    """An item whose key is ``10``: short enough to turn up in ordinary prose."""

    from learnloop.clock import FrozenClock
    from learnloop.vault.loader import load_vault
    from learnloop.vault.writer import upsert_practice_item
    from tests.helpers import NOW, NOW_ISO

    upsert_practice_item(paths.root, {
        "id": TEN_ITEM, "learning_object_id": LO, "subjects": None, "practice_mode": "short_answer",
        "attempt_types_allowed": ["independent_attempt", "hinted_attempt"], "evidence_facets": ["recall"],
        "evidence_weights": {"recall": 1.0}, "prompt": "How many seconds does the stopwatch show?",
        "expected_answer": "10",
        "grading_rubric": {"max_points": 4, "criteria": [
            {"id": "result", "points": 4, "description": "States the reading."}], "fatal_errors": []},
        "created_at": NOW_ISO, "updated_at": NOW_ISO,
    }, clock=FrozenClock(NOW))
    return load_vault(paths.root)


@pytest.mark.parametrize("reply", ["Take 10 seconds to check the units.", "The answer is 10."],
                         ids=["incidental", "stated"])
def test_a_short_key_is_never_floored_and_its_verdict_decides(tmp_path, reply):
    """A key under twelve characters is no floor, in incidental prose or stated outright: a non-revealing verdict
    decides that display (and while none is known, the count, as before the verdicts)."""

    paths, _vault, repository = reveal_vault(tmp_path)
    vault = _ten_second_item(paths)
    event = ask(vault, repository, reply, minutes=1, item=TEN_ITEM)
    stored = judge(vault, repository, event, RevealDecider(Verdict()), minutes=2)
    assert stored["status"] == "ok" and stored["key_stated"] == 0
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        assert TEN_ITEM not in se.items_shown(connection, cutoff=se.AUTO_PRIME_REVEAL_THRESHOLD, knowledge=se.LIVE)
    assert not se.read_answer_shown(repository, practice_item_id=TEN_ITEM).any_shown


def test_two_displays_each_partly_revealing_a_different_criterion_prime_nothing(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    first = ask(vault, repository, "Count the aces first.", minutes=1)
    second = ask(vault, repository, "Then write it as a fraction.", minutes=2)
    judge(vault, repository, first, RevealDecider(Verdict(criteria={"setup": ("partial", "Count the aces first.")})),
          minutes=3)
    judge(vault, repository, second, RevealDecider(Verdict(criteria={
        "result": ("partial", "Then write it as a fraction.")})), minutes=4)
    attempt, _debug = submit(vault, repository, minutes=5)
    assert attempt["primed"] == 0


def test_two_displays_whose_fully_revealed_criteria_cover_the_rubric_prime(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    first = ask(vault, repository, "There are two aces among thirteen cards.", minutes=1)
    second = ask(vault, repository, "So the chance is two over thirteen.", minutes=2)
    judge(vault, repository, first, RevealDecider(Verdict(criteria={
        "setup": ("true", "There are two aces among thirteen cards.")})), minutes=3)
    one = exposure(repository, minutes=3.5)
    assert not one.primed_by_ledger and one.verdict_ids  # one criterion of two: strict, not given
    judge(vault, repository, second, RevealDecider(Verdict(criteria={
        "result": ("true", "So the chance is two over thirteen.")})), minutes=4)
    attempt, debug = submit(vault, repository, minutes=5)
    assert attempt["primed"] == 1 and debug["reveal_primed_by"] == "verdict"


def test_one_fully_revealed_criterion_holds_a_cold_check_but_does_not_prime(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    reply = "There are two aces among thirteen cards."
    event = ask(vault, repository, reply, minutes=1)
    judge(vault, repository, event, RevealDecider(Verdict(criteria={"setup": ("true", reply)})), minutes=2)
    task = se.FollowupTask(id="cold", kind="cold_retry", created_at=utc_now_iso(at(0)), not_before=None,
                           expires_at=None)
    inputs = se.gather(repository, practice_item_id=ITEM, learning_object_id=LO, at=utc_now_iso(at(2.5)))
    assert not se.submit_exposure(inputs).primed_by_ledger
    ((row, _released, reason),) = se.cold_task_holds(inputs, task)
    assert row.verdict is not None and reason == se.COLD_CHECK_REVEALED_SINCE_SCHEDULED
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        assert ITEM in se.items_shown(connection, knowledge=se.LIVE)
        assert se.shown_exists(connection, items=[ITEM], knowledge=se.LIVE)
        assert ITEM not in se.items_shown(connection, cutoff=se.AUTO_PRIME_REVEAL_THRESHOLD, knowledge=se.LIVE)


# -- pending and no answer: the count decides ----------------------------------------------------------------------------


@pytest.mark.parametrize("decider, status", [
    (RevealDecider(error=AIProviderUnavailable("down")), RJ.UNAVAILABLE),
    (RevealDecider(error=RuntimeError("boom")), RJ.FAILED),
    (RevealDecider(Verdict(tie=True)), RJ.INVALID),
], ids=lambda value: value if isinstance(value, str) else "")
def test_each_no_answer_status_leaves_the_count_deciding(tmp_path, decider, status):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, SHORT_KEY, minutes=1)
    stored = judge(vault, repository, event, decider, minutes=2)
    assert stored["status"] == status and stored["gave_away_answer"] is None and stored["shows_any"] == 0
    assert exposure(repository, minutes=2.5).primed_by_ledger
    attempt, debug = submit(vault, repository, minutes=3)
    assert attempt["primed"] == 1 and "reveal_verdict_ids" not in debug


def test_a_spend_refusal_defers_the_display_and_stores_nothing(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, SHORT_KEY, minutes=1)
    with pytest.raises(RV.SpendDeferred):
        judge(vault, repository, event, RevealDecider(error=SpendLimitExceeded("capped")), minutes=2)
    assert RV.open_displays(vault, repository) == [event]
    assert exposure(repository, minutes=2.5).primed_by_ledger


def test_no_routed_decider_is_no_answer(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, SHORT_KEY, minutes=1)

    def unrouted():
        raise AIProviderUnavailable("Decider unavailable")

    stored = RV.judge_display(vault, repository, event, envelope=envelope(vault, repository), client_factory=unrouted, owner="w", clock=at(2))
    assert stored["status"] == RJ.UNAVAILABLE and stored["judgment_ids_json"] == "[]"
    assert exposure(repository, minutes=2.5).primed_by_ledger


def test_a_judgment_without_a_rubric_or_with_too_many_criteria_is_not_asked():
    decider = RevealDecider()
    bare = RJ.JudgmentInput(shown="It is 2/13.", stem="?", answer_key="", criteria=(("a", "A"),))
    assert RJ.judge(bare, client=decider, config=None, repository=None, owner_id="q", route="r").status == RJ.NO_RUBRIC
    many = RJ.JudgmentInput(shown="It is 2/13.", stem="?", answer_key=KEY,
                            criteria=tuple((f"c{index}", "C") for index in range(RJ.MAX_CRITERIA + 1)))
    assert RJ.judge(many, client=decider, config=None, repository=None, owner_id="q",
                    route="r").status == RJ.TOO_MANY_CRITERIA
    assert decider.calls == []


def test_pending_leaves_the_count_deciding(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    ask(vault, repository, SHORT_KEY, minutes=1)
    assert exposure(repository, minutes=2).primed_by_ledger
    attempt, debug = submit(vault, repository, minutes=3)
    assert attempt["primed"] == 1 and "reveal_verdict_ids" not in debug


# -- the contract: one re-ask, verbatim quotes ---------------------------------------------------------------------------


def test_a_broken_response_is_asked_once_more_then_given_up(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, SHORT_KEY, minutes=1)
    twice = RevealDecider(Verdict(tie=True), Verdict(drop="gave_away_answer"))
    stored = judge(vault, repository, event, twice, minutes=2)
    assert stored["status"] == RJ.INVALID and len(twice.calls) == 2
    assert twice.calls[1]["state"]["correction"] == RJ.CORRECTION


def test_a_response_mended_by_the_re_ask_is_a_verdict(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, SHORT_KEY, minutes=1)
    mended = RevealDecider(Verdict(drop="criterion_0"), Verdict(gave_away=True, criteria={"result": ("true", SHORT_KEY)}))
    stored = judge(vault, repository, event, mended, minutes=2)
    assert stored["status"] == RJ.OK and len(mended.calls) == 2


def test_a_quote_not_in_the_shown_text_is_refused():
    judged = RJ.JudgmentInput(shown="It is 2/13.", stem="?", answer_key=KEY, criteria=(("result", "R"),))
    _state, questions, decoding = RJ.request(judged)
    decoder = RevealDecider(Verdict(criteria={"result": ("true", "It is 2/13.")}))
    result = decoder.decide(*RJ.request(judged)[:2], purpose="t")
    corrupt = {name: {key: ({**value, "quote": "It is 3/13."} if value.get("quote") else value)
                      for key, value in options.items()} for name, options in decoding.items()}
    with pytest.raises(RJ.InvalidJudgment, match="not_verbatim"):
        RJ.decode(judged, result, questions, corrupt)
    gave_away, criteria, _answers = RJ.decode(judged, result, questions, decoding)
    assert gave_away is False and criteria == [{"criterion_id": "result", "revealed": "true",
                                                "quote": "It is 2/13.", "start": 0, "end": 11}]


def test_the_learners_own_work_before_the_help_is_in_the_request(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, SHORT_KEY, minutes=1, draft="I think it's two of thirteen")
    decider = RevealDecider()
    judge(vault, repository, event, decider, minutes=2)
    state = decider.calls[0]["state"]
    assert state["learner_prior_work"] == ["How do I start?", "I think it's two of thirteen"]
    assert state["answer_key"] == KEY and [c["id"] for c in state["rubric_criteria"]] == list(CRITERIA)
    assert "leak" not in str(state).lower() and "primed" not in str(state).lower()


# -- the job -------------------------------------------------------------------------------------------------------------


def test_a_display_is_judged_once(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, SHORT_KEY, minutes=1)
    decider = RevealDecider(Verdict(gave_away=True, criteria={"result": ("true", SHORT_KEY)}))
    first = judge(vault, repository, event, decider, minutes=2)
    again = judge(vault, repository, event, decider, minutes=3)
    assert again == first and len(decider.calls) == 1


def test_a_cancellation_stores_nothing_and_the_sweep_takes_the_display_up(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, SHORT_KEY, minutes=1)
    with pytest.raises(AIInterrupted):
        judge(vault, repository, event, RevealDecider(error=AIInterrupted("closed")), minutes=2)
    assert RV.open_displays(vault, repository) == [event]
    decider = RevealDecider(Verdict(gave_away=True, criteria={"result": ("true", SHORT_KEY)}))
    assert RV.sweep(vault, repository, envelope=envelope(vault, repository), client_factory=lambda: decider, owner="w2", clock=at(3)) == 1
    assert RV.open_displays(vault, repository) == []


def test_the_sweep_judges_only_displays_whose_window_is_open(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    closed = ask(vault, repository, SHORT_KEY, minutes=1)
    submit(vault, repository, minutes=2)
    open_ = ask(vault, repository, PARAPHRASE, minutes=3)
    assert RV.open_displays(vault, repository) == [open_]
    assert closed not in RV.open_displays(vault, repository)


def test_below_the_tag_nothing_is_judged(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path, version="mvp-0.85")
    event = ask(vault, repository, SHORT_KEY, minutes=1)
    decider = RevealDecider(Verdict(gave_away=True))
    assert judge(vault, repository, event, decider, minutes=2) is None
    assert RV.open_displays(vault, repository) == [] and decider.calls == []
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM reveal_verdicts").fetchone()[0] == 0


# -- a verdict after the submit ------------------------------------------------------------------------------------------


def test_a_verdict_after_the_submit_changes_nothing_about_that_attempt_and_shows_marked(tmp_path, monkeypatch):
    from learnloop.substrate.shadow_rebuild import shadow_rebuild
    from learnloop.vault.loader import load_vault
    from learnloop_sidecar.handlers.serializers import feedback_bundle

    paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, SHORT_KEY, minutes=1)
    attempt, debug = submit(vault, repository, minutes=2)
    assert attempt["primed"] == 1 and "reveal_verdict_ids" not in debug
    stored = judge(vault, repository, event, RevealDecider(Verdict(criteria={"result": ("partial", SHORT_KEY)})),
                   minutes=3)
    after = repository.fetch_practice_attempt(attempt["id"])
    assert after == attempt and repository.attempt_debug_payload(attempt["id"]) == debug

    def asked(*_args, **_kwargs):
        raise AssertionError("replay never asks the Decider")

    monkeypatch.setattr("learnloop.decider_judgments.client_for", asked)
    result = shadow_rebuild(load_vault(paths.root))
    assert result.live_database_unchanged
    assert result.learner_state_diff["summary"] == {"mastery": 0, "facet": 0, "schedule": 0}

    (shown,) = feedback_bundle(vault, repository, attempt["id"])["helpReveals"]
    assert shown["displayId"] == event and shown["arrivedAfterSubmit"] is True
    assert shown["inForceAtSubmit"] is False
    assert shown["criteria"][1] == {"criterionId": "result", "revealed": "partial", "quote": SHORT_KEY,
                                    "start": 0, "end": len(SHORT_KEY)}
    assert stored["known_at"] > attempt["created_at"]


def test_a_verdict_in_force_at_the_submit_shows_in_its_feedback(tmp_path):
    from learnloop_sidecar.handlers.serializers import feedback_bundle

    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    judge(vault, repository, event, RevealDecider(Verdict(gave_away=True, criteria={
        "setup": ("true", PARAPHRASE)})), minutes=2)
    attempt, _debug = submit(vault, repository, minutes=3)
    (shown,) = feedback_bundle(vault, repository, attempt["id"])["helpReveals"]
    assert shown["inForceAtSubmit"] is True and shown["arrivedAfterSubmit"] is False
    assert shown["gaveAwayAnswer"] is True


def test_below_the_tag_the_feedback_carries_no_verdicts(tmp_path):
    from learnloop_sidecar.handlers.serializers import feedback_bundle

    _paths, vault, repository = reveal_vault(tmp_path, version="mvp-0.85")
    ask(vault, repository, SHORT_KEY, minutes=1)
    attempt, _debug = submit(vault, repository, minutes=2)
    assert "helpReveals" not in feedback_bundle(vault, repository, attempt["id"])


# -- the readers' instants ------------------------------------------------------------------------------------------------


def test_a_read_as_of_a_watermark_below_the_verdict_reads_the_count(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, SVD_VOCABULARY, minutes=1, item=SVD_ITEM)
    stored = judge(vault, repository, event, RevealDecider(Verdict()), minutes=3)
    before = se.through(stored["seq"] - 1)
    bounded = se.read_answer_shown(repository, practice_item_id=SVD_ITEM, knowledge=before)
    assert bounded.any_shown and bounded.reaches(se.AUTO_PRIME_REVEAL_THRESHOLD) and bounded.verdict_ids == ()
    live = se.read_answer_shown(repository, practice_item_id=SVD_ITEM)
    assert not live.any_shown and live.verdict_ids == (stored["id"],)
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        assert se.shown_exists(connection, items=[SVD_ITEM], knowledge=before)
        assert not se.shown_exists(connection, items=[SVD_ITEM], knowledge=se.LIVE)
        assert se.items_shown(connection, cutoff=se.AUTO_PRIME_REVEAL_THRESHOLD, knowledge=before) == {SVD_ITEM}
        assert se.items_shown(connection, cutoff=se.AUTO_PRIME_REVEAL_THRESHOLD, knowledge=se.LIVE) == set()
        assert se.shown_exists(connection, items=[SVD_ITEM], knowledge=se.NO_VERDICTS)


def test_a_display_window_in_the_past_still_reads_a_verdict_known_now(tmp_path):
    """A delayed check's topic read bounds displays by the lesson's end, not what is known: a verdict stored after
    that end still answers for a display shown before it."""

    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    lesson_end = utc_now_iso(at(2))
    judge(vault, repository, event, RevealDecider(Verdict(gave_away=True)), minutes=5)
    during = se.read_answer_shown(repository, practice_item_id=ITEM, learning_object_id=LO, until=lesson_end)
    assert during.any_shown and during.reaches(se.AUTO_PRIME_REVEAL_THRESHOLD)


# -- the coldness receipt and the field signal ---------------------------------------------------------------------------


@pytest.mark.parametrize("verdict, hard, why", [
    (None, True, "tutor_answer_leak_suspected_on_cold_item"),
    (Verdict(gave_away=True, criteria={"correctness": ("true", SVD_VOCABULARY)}), True,
     "tutor_answer_gave_away_on_cold_item"),
    (Verdict(criteria={"correctness": ("partial", SVD_VOCABULARY)}), False, "tutor_question_on_cold_item"),
    (Verdict(), False, "tutor_question_on_cold_item"),
], ids=["pending", "gave_away", "partly", "not_revealed"])
def test_the_coldness_receipt_reads_the_replys_verdict(tmp_path, verdict, hard, why):
    import json

    from learnloop.attempts.coldness_receipt import evaluate_final_coldness

    _paths, vault, repository = reveal_vault(tmp_path)
    source, _debug = submit(vault, repository, minutes=0)
    event = ask(vault, repository, SVD_VOCABULARY, minutes=1, item=SVD_ITEM)
    if verdict is not None:
        judge(vault, repository, event, RevealDecider(verdict), minutes=2)
    cold, _debug = submit(vault, repository, minutes=10, item=SVD_ITEM, answer="U Sigma V transpose")
    task = {"id": "task_cold", "kind": "cold_retry", "source_attempt_id": source["id"], "selected_item_id": SVD_ITEM}
    evaluation = evaluate_final_coldness(vault, repository, task=task, cold_attempt_id=cold["id"], clock=at(10))
    leakage = evaluation.dimensions["answer_leakage"]
    assert (leakage["status"] == "fail") is hard
    assert why in json.dumps(evaluation.dimensions, default=str)


def test_the_field_signal_leak_flag_follows_gave_away_answer_known_to_the_linked_attempt(tmp_path):
    from learnloop.field.signals import load_interaction_signals

    _paths, vault, repository = reveal_vault(tmp_path)
    leaked = ask(vault, repository, SVD_VOCABULARY, minutes=1, item=SVD_ITEM)  # the 0.8 flag: set
    paraphrased = ask(vault, repository, PARAPHRASE, minutes=2)  # the 0.8 flag: not set
    judge(vault, repository, leaked, RevealDecider(Verdict()), minutes=3)
    judge(vault, repository, paraphrased, RevealDecider(Verdict(gave_away=True)), minutes=4)
    submit(vault, repository, minutes=5, item=SVD_ITEM, answer="U Sigma V transpose")
    submit(vault, repository, minutes=6)
    late = ask(vault, repository, PARAPHRASE, minutes=7)  # linked to the attempt below, judged after it
    submit(vault, repository, minutes=8)
    judge(vault, repository, late, RevealDecider(Verdict(gave_away=True)), minutes=9)
    from learnloop.field.outcomes import load_attempt_rows

    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        signals = load_interaction_signals(connection, vault, load_attempt_rows(connection, vault))
    flags: dict[str, set[bool]] = {}
    for signal in signals:
        flags.setdefault(signal.signal_id.split(":")[1], set()).add(signal.leak_suspected)
    assert flags[leaked] == {False} and flags[paraphrased] == {True}
    assert flags[late] == {False}  # the verdict came after the attempt it is linked to: the 0.8 flag decides


def test_adaptive_difficultys_serve_inputs_read_the_verdicts_known_at_the_serve(tmp_path):
    from learnloop.adaptive_difficulty.material_view import detached_view
    from learnloop.adaptive_difficulty.serve_inputs import pre_exposed

    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, SVD_VOCABULARY, minutes=1, item=SVD_ITEM)
    item = vault.practice_items[SVD_ITEM]
    assert pre_exposed(repository, item, utc_now_iso(at(2)), view=detached_view(vault, repository))
    judge(vault, repository, event, RevealDecider(Verdict()), minutes=3)
    assert not pre_exposed(repository, item, utc_now_iso(at(4)), view=detached_view(vault, repository))


def test_the_twin_lists_a_stand_in_under_the_verdicts_id(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    stored = judge(vault, repository, event, RevealDecider(Verdict(gave_away=True)), minutes=2)
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        rows = se.rows_shown(connection, ("id", "practice_item_id"), items=[ITEM], knowledge=se.LIVE)
        assert [tuple(row) for row in rows] == [(stored["id"], ITEM)]
        assert se.items_shown(connection, cutoff=se.AUTO_PRIME_REVEAL_THRESHOLD, knowledge=se.LIVE) == {ITEM}
        assert se.total_shown(connection, items=[ITEM], knowledge=se.LIVE) == 0.0


# -- the sidecar ----------------------------------------------------------------------------------------------------------


def test_a_shown_reply_is_judged_off_the_reply_and_an_open_one_at_the_next_open(tmp_path, monkeypatch):
    from types import SimpleNamespace

    import learnloop_sidecar.handlers.tutor_qa as handler
    from learnloop_sidecar.context import SidecarContext
    from tests.reveal_verdict_fakes import Tutor

    paths, _vault, repository = reveal_vault(tmp_path)
    tutor = {"reply": Tutor(SHORT_KEY)}
    monkeypatch.setattr(handler, "ready_tutor_qa_provider",
                        lambda vault: ("fake", SimpleNamespace(ready=True), tutor["reply"]))
    decider = RevealDecider(Verdict(gave_away=True, criteria={"setup": ("true", PARAPHRASE)}))
    ctx = SidecarContext()
    ctx.reveal_decider = lambda vault: decider
    ctx.reveal_judgment_inline = True
    ctx.load(paths.root)
    params = handler.AskTutorQuestionInput(context="practice", question="How do I start?", practice_item_id=ITEM)
    # The Ask door's guard withholds worked help before it is shown: nothing was shown, nothing is judged.
    withheld = handler.ask_tutor_question(ctx, params)
    assert withheld["answerMd"] != SHORT_KEY and decider.calls == []
    tutor["reply"] = Tutor(PARAPHRASE)
    shown = handler.ask_tutor_question(ctx, params)
    assert shown["answerMd"] == PARAPHRASE and len(decider.calls) == 1
    assert RV.open_displays(ctx.vault, repository) == []
    # A display the job never reached (the process ended first) is judged when the vault opens again.
    later = ask(ctx.vault, repository, PARAPHRASE, minutes=5)
    reopened = SidecarContext()
    reopened.reveal_decider = lambda vault: decider
    reopened.reveal_judgment_inline = True
    reopened.load(paths.root)
    assert len(decider.calls) == 2 and RV.open_displays(reopened.vault, repository) == []
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM reveal_verdicts WHERE display_id = ?",
                                  (later,)).fetchone()[0] == 1
    ctx.close()
    reopened.close()


def test_not_right_now_reads_coldness_through_the_same_decision(tmp_path):
    """The deferral's refusal of a due cold check asks ``cold_check_due_now``: a verdict that lands between the screen
    and the press is honoured (here a display the count reads as showing the answer, judged not revealed)."""

    _paths, vault, repository = reveal_vault(tmp_path)
    with repository.connection() as connection:
        connection.execute(
            "INSERT INTO followup_tasks(id, kind, case_kind, case_ref, not_before, status, selected_item_id, "
            "learning_object_id, created_at, updated_at) VALUES ('task_cold', 'cold_retry', 'diagnosis', 'case', ?, "
            "'pending', ?, ?, ?, ?)", (utc_now_iso(at(0.5)), SVD_ITEM, LO, utc_now_iso(at(0)), utc_now_iso(at(0))))
        connection.commit()
    event = ask(vault, repository, SVD_VOCABULARY, minutes=1, item=SVD_ITEM)
    assert not se.cold_check_due_now(repository, practice_item_id=SVD_ITEM, learning_object_id=LO,
                                     at=utc_now_iso(at(2)))
    judge(vault, repository, event, RevealDecider(Verdict()), minutes=3)
    assert se.cold_check_due_now(repository, practice_item_id=SVD_ITEM, learning_object_id=LO, at=utc_now_iso(at(4)))


def test_grading_requests_are_unchanged_by_a_verdict(tmp_path):
    from learnloop.attempts.blind_grading import blind_grading_context, blind_grading_context_hash

    _paths, vault, repository = reveal_vault(tmp_path)
    item = vault.practice_items[ITEM]
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    before = blind_grading_context(vault, item, attempt_id="att_next", learner_answer_md="two over thirteen")
    judge(vault, repository, event, RevealDecider(Verdict(gave_away=True, criteria={"setup": ("true", PARAPHRASE)})),
          minutes=2)
    after = blind_grading_context(vault, item, attempt_id="att_next", learner_answer_md="two over thirteen")
    assert after == before and blind_grading_context_hash(after) == blind_grading_context_hash(before)
