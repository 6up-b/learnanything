"""Teacher TE6: a sealed delayed check's question, key and rubric reach no reader before its serve (spec_teacher_v2 §7.2).

The proof is by construction, and this walk checks it end to end. A generated question is sealed
(``db.stores.lesson_delayed_sealed``); ``tests/test_lesson_delayed_sealed_census.py`` shows only its author, its
screen and its serve step read the content. Here a check is written with a sentinel in its question, its key and its
rubric, screened and made ready, and then, before its date: the sentinel is in no file of the vault and in no table but
the sealed store (every item reader reads one or the other), and every reader the review named returns nothing that
carries it, and sends nothing that carries it to a model: tutor Q&A (on the same LO and by the sealed id), the
teacher's prompts, adaptive difficulty's protection pass, feature audit and slot pool, search (find_practice, search
everything, the inspector), the facet dossiers (what is embedded), the dataset export (rendered artifacts; its snapshot
carries the sealed table, as a backup must), the learning context and the authors' reserved questions, MCP's tools,
and the phone host's methods. A failure names every reader that saw it.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

import anyio
import pytest

from learnloop.scheduling import lesson_delayed as LD
from tests.teacher_fakes import close_turn, landed_turn, plan_turn
from tests.teacher_te6_helpers import (
    QUESTION, DelayedAuthor, DelayedLesson, answer_check, due_clock, force_arm, is_sealed, serve_today,
)

SENTINELS = ("ZQSEALEDQUESTION", "ZQSEALEDKEY", "ZQSEALEDRUBRIC")


class SentinelAuthor(DelayedAuthor):
    """FG1's author writing a question whose stem, key and rubric each carry a sentinel."""

    def run_followup_probe_authoring(self, context: Any) -> Any:
        authored = super().run_followup_probe_authoring(context)
        return authored.model_copy(update={
            "prompt_md": f"{authored.prompt_md} ZQSEALEDQUESTION",
            "expected_answer_md": f"ZQSEALEDKEY {authored.expected_answer_md}",
            "criteria": [criterion.model_copy(update={"description": f"ZQSEALEDRUBRIC {criterion.description}"})
                         for criterion in authored.criteria],
        })


class RecordingModel:
    """Every structured role: records the prompt and stops the request there."""

    provider_name = "walk_recording_model"
    provider_type = "fake"
    model = "walk-recording"

    def __init__(self) -> None:
        self.prompts: list[str] = []

    def supports(self, capability: str) -> bool:
        return True

    def complete(self, request: Any) -> Any:
        self.prompts.append(str(getattr(request, "prompt", request)))
        raise ModelStopped


class ModelStopped(Exception):
    pass


def _carries(value: Any) -> list[str]:
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    return [sentinel for sentinel in SENTINELS if sentinel in text]


@pytest.fixture
def sealed(tmp_path, monkeypatch):
    """A closed lesson whose generated check is ready and sealed, its date still ahead."""

    force_arm(monkeypatch, "generated")
    lesson = DelayedLesson(tmp_path, [plan_turn], author=SentinelAuthor())
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.run_jobs()
    # The lesson goes on after the question was written, and closes: the teacher's turns come after the seal.
    lesson.act("reply", {"text": "and the next part?"}, turns=[{"message": "Good. One more idea before we stop."}])
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    assert LD.READY in check.events and is_sealed(lesson, check.item_id)
    # The walk happens before the check's date: the serve step (the only one that publishes) reads this instant.
    before = due_clock(check, -1).now().isoformat().replace("+00:00", "Z")
    monkeypatch.setattr("learnloop.scheduling.lesson_delayed_serve.utc_now_iso", lambda clock=None: before)
    with lesson.repository.connection() as connection:
        sealed_text = json.dumps([list(row) for row in connection.execute("SELECT * FROM lesson_delayed_sealed")])
    assert set(_carries(sealed_text)) == set(SENTINELS)
    return lesson, check


