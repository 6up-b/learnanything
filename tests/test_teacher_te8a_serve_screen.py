"""Open lessons: a generated check a partial receipt committed is screened when it is served (the open-lessons rules
of ``teacher.delayed_generated``).

* The job writes the question and does not screen it; while it waits for its screen the check is neither missing nor
  served, however late.
* On its date the serving build asks for the screen; the job screens it against the lesson's journal as it stands and
  records the lesson's latest turn. The build serves it only while that turn is still the latest; a display after the
  screen sends it back to the job, which exposes it if the display gave it away, and claims it otherwise.
* Learner use with no desktop boundary (the phone alone) still gets the check screened and served.
* Everything the lesson displays is screened, the grader's feedback on its own checks included.
* After publication a display is accounted as it is shown (the grader's feedback, a probe's question): an answer it
  gives is a reveal on the published check or the committed vault item.
* Below the tag a written question whose job runs after its date is missing, as the predecessor records it.

Every model is a fake; no network.
"""

from __future__ import annotations

import pytest

from learnloop.clock import utc_now_iso
from learnloop.scheduling import lesson_delayed as LD
from learnloop.teacher import service as S
from tests.teacher_fakes import check_turn, close_turn, landed_turn
from learnloop.db.stores import lessons as store
from tests.teacher_te8a_helpers import (
    BEFORE, boundary, final_receipt, jobs_on_its_date, next_day, on_its_date, open_lesson, partials, serve_on_its_date,
)


#: The delayed check's answer (``teacher_te6_helpers.KEY``) in other words: no verbatim quote of the sealed question,
#: so the lesson's guard shows it, but it gives the answer away.
GIVES_IT_AWAY = "Kestrel heron: the vector stretched by four."


def _written(tmp_path, monkeypatch):
    """A generated check committed by a partial receipt, its question written while the lesson stays open."""

    lesson = open_lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    boundary(lesson)
    lesson.run_jobs()
    check = lesson.check("n1")
    assert LD.ADMITTED in check.events and LD.READY not in check.events
    return lesson


def _latest_turn(lesson) -> int:
    return lesson.rows("SELECT MAX(seq) FROM lesson_turns WHERE lesson_id = ?", (lesson.lesson_id,))[0][0]


def _screens(lesson) -> list[tuple[int, str]]:
    """The check's screens at serve: ``(turn, verdict)`` in turn order."""

    return lesson.rows("SELECT turn_seq, verdict FROM lesson_delayed_screens WHERE lesson_id = ? ORDER BY turn_seq",
                       (lesson.lesson_id,))


def _job(lesson) -> tuple:
    return lesson.rows("SELECT state FROM followup_generation_jobs WHERE kind = 'lesson_delayed'")[0]


def test_written_and_not_screened_until_its_date_and_never_missing_meanwhile(tmp_path, monkeypatch):
    lesson = _written(tmp_path, monkeypatch)
    assert _job(lesson) == ("done",)  # writing it was the job's whole run
    [entry] = partials(lesson)[0]["receipt"]["delayed_checks"]
    assert entry["source"] == "generated" and entry["state"] == LD.BEING_WRITTEN
    later = utc_now_iso(on_its_date(lesson, hours=24 * 30))
    assert LD.state(lesson.repository, lesson.check("n1"), due=entry["due"], now=later)["state"] == LD.BEING_WRITTEN
    # Before its date no build asks for the screen.
    lesson.run_jobs()
    assert LD.READY not in lesson.check("n1").events


def test_with_no_display_after_its_screen_the_check_is_served(tmp_path, monkeypatch):
    lesson = _written(tmp_path, monkeypatch)
    serve_on_its_date(lesson)
    assert _job(lesson) == ("queued",)
    jobs_on_its_date(lesson, hours=1)
    check = lesson.check("n1")
    assert LD.READY in check.events and LD.SERVED not in check.events
    assert _screens(lesson) == [(_latest_turn(lesson), "passed")]
    serve_on_its_date(lesson, hours=2)
    check = lesson.check("n1")
    assert LD.SERVED in check.events and check.item_id in lesson.vault().practice_items
    assert check.events[LD.SERVED]["detail"]["screened_at_turn"] == _latest_turn(lesson)


