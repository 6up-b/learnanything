"""The reveal adjudication's agreement report: the word count beside the Decider's verdict on judged displays.

Run as ``python scripts/reveal_verdict_agreement.py COPY [--json OUT]`` on a backup-API copy of a vault in rollback
mode. It opens the copy's database read-only and immutable (nothing is written, no companion file is created), asks
no model, and prints aggregate counts only: no id, text, quote, path or timestamp leaves it.

What it counts, over the displays judged so far (``reveal_verdicts``):

* statuses: how many verdicts, and how many "no answer" by kind;
* the two tiers, each as a two-by-two of the count against the verdict: "any part shown" (any ledger row of the
  display against a verdict that gave the answer away or fully revealed a criterion) and "the answer given" (the
  display's rows summing to the auto-prime cutoff against a verdict that gave the answer away or fully revealed every
  criterion it judged), and the 0.8 flag against ``gave_away_answer``;
* verdicts whose only finding is a partly revealed criterion (recorded, deciding nothing);
* timing: seconds from display to stored verdict and the request's own latency (median and 90th percentile);
* late verdicts: not known to the next attempt on the item (above its recorded watermark), and how many of those
  would have decided that attempt differently from the count;
* the Decider's receipts for the judgment: calls, tokens and cost as recorded.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import statistics
import sys
from collections import Counter
from contextlib import closing
from datetime import datetime
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

LIVE_PARTS = {"learnloop-vaults", "learnloop-retired", "learnloop-books", "learnloop-vault-notebooks"}


def _database(copy: Path) -> Path:
    from learnloop.config import load_config

    if any(part in LIVE_PARTS for part in copy.resolve().parts):
        raise SystemExit("refusing a live vault location; run on a backup-API copy")
    if (copy / ".git").exists():
        raise SystemExit("the input must be a vault copy, not a checkout")
    config = load_config(copy / "learnloop.toml", load_environment=False)
    database = (copy / config.storage.sqlite_path).resolve()
    if not database.is_relative_to(copy.resolve()) or not database.is_file():
        raise SystemExit("the database must exist inside the copy")
    if any(database.with_name(database.name + suffix).exists() for suffix in ("-wal", "-journal")):
        raise SystemExit("the copy must be quiescent and in rollback mode (no -wal or -journal beside it)")
    with database.open("rb") as handle:
        header = handle.read(20)
    if header[:16] != b"SQLite format 3\x00" or header[18:20] != b"\x01\x01":
        raise SystemExit("the copy must be in rollback mode (journal_mode=DELETE)")
    return database


def _instant(value: str) -> datetime:
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def _spread(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"n": 0, "median": None, "p90": None}
    ordered = sorted(values)
    return {"n": len(ordered), "median": round(statistics.median(ordered), 3),
            "p90": round(ordered[min(len(ordered) - 1, int(0.9 * len(ordered)))], 3)}


def _table(pairs: list[tuple[bool, bool]]) -> dict[str, int]:
    counts = Counter(pairs)
    return {"both_no": counts[(False, False)], "both_yes": counts[(True, True)],
            "count_yes_verdict_no": counts[(True, False)], "count_no_verdict_yes": counts[(False, True)]}


def report(connection: sqlite3.Connection) -> dict:
    from learnloop.serve_eligibility import AUTO_PRIME_REVEAL_THRESHOLD

    if not connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'reveal_verdicts'").fetchone():
        return {"verdicts": 0, "note": "this copy predates the reveal verdicts"}
    connection.row_factory = sqlite3.Row
    verdicts = [dict(row) for row in connection.execute("SELECT * FROM reveal_verdicts")]
    statuses = Counter(row["status"] for row in verdicts)
    any_tier, given_tier, flag_tier = [], [], []
    partial_only = 0
    to_verdict, latency, late, late_flips = [], [], 0, 0
    for row in verdicts:
        to_verdict.append((_instant(row["known_at"]) - _instant(row["displayed_at"])).total_seconds())
        if row["latency_ms"] is not None:
            latency.append(row["latency_ms"] / 1000)
        if row["status"] != "ok":
            continue
        criteria = json.loads(row["criteria_json"] or "[]")
        revealed = [entry for entry in criteria if entry.get("revealed") == "true"]
        partly = [entry for entry in criteria if entry.get("revealed") == "partial"]
        gave = bool(row["gave_away_answer"])
        amounts = [float(amount) for (amount,) in connection.execute(
            "SELECT amount FROM reveal_events WHERE question_event_id = ? AND practice_item_id = ?",
            (row["display_id"], row["practice_item_id"]))]
        event = connection.execute("SELECT leak_suspected FROM question_events WHERE id = ?",
                                   (row["display_id"],)).fetchone()
        count_given = sum(amounts) >= AUTO_PRIME_REVEAL_THRESHOLD
        verdict_given = gave or (bool(criteria) and len(revealed) == len(criteria))
        any_tier.append((bool(amounts), bool(row["shows_any"])))
        given_tier.append((count_given, verdict_given))
        flag_tier.append((bool(event["leak_suspected"]) if event is not None else False, gave))
        if partly and not revealed and not gave:
            partial_only += 1
        # Late: the next attempt on the item (in the display's window) recorded knowing fewer verdicts than this one.
        following = connection.execute(
            "SELECT 1 FROM practice_attempts a WHERE a.practice_item_id = ? AND a.created_at >= ? "
            "AND COALESCE((SELECT w.watermark FROM reveal_watermarks w WHERE w.owner_kind = 'attempt' "
            "AND w.owner_id = a.id), 0) < ? LIMIT 1",
            (row["practice_item_id"], row["displayed_at"], row["seq"])).fetchone()
        if following is not None:
            late += 1
            late_flips += count_given != verdict_given
    receipts = connection.execute(
        "SELECT COUNT(*), COALESCE(SUM(input_tokens), 0), COALESCE(SUM(output_tokens), 0), SUM(cost), "
        "SUM(CASE WHEN cost IS NULL THEN 1 ELSE 0 END) FROM model_call_receipts WHERE owner_kind = 'reveal_judgment'"
    ).fetchone()
    return {
        "verdicts": len(verdicts),
        "statuses": dict(sorted(statuses.items())),
        "no_answer_share": round(1 - statuses["ok"] / len(verdicts), 4) if verdicts else None,
        "any_part_shown": _table(any_tier),
        "answer_given": _table(given_tier),
        "flag_0_8_vs_gave_away": _table(flag_tier),
        "partly_revealed_only": partial_only,
        "seconds_display_to_verdict": _spread(to_verdict),
        "seconds_request": _spread(latency),
        "late_verdicts": {"after_the_next_submit": late, "would_have_decided_it_otherwise": late_flips},
        "receipts": {"calls": receipts[0], "input_tokens": receipts[1], "output_tokens": receipts[2],
                     "cost_usd": round(receipts[3], 6) if receipts[3] is not None else None,
                     "calls_without_cost": receipts[4]},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("copy", type=Path, help="a backup-API copy of a vault, in rollback mode")
    parser.add_argument("--json", type=Path, help="also write the counts to this new file (outside the copy)")
    args = parser.parse_args(argv)
    database = _database(args.copy)
    with closing(sqlite3.connect(f"file:{database}?mode=ro&immutable=1", uri=True)) as connection:
        counts = report(connection)
    text = json.dumps(counts, indent=2, sort_keys=True)
    print(text)
    if args.json is not None:
        out = args.json.resolve()
        if out.is_relative_to(args.copy.resolve()) or out.exists():
            raise SystemExit("--json must be a new file outside the copy")
        out.write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
