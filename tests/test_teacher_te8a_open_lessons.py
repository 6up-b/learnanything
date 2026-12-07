"""Teacher v2 TE8a: open lessons leave partial records and are offered to pick up (spec_teacher_v2 §8.3 D, §7.2 step
1, §8.4's last row).

A lesson opened at the open-lessons tag and left open writes a partial receipt when its session ends (an app session
with a recorded end, else the local day of its last activity), noticed by the first reader; it records the nodes that
landed and commits their delayed retention checks then, dated from the session's end. Resuming and finishing never
commits or counts a node twice. An open lesson is a ``resume`` lesson candidate and never a new one. Below the tag,
and for a lesson opened below it, nothing of this exists.

Every model is a fake (``TeacherFake``, ``DelayedAuthor``); no network.
"""

from __future__ import annotations

import json
from datetime import timedelta

import pytest

from learnloop.algorithm_versions import OPEN_LESSONS_ALGORITHM_VERSION, SUCCESSOR_CHAIN
from learnloop.clock import FrozenClock, utc_now_iso
from learnloop.db.stores import lessons as store
from learnloop.scheduling import lesson_delayed as LD
from learnloop.teacher import open_lessons as OL
from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault
from tests.teacher_fakes import close_turn, landed_turn, plan_turn
from tests.teacher_te1b_suggestions_helpers import shown  # noqa: F401 - the card's draw, shown (a fixture)
from tests.teacher_te6_helpers import T0, DelayedLesson, force_arm

#: The tag before open lessons.
BEFORE = SUCCESSOR_CHAIN[SUCCESSOR_CHAIN.index(OPEN_LESSONS_ALGORITHM_VERSION) - 1]


def _lesson(tmp_path, monkeypatch, *, arm: str = "vault", version: str | None = None) -> DelayedLesson:
    force_arm(monkeypatch, arm)
    kwargs = {"version": version} if version else {}
    return DelayedLesson(tmp_path, [plan_turn], **kwargs)


def _partials(lesson: DelayedLesson) -> list[dict]:
    with lesson.repository.connection() as connection:
        return store.partial_receipts(connection, lesson.lesson_id)


def _final(lesson: DelayedLesson) -> dict:
    with lesson.repository.connection() as connection:
        return store.receipt(connection, lesson.lesson_id)


def _commitments(lesson: DelayedLesson) -> list[tuple[str, str]]:
    """Each lesson check commitment (every version): ``("lesson:<id>:<purpose>:<node>", its target item)``."""

    rows = lesson.rows("SELECT v.provenance_json, t.target_ref FROM commitments c "
                       "JOIN commitment_versions v ON v.commitment_id = c.id "
                       "JOIN commitment_target_versions t ON t.commitment_version_id = v.id "
                       "WHERE c.created_action = 'test_me_later' ORDER BY c.created_at, c.id")
    out = []
    for raw, target in rows:
        provenance = json.loads(raw or "{}")
        out.append((f"lesson:{provenance.get('lesson_id')}:{provenance.get('purpose')}:"
                    f"{provenance.get('node_id') or 'lesson'}", str(target)))
    return out


def _next_day(lesson: DelayedLesson, days: int = 1) -> None:
    lesson.days += days


# -- the partial receipt ----------------------------------------------------------------------------------------------