def test_a_display_after_its_screen_sends_it_back_and_a_given_away_check_is_exposed_never_served(tmp_path,
                                                                                                monkeypatch):
    lesson = _written(tmp_path, monkeypatch)
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    assert LD.READY in lesson.check("n1").events
    lesson.act("reply", {"text": "Remind me?"}, turns=[{"message": f"Keep this in mind. {GIVES_IT_AWAY}"}])
    serve_on_its_date(lesson, hours=2)
    check = lesson.check("n1")
    assert LD.SERVED not in check.events and _job(lesson) == ("queued",)
    jobs_on_its_date(lesson, hours=3)
    check = lesson.check("n1")
    assert LD.EXPOSED in check.events and LD.SERVED not in check.events
    assert check.events[LD.EXPOSED]["reason"] in ("answer_shown", "restates_lesson", "same_as_lesson_check")
    assert _screens(lesson)[-1] == (_latest_turn(lesson), check.events[LD.EXPOSED]["reason"])
    serve_on_its_date(lesson, hours=4)
    assert check.item_id not in lesson.vault().practice_items


def test_a_second_passing_screen_is_recorded_and_the_serving_build_alone_publishes_it(tmp_path, monkeypatch):
    lesson = _written(tmp_path, monkeypatch)
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    lesson.act("reply", {"text": "Mm."}, turns=[{"message": "A picture of a stretch, nothing more."}])
    serve_on_its_date(lesson, hours=2)
    assert LD.SERVED not in lesson.check("n1").events
    jobs_on_its_date(lesson, hours=3)
    check = lesson.check("n1")
    # The job records the second screen and publishes nothing; one ready event, two screens.
    assert LD.SERVED not in check.events and check.item_id not in lesson.vault().practice_items
    first, second = _screens(lesson)
    assert first[1] == second[1] == "passed" and second[0] == _latest_turn(lesson) > first[0]
    serve_on_its_date(lesson, hours=4)
    check = lesson.check("n1")
    assert LD.SERVED in check.events and check.item_id in lesson.vault().practice_items
    assert check.events[LD.SERVED]["detail"]["screened_at_turn"] == second[0]
    # A queued screen is never queued twice: one row per check.
    assert len(lesson.rows("SELECT id FROM followup_generation_jobs WHERE kind = 'lesson_delayed'")) == 1


def test_a_turn_after_the_second_passing_screen_holds_publication_and_screens_again(tmp_path, monkeypatch):
    lesson = _written(tmp_path, monkeypatch)
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    lesson.act("reply", {"text": "Mm."}, turns=[{"message": "A picture of a stretch, nothing more."}])
    serve_on_its_date(lesson, hours=2)
    jobs_on_its_date(lesson, hours=3)
    lesson.act("reply", {"text": "And?"}, turns=[{"message": "Another picture."}])
    serve_on_its_date(lesson, hours=4)
    check = lesson.check("n1")
    assert LD.SERVED not in check.events and check.item_id not in lesson.vault().practice_items
    assert _job(lesson) == ("queued",)


def test_a_claimed_check_whose_file_was_not_written_is_never_published_after_its_lesson_went_on(tmp_path,
                                                                                               monkeypatch):
    """The serving build claims the check and fails before its file is written; the lesson goes on without a step's
    admission repairing it first (a writing view's recovery appends to the journal and drains no check). The next
    build does not publish the claimed check: it records it exposed (the lesson may have shown its answer after its
    screen, and only publication brings the item's own accounting). A step's admission repairs it before its turn
    instead: ``test_lesson_steps_ls6a_drain``."""

    from learnloop.followup_serve import publish
    from learnloop.scheduling import lesson_delayed_serve as LDS
    from learnloop.teacher import delayed_drain

    lesson = _written(tmp_path, monkeypatch)
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)

    def lost(*args, **kwargs):
        raise OSError("the disk went away")

    with monkeypatch.context() as patch:
        patch.setattr(publish, "write_parked_file", lost)
        serve_on_its_date(lesson, hours=2)
    check = lesson.check("n1")
    assert LD.SERVED in check.events and check.item_id not in lesson.vault().practice_items
    with monkeypatch.context() as patch:
        patch.setattr(delayed_drain, "drain_due", lambda *args, **kwargs: delayed_drain.DrainOutcome())
        lesson.act("reply", {"text": "Mm."}, turns=[{"message": "A picture of a stretch, nothing more."}])
    serve_on_its_date(lesson, hours=3)
    check = lesson.check("n1")
    assert LD.EXPOSED in check.events and check.events[LD.EXPOSED]["reason"] == LDS.SHOWN_BEFORE_PUBLICATION
    assert check.item_id not in lesson.vault().practice_items


