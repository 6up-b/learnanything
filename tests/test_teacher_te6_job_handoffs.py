"""Teacher TE6: the generated delayed check's hand-offs between the lesson, its job and the upgrade (spec_teacher_v2
§7.2): a close that lands while the question is being written, the allocation of a node landed before the tag, the
realized source when the vault item is gone by the close, and the job's physical requests against its allowance."""

from __future__ import annotations

import pytest

from learnloop.scheduling import lesson_delayed as LD
from tests.teacher_fakes import close_turn, landed_turn, plan_turn
from tests.teacher_te6_helpers import DelayedAuthor, DelayedLesson, force_arm


def _landed(tmp_path, monkeypatch, *, arm="generated", author=None, **kwargs):
    force_arm(monkeypatch, arm)
    lesson = DelayedLesson(tmp_path, [plan_turn], author=author, **kwargs)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    return lesson


class ClosingAuthor(DelayedAuthor):
    """The learner closes the lesson while the author is still writing (the model call is slow)."""

    lesson = None

    def run_followup_probe_authoring(self, context):
        if self.lesson is not None and self.calls == 0:
            self.lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
        return super().run_followup_probe_authoring(context)


def test_a_close_during_authoring_hands_the_question_to_the_screen(tmp_path, monkeypatch):
    author = ClosingAuthor()
    lesson = _landed(tmp_path, monkeypatch, author=author)
    author.lesson = lesson
    lesson.run_jobs()
    check = lesson.check()
    assert author.calls == 1
    assert LD.READY in check.events, check.events.keys()
    assert LD.state(lesson.repository, check)["state"] == LD.READY


def test_an_admitted_question_left_unscreened_is_screened_without_another_author_call(tmp_path, monkeypatch):
    from learnloop.teacher import delayed_generated as DG

    author = ClosingAuthor()
    lesson = _landed(tmp_path, monkeypatch, author=author)
    author.lesson = lesson
    calls = {"n": 0}
    real = DG.screen_and_commit

    def dies_once(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("the worker died after admitting the question")
        return real(*args, **kwargs)

    monkeypatch.setattr(DG, "screen_and_commit", dies_once)
    outcomes = lesson.run_jobs()
    # The first run died after the admission; the retry screened the admitted question without writing another.
    assert calls["n"] == 2 and any(outcome.state != "done" for outcome in outcomes)
    assert LD.READY in lesson.check().events and author.calls == 1


def test_a_node_landed_before_the_upgrade_keeps_its_predecessors_allocation(tmp_path, monkeypatch):
    from learnloop.algorithm_versions import DELAYED_GENERATED_ALGORITHM_VERSION, REVISED_PROBE_READING_ALGORITHM_VERSION
    from tests.helpers import set_algorithm_version

    lesson = _landed(tmp_path, monkeypatch, version=REVISED_PROBE_READING_ALGORITHM_VERSION)
    set_algorithm_version(lesson.paths, DELAYED_GENERATED_ALGORITHM_VERSION)
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    assert lesson.rows("SELECT COUNT(*) FROM lesson_delayed_checks") == [(0,)]
    assert lesson.rows("SELECT COUNT(*) FROM followup_generation_jobs") == [(0,)]
    [entry] = [e for e in lesson.receipt_entries() if e["purpose"] == "retention"]
    assert entry["item_id"] in {"pi_eig_1", "pi_eig_2", "pi_eig_3"} and "draw" not in entry and "source" not in entry


def test_a_vault_draw_whose_item_is_gone_keeps_its_assignment_and_records_the_realized_source(tmp_path, monkeypatch):
    from learnloop.teacher import delayed as D

    lesson = _landed(tmp_path, monkeypatch, arm="vault")
    landing_draw = dict(lesson.check().draw)
    assert landing_draw["source"] == "vault" and landing_draw["propensity"] == pytest.approx(0.5)
    monkeypatch.setattr(D, "pick_with_receipt", lambda *args, **kwargs: (None, {}))
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    [entry] = [e for e in lesson.receipt_entries() if e["purpose"] == "retention"]
    # The assignment is immutable: the draw as it was made.
    assert entry["draw"] == landing_draw
    # The realized source and its distribution: the fallback policy made generated certain.
    assert entry["realized"] == {"source": "generated", "propensity": 1.0, "policy": "vault_item_gone"}
    check = lesson.check()
    assert check.draw == landing_draw
    shown = LD.state(lesson.repository, check, entry=entry)
    assert shown["assigned"] == {"source": "vault", "propensity": pytest.approx(0.5)}
    assert shown["source"] == "generated" and shown["propensity"] == 1.0 and shown["policy"] == "vault_item_gone"


class FlakyPlanTransport(DelayedAuthor):
    """The plan transport's retry policy, as a double: a transient failure is retried inside one ``complete()``
    unless the caller bounded it with ``single_request()``, where it raises instead. Counts physical requests."""

    def __init__(self, *answers, transient_failures: int = 1):
        super().__init__(*answers)
        self.physical = 0
        self.transient_failures = transient_failures

    def complete(self, request):
        from learnloop.ai.execution import single_request_active
        from learnloop.ai.providers.chatgpt_plan import ChatGPTPlanTransient

        while True:
            self.physical += 1
            if self.transient_failures > 0:
                self.transient_failures -= 1
                if single_request_active():
                    raise ChatGPTPlanTransient("upstream 503")
                continue
            return super().complete(request)


def test_every_physical_request_of_the_author_job_is_debited_against_its_allowance(tmp_path, monkeypatch):
    author = FlakyPlanTransport(transient_failures=1)
    lesson = _landed(tmp_path, monkeypatch, author=author)
    for _ in range(3):
        lesson.run_jobs()
        lesson.days += 1
    [(attempts,)] = lesson.rows("SELECT attempt_count FROM followup_generation_jobs WHERE kind = 'lesson_delayed'")
    assert author.physical <= attempts, (author.physical, attempts)
    assert lesson.check().item_id is not None
