"""Every reader of "was this answer shown" answers as it did before the one read (reveal adjudication stage 0).

The values in ``tests/reveal_read_identity_pins.json`` were captured from the readers' public entry points on the
base commit's source, before the read was moved into ``serve_eligibility``: ``python tests/test_reveal_read_identity.py
--capture --base-export DIR``, where DIR is a ``git archive`` export of that commit's ``src``, ``tests`` and
``migrations`` (the capture refuses to run on any other source). Each case calls the same entry point now; any value
that moves (a total in its last bit, a row id's order, a verdict) fails. Two vaults: the migration head fixture (its ledger is empty) and
a synthetic vault with one row per reveal kind (a routine display, a self-grade disclosure, a lesson display, an
attempt-linked display, a zero amount, rows just under and just at the auto-prime cutoff, rows on both sides of the
routine coverage and the cold delay). No model call.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from collections.abc import Callable
from contextlib import closing
from dataclasses import asdict, is_dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

#: The capture mode runs only against an export of the base commit's source (``git archive`` of its ``src``,
#: ``tests`` and ``migrations``), never a checkout: a behaviour change could otherwise be pinned as the before.
BASE_EXPORT_FLAG = "--base-export"
if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1:3] != ["--capture", BASE_EXPORT_FLAG]:
        raise SystemExit(f"usage: python tests/test_reveal_read_identity.py --capture {BASE_EXPORT_FLAG} DIR")
    _EXPORT = Path(sys.argv[3]).resolve()
    if (_EXPORT / ".git").exists() or not (_EXPORT / "src" / "learnloop").is_dir():
        raise SystemExit(f"{_EXPORT} is not a source export (a checkout has .git; an export has src/learnloop)")
    sys.path[:0] = [str(_EXPORT / "src"), str(_EXPORT)]

from learnloop.attempts.attempts import AttemptDraft, SelfGradeInput, complete_self_graded_attempt
from learnloop.clock import FrozenClock
from learnloop.db.repositories import Repository
from learnloop.vault.loader import load_vault
from learnloop.vault.paths import VaultPaths
from tests.helpers import MIGRATION_HEAD_FIXTURE, create_basic_vault, head_vault_at_latest

PINS = Path(__file__).with_name("reveal_read_identity_pins.json")

S = datetime(2026, 10, 12, 10, 0, tzinfo=UTC)
A, B = "pi_svd_define_001", "pi_svd_define_002"
LO = "lo_svd_definition"
GHOST, UNDER, AT_CUT, PAIR, ZERO = "pi_ghost", "pi_under", "pi_at_cut", "pi_pair_at_cut", "pi_zero"
GHOST_LO = "lo_ghost"
FRESH, FRESH_REVEALED = "pi_svd_define_003", "pi_svd_define_004"
SUBMISSION, TRACE = "retry-key-1", "my frozen trace"


def iso(moment: datetime) -> str:
    return moment.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


#: The instants every reader is asked at.
PROBES = {
    "s_minus_2d": S - timedelta(days=2),
    "s_minus_1d": S - timedelta(days=1),
    "s": S,
    "s_plus_2h": S + timedelta(hours=2),
    "s_plus_26h": S + timedelta(hours=26),
    "s_plus_3d": S + timedelta(days=3),
}


def _normal(value: Any, aliases: dict[str, str] | None = None) -> Any:
    """JSON-able with every float kept exact (``repr``), every sequence a list, and every generated id (an attempt's,
    a task's) under a stable alias, so the pins do not depend on the ids a run mints."""

    if aliases:
        return _aliased(_normal(value), aliases)
    if is_dataclass(value) and not isinstance(value, type):
        return _normal(asdict(value))
    if isinstance(value, dict):
        return {str(key): _normal(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_normal(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return sorted(_normal(item) for item in value)
    if isinstance(value, float):
        return {"float": repr(value)}
    if isinstance(value, (str, int, bool)) or value is None:
        return value
    return repr(value)


def _aliased(value: Any, aliases: dict[str, str]) -> Any:
    if isinstance(value, dict):
        return {_aliased(key, aliases): _aliased(item, aliases) for key, item in value.items()}
    if isinstance(value, list):
        return [_aliased(item, aliases) for item in value]
    if isinstance(value, str):
        for generated, alias in aliases.items():
            value = value.replace(generated, alias)
    return value


# -- the vaults ------------------------------------------------------------------------------------


def _synthetic(root: Path) -> SimpleNamespace:
    from learnloop.attempts.reveal_ledger import disclosure_basis
    from learnloop.serve_eligibility import trace_hash
    from learnloop.vault.writer import upsert_practice_item

    paths = create_basic_vault(root / "synthetic")
    upsert_practice_item(paths.root, {
        "id": B, "learning_object_id": LO, "subjects": None, "practice_mode": "short_answer",
        "attempt_types_allowed": ["independent_attempt"], "evidence_facets": ["recall"],
        "evidence_weights": {"recall": 1.0}, "prompt": "Follow-up: define SVD again.",
        "expected_answer": "A matrix factorization into U, Sigma, and V transpose.",
        "grading_rubric": {"max_points": 4, "criteria": [{"id": "correctness", "points": 4,
                                                          "description": "Correct definition."}], "fatal_errors": []},
        "family_id": "fam_svd", "variant_relation": "isomorph",
        "created_at": "2026-05-19T12:00:00Z", "updated_at": "2026-05-19T12:00:00Z",
    }, clock=FrozenClock(S - timedelta(days=10)))
    # Two unattempted items on the LO, one with a reveal: the "never attempted, never revealed" readers tell them apart.
    for extra in (FRESH, FRESH_REVEALED):
        upsert_practice_item(paths.root, {
            "id": extra, "learning_object_id": LO, "subjects": None, "practice_mode": "short_answer",
            "attempt_types_allowed": ["independent_attempt"], "evidence_facets": ["recall"],
            "evidence_weights": {"recall": 1.0}, "prompt": f"State the SVD ({extra}).",
            "expected_answer": "A matrix factorization into U, Sigma, and V transpose.",
            "grading_rubric": {"max_points": 4, "criteria": [{"id": "correctness", "points": 4,
                                                              "description": "Correct."}], "fatal_errors": []},
            "created_at": "2026-05-19T12:00:00Z", "updated_at": "2026-05-19T12:00:00Z",
        }, clock=FrozenClock(S - timedelta(days=10)))
    vault = load_vault(paths.root)
    repository = Repository(paths.sqlite_path)
    attempt = complete_self_graded_attempt(
        vault, repository, AttemptDraft(practice_item_id=A, learner_answer_md="an earlier answer"),
        SelfGradeInput(criterion_points={"correctness": 2}, confidence=3), clock=FrozenClock(S - timedelta(days=3)),
    )
    attempt_row = repository.fetch_practice_attempt(attempt.attempt_id)
    attempt_at = str(attempt_row["created_at"])
    own_basis = disclosure_basis(SUBMISSION, trace_hash(TRACE))
    other_basis = disclosure_basis("retry-key-2", trace_hash("another trace"))

    def row(row_id: str, item: str, kind: str, amount: float, at: datetime | str, *, lo: str | None = LO,
            basis: str | None = None, attempt_id: str | None = None, episode: str | None = None) -> None:
        repository.insert_reveal_event({
            "id": row_id, "practice_item_id": item, "learning_object_id": lo, "source_kind": kind, "amount": amount,
            "basis": basis, "attempt_id": attempt_id, "remediation_episode_id": episode,
            "created_at": at if isinstance(at, str) else iso(at),
        })

    row("r01_tutor", A, "tutor_answer", 0.2, S - timedelta(days=2), basis="question:q1")
    row("r02_repair", A, "repair_display", 0.1, S - timedelta(days=1, hours=1), basis="repair_display:rs1", episode="ep1")
    row("r03_linked_display", A, "answer_display", 1.0, attempt_at, basis="answer:display", attempt_id=attempt.attempt_id)
    row("r04_routine", A, "answer_display", 1.0, S - timedelta(hours=23), basis="feedback_full_answer:desktop:d1")
    row("r05_self_grade_own", A, "answer_display", 1.0, S - timedelta(hours=5), basis=own_basis)
    row("r06_self_grade_other", A, "answer_display", 1.0, S - timedelta(hours=4), basis=other_basis)
    row("r07_redo", B, "guided_redo", 0.3, S - timedelta(hours=20))
    row("r08_lesson", B, "source_review", 0.05, S - timedelta(hours=10), basis="lesson:L1")
    row("r09_routine_old", B, "answer_display", 1.0, S - timedelta(days=3), basis="feedback_full_answer:desktop:d2")
    row("r10_routine_edge", B, "answer_display", 1.0, S - timedelta(hours=25), basis="feedback_full_answer:desktop:d3")
    row("r11_ghost", GHOST, "tutor_answer", 0.6, S - timedelta(days=1), lo=GHOST_LO)
    row("r12_under_a", UNDER, "tutor_answer", 0.3, S - timedelta(hours=2), lo=GHOST_LO)
    row("r13_under_b", UNDER, "source_review", 0.0499999, S - timedelta(hours=1), lo=GHOST_LO)
    row("r14_at_cut", AT_CUT, "tutor_answer", 0.35, S - timedelta(hours=2), lo=None)
    row("r15_pair_a", PAIR, "tutor_answer", 0.175, S - timedelta(hours=2), lo=GHOST_LO)
    row("r16_pair_b", PAIR, "repair_display", 0.175, S - timedelta(hours=1), lo=GHOST_LO)
    row("r17_zero", ZERO, "tutor_answer", 0.0, S - timedelta(hours=3), lo=GHOST_LO)
    row("r18_lesson_a", A, "tutor_answer", 0.1, S - timedelta(hours=6), basis="lesson:L2")
    row("r19_cold_edge", A, "source_review", 0.05, S - timedelta(days=1), basis="source:x")
    row("r20_after", A, "tutor_answer", 0.4, S + timedelta(hours=1))
    row("r21_fresh_revealed", FRESH_REVEALED, "tutor_answer", 0.1, S - timedelta(days=6))
    with repository.connection() as connection:
        for lesson_id, closed in (("L1", None), ("L2", iso(S - timedelta(hours=8)))):
            connection.execute(
                "INSERT INTO lessons(id, driver, origin, entry, goal_text, goal_json, learning_object_ids_json, "
                "doctrine_version, brief_version, algorithm_version, opened_at, closed_at, close_reason) "
                "VALUES (?, 'desktop', 'learner_pick', 'learning_object', 'g', '{}', ?, 'd', 'b', 'v', ?, ?, ?)",
                (lesson_id, json.dumps([LO]), iso(S - timedelta(days=4)), closed,
                 "learner_stop" if closed else None))
        connection.execute(
            "INSERT INTO question_events(id, context, question_md, created_at, practice_item_id) "
            "VALUES ('q_after_reveal', 'practice', 'why?', ?, ?)", (iso(S - timedelta(hours=1)), A))
        connection.execute(
            "INSERT INTO question_events(id, context, question_md, created_at, practice_item_id) "
            "VALUES ('q_before_reveal', 'practice', 'why?', ?, ?)", (iso(S - timedelta(days=5)), A))
        connection.commit()
    # B's first attempt comes after reveals on B: the lesson-weight outcome reader leaves it out, A's it keeps.
    later = complete_self_graded_attempt(
        vault, repository, AttemptDraft(practice_item_id=B, learner_answer_md="after the redo"),
        SelfGradeInput(criterion_points={"correctness": 4}, confidence=3), clock=FrozenClock(S - timedelta(hours=1)),
    )
    aliases = {attempt.attempt_id: "<attempt on A>", later.attempt_id: "<attempt on B>"}
    task_ids: list[str] = []
    for kind, item, created in (("cold_retry", A, S - timedelta(days=2, hours=12)),
                                ("certification_cold_probe", B, S - timedelta(hours=21))):
        task_id = repository.create_followup_task(
            kind=kind, case_kind="diagnosis", case_ref=f"case:{kind}", not_before=iso(S + timedelta(hours=12)),
            selected_item_id=item, expires_at=iso(S + timedelta(days=10)), learning_object_id=LO,
            clock=FrozenClock(created),
        )
        task_ids.append(str(task_id["id"] if isinstance(task_id, dict) else task_id))
        aliases[task_ids[-1]] = f"<{kind} task>"
    return SimpleNamespace(vault=load_vault(paths.root), repository=repository, attempt_id=attempt.attempt_id,
                           attempt_at=attempt_at, items=(A, B, FRESH, FRESH_REVEALED, GHOST, UNDER, AT_CUT, PAIR, ZERO, "pi_none"),
                           aliases=aliases, task_ids=tuple(task_ids))


def _head(root: Path) -> SimpleNamespace:
    from learnloop.db.copies import copy_tree_with_databases

    target = root / "head"
    copy_tree_with_databases(MIGRATION_HEAD_FIXTURE, target)
    head_vault_at_latest(target)
    vault = load_vault(target)
    repository = Repository(VaultPaths(vault.root, vault.config).sqlite_path)
    with repository.connection() as connection:
        rows = connection.execute(
            "SELECT id, practice_item_id, created_at FROM practice_attempts ORDER BY created_at, id").fetchall()
    first = rows[0] if rows else None
    items = tuple(dict.fromkeys([*sorted(vault.practice_items), *(str(r[1]) for r in rows)]))
    return SimpleNamespace(vault=vault, repository=repository, attempt_id=str(first[0]) if first else None,
                           attempt_at=str(first[2]) if first else None, items=items[:4], aliases={}, task_ids=())


# -- the readers -----------------------------------------------------------------------------------


def _connection(env: SimpleNamespace) -> sqlite3.Connection:
    from learnloop.db.connection import connect

    return closing(connect(env.repository.sqlite_path, read_only=True))


def _lo(env: SimpleNamespace, item_id: str) -> str | None:
    item = env.vault.practice_items.get(item_id)
    return item.learning_object_id if item is not None else (GHOST_LO if item_id.startswith("pi_") else None)


def submit_and_serve(env: SimpleNamespace) -> Any:
    from learnloop import serve_eligibility as se
    from learnloop.attempts.attempts import reveal_total_for_submission

    out = {}
    for item in env.items:
        for name, moment in PROBES.items():
            at = iso(moment)
            for bounded in (False, True):
                for submission in ((None, None), (SUBMISSION, TRACE)):
                    inputs = se.gather(env.repository, practice_item_id=item, learning_object_id=_lo(env, item), at=at,
                                       window_until=at if bounded else None, submission_id=submission[0],
                                       learner_answer_md=submission[1])
                    exposure = se.submit_exposure(inputs)
                    key = f"{item}|{name}|{'bounded' if bounded else 'live'}|{submission[0] or 'none'}"
                    out[key] = {
                        "exposure": {"total": exposure.total, "primed": exposure.primed_by_ledger,
                                     "counted": [row.id for row in exposure.counted],
                                     "standing": exposure.standing_total, "lapses_at": exposure.lapses_at},
                        "total_for_submission": reveal_total_for_submission(
                            env.repository, item, until=at if bounded else None, submission_id=submission[0],
                            learner_answer_md=submission[1], clock=FrozenClock(moment)),
                        "decisions": {request: se.decide(inputs, request).record() for request in se.REQUESTS},
                        "holds": [
                            {"task": task.id, "holds": [(row.id, released, reason)
                                                        for row, released, reason in se.cold_task_holds(inputs, task)]}
                            for task in [*inputs.tasks, se.FollowupTask(id="synthetic", kind="cold_retry",
                                                                        created_at=iso(S - timedelta(days=1, hours=2)),
                                                                        not_before=at, expires_at=None)]
                        ],
                    }
    return out


def check_once(env: SimpleNamespace) -> Any:
    from learnloop import serve_eligibility as se

    if not env.attempt_id:
        return None
    item = str(env.repository.fetch_practice_attempt(env.attempt_id)["practice_item_id"])
    return {str(created): se.check_once_at_attempt(
        env.repository, practice_item_id=item, learning_object_id=_lo(env, item), attempt_id=env.attempt_id,
        attempt_at=env.attempt_at, check_created_at=created).record()
        for created in (None, iso(S - timedelta(days=5)))}


def admissibility(env: SimpleNamespace) -> Any:
    from learnloop.attempts.reveal_ledger import production_admissibility

    out = {}
    for item in env.items:
        for target in ("item", "lo", "both"):
            for name, moment in PROBES.items():
                for since_name, since in (("open", None), ("s_minus_30h", iso(S - timedelta(hours=30)))):
                    for production in (None, env.attempt_id):
                        verdict = production_admissibility(
                            env.repository,
                            practice_item_id=item if target != "lo" else None,
                            learning_object_id=_lo(env, item) if target != "item" else None,
                            produced_at=iso(moment), since=since, production_id=production,
                            read_at=iso(S), excluding_attempt_id=production,
                            exempt=lambda row: row.get("id") == "r19_cold_edge",
                        )
                        out[f"{item}|{target}|{name}|{since_name}|{production or 'none'}"] = verdict
    return out


def topic(env: SimpleNamespace) -> Any:
    from learnloop.attempts.delayed_check_exposure import topic_exposure

    out = {}
    for item in env.items:
        for lesson in ("L1", "L2", "L_missing"):
            for since_name, since in (("s_minus_3d", iso(S - timedelta(days=3))), ("s_minus_9h", iso(S - timedelta(hours=9)))):
                for name, moment in PROBES.items():
                    for submission in (None, (SUBMISSION, TRACE)):
                        out[f"{item}|{lesson}|{since_name}|{name}|{bool(submission)}"] = topic_exposure(
                            env.repository, item_id=item, learning_object_id=_lo(env, item) or LO, lesson_id=lesson,
                            since=since, now=iso(moment), submission=submission)
    return out


def delayed_pick(env: SimpleNamespace) -> Any:
    from learnloop.delayed_checks import revealed_items

    return {lesson: revealed_items(env.repository, lesson) for lesson in ("", "L1", "L2", "missing")}


def practice_index_window(env: SimpleNamespace) -> Any:
    from learnloop.db.stores.practice_index import items_revealed_between

    out = {}
    with _connection(env) as connection:
        for name, moment in PROBES.items():
            for skip in ((), ("r07_redo", "r04_routine")):
                out[f"{name}|{len(skip)}"] = items_revealed_between(
                    connection, since=iso(moment - timedelta(days=1)), until=iso(moment), exclude_ids=skip)
    return out


def practice_index_filter(env: SimpleNamespace) -> Any:
    from learnloop.practice_index.retrieval import PracticeConstraints, filter_context

    out = {}
    for name, moment in PROBES.items():
        out[name] = filter_context(env.vault, env.repository, PracticeConstraints(exclude_revealed_families=True),
                                   clock=FrozenClock(moment))
    return out


def objective_check_items(env: SimpleNamespace) -> Any:
    from learnloop.daily_plan.objective_inputs import check_eligible_items

    los = sorted({item.learning_object_id for item in env.vault.practice_items.values()})
    return {name: check_eligible_items(env.vault, env.repository, los, now=moment) for name, moment in PROBES.items()}


def deliverable_check(env: SimpleNamespace) -> Any:
    from learnloop.source_retrieval.deliverable_path import check_item

    los = sorted({item.learning_object_id for item in env.vault.practice_items.values()})
    return {lo: check_item(env.vault, env.repository, lo) for lo in los}


def source_shown(env: SimpleNamespace) -> Any:
    from learnloop.db.stores.source_service import shown_items

    items = [SimpleNamespace(id=item, canonical_exercise=None) for item in env.items]
    with _connection(env) as connection:
        return shown_items(connection, items)


def source_serve_time(env: SimpleNamespace) -> Any:
    from learnloop.db.stores.source_service import serve_time_exposure

    out = {}
    with _connection(env) as connection:
        for item in env.items:
            for name, moment in PROBES.items():
                out[f"{item}|{name}"] = serve_time_exposure(
                    connection, practice_item_id=item, family_item_ids=[B] if item != B else [A],
                    extraction_id=None, span_ids=(), since=iso(moment - timedelta(days=1)))
    return out


def independent_check(env: SimpleNamespace) -> Any:
    from learnloop.instructional.exposure import independent_check_eligibility

    out = {}
    for item in env.items:
        for name, moment in PROBES.items():
            out[f"{item}|{name}"] = independent_check_eligibility(
                env.vault, env.repository, {"practice_item_id": item}, intent="retention", at=moment)
    return out


def text_gap_provenance(env: SimpleNamespace) -> Any:
    from learnloop.diagnosis.text_gaps.provenance import question_record

    out = {}
    with _connection(env) as connection:
        ids = [str(row[0]) for row in connection.execute("SELECT id FROM question_events ORDER BY id")]
        for event_id in ids:
            out[event_id] = question_record(connection, event_id)
    return out


def lesson_weight_outcomes(env: SimpleNamespace) -> Any:
    from learnloop.learner.lesson_weight import outcome_order, qualifying_outcomes

    version = env.vault.config.algorithms.algorithm_version
    los = sorted({item.learning_object_id for item in env.vault.practice_items.values()})
    with _connection(env) as connection:
        return {fit: qualifying_outcomes(connection, los, iso(S - timedelta(days=30)), order=outcome_order(version, fit=fit),
                                         algorithm_version=version) for fit in (False, True)}


def reader_families(env: SimpleNamespace) -> Any:
    from learnloop.instructional.reader_followups import revealed_families

    out = {}
    for name, moment in PROBES.items():
        session = SimpleNamespace(contains=lambda when, end=moment: when is not None and iso(end - timedelta(days=1)) <= when <= iso(end))
        out[name] = revealed_families(env.vault, env.repository, session)
    return out


def cold_deferrals(env: SimpleNamespace) -> Any:
    from learnloop.scheduling.scheduler import deferred_cold_followups

    return {name: deferred_cold_followups(env.vault, env.repository, clock=FrozenClock(moment))
            for name, moment in PROBES.items()}


def tutor_context(env: SimpleNamespace) -> Any:
    from learnloop.learner_context import learning_context

    los = sorted({item.learning_object_id for item in env.vault.practice_items.values()})
    out = {}
    for name, moment in PROBES.items():
        context = learning_context(env.vault, env.repository, learning_object_ids=los, now=moment,
                                   alias_key=b"reveal-read-identity")
        out[name] = sorted((trace["at"], trace["revealed_before"]) for trace in context["recent_answer_traces"])
    return out


def coldness_receipts(env: SimpleNamespace) -> Any:
    """The coldness receipt's final dimensions for each open cold task, with and without the cold attempt."""

    from learnloop.attempts.coldness_receipt import evaluate_final_coldness

    out = {}
    for task_id in env.task_ids:
        task = env.repository.followup_task(task_id)
        item = str(task.get("selected_item_id") or "")
        attempts = env.repository.list_recent_attempts_by_practice_item(item, limit=1)
        for attempt in (None, str(attempts[0]["id"]) if attempts else None):
            for name, moment in PROBES.items():
                evaluation = evaluate_final_coldness(env.vault, env.repository, task=task, cold_attempt_id=attempt,
                                                     clock=FrozenClock(moment))
                out[f"{task_id}|{attempt or 'none'}|{name}"] = evaluation
    return out


def intervention_outcomes(env: SimpleNamespace) -> Any:
    """An intervention on each item, two days before an unaided attempt at each probe: whether the reveal ledger
    leaves that attempt its cold outcome (a reveal on the item or its LO in the day before the answer masks it)."""

    from learnloop.substrate.intervention_outcomes import exposure_evidence, outcome_for

    with closing(_connection_raw(env)) as connection:
        evidence = exposure_evidence(connection)
    out = {}
    for item in env.items:
        for name, moment in PROBES.items():
            created = moment - timedelta(days=2)
            intervention = {"id": f"iv_{item}", "created_at": iso(created), "assets": {"practice_item_ids": [item]},
                            "targets": {"facets": ["recall"]}, "valuation": {}, "session_id": None}
            attempt = {"id": f"at_{item}_{name}", "practice_item_id": item, "learning_object_id": _lo(env, item),
                       "created_at": iso(moment), "session_id": None, "correctness": 0.9, "rubric_score": None,
                       "attempt_type": "independent_attempt", "hints_used": 0, "primed": 0, "latency_seconds": 30.0,
                       "declared_dont_know": 0, "facets": {"recall"}}
            row = outcome_for(intervention, [attempt], env.vault, as_of=moment + timedelta(days=1), signals=[],
                              evidence=evidence)
            out[f"{item}|{name}"] = {key: row.get(key) for key in ("cold_attempt_id", "cold_outcome_state")}
    return out


def sql_total(env: SimpleNamespace) -> Any:
    """The SQL twin's sum (``total_shown``) for submit's window and for the linked window bounded by ``until``. On
    the base the twin did not exist: its value there is the one the removed ``Repository.total_reveal_amount``
    returned for the same window (its ``until`` bounded every row, routine or not: the twin's ``bound``)."""

    from learnloop import serve_eligibility as se
    from learnloop.reveal_coverage import ROUTINE_DISPLAY_BASES, routine_covered_from

    twin = getattr(se, "total_shown", None)
    attempt_at = S - timedelta(days=3)
    sinces = {"none": None, "attempt": iso(attempt_at), "attempt_minus_1h": iso(attempt_at - timedelta(hours=1)),
              "s_minus_1d": iso(S - timedelta(days=1))}
    untils = {"none": None, "attempt_minus_30m": iso(attempt_at - timedelta(minutes=30)),
              "s_minus_2h": iso(S - timedelta(hours=2)), "s": iso(S)}
    out = {}
    for item in env.items:
        for since_name, since in sinces.items():
            for until_name, until in untils.items():
                for linked in (False, True):
                    for routine in (False, True):
                        link = {"linked_attempt_id": env.attempt_id if linked else None,
                                "linked_kinds": ("answer_display",) if linked else ()}
                        covered = routine_covered_from(S) if routine else None
                        if twin is None:
                            value = env.repository.total_reveal_amount(
                                item, since=since, until=until, routine_basis_prefixes=ROUTINE_DISPLAY_BASES if routine
                                else (), routine_covered_from=covered, **link)
                            values = {"bound": value} if routine else {"until": value, "bound": value}
                        else:
                            with closing(_connection_raw(env)) as connection:
                                common = {"items": [item], "since": since, **link,
                                          **({"knowledge": se.LIVE} if hasattr(se, "LIVE") else {})}
                                if routine:
                                    values = {"bound": twin(connection, **common, bound=until, routine_from=covered,
                                                            routine_by_coverage_only=True)}
                                else:
                                    values = {"until": twin(connection, **common, until=until),
                                              "bound": twin(connection, **common, bound=until)}
                        out[f"{item}|{since_name}|{until_name}|{linked}|{routine}"] = values
    return out


def _connection_raw(env: SimpleNamespace) -> sqlite3.Connection:
    from learnloop.db.connection import connect

    return connect(env.repository.sqlite_path, read_only=True)


READERS: dict[str, Callable[[SimpleNamespace], Any]] = {
    "attempts.coldness_receipt.evaluate_final_coldness": coldness_receipts,
    "substrate.intervention_outcomes.outcome_for": intervention_outcomes,
    "serve_eligibility.total_shown (base: Repository.total_reveal_amount)": sql_total,
    "learner_context.learning_context.revealed_before": tutor_context,
    "serve_eligibility.submit_exposure+decide+cold_task_holds": submit_and_serve,
    "serve_eligibility.check_once_at_attempt": check_once,
    "reveal_ledger.production_admissibility": admissibility,
    "delayed_check_exposure.topic_exposure": topic,
    "delayed_checks.revealed_items": delayed_pick,
    "practice_index.items_revealed_between": practice_index_window,
    "practice_index.retrieval.filter_context": practice_index_filter,
    "objective_inputs.check_eligible_items": objective_check_items,
    "deliverable_path.check_item": deliverable_check,
    "source_service.shown_items": source_shown,
    "source_service.serve_time_exposure": source_serve_time,
    "instructional.exposure.independent_check_eligibility": independent_check,
    "text_gaps.provenance.question_record": text_gap_provenance,
    "lesson_weight.qualifying_outcomes": lesson_weight_outcomes,
    "reader_followups.revealed_families": reader_families,
    "scheduler.deferred_cold_followups": cold_deferrals,
}
VAULTS: dict[str, Callable[[Path], SimpleNamespace]] = {"synthetic": _synthetic, "head": _head}


@pytest.fixture(scope="module")
def envs(tmp_path_factory) -> dict[str, SimpleNamespace]:
    return {name: build(tmp_path_factory.mktemp(name)) for name, build in VAULTS.items()}


@pytest.mark.parametrize("vault_name", sorted(VAULTS))
@pytest.mark.parametrize("reader", sorted(READERS))
def test_every_reader_answers_as_before(envs, vault_name, reader):
    pinned = json.loads(PINS.read_text(encoding="utf-8"))
    env = envs[vault_name]
    assert _normal(READERS[reader](env), env.aliases) == pinned[vault_name][reader]


def test_the_synthetic_ledger_holds_one_row_per_kind_and_both_sides_of_the_cutoff(envs):
    """The pins are only as strong as the ledger they were read on."""

    from learnloop.reveal_coverage import is_routine_display
    from learnloop.serve_eligibility import AUTO_PRIME_REVEAL_THRESHOLD, disclosure_identity

    rows = envs["synthetic"].repository.reveal_events()
    assert {row["source_kind"] for row in rows} == {
        "tutor_answer", "repair_display", "guided_redo", "source_review", "answer_display"}
    assert any(is_routine_display(row["source_kind"], row["basis"]) and disclosure_identity(row) is None for row in rows)
    assert any(disclosure_identity(row) is not None for row in rows)
    sums: dict[str, list[float]] = {}
    for row in rows:
        sums.setdefault(row["practice_item_id"], []).append(float(row["amount"]))
    import math

    assert math.fsum(sums[UNDER]) < AUTO_PRIME_REVEAL_THRESHOLD
    assert math.fsum(sums[AT_CUT]) == AUTO_PRIME_REVEAL_THRESHOLD == math.fsum(sums[PAIR])
    assert envs["head"].repository.reveal_events() == []


if __name__ == "__main__":
    import tempfile

    import learnloop
    import tests.helpers

    for module in (learnloop, tests.helpers):
        if not Path(module.__file__).resolve().is_relative_to(_EXPORT):
            raise SystemExit(f"refusing to capture: {module.__name__} comes from {module.__file__}, not {_EXPORT}")

    captured: dict[str, dict[str, Any]] = {}
    with tempfile.TemporaryDirectory() as scratch:
        for vault_name, build in VAULTS.items():
            env = build(Path(scratch) / vault_name)
            captured[vault_name] = {reader: _normal(call(env), env.aliases) for reader, call in READERS.items()}
    out = _EXPORT / "reveal_read_identity_pins.json"
    out.write_text(json.dumps(captured, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {out} (copy it over tests/{PINS.name} only after checking every earlier pin is unchanged)")