def test_a_busy_serve_path_queues_one_screen_per_check(tmp_path, monkeypatch):
    from learnloop.followup_serve import queue

    lesson = _written(tmp_path, monkeypatch)
    for hour in range(3):
        serve_on_its_date(lesson, hours=hour)
    assert lesson.rows("SELECT state, attempt_count FROM followup_generation_jobs WHERE kind = 'lesson_delayed'") == [
        ("queued", 0)]
    assert queue.screen_lesson_delayed_again(lesson.repository, lesson.lesson_id, "n1") is False


def test_phone_only_use_past_its_date_is_screened_and_served_without_a_receipt_or_boundary(tmp_path, monkeypatch):
    """The learner left the lesson open and uses only the phone; the desktop's worker keeps running. No desktop
    boundary runs and no other receipt is written: the serving build and the job alone screen and serve the check."""

    lesson = _written(tmp_path, monkeypatch)

    def no_boundary(*args, **kwargs):
        raise AssertionError("no desktop boundary runs")

    monkeypatch.setattr(S, "partial_receipts_at", no_boundary)
    serve_on_its_date(lesson, hours=24 * 5)
    jobs_on_its_date(lesson, hours=24 * 5 + 1)
    serve_on_its_date(lesson, hours=24 * 5 + 2)
    check = lesson.check("n1")
    assert LD.SERVED in check.events and check.item_id in lesson.vault().practice_items
    assert len(partials(lesson)) == 1


def test_feedback_on_an_inline_check_that_states_the_answer_exposes_the_delayed_check(tmp_path, monkeypatch):
    """The real path: the learner answers another node's inline check; its grader's feedback (shown beside the result)
    states the delayed check's answer, though the inline check's committed solution does not. The delayed check is
    exposed at its screen and never served."""

    from tests.teacher_fakes import TeacherFake

    lesson = _written(tmp_path, monkeypatch)
    real = TeacherFake.run_blind_grading_proposal

    def with_feedback(self, context):
        return real(self, context).model_copy(update={"feedback_md": f"Right. {GIVES_IT_AWAY}"})

    monkeypatch.setattr(TeacherFake, "run_blind_grading_proposal", with_feedback)
    lesson.act("reply", {"text": "Ask me one."}, turns=[check_turn("n2")])
    lesson.act("answer_check", {"answer": "The eigenvalues solve det(A - tI) = 0."}, turns=[{"message": "Good."}],
               right=True)
    with lesson.repository.connection() as connection:
        results = [t["payload"] for t in store.turns(connection, lesson.lesson_id) if t["action"] == "check_result"]
    assert results and GIVES_IT_AWAY in str(results[-1]["grader_feedback"])  # shown beside the result
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    serve_on_its_date(lesson, hours=2)
    check = lesson.check("n1")
    assert LD.EXPOSED in check.events and LD.SERVED not in check.events


def test_a_question_written_after_its_lesson_closed_is_still_screened_only_when_served(tmp_path, monkeypatch):
    """Committed by a partial receipt, the lesson then closed, the question written after: neither the close nor the
    job's write screens it (a closed lesson's journal no longer moves, and its serve reads all of it)."""

    lesson = open_lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    boundary(lesson)
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    lesson.run_jobs()
    check = lesson.check("n1")
    assert LD.ADMITTED in check.events and LD.READY not in check.events
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    serve_on_its_date(lesson, hours=2)
    assert LD.SERVED in lesson.check("n1").events


