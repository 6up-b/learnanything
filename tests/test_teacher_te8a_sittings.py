"""Teacher v2 TE8a: when a lesson's sitting ended, and what its checks owe (the second review's findings; spec_teacher_v2
§8.3 D, §7.2).

* A lesson turn records the desktop app session that holds it; a session's end receipts a lesson at the lesson's own
  last activity, never at the session's last practice checkpoint; a lesson carried into a starting session is not
  receipted there; a crash leftover is recovered at the desktop's next opening, a session the phone ended or adopted at
  the desktop's next boundary, and a desktop left running at its first plan build of a new day.
* Exposure is about the check's own question and answer, never its topic: another node's inline check on the topic
  leaves a ready check served (and is recorded as a fact on the check); a display of its answer still withdraws it.
* A screen the job could not run from current inputs is owed, durably, and done at the next boundary; a question
  written on time is never missing for that alone.
* Availability and the dry minutes leave out the items other checks wait on.
* Settlement builds the lesson's exposure once per journal sequence and only when a check can still move.
* A check withdrawn because its lesson showed it is a delivery failure, named as such, not a wrong answer.

Every model is a fake; no network.
"""

from __future__ import annotations

import json

from learnloop.clock import utc_now_iso
from learnloop.scheduling import lesson_delayed as LD
from learnloop.teacher import delayed_generated as DG
from learnloop.teacher import open_lessons as OL
from learnloop.teacher import service as S
from tests.teacher_fakes import check_turn, close_turn, landed_turn
from tests.teacher_te6_helpers import KEY, answer_check, due_clock, serve_today
from tests.teacher_te8a_helpers import BEFORE, at_open, commitments, final_receipt, next_day, open_lesson, partials


def _desktop_session(lesson, session_id: str = "ses_1") -> str:
    at = utc_now_iso(lesson.clock())
    with lesson.repository.atomic():
        lesson.repository.connection().execute(
            "INSERT INTO sessions(id, started_at, updated_at) VALUES (?, ?, ?)", (session_id, at, at))
    return session_id


def _last_turn_at(lesson) -> str:
    return lesson.rows("SELECT MAX(created_at) FROM lesson_turns WHERE lesson_id = ?", (lesson.lesson_id,))[0][0]


def _at_session_end(lesson, *, continuing=()):
    return S.partial_receipts_at_session_end(lesson.vault(), lesson.repository, origin=OL.DESKTOP,
                                             continuing=continuing, clock=lesson.clock())


# -- which session holds a lesson, and when its sitting ended ---------------------------------------------------------


