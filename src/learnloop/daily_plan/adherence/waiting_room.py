"""The phone's 2-minute waiting room: which of today's planned questions it offers, decided here.

An entry names a planned question by its id, its learning object's title, its kind and its estimate, never its
stem: the stem is the question, and showing it before the plan serves it would be an unrecorded exposure. The phone
opens an entry through the plan's own serving path (``plan_learner_pick``), so the serve is recorded as any plan
serve is. Only a question whose practice mode is one of the pen-free micro-drill kinds is offered: an ordinary recall
question is not a setup-only drill, and no mode defaults to one.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

#: The longest a waiting-room drill may take, inside the room's two minutes.
MAX_WAITING_ROOM_SECONDS = 90

#: The practice modes that are pen-free micro-drills, by the waiting room's kind. A mode not named here is not offered.
KIND_BY_MODE: dict[str, str] = {
    "re3_setup_only": "re3_setup_only",
    "setup_only": "re3_setup_only",
    "re3_spot_it": "re3_spot_it",
    "spot_it": "re3_spot_it",
    "spoken_explain_back": "spoken_explain_back",
    "pass2_contrast": "pass2_contrast",
    "contrast": "pass2_contrast",
}


def waiting_room_entries(planned: Iterable[Any], practice_items: Mapping[str, Any], titles: Mapping[str, str],
                         deferred: Iterable[str]) -> list[dict[str, Any]]:
    """Today's open planned questions the waiting room may offer, in plan order: unresolved, not displaced, not put
    off, at most :data:`MAX_WAITING_ROOM_SECONDS`, and of a micro-drill kind."""

    held = set(deferred)
    seen: set[str] = set()
    entries: list[dict[str, Any]] = []
    for item in planned:
        item_id = str(item.practice_item_id)
        if item.resolved or item.displaced or item_id in held or item_id in seen:
            continue
        practice_item = practice_items.get(item_id)
        kind = KIND_BY_MODE.get(str(getattr(practice_item, "practice_mode", "") or ""))
        seconds = round(float(item.est_minutes) * 60)
        if practice_item is None or kind is None or not 0 < seconds <= MAX_WAITING_ROOM_SECONDS:
            continue
        seen.add(item_id)
        entries.append({"practice_item_id": item_id, "title": titles.get(str(item.learning_object_id)) or "Quick check",
                        "kind": kind, "estimated_seconds": seconds})
    return entries


__all__ = ["KIND_BY_MODE", "MAX_WAITING_ROOM_SECONDS", "waiting_room_entries"]
