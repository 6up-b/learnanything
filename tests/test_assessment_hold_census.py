"""Census of the doors an item held for an assessment must not pass: an exam item, and a lesson's delayed check from
its serve to its answer, are one class (``exam_material.held_items``), and every door asks it.

Two censuses, each failing on a door added later that does not ask:

* **Model prompts.** Every module under ``src/`` that reads a practice item's key or rubric and renders or sends a
  model prompt is listed here: it consults the class itself, is reached only through a named function that does, or
  is reviewed with a reason a test in this file checks. A new such module fails until it is classified.
* **The grader.** Every module that builds the grader's prompt from an item of the vault asks the class, or grades
  the learner's own answer in the item's administration (a reviewed listing), or never reads the vault's items.
* **The sidecar's help doors.** Every registered method whose parameters name an item runs the class's door before
  its handler (``learnloop_sidecar.assessment_doors``), and exactly the reviewed administration methods are open to a
  held item, for an exam item and a delayed check alike (Work in Steps also on an opened check). Every method whose
  parameters name an attempt runs it too: an attempt on a held item (an exam answer before its pool's release) is
  refused except by the reviewed methods that show only the learner's own submission.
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
KEY_CALLS = frozenset({"rubric_for_item", "resolved_rubric"})
#: Rendering or sending a model prompt (a structured prompt, the contract step, the shared structured operation, a typed
#: client's ``run_*`` role).
PROMPT_CALLS = frozenset({"render_structured_prompt", "checked_structured_call", "execute_structured_operation"})
#: Asking the class.
CLASS_READERS = frozenset({"held_item", "held_items", "refuse_held_item"})

#: Modules that ask the class themselves.
CONSULTS = {
    "src/learnloop/content/authoring/source_exercise_import.py",
    "src/learnloop/content/proposals/method_phrasing.py",
    "src/learnloop/curriculum/rung_backfill.py",
    "src/learnloop/diagnosis/offline_review/planted.py",
    "src/learnloop/diagnosis/offline_review/probes.py",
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
#: Reviewed readers: why each keeps held keys and rubrics out of prompts, and the test here that checks it.
#: A named behavioral check prevents a new reader from relying on an untested exemption.
REVIEWED = {
    "src/learnloop/content/proposals/proposals.py": (
        "existing items contribute only ids and question excerpts to the do-not-duplicate list; a held diagnostic"
        " source never contributes its key-bearing block",
        "test_authors_see_held_questions_to_avoid_duplicates_but_never_their_keys_or_rubrics"),
    "src/learnloop/attempts/blind_grading.py": (
        "the grader itself: which existing items reach it is decided by its callers, each classified by",
        "test_every_module_that_grades_an_existing_item_is_classified"),
    "src/learnloop/attempts/grading.py": (
        "the grader itself (as blind_grading.py)", "test_every_module_that_grades_an_existing_item_is_classified"),
    "src/learnloop/attempts/grading_support.py": (
        "the grader itself (as blind_grading.py)", "test_every_module_that_grades_an_existing_item_is_classified"),
    "src/learnloop/diagnosis/diagnostic_gate.py": (
        "the discrimination backfill reads rubrics for the simulated gate, run with no model; its model calls judge a"
        " new proposal's own payload", "test_the_discrimination_backfill_runs_its_gate_without_a_model"),
    "src/learnloop/diagnosis/misconceptions.py": (
        "reads a rubric's criterion maxima to veto a claim, a local check that returns a bool",
        "test_the_misconception_veto_reads_rubric_maxima_only"),
    "src/learnloop/tutor/teach_back.py": (
        "a teach-back is given only through its sidecar doors, which refuse a held item",
        "test_every_method_that_takes_an_item_refuses_a_held_one_unless_it_administers_it"),
    "src/learnloop/content/authoring/exercise_authoring.py": (
        "reads a key or rubric only on the author's own new output, never an existing item's",
        "test_exercise_authoring_reads_only_the_authors_own_output"),
    "src/learnloop/practice_index/retrieval.py": (
        "admission rejects held items before candidate context or reranking",
        "test_reviewed_retrieval_admission_excludes_held"),
    "src/learnloop/source_retrieval/compare.py": (
        "the caller's cold policy refuses before any comparison or model call; its key reads are local overlaps",
        "test_reviewed_source_readers_refuse_held"),
    "src/learnloop/source_retrieval/find_sources.py": (
        "the caller's cold policy returns before lookup or verification; its key reads are local overlaps",
        "test_reviewed_source_readers_refuse_held"),
    "src/learnloop/teacher/service.py": (
        "reads a rubric only for the maximum points of an answer it already graded, never into a prompt",
        "test_the_teacher_reads_a_rubric_only_to_score_an_answer_it_graded"),
}


def _callee(call: ast.Call) -> str:
    func = call.func
    return func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""


def _calls(tree: ast.AST) -> set[str]:
    return {_callee(node) for node in ast.walk(tree) if isinstance(node, ast.Call)}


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
    tests = {name for name, value in globals().items() if name.startswith("test_") and callable(value)}
    for module, (_reason, test) in REVIEWED.items():
        assert test in tests, f"{module}'s reason names no test here: {test}"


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


#: The methods reviewed as open to an attempt on a held item (an exam answer before its pool's release): each shows only
#: the learner's own submission and its status. A method added to the set changes this listing.
REVIEWED_HELD_ATTEMPT_OPEN = {"get_feedback", "get_attempt", "diagnosis_status", "get_tutor_transcript"}


def test_every_method_that_takes_an_attempt_refuses_one_on_a_held_item_unless_it_shows_only_the_submission(
        tmp_path, monkeypatch):
    import learnloop_sidecar.handlers  # noqa: F401 - registers every method
    from learnloop_sidecar.assessment_doors import (
        ASSESSMENT_HELD, ATTEMPT_ID_FIELDS, HELD_ATTEMPT_METHODS, held_attempt_refusal,
    )
    from learnloop_sidecar.registry import METHOD_REGISTRY
    from tests.assessment_hold_helpers import exam_answer_awaiting_release
    from tests.teacher_te6_helpers import answer_check

    assert set(HELD_ATTEMPT_METHODS) == REVIEWED_HELD_ATTEMPT_OPEN
    taking = {name for name, spec in METHOD_REGISTRY.items()
              if any(field in spec.params_model.model_fields for field in ATTEMPT_ID_FIELDS)}
    assert REVIEWED_HELD_ATTEMPT_OPEN <= taking
    # Every one of them dispatches through the door (a host never reaches the bare handler).
    assert all(getattr(METHOD_REGISTRY[name].handler, "refuses_held_attempts", False) for name in taking)
    exam = make_held("exam", tmp_path / "exam", monkeypatch)
    held_attempt = SimpleNamespace(attempt_id=exam_answer_awaiting_release(exam))
    refusals = {name: held_attempt_refusal(exam.lesson.repository, name, held_attempt) for name in taking}
    refused = {name for name, refusal in refusals.items() if refusal is not None}
    assert refused == taking - REVIEWED_HELD_ATTEMPT_OPEN
    assert {refusal[0] for refusal in refusals.values() if refusal is not None} == {ASSESSMENT_HELD}
    # The doors that show or act on the attempt's feedback, by name, so a reclassification cannot pass unnoticed.
    assert {"record_answer_display", "trigger_regrade", "contest_causal_diagnosis", "rate_followup",
            "record_hypothesis_mark", "start_guided_redo", "start_primed_retry", "get_attempt_trace_evidence",
            "answer_grading_clarification", "workbench.compare_methods"} <= refused
    # A delayed check's answered attempt is not held (its membership ended with the answer): nothing refuses it.
    check = make_held("opened", tmp_path / "check", monkeypatch)
    answered = SimpleNamespace(attempt_id=answer_check(check.lesson, check.item_id, check.clock))
    assert not {name for name in taking if held_attempt_refusal(check.lesson.repository, name, answered) is not None}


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


#: Building the grader's prompt (blind or joint) from an item of the vault: the item's key and rubric go to a model.
GRADER_CALLS = frozenset({"blind_grading_context", "blind_context_from_grading_context", "build_grading_context",
                          "request_blind_grading_proposal", "request_vault_grading_proposal"})
#: Where the grader's builders live (they take whatever item their callers hand them).
GRADER_ITSELF = {"src/learnloop/attempts/blind_grading.py", "src/learnloop/attempts/grading.py"}
#: Grading the learner's own answer to the item, in the item's own administration: the one place a held item's key
#: reaches a model (a held item is graded, never self-graded). The listing is reviewed; a new caller fails until
#: classified, and every caller outside it asks the class (checked below).
GRADES_ITS_ANSWER = {
    "src/learnloop/attempts/regrade.py": "the deferred grading of a recorded answer to the item",
    "src/learnloop/cli/exam.py": "an exam answer in its sitting",
    "src/learnloop_sidecar/handlers/exams.py": "an exam answer in its sitting (submit_exam_answer)",
    "src/learnloop/teacher/checks.py": "a lesson's own check or probe answered in the lesson",
    "src/learnloop/tutor/teach_back.py": "a teach-back the learner gives; its doors refuse a held item (the door census)",
}
#: Never an item of the vault: the gold set's own items (checked below).
GOLD_SET = {"src/learnloop/diagnosis/grading_hardcases.py"}


def _grader_callers(base: Path = ROOT) -> dict[str, ast.AST]:
    out: dict[str, ast.AST] = {}
    for path in sorted((base / "src").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        if _calls(tree) & GRADER_CALLS:
            out[str(path.relative_to(base))] = tree
    return out


def test_every_module_that_grades_an_existing_item_is_classified():
    found = _grader_callers()
    classified = GRADER_ITSELF | set(GRADES_ITS_ANSWER) | GOLD_SET
    consulting = {module for module, tree in found.items() if _calls(tree) & CLASS_READERS}
    unclassified = set(found) - classified - consulting
    assert not unclassified, f"a module builds the grader's prompt from a vault item without asking the class: {unclassified}"
    assert classified <= set(found), {"gone": sorted(classified - set(found))}
    # The maintenance and evaluation tools that grade vault items ask the class themselves.
    assert {"src/learnloop/attempts/attempts.py", "src/learnloop/cli/ai_compare.py",
            "src/learnloop/diagnosis/diagnostic_augmentation.py", "src/learnloop/diagnosis/offline_review/runner.py",
            "src/learnloop/diagnosis/probe_audit.py", "src/learnloop/diagnosis/split/pfc_report.py",
            "src/learnloop/diagnosis/taxonomy_regrade.py", "src/learnloop/ops/embedding_compare.py"} <= consulting
    # The gold set's items are its own: the module never reads the vault's items.
    for module in GOLD_SET:
        assert not [node for node in ast.walk(found[module])
                    if isinstance(node, ast.Attribute) and node.attr == "practice_items"], module


def test_the_grader_census_finds_a_planted_caller(tmp_path):
    planted = tmp_path / "src" / "learnloop" / "planted.py"
    planted.parent.mkdir(parents=True)
    planted.write_text("def f(vault, item, client):\n    return request_vault_grading_proposal(vault, client, item)\n")
    (tmp_path / "src" / "learnloop" / "quiet.py").write_text("def g(item):\n    return item.expected_answer\n")
    assert set(_grader_callers(tmp_path)) == {"src/learnloop/planted.py"}


def _key_reads(tree: ast.AST) -> list[ast.AST]:
    """Every read of an item's key or rubric: the attributes, ``rubric_for_item`` and ``resolved_rubric``."""

    reads: list[ast.AST] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in KEY_ATTRIBUTES and isinstance(node.ctx, ast.Load):
            reads.append(node)
        elif isinstance(node, ast.Call) and _callee(node) in KEY_CALLS | {"resolved_rubric"}:
            reads.append(node)
    return reads


