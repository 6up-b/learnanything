"""A lesson's generated delayed check at its own door: its lifecycle state (teacher TE6; FG1 §4.2's ``lesson_delayed``
row; spec_teacher_v2 §7.2).

The item door (``learnloop_sidecar.serving``) and the serve step read the check's state here:

* :data:`RESERVED`: published by its serve (``scheduling.lesson_delayed_serve``) and not opened yet. Only its own
  Check once opens it. Before its serve it is sealed: no item, no identity, and nothing for this module to answer.
* :data:`SERVED`: served once (a ``served`` burn) and not answered: open on the device that took it.
* :data:`ANSWERED`: an attempt exists. Its feedback may show the question and key; it is never served again, on any
  device (an attempt, not only a probe presentation, ends the administration).
* :data:`WITHDRAWN`: retired, or recorded missing or exposed (a failed screen, never written by its date, an answer
  shown since it became ready). Never shown, never served.

What every other door does with a check in these states is not decided here: a reserved, served or withdrawn check is
held for an assessment, as an exam item is (``content.sources.exam_material.held_items``), and the doors ask that
class. Both read the same rows the same way (``db.stores.assessment_hold``), so they cannot disagree.
"""

from __future__ import annotations

from typing import Any

from learnloop.db.stores import assessment_hold as store

#: The identity source this module is about (``followup_serve.identity.LESSON_DELAYED_SOURCE``).
SOURCE = store.DELAYED_SOURCE
RESERVED, SERVED, ANSWERED, WITHDRAWN = store.RESERVED, store.SERVED, store.ANSWERED, store.WITHDRAWN


def access(repository: Any, item_id: str) -> str | None:
    """The item's state, or None when it is not a lesson's delayed check."""

    with repository.connection() as connection:
        return store.delayed_check_states(connection, [item_id]).get(str(item_id))


__all__ = ["ANSWERED", "RESERVED", "SERVED", "SOURCE", "WITHDRAWN", "access"]
