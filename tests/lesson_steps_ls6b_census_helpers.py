"""The scans the evidence-order census and its static gate share: every function (or module body) under ``src/`` that
names an exposure or help table, a shared exposure reader, a lifecycle writer, the evidence order or a submission
record, with SQL text resolved through module-level string constants (``f"... FROM {INPUTS}"`` names the table the
constant holds) and f-strings; and the detectors the gate applies, written over source text so a synthetic snippet
can prove each one fires."""

from __future__ import annotations

import ast
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
SCRIPTS = ROOT / "scripts"

#: The census's exposure and help tables.
TABLES = ("reveal_events", "reveal_verdicts", "reveal_judgment_inputs", "reveal_watermarks", "lesson_checks",
          "help_assists", "question_events", "hint_equivalent", "source_exposure_events")
#: The shared readers of exposure, help and knowledge, and the writers that close, withdraw, retime or expose.
HELPERS = frozenset("""answer_shown read_answer_shown answer_shown_where items_shown shown_exists rows_shown total_shown
shown_before_sql submit_exposure production_admissibility production_reveal_ids answer_exposure topic_exposure
primed_if_exposed auto_primed_draft verdict_rows reveal_events_for_target reveal_verdict_rows_for_target
reveal_knowledge stream_rows_for_target gave_away_by_verdict verdicts_between items_revealed_between
serve_time_exposure shown_items repository_knowledge attempt_knowledge connection_knowledge vault_knowledge
current_watermark stamp_watermark cold_task_holds reveals_holding answer_provenance submit_decision
submit_decision_and_inputs check_once_at_attempt cold_check_due_now verdict_ledger_source verdict_given_items
insert_reveal_event record_reveal record_reveal_strict record_input insert_check insert_assist mark_shown
insert_source_exposure_event record_shown_spans write_event insert_delayed_event withdraw_cold_measurement
defer_followup_task expire_followup_task consume_followup_task create_followup_task retime""".split())
#: What only the capture and order modules may read: the place, the record tables, the admission's record column.
NEW_TOKENS = ("evidence_seq", "evidence_submissions", "evidence_submission_help", "evidence_submission_applications",
              "evidence_submission_id")
#: The tables whose ``SELECT *`` would hand a reader a column it never read before.
STAR_TABLES = ("reveal_events", "reveal_judgment_inputs", "lesson_checks", "source_exposure_events",
               "cold_submission_admissions")
#: The capture's entry points, under every name a caller can reach them by.
CAPTURE_CALLS = frozenset({
    "at_practice_door", "at_self_grade_freeze", "at_teach_back_close", "at_lesson_check", "at_lesson_probe",
    "capture_teach_back_close"})
#: The modules that may read the new objects freely: the order, the record store and the capture.
CAPTURE_MODULES = frozenset({"learnloop.db.evidence_order", "learnloop.db.stores.evidence_submissions",
                             "learnloop.attempts.evidence_capture"})

_STAR = re.compile(r"SELECT\s+(?:DISTINCT\s+)?(?:\w+\.)?\*|,\s*\w+\.\*", re.IGNORECASE)
#: A table name as SQL may spell it: bare, double-quoted, back-quoted or bracketed.
_QUOTED = r"[\"`\[]?{name}[\"`\]]?"
#: A SELECT whose table is not in the text at all: an f-string field (``FROM {table}``) the scan could not resolve.
_GENERIC = re.compile(r"\bSELECT\b[^;]*?\bFROM\s+[\"`\[]?\{\}", re.IGNORECASE | re.DOTALL)


@dataclass(frozen=True)
class Site:
    owner: str  # "module:qualname" or "module:<module>"
    texts: tuple[str, ...]  # the SQL and docstring text the owner holds, constants resolved
    names: frozenset[str]  # the names and attributes it loads
    calls: frozenset[str]  # the names and attributes it calls
    hides: bool  # it hides the place from a row (``evidence_order.hide``) or pops the record column


def _constants(tree: ast.Module) -> dict[str, str]:
    found: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    found[target.id] = node.value.value
        elif (isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)
              and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)):
            found[node.target.id] = node.value.value
    return found


