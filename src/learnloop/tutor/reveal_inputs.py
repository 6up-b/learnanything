"""The reveal judgment's input for a shown tutor reply, recorded when the reply is shown.

What the learner saw (the reply as displayed, a bound Reader answer's excerpt and bridge, each citation's label and
chip excerpt, never a passage's undisplayed rest), the question as presented (stem, key and rubric criteria with their
ids from the contract the reply was pinned to, else the item as it is), and the learner's own work before the reply
(their question; on the feedback screen the attempt's answer; the draft the request carried). Recorded once per
display (``reveal_judgment_inputs``) right after the reply is stored, so the job that judges at once and the sweep
after a restart judge the same content and the same input hash. It also records whether the shown text contains the
key, when the key is twelve characters or more (and the learner's own work did not): such a display stays a reveal
whatever the verdict says. A shorter key is never floored; its verdict decides.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from learnloop.clock import Clock, utc_now_iso
from learnloop.db.stores.reveal_verdicts import record_input
from learnloop.learner.assessment_contracts import compile_assessment_contract

LOG = logging.getLogger(__name__)

DISPLAY_KIND = "tutor_answer"


def _contract(vault: Any, repository: Any, event: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    version_id = event.get("assessment_contract_version_id")
    if version_id:
        stored = repository.fetch_assessment_contract_version(str(version_id))
        if stored is not None and isinstance(stored.get("contract"), dict):
            return stored["contract"], str(version_id)
    item = vault.practice_items.get(str(event.get("practice_item_id") or ""))
    return (compile_assessment_contract(vault, item) if item is not None else {}), None


def shown_text(answer_md: str, citations: list[dict[str, Any]], displayed: str) -> str:
    """Everything a tutor reply showed as text: ``displayed`` and each citation's label and chip excerpt."""

    parts = [displayed or answer_md or ""]
    parts.extend(str(citation.get(name) or "") for citation in citations for name in ("label", "excerpt"))
    return "\n\n".join(part for part in parts if part.strip())


def display_input(vault: Any, repository: Any, event: dict[str, Any], *, states_key: Callable[[str, Any], bool],
                  displayed_text: Callable[[str, Any], str],
                  draft_md: str | None = None) -> tuple[dict[str, Any], str | None] | None:
    """A stored, shown reply's judgment input and the contract it was pinned to (None with no item or answer); the
    caller never passes a withheld worked answer, which showed nothing. The caller hands in the tutor's own exact-key
    test (``tutor_qa.states_key``) and what a Reader answer displays (``reader_modes.displayed_text``)."""

    if not event.get("practice_item_id") or event.get("answer_status") != "answered":
        return None
    answer_md = str(event.get("answer_md") or "")
    if not answer_md.strip():
        return None
    context = event.get("source_context") or {}
    shown = shown_text(answer_md, [citation for citation in context.get("citations") or ()
                                   if isinstance(citation, dict)], displayed_text(answer_md, context.get("reader_tutor")))
    contract, contract_id = _contract(vault, repository, event)
    prior = [str(event.get("question_md") or "")]
    if event.get("context") == "feedback" and event.get("attempt_id"):
        attempt = repository.fetch_practice_attempt(str(event["attempt_id"])) or {}
        prior.append(str(attempt.get("learner_answer_md") or ""))
    if draft_md:
        prior.append(draft_md)
    prior = [text for text in prior if text.strip()]
    key = contract.get("expected_answer") or ""
    criteria = [[str(raw.get("id")), str(raw.get("description") or raw.get("id"))]
                for raw in contract.get("criteria") or () if isinstance(raw, dict) and raw.get("id")]
    return {
        "shown": shown, "stem": str(contract.get("prompt") or ""), "answer_key": key, "criteria": criteria,
        "prior_work": prior,
        # The learner's own statement of the key, restated back, is no reveal (their work, not the help's).
        "key_stated": bool(key) and states_key(shown, key) and not states_key("\n\n".join(prior), key),
    }, contract_id


def record_display_input(vault: Any, repository: Any, event_id: str, *, states_key: Callable[[str, Any], bool],
                         displayed_text: Callable[[str, Any], str], draft_md: str | None = None,
                         clock: Clock | None = None) -> bool:
    """Record a just-shown reply's judgment input; False when it is not a judged display. A failure is logged: the
    display then has no input, and its verdict is no answer (the count decides), never a judgment on less."""

    event = repository.question_event(event_id)
    built = (display_input(vault, repository, event, states_key=states_key, displayed_text=displayed_text,
                           draft_md=draft_md) if event is not None else None)
    if built is None:
        return False
    payload, contract_id = built
    try:
        with repository.atomic():
            record_input(repository.connection(), display_kind=DISPLAY_KIND, display_id=event_id,
                         practice_item_id=str(event["practice_item_id"]), contract_version_id=contract_id,
                         payload=payload, recorded_at=utc_now_iso(clock))
    except Exception:  # noqa: BLE001 - the reply stands; without its input the count decides for it
        LOG.warning("could not record the reveal judgment input of %s", event_id, exc_info=True)
        return False
    return True


__all__ = ["DISPLAY_KIND", "display_input", "record_display_input", "shown_text"]
