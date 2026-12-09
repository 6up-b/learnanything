"""Lesson steps LS2-8 (spec_lesson_steps_background_v1 §7.2, §7.3): the census of lesson writers, static.

Every function under ``src/`` that reaches a lesson writer (``lessons.append_turn``, ``insert_lesson``, ``close_lesson``,
``insert_receipt``, ``insert_partial_receipt``; the service's ``_append`` goes through ``append_turn``) is reached only
through a function classified here: a **taker** that holds the vault's lesson lock itself (a step's exclusive hold, the
view's non-blocking one, the probe worker's waiting shared hold), or a writer whose hold a later stage adds, with that
stage named. A new path to a lesson writer from anywhere else fails until it is classified.

The walk goes up a static call graph: calls and references (a function passed as a callback counts as called by the
function that passes it) resolved through each module's imports; a nested function or class belongs to the top-level
function it is defined in. Methods called on instances are not resolved, which is why the dynamic seam (the lesson's
spend gate, a nested class) is covered by the nesting rule.

**The order over indirect callers (§7.3).** From every taker the walk goes up to the roots (handlers, workers, the CLI)
and fails if any call on the way sits lexically inside ``atomic()``, the vault mutation lock or the completion lock: no
caller holds what the lesson lock must come before. The runtime assertion (``step_lock.check_order``) covers what a
static walk cannot see.

Answer writers outside a lesson are not in it: they never take the lesson lock (no answer waits for a step), and the
evidence-door census (``tests/test_lesson_steps_ls6a_census.py``) covers them. Item writers are not in it either: a
lesson step reads the items from their files at each display instead of excluding their writers. ``EXEMPT`` lists the writers of lesson-related rows that are not lesson writers here,
each with its reason.

**Limits (review fix 8).** A static walk cannot follow dynamic dispatch: a function stored in a registry or a dict and
called through it, or a method called on an instance, adds no edge. So the static census is backed by a behavioural
one (``test_ls2_8_every_lesson_write_happens_while_the_lesson_lock_is_held``): every lesson write a step, a writing view
and the probe worker make is checked, as it happens, to be made while the lock file is held, so a taker whose hold is
a no-op fails it.
"""

from __future__ import annotations

import ast
from collections import defaultdict
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"

PRIMITIVES = frozenset(f"learnloop.db.stores.lessons.{name}" for name in (
    "append_turn", "insert_lesson", "close_lesson", "insert_receipt", "insert_partial_receipt")) | frozenset(
    # Lesson steps LS3 (§5): the lesson outbox's writers. An input is admitted, resolved and released only under the
    # lesson lock, as a lesson row is written.
    f"learnloop.db.stores.lesson_inputs.{name}" for name in ("insert", "readmit", "resolve", "release_payload")) | {
    # Lesson steps LS4 (§8.1): a lesson's paid answers (a teacher's turn, a lesson grade) are written by their
    # captures, in the transaction that finishes the call's receipt; a capture is made only for a lesson step.
    "learnloop.teacher.paid_work.turn_capture", "learnloop.teacher.checks.grade_capture"}

