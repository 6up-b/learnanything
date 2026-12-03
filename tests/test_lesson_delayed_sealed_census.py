"""The sealed store of a lesson's generated delayed checks has exactly three readers of its content (teacher TE6).

Until its check is served, a generated question exists only in ``lesson_delayed_sealed`` (migration 279), reached
through ``learnloop.db.stores.lesson_delayed_sealed``. Its content is read and written by exactly three call sites:
the author job that seals it, the screen that vets it and the serve step that publishes it. This census walks every
module under ``src/`` and fails on a fourth, so a new reader cannot arrive unnamed; it also fails on SQL naming the
table, or the content column, anywhere but the store (a reader that bypasses the store's functions).
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
STORE_MODULE = "learnloop.db.stores.lesson_delayed_sealed"
STORE = "src/learnloop/db/stores/lesson_delayed_sealed.py"
TABLE = "lesson_delayed_sealed"
CONTENT_COLUMN = "sealed_json"

#: The store's functions that touch a sealed question's words, and the only call sites allowed each.
PERMITTED: dict[str, frozenset[str]] = {
    # The author job, sealing what it wrote.
    "insert": frozenset({"src/learnloop/followup_run/lesson_delayed.py::_seal"}),
    # The screen that vets it, and the serve step that publishes it.
    "sealed_content": frozenset({
        "src/learnloop/teacher/delayed_generated.py::_screen_and_commit",
        "src/learnloop/scheduling/lesson_delayed_serve.py::publish_due",
    }),
}
#: The store's names any reader may use: ids, the LO, the surface family and hashes, never a word of the question.
OPEN_NAMES = frozenset({"TABLE", "INDEX_COLUMNS", "present", "any_sealed", "index", "reserved_digests"})
#: Where the table's bare name may stand as a string: the store, and the registries that classify every table by
#: name (its rebuild role and its exclusion from the dataset export, the writer fence). AD's guard does not name it:
#: an unclassified table is one no AD operation may read.
NAME_ONLY = frozenset({STORE, "src/learnloop/db/table_roles.py", "src/learnloop/db/writer_fence.py"})
_SQL_WORDS = ("select ", "from ", "insert ", "join ", "update ", "delete ", "into ")


def _qualnames(tree: ast.AST) -> dict[ast.AST, str]:
    """Every node's enclosing function or class, as a dotted name ("" at module level)."""

    owner: dict[ast.AST, str] = {}

    def visit(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
                name = f"{prefix}.{child.name}" if prefix else child.name
                owner[child] = name
                visit(child, name)
            else:
                owner[child] = prefix
                visit(child, prefix)

    visit(tree, "")
    return owner


def store_uses(source: str, path: str) -> list[tuple[str, str]]:
    """``(store name, path::qualname)`` for every use of the store's functions in ``source``: through an alias of the
    module (``sealed.sealed_content``), a name imported from it, or ``getattr`` on the module."""

    tree = ast.parse(source)
    owner = _qualnames(tree)
    module_aliases: set[str] = set()
    imported: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            for alias in node.names:
                if f"{node.module}.{alias.name}" == STORE_MODULE:
                    module_aliases.add(alias.asname or alias.name)
                elif node.module == STORE_MODULE:
                    imported[alias.asname or alias.name] = alias.name
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == STORE_MODULE and alias.asname:
                    module_aliases.add(alias.asname)
    uses: list[tuple[str, str]] = []
    for node in ast.walk(tree):
        site = f"{path}::{owner.get(node, '')}"
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in module_aliases:
            uses.append((node.attr, site))
        elif isinstance(node, ast.Name) and node.id in imported and isinstance(node.ctx, ast.Load):
            uses.append((imported[node.id], site))
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getattr"
              and node.args and isinstance(node.args[0], ast.Name) and node.args[0].id in module_aliases):
            uses.append(("getattr", site))
    return uses


def _docstrings(tree: ast.AST) -> set[int]:
    """The ids of the docstring constants: prose about the store, not a reader of it."""

    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Module | ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                out.add(id(first.value))
    return out


def _modules() -> list[Path]:
    return sorted(path for path in SRC.rglob("*.py") if "__pycache__" not in path.parts)


