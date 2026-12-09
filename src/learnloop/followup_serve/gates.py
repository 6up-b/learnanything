"""The switches of follow-up generate and serve. A leaf: no store, no domain.

``generate_and_serve_on`` is the successor mvp-0.45's kill switch
``followup.generate_and_serve``: off, behaviour is mvp-0.44's and the stored
``probe.generation.auto_generate_on_entry`` applies.
"""

from __future__ import annotations

from typing import Any


#: The one surface with the pending and skip UI: the desktop.
#: The phone and the TUI keep the ordinary follow-up behaviour.
SERVING_SURFACE = "desktop"
#: The phone's request-origin surface name, used for its hand-off line.
PHONE_SURFACE = "phone"
#: The doors whose miss opens a workflow. The phone has the held feedback, *Continue without it* and
#: *Show anyway*, so a phone miss opens one too, recorded with the phone's surface. Its question is
#: served and answered on the desktop only while the phone serves no probes (``phone_probes`` off or
#: below its tag: every phone door then refuses a generated probe).
WORKFLOW_SURFACES = frozenset({SERVING_SURFACE, PHONE_SURFACE})
#: A factor the follow-up lane opened for its question. It owes no repair mapping, so the machine
#: check sweep leaves it out, and it closes when its question won't be asked.
RIVAL_CAUSES_FACTOR_VERSION = "followup_rival_causes_v1"


def generate_and_serve_on(config: Any) -> bool:
    section = getattr(config, "followup", None)
    return bool(getattr(section, "generate_and_serve", False))


def hypothesis_marks_on(config: Any) -> bool:
    """The marks' kill switch (``followup.hypothesis_marks``), at every algorithm version: a mark and an
    exposure are receipts, and an attributed opinion moves nothing. Off: no marks UI, no rows, and
    no context or reply carries a mark."""

    return bool(getattr(getattr(config, "followup", None), "hypothesis_marks", False))


def effective_auto_generate_on_entry(config: Any) -> bool:
    """True while generate and serve is on, whatever the file says. The stored value stays
    untouched for rollback, and off it is what applies."""

    if generate_and_serve_on(config):
        return True
    probe = getattr(config, "probe", None)
    generation = getattr(probe, "generation", None)
    return bool(getattr(generation, "auto_generate_on_entry", False))
