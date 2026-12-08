"""Authored scalar/IRT parameters and FSRS D have separate readers."""

import ast
import re
from collections import Counter
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from learnloop.algorithm_versions import LABEL_RETIRED_ALGORITHM_VERSION
from learnloop.config import EvidenceConfig, MasteryConfig, ProbeConfig
from learnloop.daily_plan.lesson_suggestion import _predicted
from learnloop.delayed_checks import predicted_item_success
from learnloop.diagnosis.probes import resolve_item_irt
from learnloop.learner import lesson_weight as LW
from learnloop.learner.mastery import item_irt_params
from learnloop.scheduling.selection_rewards import item_demand_vector
from learnloop.teacher import checks, delayed
from learnloop.teacher.brief import lo_prediction


#: The tag the literal values below were captured at (the label's retirement); later successors' own gates (open
#: lessons' reservations, for one) would ask these stand-in objects for more than they offer.
def _literal_inputs(scalar_difficulty, lo_scalar_difficulty, algorithm_version=LABEL_RETIRED_ALGORITHM_VERSION):
    mastery = MasteryConfig()
    item = NS(id="pi", learning_object_id="lo", difficulty=scalar_difficulty,
              evidence_weights={"f": 1.0}, evidence_facets=["f"], retrieval_demand=0.7,
              transfer_distance=0.0, scaffold_level=0.0, surface_family=None, repair_targets=[])
    lo = NS(id="lo", difficulty_prior=lo_scalar_difficulty)
    vault = NS(config=NS(mastery=mastery, probe=ProbeConfig(), evidence=EvidenceConfig(),
                         adaptive_difficulty=NS(practice_band=(0.7, 0.8)),
                         algorithms=NS(algorithm_version=algorithm_version)),
               practice_items={"pi": item}, learning_objects={"lo": lo},
               learning_object_for_item=lambda _: lo, rubric_for_item=lambda _: None)
    state = NS(logit_mean=0.4, logit_variance=0.3, last_evidence_at="2026-11-01T00:00:00Z")
    repository = NS(mastery_state=lambda _: state,
                    practice_item_states=lambda: {"pi": NS(difficulty=9.0)})
    return vault, repository, item, lo


# Captured from the unchanged callers at bcccfa2174 before routing edits: an unlabelled item, no LO prior.
EXPECTED = {'probe': (1.0, 0.0),
 'suggestion': 0.5934713636269644,
 'demand': (1.0, 0.0),
 'brief': {'source': 'mastery_ekf',
           'p': 0.5935,
           'interval': [0.3377, 0.8136],
           'words': "about 59% on a fresh question on your own (between 34% and 81%; LearnLoop's mastery model)",
           'mu': 0.4,
           'variance': 0.3,
           'item_a': 1.0,
           'item_b': 0.0,
           'last_evidence_at': '2026-11-01T00:00:00Z'},
 'cold_reference': {'item_id': 'pi', 'a': 1.0, 'b': 0.0, 'days': 3.0, 'dated_by': 'legacy'},
 'check': {'a': 1.0,
           'b': 0.0,
           'learned': 0.5,
           'applied': 0.7996425075277717,
           'pool': {'family': 'family',
                    'lambda': 0.18065079365079373,
                    'p_b': 0.65,
                    'p_a': 0.6071010703748768,
                    'target': 0.6148507960584249,
                    'reference': {}}},
 'delayed': 0.5934713636269644,
 'seam': (1.0, 0.0)}