#: Functions that hold the lesson lock themselves (§7.2), with the mode they take it in.
TAKERS = {
    "learnloop.teacher.service.take_turn": "exclusive, bounded by the admission wait: every lesson.turn action",
    "learnloop.teacher.service.open_lesson": "exclusive, bounded by the admission wait: an opening",
    "learnloop.teacher.service.view_lesson": "exclusive, non-blocking; without it the read-only view writes nothing",
    "learnloop.followup_run.lesson_probe.run": "shared, waiting (the probe worker's report, §7.5)",
    "learnloop.followup_run.lesson_probe.refuse": "shared, waiting (the probe worker's refusal, §7.5)",
    "learnloop.teacher.intake.release": "shared, bounded by the admission wait (the learner's discard of an input, §5.4)",
    "learnloop.teacher.boundary_debts.at_boundary": (
        "shared, non-blocking (a desktop boundary's partial receipts; beside a step, a durable debt and its waiter)"),
    "learnloop.teacher.boundary_debts.wait_and_drain": "shared, waiting (a boundary debt's waiter, holding nothing else)",
}
#: LS3: the outbox handle (``intake.Intake``) a step creates under its lock (``intake.admit``, called by a taker) and
#: passes down to the sites that write the input's terminal state. Its methods are called only on that instance, which
#: the static walk cannot follow (dynamic dispatch); the behavioural census checks each outbox write against the lock.
HANDLE = {
    # ``journaled``, ``settle``, ``done`` and ``refuse`` call it on ``self``, which adds no static edge either.
    "learnloop.teacher.intake.Intake.acknowledge": "the input's terminal state, in the caller's transaction",
}
#: Lesson writers whose hold a later stage of the spec adds (the stage, and what it adds).
LATER: dict[str, tuple[str, str]] = {}
#: Writers of lesson-related rows outside the five primitives, deliberately not in this census (review fix 8), each with
#: why: they write no lesson turn, lesson or receipt, so a step's state never depends on them mid-step.
EXEMPT = {
    "learnloop.teacher.episodes.record_intervals": (
        "lesson.activity's screen intervals (lesson_activity_intervals): logging only, never evidence or a decision"),
    "learnloop.teacher.delayed_generated.screen_at_serve": (
        "a generated delayed check's screen at serve (lesson_checks / its lifecycle): an item publication, read by a "
        "running step at its next display; made under a step's exclusive lock by its admission drain, or by the worker "
        "under the shared lock it takes without waiting"),
    "learnloop.teacher.delayed_generated.at_close": (
        "the close's generated checks, written inside the close's own step (under its lock), lifecycle rows only"),
    "learnloop.scheduling.lesson_delayed.record_exposures": (
        "the worker's exposure records for ready delayed checks: lifecycle rows, LS6's census"),
    "learnloop.scheduling.lesson_delayed_serve.publish_due": (
        "a serving build's publication of due generated checks: an item write, read by a running step at its next "
        "display; every step's admission publishes the due ones first, under its exclusive lock"),
    "learnloop.teacher.delayed.commit_checks": (
        "a lesson's committed delayed checks, written by the close (in its step) and by the partial receipt (LATER)"),
}
#: Locks and transactions the lesson lock is taken before, never inside (§7.3).
INNER_LOCKS = frozenset({"atomic", "vault_mutation_lock", "attempt_completion_lock"})
#: Calls made inside an inner lock on a path to a taker that never takes the lock there, each with why.
ORDER_EXEMPT = {
    ("learnloop_sidecar.handlers.workbench._admit", "learnloop_sidecar.handlers.workbench._practice_session"): (
        "a workbench submit may start its practice session under the vault mutation lock, and the session start is a "
        "boundary; ``boundary_debts.at_boundary`` checks the order first and, inside the vault lock, records a debt "
        "and leaves the lock to its waiter's own thread (``test_lesson_steps_ls6a_debts``)"),
}


