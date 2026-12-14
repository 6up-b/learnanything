"""What ended a generated check at its screen: the record of the refusal, and the fingerprint every screen keeps.

A screen at serve or at the lesson's close refuses a generated delayed check by a gate. Its record names the gate, the
turn it read and, at serve, its latest passing screen; every screen, passing or not, keeps a versioned fingerprint of
the inputs it compared besides the lesson's own words (the candidate, lineage, the lesson's checks, passage and probe
material) on its receipt. The same fingerprint on a pass and a later refusal means the lesson's text made the
difference; a different one means the comparison cannot tell. A first failing turn is not searched for: the screen's
refusal is not monotone in the journal (pinned below).
"""

from __future__ import annotations

import json

from learnloop import provenance
from learnloop.attempts import check_end_records as CE
from learnloop.scheduling import lesson_delayed as LD
from tests.check_end_records_helpers import all_record_text, records, refuse_records


def _served_lesson(tmp_path, monkeypatch):
    """A check a partial receipt committed, passed by its screen at serve on its date, then a reply that gives its
    answer away; the next serve's screen is still to run."""

    from tests.teacher_fakes import landed_turn
    from tests.teacher_te8a_helpers import boundary, jobs_on_its_date, open_lesson, serve_on_its_date

    lesson = open_lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    boundary(lesson)
    lesson.run_jobs()
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    lesson.act("reply", {"text": "Remind me?"},
               turns=[{"message": "Keep this in mind. Kestrel heron: the vector stretched by four."}])
    serve_on_its_date(lesson, hours=2)
    return lesson


def _screen_again(lesson) -> None:
    from tests.teacher_te8a_helpers import jobs_on_its_date

    jobs_on_its_date(lesson, hours=3)


def test_a_screen_at_serve_records_its_turns_and_the_same_inputs_as_its_last_pass(tmp_path, monkeypatch):
    from tests.teacher_te6_helpers import KEY, QUESTION

    lesson = _served_lesson(tmp_path, monkeypatch)
    [(passed, passed_json)] = lesson.rows(
        "SELECT turn_seq, screen_json FROM lesson_delayed_screens WHERE verdict = 'passed'")
    _screen_again(lesson)
    check = lesson.check("n1")
    exposed = check.events[LD.EXPOSED]
    [(latest,)] = lesson.rows("SELECT MAX(seq) FROM lesson_turns WHERE lesson_id = ?", (lesson.lesson_id,))
    [record] = records(lesson.repository)
    assert (record.decided_by, record.rule) == (CE.SCREEN_AT_SERVE, exposed["reason"])
    assert (record.subject_id, record.detail_id) == (check.item_id, str(exposed["id"]))
    assert record.facts["turn_read"] == latest and record.facts["last_passing_turn"] == passed < latest
    assert record.facts["at"] == exposed["created_at"]
    # The passing screen kept its fingerprint; the refusal compared the same inputs, so the reply decided it.
    passed_inputs = json.loads(passed_json)["inputs"]
    assert passed_inputs["source"] == "journal" and exposed["detail"]["screen"]["inputs"] == passed_inputs
    assert record.facts["inputs"] == passed_inputs == record.facts["last_passing_inputs"]
    assert record.facts["inputs_comparison"] == CE.INPUTS_SAME
    assert record.facts["causes"] and provenance.check_no_prose(record) == []
    text = all_record_text(lesson.repository).lower()
    assert not any(word in text for word in ("kestrel", "heron", "stretch", "matrix"))
    assert QUESTION.lower() not in text and KEY.lower() not in text


def test_a_refusal_after_a_pass_on_other_inputs_cannot_tell_the_lesson_from_them(tmp_path, monkeypatch):
    """Between the pass and the refusal one of the lesson's own checks changed in the vault (its solution), so the
    refusing screen compared other inputs: the record says the comparison cannot separate the reply from that."""

    from learnloop.teacher import delayed_generated as DG

    lesson = _served_lesson(tmp_path, monkeypatch)
    real = DG.inputs_fingerprint

    def changed_comparator(payload, exposure):
        return real(payload, DG.Exposure(**{**exposure.__dict__,
                                            "check_solutions": (*exposure.check_solutions, "edited")}))

    monkeypatch.setattr(DG, "inputs_fingerprint", changed_comparator)
    _screen_again(lesson)
    [record] = records(lesson.repository)
    assert record.facts["inputs"]["comparator"] != record.facts["last_passing_inputs"]["comparator"]
    assert record.facts["inputs_comparison"] == CE.INPUTS_DIFFERENT


def test_a_refused_screen_record_leaves_the_screens_end_committed(tmp_path, monkeypatch):
    lesson = _served_lesson(tmp_path, monkeypatch)
    refuse_records(lesson.repository)
    _screen_again(lesson)
    check = lesson.check("n1")
    assert LD.EXPOSED in check.events and records(lesson.repository) == []
    verdicts = [row[0] for row in lesson.rows("SELECT verdict FROM lesson_delayed_screens ORDER BY turn_seq")]
    assert verdicts[-1] == check.events[LD.EXPOSED]["reason"]