def _function(tree: ast.AST, name: str) -> ast.FunctionDef:
    [function] = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == name]
    return function


def test_exercise_authoring_reads_only_the_authors_own_output():
    tree = ast.parse((ROOT / "src/learnloop/content/authoring/exercise_authoring.py").read_text(encoding="utf-8"))
    author = _function(tree, "author_exercises")
    # ``result`` is the author's response, and the loop over its items is where every key or rubric is read.
    assert any(isinstance(node, ast.Assign) and [ast.unparse(target) for target in node.targets] == ["result"]
               and isinstance(node.value, ast.Call) and ast.unparse(node.value.func) == "request_exercise_authoring"
               for node in ast.walk(author))
    loops = [node for node in ast.walk(author) if isinstance(node, ast.For) and "result.items" in ast.unparse(node.iter)
             and "entry" in ast.unparse(node.target)]
    inside = {id(node) for loop in loops for node in ast.walk(loop)}
    reads = _key_reads(tree)
    assert reads and all(id(node) in inside for node in reads), [ast.unparse(node) for node in reads]
    assert all(isinstance(node, ast.Attribute) and ast.unparse(node.value) == "entry" for node in reads)


def test_the_teacher_reads_a_rubric_only_to_score_an_answer_it_graded():
    tree = ast.parse((ROOT / "src/learnloop/teacher/service.py").read_text(encoding="utf-8"))
    [read] = _key_reads(tree)
    check = _function(tree, "_answer_check")
    assert read in list(ast.walk(check))
    # Only its maximum points, read after the grader graded the answer.
    [use] = [node for node in ast.walk(check) if isinstance(node, ast.Call) and read in node.args]
    assert ast.unparse(use.func) == "getattr" and ast.literal_eval(use.args[1]) == "max_points"
    graded = [node for node in ast.walk(check) if isinstance(node, ast.Call) and ast.unparse(node.func) == "CK.grade_answer"]
    assert graded and all(node.lineno < read.lineno for node in graded)


