"""A lesson step's own item inventory: read from the item files when the step is admitted, refreshed at each display
and accounting boundary, never taken from the host's map nor written back into it.

Each test is named after the invariant it proves:

* 1 (subprocess): an item another process writes while the teacher's request is out is in the accepted turn's guards
  and reveal rows.
* 2 (subprocess; in process for A→B→A): an item written before the step and not adopted by the host is guarded; a host
  map holding another revision than the file does not leak into the step.
* 3 (subprocess and in process): an item edited before or during the step is guarded by its new revision; its old key
  stays guarded only through a recorded snapshot (that half pins what the key book already did).
* 4 (subprocess; in process for redisplay): a writing view's first serve of a probe accounts another process's item; a
  served probe is shown again, and in the feed, with the question its first serve displayed.
* 5: no item write depends on the lesson lock (a regression pin of an absent gate).
* 6 (static and behavioural): every guard and reveal reader reads a boundary's view; at each teacher answer the guards
  and the reveal rows read one view, refreshed after the answer returned.
* 7: admission completeness and refusal; a stable invalid file settles; a change during the step keeps the previous
  revision; LearnLoop's item writes replace the file whole.
* 8: exactness and the inventory model (digests, duplicate ids, retained revisions, the host's map untouched).
* 9: no wholesale reload inside a step; a topic's creation reconciles no item state.

Fakes only; no model call, no network.
"""

from __future__ import annotations

import ast
import hashlib
import itertools
import os
from pathlib import Path

import pytest

from learnloop.teacher import inventory as IV
from learnloop.teacher import service as S
from learnloop.teacher import step_lock as SL
from learnloop.vault.loader import load_vault
from tests.lesson_steps_ls2_helpers import dump, start_child, wait_for_file
from tests.lesson_steps_ls5_helpers import item, reveals, rows, teacher_validations, write_item_in_child
from tests.teacher_fakes import ITEMS, TeacherFake, build_teacher_vault, clients, plan_turn

NEW_KEY = "okapi lemur: seven"
NEW = item("pi_eig_new", NEW_KEY)
#: Overlaps the new item's answer (two of its words) without reproducing it, so the turn is accepted and accounted.
OVERLAP = "Picture an okapi walking seven steps."
STATES_KEY = f"The answer is {NEW_KEY}."


def _lesson(tmp_path):
    paths, repository = build_teacher_vault(tmp_path / "vault")
    fake = TeacherFake([plan_turn])
    view = S.open_lesson(load_vault(paths.root), repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                         clients=clients(fake))
    return paths, repository, fake, view


def _reply(paths, repository, fake, lesson_id, *, vault=None, **kwargs):
    return S.take_turn(vault if vault is not None else load_vault(paths.root), repository, lesson_id=lesson_id,
                       action="reply", payload={"text": "Go on."}, clients=clients(fake), **kwargs)


def _item_path(paths, item_id):
    return paths.practice_item_path("linear-algebra", item_id)


# -- a write during the teacher's request ------------------------------------------------------------------------------


@pytest.mark.slow
def test_ls5_1_an_item_written_by_another_process_during_the_teachers_request_is_guarded_and_accounted(tmp_path):
    paths, repository, fake, view = _lesson(tmp_path)
    lesson_id = view["lesson_id"]
    host = load_vault(paths.root)  # the host's snapshot, taken before the write

    def write_then_state_the_key(_context):
        write_item_in_child(paths.root, NEW)  # another process, while this request is out
        return {"message": STATES_KEY}

    fake.turns = [write_then_state_the_key, {"message": OVERLAP}]
    _reply(paths, repository, fake, lesson_id, vault=host)
    assert teacher_validations(repository, lesson_id)[-2:] == ["withheld", "ok"]
    assert ("tutor_answer",) in [(kind,) for kind, _amount in reveals(repository, "pi_eig_new", lesson_id)]


# -- writes before the step; the host's map ----------------------------------------------------------------------------


@pytest.mark.slow
def test_ls5_2_an_item_written_before_the_step_and_not_adopted_by_the_host_is_guarded(tmp_path):
    paths, repository, fake, view = _lesson(tmp_path)
    lesson_id = view["lesson_id"]
    host = load_vault(paths.root)
    write_item_in_child(paths.root, NEW)
    assert "pi_eig_new" not in host.practice_items
    fake.turns = [{"message": STATES_KEY}, {"message": OVERLAP}]
    _reply(paths, repository, fake, lesson_id, vault=host)
    assert teacher_validations(repository, lesson_id)[-2:] == ["withheld", "ok"]
    assert reveals(repository, "pi_eig_new", lesson_id)
    assert "pi_eig_new" not in host.practice_items, "the step changed the host's map"


def test_ls5_2_a_host_map_holding_another_revision_than_the_file_does_not_leak_into_the_step(tmp_path):
    """A→B→A: the host replaced its item with revision B while the file went back to A. The step reads A."""

    paths, repository, fake, view = _lesson(tmp_path)
    lesson_id = view["lesson_id"]
    from learnloop.vault.writer import upsert_practice_item

    upsert_practice_item(paths.root, NEW)  # revision A on disk
    host = load_vault(paths.root)
    host.practice_items["pi_eig_new"] = host.practice_items["pi_eig_new"].model_copy(
        update={"expected_answer": "gharial tenrec: nine"})  # the host's revision B
    fake.turns = [{"message": STATES_KEY}, {"message": "Fine, a gharial tenrec: nine it is."}]
    _reply(paths, repository, fake, lesson_id, vault=host)
    # A's key is guarded (the file's revision); B's key, in the host's map only, is not the step's.
    assert teacher_validations(repository, lesson_id)[-2:] == ["withheld", "ok"]


# -- edits -------------------------------------------------------------------------------------------------------------


OLD_KEY = ITEMS["pi_eig_2"][2]
EDITED_KEY = "dugong heron: vector (1, 1)"


def _edited():
    return item("pi_eig_2", EDITED_KEY, prompt=ITEMS["pi_eig_2"][1])