def _closed_uncertain(tmp_path, monkeypatch, *, refuse: bool = False):
    from tests.teacher_fakes import close_turn, landed_turn, plan_turn
    from tests.teacher_te6_helpers import DelayedAuthor, DelayedLesson, force_arm

    class TitledAuthor(DelayedAuthor):
        """Writes the question under the LO's title, as the live author grounds a question in its target."""

        def run_followup_probe_authoring(self, context):
            if self.answers and "prompt" in self.answers[0]:
                self.answers[0] = {**self.answers[0],
                                   "prompt": f"On {context.learning_object_title}: {self.answers[0]['prompt']}"}
            return super().run_followup_probe_authoring(context)

    force_arm(monkeypatch, "generated")
    lesson = DelayedLesson(tmp_path, [plan_turn], author=TitledAuthor(
        {"prompt": "[[2,0],[0,5]] scales two directions; by which two factors?",
         "key": "two and five, the entries on the diagonal of this triangular matrix"}))
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.act("reply", {"text": "show me one"}, turns=[{"message": "Worked example: Find the eigenvalues of "
                                                                    "[[2,0],[0,5]] using the characteristic "
                                                                    "polynomial. They are 2 and 5."}])
    lesson.run_jobs()
    if refuse:
        refuse_records(lesson.repository)
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    return lesson


def test_a_screen_at_the_close_records_its_gate_and_its_inputs_from_the_close(tmp_path, monkeypatch):
    lesson = _closed_uncertain(tmp_path, monkeypatch)
    check = lesson.check()
    missing = check.events[LD.MISSING]
    assert missing["reason"] == "screen_uncertain"
    [(latest,)] = lesson.rows("SELECT MAX(seq) FROM lesson_turns WHERE lesson_id = ?", (lesson.lesson_id,))
    [record] = records(lesson.repository)
    assert (record.decided_by, record.rule) == (CE.SCREEN_AT_CLOSE, "screen_uncertain")
    # The close screens in its own transaction before its last turns are written: the journal as it stood then.
    assert record.detail_id == str(missing["id"]) and 0 < record.facts["turn_read"] < latest
    assert record.facts["inputs"]["source"] == "close" and record.facts["inputs_comparison"] == CE.INPUTS_UNKNOWN
    assert "last_passing_turn" not in record.facts and record.facts["causes"] == [CE.SCREEN_LIMIT]
    assert record.facts["shared_objects_n"] == 1 and "[[2,0],[0,5]]" not in all_record_text(lesson.repository)


def test_a_refused_close_screen_record_leaves_the_check_missing(tmp_path, monkeypatch):
    lesson = _closed_uncertain(tmp_path, monkeypatch, refuse=True)
    assert lesson.check().events[LD.MISSING]["reason"] == "screen_uncertain" and records(lesson.repository) == []


# -- the inputs' fingerprint --------------------------------------------------------------------------------------------


def _item(prompt: str, answer: str):
    from types import SimpleNamespace

    return SimpleNamespace(id="pi_screened", prompt=prompt, expected_answer=answer)


def _exposure(texts=(), lineage=(), prompts=(), solutions=(), material=(), source="journal"):
    from learnloop.teacher.delayed_generated import Exposure

    return Exposure(texts=tuple(texts), lineage=frozenset(lineage), check_prompts=tuple(prompts),
                    check_solutions=tuple(solutions), material=tuple(material), source=source)


def test_the_fingerprint_moves_with_every_non_transcript_input_and_never_with_the_lessons_words():
    from learnloop.teacher.delayed_generated import INPUTS_FINGERPRINT_VERSION, inputs_fingerprint

    payload = {"id": "pi_1", "prompt": "Which factor?", "expected_answer": "four"}
    base = _exposure(["the lesson's words", "a passage"], {"family:f1"}, ["a check"], ["its answer"], ["a passage"])
    fingerprint = inputs_fingerprint(payload, base)
    assert fingerprint["version"] == INPUTS_FINGERPRINT_VERSION and fingerprint["source"] == "journal"
    assert inputs_fingerprint(payload, base) == fingerprint
    words = _exposure(["other words", "a passage"], {"family:f1"}, ["a check"], ["its answer"], ["a passage"])
    assert inputs_fingerprint(payload, words)["digest"] == fingerprint["digest"]
    changed = {
        "candidate": inputs_fingerprint({**payload, "expected_answer": "five"}, base),
        "lineage": inputs_fingerprint(payload, _exposure(base.texts, {"family:f2"}, ["a check"], ["its answer"],
                                                         ["a passage"])),
        "comparator": inputs_fingerprint(payload, _exposure(base.texts, {"family:f1"}, ["a check"], ["another"],
                                                            ["a passage"])),
        "material": inputs_fingerprint(payload, _exposure(base.texts, {"family:f1"}, ["a check"], ["its answer"],
                                                          ["a passage, replaced"])),
    }
    for part, moved in changed.items():
        assert moved["digest"] != fingerprint["digest"] and moved[part] != fingerprint[part], part
    # Hashes only: none of the texts it covers.
    assert not any(" " in value for value in fingerprint.values())