def _caller_values(monkeypatch, vault, repository, item, lo) -> dict:
    monkeypatch.setattr(LW, "replay_state", lambda *args, **kwargs: LW.WeightState())
    import learnloop.learner_protection as protection

    monkeypatch.setattr(protection, "withheld_items", lambda *args: None)
    monkeypatch.setattr(delayed, "candidates", lambda *args, **kwargs: [item])
    monkeypatch.setattr(delayed, "pick", lambda *args, **kwargs: item)
    monkeypatch.setattr(delayed, "_attempted", lambda *args: set())
    monkeypatch.setattr(delayed, "_revealed", lambda *args: set())
    monkeypatch.setattr(delayed, "due_days", lambda *args, **kwargs: (3.0, "legacy"))
    mass = checks.check_mass(vault, repository, learning_object_id="lo", tap=3, hedge=None,
                             correctness=1.0, item=item, as_of="2026-11-02T00:00:00Z",
                             p_teacher_retained=0.65, family="family")
    reference = checks.cold_reference(vault, repository, "lo", lesson_id="lesson", exclude=[], lesson_item_ids=[])
    demand = item_demand_vector(vault, item, lo, None)
    return {
        "probe": resolve_item_irt(vault, item)[:2],
        "suggestion": _predicted(vault, repository, "lo", "2026-11-02T00:00:00Z"),
        "demand": (demand.discrimination_a, demand.difficulty_b),
        "brief": lo_prediction(vault, repository, "lo"),
        "cold_reference": reference,
        "check": {"a": mass["sensitivity"]["item_a"], "b": mass["sensitivity"]["item_b"],
                  "learned": mass["mass_learned"], "applied": mass["mass_applied"], "pool": mass["pool"]},
        "delayed": predicted_item_success(vault, repository, item),
        "seam": item_irt_params(vault.config.mastery),
    }


@pytest.mark.parametrize("case", range(3), ids=["item_scalar", "lo_scalar", "default"])
@pytest.mark.parametrize("caller", tuple(EXPECTED))
def test_every_caller_reads_no_label(monkeypatch, case, caller):
    """The label is read by no caller: an item label, an LO prior or neither give the same no-label values, the ones
    the predecessor gave an unlabelled item (captured below). Since the second floor the seam has no label branch."""

    scalar_difficulty, lo_scalar_difficulty = [(0.8, 0.2), (None, 0.2), (None, None)][case]
    vault, repository, item, lo = _literal_inputs(scalar_difficulty, lo_scalar_difficulty)
    assert _caller_values(monkeypatch, vault, repository, item, lo)[caller] == EXPECTED[caller]


def test_the_terminal_practice_line_shows_no_difficulty_scalar():
    """H1-1: the scalar bar fell back from the absent item label to FSRS D (1-10) ahead of the LO's 0-1 prior.
    The bar is gone with the label: neither the prior (0.2) nor FSRS D (9) is shown as a difficulty."""
    pytest.importorskip("textual")
    from learnloop.tui.screens.practice import PracticeScreen

    vault, repository, item, lo = _literal_inputs(None, 0.2)
    screen = NS(practice_item=item, learning_object=lo, state=NS(vault=vault, repository=repository),
                _mastery_mean_sd=lambda: (0.6, 0.1))
    line = PracticeScreen._mastery_content(screen).plain
    assert line.startswith("mastery")
    assert "difficulty" not in line and "0.20" not in line and "9.0" not in line


REPOSITORY = Path(__file__).resolve().parents[1]