def _imported_constants(tree: ast.Module, every: dict[str, dict[str, str]]) -> dict[str, str]:
    """``from module import NAME`` and ``import module as alias`` constants, resolved from the scanned modules."""

    found: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module in every:
            for alias in node.names:
                value = every[node.module].get(alias.name)
                if value is not None:
                    found[alias.asname or alias.name] = value
    return found


def _module_aliases(tree: ast.Module, every: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    found: dict[str, dict[str, str]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            for alias in node.names:
                full = f"{node.module}.{alias.name}"
                if full in every:
                    found[alias.asname or alias.name] = every[full]
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name in every:
                    found[alias.asname or alias.name.rsplit(".", 1)[-1]] = every[alias.name]
    return found


def _field_text(part: ast.AST, local: dict[str, str], aliases: dict[str, dict[str, str]]) -> str:
    value = getattr(part, "value", None)
    if isinstance(value, ast.Name):
        return local.get(value.id, "{}")
    if isinstance(value, ast.Attribute) and isinstance(value.value, ast.Name):
        return aliases.get(value.value.id, {}).get(value.attr, "{}")
    return "{}"


def modules(root: Path = SRC) -> dict[str, str]:
    """Every module under ``src/`` and the scripts beside it (``scripts.<name>``)."""

    found = {".".join(path.relative_to(root).with_suffix("").parts): path.read_text(encoding="utf-8")
             for path in sorted(root.rglob("*.py"))}
    if root == SRC and SCRIPTS.is_dir():
        found.update({"scripts." + ".".join(path.relative_to(SCRIPTS).with_suffix("").parts):
                      path.read_text(encoding="utf-8") for path in sorted(SCRIPTS.rglob("*.py"))})
    return found


def _composed(node: ast.AST, local: dict[str, str], aliases: dict[str, dict[str, str]]) -> str | None:
    """A ``+`` chain of strings as one text (``"SELECT * " + "FROM " + TABLE``), or None when a part is not one."""

    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = _composed(node.left, local, aliases), _composed(node.right, local, aliases)
        return None if left is None or right is None else left + right
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name):
        return local.get(node.id, "{}")
    if isinstance(node, ast.JoinedStr):
        return "".join(part.value if isinstance(part, ast.Constant) else _field_text(part, local, aliases)
                       for part in node.values)
    return "{}"



_CACHE: dict[tuple[tuple[str, int], ...], tuple[Site, ...]] = {}


def sites(sources: dict[str, str]) -> tuple[Site, ...]:
    """Every owner (function, class body or module body) of every module, with what it names (scanned once per
    distinct set of sources)."""

    key = tuple(sorted((module, hash(text)) for module, text in sources.items()))
    if key not in _CACHE:
        _CACHE[key] = tuple(_scan(sources))
    return _CACHE[key]


def _scan(sources: dict[str, str]) -> Iterator[Site]:
    trees = {module: ast.parse(text) for module, text in sources.items()}
    every = {module: _constants(tree) for module, tree in trees.items()}
    for module, tree in trees.items():
        yield from _scan_module(module, tree, {**_imported_constants(tree, every), **every[module]},
                                _module_aliases(tree, every))


def _scan_module(module: str, tree: ast.Module, local: dict[str, str],
                 aliases: dict[str, dict[str, str]]) -> Iterator[Site]:
    owners: dict[str, dict] = {}

    def slot(owner: str) -> dict:
        return owners.setdefault(owner, {"texts": [], "names": set(), "calls": set(), "hides": False})

    def visit(node: ast.AST, owner: str) -> None:
        for child in ast.iter_child_nodes(node):
            name = owner
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = child.name if owner == "<module>" else f"{owner}.{child.name}"
            entry = slot(f"{module}:{owner}")
            if isinstance(child, ast.BinOp) and isinstance(child.op, ast.Add):
                composed = _composed(child, local, aliases)
                if composed is not None:
                    entry["texts"].append(composed)
            if isinstance(child, ast.JoinedStr):
                # An f-string as one text: its literal parts and the constants its fields name.
                entry["texts"].append("".join(
                    part.value if isinstance(part, ast.Constant) else _field_text(part, local, aliases)
                    for part in child.values))
            if isinstance(child, ast.Constant) and isinstance(child.value, str):
                entry["texts"].append(child.value)
            elif isinstance(child, ast.Name):
                entry["names"].add(child.id)
                if child.id in local:
                    entry["texts"].append(local[child.id])
            elif isinstance(child, ast.Attribute):
                entry["names"].add(child.attr)
                base = child.value
                if isinstance(base, ast.Name) and base.id in aliases and child.attr in aliases[base.id]:
                    entry["texts"].append(aliases[base.id][child.attr])
            elif isinstance(child, ast.Call):
                func = child.func
                called = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)
                if called:
                    entry["calls"].add(called)
                if called == "hide" or (called == "pop" and child.args and isinstance(child.args[0], ast.Constant)
                                        and child.args[0].value == "evidence_submission_id"):
                    entry["hides"] = True
            visit(child, name)

    visit(tree, "<module>")
    for owner, entry in owners.items():
        yield Site(owner, tuple(entry["texts"]), frozenset(entry["names"]), frozenset(entry["calls"]),
                   bool(entry["hides"]))


