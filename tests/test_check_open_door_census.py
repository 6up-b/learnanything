"""Census of the sidecar's door while an inline check can still be answered cold (``learnloop_sidecar.check_door``).

* Every registered method is in exactly one class: open (with its reason), book (passages veiled), granted (structure
  and what an opening measured) or closed. A method added later is closed until someone classifies it.
* While a check is cold every closed method is refused before its handler runs, on every host (the registry is the
  only dispatch), and the door runs inside the held-item door.
* An open method's handler reads no passage, pad, note, thread, transcript, search or comparison text: a later edit
  that makes one read it fails here until the method is moved to a class that veils or closes it.
* The reply sweep: with a check cold, no read the desks make returns a planted string from a give-away passage, a
  covered caption, a pad block, a compare cell or a Reader exchange.
"""
from __future__ import annotations

import ast
import inspect
from functools import cache
from pathlib import Path
from types import SimpleNamespace

import pytest

from learnloop.intent import check_view as CV
from learnloop_sidecar import check_door as D
from learnloop_sidecar import handlers  # noqa: F401 - populates the registry
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.registry import METHOD_REGISTRY
from tests.check_door_helpers import BOOK, HIDDEN, PAD, PLAIN, VIDEO, texts_of, veil_vault

#: What an open method's handler must not read: the stores and readers of passage, pad, note, thread, transcript,
#: search and comparison text.
TEXT_READERS = ("document_blocks", "load_document_ir", "render_payload", "pad_view", "companion_history",
                "ask_history", "union_range", "passage_content", "question_events", "annotations_for_source",
                "learner_notes", "body_md", "compare_table", "search_everything")
COLD = CV.CheckView(state=CV.COLD, administration_token="cad_census")


def classes() -> dict[str, str]:
    """Every registered method's class while a check is cold."""

    return {name: ("open" if name in D.OPEN else "book" if name in D.BOOK else "granted" if name in D.GRANTED
                   else "closed") for name in METHOD_REGISTRY}


@cache
def _functions(path: str) -> dict[str, ast.AST]:
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    return {node.name: node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}


def _names_read(handler) -> set[str]:
    """Every name and attribute the handler's own body mentions (its definition, read from its module's file)."""

    function = inspect.unwrap(handler)
    node = _functions(inspect.getsourcefile(function))[function.__name__]
    names: set[str] = set()
    for each in ast.walk(node):
        if isinstance(each, ast.Name):
            names.add(each.id)
        elif isinstance(each, ast.Attribute):
            names.add(each.attr)
        elif isinstance(each, ast.alias):
            names.add(each.name.rsplit(".", 1)[-1])
        elif isinstance(each, ast.Constant) and isinstance(each.value, str):
            names.update(each.value.replace(",", " ").split())
    return names


def test_every_method_is_in_exactly_one_class_and_every_listed_name_is_registered():
    listed = [*D.OPEN, *D.BOOK, *D.GRANTED]
    assert len(listed) == len(set(listed)), "a method is in two classes"
    assert sorted(set(listed) - set(METHOD_REGISTRY)) == [], "a listed method is not registered"
    assert all(reason.strip() for reason in [*D.OPEN.values(), *D.BOOK.values(), *D.GRANTED.values()])
    every = classes()
    assert set(every) == set(METHOD_REGISTRY)
    # The closed class is what is left: a method nobody classified is refused while a check is cold.
    assert {name for name, kind in every.items() if kind == "closed"} == set(METHOD_REGISTRY) - set(listed)


def test_every_method_but_the_open_ones_is_behind_the_door():
    for name, spec in METHOD_REGISTRY.items():
        door = getattr(spec.handler, "check_door", None)
        if name in D.OPEN:
            assert door is None, name
        else:
            assert door == classes()[name], name


def test_while_a_check_is_cold_every_closed_method_is_refused_before_its_handler_runs(monkeypatch):
    monkeypatch.setattr(D, "current_view", lambda ctx: COLD)
    ctx = SimpleNamespace(repository=None, vault=None)
    closed = [name for name, kind in classes().items() if kind == "closed"]
    assert len(closed) > 400
    for name in closed:
        with pytest.raises(SidecarError) as refused:
            # Parameters nobody could validate: the door refuses before the handler reads them.
            METHOD_REGISTRY[name].handler(ctx, SimpleNamespace())
        assert (refused.value.code, refused.value.details) == (
            D.CHECK_OPEN, {"administration_token": "cad_census", "closed": True}), name


def test_with_no_check_open_or_once_the_answer_is_practice_the_door_does_nothing(monkeypatch):
    calls = []

    def handler(ctx, params):
        calls.append(params)
        return {"spanId": "s1", "markdown": "words", "extractionId": "e"}

    for view in (CV.NO_CHECK, CV.CheckView(state=CV.PRACTICE, administration_token="cad_census")):
        monkeypatch.setattr(D, "current_view", lambda ctx, view=view: view)
        assert D.door("search.everything", handler)(None, "p")["markdown"] == "words"
        assert D.door("reader.render_view", handler)(None, "p")["markdown"] == "words"
    assert calls == ["p"] * 4


def test_an_open_methods_handler_reads_no_text_a_check_holds():
    found = {}
    for name in D.OPEN:
        mentioned = _names_read(METHOD_REGISTRY[name].handler)
        readers = [reader for reader in TEXT_READERS if reader in mentioned]
        if readers:
            found[name] = readers
    assert found == {}, f"open methods reading text a check holds (veil or close them): {found}"


def test_the_reply_sweep_finds_no_planted_string_while_the_check_is_cold(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    token = vault.begin()
    replies = {
        "reader.render_view book": vault.call("reader.render_view", {"extractionId": BOOK}),
        "reader.render_view video": vault.call("reader.render_view", {"extractionId": VIDEO}),
        "passage.content": vault.call("passage.content", {"extractionId": BOOK, "fromSpanId": "s_cov",
                                                          "toSpanId": "s_give"}),
        "passage.content video": vault.call("passage.content", {"extractionId": VIDEO, "fromSpanId": "c_cov",
                                                                "toSpanId": "c_plain"}),
        "pad.get": vault.call("pad.get", {"padId": PAD}),
        "pad.apply": vault.call("pad.apply", {"clientId": "client_sweep", "seq": 1, "padId": PAD, "ops": [
            {"op": "insert_block", "blockId": "b_new", "kind": "text", "provenance": "learner", "positionKey": "a2",
             "bodyMd": "typed during the check", "payload": {}, "versionId": "v_new"}]}),
        "desk.state": vault.call("desk.state"),
        "get_source_library": vault.call("get_source_library"),
        "checks.due_for": vault.call("checks.due_for"),
        "check.open_inline": vault.call("check.open_inline"),
        "get_session": vault.call("get_session", {"sessionId": vault.session}),
        "get_settings": vault.call("get_settings"),
        "get_review_counts": vault.call("get_review_counts"),
    }
    leaks = {name: [planted for planted in HIDDEN if planted in texts_of(reply)] for name, reply in replies.items()}
    assert {name: found for name, found in leaks.items() if found} == {}
    # The other direction: what the check does not hold reads.
    assert PLAIN in texts_of(replies["reader.render_view book"]) and PLAIN in texts_of(replies["passage.content video"])
    assert token