def test_fingerprints_compare_only_at_one_version_with_both_present():
    same = {"version": "screen_inputs_v1", "digest": "a" * 32}
    assert CE.inputs_comparison(same, dict(same)) == CE.INPUTS_SAME
    assert CE.inputs_comparison(same, {**same, "digest": "b" * 32}) == CE.INPUTS_DIFFERENT
    assert CE.inputs_comparison(same, {**same, "version": "screen_inputs_v0"}) == CE.INPUTS_UNKNOWN
    assert CE.inputs_comparison(same, {}) == CE.INPUTS_UNKNOWN and CE.inputs_comparison({}, same) == CE.INPUTS_UNKNOWN


def test_a_journals_material_is_its_passages_and_probe_questions_not_its_words_or_recap():
    from learnloop.teacher.displays import screen_material

    words = ["first words", "second words"]
    assert screen_material(words, [*words, "passage", "probe question", "recap"], "recap") == [
        "passage", "probe question"]
    assert screen_material(words, [*words, "passage"], None) == ["passage"]


# -- whether the screen's refusal is monotone in the lesson's journal ---------------------------------------------------
#
# A first failing turn (the earliest journal prefix the same screen refuses) could be found by bisection only if the
# refusal never turned back into a pass as the journal grows. These pin what holds and where it breaks, which is why
# the records compare fingerprints instead.


def test_the_screens_refusal_is_monotone_when_every_input_only_grows_and_its_texts_only_append():
    """Every measure: the word pairs of the joined text, lineage, the lesson's check prompts and solutions, the answer
    measures per text and on the joined text (``answer_leak_overlap``'s substring and token share, the short-answer
    run), and the shared objects. Seeded random cases over a small vocabulary, so pairs, keys and objects collide."""

    import random

    from learnloop.teacher.delayed_generated import screen

    vocabulary = ["one", "two", "three", "four", "five", "six", "seven", "eigen", "value", "scale", "by", "and", "0",
                  "12", "[[1,0],[0,2]]", "(1, 0)", "no", ","]
    rng = random.Random(20261213)

    def words(low: int, high: int) -> str:
        return " ".join(rng.choice(vocabulary) for _ in range(rng.randint(low, high)))

    refusals = 0
    for _ in range(600):
        item = _item(words(3, 8), words(1, 5))
        before = _exposure([words(0, 8) for _ in range(rng.randint(0, 3))],
                           {f"family:f{rng.randint(0, 9)}" for _ in range(rng.randint(0, 1))},
                           [words(2, 6) for _ in range(rng.randint(0, 1))],
                           [words(1, 4) for _ in range(rng.randint(0, 1))])
        after = _exposure([*before.texts, *(words(0, 8) for _ in range(rng.randint(0, 3)))],
                          {*before.lineage, *(f"family:f{rng.randint(0, 9)}" for _ in range(rng.randint(0, 1)))},
                          [*before.check_prompts, *(words(2, 6) for _ in range(rng.randint(0, 1)))],
                          [*before.check_solutions, *(words(1, 4) for _ in range(rng.randint(0, 1)))])
        if screen(item, before)[0] is not None:
            refusals += 1
            assert screen(item, after)[0] is not None, (item, before, after)
    assert refusals > 100  # the cases reach refusals, not only passes


def test_an_unmeasurable_key_is_refused_on_an_empty_journal():
    from learnloop.teacher.delayed_generated import UNCERTAIN_GATE, screen

    assert screen(_item("Does a quarter turn keep any real eigenvector?", "No"), _exposure())[0] == UNCERTAIN_GATE


def test_a_passage_placed_after_the_displayed_texts_can_make_a_later_journal_pass():
    """Where it breaks: the screen's texts put the cited passages after everything the lesson displayed
    (``teacher.displays.taught``), so a later turn's text lands between the two, and word pairs that ran across their
    join in the earlier prefix are gone in the later one."""

    from learnloop.teacher.delayed_generated import screen

    item = _item("one two three four five six", "the quick brown fox jumps")
    earlier = _exposure(["one", "two three"])          # turn 1's words, then the passage it cited
    later = _exposure(["one", "seven", "two three"])   # turn 2's words land before the passage
    assert screen(item, earlier)[0] == "restates_lesson"
    assert screen(item, later)[0] is None
