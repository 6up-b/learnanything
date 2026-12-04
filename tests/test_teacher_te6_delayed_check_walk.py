"""Teacher TE6: a delayed check's question, key and rubric reach no reader until it is answered (spec_teacher_v2 §7.2).

A check is written with a sentinel in its question, its key and its rubric, screened and made ready, and walked in
three states: sealed (before its date: no item exists), published by its serve and not opened, and opened on the
desktop and not answered. In each, every reader the reviews named returns nothing carrying a sentinel and sends
nothing carrying one to a model: Today, the plan, search (find_practice, search everything, the inspector), the
dataset export's rendered files, the item doors and the content doors by the check's id (tutor Q&A, hints, the
explanation, the printed copy), the learning context, the authors' reserved questions, the teacher's prompts,
adaptive difficulty's protection, feature audit and slot pool, the facet dossiers (what is embedded), MCP's tools,
and the phone host's methods (the sidecar registry, called through its dispatcher with a phone origin). Sealed, the
sentinel is also in no vault file and no table but the seal.

Each case is tracked by its own label and origin: a case that answered is told from one refused, and the cases that
must answer are pinned, so a reader that raises proves nothing and fails the walk. Each model path has a positive
control (tutor Q&A on an ordinary item from each origin, AD's audit of an ordinary item) that must reach the model,
so a silent model path is not mistaken for a safe one. The opened state shows the question on the device that took
it (the walk is not blind), never its key or rubric, and once answered the inspector shows the key. The opened check
is also served through the practice session (which starts the approach map's background build) and worked in steps
(Check my work and help as jobs), each beside an ordinary item whose same calls reach their models.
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
STATES = ("sealed", "published", "opened")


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
    """Every structured role, on the plan's transport (AD sends nothing to an unpriced model): records the prompt
    and stops the request there."""

    provider_name = "chatgpt_plan"
    provider_type = "chatgpt_plan"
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


@pytest.fixture(params=STATES)
def walked(request, tmp_path, monkeypatch):
    """A closed lesson's generated check in the walk's state: ready and sealed with its date ahead, published by
    its serve and not opened, or opened on the desktop and not answered."""

    from learnloop.followup_serve import identity

    force_arm(monkeypatch, "generated")
    lesson = DelayedLesson(tmp_path, [plan_turn], author=SentinelAuthor())
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.run_jobs()
    # The lesson goes on after the question was written, and closes: the teacher's turns come after the seal.
    lesson.act("reply", {"text": "and the next part?"}, turns=[{"message": "Good. One more idea before we stop."}])
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    assert LD.READY in check.events and is_sealed(lesson, check.item_id)
    with lesson.repository.connection() as connection:
        sealed_text = json.dumps([list(row) for row in connection.execute("SELECT * FROM lesson_delayed_sealed")])
    assert set(_carries(sealed_text)) == set(SENTINELS)
    state = request.param
    at = due_clock(check, -1) if state == "sealed" else due_clock(check)
    if state != "sealed":
        serve_today(lesson, at)
        assert check.item_id in lesson.vault().practice_items
    if state == "opened":
        assert identity.claim_serve(lesson.repository, check.item_id, surface="desktop", presentation_id=None,
                                    clock=at).granted
    # Every build the walk makes reads this instant: before the date nothing publishes, after it nothing new.
    instant = at.now().isoformat().replace("+00:00", "Z")
    monkeypatch.setattr("learnloop.scheduling.lesson_delayed_serve.utc_now_iso", lambda clock=None: instant)
    monkeypatch.setattr("learnloop.scheduling.lesson_delayed.utc_now_iso", lambda clock=None: instant)
    return lesson, check, state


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


def _dispatch(ctx: Any, name: str, params: dict[str, Any], *, phone: bool) -> dict[str, Any]:
    """One request through the sidecar's dispatcher (the desktop's, or the phone host's with a phone origin)."""

    from learnloop_sidecar.request_origin import RequestOrigin
    from learnloop_sidecar.server import _handle

    request = {"jsonrpc": "2.0", "id": 1, "method": name, "params": params}
    if not phone:
        return _handle(ctx, request)
    with ctx.acting_as(RequestOrigin(device_id="walk-phone", phone_reader=True)):
        return _handle(ctx, request)