# Pin each expression as well as its count: replacing item.difficulty with
# state.difficulty must fail even when the number of reads stays the same.
# Each entry is audited, not a claim that a source scan can infer Python types.
AUDITED_READERS = {
    'src/learnloop/adaptive_difficulty/replay.py': (
        'scalar: reconstruct z_llm for historical AD events, below the AD label retirement only',
        {
            "_historical_signals: 'difficulty'": 1,
            "_historical_signals: getattr(item, 'difficulty', None)": 1,
            '_historical_signals: item.difficulty': 1,
        },
    ),
    'src/learnloop/adaptive_difficulty/serve_inputs.py': (
        'scalar: z_llm input receipt below the AD label retirement only, no FSRS state',
        {
            "_z_llm: 'difficulty'": 1,
            "_z_llm: getattr(item, 'difficulty', None)": 1,
            '_z_llm: item.difficulty': 1,
        },
    ),
    'src/learnloop/attempts/attempts.py': (
        'separate: scalar/IRT mastery (the EB prior starts at its b); FSRS review, summary and state conversion',
        {
            "_fsrs_review_summary: 'difficulty'": 3,
            "_fsrs_review_summary: getattr(next_memory, 'difficulty', None)": 1,
            "_fsrs_review_summary: getattr(previous_state, 'difficulty', None)": 1,
            '_memory_state: state.difficulty': 2,
            'grade_application: next_memory.difficulty': 1,
        },
    ),
    'src/learnloop/attempts/measurement_corrections.py': (
        'scalar: the corrected copy is written without the source item\'s label (key names, no reading)',
        {
            "create_measurement_correction: 'difficulty'": 1,
        },
    ),
    'src/learnloop/cli/success_head.py': (
        'metadata: difficulty-feature coverage flag, neither numerical difficulty',
        {
            "success_head_eval: 'difficulty'": 1,
            "success_head_eval: coverage['difficulty']": 1,
        },
    ),
    'src/learnloop/content/proposals/patches.py': (
        'separate: the label keys a stored proposal may carry are dropped on apply (key names, no reading); FSRS: '
        'preserve memory state while deactivating a rejected item',
        {
            "<module>: 'difficulty'": 1,
            "<module>: 'difficulty_prior'": 1,
            '_apply_reject_side_effect: state.difficulty': 1,
        },
    ),
    'src/learnloop/daily_plan/objective_inputs.py': (
        'FSRS: read practiced items for the topic memory summary',
        {
            "_practiced: 'SELECT practice_item_id, stability, difficulty, last_attempt_at FROM practice_item_state WHERE stability IS NOT NULL AND last_attempt_at IS NOT NULL'": 1,
        },
    ),
    'src/learnloop/db/stores/pf.py': (
        'scalar: column list used by generic candidate persistence and row transport',
        {
            "<module>: 'difficulty'": 1,
        },
    ),
    'src/learnloop/db/stores/practice_state.py': (
        'FSRS: decode persisted state and write memory state records',
        {
            "_practice_item_state: 'difficulty'": 1,
            "_practice_item_state: row['difficulty']": 1,
            '_record_attempt_practice_item_state: state.difficulty': 1,
            '_upsert_practice_item_state_record: state.difficulty': 1,
        },
    ),
    'src/learnloop/field/item_content.py': (
        'metadata: solver-panel feature coverage report',
        {
            "load_content_index: 'difficulty'": 1,
        },
    ),
    'src/learnloop/field/outcomes.py': (
        'scalar/IRT: historical features and uncertainty flag, omitting LLM-estimated labels',
        {
            '_load: item.difficulty': 1,
        },
    ),
    'src/learnloop/field/probability_states.py': (
        'scalar: explain the authored or measured prior in item view',
        {
            "item_view: 'difficulty_prior'": 1,
            'item_view: item.difficulty': 2,
        },
    ),
    'src/learnloop/field/success_head.py': (
        'metadata: self.difficulty enables the solver-panel b feature; no FSRS value',
        {
            "<module>: 'difficulty'": 1,
            "__init__: 'difficulty'": 1,
            "_explicit: 'difficulty'": 1,
            '_explicit: self.difficulty': 1,
            "_prior: 'difficulty'": 1,
            'covers: self.difficulty': 1,
        },
    ),
    'src/learnloop/followup_run/admission.py': (
        'scalar: system-owned instrument axis name, no numerical reading; frozen (stored on the item, hashed into the audit id)',
        {
            "<module>: 'difficulty'": 1,
        },
    ),
    'src/learnloop/goals/exam_pool.py': (
        'scalar: stratify the held-out pool, below the exam strata retirement only',
        {
            '_difficulty_stratum: item.difficulty': 1,
        },
    ),
    'src/learnloop/router_objective/decision_state.py': (
        'FSRS: item memory projection in the decision receipt',
        {
            "_item_rows: 'SELECT practice_item_id, difficulty, stability, due_at, last_attempt_at FROM practice_item_state WHERE practice_item_id IN ('": 1,
            "_item_rows: 'difficulty'": 1,
            "_item_rows: row['difficulty']": 1,
        },
    ),
    'src/learnloop/router_objective/rollouts.py': (
        'FSRS: initialize rollout D from topic memory summaries',
        {
            'initial: t.difficulty': 1,
        },
    ),
    'src/learnloop/scheduling/family_memory_model.py': (
        'FSRS: preserve D across credit and freeze replay history bytes',
        {
            'observe: state.difficulty': 1,
            'snapshot_bytes: h.state.difficulty': 1,
        },
    ),
    'src/learnloop/scheduling/fsrs.py': (
        'FSRS: review update uses previous D',
        {
            'apply_review: previous.difficulty': 1,
        },
    ),
    'src/learnloop/substrate/card_lineage.py': (
        'separate: scalar contract edit axis; FSRS card projection from review memory',
        {
            "<module>: 'difficulty'": 1,
            'rebuild_card_state: memory.difficulty': 1,
        },
    ),
    'src/learnloop/substrate/family_memory.py': (
        'FSRS: persist replayed family memory projection',
        {
            'rebuild_family_memory: history.state.difficulty': 1,
        },
    ),
    'src/learnloop/substrate/shadow_rebuild.py': (
        'FSRS: named projection fields compared by the generic shadow reader',
        {
            "<module>: 'difficulty'": 2,
        },
    ),
    'src/learnloop/vault/hashes.py': (
        'scalar: frozen hash input; persisted key must keep its bytes',
        {
            "practice_item_hash: 'difficulty'": 1,
            'practice_item_hash: practice_item.difficulty': 1,
        },
    ),
    'src/learnloop/vault/writer.py': (
        'scalar: YAML serialization order for persisted item and LO fields',
        {
            "<module>: 'difficulty'": 1,
            "<module>: 'difficulty_prior'": 1,
        },
    ),
    'src/learnloop_sidecar/handlers/serializers.py': (
        'FSRS: the practice-item state DTO (D); the label leaves the item and LO DTOs',
        {
            "practice_item_state_dto: 'difficulty'": 1,
            'practice_item_state_dto: state.difficulty': 1,
        },
    ),
}