def _module_name(path: Path) -> str:
    parts = list(path.relative_to(SRC).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


class _Index:
    def __init__(self) -> None:
        self.functions: set[str] = set()
        self.modules: set[str] = set()
        # caller -> [(callee, inside an inner lock)]
        self.edges: dict[str, list[tuple[str, bool]]] = defaultdict(list)
        self.trees: dict[str, tuple[Path, ast.Module]] = {}


def _aliases(module: str, tree: ast.Module, is_package: bool) -> dict[str, str]:
    aliases: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for name in node.names:
                if name.asname:
                    aliases[name.asname] = name.name
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                package = module.split(".") if is_package else module.split(".")[:-1]
                package = package[:len(package) - (node.level - 1)]
                base = ".".join([*package, *([base] if base else [])])
            for name in node.names:
                aliases[name.asname or name.name] = f"{base}.{name.name}"
    return aliases


def _top_level(tree: ast.Module) -> list[tuple[str, ast.AST]]:
    out: list[tuple[str, ast.AST]] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.append((node.name, node))
        elif isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out.append((f"{node.name}.{item.name}", item))
    return out


def _with_names(node: ast.With) -> set[str]:
    names = set()
    for item in node.items:
        expr = item.context_expr
        if isinstance(expr, ast.Call):
            func = expr.func
            names.add(func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", ""))
    return names


def _add_edges(index: _Index, module: str, path: Path, tree: ast.Module) -> None:
    """Every call or reference each top-level function of ``module`` makes to an indexed function or a writer."""

    aliases = _aliases(module, tree, path.name == "__init__.py")
    local = {name for name, _node in _top_level(tree)}

    def resolve(expr: ast.AST) -> str | None:
        if isinstance(expr, ast.Name):
            if expr.id in local:
                return f"{module}.{expr.id}"
            return aliases.get(expr.id)
        if isinstance(expr, ast.Attribute):
            base = resolve(expr.value)
            return f"{base}.{expr.attr}" if base else None
        return None

    def visit(caller: str, node: ast.AST, inside: bool) -> None:
        if isinstance(node, ast.With):
            held = inside or bool(_with_names(node) & INNER_LOCKS)
            for item in node.items:
                visit(caller, item.context_expr, inside)
            for statement in node.body:
                visit(caller, statement, held)
            return
        if isinstance(node, (ast.Name, ast.Attribute)) and isinstance(getattr(node, "ctx", None), ast.Load):
            target = resolve(node)
            if target in index.functions or target in PRIMITIVES:
                index.edges[caller].append((target, inside))
                if isinstance(node, ast.Attribute):
                    return
        for child in ast.iter_child_nodes(node):
            visit(caller, child, inside)

    for name, function in _top_level(tree):
        for statement in function.body:
            visit(f"{module}.{name}", statement, False)


@cache
def _index() -> _Index:
    index = _Index()
    for path in sorted(SRC.rglob("*.py")):
        module = _module_name(path)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        index.modules.add(module)
        index.trees[module] = (path, tree)
        for name, _node in _top_level(tree):
            index.functions.add(f"{module}.{name}")
    for module, (path, tree) in index.trees.items():
        _add_edges(index, module, path, tree)
    return index


def _callers() -> dict[str, list[tuple[str, bool]]]:
    reverse: dict[str, list[tuple[str, bool]]] = defaultdict(list)
    for caller, callees in _index().edges.items():
        for callee, inside in callees:
            if callee != caller:
                reverse[callee].append((caller, inside))
    return reverse


def _reaching_writers() -> tuple[set[str], set[str]]:
    """(every function that reaches a lesson writer below a classified one, the unclassified roots among them)."""

    callers = _callers()
    seen: set[str] = set()
    unclassified: set[str] = set()
    frontier = [caller for primitive in PRIMITIVES for caller, _inside in callers.get(primitive, [])]
    while frontier:
        name = frontier.pop()
        if name in seen:
            continue
        seen.add(name)
        if name in TAKERS or name in LATER or name in HANDLE:
            continue
        above = [caller for caller, _inside in callers.get(name, [])]
        if not above:
            unclassified.add(name)
        frontier.extend(above)
    return seen, unclassified


def test_ls2_8_every_path_to_a_lesson_writer_passes_a_classified_holder():
    seen, unclassified = _reaching_writers()
    assert not unclassified, ("functions reach a lesson writer without the lesson lock: classify them in TAKERS (and "
                              f"take the lock) or LATER (with the stage): {sorted(unclassified)}")
    # Every classified name still exists and is still on a path to a writer (a stale row fails too).
    for name in [*TAKERS, *LATER, *HANDLE]:
        assert name in _index().functions, f"{name} no longer exists"
        assert name in seen, f"{name} no longer reaches a lesson writer"


def test_ls2_8_the_census_sees_the_writers_it_names():
    """The walk is not vacuous: the direct writers it starts from are where they are known to be."""

    callers = _callers()
    direct = {caller for primitive in PRIMITIVES for caller, _inside in callers.get(primitive, [])}
    assert {"learnloop.teacher.service._append", "learnloop.teacher.service._open_lesson",
            "learnloop.teacher.service._close", "learnloop.teacher.service.partial_receipt_in_transaction",
            "learnloop.teacher.probes.record_ready", "learnloop.teacher.probes.record_refused",
            "learnloop.teacher.probes.serve", "learnloop.teacher.probes.retire",
            "learnloop.teacher.probes.record_answer"} <= direct
    seen, _unclassified = _reaching_writers()
    # The spend gate's reservation rows (a nested class) reach the writer through the steps that install the gate.
    assert "learnloop.teacher.service._spend_gate_class" in seen
    assert "learnloop.teacher.service._lesson_spend" in seen


def test_ls2_8_the_takers_take_the_lock_around_what_writes():
    """A taker classified here really holds the lock around its writes: the service's steps run their body inside
    ``_step``, the view acquires before it recovers, and every report of the probe worker sits inside ``_shared``."""

    path, tree = _index().trees["learnloop.teacher.service"]
    source = path.read_text(encoding="utf-8")
    for taker, body in (("take_turn", "_take_turn"), ("open_lesson", "_open_lesson")):
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == taker)
        calls_inside_step = [
            call for with_node in ast.walk(function) if isinstance(with_node, ast.With) and "_step" in _with_names(with_node)
            for call in ast.walk(with_node) if isinstance(call, ast.Call) and getattr(call.func, "id", None) == body]
        assert calls_inside_step, f"{taker} must run {body} inside _step"
    view_lesson = ast.get_source_segment(source, next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                                                      and node.name == "view_lesson"))
    assert view_lesson.index("SL.acquire") < view_lesson.index("recover(")
    _path, probe_tree = _index().trees["learnloop.followup_run.lesson_probe"]
    reports = 0
    for function in ast.walk(probe_tree):
        if not isinstance(function, ast.With):
            continue
        if "_shared" in _with_names(function):
            reports += sum(1 for call in ast.walk(function) if isinstance(call, ast.Call)
                           and isinstance(call.func, ast.Attribute) and call.func.attr in ("record_ready", "record_refused"))
    total = sum(1 for call in ast.walk(probe_tree) if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                and call.func.attr in ("record_ready", "record_refused"))
    assert total and reports == total, "a probe report outside the shared lesson lock"
    # LS3: the discard holds the lock (shared) around its transaction; admission happens inside the steps' ``_step``.
    _path, intake_tree = _index().trees["learnloop.teacher.intake"]
    release = next(node for node in intake_tree.body if isinstance(node, ast.FunctionDef) and node.name == "release")
    held = [node for node in ast.walk(release) if isinstance(node, ast.With) and "hold" in _with_names(node)]
    assert held and any(isinstance(inner, ast.With) and "atomic" in _with_names(inner)
                        for inner in ast.walk(held[0])), "the discard writes outside the shared lesson lock"
    for taker in ("take_turn", "open_lesson"):
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == taker)
        admits = [call for with_node in ast.walk(function) if isinstance(with_node, ast.With)
                  and "_step" in _with_names(with_node) for call in ast.walk(with_node)
                  if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr == "admit"]
        assert admits, f"{taker} must admit its input inside _step"