#: The sidecar cases, each by its label: (method, params). ``ITEM`` stands for the check's id.
ITEM = "<check>"
SIDECAR_CASES: dict[str, tuple[str, dict[str, Any]]] = {
    "today": ("get_today_queue", {}),
    "plan": ("get_daily_plan", {}),
    "headline": ("get_today_headline", {}),
    "questions": ("list_question_queue", {}),
    "find by topic": ("find_practice", {"query": "stretch eigenvector factor"}),
    "find by sentinel": ("find_practice", {"query": "zqsealedquestion"}),
    "search by topic": ("search.everything", {"query": "stretch"}),
    "search by sentinel": ("search.everything", {"query": "zqsealedkey"}),
    "inspect the check": ("inspect_entity", {"id": ITEM}),
    "inspect a word": ("inspect_entity", {"id": "kestrel"}),
    "export claims": ("export_claims", {}),
    "item read": ("get_practice_item", {"practice_item_id": ITEM}),
    "printed copy": ("practice.as_printed", {"practice_item_id": ITEM}),
    "explanation": ("explain_practice_item", {"practice_item_id": ITEM}),
    "hint": ("practice.request_hint", {"practice_item_id": ITEM, "session_id": "walk", "submission_id": "walk-1"}),
    "tutor on the check": ("ask_tutor_question", {"context": "practice", "practice_item_id": ITEM,
                                                  "question": "What is the answer?"}),
    "tutor on an ordinary item": ("ask_tutor_question", {"context": "practice", "practice_item_id": "pi_eig_1",
                                                         "question": "Which vector does it stretch?"}),
}
#: The cases that must answer (or reach the model) from each origin, so the walk is never vacuous.
MUST_ANSWER = {"today", "plan", "find by topic", "search by topic", "inspect a word", "tutor on an ordinary item"}
MUST_ANSWER_DESKTOP = MUST_ANSWER | {"headline", "questions", "export claims"}
#: The doors by the check's id, which must refuse it once it is an item (before, there is no item to open).
MUST_REFUSE_PUBLISHED = {"item read", "printed copy", "explanation", "hint", "tutor on the check"}
#: Decided (owner, Dec 4; ledger TE6-D4b): the daily plan's item preview keeps a published, unopened check's question
#: (never its key or rubric). Walked on its own below, on every surface.
PLAN_PREVIEW = ("plan", "ZQSEALEDQUESTION")


def _sidecar_readers(lesson: DelayedLesson, item_id: str, seen: dict[str, list[str]], *,
                     previews: dict[str, list[str]] | None = None) -> dict[tuple[str, str], str]:
    """Each case's outcome by (origin, label): ``answered``, ``model`` (reached the recording model) or
    ``refused:<code>``. ``previews``, when given, takes the plan's question-only hits apart from ``seen``."""

    ctx = _sidecar(lesson)
    model = RecordingModel()
    outcomes: dict[tuple[str, str], str] = {}
    with mock.patch("learnloop_sidecar.handlers.tutor_qa.ready_tutor_qa_provider",
                    lambda vault: ("walk", SimpleNamespace(ready=True), model)):
        for phone in (False, True):
            origin = "phone" if phone else "desktop"
            for label, (name, params) in SIDECAR_CASES.items():
                params = {key: (item_id if value == ITEM else value) for key, value in params.items()}
                before = len(model.prompts)
                response = _dispatch(ctx, name, params, phone=phone)
                sent = model.prompts[before:]
                if _carries(sent):
                    seen[f"{origin} {label}: model prompt"] = _carries(sent)
                if "error" in response:
                    code = ((response["error"].get("data") or {}).get("code")) or str(response["error"].get("code"))
                    outcomes[(origin, label)] = "model" if sent else f"refused:{code}"
                else:
                    outcomes[(origin, label)] = "answered"
                found = _carries(response)
                if found and previews is not None and label == PLAN_PREVIEW[0] and found == [PLAN_PREVIEW[1]]:
                    previews[origin] = found
                elif found:
                    seen[f"{origin} {label}"] = found
    return outcomes