def test_a_lesson_left_open_writes_one_partial_receipt_with_its_landed_node_and_its_check(tmp_path, monkeypatch):
    lesson = _lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    landed_at = lesson.rows("SELECT MAX(created_at) FROM lesson_turns WHERE lesson_id = ?", (lesson.lesson_id,))[0][0]
    # The same day nothing has ended: the learner may still be on the lesson.
    assert S.notice_open_lessons(lesson.vault(), lesson.repository, clock=lesson.clock()) == []
    assert _partials(lesson) == [] and _commitments(lesson) == []

    _next_day(lesson)
    clock = lesson.clock()
    assert S.notice_open_lessons(lesson.vault(), lesson.repository, clock=clock) == [lesson.lesson_id]
    # A second reader noticing the same end writes nothing more.
    assert S.notice_open_lessons(lesson.vault(), lesson.repository, clock=lesson.clock()) == []
    [partial] = _partials(lesson)
    receipt = partial["receipt"]
    assert partial["session_ended_at"] == landed_at and receipt["session"]["how"] == OL.LOCAL_DAY_ENDED
    assert [(n["id"], n["lo_id"], n["status"]) for n in receipt["nodes"]] == [("n1", "lo_eigen", "landed")]
    # Its retention check is committed now, dated from the session's end; the transfer check waits for the close.
    [entry] = receipt["delayed_checks"]
    assert entry["purpose"] == "retention" and entry["node_id"] == "n1" and entry["source"] == "vault"
    assert entry["state"] == LD.READY and entry["commitment_id"]
    assert entry["due"] == (T0 + timedelta(days=entry["days"])).strftime("%Y-%m-%d")
    assert _commitments(lesson) == [(f"lesson:{lesson.lesson_id}:retention:n1", entry["item_id"])]
    assert LD.READY in lesson.check("n1").events
    # AD's guard judges the partial receipt by the same record a close writes.
    assert {"reveals", "passages", "readings", "shown_items"} <= set(receipt["exposure"])
    # The lesson is still open.
    assert lesson.rows("SELECT closed_at FROM lessons WHERE id = ?", (lesson.lesson_id,)) == [(None,)]


def test_a_session_that_landed_nothing_new_writes_none(tmp_path, monkeypatch):
    lesson = _lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[{"message": "First, a picture of it."}])
    _next_day(lesson)
    assert S.notice_open_lessons(lesson.vault(), lesson.repository, clock=lesson.clock()) == []
    lesson.act("reply", {"text": "OK."}, turns=[landed_turn("n1")])  # the action notices first: still nothing
    assert _partials(lesson) == []
    _next_day(lesson)
    lesson.act("reply", {"text": "Back again."}, turns=[{"message": "Welcome back."}])
    assert [n["id"] for n in _partials(lesson)[0]["receipt"]["nodes"]] == ["n1"]
    _next_day(lesson)
    assert S.notice_open_lessons(lesson.vault(), lesson.repository, clock=lesson.clock()) == []  # nothing landed since
    assert len(_partials(lesson)) == 1


def test_an_app_session_that_ended_ends_the_lessons_session_at_its_end(tmp_path, monkeypatch):
    lesson = _lesson(tmp_path, monkeypatch)
    started = utc_now_iso(FrozenClock(T0))
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    ended = utc_now_iso(lesson.clock())
    with lesson.repository.atomic():
        lesson.repository.connection().execute(
            "INSERT INTO sessions(id, started_at, ended_at, updated_at) VALUES ('ses_1', ?, ?, ?)",
            (started, ended, ended))
    # The same local day: the app session's recorded end is the session's.
    assert S.notice_open_lessons(lesson.vault(), lesson.repository, clock=lesson.clock()) == [lesson.lesson_id]
    [partial] = _partials(lesson)
    assert partial["session_ended_at"] == ended
    assert partial["receipt"]["session"] == {"ended_at": ended, "how": OL.APP_SESSION_ENDED,
                                             "last_activity": partial["receipt"]["session"]["last_activity"],
                                             "app_session_id": "ses_1"}


def test_an_app_session_still_going_ends_nothing(tmp_path, monkeypatch):
    lesson = _lesson(tmp_path, monkeypatch)
    started = utc_now_iso(FrozenClock(T0))
    with lesson.repository.atomic():
        lesson.repository.connection().execute(
            "INSERT INTO sessions(id, started_at, updated_at) VALUES ('ses_1', ?, ?)", (started, started))
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    assert S.notice_open_lessons(lesson.vault(), lesson.repository, clock=lesson.clock()) == []


def test_a_write_that_fails_never_fails_its_reader_and_the_next_reader_writes_it(tmp_path, monkeypatch):
    lesson = _lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    _next_day(lesson)

    def broken(*args, **kwargs):
        raise RuntimeError("the disk is full")

    with monkeypatch.context() as patch:
        patch.setattr(store, "insert_partial_receipt", broken)
        view = lesson.act("reply", {"text": "Back."}, turns=[{"message": "Welcome back."}])
    assert view["lesson_id"] == lesson.lesson_id and _partials(lesson) == []
    # Rolled back whole: no commitment without its receipt.
    assert _commitments(lesson) == [] and LD.READY not in lesson.check("n1").events
    _next_day(lesson)
    assert S.notice_open_lessons(lesson.vault(), lesson.repository, clock=lesson.clock()) == [lesson.lesson_id]
    assert [n["id"] for n in _partials(lesson)[0]["receipt"]["nodes"]] == ["n1"]