def test_the_discrimination_backfill_runs_its_gate_without_a_model():
    tree = ast.parse((ROOT / "src/learnloop/diagnosis/diagnostic_gate.py").read_text(encoding="utf-8"))
    backfill = _function(tree, "backfill_discrimination_rows")
    [gate] = [node for node in ast.walk(backfill) if isinstance(node, ast.Call) and _callee(node) == "run_discrimination_gate"]
    assert "grading_client" not in {keyword.arg for keyword in gate.keywords}
    reads = _key_reads(tree)
    assert reads and all(node in list(ast.walk(backfill)) for node in reads), [ast.unparse(node) for node in reads]


def test_the_misconception_veto_reads_rubric_maxima_only():
    tree = ast.parse((ROOT / "src/learnloop/diagnosis/misconceptions.py").read_text(encoding="utf-8"))
    veto = _function(tree, "_postdictive_trace_consistent")
    reads = _key_reads(tree)
    assert reads and all(node in list(ast.walk(veto)) for node in reads)
    assert ast.unparse(veto.returns) == "bool" and not _calls(veto) & (PROMPT_CALLS | GRADER_CALLS)


@pytest.mark.parametrize("state", STATES)
@pytest.mark.parametrize("route", ["whole", "topic", "diagnostic"])
def test_authors_see_held_questions_to_avoid_duplicates_but_never_their_keys_or_rubrics(
    tmp_path, monkeypatch, state, route,
):
    import json

    from learnloop.content.proposals import proposals
    from tests.assessment_hold_helpers import RecordingModel, Stopped

    held = make_held(state, tmp_path, monkeypatch)
    vault = held.lesson.vault()
    item = vault.practice_items[held.item_id]
    question = "Which eigenvalue belongs to the held question?"
    rubric_text, hint_text = "HELD_RUBRIC_CRITERION", "HELD_HINT_SOLUTION"
    rubric = item.grading_rubric or vault.rubric_for_item(item)
    criterion = rubric.criteria[0].model_copy(update={"description": rubric_text})
    vault.practice_items[item.id] = item.model_copy(update={
        "prompt": question, "hints": [hint_text],
        "grading_rubric": rubric.model_copy(update={"criteria": [criterion]}),
    })
    monkeypatch.setattr(proposals, "load_vault", lambda root: vault)
    if route == "diagnostic":
        def context(source_id):
            return proposals.build_diagnostic_authoring_context(vault, held.lesson.repository, {
                "id": "need_after_a_miss", "practice_item_id": source_id,
                "learning_object_id": vault.practice_items[source_id].learning_object_id,
            })

        built = context(item.id)
        target = json.loads(built.instructions.split("DIAGNOSTIC_TARGET:\n", 1)[1])
        assert target["source_item"] is None
        ordinary = context(ORDINARY)
        ordinary_target = json.loads(ordinary.instructions.split("DIAGNOSTIC_TARGET:\n", 1)[1])
        assert ordinary_target["source_item"]["id"] == ORDINARY
        assert vault.practice_items[ORDINARY].prompt[:40] in proposals.authoring_prompt(ordinary)
        prompt = proposals.authoring_prompt(built)
    else:
        model = RecordingModel()
        kwargs = ({"part_requests": [{"topic_id": "topic", "subjects": vault.subjects_for_item(item)}],
                   "part_scopes": ["held-question-context"]} if route == "topic" else {})
        with pytest.raises(Stopped):
            proposals.generate_authoring_proposal(vault.root, model, instructions="Write one more question.", **kwargs)
        [prompt] = model.prompts
    assert question in prompt and item.id in prompt
    assert ORDINARY in prompt
    assert held.key not in prompt
    assert rubric_text not in prompt
    assert hint_text not in prompt
    entry = next(row for row in proposals.build_authoring_context(vault).practice_items if row["id"] == item.id)
    assert entry == {"id": item.id, "learning_object_id": item.learning_object_id, "prompt": question}