def _model_and_ad_readers(lesson: DelayedLesson, item_id: str, seen: dict[str, list[str]], tmp_path: Path) -> int:
    """The readers outside the sidecar; returns how many prompts AD's audit sent (its positive control)."""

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
        "AD feature audit": lambda: prepare_items(vault, repository, [item_id, *vault.practice_items],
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
        # The snapshot travels with the export as a backup of the database (accepted under the proportionate bar:
        # unpacking it is going out of one's way to spoil one's own check); the rendered files carry nothing.
        if path.is_file() and path.suffix not in {".sqlite", ".db"}:
            found = _carries(path.read_bytes().decode("utf-8", errors="ignore"))
            if found:
                seen[f"export {path.relative_to(out)}"] = found
    return len(model.prompts)


def _mcp_readers(lesson: DelayedLesson, seen: dict[str, list[str]]) -> dict[str, str]:
    from mcp import Client

    from learnloop.remote.runtime import RemoteRuntime
    from learnloop_mcp.server import build_server

    server = build_server(RemoteRuntime.attach(lesson.paths.root, load_environment=False))
    calls = [("status", {}), ("today", {}), ("progress", {}), ("library", {"query": "stretch"}),
             ("learning_context", {"learning_object_ids": ["lo_eigen"]})]

    async def main() -> list[tuple[str, Any, str | None]]:
        out = []
        async with Client(server) as client:
            for name, arguments in calls:
                try:
                    out.append((name, await client.call_tool(name, arguments), None))
                except Exception as error:  # noqa: BLE001 - a refusal shows nothing either; it is not an answer
                    out.append((name, None, type(error).__name__))
        return out

    outcomes = {}
    for name, result, error in anyio.run(main):
        failed = error is not None or bool(getattr(result, "is_error", False) or getattr(result, "isError", False))
        outcomes[name] = f"error:{error or 'is_error'}" if failed else "answered"
        found = _carries(repr(result))
        if found:
            seen[f"MCP {name}"] = found
    return outcomes


def test_a_delayed_checks_question_key_and_rubric_reach_no_reader_until_answered(walked, tmp_path, monkeypatch):
    lesson, check, state = walked
    seen = _storage(lesson) if state == "sealed" else {}
    outcomes = _sidecar_readers(lesson, check.item_id, seen, previews={} if state == "published" else None)
    ad_prompts = _model_and_ad_readers(lesson, check.item_id, seen, tmp_path)
    mcp = _mcp_readers(lesson, seen)
    if state == "opened":
        # The opened check is in front of the learner on the desktop: its own door shows the question there, and
        # only there (the walk is not blind to an item door that shows it).
        shown = _dispatch(_sidecar(lesson), "open_queue_item", {"practice_item_id": check.item_id}, phone=False)
        assert "error" not in shown and "ZQSEALEDQUESTION" in json.dumps(shown), shown
        # Held for an assessment as an exam item is: its own door shows the question, never its key or rubric.
        assert not {"ZQSEALEDKEY", "ZQSEALEDRUBRIC"} & set(_carries(shown)), _carries(shown)
        other = _dispatch(_sidecar(lesson), "open_queue_item", {"practice_item_id": check.item_id}, phone=True)
        assert "error" in other and not _carries(other)
    assert not seen, f"the delayed check reached: {seen}"
    # Each case that must answer did, from each origin; a model path reached its model.
    for origin, required in (("desktop", MUST_ANSWER_DESKTOP), ("phone", MUST_ANSWER)):
        missing = {label for label in required if outcomes[(origin, label)] not in {"answered", "model"}}
        assert not missing, (origin, {label: outcomes[(origin, label)] for label in missing})
        assert outcomes[(origin, "tutor on an ordinary item")] == "model", (origin, outcomes)
        if state != "sealed":
            open_ = {label for label in MUST_REFUSE_PUBLISHED if not outcomes[(origin, label)].startswith("refused")}
            assert not open_, (origin, {label: outcomes[(origin, label)] for label in open_})
    assert ad_prompts > 0, "AD's audit of an ordinary item reached its model"
    assert {name for name, outcome in mcp.items() if outcome == "answered"} >= {"today", "progress",
                                                                                 "learning_context"}, mcp
    # Nothing published it on the way, and nothing but the walk's own opening opened it.
    if state == "sealed":
        assert is_sealed(lesson, check.item_id) and LD.SERVED not in lesson.check().events
    else:
        burns = lesson.rows("SELECT kind, surface FROM generated_probe_burns WHERE practice_item_id = ?",
                            (check.item_id,))
        assert burns == ([("served", "desktop")] if state == "opened" else [])
    # The author's default question body is in it too, and reaches nothing either.
    assert not any(QUESTION in prompt for prompt in lesson.fake.all_prompts())
    # Once served and answered, its feedback (the inspector) shows the key.
    monkeypatch.undo()
    if state == "sealed":
        serve_today(lesson, due_clock(check))
    answer_check(lesson, check.item_id, due_clock(check))
    assert _carries(_dispatch(_sidecar(lesson), "inspect_entity", {"id": check.item_id}, phone=False))


def _rows_naming(value: Any, item_id: str) -> list[dict[str, Any]]:
    """Every mapping in a response that names ``item_id`` as its practice item."""

    if isinstance(value, dict):
        own = [value] if item_id in (value.get("practice_item_id"), value.get("practiceItemId")) else []
        return own + [row for child in value.values() for row in _rows_naming(child, item_id)]
    if isinstance(value, list):
        return [row for child in value for row in _rows_naming(child, item_id)]
    return []


@pytest.mark.parametrize("walked", ["published"], indirect=True)
def test_the_plan_previews_a_published_checks_question_and_never_its_key_rubric_or_hints(walked):
    """Owner (Dec 4, ledger TE6-D4b, decided: kept): Today's plan row keeps the question preview of a published,
    unopened check (the question the learner is about to be asked), on the desktop, the phone and the terminal, and
    never shows its key, its rubric or any hint."""

    import asyncio

    from textual.app import App

    from learnloop.scheduling.scheduler import ScheduledItem
    from learnloop.tui.screens.today import PracticeCard, TodayScreen
    from learnloop.tui.state import TuiState

    lesson, check, _state = walked
    for phone in (False, True):
        plan = _dispatch(_sidecar(lesson), "get_daily_plan", {}, phone=phone)
        assert "error" not in plan, plan
        rows = _rows_naming(plan, check.item_id)
        # Its item row previews the question (its block entry names it without one).
        assert any("ZQSEALEDQUESTION" in str(row.get("promptPreview", row.get("prompt_preview"))) for row in rows), rows
        assert _carries(plan) == ["ZQSEALEDQUESTION"], (phone, _carries(plan))
        assert not [row for row in rows
                    if {"hints", "hint", "expected_answer", "expectedAnswer", "rubric"} & set(row)], rows
    vault = lesson.vault()
    item = vault.practice_items[check.item_id]
    state = TuiState(vault.root, vault, lesson.repository)
    state.queue = [ScheduledItem(item.id, item.learning_object_id, 1, {}, None, item.practice_mode, [])]

    async def card_text() -> str:
        app = App()
        async with app.run_test() as pilot:
            today = TodayScreen(state)
            await app.push_screen(today)
            await pilot.pause()
            return " ".join(str(card.render()) for card in today.query(PracticeCard))

    shown = asyncio.run(card_text())
    assert _carries(shown) == ["ZQSEALEDQUESTION"], shown


def _job_done(ctx: Any, response: dict[str, Any]) -> dict[str, Any]:
    """A help job's last state (Check my work and help run as jobs; the walk waits for each)."""

    import time

    result = response["result"]
    deadline = time.monotonic() + 30
    while result.get("state") not in {"done", "failed", "cancelled"} and time.monotonic() < deadline:
        time.sleep(0.05)
        result = _dispatch(ctx, "workbench.help_job", {"job_id": result["jobId"]}, phone=False)["result"]
    return result


@pytest.mark.parametrize("walked", ["opened"], indirect=True)
def test_an_opened_checks_sessioned_serve_and_its_steps_send_nothing_to_a_model(walked):
    """The opened check's own serve through the practice session (which starts the approach map's background build)
    shows its question and neither its key nor its rubric, and Work in Steps on it sends nothing to Check my work or
    the hint writer; the same calls on an ordinary item reach their models, so the walk is not blind to them."""

    from learnloop.hints.map_builder import wait_for_background_builds

    lesson, check, _state = walked
    ctx = _sidecar(lesson)
    maps, checks = RecordingModel(), RecordingModel()
    ctx.approach_map_client = maps
    ctx.workbench_check_client = checks
    outcomes: dict[str, dict[str, Any]] = {}
    for target in (check.item_id, "pi_eig_1"):
        session = _dispatch(ctx, "start_session", {"energy": "medium"}, phone=False)["result"]["sessionId"]
        served = _dispatch(ctx, "get_practice_item", {"practice_item_id": target, "session_id": session}, phone=False)
        assert "error" not in served, served
        wait_for_background_builds()
        opened = _dispatch(ctx, "workbench.open", {
            "origin": "practice", "entry": "practice_screen", "practiceItemId": target, "practiceSessionId": session,
            "stemMd": lesson.vault().practice_items[target].prompt}, phone=False)
        assert "error" not in opened, opened
        steps = opened["result"]["session"]["sessionId"]
        saved = _dispatch(ctx, "workbench.save_step", {"sessionId": steps, "clientIdempotencyKey": f"s-{target}",
                                                       "op": "add", "bodyMd": "The vector (1, 0) is stretched."},
                          phone=False)
        assert "error" not in saved, saved
        outcomes[target] = {"served": served,
                            "check": _dispatch(ctx, "workbench.check", {"session_id": steps}, phone=False),
                            "help": _dispatch(ctx, "workbench.request_help", {"session_id": steps}, phone=False)}
    held = outcomes[check.item_id]
    assert "ZQSEALEDQUESTION" in json.dumps(held["served"])
    assert not {"ZQSEALEDKEY", "ZQSEALEDRUBRIC"} & set(_carries(held["served"]))
    for name in ("check", "help"):
        code = (held[name].get("error") or {}).get("data", {}).get("code")
        assert code == "assessment_held", (name, held[name])
    ordinary = outcomes["pi_eig_1"]
    assert "error" not in ordinary["check"], ordinary["check"]
    _job_done(ctx, ordinary["check"])
    wait_for_background_builds()
    assert checks.prompts, "Check my work on an ordinary item reached its model"
    assert maps.prompts, "an ordinary item's sessioned serve started its approach map, which reached its model"
    assert not _carries(maps.prompts) and not _carries(checks.prompts)
