"""Two digests of the plain config dump are provenance: written once, read and compared by nothing (ledger H6-2).

The router decision state's ``versions.config`` (``router_objective/decision_state._config_hash``, stored inside
``decision_state_receipts.state_z``) and the plan row's ``daily_plans.config_hash`` (``daily_plan/engine._config_hash``)
hash ``config.model_dump``: the live model, so retiring a config field moves them at a fixed input
(``config/retired.py``: "a provenance-only hash (a report's ``config_hash``, a plan row, a receipt) dumps the live
model"). That is harmless only while nothing reads them, so the journey golden records the decision state's digest as
``<config-version>`` (``tests/diagnosis_journey_helpers.py``), as it does the code version.

These tests hold that ruling. A new reader of either digest fails here. If it is meant, the digest is no longer
provenance: give it an explicit, pinned view (H6-2's option a) and register it with the identity pins, in the same
commit that adds the reader.

The daily plan's other config digest, the fresh-reading fingerprint (``daily_plan/engine._fresh_reading_fingerprint``),
is not this kind: it is an in-process memo key that must change when the config does, never stored, so a retirement
costs one recomputation and nothing else.
"""

from __future__ import annotations

import ast
import subprocess
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DECISION_STATE = "src/learnloop/router_objective/decision_state.py"
PLAN_ENGINE = "src/learnloop/daily_plan/engine.py"

#: Every module that decodes a decision-state receipt's content (``state_z``, or the store's ``decision_state``). A
#: new one is reviewed for a read of ``versions.config`` before it joins this list.
STATE_DECODERS = frozenset({
    "src/learnloop/db/stores/router_objective.py",  # the store: decompresses ``state_z`` for a caller
    "src/learnloop/router_objective/tail_data.py",  # reads the state's ``los`` for the tail's features
    "src/learnloop/router_objective/trace.py",  # reads only the receipt's id
})

#: Loads of a ``config_hash`` key that are not a plan row's, with why.
OTHER_CONFIG_HASH_KEYS = {
    "src/learnloop/db/stores/reader.py": "a reader request's own field (``reader_requests.config_hash``), not a plan's",
}


def _python_sources() -> Iterator[tuple[str, ast.Module, str]]:
    listed = subprocess.run(["git", "-C", str(ROOT), "ls-files", "src", "scripts"], capture_output=True, text=True,
                            check=True).stdout.split()
    for relative in listed:
        if relative.endswith(".py") and (ROOT / relative).is_file():
            text = (ROOT / relative).read_text(encoding="utf-8")
            yield relative, ast.parse(text, filename=relative), text


def _key_load(node: ast.AST) -> tuple[ast.AST, str] | None:
    """``(base, key)`` for ``base["key"]`` read, or ``base.get("key", ...)`` / ``base.pop("key", ...)``."""

    if (isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load) and isinstance(node.slice, ast.Constant)
            and isinstance(node.slice.value, str)):
        return node.value, node.slice.value
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in {"get", "pop"}
            and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
        return node.func.value, node.args[0].value
    return None


def _unwrapped(node: ast.AST) -> ast.AST:
    """``x or {}`` reads ``x``."""

    while isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or):
        node = node.values[0]
    return node


def versions_config_reads(tree: ast.Module) -> list[int]:
    """Lines reading key ``config`` from a ``versions`` value: ``s["versions"]["config"]``,
    ``(s.get("versions") or {}).get("config")``, or ``versions["config"]`` on a name ``versions``."""

    found = []
    for node in ast.walk(tree):
        load = _key_load(node)
        if load is None or load[1] != "config":
            continue
        base = _unwrapped(load[0])
        inner = _key_load(base)
        if (inner is not None and inner[1] == "versions") or (isinstance(base, ast.Name) and base.id == "versions"):
            found.append(node.lineno)
    return sorted(found)