@pytest.mark.slow
@pytest.mark.parametrize("when", ["before", "during"])
def test_ls5_3_an_item_edited_by_another_process_is_guarded_by_its_new_revision(tmp_path, when):
    paths, repository, fake, view = _lesson(tmp_path)
    lesson_id = view["lesson_id"]
    host = load_vault(paths.root)

    def maybe_edit(_context):
        if when == "during":
            write_item_in_child(paths.root, _edited())
        return {"message": f"The answer is {EDITED_KEY}."}

    if when == "before":
        write_item_in_child(paths.root, _edited())
    fake.turns = [maybe_edit, {"message": "Next idea."}]
    _reply(paths, repository, fake, lesson_id, vault=host)
    assert teacher_validations(repository, lesson_id)[-2:] == ["withheld", "ok"]


@pytest.mark.parametrize("recorded", [True, False])
def test_ls5_3_an_edited_items_old_key_stays_guarded_only_through_a_recorded_snapshot(tmp_path, recorded):
    import json

    paths, repository, fake, view = _lesson(tmp_path)
    lesson_id = view["lesson_id"]
    if recorded:
        with repository.connection() as connection:
            connection.execute(
                "INSERT INTO practice_item_snapshots(content_hash, practice_item_id, item_json, created_at) "
                "VALUES (?, ?, ?, ?)", ("hash_old_eig_2", "pi_eig_2",
                                         json.dumps({"learning_object_id": "lo_eigen", "expected_answer": OLD_KEY}),
                                         "2026-11-01T09:00:00Z"))
            connection.commit()
    from learnloop.vault.writer import upsert_practice_item

    upsert_practice_item(paths.root, _edited())
    fake.turns = [{"message": f"Recall: {OLD_KEY}."}, {"message": "Next idea."}]
    _reply(paths, repository, fake, lesson_id)
    first = teacher_validations(repository, lesson_id)[-2 if recorded else -1]
    assert first == ("withheld" if recorded else "ok")


# -- a writing view's serve; redisplay ---------------------------------------------------------------------------------


def _probe_lesson(tmp_path, prompt):
    from tests.teacher_te2_probes_helpers import ProbeAuthor, _Lesson, probe_turn

    lesson = _Lesson(tmp_path, [probe_turn, {"message": "Thanks."}])
    lesson.author = ProbeAuthor(prompt=prompt)
    lesson.generate()
    return lesson


@pytest.mark.slow
def test_ls5_4_a_writing_views_first_serve_accounts_another_processs_item_written_before_it(tmp_path):
    lesson = _probe_lesson(tmp_path, "Which okapi grazes beside seven lemurs?")
    host = lesson.vault()
    write_item_in_child(lesson.paths.root, NEW)
    view = S.view_lesson(host, lesson.repository, lesson.lesson_id, clock=lesson.clock())
    assert view["probe"] is not None and "okapi" in view["probe"]["question"]
    assert reveals(lesson.repository, "pi_eig_new", lesson.lesson_id)


def test_ls5_4_a_served_probe_is_shown_again_and_in_the_feed_with_the_question_its_first_serve_displayed(tmp_path):
    lesson = _probe_lesson(tmp_path, "Name a vector the map only stretches.")
    first = lesson.look()["probe"]
    assert first is not None
    from learnloop.vault.yaml_io import read_yaml, write_yaml_atomic

    from tests.teacher_te2_probes_helpers import _probe

    path = next(Path(lesson.paths.root).glob(f"subjects/*/practice-items/{_probe(lesson).item_id}.yaml"))
    data = read_yaml(path)
    data["prompt"] = f"{data['prompt']} Hint: the answer is {NEW_KEY}."
    write_yaml_atomic(path, data)
    again = lesson.look()["probe"]
    assert again["question"] == first["question"], "a served probe was shown with its item's edited prompt"
    closed = lesson.act("close")
    questions = [entry["question"] for entry in closed["feed"] if entry.get("kind") == "probe_question"]
    assert questions == [first["question"]]


# -- no lesson lock for item writes ------------------------------------------------------------------------------------


def test_ls5_5_an_item_write_does_not_depend_on_the_lesson_lock(tmp_path, monkeypatch):
    """A regression pin: no gate on item writers exists. With another process holding the lesson lock exclusively,
    LearnLoop's item writer completes without asking for the lock."""

    from learnloop.vault.writer import upsert_practice_item

    paths, repository = build_teacher_vault(tmp_path / "vault")
    marker = tmp_path / "held"
    holder = start_child("hold", db=str(repository.sqlite_path), marker=str(marker), lesson_id="les_other",
                         release=str(tmp_path / "release"))
    asked: list[str] = []
    real = SL.acquire
    monkeypatch.setattr(SL, "acquire", lambda *args, **kwargs: asked.append(kwargs.get("kind")) or real(*args, **kwargs))
    try:
        wait_for_file(marker, holder)
        upsert_practice_item(paths.root, NEW)
        assert SL.running_step(repository.sqlite_path) is not None, "the holder let go before the write finished"
    finally:
        (tmp_path / "release").touch()
        holder.communicate(timeout=60)
    assert "pi_eig_new" in load_vault(paths.root).practice_items
    assert asked == []


# -- boundaries --------------------------------------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
#: What reads an item map for a guard or for accounting.
READERS = frozenset({"key_sets", "lesson_keys", "_record_reveals", "record_lesson_display", "shown_vault_items"})
#: Functions that read their items at their own boundary (a refresh of the step's inventory, or an item-only read).
REFRESHING = {
    "service._call_teacher": "after the teacher's answer returns, before its guards and its accepted turn",
    "service._answer_check": "after the grader returns: the feedback's screening, its accounting, the reference",
    "service._forecast": "the allocation's exclusions and candidates",
    "service._visual": "after the figure is built, before its guards and its accounting",
    "service._close": "the close's shown items, candidates and receipt",
    "service.write_partial_receipt": "a partial receipt's shown items and candidates",
}
#: Functions that read the view their callers read at a boundary, with those callers.
VIEWED = {
    "service._record_reveals": {"service._call_teacher", "service._visual", "service._display_account"},
    "guards.lesson_keys": {"service._visual"},
    "service._lesson_shown": {"service._forecast", "service._answer_check"},
    # The generated-check screen at serve: its callers (the worker's screen job, a step's admission drain) read the
    # items before its write transaction and hand them in.
    "displays.screen_exposure": {"followup_run.lesson_delayed._screen_at_serve", "delayed_generated.screen_due_now"},
    # A partial receipt's writes inside a transaction: its writer, and a boundary debt's drain, each read the items at
    # their own boundary (``inventory.at_boundary``) before the transaction and hand them in.
    "service.partial_receipt_in_transaction": {"service.write_partial_receipt", "boundary_debts.drain"},
    # The accounting of a feedback or a served question: each caller hands it the view of its own boundary.
    "service._display_account": {"service._answer_check", "service._answer_probe", "service.view",
                                 "service._view_te2"},
}