def test_nothing_is_written_inside_another_transaction(tmp_path, monkeypatch):
    lesson = _lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    _next_day(lesson)
    with lesson.repository.atomic():
        assert S.notice_open_lessons(lesson.vault(), lesson.repository, clock=lesson.clock()) == []
    assert _partials(lesson) == []


# -- resuming and finishing: never twice ------------------------------------------------------------------------------


def _resumed_and_finished(tmp_path, monkeypatch, *, arm: str = "vault") -> DelayedLesson:
    lesson = _lesson(tmp_path, monkeypatch, arm=arm)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    _next_day(lesson)
    lesson.act("reply", {"text": "I'm back."}, turns=[landed_turn("n2")])  # writes session 1's partial receipt first
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    return lesson


def test_resuming_and_finishing_commits_each_node_once_and_the_close_relists_the_partial_ones(tmp_path, monkeypatch):
    lesson = _resumed_and_finished(tmp_path, monkeypatch)
    [partial] = _partials(lesson)
    assert [n["id"] for n in partial["receipt"]["nodes"]] == ["n1"]
    final = _final(lesson)
    retention = [e for e in final["delayed_checks"] if e["purpose"] == "retention"]
    assert [(e["node_id"], e.get(store.FROM_PARTIAL)) for e in retention] == [("n1", partial["seq"]), ("n2", None)]
    # One commitment per node and the lesson's one transfer check (or its honest absence); two nodes never share
    # an item, though both are on one LO.
    keys = [key for key, _item in _commitments(lesson)]
    assert keys.count(f"lesson:{lesson.lesson_id}:retention:n1") == 1
    assert keys.count(f"lesson:{lesson.lesson_id}:retention:n2") == 1
    items = [item for key, item in _commitments(lesson) if ":retention:" in key]
    assert len(items) == len(set(items)) == 2
    assert [e for e in final["delayed_checks"] if e["purpose"] == "transfer"]
    # Every reader of the committed checks reads each once.
    with lesson.repository.connection() as connection:
        entries = store.receipt_check_entries(connection, until="2999-01-01T00:00:00Z")
        pending = store.pending_delayed_checks(connection, at="2999-01-01T00:00:00Z")
    named = [(e["node_id"], e["purpose"]) for _lesson_id, _after, rows in entries for e in rows]
    assert sorted(named, key=str) == sorted([("n1", "retention"), ("n2", "retention"), (None, "transfer")], key=str)
    assert sorted(row["item_id"] for row in pending if row["purpose"] == "retention") == sorted(items)


def test_the_delivery_reader_counts_a_partial_receipts_check_as_one_trial(tmp_path, monkeypatch):
    from learnloop.daily_plan import check_delivery as CD

    lesson = _resumed_and_finished(tmp_path, monkeypatch)
    trials = CD.classify(lesson.repository, as_of="2999-01-01T00:00:00Z")
    keys = [trial.key for trial in trials]
    assert len(keys) == len(set(keys)) == 3
    assert f"lesson:{lesson.lesson_id}:retention:n1" in keys


def _forecast_item(lesson: DelayedLesson, node: str) -> str | None:
    """The cold item the node's retention forecast named (its reference)."""

    for (raw,) in lesson.rows("SELECT inputs_json FROM forecast_receipts WHERE kind = 'lesson_step_retained'"):
        inputs = json.loads(raw)
        if inputs.get("lesson_id") == lesson.lesson_id and inputs.get("node_id") == node:
            return (inputs.get("reference") or {}).get("item_id")
    raise AssertionError(f"no retention forecast for {node}")


