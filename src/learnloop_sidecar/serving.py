"""Sidecar refusal for serving an item of a put-away Learning Object.

The by-id serve doors (``open_queue_item``, a session ``get_practice_item``,
``start_teach_back``, ``start_overconfidence_probe``) take an id rather than a
queue position, so a deep link, a restored session or a stale client can reach
an item the scheduler would no longer offer. When the owning LO is ``dormant``
or ``resolved`` the door refuses with a typed code instead of serving it
(``learnloop.vault.lifecycle``; daily-loop audit 2026-10-11).

The same doors refuse a card the reader's reference-question sweep adopted while
the sweep's kill switch (``tutor_qa.adopt_reference_questions``) is off, so a
stale link cannot bring back what the queue no longer serves (re-review F8).

Writes (draft saves, submissions) deliberately do not use this: an answer typed
before the learner put the LO away still saves.

A session serve also refuses an item made from material held out for
evaluation (exam protection, Codex review F1): a queue built, a link copied or
a session restored before the owner marked the unit still cannot put the
exam's question in front of the learner (``refuse_held_out_item``; kill switch
``goals.held_out_selection``).

A by-id door also refuses an item the requesting device cannot answer (mobile
PR-6, ``desktop_only``), and :func:`device_filter` is what a queue build holds back
for the same device. With no request origin, the desktop, neither does anything;
``practice.device_eligibility_enabled`` off turns off both, for the phone too.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from learnloop.content.sources.exam_material import EXAM_RESERVED, HELD_OUT_ITEM_REFUSAL, serve_refusals
from learnloop.instructional.practice import EXAM_RESERVED_PICK
from learnloop.scheduling.device_eligibility import (
    DEVICE_POLICY, DEVICE_POLICY_MEDIA, DEVICE_POLICY_OFF, DeviceFilter, ineligibility_reason,
)
from learnloop.vault.lifecycle import (
    LEARNER_TEXT_GAP_DISABLED,
    REFERENCE_ADOPTION_DISABLED,
    learning_object_serving_block,
    practice_item_serving_block,
)
from learnloop.vault.models import LoadedVault, PracticeItem
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.request_origin import RequestOrigin, device_class, phone_probes_on, phone_reader_on

DESKTOP_ONLY_ERROR_CODE = "desktop_only"
INACTIVE_LEARNING_OBJECT_ERROR_CODE = "learning_object_inactive"
HELD_OUT_MATERIAL_ERROR_CODE = "held_out_material"
EXAM_RESERVED_ERROR_CODE = "exam_reserved"


def _device_rules_on(vault: Any) -> bool:
    return bool(vault.config.practice.device_eligibility_enabled)


def device_policy(vault: Any, origin: RequestOrigin | None = None) -> str:
    """The rules a phone request is served under, for the router's inputs: a new rule set is a new name, so a
    phone whose host has its Reader on (mobile v2 §2.3, V4) names ``device_eligibility_v2``."""

    if not _device_rules_on(vault):
        return DEVICE_POLICY_OFF
    return DEVICE_POLICY_MEDIA if phone_reader_on(origin) else DEVICE_POLICY


def origin_ineligibility(origin: RequestOrigin | None, vault: Any, item: Any) -> str | None:
    """Why the request's device cannot answer ``item``; never asked for the desktop."""

    if origin is None or not _device_rules_on(vault):
        return None
    return ineligibility_reason(vault, item, device_class(origin), media=phone_reader_on(origin),
                                served=_media_served(origin, vault))


def _media_served(origin: RequestOrigin | None, vault: Any, repository: Any = None) -> Any:
    """Mobile v2 V4 (Codex review F10): the host's own page and asset predicate, which the phone's media lift asks,
    so an item is admitted only with a stimulus the host then serves. Only with the phone's Reader on."""

    if not phone_reader_on(origin):
        return None
    from learnloop.reader.phone_media import media_predicate

    return media_predicate(vault, repository)


def device_filter(
    origin: RequestOrigin | None, vault: Any, repository: Any = None, session_id: str | None = None
) -> DeviceFilter | None:
    """What a queue build holds back for the request's device (§6.4, D6). None for
    the desktop, and with the switch off: the build is then the desktop's.

    With a session, also the diagnostic presentation it committed here and left for the
    desktop: the phone never renders one, so it is no part of what the phone can be shown."""

    if origin is None or not _device_rules_on(vault):
        return None
    if phone_probes_on(origin):
        # Mobile v2 V3 (D3): the phone renders the presentation it committed (a phone-eligible probe, by the rules
        # above), so nothing it committed is left for the desktop.
        return DeviceFilter(vault, device_class(origin), media=phone_reader_on(origin),
                            served=_media_served(origin, vault, repository))
    committed = repository.active_probe_presentation_for_session(session_id) if repository and session_id else None
    left = frozenset({committed.practice_item_id}) if committed is not None else frozenset()
    return DeviceFilter(vault, device_class(origin), left_for_desktop=left, media=phone_reader_on(origin),
                        served=_media_served(origin, vault, repository))