def _teacher_functions():
    for path in sorted((ROOT / "src" / "learnloop" / "teacher").glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.FunctionDef):
                yield f"{path.stem}.{node.name}", node


def _calls(node):
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call):
            func = sub.func
            yield sub, func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None), func


def _parents(node):
    parents = {}
    for parent in ast.walk(node):
        for child in ast.iter_child_nodes(parent):
            parents[child] = parent
    return parents


def _dominates(function, parents, refresh, read):
    """Whether ``refresh`` runs, unconditionally within its block, before ``read`` in every path reaching ``read``: its
    statement precedes, in the same statement list, the statement of that list that contains ``read``, and no condition
    inside its own statement guards it."""

    statement = refresh
    while not isinstance(parents.get(statement), (ast.FunctionDef, ast.If, ast.For, ast.While, ast.With, ast.Try)) \
            or not isinstance(statement, ast.stmt):
        node = parents.get(statement)
        if isinstance(node, (ast.IfExp, ast.BoolOp)):
            return False
        if node is None:
            return False
        statement = node
    block_owner = parents[statement]
    for block in [getattr(block_owner, name, None) for name in ("body", "orelse", "finalbody", "handlers")]:
        if not block or statement not in block:
            continue
        index = block.index(statement)
        node = read
        while node is not None and node not in block:
            node = parents.get(node)
        return node is not None and block.index(node) > index
    return False


def _calls_named(node, names):
    return [call for call, called, _func in _calls(node) if called in names]


def test_ls5_6_every_guard_and_reveal_reader_reads_a_boundarys_view():
    functions = dict(_teacher_functions())
    readers = {name for name, node in functions.items()
               if any(called in READERS for _call, called, _func in _calls(node))}
    unclassified = readers - set(REFRESHING) - set(VIEWED)
    assert not unclassified, f"guard or reveal readers with no boundary of their own or named: {sorted(unclassified)}"
    for name in REFRESHING:
        node = functions[name]
        parents = _parents(node)
        refreshes = _calls_named(node, {"at_boundary"})
        for read in _calls_named(node, READERS | {"_lesson_shown"}):
            assert any(_dominates(node, parents, refresh, read) for refresh in refreshes), (
                f"{name} reads items at line {read.lineno} without an unconditional boundary read before it")
    for name, callers in VIEWED.items():
        actual = {caller for caller, node in functions.items()
                  if any(called == name.split(".")[1] for _call, called, _func in _calls(node))}
        assert actual <= callers | set(VIEWED), f"{name} is read from {sorted(actual - callers)} without a boundary"
    # A displayed grader feedback is its own boundary: a refresh after the grader returns, and that view (not the one
    # the answer was graded on) is what its accounting reads.
    for name in ("service._answer_check", "probes.record_answer"):
        node = functions[name]
        graded = max(call.lineno for call in _calls_named(node, {"grade_answer"}))
        after = [call for call in _calls_named(node, {"at_boundary"}) if call.lineno > graded]
        assert after, f"{name} accounts its feedback on a view read before the grader returned"
        accounted = [keyword for call in _calls_named(node, {"account"}) for keyword in call.keywords
                     if keyword.arg == "vault_now"]
        assert accounted and all(isinstance(keyword.value, ast.Name) for keyword in accounted)
        views = {target.id for statement in ast.walk(node) if isinstance(statement, ast.Assign)
                 and isinstance(statement.value, ast.Call) and statement.value in after
                 for target in statement.targets if isinstance(target, ast.Name)}
        assert {keyword.value.id for keyword in accounted} <= views, f"{name}'s feedback accounting reads another view"


def test_ls5_6_each_teacher_answers_guards_and_reveal_rows_read_one_view_refreshed_after_it_returned(tmp_path,
                                                                                                   monkeypatch):
    from learnloop.teacher import delayed as D
    from learnloop.teacher import guards as G

    paths, repository, fake, view = _lesson(tmp_path)
    events: list[tuple[str, int]] = []
    real_refresh = IV.Inventory.refresh

    def refresh(self):
        real_refresh(self)
        self.generation = getattr(self, "generation", 0) + 1
        events.append(("refresh", self.generation))

    def generation(vault):
        return getattr(getattr(vault, "inventory", None), "generation", 0)

    # The accepted turn's reveal rows read the items through ``shown_vault_items`` on the same view they account.
    real_keys, real_shown = G.key_sets, D.shown_vault_items
    monkeypatch.setattr(IV.Inventory, "refresh", refresh)
    monkeypatch.setattr(G, "key_sets", lambda vault, *a, **k: events.append(("guard", generation(vault)))
                        or real_keys(vault, *a, **k))
    monkeypatch.setattr(D, "shown_vault_items", lambda vault, *a, **k: events.append(("reveal", generation(vault)))
                        or real_shown(vault, *a, **k))
    real_complete = fake.complete

    def complete(request):
        answer = real_complete(request)
        if request.purpose == "teacher_turn":
            events.append(("answer", 0))
        return answer

    monkeypatch.setattr(fake, "complete", complete)
    fake.turns = [{"message": OVERLAP}]
    _reply(paths, repository, fake, view["lesson_id"])
    answered = [index for index, event in enumerate(events) if event[0] == "answer"]
    assert answered
    for index in answered:
        after = events[index + 1:]
        guard = next(event for event in after if event[0] == "guard")
        reveal = next(event for event in after if event[0] == "reveal")
        refreshed = [event for event in after[:after.index(guard)] if event[0] == "refresh"]
        assert refreshed and guard[1] == reveal[1] == refreshed[-1][1], events


# -- admission and settling --------------------------------------------------------------------------------------------


