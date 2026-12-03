"""The sidecar's refusal of a lesson's delayed check at every method that takes an item id (teacher TE6).

From its serve to its answer a delayed check is an ordinary item file, so any method that loads an item by id could
show it or send it to a model. ``registry.method`` runs :func:`refuse_withheld_delayed_check` before the handler of
every method whose parameters name an item; the one content-access decision (``followup_serve.delayed_access``)
decides the check's state. Kept apart from ``serving`` (which imports the registry through the request origin) so
the registry depends on it without a cycle.
"""

from __future__ import annotations

from typing import Any

from learnloop_sidecar.errors import SidecarError

#: The parameters that name a practice item a method acts on.
ITEM_ID_FIELDS = ("practice_item_id", "item_id")
#: Methods that may still be called with a lesson's delayed check whose question and key no door shows yet
#: (``followup_serve.delayed_access``: published or opened and not answered, or withdrawn). Every other method that
#: takes an item id is refused for it before its handler runs, so a door added later (a hint, an explanation, a
#: figure, a teach-back) shows and sends nothing of it until it is answered, without a rule of its own.
DELAYED_CHECK_OPEN_METHODS: dict[str, str] = {
    # The item door itself: each applies ``refuse_generated_probe_door``, which opens it only as its own Check once.
    "get_practice_item": "the item door", "open_queue_item": "the item door", "get_probe_contract": "the item door",
    # Answering it: the submit's own eligibility decides; nothing of the question is returned before an attempt.
    "submit_attempt": "the answer", "submit_dont_know": "the answer",
    "save_practice_draft": "the learner's own draft", "recover_practice_submission": "the learner's own answer",
    "acknowledge_practice_submission": "the learner's own answer",
    "record_self_grade_disclosure": "records the key shown for the check's own self-grade",
    "practice.record_hint_reveal": "records a reveal", "record_ask_availability": "records the help panel's state",
    "get_tutor_transcript": "the learner's own threads (tutor Q&A refuses the check, so none are about it)",
    "stop_probe_diagnosing": "ends a diagnostic block", "placement_self_report": "the learner's own report",
    # Scheduling it: the plan and the queue serve it through the item door.
    "plan_learner_pick": "a pick from the plan", "skip_practice_item": "a skip",
    "practice.defer_not_now": "a deferral", "record_practice_usage": "usage counts",
    "workbench.for_item": "lists the learner's own step sessions",
}
#: Methods open once the check was opened on a device: the learner's own step work beside the question in front of
#: them (its Ask is tutor Q&A, which refuses the check).
DELAYED_CHECK_OPENED_METHODS: dict[str, str] = {
    "workbench.open": "the learner's steps on the open check",
    "workbench.bind": "the learner's steps on the open check",
}


def delayed_check_refusal(repository: Any, method: str, params: Any) -> str | None:
    """The refusal a method gets for an item id naming a withheld delayed check, or None (not such a check, or a
    method open to it). The one content-access decision (``followup_serve.delayed_access``) decides the state."""

    if method in DELAYED_CHECK_OPEN_METHODS or repository is None:
        return None
    named = [getattr(params, field, None) for field in ITEM_ID_FIELDS]
    item_ids = [str(value) for value in named if isinstance(value, str) and value]
    if not item_ids:
        return None
    from learnloop.followup_serve import delayed_access, identity

    for item_id in item_ids:
        state = delayed_access.access(repository, item_id)
        if state not in delayed_access.CONTENT_WITHHELD:
            continue
        if state == delayed_access.SERVED and method in DELAYED_CHECK_OPENED_METHODS:
            continue
        withdrawn = state == delayed_access.WITHDRAWN
        return identity.GENERATED_PROBE_CLOSED if withdrawn else identity.GENERATED_PROBE_RESERVED
    return None


def refuse_withheld_delayed_check(ctx: Any, method: str, params: Any) -> None:
    """Every registered method that takes an item id runs this before its handler (``registry.method``): see
    :data:`DELAYED_CHECK_OPEN_METHODS`."""

    refusal = delayed_check_refusal(getattr(ctx, "repository", None), method, params)
    if refusal is not None:
        raise SidecarError(refusal, "This is a later cold check: it opens only as its own check, and nothing else "
                                    "shows it until you have answered it.", retryable=False)