def test_ls2_8_no_caller_of_a_taker_holds_a_transaction_or_an_inner_lock():
    """§7.3 over indirect callers: from each taker up to the roots, no call is made inside ``atomic()``, the vault
    mutation lock or the completion lock."""

    callers = _callers()
    offending: list[tuple[str, str]] = []
    for taker in TAKERS:
        frontier, seen = [taker], set()
        while frontier:
            name = frontier.pop()
            if name in seen:
                continue
            seen.add(name)
            for caller, inside in callers.get(name, []):
                if inside and (caller, name) not in ORDER_EXEMPT:
                    offending.append((caller, name))
                frontier.append(caller)
    assert not offending, f"a caller takes the lesson lock inside a transaction or an inner lock: {offending}"


def test_ls2_8_every_exemption_names_a_function_that_exists():
    for name, reason in EXEMPT.items():
        assert name in _index().functions, f"{name} no longer exists"
        assert reason
    assert not set(EXEMPT) & (set(TAKERS) | set(LATER) | set(HANDLE))


def test_ls2_8_every_lesson_write_happens_while_the_lesson_lock_is_held(tmp_path, monkeypatch):
    """Behavioural: each lesson writer call made by a step (opening, reply, Close), a writing view (a quick question's
    first serve) and the probe worker's report finds the lock file held (a separate open is refused)."""

    import fcntl
    import os

    from learnloop.db.stores import lessons as store
    from learnloop.teacher import step_lock as SL
    from tests.teacher_te2_probes_helpers import _Lesson, probe_turn

    states: list[tuple[str, str]] = []

    def watched(name):
        real = getattr(store, name)

        def call(connection, *args, **kwargs):
            descriptor = os.open(SL.lock_path(connection_path[0]), os.O_RDWR | os.O_CREAT, 0o644)
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                states.append((name, "held"))
            else:
                fcntl.flock(descriptor, fcntl.LOCK_UN)
                states.append((name, "free"))
            finally:
                os.close(descriptor)
            return real(connection, *args, **kwargs)

        return call

    connection_path: list = [None]
    for name in ("append_turn", "insert_lesson", "close_lesson", "insert_receipt"):
        monkeypatch.setattr(store, name, watched(name))
    connection_path[0] = tmp_path / "vault" / "state.sqlite"
    lesson = _Lesson(tmp_path, [probe_turn])  # an opening (a step)
    assert lesson.repository.sqlite_path.resolve() == connection_path[0].resolve()
    lesson.generate()  # the probe worker's report (shared)
    lesson.look()  # a writing view: the quick question's first serve
    lesson.act("close")  # a step: the close and its receipt
    assert {name for name, _state in states} >= {"append_turn", "insert_lesson", "close_lesson", "insert_receipt"}
    free = [entry for entry in states if entry[1] == "free"]
    assert not free, f"lesson writes made without the lesson lock: {free}"