def _storage(lesson: DelayedLesson) -> dict[str, list[str]]:
    seen: dict[str, list[str]] = {}
    for path in sorted(lesson.paths.root.rglob("*")):
        if path.is_file() and not path.name.startswith("state.sqlite"):
            found = _carries(path.read_bytes().decode("utf-8", errors="ignore"))
            if found:
                seen[f"file {path.relative_to(lesson.paths.root)}"] = found
    with lesson.repository.connection() as connection:
        tables = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
        for table in tables:
            if table == "lesson_delayed_sealed":
                continue
            found = _carries([list(row) for row in connection.execute(f'SELECT * FROM "{table}"')])
            if found:
                seen[f"table {table}"] = found
    return seen


def _sidecar(lesson: DelayedLesson) -> Any:
    from learnloop_sidecar.context import SidecarContext

    ctx = SidecarContext()
    ctx.load(lesson.paths.root, maintenance=False)
    return ctx


def _call(ctx: Any, name: str, params: dict[str, Any], *, phone: bool) -> Any:
    import learnloop_sidecar.handlers  # noqa: F401 - registers every method
    from learnloop_sidecar.registry import METHOD_REGISTRY
    from learnloop_sidecar.request_origin import RequestOrigin

    spec = METHOD_REGISTRY[name]
    if not phone:
        return spec.handler(ctx, spec.params_model.model_validate(params))
    with ctx.acting_as(RequestOrigin(device_id="walk-phone", phone_reader=True)):
        return spec.handler(ctx, spec.params_model.model_validate(params))


def _sidecar_readers(lesson: DelayedLesson, item_id: str, seen: dict[str, list[str]]) -> set[str]:
    """The desktop's and the phone host's methods (one registry): Today, the plan, search, the inspector, export,
    the item doors by the sealed id, and tutor Q&A with a recording model."""

    from learnloop_sidecar.errors import SidecarError

    ctx = _sidecar(lesson)
    model = RecordingModel()
    calls: list[tuple[str, dict[str, Any]]] = [
        ("get_today_queue", {}), ("get_daily_plan", {}), ("get_today_headline", {}), ("list_question_queue", {}),
        ("find_practice", {"query": "stretch eigenvector factor"}), ("find_practice", {"query": "zqsealedquestion"}),
        ("search.everything", {"query": "stretch"}), ("search.everything", {"query": "zqsealedkey"}),
        ("inspect_entity", {"id": item_id}), ("inspect_entity", {"id": "kestrel"}), ("export_claims", {}),
        ("get_practice_item", {"practice_item_id": item_id}), ("open_queue_item", {"practice_item_id": item_id}),
        ("practice.as_printed", {"practice_item_id": item_id}),
        ("ask_tutor_question", {"context": "practice", "practice_item_id": "pi_eig_1",
                                "question": "Which vector does it stretch?"}),
        ("ask_tutor_question", {"context": "practice", "practice_item_id": item_id,
                                "question": "What is the answer?"}),
    ]
    answered: set[str] = set()
    with mock.patch("learnloop_sidecar.handlers.tutor_qa.ready_tutor_qa_provider",
                    lambda vault: ("walk", SimpleNamespace(ready=True), model)):
        for phone in (False, True):
            for name, params in calls:
                try:
                    result = _call(ctx, name, params, phone=phone)
                except (SidecarError, ModelStopped, LookupError):
                    continue
                answered.add(name)
                found = _carries(result)
                if found:
                    seen[f"{'phone' if phone else 'desktop'} {name} {params}"] = found
    if _carries(model.prompts):
        seen["tutor Q&A prompts"] = _carries(model.prompts)
    # The tutor was reached (on the LO's other item), so its prompt was read, not skipped.
    if model.prompts:
        answered.add("tutor prompt")
    return answered


