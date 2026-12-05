"""The sidecar's door for items an assessment holds: every method that takes an item id refuses a held one unless it
administers it (owner, 2026-12-03: a lesson's delayed check is held as an exam item is, so all help is refused).

An item is held (``content.sources.exam_material.held_items``) while its administration runs: an exam item until its
pool is released, a lesson's delayed check from its serve to its answer. ``registry.method`` runs
:func:`refuse_held_item` before the handler of every method whose parameters name an item, so a hint, an explanation,
the printed copy, a figure, a teach-back, a rung variant, the tutor or an edit shows and sends nothing of a held item,
and a method added later starts refused for it without a rule of its own. An exam item used to be protected from
these doors only by never being served outside its sitting. Kept apart from ``serving`` (which imports the registry
through the request origin) so the registry depends on it without a cycle.
"""

from __future__ import annotations

from typing import Any

from learnloop_sidecar.errors import SidecarError

#: The parameters that name a practice item a method acts on.
ITEM_ID_FIELDS = ("practice_item_id", "item_id")
#: The refusal's code: help on a held item, before its administration ends.
ASSESSMENT_HELD = "assessment_held"
#: Methods that administer a held item, open to it while it is held. Each shows nothing of the key, rubric or hints
#: and sends nothing to a model; whether the item may be served here is the method's own rule (an exam item only in
#: its sitting, a delayed check only as its own Check once).
ADMINISTRATION_METHODS: dict[str, str] = {
    # The item doors: each applies its own serving rule (``serving.refuse_generated_probe_door``, the session serve's
    # exam refusal), and a held item's detail carries no key, rubric or hints (``serializers.practice_item_detail``).
    "get_practice_item": "the item door", "open_queue_item": "the item door", "get_probe_contract": "the item door",
    # Answering it: graded, never self-graded (the submit refuses a self-grade on a held item).
    "submit_attempt": "the answer", "submit_dont_know": "the answer", "submit_exam_answer": "the exam's own answer",
    "save_practice_draft": "the learner's own draft", "recover_practice_submission": "the learner's own answer",
    "acknowledge_practice_submission": "the learner's own answer",
    "record_ask_availability": "records the help panel's state", "stop_probe_diagnosing": "ends a diagnostic block",
    "placement_self_report": "the learner's own report",
    "get_tutor_transcript": "the learner's own threads (the tutor refuses a held item, so none are about it)",
    # Scheduling it: the plan and the queue serve it through the item door.
    "plan_learner_pick": "a pick from the plan", "skip_practice_item": "a skip",
    "practice.defer_not_now": "a deferral", "record_practice_usage": "usage counts",
    "workbench.for_item": "lists the learner's own step sessions",
}
#: Methods open to a delayed check once it was opened on a device: the learner's own step work beside the question in
#: front of them. Their help (Check my work, a hint, a bridge, an example) and Ask refuse it on their own
#: (``workbench_help``, the tutor).
OPENED_CHECK_METHODS: dict[str, str] = {
    "workbench.open": "the learner's steps on the open check",
    "workbench.bind": "the learner's steps on the open check",
}
#: A delayed check withdrawn unanswered (retired, or recorded missing or exposed after its serve) is never shown again.
WITHDRAWN_MESSAGE = "This check was set aside, so it isn't shown again."

#: The parameters that name a recorded attempt a method acts on.
ATTEMPT_ID_FIELDS = ("attempt_id",)
#: Methods open to an attempt whose item is still held: an exam answer recorded by its sitting before the pool's
#: release (an interrupted finish; a delayed check is never held after its answer). Each shows only the learner's own
#: submission and its status (``serializers.held_attempt_projection``) or a status.
HELD_ATTEMPT_METHODS: dict[str, str] = {
    "get_feedback": "the held projection", "get_attempt": "the held projection", "diagnosis_status": "a status",
    # Its own door: refuses a held item.
    "get_tutor_transcript": "the learner's own threads (the tutor refuses a held item, so none are about it)",
}


def held_refusal(repository: Any, method: str, params: Any) -> tuple[str, str] | None:
    """``(code, message)`` for a method naming a held item it does not administer, or None."""

    if method in ADMINISTRATION_METHODS or repository is None:
        return None
    named = [getattr(params, field, None) for field in ITEM_ID_FIELDS]
    item_ids = [str(value) for value in named if isinstance(value, str) and value]
    if not item_ids:
        return None
    from learnloop.content.sources.exam_material import HELD_CHECK, HELD_REFUSALS, held_items
    from learnloop.followup_serve import delayed_access, identity

    held = held_items(repository, item_ids)
    for item_id in item_ids:
        kind = held.get(item_id)
        if kind is None:
            continue
        if kind == HELD_CHECK:
            state = delayed_access.access(repository, item_id)
            if state == delayed_access.WITHDRAWN:
                return identity.GENERATED_PROBE_CLOSED, WITHDRAWN_MESSAGE
            if state == delayed_access.SERVED and method in OPENED_CHECK_METHODS:
                continue
        return ASSESSMENT_HELD, HELD_REFUSALS[kind]
    return None


def held_attempt_refusal(repository: Any, method: str, params: Any) -> tuple[str, str] | None:
    """``(code, message)`` for a method naming an attempt on a held item it does not show safely, or None.

    The attempt's feedback carries the key, the criteria and the grader's reading, and the methods that act on it (a
    rating, a contest, a regrade, a redo, a display record, a follow-up) show or send them: an attempt id must not
    be a door around the item's."""

    if method in HELD_ATTEMPT_METHODS or repository is None:
        return None
    named = [getattr(params, field, None) for field in ATTEMPT_ID_FIELDS]
    attempt_ids = [str(value) for value in named if isinstance(value, str) and value]
    item_ids = [str(row["practice_item_id"]) for row in map(repository.fetch_practice_attempt, attempt_ids)
                if row is not None]
    if not item_ids:
        return None
    from learnloop.content.sources.exam_material import HELD_REFUSALS, held_items

    held = held_items(repository, item_ids)
    for item_id in item_ids:
        if item_id in held:
            return ASSESSMENT_HELD, HELD_REFUSALS[held[item_id]]
    return None


def refuse_held_attempt(ctx: Any, method: str, params: Any) -> None:
    """Every registered method that takes an attempt id runs this before its handler (``registry.method``): see
    :data:`HELD_ATTEMPT_METHODS`."""

    refusal = held_attempt_refusal(getattr(ctx, "repository", None), method, params)
    if refusal is not None:
        raise SidecarError(refusal[0], refusal[1], retryable=False)


def refuse_held_item(ctx: Any, method: str, params: Any) -> None:
    """Every registered method that takes an item id runs this before its handler (``registry.method``): see
    :data:`ADMINISTRATION_METHODS`."""

    refusal = held_refusal(getattr(ctx, "repository", None), method, params)
    if refusal is not None:
        raise SidecarError(refusal[0], refusal[1], retryable=False)
