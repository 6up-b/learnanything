"""Shared by the owner-copy scripts (``ad_surprise_kl``, ``offline_policy_readiness``, ``reveal_adjudication_stored``):
the refusal of a live vault, the input-untouched digests, the private report's path rules and its exclusive write,
and AD's events with the prefix-replay predictive that reads them.

Moved out of the H2/H3 difficulty four-way replay when the second version floor retired it (the label it measured
is gone; ``docs/reviews/refactor-floor-2-design.md`` §2.1). Read-only on every input; no model call.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Sequence
from contextlib import closing
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any


def load_ad_events(vault: Any, repository: Any) -> tuple[Any, Any]:
    from learnloop.adaptive_difficulty import replay as RP
    from learnloop.db.connection import connect

    settings = RP.ReplaySettings.from_config(vault.config)
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        events = RP.load_events(connection, vault, repository, settings=settings)
    return events, settings

def changes_state(kind: str, event: Any) -> bool:
    """Whether a stream entry can move AD's subject view: a claim, an opportunity, a trained attempt, or an
    attempt that closes reading windows. An attempt that trains nothing and closes nothing leaves it as it was."""

    if kind != "attempt":
        return True
    trains = event.eligible and event.spec is not None and event.category is not None
    return bool(trains or event.closes)

def has_table(connection: Any, name: str) -> bool:
    return connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                              (name,)).fetchone() is not None

@dataclass(frozen=True)
class Predictive:
    """AD's predictive success for one attempt, from AD's state as it stood before the attempt.

    ``tier``: ``item`` (the item's cell exists in AD's subject view: the item-conditioned predictive),
    ``population`` (AD can read the item but has no cell for it yet: the prediction reads the cell's population
    prior through AD's own projection), or ``default`` (AD cannot read the attempt at all: no spec, AD's
    material view unavailable, or an attempt AD never reads)."""

    p: float | None
    tier: str
    reason: str | None = None

def ad_predictive(events: Any, settings: Any) -> dict[str, Predictive]:
    """AD's predictive success ``p̄`` for every attempt AD's events hold, each from AD's replay of everything
    before it in AD's own order (a prefix replay, so a later answer never informs an earlier prediction).

    AD's own observer hook runs only before trained attempts; a repeat, which trains nothing, is exactly the
    attempt surprise most needs a prediction for, so the state before each attempt is rebuilt as a replay of
    the stream's prefix. Consecutive attempts with nothing state-changing between them share one replay."""

    from learnloop.adaptive_difficulty import model as M
    from learnloop.adaptive_difficulty import replay as RP
    from learnloop.adaptive_difficulty.predict import predict

    stream = events.ordered()
    out: dict[str, Predictive] = {}
    last_change = 0  # entries stream[:last_change] hold every state change seen so far
    cached: tuple[int, Any] | None = None
    for index, (kind, event) in enumerate(stream):
        if kind == "attempt":
            if event.spec is None:
                out[event.attempt_id] = Predictive(None, "default", event.reason or "no_spec")
            else:
                if cached is None or cached[0] != last_change:
                    prefix = stream[:last_change]
                    sub = replace(
                        events,
                        attempts=[e for k, e in prefix if k == "attempt"],
                        claims=[e for k, e in prefix if k == "claim"],
                        opportunities=[e for k, e in prefix if k == "opportunity"],
                    )
                    cached = (last_change, RP.run(sub, settings, trace=False))
                view = cached[1].subject
                # Couplings and loadings in force are read at the attempt's time, as the replay reads them.
                events.structure.now = event.at
                facet, capability = event.spec.cell()
                tier = "item" if view.bank.has(M.cell_name(facet, capability)) else "population"
                p = float(predict(view, event.spec, warmth=event.warmth).p_bar)
                out[event.attempt_id] = Predictive(p, tier, event.reason)
        if changes_state(kind, event):
            last_change = index + 1
    events.structure.now = math.inf
    return out

def database_digests(root: Path) -> dict[str, str]:
    """SHA-256 of every database under ``root``, its main file followed by its ``-wal`` (the input-untouched
    proof). A read-only open of a WAL database creates an empty ``-wal`` and a ``-shm``, so a missing ``-wal``
    and an empty one digest the same, and the ``-shm`` (an index of the ``-wal``, never content) is left out."""

    from learnloop.db.copies import is_companion_file_name, is_database_file_name

    digests: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or is_companion_file_name(path.name) or not is_database_file_name(path.name):
            continue
        digest = hashlib.sha256()
        for part in (path, path.with_name(path.name + "-wal")):
            if not part.is_file():
                continue
            with part.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1 << 20), b""):
                    digest.update(chunk)
        digests[str(path.relative_to(root))] = digest.hexdigest()
    return digests

def check_private_output(out: Path, *, inputs: Sequence[Path]) -> None:
    """Refuse a private report's path before anything is read: it must be a new regular file (no existing file,
    symlink or hard link is ever written through), outside every input copy, and not a device, a pipe or a stdout
    alias (``/dev``, ``/proc``), so values and ids never reach a terminal or an input database."""

    if out.is_symlink() or out.exists():
        raise SystemExit(f"--out {out} exists: a private report is written only to a new file")
    resolved = out.parent.resolve() / out.name
    if any(str(resolved).startswith(prefix) for prefix in ("/dev/", "/proc/", "/sys/")):
        raise SystemExit(f"--out {out} is not a regular file path")
    for root in inputs:
        try:
            resolved.relative_to(Path(root).resolve())
        except ValueError:
            continue
        raise SystemExit(f"--out {out} is inside the input copy {root}: the input is never written")

def write_private_output(out: Path, text: str, *, inputs: Sequence[Path]) -> None:
    """Write a private report to a new file created exclusively (``O_EXCL``, not following a symlink), after
    :func:`check_private_output` again (the path may have appeared meanwhile)."""

    import os

    check_private_output(out, inputs=inputs)
    out.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(text)

def refuse_live_vault(root: Path) -> None:
    home = Path.home()
    for name in ("learnloop-vaults", "learnloop-retired"):
        try:
            root.resolve().relative_to((home / name).resolve())
        except ValueError:
            continue
        raise SystemExit(f"refusing a live vault under ~/{name}: run on a backup-API copy")