def _churning(monkeypatch, name, *, after=None):
    """Item file ``name`` reads as different, unparsable bytes every time (a save that never settles); ``after`` (a
    one-element list) turns it on only once it holds True."""

    real = IV.Inventory._bytes
    counter = itertools.count()

    def read(path):
        if path.name == name and (after is None or after[0]):
            data = f"id: [{next(counter)}".encode()
            return data, hashlib.sha256(data).digest()
        return real(path)

    monkeypatch.setattr(IV.Inventory, "_bytes", staticmethod(read))


def test_ls5_7_an_item_file_that_keeps_changing_refuses_the_admission_with_nothing_written(tmp_path, monkeypatch):
    paths, repository, fake, view = _lesson(tmp_path)
    monkeypatch.setattr(SL, "ADMISSION_WAIT_S", 0.3)
    _churning(monkeypatch, "pi_eig_3.yaml")
    before, prompts = dump(repository), len(fake.prompts)
    with pytest.raises(S.LessonError) as refused:
        _reply(paths, repository, fake, view["lesson_id"], request_id="req_unsettled", based_on_seq=view["revision"])
    assert refused.value.code == IV.UNSETTLED_CODE
    assert refused.value.details["files"] == ["subjects/linear-algebra/practice-items/pi_eig_3.yaml"]
    assert refused.value.details["retry"] == "repeat" and refused.value.details["input"] is None
    assert dump(repository) == before and len(fake.prompts) == prompts


def test_ls5_7_a_stable_invalid_file_settles_and_the_step_goes_on(tmp_path):
    paths, repository, fake, view = _lesson(tmp_path)
    broken = _item_path(paths, "pi_broken")
    broken.write_text("id: [never closed", encoding="utf-8")
    fake.turns = [{"message": OVERLAP}]
    _reply(paths, repository, fake, view["lesson_id"])
    assert teacher_validations(repository, view["lesson_id"])[-1] == "ok"


def test_ls5_7_a_file_changing_during_the_step_keeps_its_previous_revision_guarded(tmp_path, monkeypatch):
    paths, repository, fake, view = _lesson(tmp_path)
    on = [False]
    _churning(monkeypatch, "pi_eig_1.yaml", after=on)

    def start_churning_then_state_its_key(_context):
        on[0] = True
        return {"message": f"The answer is {ITEMS['pi_eig_1'][2]}."}

    fake.turns = [start_churning_then_state_its_key, {"message": "Next idea."}]
    _reply(paths, repository, fake, view["lesson_id"])
    assert teacher_validations(repository, view["lesson_id"])[-2:] == ["withheld", "ok"]


def test_ls5_7_a_file_changing_at_a_refresh_stays_current_in_its_previous_revision(tmp_path, monkeypatch):
    """Genuine read uncertainty keeps the revision a host may be serving as a candidate, not merely as a retained one."""

    paths, _repository = build_teacher_vault(tmp_path / "vault")
    on = [False]
    _churning(monkeypatch, "pi_eig_1.yaml", after=on)
    vault, inventory = _inventory(paths)
    on[0] = True
    inventory.refresh()
    assert vault.practice_items["pi_eig_1"].expected_answer == ITEMS["pi_eig_1"][2]
    assert "pi_eig_1" not in {item_.id for item_ in IV.retained_items(vault)}


def test_ls5_7_learnloops_item_writes_replace_the_file_whole(tmp_path, monkeypatch):
    from learnloop.vault.writer import upsert_practice_item

    paths, _repository = build_teacher_vault(tmp_path / "vault")
    replaced: list[str] = []
    real = os.replace
    monkeypatch.setattr(os, "replace", lambda source, target: replaced.append(Path(target).name) or real(source, target))
    upsert_practice_item(paths.root, NEW)
    upsert_practice_item(paths.root, {**NEW, "expected_answer": "okapi lemur: eight"})
    assert replaced.count("pi_eig_new.yaml") == 2


# -- exactness and the inventory model ---------------------------------------------------------------------------------


def _inventory(paths):
    vault = IV.admit(load_vault(paths.root), wait_s=0.5)
    return vault, vault.inventory


def test_ls5_8_a_same_size_rewrite_with_its_mtime_restored_is_seen(tmp_path):
    paths, _repository = build_teacher_vault(tmp_path / "vault")
    vault, inventory = _inventory(paths)
    path = _item_path(paths, "pi_det_1")
    text = path.read_text(encoding="utf-8")
    stat = path.stat()
    old = ITEMS["pi_det_1"][2]
    new = old.replace("capybara", "cabybara")
    assert len(new) == len(old)
    path.write_text(text.replace(old, new), encoding="utf-8")
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    inventory.refresh()
    assert vault.practice_items["pi_det_1"].expected_answer == new


def test_ls5_8_a_settling_reread_records_its_own_digest_with_its_own_item(tmp_path, monkeypatch):
    paths, _repository = build_teacher_vault(tmp_path / "vault")
    path = _item_path(paths, "pi_det_2")
    final = path.read_bytes()
    reads = iter([b"id: [half"])
    real = IV.Inventory._bytes

    def read(target):
        if target == path:
            data = next(reads, final)
            return data, hashlib.sha256(data).digest()
        return real(target)

    monkeypatch.setattr(IV.Inventory, "_bytes", staticmethod(read))
    vault, inventory = _inventory(paths)
    entry = inventory._entries[path]
    assert entry.digest == hashlib.sha256(final).digest() and entry.item is not None
    assert vault.practice_items["pi_det_2"].expected_answer == ITEMS["pi_det_2"][2]


def test_ls5_8_a_duplicate_id_resolves_as_the_loader_resolves_it(tmp_path):
    from learnloop.vault.yaml_io import write_yaml

    paths, _repository = build_teacher_vault(tmp_path / "vault")
    write_yaml(_item_path(paths, "zz_duplicate"), {**item("pi_eig_1", "duplicate answer"), "id": "pi_eig_1"})
    vault, _inventory_ = _inventory(paths)
    assert vault.practice_items["pi_eig_1"] == load_vault(paths.root).practice_items["pi_eig_1"]