def refuse_device_ineligible_item(origin: RequestOrigin | None, vault: Any, item: Any) -> None:
    """A by-id door (§6.4): a stale list, a deep link or a restored session cannot
    bring the phone an item it cannot show. The desktop is never refused."""

    reason = origin_ineligibility(origin, vault, item)
    if reason is not None:
        raise SidecarError(
            DESKTOP_ONLY_ERROR_CODE,
            f"{item.id} can only be answered on the desktop.",
            details={"practice_item_id": item.id, "reason": reason},
        )


def refuse_inactive_learning_object(vault: LoadedVault, learning_object_id: str | None) -> None:
    block = learning_object_serving_block(vault, learning_object_id)
    if block is None or block == "learning_object_missing":
        # A missing LO keeps its existing handling at each door.
        return
    learning_object = vault.learning_objects[str(learning_object_id)]
    if block == LEARNER_TEXT_GAP_DISABLED:
        raise SidecarError(
            LEARNER_TEXT_GAP_DISABLED,
            f"{learning_object.title} was added from your question, and adding prerequisites that way is "
            "switched off (learner_text_gaps.create_prerequisites_enabled), so it is not served. "
            "Turn the switch back on to practise it again.",
            details={"learning_object_id": learning_object.id},
        )
    raise SidecarError(
        INACTIVE_LEARNING_OBJECT_ERROR_CODE,
        f"{learning_object.title} is {learning_object.status}, so its practice is not served. "
        "Set the learning object back to active to practise it again.",
        details={"learning_object_id": learning_object.id, "status": learning_object.status},
    )


def refuse_generated_probe_door(ctx_origin: RequestOrigin | None, repository: Any, item: PracticeItem,
                                *, serve: bool, phone_probes: bool = False,
                                owned: Callable[[], None] | None = None) -> None:
    """FG1 §4.2: every serve door for a generated probe, before its text leaves.

    A session serve claims the one administration (keyed to surface and the item's open
    presentation), atomically; a re-open of that same administration passes. Reserved for its
    workflow until then, and closed afterwards. One not yet admitted is not served at all: a
    publication a crash interrupted stays parked. A read with no session (feedback, the inspector)
    never burns, and sees it only once it has been served. An item with no identity passes, and the
    ledger is read whatever the switch says: burns persist after a rollback.

    The phone (FG1 §10 as amended by mobile v2 V3, owner decision D3): with ``phone_probes``
    (:func:`~learnloop_sidecar.request_origin.phone_probes_on`) a phone's session serve takes the
    same path under the phone's surface, so the claim is the phone's: a probe served on one device is
    refused on the other (``generated_probe_closed``), and each device's re-open of its own
    administration passes. Without it a phone never opens one.

    ``owned`` (the phone's, with ``phone_probes``; Codex review of V3, F1): the session-ownership check, run in the
    transaction that claims the burn, so a phone the session moved away from (or a sessionless phone door while
    another device owns the open session) is refused ``session_moved`` before it can burn the desktop's question.
    None for the desktop, whose claim is unchanged.
    """

    from learnloop.followup_serve import identity, workflow as followup_workflow
    from learnloop.followup_serve.gates import PHONE_SURFACE, SERVING_SURFACE

    if not identity.is_generated_probe(repository, item.id):
        return
    refusal = None
    from learnloop.followup_serve import delayed_access

    delayed = delayed_access.access(repository, item.id)
    if delayed is not None:
        refusal = _delayed_check_refusal(repository, item.id, delayed, serve=serve,
                                         surface=SERVING_SURFACE if ctx_origin is None else PHONE_SURFACE,
                                         owned=owned)
    elif not serve:
        if identity.door_refusal(repository, item.id) == identity.GENERATED_PROBE_RESERVED:
            refusal = identity.GENERATED_PROBE_RESERVED
    elif ctx_origin is not None and not phone_probes:
        refusal = identity.GENERATED_PROBE_RESERVED
    else:
        surface = SERVING_SURFACE if ctx_origin is None else PHONE_SURFACE
        row = followup_workflow.workflow_of_item(repository, item.id)
        state = repository.practice_item_state(item.id)
        if row is not None and row["state"] != followup_workflow.READY:
            # Its workflow doesn't offer it now: waiting, skipped, or already answered.
            burned = identity.door_refusal(repository, item.id, workflow_id=row["id"]) is not None
            refusal = identity.GENERATED_PROBE_CLOSED if burned else identity.GENERATED_PROBE_RESERVED
        elif state is not None and state.last_attempt_at is not None:
            refusal = identity.GENERATED_PROBE_CLOSED
        elif item.id in identity.closed_probe_ids(repository):
            refusal = _claim_refusal(repository, item.id, row, surface=surface, owned=owned)
        elif row is None and identity.door_refusal(repository, item.id) is not None:
            # Its workflow never bound it: an interrupted run's, which a retry retires.
            refusal = identity.GENERATED_PROBE_RESERVED
        elif state is None or not state.active:
            # Published and not admitted: parked until a retry or its review says otherwise.
            refusal = identity.GENERATED_PROBE_RESERVED
        elif row is not None and not followup_workflow.waiting_still_valid(repository, row):
            # §4.2: retired while unused, if its hypotheses closed first.
            followup_workflow.retire_waiting(repository, row, reason="hypotheses_closed")
            refusal = identity.GENERATED_PROBE_CLOSED
        else:
            refusal = _claim_refusal(repository, item.id, row, surface=surface, owned=owned)
    if refusal is not None:
        raise SidecarError(
            refusal,
            f"{item.id} is a single-use question and can't be opened here.",
            details={"practice_item_id": item.id},
        )


