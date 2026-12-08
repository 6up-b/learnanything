"""The hand-off of a paid answer's capture from the model-call layer to the receipt store (lesson steps spec §8.1).

``learnloop.ai.execution`` finishes a completed call's receipt inside :func:`finishing`, and the receipt store's finish
(``learnloop.db.stores.model_calls``) reads :func:`capture_in_finish` to commit the capture in the receipt's own
transaction, so no observer's event carries an object. :class:`ResultNotSaved` is what a capture raises when it cannot
commit (``learnloop.ai.errors`` re-exports it).

A leaf: it imports nothing of LearnLoop, so the AI layer and the stores may both import it.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

_finishing: ContextVar[Any] = ContextVar("paid_capture_finishing", default=None)


class ResultNotSaved(BaseException):
    """A paid answer came back but its capture (the answer stored restorably in the transaction that finishes its
    receipt, ``learnloop.db.stores.model_calls.PaidCapture``) could not commit within its window. The receipt stays
    ``started`` (the outcome is unknown) and nothing is sent again by itself.

    A ``BaseException``, as the writer fence's refusal is: no ``except Exception`` (an outage's translation to
    "unavailable", a fallback close, a broad grading handler) may take it for an ordinary failure, so it reaches the
    unit of work's own boundary, which names it (``result_unsaved``)."""


@contextmanager
def finishing(capture: Any) -> Iterator[None]:
    """A receipt is being finished with ``capture`` (None: an ordinary finish)."""

    token = _finishing.set(capture)
    try:
        yield
    finally:
        _finishing.reset(token)


def capture_in_finish() -> Any:
    """The capture of the receipt being finished now, for a receipt store's finish to commit in its own transaction
    (None for every other finish)."""

    return _finishing.get()


__all__ = ["ResultNotSaved", "capture_in_finish", "finishing"]
