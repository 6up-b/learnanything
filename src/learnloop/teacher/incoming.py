"""The learner's words first: an action's input, kept before any recovery or model-capable work of the action.

A reply, a prediction's answer, a check's or a quick question's answer (with its thinking note and confidence) is
written here, under the lesson's worker claim (:mod:`learnloop.teacher.worker`), before the action does anything else:
on the request that starts a lesson step, whose reply then says the words are kept, and again (the same words, the
same entry) by the action itself. Each entry is consumed once: a reply or a prediction's answer when its learner turn
is journaled (the turn names the entry's token, checked inside the journal's transaction), a check's or a question's
answer when it is graded. Until then a reopened lesson shows it: a reply as the learner's latest words (Continue sends
them to the teacher), an answer in the check's fields. A different answer to the same check is a new entry beside
the earlier one, which stays until the check is resolved.

One checkpoint row per lesson (``model_work_checkpoints``), its entries in order.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from learnloop.ids import new_ulid

#: The checkpoint purpose (and key prefix).
INCOMING_PURPOSE = "lesson_incoming"
#: What each kept action keeps of its payload.
KEPT_FIELDS: dict[str, tuple[str, ...]] = {
    "reply": ("text",),
    "answer_prediction": ("answer",),
    "answer_check": ("check_ref", "answer", "thinking", "tap"),
    "answer_probe": ("probe_ref", "answer", "tap"),
}
#: The kept actions that go to the teacher once journaled (Continue sends them).
FOR_THE_TEACHER = ("reply", "answer_prediction")


def _key(lesson_id: str) -> str:
    return f"{INCOMING_PURPOSE}:{lesson_id}"


def entries(repository: Any, lesson_id: str) -> list[dict[str, Any]]:
    """The kept entries not consumed yet, oldest first."""

    saved = repository.model_checkpoint(_key(lesson_id))
    return [dict(entry) for entry in ((saved or {}).get("result") or {}).get("pending") or []]


def words(entry: Mapping[str, Any]) -> str:
    payload = entry.get("payload") or {}
    return str(payload.get("text") or payload.get("answer") or "")


def kept_payload(action: str, payload: Mapping[str, Any]) -> dict[str, Any] | None:
    """What ``action`` keeps of ``payload``; None for an action that keeps nothing, or no words to keep."""

    fields = KEPT_FIELDS.get(action)
    if fields is None:
        return None
    kept = {name: payload.get(name) for name in fields if payload.get(name) not in (None, "")}
    if isinstance(kept.get("text"), str):
        kept["text"] = kept["text"].strip()
    if isinstance(kept.get("answer"), str):
        kept["answer"] = kept["answer"].strip()
    return kept if words({"payload": kept}) else None


def _write(repository: Any, lesson_id: str, pending: list[dict[str, Any]]) -> None:
    key = _key(lesson_id)
    saved = repository.model_checkpoint(key)
    if saved is None:
        if pending:
            repository.save_model_checkpoint(key, purpose=INCOMING_PURPOSE, result={"pending": pending})
        return
    if pending:
        repository.update_model_checkpoint(key, expected=saved["result"], result={"pending": pending})
    else:
        repository.discard_model_checkpoint(key, result=saved["result"])


def keep(repository: Any, lesson_id: str, action: str, payload: Mapping[str, Any]) -> str | None:
    """Keep ``action``'s input (the same words again reuse their entry); its token, or None when nothing is kept."""

    kept = kept_payload(action, payload)
    if kept is None:
        return None
    pending = entries(repository, lesson_id)
    same = next((entry for entry in pending if entry["action"] == action and entry["payload"] == kept), None)
    if same is not None:
        return str(same["token"])
    entry = {"token": new_ulid(), "action": action, "payload": kept}
    _write(repository, lesson_id, [*pending, entry])
    return str(entry["token"])


def resolve(repository: Any, lesson_id: str, consumed: Callable[[Mapping[str, Any]], bool]) -> None:
    """Drop the entries ``consumed`` names (journaled, graded, or no longer anything to answer)."""

    pending = entries(repository, lesson_id)
    left = [entry for entry in pending if not consumed(entry)]
    if len(left) != len(pending):
        _write(repository, lesson_id, left)


def answer_for(pending: list[dict[str, Any]], ref_key: str, ref: str) -> dict[str, Any] | None:
    """The latest kept answer to the check or question ``ref`` (``ref_key``: ``check_ref`` or ``probe_ref``)."""

    action = "answer_check" if ref_key == "check_ref" else "answer_probe"
    found = [entry for entry in pending if entry["action"] == action
             and str((entry.get("payload") or {}).get(ref_key) or "") == str(ref)]
    return found[-1] if found else None
