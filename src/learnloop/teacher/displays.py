"""What a lesson displayed to the learner, read from its journal (the generated delayed check's screen inputs).

The one reading of a lesson's displays: ``teacher.service`` builds its receipts, its exposure records and the delayed
check's screen inputs through these functions, and the screen at serve (``followup_run.lesson_delayed``) reads the
journal through
:func:`screen_exposure` without the lesson service, so the delayed check's job reaches no note door (a generated
question's job is a generation path: ``tests/test_notes_never_read.py``).

Displayed text is every accepted teacher turn's learner-facing fields (its message and choices, a prediction, a check's
question, plan statements, a topic proposal, a close's recap, a visual's goal) and a shown figure's words; from the
open-lessons tag (a lesson opened at it) also the grader's feedback on its checks and probes, which the feed shows
beside each result.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from learnloop.teacher import probes as PR
from learnloop.teacher import topics as TP
from learnloop.teacher import visuals as V
from learnloop.teacher.brief import SourceBook
from learnloop.teacher.contracts import (
    READ_ACTIONS,
    CreateGoalLo,
    TeacherTurnV1,
    TeacherTurnV2,
    capabilities,
    parse_turn,
)


def stored_turn(entry: Mapping[str, Any]) -> TeacherTurnV2:
    """A journalled teacher turn, parsed with the capabilities that admitted it."""

    payload = entry.get("payload") or {}
    allowed = capabilities(visuals=bool(payload.get("visuals")), episodes=bool(payload.get("episodes")),
                           probes=bool(payload.get("te2")))
    if payload.get("goal_topics"):
        allowed = allowed | {"goal_topics"}
    return parse_turn(payload.get("turn") or {}, allowed)


def turn_texts(turn_obj: TeacherTurnV1) -> list[tuple[str, str]]:
    """Every learner-facing text of a turn, by field: the message and its choices, a
    prediction, a check, plan statements (the map) and a close's recap."""

    out: list[tuple[str, str]] = [("message", turn_obj.message)]
    out.extend(("choice", choice) for choice in turn_obj.choices or [])
    if turn_obj.prediction is not None:
        out.append(("prediction", turn_obj.prediction.prompt))
        out.extend(("prediction", choice) for choice in turn_obj.prediction.choices)
    if turn_obj.check is not None:
        out.append(("check", turn_obj.check.question))
        out.extend(("check", choice) for choice in turn_obj.check.choices)
    for request in turn_obj.requests:
        if request.action == "write_plan":
            out.extend(("plan", str(node.statement or "")) for node in request.plan)
        elif isinstance(request, CreateGoalLo):
            out.append(("topic", TP.proposal_text(request)))
        elif request.action == "close" and request.recap:
            out.append(("recap", str(request.recap)))
    # A visual's goal is quoted on its figure's line (none in TE1's turn).
    out.extend(V.displayed(turn_obj))
    return [(name, text) for name, text in out if text]


def displayed_texts(lesson: Mapping[str, Any], turns: Sequence[Mapping[str, Any]], *,
                    extra: Sequence[str] = ()) -> list[str]:
    """Everything the lesson displayed to the learner so far (module docstring), and ``extra``."""

    from learnloop.algorithm_versions import open_lessons_on

    feedback = open_lessons_on(lesson.get("algorithm_version"))
    out: list[str] = []
    for entry in turns:
        if entry["action"] == "teacher_turn" and entry["validation"] == "ok":
            turn = (entry.get("payload") or {}).get("turn")
            if turn:
                out.extend(text for _name, text in turn_texts(stored_turn(entry)))
        elif entry["action"] == "visual" and (entry.get("payload") or {}).get("shown_text"):
            # A shown figure's words are displayed text too.
            out.append(str(entry["payload"]["shown_text"]))
        elif feedback and entry["action"] in ("check_result", PR.RESULT) \
                and (entry.get("payload") or {}).get("grader_feedback"):
            out.append(str(entry["payload"]["grader_feedback"]))
    out.extend(text for text in extra if text)
    return out


def taught(shown: Sequence[str], passages: Mapping[str, Any]) -> list[str]:
    """What the lesson showed, its words and the passages they cited (a later question's answer is measured against
    them)."""

    from learnloop.teacher import guards as G

    cited = {alias for text in shown for alias in G.cited_aliases(text)}
    return [*shown, *(str(passages[alias]["text"]) for alias in sorted(cited) if alias in passages)]


def served_probe_items(turns: Sequence[Mapping[str, Any]]) -> list[str]:
    """Every probe item the lesson ever put in front of the learner (served, whatever became of it after: answered,
    or retired unanswered), in id order."""

    served = {str((entry.get("payload") or {}).get("probe_ref")) for entry in turns if entry["action"] == PR.SERVED}
    return sorted({str(p.item_id) for p in PR.probes(turns) if p.item_id and p.ref in served})


