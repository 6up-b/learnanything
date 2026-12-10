"""Rebuild the same recorded history with a base export's code and with this checkout's, and compare every table.

    python scripts/rebuild_against_base.py --base-export DIR [--work DIR]

DIR is a ``git archive`` export of the base commit's ``src`` and ``migrations`` (no ``.git``: a checkout could hold the
change under test). The history is built once, with this checkout's code, in vaults at ``--tag`` (default the base's
latest tag, ``mvp-0.84``): the serve ``_x1_history`` builds (a plain self-grade's key shown, the session's due cold
check served and the frozen answer submitted) and the own-disclosure scenario (the same on a repair's cold retry with an
intervention before it). Each vault is copied twice with the backup API; one copy is rebuilt
(``rebuild_all_derived_state``) by a process importing the export's ``learnloop``, the other by one importing this
checkout's, both with the clock frozen at one instant. Every table of the two copies is then compared row for row, every
value but the surrogate ids the rebuild mints (aliased by order): a difference is printed and the exit status is 1.
Read-only toward everything but ``--work`` (a scratch directory, default a temporary one). No model call.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import subprocess
import sys
import tempfile
from datetime import timedelta
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

#: Run in each rebuilding process: the clock frozen (a rebuild stamps what it writes), then one whole-vault rebuild.
REBUILD = """
import sys
from datetime import datetime, timezone
import learnloop.clock as clock
clock.SystemClock.now = lambda self: datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
import learnloop
assert learnloop.__file__.startswith(sys.argv[2]), (learnloop.__file__, sys.argv[2])
from learnloop.db.repositories import Repository
from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state
from learnloop.vault.loader import load_vault
from learnloop.vault.paths import VaultPaths
from pathlib import Path
vault = load_vault(Path(sys.argv[1]))
repository = Repository(VaultPaths(vault.root, vault.config).sqlite_path)
rebuild_all_derived_state(vault, repository)
"""


def _x1_history(root: Path, tag: str, set_now) -> Path:
    from tests.helpers import create_daily_plan_vault
    from tests.ih2_lessons_compete_helpers import NO_CHECKS
    from tests.not_right_now_helpers import DAY1, ITEMS, call, check_on, freeze_and_display, later, sidecar

    from learnloop.clock import FrozenClock
    from learnloop.instructional.interventions import record_need_served

    set_now(DAY1)
    paths = create_daily_plan_vault(root, learning_objects=ITEMS, plan_toml=NO_CHECKS, version=tag)
    ctx = sidecar(paths.root)
    # An intervention on the item a day before: its outcome reads the display (a replayed projection).
    vault, repository = ctx.require_vault()
    record_need_served(vault, repository, {"id": "need-x1", "learning_object_id": "lo_extra"},
                       practice_item_id="pi_extra_1", clock=FrozenClock(DAY1 - timedelta(days=1)))
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    check_on(paths.root, "pi_extra_1", kind="cold_retry", due=later(DAY1, hours=-1), expires=later(DAY1, hours=6))
    freeze_and_display(ctx, session_id)
    call(ctx, "get_practice_item", {"practiceItemId": "pi_extra_1", "sessionId": session_id})
    call(ctx, "submit_attempt", {"sessionId": session_id, "practiceItemId": "pi_extra_1", "answerMd": "my answer",
                                 "attemptType": "independent_attempt", "submissionId": "sub_1",
                                 "selfGrade": {"criterionPoints": {}, "confidence": 3}})
    return paths.root


def _repair_history(root: Path, tag: str, set_now) -> Path:
    from tests.not_right_now_helpers import call, freeze_and_display
    from tests.own_disclosure_helpers import ANSWER, SELF_GRADE, repair_scenario

    scenario = repair_scenario(root, tag, set_now)
    freeze_and_display(scenario.ctx, scenario.session_id, item_id=scenario.item_id, answer=ANSWER)
    call(scenario.ctx, "get_practice_item", {"practiceItemId": scenario.item_id, "sessionId": scenario.session_id})
    call(scenario.ctx, "submit_attempt", {"sessionId": scenario.session_id, "practiceItemId": scenario.item_id,
                                          "answerMd": ANSWER, "attemptType": "independent_attempt",
                                          "submissionId": "sub_1", "latencySeconds": 60, "selfGrade": SELF_GRADE})
    return scenario.root


#: A ULID, the shape of every surrogate id this code mints.
ULID = re.compile(r"\b[0-9A-HJKMNP-TV-Z]{26}\b")


def _rows(sqlite_path: Path) -> dict[str, list[str]]:
    with closing(sqlite3.connect(f"file:{sqlite_path}?mode=ro", uri=True)) as connection:
        names = [str(row[0]) for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        return {name: [json.dumps(list(row), default=repr) for row in connection.execute(f'SELECT * FROM "{name}"')]
                for name in names}


def _tables(sqlite_path: Path, recorded: set[str]) -> dict[str, list[str]]:
    """Every table's rows, every value, except the surrogate ids the rebuild itself mints (a ULID that is in no table
    of the recorded history): each is named by the order it first appears in, over the tables in name order and their
    rows sorted with those ids blanked, so two rebuilds that mint the same rows linked the same way read the same."""

    tables = _rows(sqlite_path)
    aliases: dict[str, str] = {}
    out: dict[str, list[str]] = {}
    for name in sorted(tables):
        ordered = sorted(tables[name], key=lambda row: ULID.sub(lambda m: m.group(0) if m.group(0) in recorded
                                                                else "<minted>", row))
        for row in ordered:
            for token in ULID.findall(row):
                if token not in recorded:
                    aliases.setdefault(token, f"<minted {len(aliases)}>")
        out[name] = sorted(ULID.sub(lambda m: aliases.get(m.group(0), m.group(0)), row) for row in ordered)
    return out


def _rebuilt(snapshot: Path, work: Path, label: str, src: Path, recorded: set[str]) -> dict[str, list[str]]:
    from learnloop.db.copies import copy_tree_with_databases

    copy = work / label
    copy_tree_with_databases(snapshot, copy)
    subprocess.run([sys.executable, "-c", REBUILD, str(copy), str(src)], check=True,
                   env={"PYTHONPATH": str(src), "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"})
    return _tables(next(copy.rglob("state.sqlite")), recorded)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-export", type=Path, required=True)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--tag", default="mvp-0.84")
    args = parser.parse_args(argv)
    export = args.base_export.resolve()
    if (export / ".git").exists() or not (export / "src" / "learnloop").is_dir():
        raise SystemExit(f"{export} is not a source export (a checkout has .git; an export has src/learnloop)")
    import learnloop.clock as clock

    def set_now(moment) -> None:
        clock.SystemClock.now = lambda self: moment

    work = args.work or Path(tempfile.mkdtemp(prefix="rebuild-against-base-"))
    differs = 0
    for name, build in (("x1_serve", _x1_history), ("own_disclosure_repair", _repair_history)):
        vault = build(work / name / "history", args.tag, set_now)
        # One snapshot, copied twice: the history's own background work (a sidecar's post-attempt workflow) may still
        # be writing to it while the copies are made.
        from learnloop.db.copies import copy_tree_with_databases

        snapshot = work / name / "snapshot"
        copy_tree_with_databases(vault, snapshot)
        recorded = {token for rows in _rows(next(snapshot.rglob("state.sqlite"))).values()
                    for row in rows for token in ULID.findall(row)}
        base = _rebuilt(snapshot, work / name, "base", export / "src", recorded)
        head = _rebuilt(snapshot, work / name, "head", ROOT / "src", recorded)
        moved = sorted(table for table in set(base) | set(head) if base.get(table) != head.get(table))
        rows = sum(len(rows) for rows in head.values())
        print(f"{name}: {len(head)} tables, {rows} rows; differing tables: {moved or 'none'}")
        for table in moved:
            only_base = sorted(set(base.get(table, [])) - set(head.get(table, [])))
            only_head = sorted(set(head.get(table, [])) - set(base.get(table, [])))
            print(f"  {table}: base only {only_base[:3]}, head only {only_head[:3]}")
        differs += len(moved)
    print(f"work: {work}")
    return 1 if differs else 0


if __name__ == "__main__":
    raise SystemExit(main())
