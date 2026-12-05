"""H5's owner-copy comparison of exam pools with and without the difficulty label's strata: read-only, counts only.

    uv run python scripts/exam_pool_strata_compare.py <vault copy> [--out <report.json>]

Run it on a backup-API copy of a vault (``learnloop.db.copies.copy_tree_with_databases``), never on a live one (a
path under ``~/learnloop-vaults`` or ``~/learnloop-retired`` is refused). The vault is loaded without its
environment; the copy's databases are hashed before and after, and a change fails the run. It prints one JSON object
of counts: no id, no item text.

For each active goal, in goal-id order, it takes the candidates ``reserve_exam_pool`` would consider today (the
goal's own standing reservation counted as reservable, as a re-reservation after its release would see it; other
goals' reservations excluded) and runs the reservation's selection twice over them: with the label strata in the
ties (the predecessor of mvp-0.84) and without (mvp-0.84 and later). Nothing is reserved, released or withdrawn: a
standing pool's exposed items are not withdrawn here as the live call would. For each goal it reports the requested
size, the candidate count, the standing pool's size, each selection's size and its spread over the label strata
(``low``/``mid``/``high``/``unknown``, read here only to measure the spread), how many items the two share, and
whether they differ.

Zero model calls; nothing is written.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

REPORT_VERSION = "exam_pool_strata_compare_v1"


def _refuse_live_vault(root: Path) -> None:
    home = Path.home()
    for name in ("learnloop-vaults", "learnloop-retired"):
        try:
            root.resolve().relative_to((home / name).resolve())
        except ValueError:
            continue
        raise SystemExit(f"refusing a live vault under ~/{name}: run on a backup-API copy")


def _digests(root: Path) -> dict[str, str]:
    """SHA-256 of each database file and its ``-wal`` (an open may create an empty one); ``-shm`` left out."""

    from learnloop.db.copies import is_companion_file_name, is_database_file_name

    out: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or is_companion_file_name(path.name) or not is_database_file_name(path.name):
            continue
        digest = hashlib.sha256()
        for part in (path, path.with_name(path.name + "-wal")):
            if part.is_file():
                digest.update(part.read_bytes())
        out[str(path.relative_to(root))] = digest.hexdigest()
    return out


def _spread(vault: Any, item_ids: Sequence[str]) -> dict[str, int]:
    from learnloop.goals.exam_pool import _difficulty_stratum

    return dict(sorted(Counter(_difficulty_stratum(vault.practice_items[item]) for item in item_ids).items()))


def goal_comparison(vault: Any, repository: Any, goal: Any) -> dict[str, Any]:
    from learnloop.goals import exam_pool as pool
    from learnloop.goals.goal_projection import resolve_goal_scope

    requested = int(goal.exam.item_count)
    standing = {str(row["practice_item_id"]) for row in repository.reserved_exam_pool_items(goal.id)}
    scope = resolve_goal_scope(vault, goal, repository)
    # Each arm's candidates carry what its selection reads: the label stratum, or none.
    with_strata = [c.item_id for c in pool._select(pool._candidates(vault, repository, scope, standing, stratify=True),
                                                   requested, stratify=True)]
    candidates = pool._candidates(vault, repository, scope, standing, stratify=False)
    without = [c.item_id for c in pool._select(candidates, requested, stratify=False)]
    return {
        "requested": requested,
        "candidates": len(candidates),
        "standing_pool": len(standing),
        "with_strata": {"size": len(with_strata), "by_stratum": _spread(vault, with_strata)},
        "without_strata": {"size": len(without), "by_stratum": _spread(vault, without)},
        "shared": len(set(with_strata) & set(without)),
        "differ": set(with_strata) != set(without),
    }


def compare(vault_copy: Path) -> dict[str, Any]:
    from learnloop.db.repositories import Repository
    from learnloop.vault.loader import load_vault
    from learnloop.vault.paths import VaultPaths

    vault_copy = Path(vault_copy).resolve()
    _refuse_live_vault(vault_copy)
    before = _digests(vault_copy)
    vault = load_vault(vault_copy, load_environment=False)
    # Attached read-only and unmigrated: a write anywhere in the comparison fails instead of touching the copy.
    repository = Repository.attach(VaultPaths(vault.root, vault.config).sqlite_path, read_only=True)
    goals = [goal for goal in sorted(vault.goals, key=lambda goal: goal.id) if goal.status == "active"]
    per_goal = [goal_comparison(vault, repository, goal) for goal in goals]
    totals = {arm: Counter() for arm in ("with_strata", "without_strata")}
    for entry in per_goal:
        for arm, counts in totals.items():
            counts.update(entry[arm]["by_stratum"])
    report = {
        "version": REPORT_VERSION,
        "algorithm_version": vault.config.algorithms.algorithm_version,
        "active_goals": len(goals),
        "goals_differing": sum(entry["differ"] for entry in per_goal),
        "by_stratum": {arm: dict(sorted(counts.items())) for arm, counts in totals.items()},
        "per_goal": per_goal,
    }
    after = _digests(vault_copy)
    if after != before:
        raise RuntimeError("the copy's databases changed during a read-only comparison")
    report["input_databases_unchanged"] = True
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("vault_copy", type=Path, help="a backup-API copy of a vault (never a live vault)")
    parser.add_argument("--out", type=Path, default=None, help="also write the JSON here (outside the copy)")
    args = parser.parse_args(argv)
    if args.out is not None:
        try:
            args.out.resolve().relative_to(args.vault_copy.resolve())
        except ValueError:
            pass
        else:
            raise SystemExit("--out must be outside the vault copy: the input is never written")
    report = compare(args.vault_copy)
    text = json.dumps(report, indent=1, sort_keys=True)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