def _model_and_ad_readers(lesson: DelayedLesson, item_id: str, seen: dict[str, list[str]], tmp_path: Path) -> None:
    from learnloop.adaptive_difficulty.background import prepare_items
    from learnloop.adaptive_difficulty.outside import Clients
    from learnloop.adaptive_difficulty.protection import protection
    from learnloop.content.authoring.practice_leakage import reserved_questions
    from learnloop.learner_context import ContextLimits, learning_context
    from learnloop.learner_protection import withheld_items
    from learnloop.practice_index.dossiers import build_plans
    from learnloop.scheduling.scheduler import read_due_queue
    from learnloop.substrate.dataset import export_dataset

    vault, repository = lesson.vault(), lesson.repository
    model = RecordingModel()
    readers = {
        "teacher prompts": lambda: lesson.fake.all_prompts(),
        "learning context": lambda: learning_context(vault, repository, learning_object_ids=["lo_eigen"],
                                                     limits=ContextLimits(traces=200)),
        "withheld items": lambda: dict(withheld_items(vault, repository).reasons),
        "reserved questions": lambda: reserved_questions(vault, repository, withheld_items(vault, repository)),
        "AD protection": lambda: sorted(protection(vault, repository).ids),
        "AD feature audit": lambda: prepare_items(vault, repository, [*vault.practice_items, item_id],
                                                  clients=Clients(llm=model, decider=model)),
        "AD slot pool (the plan's queue)": lambda: [s.practice_item_id for s in read_due_queue(vault, repository)],
        "facet dossiers (embedded text)": lambda: [plan.__dict__ for plan in build_plans(vault, repository)],
    }
    for name, read in readers.items():
        try:
            found = _carries(read())
        except ModelStopped:
            found = []
        if found:
            seen[name] = found
    if _carries(model.prompts):
        seen["AD model prompts"] = _carries(model.prompts)
    out = tmp_path / "export"
    export_dataset(lesson.repository.sqlite_path, out)
    for path in sorted(out.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix in {".sqlite", ".db"}:
            # The snapshot travels with the export as a backup: the sealed table goes with it, and nothing else holds
            # the question.
            import sqlite3
            from contextlib import closing

            with closing(sqlite3.connect(f"file:{path}?mode=ro", uri=True)) as connection:
                tables = [r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
                for table in tables:
                    if table != "lesson_delayed_sealed" and _carries(
                            [list(row) for row in connection.execute(f'SELECT * FROM "{table}"')]):
                        seen[f"export snapshot table {table}"] = SENTINELS[:1]
            continue
        found = _carries(path.read_bytes().decode("utf-8", errors="ignore"))
        if found:
            seen[f"export {path.relative_to(out)}"] = found


def _mcp_readers(lesson: DelayedLesson, seen: dict[str, list[str]]) -> set[str]:
    from mcp import Client

    from learnloop.remote.runtime import RemoteRuntime
    from learnloop_mcp.server import build_server

    server = build_server(RemoteRuntime.attach(lesson.paths.root, load_environment=False))
    calls = [("status", {}), ("today", {}), ("progress", {}), ("library", {"query": "stretch"}),
             ("learning_context", {"learning_object_ids": ["lo_eigen"]})]

    async def main() -> list[Any]:
        out = []
        async with Client(server) as client:
            for name, arguments in calls:
                try:
                    out.append((name, await client.call_tool(name, arguments)))
                except Exception as error:  # noqa: BLE001 - a refusal shows nothing either
                    out.append((name, repr(error)))
        return out

    answered = set()
    for name, result in anyio.run(main):
        if not isinstance(result, str):
            answered.add(name)
        found = _carries(repr(result))
        if found:
            seen[f"MCP {name}"] = found
    return answered


def test_a_sealed_checks_question_key_and_rubric_reach_no_reader(sealed, tmp_path, monkeypatch):
    lesson, check = sealed
    seen = _storage(lesson)
    answered = _sidecar_readers(lesson, check.item_id, seen)
    _model_and_ad_readers(lesson, check.item_id, seen, tmp_path)
    mcp = _mcp_readers(lesson, seen)
    assert not seen, f"the sealed question reached: {seen}"
    # Each reader answered (a reader that raised would have shown nothing and proved nothing).
    assert {"get_today_queue", "get_daily_plan", "find_practice", "search.everything", "inspect_entity",
            "export_claims", "tutor prompt"} <= answered, answered
    assert {"today", "progress", "learning_context"} <= mcp, mcp
    # Nothing published it on the way: the walk's serving builds ran before its date.
    assert is_sealed(lesson, check.item_id) and LD.SERVED not in lesson.check().events
    # The author's default question body is in it too, and reaches nothing either.
    assert not any(QUESTION in prompt for prompt in lesson.fake.all_prompts())
    # The walk is not blind: once served and answered, its feedback (the inspector) shows the key.
    monkeypatch.undo()
    serve_today(lesson, due_clock(check))
    answer_check(lesson, check.item_id, due_clock(check))
    assert _carries(_call(_sidecar(lesson), "inspect_entity", {"id": check.item_id}, phone=False))