def _watch_outbox(monkeypatch) -> list[tuple[str, str]]:
    """Every outbox writer, recording whether its database's lock file was held when it was called (a separate open is
    refused). The database is the one the writer's connection is on."""

    import fcntl
    import os

    from learnloop.db.stores import lesson_inputs as inputs
    from learnloop.teacher import step_lock as SL

    states: list[tuple[str, str]] = []

    def watched(name):
        real = getattr(inputs, name)

        def call(connection, *args, **kwargs):
            database = connection.execute("PRAGMA database_list").fetchone()[2]
            descriptor = os.open(SL.lock_path(database), os.O_RDWR | os.O_CREAT, 0o644)
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                states.append((name, "held"))
            else:
                fcntl.flock(descriptor, fcntl.LOCK_UN)
                states.append((name, "free"))
            finally:
                os.close(descriptor)
            return real(connection, *args, **kwargs)

        return call

    for name in ("insert", "readmit", "resolve", "release_payload"):
        monkeypatch.setattr(inputs, name, watched(name))
    return states


def test_ls2_8_every_outbox_write_of_probe_answers_teach_anyway_and_topic_commands_holds_the_lock(tmp_path,
                                                                                                monkeypatch):
    """LS3, behavioural, the rest of the action matrix: a quick question's answer, Teach it anyway on one being prepared,
    and a topic command (*Skip tN*), each under a request id, write the outbox only while the lock file is held."""

    from learnloop.db.stores import lessons as store
    from learnloop.teacher import probes as PR
    from learnloop.teacher import service as S
    from tests.deliverable_fixtures import DeliverableFake
    from tests.lesson_steps_ls3_helpers import Lesson, offer_of, outbox, proposal
    from tests.teacher_fakes import clients
    from tests.teacher_te2_probes_helpers import _Lesson, probe_turn

    served = _Lesson(tmp_path / "served", [probe_turn, {"message": "Thanks."}])
    served.generate()
    served.look()
    preparing = _Lesson(tmp_path / "preparing", [probe_turn, {"message": "Then let me teach it."}])
    offered = Lesson(tmp_path / "offered", [proposal, {"message": "Next."}],
                     resolver=DeliverableFake(unmatched=("when diagonalization fails",)))

    def probe_of(lesson):
        with lesson.repository.connection() as connection:
            return PR.probes(store.turns(connection, lesson.lesson_id))[0]

    states = _watch_outbox(monkeypatch)
    S.take_turn(served.vault(), served.repository, lesson_id=served.lesson_id, action="answer_probe",
                payload={"probe_ref": probe_of(served).ref, "answer": "(1, 0), by three"}, clients=clients(served.fake),
                clock=served.clock(), request_id="req_probe")
    S.take_turn(preparing.vault(), preparing.repository, lesson_id=preparing.lesson_id, action="teach_anyway",
                payload={"probe_ref": probe_of(preparing).ref}, clients=clients(preparing.fake),
                clock=preparing.clock(), request_id="req_teach")
    offered.step("reply", {"text": f"Skip t{offer_of(offered.repository, offered.lesson_id)['seq']}"},
                 request_id="req_skip")
    assert [outbox(lesson.repository, rid)["state"] for lesson, rid in
            ((served, "req_probe"), (preparing, "req_teach"), (offered, "req_skip"))] == ["journaled", "done",
                                                                                          "journaled"]
    assert [name for name, _state in states].count("insert") == 3 and len(states) >= 6
    free = [entry for entry in states if entry[1] == "free"]
    assert not free, f"outbox writes made without the lesson lock: {free}"