def test_ls5_8_deleted_replaced_and_invalidated_items_are_retained_never_candidates_and_recover(tmp_path):
    from learnloop.teacher import guards as G
    from learnloop.vault.yaml_io import read_yaml, write_yaml

    paths, repository = build_teacher_vault(tmp_path / "vault")
    vault, inventory = _inventory(paths)
    _item_path(paths, "pi_eig_2").unlink()
    replaced = read_yaml(_item_path(paths, "pi_eig_3"))
    write_yaml(_item_path(paths, "pi_eig_3"), {**replaced, "id": "pi_eig_9"})
    saved = _item_path(paths, "pi_det_1").read_text(encoding="utf-8")
    _item_path(paths, "pi_det_1").write_text("id: [broken", encoding="utf-8")
    inventory.refresh()
    assert {"pi_eig_2", "pi_eig_3", "pi_det_1"}.isdisjoint(vault.practice_items)
    assert "pi_eig_9" in vault.practice_items
    assert {item_.id for item_ in IV.retained_items(vault)} == {"pi_eig_2", "pi_eig_3", "pi_det_1"}
    keys, every, _unreadable = G.key_sets(vault, repository, ["lo_eigen", "lo_det"], [])
    for item_id in ("pi_eig_2", "pi_det_1"):
        assert ITEMS[item_id][2] in keys and ITEMS[item_id][2] in every
    _item_path(paths, "pi_det_1").write_text(saved, encoding="utf-8")
    inventory.refresh()
    assert "pi_det_1" in vault.practice_items
    assert "pi_det_1" not in {item_.id for item_ in IV.retained_items(vault)}


def test_ls5_8_a_refresh_changes_neither_the_hosts_map_nor_item_state(tmp_path):
    paths, repository = build_teacher_vault(tmp_path / "vault")
    host = load_vault(paths.root)
    host_items, host_ids = host.practice_items, sorted(host.practice_items)
    state_before = rows(repository, "SELECT * FROM practice_item_state ORDER BY practice_item_id")
    vault = IV.admit(host, wait_s=0.5)
    from learnloop.vault.writer import upsert_practice_item

    upsert_practice_item(paths.root, NEW)
    IV.at_boundary(vault)
    assert "pi_eig_new" in vault.practice_items
    assert host.practice_items is host_items and sorted(host.practice_items) == host_ids
    assert rows(repository, "SELECT * FROM practice_item_state ORDER BY practice_item_id") == state_before


# -- no wholesale reload -----------------------------------------------------------------------------------------------


def test_ls5_9_a_step_that_completes_a_topic_mints_a_check_and_closes_never_reloads_the_vault(tmp_path, monkeypatch):
    from learnloop.goals import goal_lo as GL
    from learnloop.vault.loader import vault_loads_forbidden
    from tests.deliverable_fixtures import DeliverableFake
    from tests.lesson_steps_ls3_helpers import offer_of, proposal
    from tests.teacher_fakes import check_turn

    paths, repository = build_teacher_vault(tmp_path / "vault")
    fake = TeacherFake([plan_turn, proposal, check_turn(), {"message": "Right."}, {"message": "Good."}])
    used = clients(fake)
    resolver = DeliverableFake(unmatched=("when diagonalization fails",))
    used.resolver = lambda: resolver
    real_create = GL.create_goal_lo

    def create(*args, **kwargs):
        # A topic's creation is a writer: its own reads under the vault mutation lock are not the step's inventory.
        with vault_loads_forbidden(None):
            return real_create(*args, **kwargs)

    monkeypatch.setattr(GL, "create_goal_lo", create)
    host = load_vault(paths.root)
    with vault_loads_forbidden("inside a lesson step"):
        view = S.open_lesson(host, repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                             clients=used)
        lesson_id = view["lesson_id"]
        S.take_turn(host, repository, lesson_id=lesson_id, action="reply", payload={"text": "More."}, clients=used)
        offer = offer_of(repository, lesson_id)
        S.take_turn(host, repository, lesson_id=lesson_id, action="reply", payload={"text": f"Add t{offer['seq']}"},
                    clients=used)
        view = S.take_turn(host, repository, lesson_id=lesson_id, action="reply", payload={"text": "A check."},
                           clients=used)
        assert view["open_check"] is not None
        S.take_turn(host, repository, lesson_id=lesson_id, action="answer_check",
                    payload={"check_ref": view["open_check"]["check_ref"], "answer": "det(A - tI) = 0"}, clients=used)
        closed = S.take_turn(host, repository, lesson_id=lesson_id, action="close", payload={}, clients=used)
    assert closed["closed"]
    assert any(turn == ("topic_accepted",) for turn in rows(repository, "SELECT action FROM lesson_turns"))


def test_ls5_8_a_retained_revision_is_accounted_by_a_later_display(tmp_path):
    paths, repository, _fake, view = _lesson(tmp_path)
    lesson_id = view["lesson_id"]
    vault = IV.admit(load_vault(paths.root), wait_s=0.5)
    _item_path(paths, "pi_eig_2").unlink()
    IV.at_boundary(vault)
    assert "pi_eig_2" in {item_.id for item_ in IV.retained_items(vault)}
    state = S.load_state(repository, lesson_id)
    with repository.atomic():
        S._record_reveals(vault, repository, state, "Picture a pangolin walking.", clock=None)
    assert reveals(repository, "pi_eig_2", lesson_id)


def test_ls5_9_a_topics_creation_reconciles_no_item_state(tmp_path):
    """A topic's creation writes no item, so its state sync leaves every item's state alone: here an item whose file is
    caught unreadable keeps its active state."""

    from learnloop.goals import goal_lo as GL

    paths, repository = build_teacher_vault(tmp_path / "vault")
    from learnloop.substrate.state_sync import sync_vault_state

    sync_vault_state(load_vault(paths.root), repository)
    active = rows(repository, "SELECT active FROM practice_item_state WHERE practice_item_id = 'pi_det_2'")
    assert active == [(1,)]
    _item_path(paths, "pi_det_2").write_text("id: [mid-save", encoding="utf-8")
    GL.create_goal_lo(paths.root, repository, GL.GoalLoRequest(
        goal_id="les_topic", phrase="when diagonalization fails", title="Defective matrices",
        statement="Recognize a missing eigenvector.", subject_id="linear-algebra", mechanism=GL.TEACHER_MECHANISM))
    assert rows(repository, "SELECT active FROM practice_item_state WHERE practice_item_id = 'pi_det_2'") == active


