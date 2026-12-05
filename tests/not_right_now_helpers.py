"""Shared by the "Not right now" tests: the sidecar call, the clock, a check on an item, and the vault's stored rows."""

from __future__ import annotations

from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

import learnloop.clock as clock_module
import learnloop_sidecar.handlers  # noqa: F401 -- populate METHOD_REGISTRY
from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.registry import METHOD_REGISTRY

DAY1 = datetime(2026, 10, 12, 9, 0, tzinfo=UTC)
ITEMS = {"lo_extra": [("pi_extra_1", 2.0), ("pi_extra_2", 2.0)]}


def call(ctx: SidecarContext, name: str, params: dict):
    spec = METHOD_REGISTRY[name]
    return spec.handler(ctx, spec.params_model.model_validate(params))


def sidecar(root: Path) -> SidecarContext:
    ctx = SidecarContext()
    ctx.load(root)
    ctx.grading_provider_override = "manual"
    return ctx


def at(monkeypatch, moment: datetime) -> None:
    monkeypatch.setattr(clock_module.SystemClock, "now", lambda _self: moment)


def iso(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def check_on(root: Path, item_id: str, *, kind: str = "certification_cold_probe", due: datetime,
             expires: datetime, learning_object_id: str = "lo_extra") -> str:
    """An open cold check selecting ``item_id``: due from ``due``, its window closing at ``expires``."""

    task = Repository(root / "state.sqlite").create_followup_task(
        kind=kind, case_kind="certification" if kind == "certification_cold_probe" else "misconception",
        case_ref=f"case_{kind}_{item_id}", not_before=iso(due), selected_item_id=item_id, expires_at=iso(expires),
        learning_object_id=learning_object_id,
    )
    return str(task["id"])


def task_status(root: Path, task_id: str) -> str:
    with closing(connect(root / "state.sqlite", read_only=True)) as connection:
        return str(connection.execute("SELECT status FROM followup_tasks WHERE id = ?", (task_id,)).fetchone()[0])


def stored_rows(root: Path) -> dict[str, list[tuple]]:
    """Every table's rows, every value: equal before and after an action that wrote nothing (a row count misses an
    update in place)."""

    with closing(connect(root / "state.sqlite", read_only=True)) as connection:
        tables = [str(row[0]) for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        return {table: sorted((tuple(row) for row in connection.execute(f'SELECT * FROM "{table}"')), key=repr)
                for table in tables}


def queue_ids(ctx: SidecarContext, session_id: str) -> list[str]:
    queue = call(ctx, "get_today_queue", {"sessionId": session_id})
    return [item["practiceItemId"] for section in queue["sections"] for item in section["items"]]


def later(moment: datetime, **delta: float) -> datetime:
    return moment + timedelta(**delta)


def freeze_and_display(ctx: SidecarContext, session_id: str, *, item_id: str = "pi_extra_1", answer: str = "my answer",
                       key: str = "sub_1", explanation: str | None = None) -> None:
    """A plain self-grade freezes the draft's trace (with its volunteered line, if any), then shows its key (the
    display's reveal row is written)."""

    call(ctx, "save_practice_draft", {"sessionId": session_id, "practiceItemId": item_id, "answerMd": answer,
                                      "submissionId": key})
    disclosure = {"sessionId": session_id, "practiceItemId": item_id, "submissionId": key, "answerMd": answer,
                  **({"explanationMd": explanation} if explanation is not None else {})}
    call(ctx, "record_self_grade_disclosure", disclosure)
    call(ctx, "record_self_grade_disclosure", {**disclosure, "displayId": "display_1"})


def submitted(repository: Repository, item_id: str, at: datetime, *, key: str, trace: str,
              learning_object_id: str = "lo_extra"):
    """Submit's eligibility decision for this answer (read only: nothing is submitted)."""

    from learnloop.attempts.attempts import submit_eligibility_inputs
    from learnloop.serve_eligibility import SUBMIT, decide

    return decide(submit_eligibility_inputs(repository, item_id, at=iso(at), learning_object_id=learning_object_id,
                                            submission_id=key, learner_answer_md=trace), SUBMIT)


def not_before(root: Path, task_id: str) -> str:
    return str(Repository(root / "state.sqlite").followup_task(task_id)["not_before"])