def test_a_partial_receipts_check_answered_before_the_close_keeps_its_place_in_the_allocation(tmp_path, monkeypatch):
    """The node committed at a partial receipt holds its item: answered cold before the lesson resumes (the item then
    leaves the candidates), it is never re-picked or committed again, and the next node's forecast names exactly the
    item its check is committed on at the close."""

    from tests.teacher_te6_helpers import answer_check

    lesson = _lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    _next_day(lesson)
    S.notice_open_lessons(lesson.vault(), lesson.repository, clock=lesson.clock())
    [(_key, first)] = _commitments(lesson)
    answer_check(lesson, first, lesson.clock())
    lesson.act("reply", {"text": "Back."}, turns=[landed_turn("n2")])
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    retention = {key.rsplit(":", 1)[1]: item for key, item in _commitments(lesson) if ":retention:" in key}
    assert [key for key, _item in _commitments(lesson)].count(f"lesson:{lesson.lesson_id}:retention:n1") == 1
    assert retention["n1"] == first and retention["n2"] != first
    assert _forecast_item(lesson, "n2") == retention["n2"]


def test_the_lesson_weight_fit_resolves_each_forecast_once_after_resuming_and_finishing(tmp_path, monkeypatch):
    """The fit reads checks and forecasts, never receipts: a lesson resumed and finished feeds it the forecasts a
    one-session lesson does, and each committed check, answered once, resolves them once."""

    from learnloop.learner.lesson_weight import replay_state
    from tests.teacher_te6_helpers import answer_check

    from tests.teacher_te6_helpers import due_clock

    lesson = _lesson(tmp_path, monkeypatch)
    # A cold answer before the steps land, so the topic has a mastery state and the forecasts enter the fit.
    answer_check(lesson, "pi_eig_3", lesson.clock())
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    _next_day(lesson)
    lesson.act("reply", {"text": "I'm back."}, turns=[landed_turn("n2")])
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    assert len(_partials(lesson)) == 1
    items = [item for key, item in _commitments(lesson) if ":retention:" in key]
    assert len(items) == 2
    # Answered on their dates, cold, each on its own (a lesson check's weight learns only from such answers).
    for offset, node in enumerate(("n1", "n2")):
        check = lesson.check(node)
        answer_check(lesson, check.item_id, FrozenClock(due_clock(check, 1).now() + timedelta(hours=offset)))
    resolved = [entry["detail"]["forecast_key"] for entry in replay_state(lesson.vault(), lesson.repository).trace
                if entry["kind"] == "pool_update"]
    forecasts = [key for (key,) in lesson.rows(
        "SELECT receipt_key FROM forecast_receipts WHERE kind = 'lesson_step_retained'")]
    assert sorted(resolved) == sorted(forecasts) and len(forecasts) == 2


# -- generated checks committed at a partial receipt -----------------------------------------------------------------


def test_a_generated_check_written_while_the_lesson_stays_open_is_screened_by_its_partial_receipt(tmp_path,
                                                                                                    monkeypatch):
    lesson = _lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    _next_day(lesson)
    S.notice_open_lessons(lesson.vault(), lesson.repository, clock=lesson.clock())
    [partial] = _partials(lesson)
    [entry] = partial["receipt"]["delayed_checks"]
    assert entry["source"] == "generated" and entry["state"] == LD.BEING_WRITTEN
    assert partial["receipt"]["delayed_screen"]["texts"]
    lesson.run_jobs()
    check = lesson.check("n1")
    # Ready while the lesson is open: screened against what it showed by the session's end, and from then the
    # lesson's own later displays count as exposure.
    assert LD.READY in check.events and check.due == entry["due"]
    assert check.events[LD.READY]["detail"]["screened_until"] == partial["session_ended_at"]


def test_the_lessons_own_later_display_exposes_a_check_its_partial_receipt_screened(tmp_path, monkeypatch):
    """Screened at the session's end, the check is exposed by what the lesson shows in a later session (that display
    was never screened), and not by what it showed before the end (the screen judged that)."""

    from learnloop.attempts.reveal_ledger import record_reveal_strict
    from tests.teacher_te6_helpers import due_clock

    lesson = _lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    record_reveal_strict(lesson.repository, practice_item_id="pi_eig_3", source_kind="tutor_answer", amount=1.0,
                         learning_object_id="lo_eigen", basis=f"lesson:{lesson.lesson_id}", clock=lesson.clock())
    lesson.act("reply", {"text": "Mm."}, turns=[{"message": "One more picture of it."}])
    _next_day(lesson)
    S.notice_open_lessons(lesson.vault(), lesson.repository, clock=lesson.clock())
    lesson.run_jobs()
    check = lesson.check("n1")
    assert LD.READY in check.events
    assert LD.exposure_since(lesson.repository, check, now=utc_now_iso(due_clock(check))) is None
    record_reveal_strict(lesson.repository, practice_item_id="pi_eig_2", source_kind="tutor_answer", amount=1.0,
                         learning_object_id="lo_eigen", basis=f"lesson:{lesson.lesson_id}", clock=lesson.clock())
    assert LD.exposure_since(lesson.repository, check, now=utc_now_iso(due_clock(check))) == "answer_shown_since"