@pytest.mark.parametrize("version", [BEFORE, "mvp-0.84"])
def test_below_the_tag_a_written_question_whose_job_runs_after_its_date_is_missing(tmp_path, monkeypatch, version):
    """The generated checks' reading below the open-lessons tag: the question was admitted after the close, its screen
    interrupted; the job's retry after the check's date records it missing, never screens it late."""

    from types import SimpleNamespace

    from learnloop.followup_run.jobs import process_next_job
    from learnloop.teacher import delayed_generated as DG

    lesson = open_lesson(tmp_path, monkeypatch, arm="generated", version=version)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    with monkeypatch.context() as patch:
        def interrupted(*args, **kwargs):
            raise RuntimeError("interrupted")

        patch.setattr(DG, "screen_and_commit", interrupted)
        # One run: it writes the question and is interrupted at its screen; its retry waits for a later run.
        process_next_job(lesson.vault(), lesson.repository, owner="test",
                         clients=SimpleNamespace(author=lesson.delayed_author), clock=lesson.clock())
    check = lesson.check("n1")
    assert LD.ADMITTED in check.events and LD.READY not in check.events
    [entry] = [e for e in lesson.receipt_entries() if e.get("node_id") == "n1"]
    next_day(lesson, 60)
    assert entry["due"] < utc_now_iso(lesson.clock())[:10]
    lesson.run_jobs()
    check = lesson.check("n1")
    # The date's refusal, never a screen run late (a screen's verdict records its receipt).
    assert LD.MISSING in check.events and LD.READY not in check.events
    assert "screen" not in check.events[LD.MISSING]["detail"]


# -- what the lesson displays after a commitment: feedback and probes ------------------------------------------------


def _with_feedback(monkeypatch, text: str) -> None:
    """The grader's feedback on every check and probe answer is ``text`` (the grade itself unchanged)."""

    from tests.teacher_fakes import TeacherFake

    real = TeacherFake.run_blind_grading_proposal
    monkeypatch.setattr(TeacherFake, "run_blind_grading_proposal",
                        lambda self, context: real(self, context).model_copy(update={"feedback_md": text}))


def _not_cold(lesson, item_id: str, clock) -> bool:
    """An answer on the item now, on your own: whether the one eligibility decision would not have served it cold."""

    from learnloop import serve_eligibility
    from tests.teacher_te6_helpers import answer_check

    attempt_id = answer_check(lesson, item_id, clock)
    [(created_at, lo)] = lesson.rows("SELECT a.created_at, a.learning_object_id FROM practice_attempts a WHERE a.id = ?",
                                     (attempt_id,))
    return serve_eligibility.check_once_at_attempt(
        lesson.repository, practice_item_id=item_id, learning_object_id=lo, attempt_id=attempt_id,
        attempt_at=created_at, check_created_at=None).verdict != serve_eligibility.SERVE