def _relative(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def test_the_sealed_content_has_exactly_its_three_readers():
    found: dict[str, set[str]] = {}
    for path in _modules():
        rel = _relative(path)
        if rel == STORE:
            continue
        for name, site in store_uses(path.read_text(encoding="utf-8"), rel):
            found.setdefault(name, set()).add(site)
    unknown = {name: sites for name, sites in found.items() if name not in OPEN_NAMES and name not in PERMITTED}
    assert not unknown, f"a use of the sealed store that is neither open nor one of the three readers: {unknown}"
    for name, allowed in PERMITTED.items():
        assert found.get(name, set()) == allowed, (name, found.get(name))


def test_no_sql_reaches_the_sealed_table_but_the_stores():
    offenders = []
    for path in sorted(SRC.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        rel = _relative(path)
        if rel == STORE:
            continue
        if path.suffix != ".py":
            text = path.read_text(encoding="utf-8", errors="ignore")
            if TABLE in text or CONTENT_COLUMN in text:
                offenders.append(rel)
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        prose = _docstrings(tree)
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Constant) and isinstance(node.value, str)) or id(node) in prose:
                continue
            text = node.value
            if CONTENT_COLUMN in text:
                offenders.append(f"{rel}: {CONTENT_COLUMN}")
            if TABLE in text and (text.strip() != TABLE or rel not in NAME_ONLY) and (
                    text.strip() == TABLE or any(word in text.lower() for word in _SQL_WORDS)):
                offenders.append(f"{rel}: {text[:80]!r}")
    assert not offenders


def test_the_census_finds_a_fourth_reader():
    """The census's own check: a module that reads the content any of the ways a reader could is found."""

    source = """
from learnloop.db.stores import lesson_delayed_sealed as sealed
from learnloop.db.stores.lesson_delayed_sealed import sealed_content as peek
import learnloop.db.stores.lesson_delayed_sealed as store

def tutor_context(connection, item_id):
    return sealed.sealed_content(connection, item_id), peek(connection, item_id), getattr(store, "sealed_content")

def search(connection):
    return sealed.index(connection)
"""
    uses = store_uses(source, "src/learnloop/tutor/new_reader.py")
    site = "src/learnloop/tutor/new_reader.py::tutor_context"
    assert ("sealed_content", site) in uses and ("getattr", site) in uses
    assert sum(1 for name, where in uses if name == "sealed_content" and where == site) == 2
    assert ("index", "src/learnloop/tutor/new_reader.py::search") in uses


def test_the_open_names_return_no_word_of_the_question(tmp_path):
    """What any reader may call (the index, the hashes, the presence checks) carries ids and hashes only; the
    content reader returns the question."""

    from learnloop.db.repositories import Repository
    from learnloop.db.stores import lesson_delayed_sealed as sealed
    from learnloop.db.stores import lessons as lesson_store
    from tests.helpers import create_basic_vault

    repository = Repository(create_basic_vault(tmp_path / "vault").sqlite_path)
    payload = {"id": "pi_sealed_census", "learning_object_id": "lo_x", "prompt": "SENTINELQUESTION stretch it",
               "expected_answer": "SENTINELKEY by four",
               "grading_rubric": {"criteria": [{"id": "c1", "description": "SENTINELRUBRIC", "points": 1}]},
               "hints": ["SENTINELHINT"], "surface_family": "fam"}
    from learnloop.content.authoring.practice_leakage import sealed_digests_of

    with repository.atomic(), repository.connection() as connection:
        lesson_id = lesson_store.insert_lesson(connection, {
            "driver": "desktop", "origin": "learner_pick", "entry": "learning_object", "goal_text": "g", "goal": {},
            "learning_object_ids": ["lo_x"], "doctrine_version": "d", "brief_version": "b",
            "algorithm_version": "mvp-0.80", "opened_at": "2026-11-01T00:00:00Z"})
        sealed.insert(connection, {
            "item_id": payload["id"], "lesson_id": lesson_id, "node_id": "n1", "purpose": "retention",
            "learning_object_id": "lo_x", "surface_family": "fam", "item_revision": "rev",
            "digests": sealed_digests_of(payload), "sealed": {"payload": payload, "family": {}},
            "algorithm_version": "mvp-0.80", "created_at": "2026-11-01T00:00:00Z"})
    with repository.connection() as connection:
        open_reads = json.dumps([sealed.index(connection), sealed.reserved_digests(connection),
                                 sealed.any_sealed(connection), sealed.present(connection)], default=str)
        assert "SENTINEL" not in open_reads.upper()
        assert "SENTINELKEY" in json.dumps(sealed.sealed_content(connection, payload["id"]))
