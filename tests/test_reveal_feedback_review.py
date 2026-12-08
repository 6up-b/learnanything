"""Stage 1b's review findings, at the serializer: what feedback may carry about what tutor help showed.

* A follow-up's feedback hold blanks ``helpReveals`` and ``revealPrimedBy`` as it blanks the worked answer.
* A quote is attached to a criterion only when the judgment's recorded criterion is the graded one (same id and
  wording): ``matchingCriteria`` per reply, the ids that match (help judged against an earlier wording is left out), None
  when the grade's version is unrecorded.
* The pending read is driven by indexed item rows and looks judgment inputs and verdicts up by their full identity.
* An attempt whose window holds no judgment input serializes exactly as stage 1a did (no new key); below the tag the
  help fields are never computed.
Every Decider here is the in-process :class:`tests.reveal_verdict_fakes.RevealDecider`.
"""

from __future__ import annotations

from contextlib import closing

from learnloop.attempts import reveal_verdict_job as RV
from learnloop.db.connection import connect
from learnloop.vault.loader import load_vault

from tests.reveal_feedback_helpers import PARAPHRASE, hold_feedback as _hold, judged_attempt as _judged_attempt, stage_1a_fields
from tests.reveal_verdict_fakes import ITEM, KEY, RevealDecider, Verdict, ask, at, judge, reveal_vault, submit


def _feedback(vault, repository, attempt_id: str) -> dict:
    from learnloop_sidecar.handlers.serializers import feedback_bundle

    return feedback_bundle(vault, repository, attempt_id)


# -- 1. the follow-up hold ---------------------------------------------------------------------------------------------


def test_a_follow_up_hold_blanks_what_help_showed(tmp_path):
    from learnloop.followup_run.serving import held_bundle

    _paths, vault, repository, attempt = _judged_attempt(tmp_path)
    bundle = _feedback(vault, repository, attempt["id"])
    assert bundle["helpReveals"] and bundle["revealPrimedBy"] == "verdict"
    held = held_bundle(bundle)
    assert held["helpReveals"] == [] and held["revealPrimedBy"] is None


def test_the_held_response_through_the_handler_carries_no_quote(tmp_path):
    from learnloop_sidecar import handlers  # noqa: F401 - registers the methods
    from learnloop_sidecar.context import SidecarContext
    from learnloop_sidecar.registry import METHOD_REGISTRY

    paths, _vault, repository, attempt = _judged_attempt(tmp_path)
    _hold(repository, attempt["id"])
    ctx = SidecarContext()
    ctx.load(paths.root)
    ctx.post_attempt_worker.autostart = False
    spec = METHOD_REGISTRY["get_feedback"]
    reply = spec.handler(ctx, spec.params_model.model_validate({"attemptId": attempt["id"], "recordOpen": False}))
    assert reply["followup"]["held"] is True
    assert reply["helpReveals"] == [] and reply["revealPrimedBy"] is None
    assert PARAPHRASE not in repr(reply)


def test_below_the_tag_the_hold_adds_no_help_keys():
    from learnloop.followup_run.serving import held_bundle

    assert held_bundle({"feedbackMd": "x"}) == {"feedbackMd": None}


# -- 3. a quote belongs under a criterion only when it is the graded one -----------------------------------------------


def test_a_criterion_judged_against_an_earlier_wording_does_not_match_the_graded_one(tmp_path):
    from learnloop.clock import FrozenClock
    from learnloop.vault.writer import upsert_practice_item

    paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    item = vault.practice_items[ITEM].model_dump(mode="json")
    item["grading_rubric"]["criteria"][1]["description"] = "Simplifies the fraction fully."
    upsert_practice_item(paths.root, item, clock=FrozenClock(at(1.2).now()))
    vault = load_vault(paths.root)
    judge(vault, repository, event, RevealDecider(Verdict(criteria={
        "setup": ("true", PARAPHRASE), "result": ("partial", PARAPHRASE)})), minutes=1.5)
    attempt, _debug = submit(vault, repository, minutes=2)
    bundle = _feedback(vault, repository, attempt["id"])
    assert [row["description"] for row in bundle["answeredCriteria"]][1] == "Simplifies the fraction fully."
    (shown,) = bundle["helpReveals"]
    assert shown["matchingCriteria"] == ["setup"]


def test_a_criterion_judged_against_the_graded_contract_matches(tmp_path):
    _paths, vault, repository, attempt = _judged_attempt(tmp_path)
    (shown,) = _feedback(vault, repository, attempt["id"])["helpReveals"]
    assert shown["matchingCriteria"] == ["setup", "result"]


# -- 6. the pending read's plan ----------------------------------------------------------------------------------------


def test_the_pending_read_uses_indexes_and_full_identities(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    ask(vault, repository, PARAPHRASE, minutes=1)
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        for sql, parameters in RV.pending_read_statements(ITEM, until="2099-01-01T00:00:00Z"):
            plan = [str(row[-1]) for row in connection.execute(f"EXPLAIN QUERY PLAN {sql}", parameters)]
            assert plan and all("USING" in step for step in plan if step.startswith(("SCAN", "SEARCH"))), (sql, plan)
            assert not any(step.startswith("SCAN") for step in plan), (sql, plan)


# -- 7. no judgment input, and below the tag: the base shape -----------------------------------------------------------


def test_an_attempt_with_no_help_in_its_window_serializes_as_stage_1a(tmp_path, monkeypatch):
    _paths, vault, repository = reveal_vault(tmp_path)
    attempt, _debug = submit(vault, repository, minutes=1)
    now = _feedback(vault, repository, attempt["id"])
    assert "revealPrimedBy" not in now
    monkeypatch.setattr(RV, "feedback_fields", stage_1a_fields)
    base = _feedback(vault, repository, attempt["id"])
    assert now == base and "revealPrimedBy" not in now and now["helpReveals"] == []


def test_a_lexical_only_priming_with_no_judgment_input_serializes_as_stage_1a(tmp_path, monkeypatch):
    from learnloop.db.stores import reveal_verdicts as store

    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, "It is 2/13.", minutes=1)
    # A reply with no recorded judgment input (shown before the tag, or its record failed): it is never judged.
    with repository.atomic(), repository.connection() as connection:
        connection.execute(f"DROP TRIGGER IF EXISTS {store.INPUTS}_no_delete")
        connection.execute(f"DELETE FROM {store.INPUTS} WHERE display_id = ?", (event,))
    attempt, _debug = submit(vault, repository, minutes=2)
    assert attempt["primed"] == 1
    now = _feedback(vault, repository, attempt["id"])
    assert "revealPrimedBy" not in now
    monkeypatch.setattr(RV, "feedback_fields", stage_1a_fields)
    base = _feedback(vault, repository, attempt["id"])
    assert now == base and "revealPrimedBy" not in now and now["helpReveals"] == []


def test_below_the_tag_the_help_fields_are_never_computed(tmp_path, monkeypatch):
    _paths, vault, repository = reveal_vault(tmp_path, version="mvp-0.85")
    ask(vault, repository, "It is 2/13.", minutes=1)
    attempt, _debug = submit(vault, repository, minutes=2)
    before = _feedback(vault, repository, attempt["id"])

    def computed(*_args, **_kwargs):
        raise AssertionError("below the tag nothing about help is read")

    monkeypatch.setattr(RV, "feedback_fields", computed)
    assert _feedback(vault, repository, attempt["id"]) == before
    assert "helpReveals" not in before and "revealPrimedBy" not in before
    assert KEY not in repr({key: value for key, value in before.items() if key.startswith(("help", "reveal"))})