def _committed_vault_item(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    boundary(lesson)
    [entry] = partials(lesson)[0]["receipt"]["delayed_checks"]
    item = lesson.vault().practice_items[entry["item_id"]]
    return lesson, item


def _probe_served(lesson, prompt: str) -> None:
    from tests.teacher_te2_probes_helpers import READING, ProbeAuthor

    lesson.author = ProbeAuthor(prompt=prompt)
    lesson.act("reply", {"text": "Test me."}, turns=[{
        "message": "One quick question first.",
        "requests": [{"action": "serve_probe", "node": "n2", "readings": [READING], "p": 0.4}]}])
    lesson.generate()
    lesson.look()
    from learnloop.teacher import probes as PR

    with lesson.repository.connection() as connection:
        assert [p.status for p in PR.probes(store.turns(connection, lesson.lesson_id))] == ["served"]


def test_inline_feedback_that_gives_a_committed_vault_items_answer_makes_its_answer_not_cold(tmp_path, monkeypatch):
    lesson, item = _committed_vault_item(tmp_path, monkeypatch)
    _with_feedback(monkeypatch, f"Right. Compare: {item.expected_answer}")
    lesson.act("reply", {"text": "Ask me one."}, turns=[check_turn("n2")])
    lesson.act("answer_check", {"answer": "The eigenvalues solve det(A - tI) = 0."}, turns=[{"message": "Good."}],
               right=True)
    with lesson.repository.connection() as connection:
        [result] = [t["payload"] for t in store.turns(connection, lesson.lesson_id) if t["action"] == "check_result"]
    assert result["grader_feedback"] and item.id in {row["practice_item_id"] for row in result["exposure_identities"]}
    assert _not_cold(lesson, item.id, on_its_date(lesson))


def test_probe_feedback_that_gives_a_committed_vault_items_answer_makes_its_answer_not_cold(tmp_path, monkeypatch):
    lesson, item = _committed_vault_item(tmp_path, monkeypatch)
    _with_feedback(monkeypatch, f"Right. Compare: {item.expected_answer}")
    _probe_served(lesson, "For the map [[3,0],[0,7]], name a vector it only stretches, and by how much.")
    lesson.act("answer_probe", {"answer": "(1, 0), stretched by three", "tap": 3}, turns=[{"message": "Good."}])
    with lesson.repository.connection() as connection:
        [result] = [t["payload"] for t in store.turns(connection, lesson.lesson_id) if t["action"] == "probe_result"]
    assert result["grader_feedback"] and item.id in {row["practice_item_id"] for row in result["exposure_identities"]}
    assert _not_cold(lesson, item.id, on_its_date(lesson))


def test_feedback_after_a_generated_check_is_published_makes_its_answer_not_cold(tmp_path, monkeypatch):
    from learnloop.attempts.delayed_check_exposure import answer_exposure

    lesson = _written(tmp_path, monkeypatch)
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    serve_on_its_date(lesson, hours=2)
    check = lesson.check("n1")
    assert check.item_id in lesson.vault().practice_items  # published
    _with_feedback(monkeypatch, f"Right. {GIVES_IT_AWAY}")
    lesson.act("reply", {"text": "Ask me one."}, turns=[check_turn("n2")])
    lesson.act("answer_check", {"answer": "The eigenvalues solve det(A - tI) = 0."}, turns=[{"message": "Good."}],
               right=True)
    exposure = answer_exposure(lesson.repository, check.item_id, at=utc_now_iso(on_its_date(lesson, hours=3)))
    assert exposure is not None and exposure["reason"] == "answer_shown_since"


def test_a_probe_whose_premise_gives_the_answer_exposes_the_check_answered_or_retired_unanswered(tmp_path, monkeypatch):
    for answered in (True, False):
        lesson = _written(tmp_path / str(answered), monkeypatch)
        _probe_served(lesson, f"Given that {GIVES_IT_AWAY} what does it do to (0, 1)?")
        if answered:
            lesson.act("answer_probe", {"answer": "stretches it by nine", "tap": 3}, turns=[{"message": "Good."}])
        else:
            lesson.act("close")  # the open probe is retired unused with its lesson
            from learnloop.teacher import probes as PR

            with lesson.repository.connection() as connection:
                assert [p.status for p in PR.probes(store.turns(connection, lesson.lesson_id))] == ["retired"]
        serve_on_its_date(lesson)
        jobs_on_its_date(lesson, hours=1)
        check = lesson.check("n1")
        assert LD.EXPOSED in check.events and LD.SERVED not in check.events, answered


def _probe_file(lesson):
    from learnloop.teacher import probes as PR

    with lesson.repository.connection() as connection:
        [probe] = PR.probes(store.turns(connection, lesson.lesson_id))
    [path] = list(lesson.paths.root.rglob(f"practice-items/{probe.item_id}.yaml"))
    return path


def _verdicts(lesson) -> list[str]:
    return [verdict for _turn, verdict in _screens(lesson)]


@pytest.mark.parametrize("recorded", [False, True])
def test_a_served_probe_whose_item_cannot_be_read_back_leaves_the_check_unserved_and_screened_again(
        tmp_path, monkeypatch, recorded):
    """A served probe's item gone fails the screen closed, whether or not its ``probe_served`` row records the question
    it displayed (the screen also compares the candidate with the probe's solution and lineage, which only the item
    holds); nothing terminal is recorded, so once the item is back the check is screened again on the real comparison
    and passes."""

    from learnloop.teacher import probes as PR

    lesson = _written(tmp_path, monkeypatch)
    _probe_served(lesson, "For the map [[3,0],[0,7]], name a vector it only stretches, and by how much.")
    if not recorded:
        with lesson.repository.connection() as connection:
            connection.execute("UPDATE lesson_turn_payloads SET payload_json = json_remove(payload_json, '$.question') "
                               "WHERE turn_id IN (SELECT id FROM lesson_turns WHERE lesson_id = ? AND action = ?)",
                               (lesson.lesson_id, PR.SERVED))
            connection.commit()
    path = _probe_file(lesson)
    saved = path.read_text(encoding="utf-8")
    path.unlink()
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    check = lesson.check("n1")
    # No verdict at all: nothing could be compared, so nothing is recorded that would decide or block a later screen.
    assert _verdicts(lesson) == []
    assert not {LD.EXPOSED, LD.MISSING, LD.READY, LD.SERVED} & set(check.events)
    path.write_text(saved, encoding="utf-8")
    serve_on_its_date(lesson, hours=2)
    jobs_on_its_date(lesson, hours=3)
    check = lesson.check("n1")
    assert _verdicts(lesson)[-1] == "passed" and LD.READY in check.events and LD.EXPOSED not in check.events


def test_a_check_the_probes_solution_gives_away_is_still_refused_once_the_probes_item_is_back(tmp_path, monkeypatch):
    """The item comes back carrying a solution that gives the check's answer away (admission never serves such a probe,
    so the file is restored that way here): the retried screen compares for real and refuses the check."""

    from learnloop.vault.yaml_io import read_yaml, write_yaml_atomic
    from tests.teacher_te6_helpers import KEY

    lesson = _written(tmp_path, monkeypatch)
    _probe_served(lesson, "Name the bird the riddle hides.")
    path = _probe_file(lesson)
    data = read_yaml(path)
    path.unlink()
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    assert not {LD.EXPOSED, LD.MISSING} & set(lesson.check("n1").events)
    data["expected_answer"] = KEY
    write_yaml_atomic(path, data)
    serve_on_its_date(lesson, hours=2)
    jobs_on_its_date(lesson, hours=3)
    assert lesson.check("n1").events[LD.EXPOSED]["reason"] == "same_as_lesson_check"


@pytest.mark.parametrize("late", [False, True])
def test_a_closed_lessons_check_its_close_could_not_compare_is_screened_again_at_serve(tmp_path, monkeypatch, late):
    """At the close too: a served probe's item gone leaves the generated check written and undecided (never missing),
    and once the item is back the serving build has its job screen it again, on its date or after it (a written
    question is never late); it passes."""

    from tests.teacher_te8a_helpers import open_lesson

    lesson = open_lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.run_jobs()  # the question written while the lesson is open; the close screens it
    _probe_served(lesson, "For the map [[3,0],[0,7]], name a vector it only stretches, and by how much.")
    path = _probe_file(lesson)
    saved = path.read_text(encoding="utf-8")
    path.unlink()
    lesson.act("close")
    check = lesson.check("n1")
    assert LD.ADMITTED in check.events and not {LD.MISSING, LD.EXPOSED, LD.READY} & set(check.events)
    path.write_text(saved, encoding="utf-8")
    from datetime import datetime, timedelta
    from types import SimpleNamespace

    from learnloop.clock import FrozenClock
    from learnloop.followup_run.jobs import process_next_job
    from tests.teacher_te8a_helpers import serve_today

    due = next(entry["due"] for entry in final_receipt(lesson)["delayed_checks"] if entry.get("node_id") == "n1")
    noon = datetime.fromisoformat(f"{due}T12:00:00+00:00") + timedelta(days=3 if late else 0)
    serve_today(lesson, FrozenClock(noon))
    while process_next_job(lesson.vault(), lesson.repository, owner="test",
                           clients=SimpleNamespace(author=lesson.delayed_author),
                           clock=FrozenClock(noon + timedelta(hours=1))):
        pass
    check = lesson.check("n1")
    assert LD.READY in check.events and not {LD.MISSING, LD.EXPOSED} & set(check.events)


@pytest.mark.parametrize("kin", ["same_solution", "shared_lineage"])
def test_a_served_probes_recorded_question_never_stands_in_for_its_solution_and_lineage(tmp_path, monkeypatch, kin):
    """A candidate the probe's solution gives away, or that shares the probe's lineage, is refused while the probe's
    item is there; with the item gone the screen fails closed rather than passing it on the recorded question alone."""

    from dataclasses import replace

    from learnloop.teacher import delayed_generated as DG
    from learnloop.teacher import displays as DS

    lesson = _written(tmp_path, monkeypatch)
    _probe_served(lesson, "For the map [[3,0],[0,7]], name a vector it only stretches, and by how much.")
    with lesson.repository.connection() as connection:
        row = store.lesson(connection, lesson.lesson_id)
        turns = store.turns(connection, lesson.lesson_id)
    [probe_item] = DS.served_probe_items(turns)
    vault = lesson.vault()
    probe = vault.practice_items[probe_item].model_copy(update={"family_id": "fam_shared"})
    vault.practice_items[probe_item] = probe
    candidate = probe.model_copy(update={
        "id": "pi_candidate", "prompt": "Name the bird the riddle hides, and the number it carries.",
        **({"family_id": None} if kin == "same_solution"
           else {"family_id": "fam_shared", "expected_answer": "an unrelated wren, eleven"})})

    def gate(holding):
        inputs = DS.screen_inputs(holding, row, turns, DS.book(turns).passages, list(DS.minted(turns).values()), None,
                                  [])
        exposure = DG.exposure_of(holding, inputs["texts"], inputs["minted"], inputs["shown"],
                                  unrecoverable=inputs.get("unrecoverable") or ())
        return DG.screen(candidate, exposure)[0]

    assert gate(vault) == ("same_as_lesson_check" if kin == "same_solution" else "restates_lesson")
    gone = replace(vault, practice_items={key: value for key, value in vault.practice_items.items()
                                          if key != probe_item})
    assert gate(gone) == DG.UNRECOVERABLE_GATE


# -- a served probe's question is a display like any other ------------------------------------------------------------


def _probe_entry(lesson) -> dict:
    with lesson.repository.connection() as connection:
        [entry] = [t["payload"] for t in store.turns(connection, lesson.lesson_id) if t["action"] == "probe_served"]
    return entry


def test_a_question_whose_premise_gives_a_published_checks_answer_left_unanswered_makes_it_not_cold(tmp_path,
                                                                                                    monkeypatch):
    from learnloop.attempts.delayed_check_exposure import answer_exposure

    lesson = _written(tmp_path, monkeypatch)
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    serve_on_its_date(lesson, hours=2)
    check = lesson.check("n1")
    assert check.item_id in lesson.vault().practice_items  # published
    _probe_served(lesson, f"Given that {GIVES_IT_AWAY} what does it do to (0, 1)?")  # served, never answered
    entry = _probe_entry(lesson)
    assert {entry["item_id"], check.item_id} <= {row["practice_item_id"] for row in entry["exposure_identities"]}
    exposure = answer_exposure(lesson.repository, check.item_id, at=utc_now_iso(on_its_date(lesson, hours=3)))
    assert exposure is not None and exposure["reason"] == "answer_shown_since"


def test_a_question_whose_premise_gives_a_committed_vault_items_answer_left_unanswered_makes_it_not_cold(
        tmp_path, monkeypatch):
    lesson, item = _committed_vault_item(tmp_path, monkeypatch)
    _probe_served(lesson, f"Given that {item.expected_answer}, what does the map do to (0, 1)?")
    entry = _probe_entry(lesson)
    assert {entry["item_id"], item.id} <= {row["practice_item_id"] for row in entry["exposure_identities"]}
    assert _not_cold(lesson, item.id, on_its_date(lesson))


@pytest.mark.parametrize("below", [False, True])
def test_below_the_tag_a_served_question_writes_no_reveal_and_freezes_only_its_own_item(tmp_path, monkeypatch, below):
    from learnloop.teacher import checks as CK

    lesson = open_lesson(tmp_path, monkeypatch, version=BEFORE if below else None)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    los = set(S.load_state(lesson.repository, lesson.lesson_id).los)
    item = next(i for i in sorted(lesson.vault().practice_items.values(), key=lambda i: i.id)
                if i.learning_object_id in los and not CK.lesson_item(i) and i.expected_answer)
    def revealed() -> set[str]:
        return {row[0] for row in lesson.rows("SELECT practice_item_id FROM reveal_events WHERE basis = ?",
                                              (f"lesson:{lesson.lesson_id}",))}

    assert item.id not in revealed()
    _probe_served(lesson, f"Given that {item.expected_answer}, what does the map do to (0, 1)?")
    entry = _probe_entry(lesson)
    frozen = [row["practice_item_id"] for row in entry["exposure_identities"]]
    if below:
        assert item.id not in revealed() and frozen == [entry["item_id"]]
    else:
        assert item.id in revealed() and item.id in frozen and entry["item_id"] not in revealed()