def _reads(source: str) -> Counter[str]:
    tree = ast.parse(source)
    parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    found = []
    for node in ast.walk(tree):
        read = False
        if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Load) and node.attr in {'difficulty', 'difficulty_prior'}:
            read = True
        if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load) and isinstance(node.slice, ast.Constant) and node.slice.value in {'difficulty', 'difficulty_prior'}:
            read = True
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == 'getattr' and len(node.args) > 1:
                read = isinstance(node.args[1], ast.Constant) and node.args[1].value in {'difficulty', 'difficulty_prior'}
            if isinstance(node.func, ast.Attribute) and node.func.attr == 'get' and node.args:
                read = isinstance(node.args[0], ast.Constant) and node.args[0].value in {'difficulty', 'difficulty_prior'}
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            read = node.value in {'difficulty', 'difficulty_prior'} or bool(re.search(r"^\s*SELECT\b[\s\S]*\b(?:difficulty|difficulty_prior)\b", node.value, re.I))
        if read:
            parent = parents.get(node)
            while parent is not None and not isinstance(parent, (ast.FunctionDef, ast.AsyncFunctionDef)):
                parent = parents.get(parent)
            found.append((parent.name if parent else '<module>', ast.unparse(node), node.lineno))
    return Counter(f"{function}: {expression}" for function, expression, _line in found)


def _assert_audited(repository: Path) -> None:
    current = {}
    for path in sorted((repository / "src").rglob("*.py")):
        sites = _reads(path.read_text(encoding="utf-8"))
        if sites:
            current[path.relative_to(repository).as_posix()] = sites
    expected = {path: Counter(sites) for path, (reason, sites) in AUDITED_READERS.items()}
    assert all(reason.strip() for reason, _sites in AUDITED_READERS.values())
    differences = {
        path: {"new": dict(current.get(path, Counter()) - expected.get(path, Counter())),
               "removed": dict(expected.get(path, Counter()) - current.get(path, Counter()))}
        for path in sorted(current.keys() | expected.keys())
        if current.get(path) != expected.get(path)
    }
    assert not differences, f"Unaudited scalar/FSRS readers (audit kind and reason): {differences}"


def test_difficulty_readers_keep_scalar_and_fsrs_apart() -> None:
    _assert_audited(REPOSITORY)