def test_a_late_noticed_session_dates_its_checks_in_the_past_and_they_behave_as_te6s(tmp_path, monkeypatch):
    """The learner left on day 0 and nothing noticed until day 8: the checks are dated from the session's end, so
    their date has passed. A vault check is simply due (one Check once each, as any check whose date passed while the
    learner was away); a generated one whose question could not be written by its date is missing, with TE6's
    reason, never written late."""

    lesson = _lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    _next_day(lesson, 8)
    S.notice_open_lessons(lesson.vault(), lesson.repository, clock=lesson.clock())
    [entry] = _partials(lesson)[0]["receipt"]["delayed_checks"]
    assert entry["due"] < utc_now_iso(lesson.clock())[:10]
    lesson.run_jobs()
    check = lesson.check("n1")
    assert LD.MISSING in check.events and check.events[LD.MISSING]["reason"] == "not_written_by_its_date"
    assert lesson.delayed_author.calls == 0


def test_a_late_noticed_vault_check_is_one_due_check(tmp_path, monkeypatch):
    from learnloop.scheduling.intent.resolution import load_snapshots

    lesson = _lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    _next_day(lesson, 8)
    S.notice_open_lessons(lesson.vault(), lesson.repository, clock=lesson.clock())
    [entry] = _partials(lesson)[0]["receipt"]["delayed_checks"]
    assert entry["due"] < utc_now_iso(lesson.clock())[:10]
    with lesson.repository.connection() as connection:
        snapshots = [s for s in load_snapshots(connection) if s.action == "test_me_later"]
    assert len(snapshots) == 1 and snapshots[0].disposition == "one_check_pending"


# -- resume candidates ------------------------------------------------------------------------------------------------


def test_an_open_lesson_is_a_resume_candidate_and_never_a_new_one(tmp_path, monkeypatch):
    from learnloop.daily_plan import lesson_suggestion as LSS
    from learnloop.router import lesson_suggestions as LS

    lesson = _lesson(tmp_path, monkeypatch)
    now = utc_now_iso(lesson.clock())
    candidates, excluded = LSS.build_candidates(lesson.vault(), lesson.repository, now_iso=now)
    resumes = [c for c in candidates if c.reason == LS.RESUME]
    assert [(c.ref, c.lesson_id, c.learning_object_ids) for c in resumes] == [
        (LS.resume_ref(lesson.lesson_id), lesson.lesson_id, ("lo_eigen",))]
    assert not [c for c in candidates if c.reason != LS.RESUME and "lo_eigen" in c.learning_object_ids]
    assert excluded["open_lesson"] == ["lo_eigen"]
    assert resumes[0].as_dict()["lesson_id"] == lesson.lesson_id
    title = lesson.vault().learning_objects["lo_eigen"].title
    assert LSS.reason_words(resumes[0]) == f"Pick up your lesson on {title} where you left it."
    # Finished, it is never a resume candidate.
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    candidates, _ = LSS.build_candidates(lesson.vault(), lesson.repository, now_iso=utc_now_iso(lesson.clock()))
    assert not [c for c in candidates if c.reason == LS.RESUME]