def test_ls2_8_every_outbox_write_happens_while_the_lesson_lock_is_held(tmp_path, monkeypatch):
    """LS3, behavioural, across the action matrix: each write of the lesson outbox (an opening, a reply, a prediction, a
    check answer whose grading failed and its resend under the same id, which is taken up again (``readmit``), a
    Continue, a refused and a returned input, Stop, Close resolving the lesson's other inputs, discards) finds the lock
    file held. This is what stands behind the ``HANDLE`` class, which the static walk cannot follow."""

    import fcntl
    import os

    import pytest

    from learnloop.db.stores import lesson_inputs as inputs
    from learnloop.teacher import intake as I
    from learnloop.teacher import service as S
    from learnloop.teacher import step_lock as SL
    from learnloop.vault.loader import load_vault
    from tests.teacher_fakes import TeacherFake, build_teacher_vault, clients, plan_turn

    paths, repository = build_teacher_vault(tmp_path / "vault")
    states: list[tuple[str, str]] = []

    def watched(name):
        real = getattr(inputs, name)

        def call(connection, *args, **kwargs):
            descriptor = os.open(SL.lock_path(repository.sqlite_path), os.O_RDWR | os.O_CREAT, 0o644)
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                states.append((name, "held"))
            else:
                fcntl.flock(descriptor, fcntl.LOCK_UN)
                states.append((name, "free"))
            finally:
                os.close(descriptor)
            return real(connection, *args, **kwargs)

        return call

    for name in ("insert", "readmit", "resolve", "release_payload"):
        monkeypatch.setattr(inputs, name, watched(name))
    from tests.lesson_steps_ls3_helpers import Down, prediction_turn
    from tests.teacher_fakes import check_turn

    fake = TeacherFake([plan_turn, prediction_turn(), {"message": "Noted."}, check_turn(), {"message": "Right."},
                        {"message": "Go on."}])

    def step(action, payload, rid, teacher=None, **kwargs):
        return S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action=action, payload=payload,
                           clients=clients(teacher or fake), request_id=rid, **kwargs)

    view = S.open_lesson(load_vault(paths.root), repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                         clients=clients(fake), request_id="req_open")
    lesson_id = view["lesson_id"]
    view = step("reply", {"text": "More."}, "req_reply", based_on_seq=view["revision"])
    with pytest.raises(S.LessonError):
        step("reply", {"text": "Stale."}, "req_stale", based_on_seq=1)
    view = step("answer_prediction", {"answer": "It doubles.",
                                      "prediction_ref": view["open_prediction"]["prediction_ref"]}, "req_pred")
    view = step("reply", {"text": "A check please."}, "req_ask", based_on_seq=view["revision"])
    check = {"check_ref": view["open_check"]["check_ref"], "answer": "det(A - tI) = 0"}
    with pytest.raises(S.LessonError):
        step("answer_check", check, "req_check", teacher=Down(grading=True))
    step("answer_check", check, "req_check")  # the same id again: taken up again (readmit) under the lock
    step("resume", {}, "req_resume")
    with pytest.raises(S.LessonError):
        step("answer_check", {**check, "answer": "again"}, "req_late")
    step("stop", {}, "req_stop")
    step("close", {}, "req_close")
    I.release(repository, "req_stale")
    I.release(repository, "req_late")
    assert {name for name, _state in states} == {"insert", "readmit", "resolve", "release_payload"}
    free = [entry for entry in states if entry[1] == "free"]
    assert not free, f"outbox writes made without the lesson lock: {free}"


def test_ls2_8_every_capture_of_a_lesson_paid_answer_happens_while_the_lesson_lock_is_held(tmp_path, monkeypatch):
    """LS4, behavioural: each capture a lesson step commits (the opening's and a reply's teacher turns, a check's grade
    and the teacher's turn after it) finds the lock file held. The captures are made through instances (dynamic
    dispatch), which is why the static walk names their constructors (``PRIMITIVES``) and this test watches them."""

    import fcntl
    import os

    from learnloop.db.stores import model_calls as MC
    from learnloop.teacher import step_lock as SL
    from tests.lesson_steps_ls4_helpers import Observed
    from tests.teacher_fakes import check_turn, plan_turn

    states: list[tuple[str, str]] = []
    real = MC.PaidCapture.commit

    def commit(self, receipt):
        descriptor = os.open(SL.lock_path(self.sqlite_path), os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            states.append((self.row[1], "held"))
        else:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
            states.append((self.row[1], "free"))
        finally:
            os.close(descriptor)
        return real(self, receipt)

    monkeypatch.setattr(MC.PaidCapture, "commit", commit)
    lesson = Observed(tmp_path, [plan_turn, check_turn(), {"message": "Right."}])
    lesson.step("reply", {"text": "A check, please."})
    lesson.step("answer_check", lesson.check_answer())
    assert [purpose for purpose, _state in states] == ["lesson_teacher_turn", "lesson_teacher_turn",
                                                       "paid_grading_result", "lesson_teacher_turn"]
    free = [entry for entry in states if entry[1] == "free"]
    assert not free, f"captures made without the lesson lock: {free}"
