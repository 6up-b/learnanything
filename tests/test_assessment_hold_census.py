"""Census of the doors an item held for an assessment must not pass: an exam item, and a lesson's delayed check from
its serve to its answer, are one class (``exam_material.held_items``), and every door asks it.

Two censuses, each failing on a door added later that does not ask:

* **Model prompts.** Every module under ``src/`` that reads a practice item's key or rubric and renders or sends a
  model prompt is listed here: it consults the class itself, is reached only through a named function that does, or
  is reviewed with a precise reason or behavioural coverage. Known reachable gaps are recorded separately, never
  described as safe exemptions. A new such module fails until it is classified.
* **The sidecar's help doors.** Every registered method whose parameters name an item runs the class's door before
  its handler (``learnloop_sidecar.assessment_doors``), and exactly the reviewed administration methods are open to a
  held item, for an exam item and a delayed check alike (Work in Steps also on an opened check).
"""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.assessment_hold_helpers import ORDINARY, STATES, make_held

ROOT = Path(__file__).resolve().parents[1]
#: Reading a practice item's key or rubric.
KEY_ATTRIBUTES = frozenset({"expected_answer", "grading_rubric"})
KEY_CALLS = frozenset({"rubric_for_item"})
#: Rendering or sending a model prompt (a structured prompt, the contract step, a typed client's ``run_*`` role).
PROMPT_CALLS = frozenset({"render_structured_prompt", "checked_structured_call"})
#: Asking the class.
CLASS_READERS = frozenset({"held_item", "held_items", "refuse_held_item"})

#: Modules that ask the class themselves.
CONSULTS = {
    "src/learnloop/content/proposals/method_phrasing.py",
    "src/learnloop/diagnosis/offline_review/planted.py",
    "src/learnloop/hints/map_builder.py",
    "src/learnloop/practice_index/dossiers.py",
    "src/learnloop/tutor/tutor_qa.py",
    "src/learnloop/tui/screens/feedback.py",
    "src/learnloop/workbench/check.py",
    "src/learnloop/workbench/compare_methods.py",
}
#: Modules reached only through a function that asks the class (module path: that function's dotted name).
VIA = {
    "src/learnloop/hints/writer.py": "learnloop.hints.service.request_hint",
}
#: Reviewed readers: authorization, exact data flow, or the behavioural test below.
REVIEWED = {
    "src/learnloop/attempts/blind_grading.py": "authorized answer administration: the blind grader requires the key;"
                                             " test_a_held_item_is_graded_never_self_graded and the retry tests",
    "src/learnloop/content/authoring/exercise_authoring.py": "the rubric read is ExerciseAuthoredItem.grading_rubric in"
        " author_exercises, a new model output converted to a new item; no existing PracticeItem key"
        " or rubric is passed to the author (the AST census is module-wide)",
    "src/learnloop/diagnosis/offline_review/probes.py": "stage_probes uses eligible_attempts: model-graded real"
        " attempts only. A check's attempt ends its hold; exam reservation requires zero attempts. Even a partial"
        " exam finish is excluded by the ai/codex metadata filter (test_offline_probes_exclude_partial_exam_finish)",
    "src/learnloop/practice_index/retrieval.py": "test_reviewed_retrieval_admission_excludes_held: admission rejects"
        " exam reservations and parked published checks before candidate context or reranking",
    "src/learnloop/source_retrieval/compare.py": "test_reviewed_source_readers_refuse_held: caller_for reads"
        " cold_notes; derive_policy refuses before comparison; key reads are local span-overlap exclusions",
    "src/learnloop/source_retrieval/find_sources.py": "test_reviewed_source_readers_refuse_held: the caller-derived"
        " cold_attempt policy returns before lookup or verification; key reads are local overlap exclusions",
    "src/learnloop/teacher/service.py": "the sole rubric read is max_points after CK.grade_answer in _answer_check,"
        " used to compute correctness for the administered answer, not placed in a teacher prompt; teacher"
        " context uses its guarded SourceBook and shown_feedback; sealed delayed checks never enter a lesson",
}

#: Reachability established by tests below. Outside the four requested production fixes; tracked in the ledger.
KNOWN_GAPS = {
    "src/learnloop/content/authoring/source_exercise_import.py": "test_import_reverification_can_still_read_a_held_key:"
        " _ladder_for_item verifies existing items too, and sends their keys to run_key_ladder",
}