def test_a_resume_cards_start_picks_up_the_open_lesson_and_opens_no_other(tmp_path, shown):
    """Today's card with no goal and no practice: the open lesson is its only candidate. Its Start names that lesson,
    and the opening the screen sends for it finds the lesson open (the screen then shows it), never a second one."""

    from learnloop.daily_plan import lesson_suggestion as LSS
    from learnloop.router import lesson_suggestions as LS
    from learnloop.teacher import service as S
    from tests.teacher_fakes import TeacherFake, clients
    from tests.teacher_te1b_suggestions_helpers import _clock, _suggestion, _vault
    from tests.ux_phase1_support import set_config

    paths, repository = _vault(tmp_path, goal=False)
    # Today's card is drawn where the objective does not serve the plan (its offers are the same candidates).
    set_config(paths.root, {("router_objective", "enabled"): False})
    assert LSS.suggestions_active(load_vault(paths.root))
    fake = TeacherFake([plan_turn])
    opened = S.open_lesson(load_vault(paths.root), repository, entry="learning_object",
                           learning_object_ids=["lo_eigen"], clients=clients(fake), clock=_clock())
    card = _suggestion(paths, repository, _clock(days=1))
    assert card["suggestion"]["reason"] == LS.RESUME and card["suggestion"]["lesson_id"] == opened["lesson_id"]
    assert card["suggestion"]["ref"] == LS.resume_ref(opened["lesson_id"])
    answered = LSS.respond(load_vault(paths.root), repository, decision_id=card["decision_id"], response="accepted",
                           clock=_clock(days=1, hours=1))
    assert answered["lesson"]["lesson_id"] == opened["lesson_id"]
    with pytest.raises(S.LessonError) as exists:
        S.open_lesson(load_vault(paths.root), repository, entry="learning_object", origin="router",
                      origin_ref=card["decision_id"], lesson_id=opened["lesson_id"], clients=clients(fake),
                      clock=_clock(days=1, hours=2))
    assert exists.value.code == "lesson_exists" and exists.value.details["lesson_id"] == opened["lesson_id"]
    with repository.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM lessons").fetchone()[0] == 1


# -- below the tag, both directions -----------------------------------------------------------------------------------


def test_below_the_tag_an_open_lesson_writes_nothing_and_is_only_left_out(tmp_path, monkeypatch):
    from learnloop.daily_plan import lesson_suggestion as LSS

    lesson = _lesson(tmp_path, monkeypatch, version=BEFORE)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    _next_day(lesson)
    lesson.act("reply", {"text": "Back."}, turns=[landed_turn("n2")])
    assert S.notice_open_lessons(lesson.vault(), lesson.repository, clock=lesson.clock()) == []
    assert _partials(lesson) == [] and _commitments(lesson) == []
    candidates, excluded = LSS.build_candidates(lesson.vault(), lesson.repository, now_iso=utc_now_iso(lesson.clock()))
    assert all(c.reason != "resume" and c.lesson_id is None for c in candidates)
    assert all("lesson_id" not in c.as_dict() for c in candidates)
    assert excluded["open_lesson"] == ["lo_eigen"]
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    final = _final(lesson)
    assert all(store.FROM_PARTIAL not in entry for entry in final["delayed_checks"])
    assert [e["node_id"] for e in final["delayed_checks"] if e["purpose"] == "retention"] == ["n1", "n2"]


def test_a_lesson_opened_below_the_tag_keeps_its_predecessors_record_after_the_upgrade(tmp_path, monkeypatch):
    from tests.helpers import set_algorithm_version

    lesson = _lesson(tmp_path, monkeypatch, version=BEFORE)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    set_algorithm_version(lesson.paths, OPEN_LESSONS_ALGORITHM_VERSION)
    assert lesson.vault().config.algorithms.algorithm_version == OPEN_LESSONS_ALGORITHM_VERSION
    _next_day(lesson)
    assert S.notice_open_lessons(lesson.vault(), lesson.repository, clock=lesson.clock()) == []
    assert _partials(lesson) == []


def test_the_receipt_at_the_tag_without_a_session_end_is_the_predecessors_shape(tmp_path, monkeypatch):
    """One session, closed the same day: the close writes the receipt the predecessor wrote (no partial receipt, no
    re-listed entry), so a lesson finished in one sitting is recorded as before."""

    lesson = _lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    assert _partials(lesson) == []
    final = _final(lesson)
    assert all(store.FROM_PARTIAL not in entry for entry in final["delayed_checks"])
    assert json.dumps(final, sort_keys=True).count(store.FROM_PARTIAL) == 0