# -- feedback, receipts, folders, retries, bounds, modes, views --------------------------------------------------------


def _grader_writes(monkeypatch, write, feedback):
    """The grader, faked: ``write()`` runs while its request is out, and its feedback is ``feedback``."""

    real = TeacherFake.run_blind_grading_proposal

    def grading(self, context):
        write()
        return real(self, context).model_copy(update={"feedback_md": feedback})

    monkeypatch.setattr(TeacherFake, "run_blind_grading_proposal", grading)


@pytest.mark.slow
def test_ls5_1_an_item_published_while_the_check_grader_waits_is_accounted_by_the_feedback_stating_its_answer(
        tmp_path, monkeypatch):
    from tests.teacher_fakes import check_turn

    paths, repository, fake, view = _lesson(tmp_path)
    lesson_id = view["lesson_id"]
    fake.turns = [check_turn()]
    view = _reply(paths, repository, fake, lesson_id)
    _grader_writes(monkeypatch, lambda: write_item_in_child(paths.root, NEW), f"Right. Compare: {NEW_KEY}")
    fake.turns = [{"message": "Good."}]
    S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="answer_check",
                payload={"check_ref": view["open_check"]["check_ref"], "answer": "det(A - tI) = 0"},
                clients=clients(fake))
    assert reveals(repository, "pi_eig_new", lesson_id)


@pytest.mark.slow
def test_ls5_1_an_item_published_while_the_probe_grader_waits_is_accounted_by_the_feedback_stating_its_answer(
        tmp_path, monkeypatch):
    from tests.teacher_te2_probes_helpers import _probe

    lesson = _probe_lesson(tmp_path, "Name a vector the map only stretches.")
    lesson.look()
    probe = _probe(lesson)
    _grader_writes(monkeypatch, lambda: write_item_in_child(lesson.paths.root, NEW), f"Close. Recall: {NEW_KEY}")
    lesson.act("answer_probe", {"probe_ref": probe.ref, "answer": "(1, 0), by three"}, turns=[{"message": "Thanks."}])
    assert reveals(lesson.repository, "pi_eig_new", lesson.lesson_id)


def test_ls5_7_an_answer_is_graded_and_applied_against_the_item_as_it_was_when_grading_began(tmp_path, monkeypatch):
    """The feedback's boundary refreshes the step's view after the grader returns; the attempt is still applied against
    the check item as graded, not an edit made while the grader waited."""

    from learnloop.attempts import attempts as A
    from learnloop.vault.writer import upsert_practice_item
    from tests.teacher_fakes import check_turn

    paths, repository, fake, view = _lesson(tmp_path)
    lesson_id = view["lesson_id"]
    fake.turns = [check_turn()]
    view = _reply(paths, repository, fake, lesson_id)
    item_id = S.load_state(repository, lesson_id).open_check["item_id"]
    original = load_vault(paths.root).practice_items[item_id]

    def edit():
        upsert_practice_item(paths.root, {**original.model_dump(mode="json"), "expected_answer": "edited meanwhile"})

    _grader_writes(monkeypatch, edit, "Right.")
    applied: list[str] = []
    real_apply = A.apply_attempt

    def apply(vault, repository_, prepared, **kwargs):
        applied.append(str(vault.practice_items[prepared.draft.practice_item_id].expected_answer))
        return real_apply(vault, repository_, prepared, **kwargs)

    monkeypatch.setattr(A, "apply_attempt", apply)
    fake.turns = [{"message": "Good."}]
    S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="answer_check",
                payload={"check_ref": view["open_check"]["check_ref"], "answer": "det(A - tI) = 0"},
                clients=clients(fake))
    assert applied == [str(original.expected_answer)]


def test_ls5_8_a_candidate_deleted_before_a_desktop_partial_receipt_is_not_committed(tmp_path, monkeypatch):
    from learnloop.teacher import open_lessons as OL
    from tests.teacher_fakes import landed_turn
    from tests.teacher_te8a_helpers import open_lesson, partials

    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    host = lesson.vault()  # the desktop's snapshot, which has not adopted the deletions below
    deleted = {"pi_eig_1", "pi_eig_2", "pi_eig_3"}
    for item_id in deleted:
        _item_path(lesson.paths, item_id).unlink()
    S.partial_receipts_at(host, lesson.repository, boundary=OL.AT_OPEN, origin=OL.DESKTOP, clock=lesson.clock())
    [entry] = partials(lesson)[0]["receipt"]["delayed_checks"]
    assert entry.get("item_id") not in deleted


def test_ls5_8_items_in_two_folders_declaring_one_subject_are_all_in_the_inventory(tmp_path):
    from learnloop.vault.yaml_io import write_yaml

    paths, _repository = build_teacher_vault(tmp_path / "vault")
    original = paths.root / "subjects" / "linear-algebra"
    copy = paths.root / "subjects" / "linear-algebra-copy"
    copy.mkdir()
    for name in ("subject.md", "concept-graph.yaml"):
        if (original / name).exists():
            (copy / name).write_text((original / name).read_text(encoding="utf-8"), encoding="utf-8")
    (copy / "practice-items").mkdir()
    write_yaml(copy / "practice-items" / "pi_copy_only.yaml", item("pi_copy_only", "copy answer"))
    write_yaml(copy / "practice-items" / "pi_eig_1.yaml", item("pi_eig_1", "the copy's revision"))
    loaded = load_vault(paths.root)
    assert "pi_copy_only" in loaded.practice_items
    vault, _inventory_ = _inventory(paths)
    assert vault.practice_items == loaded.practice_items