def census_owners(sources: dict[str, str]) -> set[str]:
    """The owners the census classifies: those naming an exposure or help table or a shared reader or writer."""

    found: set[str] = set()
    for site in sites(sources):
        text = "\n".join(site.texts)
        if any(re.search(rf"\b{table}\b", text) for table in TABLES) or site.names & HELPERS:
            found.add(site.owner)
    return found


def new_object_readers(sources: dict[str, str]) -> set[str]:
    """Owners outside the capture modules that name the place, a record table or the admission's record column in
    their text (SQL resolved through constants included) or as an attribute they load."""

    found: set[str] = set()
    for site in sites(sources):
        if site.owner.split(":", 1)[0] in CAPTURE_MODULES:
            continue
        text = "\n".join(site.texts)
        if any(re.search(rf"\b{token}\b", text) for token in NEW_TOKENS) or "evidence_submission_id" in site.names:
            found.add(site.owner)
    return found


def unhidden_star_readers(sources: dict[str, str]) -> set[str]:
    """Owners that select every column of an ordered table or the admissions without hiding the new column."""

    found: set[str] = set()
    for site in sites(sources):
        if site.owner.split(":", 1)[0] in CAPTURE_MODULES:
            continue
        for text in site.texts:  # one statement's text: a SELECT * and its FROM in the same string
            if _STAR.search(text) and any(re.search(rf"\bFROM\s+{_QUOTED.format(name=table)}(?:\W|$)", text,
                                                    re.IGNORECASE)
                                          for table in STAR_TABLES) and not site.hides:
                found.add(site.owner)
    return found


def generic_readers(sources: dict[str, str]) -> dict[str, bool]:
    """Owners that select from a table named at run time (``FROM {table}``), with whether each hides the place:
    such a reader can meet an ordered table whatever its text says, so each is classified by name."""

    return {site.owner: site.hides for site in sites(sources)
            if any(_GENERIC.search(text) for text in site.texts)}


#: The names a capture entry point is re-exported under: a reference (a decorator, an alias) reaches it too.
CAPTURE_ALIASES = frozenset({"capture_teach_back_close"})


def capture_callers(sources: dict[str, str]) -> set[str]:
    """Owners outside the capture module that call a capture entry point, or reference one of its re-exported names
    (a decorator, an alias)."""

    return {site.owner for site in sites(sources)
            if (site.calls & CAPTURE_CALLS or site.names & CAPTURE_ALIASES)
            and site.owner.split(":", 1)[0] not in CAPTURE_MODULES}


__all__ = ["CAPTURE_ALIASES", "CAPTURE_CALLS", "CAPTURE_MODULES", "HELPERS", "NEW_TOKENS", "SRC", "STAR_TABLES", "Site", "TABLES",
           "capture_callers", "census_owners", "generic_readers", "modules", "new_object_readers", "sites", "unhidden_star_readers"]