def config_hash_reads(tree: ast.Module) -> list[int]:
    """Lines reading a ``config_hash`` key or attribute."""

    found = []
    for node in ast.walk(tree):
        load = _key_load(node)
        if load is not None and load[1] == "config_hash":
            found.append(node.lineno)
        elif isinstance(node, ast.Attribute) and node.attr == "config_hash" and isinstance(node.ctx, ast.Load):
            found.append(node.lineno)
    return sorted(found)


def _calls_of(tree: ast.Module, name: str) -> list[ast.Call]:
    return [node for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == name]


def _dict_value_for(tree: ast.Module, call: ast.Call) -> str | None:
    """The key under which ``call`` is a value in a dict literal, if it is one."""

    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values, strict=True):
                if value is call and isinstance(key, ast.Constant):
                    return str(key.value)
    return None


def test_nothing_reads_the_decision_states_config_digest():
    readers = {relative: lines for relative, tree, _ in _python_sources() if (lines := versions_config_reads(tree))}
    assert readers == {}, (
        f"a read of a decision state's versions.config: {readers}. The digest is provenance (ledger H6-2); a reader "
        "needs an explicit, pinned view first (this module's docstring)")


def test_the_decision_states_config_digest_is_written_once_under_versions():
    tree = ast.parse((ROOT / DECISION_STATE).read_text(encoding="utf-8"))
    calls = _calls_of(tree, "_config_hash")
    assert len(calls) == 1 and _dict_value_for(tree, calls[0]) == "config"
    imported = [relative for relative, other, _text in _python_sources() for node in ast.walk(other)
                if isinstance(node, ast.ImportFrom) and (node.module or "").endswith("decision_state")
                and any(alias.name == "_config_hash" for alias in node.names)]
    assert imported == []


def test_only_the_known_readers_decode_a_decision_states_content():
    decoders = {relative for relative, _tree, text in _python_sources()
                if "state_z" in text or ".decision_state(" in text}
    assert decoders == STATE_DECODERS, (
        f"decision-state decoders changed: {sorted(decoders ^ STATE_DECODERS)}. Check the new one reads no "
        "versions.config, then list it in STATE_DECODERS")


def test_nothing_reads_a_plan_rows_config_hash():
    readers = {relative: lines for relative, tree, _ in _python_sources()
               if (lines := config_hash_reads(tree)) and relative not in OTHER_CONFIG_HASH_KEYS}
    assert readers == {}, (
        f"a read of a config_hash: {readers}. A plan row's config_hash is provenance (ledger H6-2); a reader needs "
        "an explicit, pinned view first, and another table's field goes in OTHER_CONFIG_HASH_KEYS with its reason")
    for relative in OTHER_CONFIG_HASH_KEYS:
        assert config_hash_reads(ast.parse((ROOT / relative).read_text(encoding="utf-8"))), (
            f"{relative} no longer reads its config_hash: drop it from OTHER_CONFIG_HASH_KEYS")
    sql = [relative for relative, tree, _ in _python_sources() for node in ast.walk(tree)
           if isinstance(node, ast.Constant) and isinstance(node.value, str)
           and "daily_plans" in node.value and "config_hash" in node.value and "SELECT" in node.value.upper()]
    assert sql == []


def test_the_plan_rows_config_hash_is_written_once_as_the_rows_field():
    tree = ast.parse((ROOT / PLAN_ENGINE).read_text(encoding="utf-8"))
    calls = _calls_of(tree, "_config_hash")
    assert len(calls) == 1 and _dict_value_for(tree, calls[0]) == "config_hash"


def test_the_scans_find_each_shape_of_read():
    """The scans themselves: each reading shape is found, and the writer's own shape is not."""

    planted = ast.parse(
        'a = state["versions"]["config"]\n'
        'b = (state.get("versions") or {}).get("config")\n'
        'c = versions["config"]\n'
        'd = row["config_hash"]\n'
        'e = record.config_hash\n'
        'f = plan.get("config_hash")\n'
        'g = {"versions": {"config": digest}, "config_hash": digest}\n'
        'h = trace["versions"]["algorithm"]\n'
    )
    assert versions_config_reads(planted) == [1, 2, 3]
    assert config_hash_reads(planted) == [4, 5, 6]