def test_ls5_8_a_pending_inputs_retry_refused_unsettled_stays_pending_and_its_discard_releases_it(tmp_path,
                                                                                               monkeypatch):
    from learnloop.teacher import intake as I
    from tests.lesson_steps_ls3_helpers import Down, outbox
    from tests.teacher_fakes import check_turn

    paths, repository, fake, view = _lesson(tmp_path)
    lesson_id = view["lesson_id"]
    fake.turns = [check_turn()]
    view = _reply(paths, repository, fake, lesson_id)
    check = {"check_ref": view["open_check"]["check_ref"], "answer": "det(A - tI) = 0"}
    with pytest.raises(S.LessonError):
        S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="answer_check", payload=check,
                    clients=clients(Down(grading=True)), request_id="req_saved")
    assert outbox(repository, "req_saved")["state"] == "pending"
    monkeypatch.setattr(SL, "ADMISSION_WAIT_S", 0.2)
    _churning(monkeypatch, "pi_eig_3.yaml")
    with pytest.raises(S.LessonError) as refused:
        S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="answer_check", payload=check,
                    clients=clients(fake), request_id="req_saved")
    assert refused.value.code == IV.UNSETTLED_CODE and refused.value.details["input"] == "pending"
    kept = outbox(repository, "req_saved")
    assert kept["state"] == "pending" and kept["payload"] is not None
    I.release(repository, "req_saved")
    assert outbox(repository, "req_saved")["payload"] is None


def test_ls5_7_the_admission_bound_covers_the_whole_effort(tmp_path, monkeypatch):
    """A first scan that used the whole allowance is followed by no pause and no second pass."""

    paths, _repository = build_teacher_vault(tmp_path / "vault")
    _churning(monkeypatch, "pi_eig_3.yaml")
    slept: list[float] = []
    monkeypatch.setattr(IV.time, "sleep", lambda seconds: slept.append(seconds))
    with pytest.raises(IV.InventoryUnsettled):
        IV.admit(load_vault(paths.root), wait_s=0.0)
    assert slept == []


def test_ls5_7_an_item_written_whole_keeps_its_files_mode(tmp_path):
    import stat

    from learnloop.vault.writer import upsert_practice_item

    paths, _repository = build_teacher_vault(tmp_path / "vault")
    path = _item_path(paths, "pi_det_1")
    os.chmod(path, 0o600)
    # A permissive umask, so a replacement created with the default mode would visibly differ from the file's.
    previous = os.umask(0o022)
    try:
        upsert_practice_item(paths.root, {**item("pi_det_1", "capybara ocelot: minus two", lo_id="lo_det")})
    finally:
        os.umask(previous)
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_ls5_9_views_that_account_nothing_skip_the_item_read(tmp_path, monkeypatch):
    """A closed lesson's view and a view while a quick question is still being prepared read no item files; a view
    that will serve a ready question reads them."""

    from tests.teacher_te2_probes_helpers import ProbeAuthor, _Lesson, probe_turn

    admitted: list[str] = []
    real = IV.admit
    monkeypatch.setattr(IV, "admit", lambda base, **kwargs: admitted.append("read") or real(base, **kwargs))
    lesson = _Lesson(tmp_path, [probe_turn, {"message": "Thanks."}])
    lesson.author = ProbeAuthor(prompt="Name a vector the map only stretches.")
    admitted.clear()
    lesson.look()  # the question is still being prepared
    assert admitted == []
    lesson.generate()
    lesson.look()  # the ready question's first serve
    assert admitted == ["read"]
    lesson.act("close")
    admitted.clear()
    lesson.look()
    assert admitted == []


# -- each boundary reads a view refreshed on its own call path, after the last model answer ---------------------------


#: The functions that establish a boundary (or admit a step): a read's view must have been refreshed by one of them on
#: the read's own call stack, after the last answer of a model.
_OWNERS = frozenset({"_call_teacher", "_visual", "_answer_check", "record_answer", "serve", "_close",
                     "write_partial_receipt", "screen_exposure", "_forecast", "account", "take_turn", "open_lesson",
                     "view_lesson"})


class _BoundaryLog:
    def __init__(self, monkeypatch):
        import inspect

        from learnloop.teacher import delayed as D
        from learnloop.teacher import guards as G

        self.events: list[tuple] = []
        self.violations: list[str] = []
        self.reads = 0

        def owners():
            return [frame.function for frame in inspect.stack(0)[2:] if frame.function in _OWNERS]

        real_admit, real_refresh = IV.Inventory.admit, IV.Inventory.refresh

        # A boundary belongs to the innermost owner that asked for it: an earlier boundary further up the stack (the
        # step's admission) does not stand in for one a later display must make itself.
        def admit(inventory, **kwargs):
            real_admit(inventory, **kwargs)
            self.events.append(("boundary", id(inventory), set(owners()[:1])))

        def refresh(inventory):
            real_refresh(inventory)
            self.events.append(("boundary", id(inventory), set(owners()[:1])))

        def reader(name, real):
            def read(vault, *args, **kwargs):
                # The returned view's redisplay screen (the feed checked for reserved questions) shows committed text
                # and accounts nothing: it is no boundary of its own and reads the step's latest view.
                redisplay = name == "reserved_book" and any(frame.function == "view" for frame in inspect.stack(0)[1:])
                if not redisplay:
                    self.check(name, vault, set(owners()))
                return real(vault, *args, **kwargs)
            return read

        monkeypatch.setattr(IV.Inventory, "admit", admit)
        monkeypatch.setattr(IV.Inventory, "refresh", refresh)
        monkeypatch.setattr(G, "key_sets", reader("key_sets", G.key_sets))
        monkeypatch.setattr(D, "shown_vault_items", reader("shown_vault_items", D.shown_vault_items))
        from learnloop.teacher import checks as CK

        monkeypatch.setattr(G, "reserved_book", reader("reserved_book", G.reserved_book))
        monkeypatch.setattr(CK, "cold_reference", reader("cold_reference", CK.cold_reference))
        real_complete, real_grade = TeacherFake.complete, TeacherFake.run_blind_grading_proposal

        def complete(fake, request):
            answer = real_complete(fake, request)
            if request.purpose == "teacher_turn":
                self.events.append(("model",))
            return answer

        def grade(fake, context):
            answer = real_grade(fake, context)
            self.events.append(("model",))
            return answer

        monkeypatch.setattr(TeacherFake, "complete", complete)
        monkeypatch.setattr(TeacherFake, "run_blind_grading_proposal", grade)

    def check(self, name, vault, stack):
        self.reads += 1
        inventory = getattr(vault, "inventory", None)
        if inventory is None:
            self.violations.append(f"{name} read the host's map ({sorted(stack)})")
            return
        last_model = max((i for i, event in enumerate(self.events) if event[0] == "model"), default=-1)
        boundary = max((i for i, event in enumerate(self.events)
                        if event[0] == "boundary" and event[1] == id(inventory)), default=None)
        if boundary is None or boundary < last_model or not (self.events[boundary][2] & stack):
            import inspect

            path = [f"{frame.filename.rsplit('/', 1)[-1]}:{frame.function}" for frame in inspect.stack(0)[2:9]]
            self.violations.append(f"{name} read a view no boundary on its path refreshed after the last answer "
                                   f"({sorted(stack)}; {path})")


