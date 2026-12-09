"""The output guards (spec_teacher_v1 §9.3): every learner-facing field passes three (the message and its
choices, a prediction, a check, plan statements and a close's recap: ``service._displayed``).

1. **Keys**: ``learner_context.leaks_key`` against the answer keys of every item on
   the lesson's LOs (today's YAML and every recorded snapshot: the KeyBook), except
   this lesson's own check items once their check has closed (their solution is
   the feedback). An unreadable KeyBook withholds every message (fail closed).
2. **The open check's solution**: while a check is open, a message that gives its
   committed solution away is withheld (the tutor's span filter). A reply to the
   learner's own question during an open check is help, not withheld: its overlap
   decides whether the check is withdrawn (§12, :func:`solution_overlap`).
3. **Citations**: every ``[S3]`` must name a passage delivered to the teacher, and
   a quote placed just before a citation must be in that passage.
4. **Reserved questions** (teacher exam-question guard, found at TE2's landing smoke): the
   keys guard covers answers, not the questions themselves. Every guarded field is also
   compared with the questions LearnLoop keeps for an exam or holds out
   (:func:`reserved_book`: the one authority ``learner_protection.withheld_items`` read through
   ``practice_leakage.reserved_questions``, the matcher FG1's probes and TE2's typed goals use)
   by that matcher's span rule (:func:`reserved_guard`). An unreadable protection state withholds
   every field (fail closed).

On a hit the message is withheld and the model re-prompted with the reason (a
correctable error); it never reaches the learner.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

# The reserved-question predicate (its matcher, span rule and fail-closed read) is learner_protection's: every
# reader that must not show or send a question kept for an exam (these guards, the topic resolver's catalog, the
# lesson's display) asks that one helper. Re-exported here.
from learnloop.content.authoring.reserved_text import RESERVED_SPAN_KINDS, ReservedBook, quotes_reserved, reserved_book
from learnloop.teacher.brief import SourceBook

CITATION = re.compile(r"\[(S\d+)\]")
#: A quoted span followed by its citation: "...quoted text..." [S3].
QUOTE_CITATION = re.compile(r"[\"“]([^\"”]{1,800})[\"”]\s*\[(S\d+)\]")


@dataclass(frozen=True)
class GuardVerdict:
    ok: bool
    reason: str | None = None
    detail: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "reason": self.reason, "detail": self.detail}


def _normalize(text: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", str(text).lower()).split())


def _identity(value: Any) -> str:
    import json

    return json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)


def key_sets(vault: Any, repository: Any, learning_object_ids: Iterable[str],
             exempt_items: Iterable[str]) -> tuple[list[Any], list[Any], bool]:
    """``(lesson keys, vault keys, unreadable)`` from one read of the KeyBook: every recorded answer key on these LOs
    except the exempt items' (the displayed text's guard), and every answer key the vault records on any item, on
    any LO (the identifier guard's, :func:`identifier_guard`)."""

    from learnloop.learner_context import key_book

    unknowns: list[str] = []
    with repository.connection() as connection:
        book = key_book(connection, vault, unknowns)
    exempt = {str(item) for item in exempt_items}
    exempt_ids = {_identity(key) for item in exempt for key in book.item(item)}
    lesson_los = list(learning_object_ids)
    los = {str(lo) for lo in lesson_los}
    keys = [key for key in book.los(lesson_los) if _identity(key) not in exempt_ids]
    every = list({_identity(key): key for item_keys in book.by_item.values() for key in item_keys}.values())
    # A lesson step's retained revisions (an item whose file no longer parses, was removed, or now names another id)
    # may still be served by a host that loaded them, so their keys stay guarded.
    from learnloop.teacher.inventory import retained_items

    for item in retained_items(vault):
        key = item.expected_answer
        if key in (None, "", {}, []) or str(item.id) in exempt:
            continue
        if item.learning_object_id in los and _identity(key) not in {_identity(known) for known in keys}:
            keys.append(key)
        if _identity(key) not in {_identity(known) for known in every}:
            every.append(key)
    return keys, every, book.unreadable


def lesson_keys(vault: Any, repository: Any, learning_object_ids: Iterable[str],
                exempt_items: Iterable[str]) -> tuple[list[Any], bool]:
    """``(keys, unreadable)``: every recorded answer key on these LOs except the exempt items'."""

    keys, _every, unreadable = key_sets(vault, repository, learning_object_ids, exempt_items)
    return keys, unreadable


def identifier_guard(text: str, vault_keys: Sequence[Any], unreadable: bool) -> GuardVerdict:
    """A model-supplied field a log row or a receipt copies (a plan node's id or ``lo_id``, a note's node and
    hypothesis, a forecast's node and its LO) against every answer key the vault records (TE2-log landing, ruling
    R1): an exam-reserved or held-out item's on any LO, a topic the lesson's brief never named and one a plan adds
    in the same turn included, with no exemption. An unreadable KeyBook refuses (fail closed)."""

    from learnloop.learner_context import leaks_key

    if unreadable:
        return GuardVerdict(False, "keys_unreadable", "past answer keys could not be read, so nothing is recorded")
    if text and leaks_key(text, vault_keys):
        return GuardVerdict(False, "answer_key", "this reproduces the answer to one of LearnLoop's questions; use a "
                                                 "plain id such as n1, and never an answer")
    return GuardVerdict(True)


def key_guard(message: str, keys: Sequence[Any], unreadable: bool) -> GuardVerdict:
    from learnloop.learner_context import leaks_key

    if unreadable:
        return GuardVerdict(False, "keys_unreadable", "past answer keys could not be read, so nothing is shown")
    if message and leaks_key(message, keys):
        return GuardVerdict(False, "answer_key", "the message reproduces the answer to one of LearnLoop's questions "
                                                 "on these topics; teach the idea without giving that answer")
    return GuardVerdict(True)


def reserved_guard(text: str, reserved: ReservedBook) -> GuardVerdict:
    """A field that would show a question kept for an exam or held out. The detail names no words (it enters the
    transcript the teacher reads next, so it never carries the question)."""

    if reserved.unreadable:
        return GuardVerdict(False, "protection_unreadable",
                            "the questions kept for an exam could not be read, so nothing is shown")
    if text and quotes_reserved(text, reserved):
        return GuardVerdict(False, "reserved_question",
                            "this reproduces a question LearnLoop keeps for an exam or holds out; teach the idea in "
                            "your own words and never quote or restate that question")
    return GuardVerdict(True)


#: What stands in a model's context where saved words quote a question kept for an exam. It names no words of the
#: question.
LEFT_OUT_OF_CONTEXT = "[left out: these words repeat a question kept for an exam]"


def screen_context(value: Any, reserved: ReservedBook, *, skip: frozenset[str] = frozenset()) -> Any:
    """``value`` (a brief, a catalog, any JSON a prompt carries) with every string that quotes a question kept for an
    exam or held out (:func:`quotes_reserved`, the one predicate) replaced by :data:`LEFT_OUT_OF_CONTEXT`; the keys in
    ``skip`` are kept as they are (a delivered passage, whose own protection is exam material's, by span). The caller
    refuses an unreadable book before it sends anything."""

    if isinstance(value, str):
        return LEFT_OUT_OF_CONTEXT if value and quotes_reserved(value, reserved) else value
    if isinstance(value, Mapping):
        return {key: (item if key in skip else screen_context(item, reserved, skip=skip))
                for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [screen_context(item, reserved, skip=skip) for item in value]
    return value


def shown_feedback(feedback: str | None, reserved: ReservedBook) -> str | None:
    """A grader's feedback as the lesson shows it: None when it reproduces a reserved or held-out question, or when
    those could not be read (the result itself stands)."""

    if not feedback:
        return feedback
    return None if quotes_reserved(feedback, reserved) else feedback


def solution_overlap(text: str, solution: str) -> float:
    """How much of a committed solution ``text`` exposes (0..1; the tutor's span measure)."""

    from learnloop.tutor.tutor_qa import span_answer_overlap

    if not text or not solution:
        return 0.0
    return float(span_answer_overlap(text, solution))


def open_check_guard(message: str, open_check: Mapping[str, Any] | None) -> GuardVerdict:
    from learnloop.tutor.tutor_qa import span_leaks_expected

    if not open_check or not message:
        return GuardVerdict(True)
    if span_leaks_expected(message, str(open_check.get("committed_solution") or "")):
        return GuardVerdict(False, "open_check_solution",
                            "the message gives away the open check's solution before the learner answered")
    return GuardVerdict(True)


def citation_guard(message: str, book: SourceBook) -> GuardVerdict:
    cited = CITATION.findall(message or "")
    unknown = sorted({alias for alias in cited if not book.available(alias)})
    if unknown:
        return GuardVerdict(False, "unknown_citation",
                            f"these passages were never delivered to you: {', '.join(unknown)}; cite only the "
                            "aliases you were given")
    for quote, alias in QUOTE_CITATION.findall(message or ""):
        if _normalize(quote) and _normalize(quote) not in _normalize(book.passages[alias]["text"]):
            return GuardVerdict(False, "quote_mismatch",
                                f"the quote before [{alias}] is not in that passage; quote it exactly or paraphrase "
                                "without quotation marks")
    return GuardVerdict(True)


def check_all(message: str, *, keys: Sequence[Any], unreadable: bool, book: SourceBook,
              open_check: Mapping[str, Any] | None, help_reply: bool, reserved: ReservedBook,
              vault_keys: Sequence[Any] | None = None) -> GuardVerdict:
    """The guards in order, the first refusal named: keys; for a logged field (``vault_keys`` given) the identifier
    guard; reserved questions; the open check's (skipped for a reply to the learner's own question); citations."""

    checks = (
        lambda: key_guard(message, keys, unreadable),
        lambda: GuardVerdict(True) if vault_keys is None else identifier_guard(message, vault_keys, unreadable),
        lambda: reserved_guard(message, reserved),
        lambda: GuardVerdict(True) if help_reply else open_check_guard(message, open_check),
        lambda: citation_guard(message, book),
    )
    for check in checks:
        verdict = check()
        if not verdict.ok:
            return verdict
    return GuardVerdict(True)


def cited_aliases(message: str) -> list[str]:
    return list(dict.fromkeys(CITATION.findall(message or "")))


__all__ = [
    "CITATION",
    "GuardVerdict",
    "LEFT_OUT_OF_CONTEXT",
    "RESERVED_SPAN_KINDS",
    "ReservedBook",
    "check_all",
    "citation_guard",
    "cited_aliases",
    "identifier_guard",
    "key_guard",
    "key_sets",
    "lesson_keys",
    "open_check_guard",
    "quotes_reserved",
    "reserved_book",
    "reserved_guard",
    "screen_context",
    "shown_feedback",
    "solution_overlap",
]