def _delayed_check_refusal(repository: Any, practice_item_id: str, access: str, *, serve: bool, surface: str,
                           owned: Callable[[], None] | None) -> str | None:
    """A lesson's generated delayed check at the item door, by the one decision (``followup_serve.delayed_access``).

    A read without a session shows it only once answered (its feedback). A serve opens it only as its own Check once:
    on or after its date and not exposed since it became ready (``serve_refusal``), then FG1's first-serve claim on
    this device; an open check re-opens on the device that took it, and an answered one never opens again (the
    claim alone reads probe presentations, which a Check once never has). Neither depends on ``mobile.phone_probes``:
    that switch is the diagnostic probes'; this check's own reservation and the phone's ordinary eligibility decide."""

    from learnloop.followup_serve import delayed_access, identity

    if not serve:
        if access == delayed_access.ANSWERED:
            return None
        return identity.GENERATED_PROBE_CLOSED if access == delayed_access.WITHDRAWN else identity.GENERATED_PROBE_RESERVED
    if access in (delayed_access.ANSWERED, delayed_access.WITHDRAWN):
        return identity.GENERATED_PROBE_CLOSED
    from learnloop.scheduling.lesson_delayed import serve_refusal

    refusal = serve_refusal(repository, practice_item_id)
    return refusal if refusal is not None else _claim_refusal(repository, practice_item_id, None, surface=surface,
                                                                owned=owned)


def _claim_refusal(repository: Any, practice_item_id: str, row: Any, *, surface: str,
                   owned: Callable[[], None] | None = None) -> str | None:
    """The atomic claim, against the presentation actually open for this item, not the id a
    caller or a workflow row remembers (it may have ended, and an absent one is no wildcard).
    ``surface`` is the requesting device's (the desktop's, or the phone's from mobile v2 V3): a
    claim another surface holds is refused. ``owned``, when given, runs first in the claim's
    transaction (raising ``session_moved``), so no adopt commits between the check and the burn."""

    if owned is None:
        return _claim(repository, practice_item_id, row, surface=surface)
    with repository.atomic():
        owned()
        return _claim(repository, practice_item_id, row, surface=surface)


def _claim(repository: Any, practice_item_id: str, row: Any, *, surface: str) -> str | None:
    from learnloop.followup_serve import identity

    open_presentation = repository.active_probe_presentation_for_item(practice_item_id)
    claim = identity.claim_serve(
        repository, practice_item_id, surface=surface,
        presentation_id=open_presentation.id if open_presentation is not None else None,
        workflow_id=(row or {}).get("id"),
    )
    return None if claim.granted else (claim.reason or identity.GENERATED_PROBE_CLOSED)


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

    from learnloop_sidecar.registry import ITEM_ID_FIELDS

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


def refuse_unservable_item(vault: LoadedVault, item: PracticeItem) -> None:
    """The item-level door: its LO's refusal, then the adoption kill switch."""

    refuse_inactive_learning_object(vault, item.learning_object_id)
    if practice_item_serving_block(vault, item) == REFERENCE_ADOPTION_DISABLED:
        raise SidecarError(
            REFERENCE_ADOPTION_DISABLED,
            f"{item.id} was adopted from a reader reference question, and adoption is "
            "switched off (tutor_qa.adopt_reference_questions), so it is not served. "
            "Turn the switch back on to practise it again.",
            details={"practice_item_id": item.id},
        )


def refuse_held_out_item(vault: LoadedVault, repository: Any, item: PracticeItem) -> None:
    """A session serve of an item reserved for a goal's held-out exam, or made
    from held-out material, is refused. The reservation is refused whatever the
    kill switch says (as a pick is, ``refuse_protected_pick``): the switch only
    governs the held-out-material rule. The verdict is
    ``exam_material.serve_refusals`` on the ``session_serve`` row, the one every
    probe door asks too."""

    why = serve_refusals(vault, repository, [item], surface="session_serve").get(str(item.id))
    if why == EXAM_RESERVED:
        raise SidecarError(
            EXAM_RESERVED_ERROR_CODE,
            f"{item.id}: {EXAM_RESERVED_PICK}.",
            details={"practice_item_id": item.id},
        )
    if why is not None:
        raise SidecarError(
            HELD_OUT_MATERIAL_ERROR_CODE,
            f"{item.id}: {HELD_OUT_ITEM_REFUSAL}.",
            details={"practice_item_id": item.id},
        )