def _calls(tree: ast.AST) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            found.add(func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else "")
    return found


def _key_readers_that_prompt(base: Path = ROOT) -> dict[str, ast.AST]:
    out: dict[str, ast.AST] = {}
    for path in sorted((base / "src").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        reads = any(isinstance(node, ast.Attribute) and node.attr in KEY_ATTRIBUTES and isinstance(node.ctx, ast.Load)
                    for node in ast.walk(tree))
        calls = _calls(tree)
        reads = reads or bool(calls & KEY_CALLS)
        prompts = bool(calls & PROMPT_CALLS) or any(
            isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr.startswith("run_")
            for node in ast.walk(tree))
        if reads and prompts:
            out[str(path.relative_to(base))] = tree
    return out


def test_every_module_that_puts_a_key_or_rubric_in_a_prompt_is_classified():
    found = _key_readers_that_prompt()
    listed = CONSULTS | set(VIA) | set(REVIEWED) | set(KNOWN_GAPS)
    assert set(found) == listed, {"unclassified": sorted(set(found) - listed), "gone": sorted(listed - set(found))}
    for module in CONSULTS:
        assert _calls(found[module]) & CLASS_READERS, f"{module} does not ask the class"
    for module, target in VIA.items():
        owner, name = target.rsplit(".", 1)
        spec = importlib.util.find_spec(owner)
        assert spec is not None and spec.origin, target
        [function] = [node for node in ast.parse(Path(spec.origin).read_text(encoding="utf-8")).body
                      if isinstance(node, ast.FunctionDef) and node.name == name]
        assert _calls(function) & CLASS_READERS, f"{target} (the only way to {module}) does not ask the class"


def test_the_census_finds_a_planted_reader(tmp_path):
    planted = tmp_path / "src" / "learnloop" / "planted.py"
    planted.parent.mkdir(parents=True)
    planted.write_text("def f(item, client):\n    return client.run_planted(item.expected_answer)\n")
    (tmp_path / "src" / "learnloop" / "quiet.py").write_text("def g(item):\n    return item.expected_answer\n")
    assert set(_key_readers_that_prompt(tmp_path)) == {"src/learnloop/planted.py"}


#: The methods reviewed as administering a held item (each says why in ``assessment_doors``). A method added to
#: either set changes this listing: a door that would show a held item or send it to a model must not be added.
REVIEWED_OPEN = {
    "acknowledge_practice_submission", "get_practice_item", "get_probe_contract", "get_tutor_transcript",
    "open_queue_item", "placement_self_report", "plan_learner_pick", "practice.defer_not_now",
    "record_ask_availability", "record_practice_usage", "recover_practice_submission", "save_practice_draft",
    "skip_practice_item", "stop_probe_diagnosing", "submit_attempt", "submit_dont_know", "submit_exam_answer",
    "workbench.for_item",
}
REVIEWED_OPENED = {"workbench.bind", "workbench.open"}


@pytest.fixture(params=STATES)
def held(request, tmp_path, monkeypatch):
    return make_held(request.param, tmp_path, monkeypatch)


def test_every_method_that_takes_an_item_refuses_a_held_one_unless_it_administers_it(held):
    import learnloop_sidecar.handlers  # noqa: F401 - registers every method
    from learnloop_sidecar.assessment_doors import (
        ADMINISTRATION_METHODS, ASSESSMENT_HELD, ITEM_ID_FIELDS, OPENED_CHECK_METHODS, held_refusal,
    )
    from learnloop_sidecar.registry import METHOD_REGISTRY

    assert set(ADMINISTRATION_METHODS) == REVIEWED_OPEN
    assert set(OPENED_CHECK_METHODS) == REVIEWED_OPENED
    taking = {name for name, spec in METHOD_REGISTRY.items()
              if any(field in spec.params_model.model_fields for field in ITEM_ID_FIELDS)}
    assert REVIEWED_OPEN | REVIEWED_OPENED <= taking
    # Every one of them dispatches through the door (a host never reaches the bare handler).
    assert all(getattr(METHOD_REGISTRY[name].handler, "refuses_held_items", False) for name in taking)
    repository = held.lesson.repository
    named = SimpleNamespace(practice_item_id=held.item_id, item_id=held.item_id)
    refusals = {name: held_refusal(repository, name, named) for name in taking}
    refused = {name for name, refusal in refusals.items() if refusal is not None}
    expected = taking - REVIEWED_OPEN - (REVIEWED_OPENED if held.state == "opened" else set())
    assert refused == expected
    assert {refusal[0] for refusal in refusals.values() if refusal is not None} == {ASSESSMENT_HELD}
    # The model doors among them, by name, so a reclassification cannot pass unnoticed.
    assert {"ask_tutor_question", "preview_tutor_opening", "practice.request_hint", "practice.answer_discriminating",
            "explain_practice_item", "figure.take_step", "request_teach_back", "start_teach_back",
            "submit_teach_back_turn", "request_rung_variant", "practice.as_printed",
            "record_self_grade_disclosure", "practice.record_hint_reveal"} <= refused
    # An ordinary item is never refused by it.
    ordinary = SimpleNamespace(practice_item_id=ORDINARY, item_id=ORDINARY)
    assert not {name for name in taking if held_refusal(repository, name, ordinary) is not None}


def test_reviewed_retrieval_admission_excludes_held(held):
    from learnloop.practice_index.retrieval import PracticeConstraints, admissible_corpus

    corpus, _ = admissible_corpus(held.lesson.vault(), held.lesson.repository, PracticeConstraints(), clock=held.clock)
    assert held.item_id not in corpus and ORDINARY in corpus


def test_reviewed_source_readers_refuse_held(held):
    from learnloop.instructional.policy import caller_for
    from learnloop.source_retrieval.compare import compare_sources
    from learnloop.source_retrieval.find_sources import find_sources_for_caller
    from learnloop.source_retrieval.policy import PolicyRefused
    from tests.assessment_hold_helpers import RecordingModel

    vault, repository = held.lesson.vault(), held.lesson.repository
    caller = caller_for(repository, "tutor", item_id=held.item_id)
    model = RecordingModel()
    hits = find_sources_for_caller(vault, repository, "explain", caller=caller, intent="explain",
                                   rerank_client=model, rewrite_client=model)
    assert hits.status == "empty: cold administration"
    with pytest.raises(PolicyRefused, match="cold administration"):
        compare_sources(vault, repository, "compare", caller=caller, client=model,
                        verify_client=model, embedder=None, clock=held.clock)
    assert model.prompts == []


def test_import_reverification_can_still_read_a_held_key(held, monkeypatch):
    from learnloop.content.authoring import source_exercise_import as imports
    from learnloop.content.sources.exam_material import held_item

    captured = []

    def ladder(*args, **kwargs):
        captured.append(kwargs["reference"])
        return imports.LadderResult("model_answer", "skipped", skip_reason="recording double")

    monkeypatch.setattr(imports, "run_key_ladder", ladder)
    vault = held.lesson.vault()
    imports._ladder_for_item(vault, held.lesson.repository, vault.practice_items[held.item_id],
                            clients={}, clock=held.clock)
    assert captured and held.key in captured[0]
    assert held_item(held.lesson.repository, held.item_id) == held.kind


def test_offline_probes_exclude_partial_exam_finish(tmp_path, monkeypatch):
    from learnloop.attempts import post_attempt
    from learnloop.clock import FrozenClock
    from learnloop.content.sources.exam_material import held_item
    from learnloop.diagnosis.offline_review.runner import eligible_attempts
    from learnloop.goals.exam_session import finish_exam, record_exam_answer
    from tests.exam_session_helpers import _grade, _reserved_and_started
    from tests.helpers import NOW

    vault, repository, session = _reserved_and_started(tmp_path)
    record_exam_answer(vault, repository, session["session_id"], "pi_exam_a", answer_md="Wrong", resolved_grade=_grade(0))

    def interrupted(*args, **kwargs):
        raise RuntimeError("interrupted pipeline")

    monkeypatch.setattr(post_attempt, "run_exam_sitting_pipeline", interrupted)
    with pytest.raises(RuntimeError, match="interrupted pipeline"):
        finish_exam(vault, repository, session["session_id"], clock=FrozenClock(NOW))
    attempt_id = repository.exam_answer(session["session_id"], "pi_exam_a")["attempt_id"]
    assert attempt_id is not None and held_item(repository, "pi_exam_a") == "exam"
    assert repository.fetch_attempt_feedback_metadata(attempt_id)["grading_source"] == "self"
    assert "pi_exam_a" not in {row["practice_item_id"] for row in eligible_attempts(vault, repository)}