def test_a_lesson_turn_records_the_desktop_session_that_holds_it(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    _desktop_session(lesson)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    refs = [json.loads(raw) for (raw,) in lesson.rows(
        "SELECT refs_json FROM lesson_turns WHERE lesson_id = ? AND actor = 'learner'", (lesson.lesson_id,))]
    assert refs and all(ref.get(OL.APP_SESSION_REF) == "ses_1" for ref in refs)


def test_a_session_end_receipts_the_lesson_at_its_own_last_activity(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    _desktop_session(lesson)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    last = _last_turn_at(lesson)
    lesson.repository.end_session("ses_1", clock=lesson.clock())
    assert _at_session_end(lesson) == [lesson.lesson_id]
    [partial] = partials(lesson)
    assert partial["session_ended_at"] == last
    assert partial["receipt"]["session"]["how"] == OL.APP_SESSION_ENDED
    assert partial["receipt"]["session"]["app_session_id"] == "ses_1"


def test_start_session_receipts_a_lesson_whose_activity_the_ended_sessions_row_omits(tmp_path, monkeypatch):
    """The replaced session's row ends at its last practice activity (here, its start): the lesson taught after that,
    with no practice checkpoint, is still receipted, at its own last activity."""

    lesson = open_lesson(tmp_path, monkeypatch)
    _desktop_session(lesson)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    last = _last_turn_at(lesson)
    lesson.repository.start_session_exclusive({"energy": None, "sleep_quality": None, "available_minutes": None,
                                               "notes_md_path": None}, None, clock=lesson.clock())
    ended = lesson.rows("SELECT ended_at FROM sessions WHERE id = 'ses_1'")[0][0]
    assert ended is not None and ended < last
    assert _at_session_end(lesson) == [lesson.lesson_id]
    assert partials(lesson)[0]["session_ended_at"] == last


def test_a_lesson_continued_across_start_session_is_not_receipted_there(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    _desktop_session(lesson)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.repository.start_session_exclusive({"energy": None, "sleep_quality": None, "available_minutes": None,
                                               "notes_md_path": None}, None, clock=lesson.clock())
    assert _at_session_end(lesson, continuing=[lesson.lesson_id]) == []
    lesson.act("reply", {"text": "Next?"}, turns=[landed_turn("n2")])
    [second] = [row[0] for row in lesson.rows("SELECT id FROM sessions WHERE ended_at IS NULL")]
    lesson.repository.end_session(second, clock=lesson.clock())
    assert _at_session_end(lesson) == [lesson.lesson_id]
    [partial] = partials(lesson)
    assert [node["id"] for node in partial["receipt"]["nodes"]] == ["n1", "n2"]
    assert partial["receipt"]["session"]["app_session_id"] == second


def test_a_crash_leftover_is_recovered_at_the_desktops_next_opening_even_days_later(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    _desktop_session(lesson)  # the app quits without ending it
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    last = _last_turn_at(lesson)
    # This process's own live session is no leftover.
    assert S.partial_receipts_at_open(lesson.vault(), lesson.repository, origin=OL.DESKTOP, live_session_id="ses_1",
                                      clock=lesson.clock()) == []
    next_day(lesson, 3)
    assert at_open(lesson) == [lesson.lesson_id]
    [partial] = partials(lesson)
    assert partial["session_ended_at"] == last and partial["receipt"]["session"]["how"] == OL.APP_SESSION_ABANDONED


def test_sessions_the_phone_ended_or_adopted_are_swept_at_the_next_desktop_boundary(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    _desktop_session(lesson)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    with lesson.repository.atomic():
        lesson.repository.connection().execute(
            "INSERT INTO session_handoffs(id, session_id, kind, from_device_id, to_device_id, generation, at) "
            "VALUES ('h1', 'ses_1', 'adopt', NULL, 'phone_1', 0, ?)", (utc_now_iso(lesson.clock()),))
    # The phone's own request is no desktop boundary.
    assert S.partial_receipts_at_session_end(lesson.vault(), lesson.repository, origin=None,
                                             clock=lesson.clock()) == []
    # The desktop's next boundary (a session start with nothing open on the desktop) sweeps it.
    assert _at_session_end(lesson) == [lesson.lesson_id]
    assert partials(lesson)[0]["receipt"]["session"]["how"] == OL.APP_SESSION_ADOPTED


def test_a_desktop_left_running_reconciles_at_its_first_plan_build_of_a_new_day(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    _desktop_session(lesson)  # still open: the desktop never quit
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    last = _last_turn_at(lesson)
    assert S.partial_receipts_on_new_day(lesson.vault(), lesson.repository, origin=OL.DESKTOP,
                                         clock=lesson.clock()) == []  # the same day: nothing ended
    next_day(lesson)
    assert S.partial_receipts_on_new_day(lesson.vault(), lesson.repository, origin=None,
                                         clock=lesson.clock()) == []  # never the phone's
    assert S.partial_receipts_on_new_day(lesson.vault(), lesson.repository, origin=OL.DESKTOP,
                                         clock=lesson.clock()) == [lesson.lesson_id]
    [partial] = partials(lesson)
    assert partial["session_ended_at"] == last and partial["receipt"]["session"]["how"] == OL.LOCAL_DAY_ENDED


def test_a_lesson_active_today_is_not_reconciled_on_a_new_day(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    _desktop_session(lesson)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    next_day(lesson)  # past midnight, still on the lesson
    lesson.act("reply", {"text": "And?"}, turns=[{"message": "One more thing."}])
    assert S.partial_receipts_on_new_day(lesson.vault(), lesson.repository, origin=OL.DESKTOP,
                                         clock=lesson.clock()) == []


# -- exposure is about this check's answer, not its topic -------------------------------------------------------------


def _ready_generated(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    next_day(lesson)
    at_open(lesson)
    lesson.run_jobs()
    assert LD.READY in lesson.check("n1").events
    return lesson


def test_another_nodes_inline_check_on_the_topic_leaves_the_ready_check_served_and_is_recorded(tmp_path,
                                                                                               monkeypatch):
    lesson = _ready_generated(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Ask me one."}, turns=[check_turn("n2")])
    lesson.act("answer_check", {"answer": "The eigenvalues solve det(A - tI) = 0."}, turns=[{"message": "Right."}],
               right=True)
    check = lesson.check("n1")
    serve_today(lesson, due_clock(check))
    assert LD.SERVED in lesson.check("n1").events and LD.EXPOSED not in lesson.check("n1").events
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    [entry] = [e for e in final_receipt(lesson)["delayed_checks"] if e.get("node_id") == "n1"]
    assert entry["taught_again_after_commitment"] == 1  # a fact for later analysis; it decided nothing


def test_a_display_of_the_checks_own_answer_still_withdraws_it(tmp_path, monkeypatch):
    lesson = _ready_generated(tmp_path, monkeypatch)
    check = lesson.check("n1")
    vault = lesson.vault()
    shown = DG.exposure_of(vault, [f"Remember: {KEY}."], [], [])
    assert DG.expose_if_given_away(vault, lesson.repository, check, exposure=shown, reason=S.EXPOSED_IN_LESSON,
                                   clock=lesson.clock())
    serve_today(lesson, due_clock(check))
    assert LD.EXPOSED in lesson.check("n1").events and LD.SERVED not in lesson.check("n1").events


# -- owed screening ---------------------------------------------------------------------------------------------------


def test_a_screen_owed_after_a_brief_resume_is_done_at_the_next_boundary_and_never_reads_missing(tmp_path,
                                                                                                 monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    next_day(lesson)
    at_open(lesson)
    lesson.act("reply", {"text": "Just checking in."}, turns=[{"message": "Welcome back."}])  # a brief resume
    lesson.run_jobs()  # the question is written after that step's settlement
    check = lesson.check("n1")
    assert LD.ADMITTED in check.events and LD.READY not in check.events
    assert lesson.rows("SELECT state, last_error FROM followup_generation_jobs WHERE kind = 'lesson_delayed'") == [
        ("queued", "screening_owed")]
    next_day(lesson, 6)  # the learner left; the check's date passes while its screen is owed
    [entry] = partials(lesson)[0]["receipt"]["delayed_checks"]
    assert entry["due"] < utc_now_iso(lesson.clock())[:10]
    assert LD.state(lesson.repository, check, due=entry["due"],
                    now=utc_now_iso(lesson.clock()))["state"] == LD.BEING_WRITTEN
    at_open(lesson)
    check = lesson.check("n1")
    assert LD.READY in check.events
    lesson.run_jobs()  # the job's retry finds it screened and is done
    assert lesson.rows("SELECT state FROM followup_generation_jobs WHERE kind = 'lesson_delayed'") == [("done",)]


# -- availability ------------------------------------------------------------------------------------------------------


def _only_item_held(tmp_path, monkeypatch, version=None):
    lesson = open_lesson(tmp_path, monkeypatch, version=version)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    if version is None:
        next_day(lesson)
        at_open(lesson)
    else:
        lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    [(_key, held)] = [(key, item) for key, item in commitments(lesson) if ":retention:" in key]
    for item in ("pi_eig_1", "pi_eig_2", "pi_eig_3"):
        if item != held:
            answer_check(lesson, item, lesson.clock())
    return lesson, held


def test_availability_and_the_dry_minutes_leave_out_an_item_another_check_waits_on(tmp_path, monkeypatch):
    from learnloop.daily_plan import check_inputs as CI

    lesson, held = _only_item_held(tmp_path, monkeypatch)
    vault, now = lesson.vault(), utc_now_iso(lesson.clock())
    assert CI.eligible_now(vault, lesson.repository, "lo_eigen") is False
    minutes = CI.dry_check_minutes(vault, lesson.repository, "lo_eigen", as_of=now)
    assert minutes.item_id is None and minutes.basis == CI.UNKNOWN_ITEM_ESTIMATE
    sensors = CI.check_sensors(vault, lesson.repository, "lo_eigen", purpose="retention", ordinal=0, now_iso=now,
                               trials=None)
    assert sensors["generated"] == {"would_generate": True, "priced": False}


def test_below_the_tag_availability_reads_as_before(tmp_path, monkeypatch):
    from learnloop.daily_plan import check_inputs as CI

    lesson, held = _only_item_held(tmp_path, monkeypatch, version=BEFORE)
    vault = lesson.vault()
    assert CI.eligible_now(vault, lesson.repository, "lo_eigen") is True
    sensors = CI.check_sensors(vault, lesson.repository, "lo_eigen", purpose="retention", ordinal=0,
                               now_iso=utc_now_iso(lesson.clock()), trials=None)
    assert "generated" not in sensors


# -- settlement's work ------------------------------------------------------------------------------------------------


def test_settlement_builds_exposure_once_per_journal_sequence_and_not_for_terminal_checks(tmp_path, monkeypatch):
    lesson = _ready_generated(tmp_path, monkeypatch)
    calls = []
    real = S.displayed_texts

    def counted(state, **kwargs):
        calls.append(state.lesson_id)
        return real(state, **kwargs)

    monkeypatch.setattr(S, "displayed_texts", counted)
    state = S.load_state(lesson.repository, lesson.lesson_id)
    vault = lesson.vault()
    S.settle_partial_checks(vault, lesson.repository, state, clock=lesson.clock())
    built = len(calls)
    assert built > 0
    S.settle_partial_checks(vault, lesson.repository, state, clock=lesson.clock())
    assert len(calls) == built  # one journal sequence, one exposure: the second settlement reuses it
    check = lesson.check("n1")
    DG.expose_if_given_away(vault, lesson.repository, check, exposure=DG.exposure_of(vault, [KEY], [], []),
                            reason=S.EXPOSED_IN_LESSON, clock=lesson.clock())
    calls.clear()
    S.settle_partial_checks(vault, lesson.repository, S.load_state(lesson.repository, lesson.lesson_id),
                            clock=lesson.clock())
    assert calls == []  # nothing can move: no exposure is built


def test_a_boundary_reads_no_lesson_without_a_partial_receipt_to_settle(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[{"message": "A picture first."}])
    loads = []
    real = S.load_state

    def counted(repository, lesson_id):
        loads.append(lesson_id)
        return real(repository, lesson_id)

    monkeypatch.setattr(S, "load_state", counted)
    assert at_open(lesson) == []
    assert loads == []


# -- the delivery reason ----------------------------------------------------------------------------------------------


def test_a_check_withdrawn_because_its_lesson_showed_it_is_a_delivery_failure_named_as_such(tmp_path, monkeypatch):
    from learnloop.daily_plan import check_delivery as CD

    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    next_day(lesson)
    at_open(lesson)
    [entry] = partials(lesson)[0]["receipt"]["delayed_checks"]
    prompt = lesson.vault().practice_items[entry["item_id"]].prompt
    lesson.act("reply", {"text": "Show me one."}, turns=[{"message": f"Try this one: {prompt}"}])
    [trial] = [t for t in CD.classify(lesson.repository, as_of="2999-01-01T00:00:00Z")
               if t.key == f"lesson:{lesson.lesson_id}:retention:n1"]
    assert trial.outcome == CD.FAILURE and trial.reason == CD.WITHDRAWN_SHOWN_IN_LESSON