def test_ls5_6_every_boundary_reads_a_view_refreshed_on_its_own_path_after_the_last_answer(tmp_path, monkeypatch):
    from learnloop.teacher import open_lessons as OL
    from tests.teacher_fakes import check_turn, close_turn, landed_turn
    from tests.teacher_te2_probes_helpers import _probe
    from tests.teacher_te8a_helpers import open_lesson

    # A teacher's answer, an inline check's feedback and allocation, a close after the teacher's answer.
    paths, repository, fake, view = _lesson(tmp_path / "check")
    lesson_id = view["lesson_id"]
    # Feedback with words, so its accounting reads items.
    _grader_writes(monkeypatch, lambda: None, "Right: the roots of the characteristic polynomial.")
    log = _BoundaryLog(monkeypatch)
    fake.turns = [check_turn()]
    view = _reply(paths, repository, fake, lesson_id)
    fake.turns = [landed_turn("n1")]
    S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="answer_check",
                payload={"check_ref": view["open_check"]["check_ref"], "answer": "det(A - tI) = 0"},
                clients=clients(fake))
    fake.turns = [close_turn()]
    _reply(paths, repository, fake, lesson_id)
    # A quick question's first serve and its feedback.
    lesson = _probe_lesson(tmp_path / "probe", "Name a vector the map only stretches.")
    lesson.look()
    lesson.act("answer_probe", {"probe_ref": _probe(lesson).ref, "answer": "(1, 0), by three"},
               turns=[{"message": "Thanks."}])
    # A desktop partial receipt, outside any step.
    delayed = open_lesson(tmp_path / "receipt", monkeypatch)
    delayed.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    S.partial_receipts_at(delayed.vault(), delayed.repository, boundary=OL.AT_OPEN, origin=OL.DESKTOP,
                          clock=delayed.clock())
    assert log.reads > 10
    assert not log.violations, "\n".join(sorted(set(log.violations)))


def test_ls5_7_standalone_boundary_reads_happen_outside_the_write_transaction(tmp_path, monkeypatch):
    """A desktop partial receipt and the generated-check screen at serve read every item file before taking SQLite's
    writer, never while holding it."""

    from tests.teacher_fakes import landed_turn
    from tests.teacher_te8a_helpers import boundary, jobs_on_its_date, open_lesson, serve_on_its_date

    lesson = open_lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    inside: list[tuple[str, bool]] = []
    real_admit = IV.Inventory.admit
    where = ["receipt"]

    def admit(inventory, **kwargs):
        inside.append((where[0], lesson.repository.in_atomic()))
        return real_admit(inventory, **kwargs)

    monkeypatch.setattr(IV.Inventory, "admit", admit)
    boundary(lesson)
    lesson.run_jobs()
    where[0] = "screen"
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    assert {name for name, _held in inside} == {"receipt", "screen"}, inside
    assert not any(held for _name, held in inside), inside


def test_ls5_7_the_admission_bound_is_checked_between_retry_entries(tmp_path, monkeypatch):
    """The bound is checked before each pause and before each re-read: once it passes during a retry sweep, the files
    after that one are not read again. (The first scan always completes and a single read is never interrupted, so the
    whole effort can exceed the bound by one scan and one file read.)"""

    paths, _repository = build_teacher_vault(tmp_path / "vault")
    now = [0.0]
    reads: dict[str, int] = {}
    real = IV.Inventory._bytes

    def read(path):
        if path.name in ("pi_eig_2.yaml", "pi_eig_3.yaml"):
            reads[path.name] = reads.get(path.name, 0) + 1
            if path.name == "pi_eig_2.yaml" and reads[path.name] == 2:
                now[0] = 10.0  # the bound passes during this re-read
            data = f"id: [{reads[path.name]}".encode()
            return data, hashlib.sha256(data).digest()
        return real(path)

    monkeypatch.setattr(IV.Inventory, "_bytes", staticmethod(read))
    monkeypatch.setattr(IV.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(IV.time, "sleep", lambda _seconds: None)
    with pytest.raises(IV.InventoryUnsettled):
        IV.admit(load_vault(paths.root), wait_s=1.0)
    assert reads == {"pi_eig_2.yaml": 2, "pi_eig_3.yaml": 1}


def test_ls5_1_a_reserved_question_published_while_the_grader_waits_suppresses_the_feedback_quoting_it(
        tmp_path, monkeypatch):
    from learnloop.vault.writer import upsert_practice_item
    from tests.teacher_fakes import check_turn

    paths, repository, fake, view = _lesson(tmp_path)
    lesson_id = view["lesson_id"]
    fake.turns = [check_turn()]
    view = _reply(paths, repository, fake, lesson_id)
    stem = "Describe the walrus parable of the seven spinning lighthouses and its hidden matrix rule"
    goal_id = rows(repository, "SELECT goal_id FROM exam_pool_items LIMIT 1")[0][0]

    def reserve():
        upsert_practice_item(paths.root, item("pi_newly_reserved", "walrus lighthouse answer", prompt=stem))
        repository.insert_exam_pool_items([{"id": "epi_new", "goal_id": goal_id, "practice_item_id": "pi_newly_reserved",
                                            "reserved_at": "2026-10-30T00:00:00Z"}])

    _grader_writes(monkeypatch, reserve, f"Right. As in: {stem}.")
    fake.turns = [{"message": "Good."}]
    S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="answer_check",
                payload={"check_ref": view["open_check"]["check_ref"], "answer": "det(A - tI) = 0"},
                clients=clients(fake))
    results = [str(row[0]) for row in rows(repository, "SELECT p.payload_json FROM lesson_turns t JOIN lesson_turn_payloads p "
                                                      "ON p.turn_id = t.id WHERE t.lesson_id = ? AND t.action = "
                                                      "'check_result'", (lesson_id,))]
    assert results and "walrus" not in results[-1]