def screen_inputs(vault: Any, lesson: Mapping[str, Any], turns: Sequence[Mapping[str, Any]],
                  passages: Mapping[str, Any], minted: Sequence[str], recap: str | None,
                  shown_items: Sequence[str]) -> dict[str, Any]:
    """What a generated delayed check is screened against: everything the lesson displayed with its cited
    passages and recap, its own check items and the vault items it showed. From the open-lessons tag (a lesson opened
    at it) every probe it ever served counts among its own check items, and the question that probe displayed among
    its texts (a probe's premise can state another question's answer); a probe item ``vault`` (the caller's boundary
    view) cannot hold is named ``unrecoverable``, and the screen refuses on it (fail closed)."""

    from learnloop.algorithm_versions import open_lessons_on

    items = sorted(minted)
    texts = taught(displayed_texts(lesson, turns), passages)
    unrecoverable: list[str] = []
    if open_lessons_on(lesson.get("algorithm_version")):
        probes = served_probe_items(turns)
        # Each served probe's question as displayed (recorded on its row); a row from before that is read from its item.
        recorded = {str((entry.get("payload") or {}).get("item_id")): str((entry.get("payload") or {}).get("question"))
                    for entry in turns if entry["action"] == PR.SERVED and (entry.get("payload") or {}).get("question")}
        for item_id in probes:
            item = vault.practice_items.get(item_id)
            if item is None:
                # The screen also compares a candidate with each probe's solution and lineage, which only the item
                # holds: a probe whose item the caller's view cannot hold fails the screen closed, recorded question
                # or not.
                unrecoverable.append(item_id)
            if item_id in recorded:
                texts.append(recorded[item_id])
            elif item is not None and item.prompt:
                texts.append(str(item.prompt))
        items = sorted({*items, *probes})
    return {"texts": [*texts, *([recap] if recap else [])], "minted": items, "shown": list(shown_items),
            **({"unrecoverable": unrecoverable} if unrecoverable else {})}


def book(turns: Sequence[Mapping[str, Any]]) -> SourceBook:
    """The lesson's source book: the passages its opening delivered and those its reads added since."""

    opened = next((entry for entry in turns if entry["action"] == "open"), None)
    out = SourceBook.from_dict(((opened or {}).get("payload") or {}).get("book"))
    for entry in turns:
        if entry["action"] in READ_ACTIONS:
            out.passages.update((((entry.get("payload") or {}).get("result") or {}).get("book_additions")) or {})
    return out


def minted(turns: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    """The lesson's own check items, by check."""

    return {str(entry["payload"]["check_ref"]): str(entry["payload"]["item_id"]) for entry in turns
            if entry["action"] == "pose_check"}


def screen_exposure(vault: Any, repository: Any, lesson_id: str) -> tuple[Any, int]:
    """Everything the lesson has displayed by now as the delayed check's screen reads it
    (``delayed_generated.Exposure``), and the lesson's latest turn: what a check committed by a partial receipt is
    screened against when it is served (in the caller's write transaction, so no turn is appended between the read and
    the verdict). ``vault`` is the caller's item view, read at its own boundary before that transaction began: nothing
    is read from the item files here."""

    from learnloop.db.stores import lessons as store
    from learnloop.teacher import delayed as D
    from learnloop.teacher import delayed_generated as DG

    with repository.connection() as connection:
        lesson = store.lesson(connection, lesson_id) or {}
        turns = store.turns(connection, lesson_id)
    items = minted(turns)
    loaded = vault
    words = displayed_texts(lesson, turns)
    shown = D.shown_vault_items(loaded, words)
    screen = screen_inputs(loaded, lesson, turns, book(turns).passages, list(items.values()), None, shown)
    turn = max((int(entry["seq"]) for entry in turns), default=0)
    return DG.exposure_of(loaded, screen["texts"], screen["minted"], screen["shown"],
                          unrecoverable=screen.get("unrecoverable") or (), source=DG.FROM_JOURNAL,
                          material=screen_material(words, screen["texts"], None)), turn


def screen_material(words: Sequence[str], texts: Sequence[str], recap: str | None) -> list[str]:
    """The texts of a screen's inputs that are not the lesson's own words: :func:`screen_inputs` puts everything the
    lesson displayed first (``words``, from :func:`displayed_texts`), then the passages it cited and the probes'
    questions, then the recap, which is the lesson's own."""

    rest = list(texts[len(words):])
    return rest[:-1] if recap and rest and rest[-1] == recap else rest


__all__ = ["book", "displayed_texts", "minted", "screen_exposure", "screen_inputs", "screen_material",
           "served_probe_items", "stored_turn",
           "taught", "turn_texts"]
