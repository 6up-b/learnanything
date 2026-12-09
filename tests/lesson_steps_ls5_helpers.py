"""What tests/test_lesson_steps_ls5.py runs in another process, and the items it writes, kept beside it.

``write_item_in_child`` writes one practice item through LearnLoop's own writer from a second Python process (its own
interpreter, its own vault load): what a phone host's worker, a CLI command or another sidecar is to a lesson step.
It returns only after the child exited, so a test can place the write exactly (while a teacher's request is out, before
a view, before a step).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from tests.teacher_fakes import NOW

REPO = Path(__file__).resolve().parents[1]

CHILD = r"""
import json, sys
from pathlib import Path

from learnloop.vault.writer import upsert_practice_item

job = json.loads(sys.argv[1])
upsert_practice_item(Path(job["root"]), job["payload"])
print(json.dumps(True))
"""


def item(item_id: str, answer: str, *, lo_id: str = "lo_eigen", prompt: str | None = None) -> dict[str, Any]:
    """A short-answer item on ``lo_id`` whose answer key is ``answer`` (synthetic words no script shares)."""

    return {
        "id": item_id, "learning_object_id": lo_id, "practice_mode": "short_answer",
        "attempt_types_allowed": ["independent_attempt"], "evidence_facets": [],
        "prompt": prompt or f"State the fact recorded as {item_id}.", "expected_answer": answer, "hints": [],
        "grading_rubric": {"max_points": 4, "criteria": [
            {"id": "correctness", "points": 4, "description": "Answer matches the expected answer in substance."}]},
        "provenance": {"origin": "human", "source_refs": []}, "created_at": NOW, "updated_at": NOW,
    }


def write_item_in_child(root: Path, payload: dict[str, Any]) -> None:
    environment = dict(os.environ)
    environment["PYTHONPATH"] = os.pathsep.join([str(REPO), str(REPO / "src"), environment.get("PYTHONPATH", "")])
    done = subprocess.run([sys.executable, "-c", CHILD, json.dumps({"root": str(root), "payload": payload})],
                          capture_output=True, text=True, env=environment, cwd=str(REPO), timeout=120)
    assert done.returncode == 0, done.stderr[-4000:]


def rows(repository: Any, sql: str, params: tuple[Any, ...] = ()) -> list[tuple[Any, ...]]:
    with repository.connection() as connection:
        return [tuple(row) for row in connection.execute(sql, params).fetchall()]


def teacher_validations(repository: Any, lesson_id: str) -> list[str]:
    return [str(row[0]) for row in rows(repository, "SELECT validation FROM lesson_turns WHERE lesson_id = ? AND "
                                                    "actor = 'teacher' AND action = 'teacher_turn' ORDER BY seq",
                                        (lesson_id,))]


def reveals(repository: Any, item_id: str, lesson_id: str) -> list[tuple[Any, ...]]:
    return rows(repository, "SELECT source_kind, amount FROM reveal_events WHERE practice_item_id = ? AND basis = ? "
                            "AND amount > 0", (item_id, f"lesson:{lesson_id}"))


__all__ = ["CHILD", "REPO", "item", "reveals", "rows", "teacher_validations", "write_item_in_child"]
