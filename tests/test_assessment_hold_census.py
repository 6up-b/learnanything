"""Census of the doors an item held for an assessment must not pass: an exam item, and a lesson's delayed check from
its serve to its answer, are one class (``exam_material.held_items``), and every door asks it.

Two censuses, each failing on a door added later that does not ask:

* **Model prompts.** Every module under ``src/`` that reads a practice item's key or rubric and renders or sends a
  model prompt is listed here: it consults the class itself, is reached only through a named function that does, or
  is reviewed as never seeing a held item (the grader administering the answer, authoring from a book, a command or
  harness that is no learner door). A new such module fails until it is classified.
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
    "src/learnloop/hints/map_builder.py",
    "src/learnloop/practice_index/dossiers.py",
    "src/learnloop/tutor/tutor_qa.py",
    "src/learnloop/workbench/check.py",
    "src/learnloop/workbench/compare_methods.py",
}
#: Modules reached only through a function that asks the class (module path: that function's dotted name).
VIA = {
    "src/learnloop/hints/writer.py": "learnloop.hints.service.request_hint",
}
#: Modules that never see a held item, and why.
REVIEWED = {
    "src/learnloop/attempts/blind_grading.py": "the grader: administering the answer is reading its key",
    "src/learnloop/content/authoring/exercise_authoring.py": "authoring new items from a book's exercises",
    "src/learnloop/content/authoring/source_exercise_import.py": "importing a book's exercises as new items",
    "src/learnloop/content/proposals/method_phrasing.py": "the owner's rubric-maintenance command, no learner door",
    "src/learnloop/diagnosis/offline_review/planted.py": "an offline evaluation harness over fixtures",
    "src/learnloop/diagnosis/offline_review/probes.py": "an offline evaluation harness over fixtures",
    "src/learnloop/practice_index/retrieval.py": "find_practice ranks admitted items only: admission refuses an exam"
                                                 " reservation and an inactive item (a published check is parked)",
    "src/learnloop/source_retrieval/compare.py": "reads a key only to withhold a span that gives it away; a held"
                                                 " item's retrieval is refused by its caller's policy (cold_notes)",
    "src/learnloop/source_retrieval/find_sources.py": "reads a key only to withhold a span that gives it away; a held"
                                                      " item's retrieval is refused by its policy (cold_notes)",
    "src/learnloop/teacher/service.py": "a lesson's own items: a delayed check is sealed until its serve and never"
                                        " enters a lesson (the sealed store's census)",
    "src/learnloop/tui/screens/feedback.py": "feedback after an answer: the hold ended with it",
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
    listed = CONSULTS | set(VIA) | set(REVIEWED)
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
