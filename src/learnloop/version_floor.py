"""The oldest supported tag: a vault below it is refused where it is opened.

``algorithm_versions.OLDEST_SUPPORTED`` is the floor (ADR-019). A vault whose
``learnloop.toml`` names a tag below it, or names none, is not served: every
door raises :class:`BelowOldestSupported`, which names the vault's tag, the
floor and the commands that bring the vault there. The doors that check:

* ``vault.loader.load_vault``: every CLI command, the desktop sidecar, the TUI,
  scripts, the MCP server's and the phone host's per-request loads;
* ``ops.doctor.run_doctor``, before ``--fix-state`` writes anything;
* the phone host's and the MCP server's attach, as their own ``SchemaMismatch``
  so a supervisor does not restart them in a loop;
* ``activation_journal.complete``: a journal whose upgrade starts below the
  floor is refused the same way, since completing it runs that link's code;
* ``substrate.shadow_rebuild.build_candidate_config``: a shadow rebuild cannot
  be forced below the floor.

A tag this code does not know (outside ``SUCCESSOR_CHAIN`` and not below the floor: a newer checkout's, or another
shape) is refused at the same doors with :class:`UnknownAlgorithmVersion`, a :class:`BelowOldestSupported` with no
route, so each door's handling of the floor's refusal covers it: no code here knows what such a vault means, and
serving it the head's rules would rewrite it under rules it was not written by.

This code has no upgrade below the floor (``learnloop.ops.upgrades`` starts at
it), so nothing here opens such a vault, ``learnloop upgrade`` included. Each
floor this code has passed left an annotated git tag on the last code that
still upgrades from below it (:data:`FLOOR_ROUTE`): ``pre-floor`` has the whole
chain to mvp-0.59, and ``pre-floor-mvp-0.84`` the table from mvp-0.58. The
refusal names the hops a vault's tag needs, oldest first
(:func:`upgrade_commands`). Tests that still build an old vault on purpose
register it through ``tests/helpers.py``'s ``allow_below_floor``, the only
caller of :func:`allow_below_floor_in_tests` (``tests/test_version_floor.py``
pins that nothing in ``src/`` or ``scripts/`` calls it).

Each hop is its tag's ``learnloop upgrade`` alone: at such a tag only the upgrade opens a vault below that tag's
own floor, so no other command it might ask for first can run there. The one link that asks for one is mvp-0.12's
same-cause guard (``recurrence guard``) on ``pre-floor``'s hop, when ``recurrence.require_guard`` is true; the
refusal then names the tag's documented switch that makes the guard advisory.

This module is a leaf: it imports only ``algorithm_versions``.
"""

from __future__ import annotations

import re
import shlex
from pathlib import Path

from learnloop.algorithm_versions import (
    FIGURE_WAIT_ALGORITHM_VERSION,
    LATEST_ALGORITHM_VERSION,
    OLDEST_SUPPORTED,
    RECURRENCE_GROUP_ALGORITHM_VERSION,
    SUCCESSOR_CHAIN,
)

_TAG = re.compile(r"^mvp-0\.(\d+)$")

#: The annotated git tag on the last commit with the whole upgrade chain (mvp-0.6 to mvp-0.59; ADR-019's first floor).
PRE_FLOOR_TAG = "pre-floor"
#: The annotated git tag on the last commit whose upgrade table runs from mvp-0.58 (ADR-019's second floor). The
#: orchestrator places it on the floor move's first parent; its upgrade takes a vault at mvp-0.58 or later past the
#: current floor.
SECOND_FLOOR_TAG = "pre-floor-mvp-0.84"

#: The route from below the floor, one hop per floor this code has passed, oldest first: ``(the oldest tag that
#: hop's code opens, its git tag)``. ``None`` opens any tag (``pre-floor`` has the whole chain). A vault takes every
#: hop from the last one that opens its tag. Raising the floor again appends a hop.
FLOOR_ROUTE: tuple[tuple[str | None, str], ...] = (
    (None, PRE_FLOOR_TAG),
    (FIGURE_WAIT_ALGORITHM_VERSION, SECOND_FLOOR_TAG),
)

#: On ``pre-floor``'s code, a vault below the chain's first tag (mvp-0.9) takes one ``--to`` step per tag before
#: the chained upgrade accepts it: the chain's links refuse anything older than mvp-0.9.
_PRE_CHAIN_STEPS: tuple[str, ...] = ("mvp-0.7", "mvp-0.8", "mvp-0.9")

#: Vault roots a test built below the floor on purpose. Only ``tests/helpers.py`` adds to it. A process-wide set,
#: not a context variable, because the vault is opened later from worker threads that start with an empty context.
#: A root stays registered after its test, for a fixture that outlives one test.
_TEST_ROOTS: set[Path] = set()
#: Whether the running test registered a vault below the floor. While it is set, every vault opens: such a test
#: also opens copies of its vault (its own, or production's scratch copies, such as an apply's dry run) at roots
#: nothing registered. ``tests/conftest.py`` clears it after each test.
_TEST_OPEN: list[bool] = [False]


def _number(tag: str) -> int | None:
    match = _TAG.match(tag)
    return int(match.group(1)) if match else None


def is_below_floor(tag: str | None) -> bool:
    """Whether a vault at ``tag`` is below the floor. ``None`` (no tag named) is: such a vault predates the key.

    A tag of another shape, or one newer than this code knows, is not judged here."""

    if tag is None:
        return True
    number = _number(tag)
    floor = _number(OLDEST_SUPPORTED)
    assert floor is not None
    return number is not None and number < floor


def is_unknown(tag: str | None) -> bool:
    """Whether ``tag`` is one this code does not know: named, not below the floor, and not in the chain."""

    return tag is not None and not is_below_floor(tag) and tag not in SUCCESSOR_CHAIN


def refused_tag(tag: str | None) -> bool:
    """Whether a vault at ``tag`` is refused: below the floor (or no tag), or a tag this code does not know."""

    return is_below_floor(tag) or is_unknown(tag)


def _worktree(git_tag: str) -> str:
    """Where a hop checks its code out: beside the LearnLoop checkout its commands run in."""

    return f"../learnloop-{git_tag}"


def route_tags(tag: str | None) -> tuple[str, ...]:
    """The git tags a vault at ``tag`` goes through, oldest first: every hop from the last one that opens its tag."""

    number = _number(tag) if tag is not None else None
    start = 0
    for index, (opens_from, _git_tag) in enumerate(FLOOR_ROUTE):
        if opens_from is None or (number is not None and number >= _number(opens_from)):  # type: ignore[operator]
            start = index
    return tuple(git_tag for _opens_from, git_tag in FLOOR_ROUTE[start:])


def upgrade_commands(vault_root: Path, tag: str | None) -> tuple[str, ...]:
    """The commands that bring a vault at ``tag`` to the floor, in order, run in a LearnLoop checkout.

    The one place that names the route. This code upgrades only from the floor up, so each hop runs the code of
    its git tag in a worktree of its own (``uv run`` builds its environment there), and the vault then opens here,
    at the last hop's latest tag. On ``pre-floor``'s hop a vault older than the chain first takes one ``--to`` step
    per tag below mvp-0.9."""

    root = shlex.quote(str(vault_root))
    number = _number(tag) if tag is not None else None
    commands: list[str] = []
    for git_tag in route_tags(tag):
        upgrade = f"uv run --directory {_worktree(git_tag)} learnloop upgrade"
        commands.append(f"git worktree add {_worktree(git_tag)} {git_tag}")
        if git_tag == PRE_FLOOR_TAG:
            commands.extend(f"{upgrade} --to {step} --vault {root}" for step in _PRE_CHAIN_STEPS
                            if number is None or number < _number(step))  # type: ignore[operator]
        commands.append(f"{upgrade} --vault {root}")
    return tuple(commands)


#: ``pre-floor``'s link to this tag refuses until the same-cause guard passes when ``recurrence.require_guard`` is
#: true, and asks for ``learnloop recurrence guard``, which there (as here) refuses a vault below the floor: only
#: ``learnloop upgrade`` opens one. The tag's own documented switch makes the guard advisory.
_GUARDED_TAG = RECURRENCE_GROUP_ALGORITHM_VERSION
_GUARD_ROUTE = (
    f" Its config sets recurrence.require_guard = true, so {PRE_FLOOR_TAG}'s upgrade refuses at {_GUARDED_TAG} "
    "until the same-cause guard passes, and `learnloop recurrence guard` cannot run on a vault below the floor "
    f"there or here: set `recurrence.require_guard = false` under [recurrence] (the default) first, and the "
    "upgrade reports the guard's status instead of refusing."
)


class BelowOldestSupported(RuntimeError):
    """A vault (or an unfinished upgrade's journal) below the oldest supported tag: it is not opened."""

    def __init__(self, vault_root: Path, tag: str | None, *, journal: tuple[str, str] | None = None,
                 guard_required: bool = False) -> None:
        self.vault_root = Path(vault_root)
        self.tag = tag
        self.floor = OLDEST_SUPPORTED
        self.journal = journal
        start = tag if journal is None else journal[0]
        self.commands = upgrade_commands(self.vault_root, start)
        # Only a route that crosses the guarded link meets the guard.
        self.guard_gates_route = guard_required and (start is None or _number(start) is None
                                                     or _number(start) < _number(_GUARDED_TAG))  # type: ignore[operator]
        super().__init__(self._message())

    def _message(self) -> str:
        then = ", then ".join(f"`{command}`" for command in self.commands)
        tags = route_tags(self.tag if self.journal is None else self.journal[0])
        holders = (f"the code tagged {tags[0]} has it" if len(tags) == 1 else
                   "the code tagged " + ", then the code tagged ".join(tags) + ", have it")
        route = (
            f"This LearnLoop has no upgrade below {self.floor}; {holders}. In your "
            f"LearnLoop checkout, run {then}; then open the vault here."
        ) + (_GUARD_ROUTE if self.guard_gates_route else "")
        if self.journal is not None:
            predecessor, target = self.journal
            return (
                f"{self.vault_root} has an unfinished upgrade from {predecessor} to {target}, which starts below "
                f"{self.floor}, the oldest version this LearnLoop opens. {route}"
            )
        if self.tag is None:
            return (
                f"{self.vault_root}'s learnloop.toml names no algorithm_version, so the vault is older than "
                f"{self.floor}, the oldest version this LearnLoop opens. Add `algorithm_version = \"mvp-0.6\"` "
                f"under [algorithms] first. {route}"
            )
        return (
            f"{self.vault_root} is at {self.tag}, older than {self.floor}, the oldest version this LearnLoop "
            f"opens. {route}"
        )


class UnknownAlgorithmVersion(BelowOldestSupported):
    """A vault (or an unfinished upgrade's journal) at a tag this code does not know: it is not opened. A
    :class:`BelowOldestSupported` so every door that refuses one refuses this too; it has no upgrade route."""

    def __init__(self, vault_root: Path, tag: str | None, *, journal: tuple[str, str] | None = None) -> None:
        self.vault_root = Path(vault_root)
        self.tag = tag
        self.floor = OLDEST_SUPPORTED
        self.journal = journal
        self.commands = ()
        self.guard_gates_route = False
        RuntimeError.__init__(self, self._message())

    def _message(self) -> str:
        known = (f"This LearnLoop knows {OLDEST_SUPPORTED} to {LATEST_ALGORITHM_VERSION}: a newer LearnLoop wrote "
                 "this vault, or its learnloop.toml names a tag of another shape. Open it with the LearnLoop that "
                 "wrote it, or update this checkout first.")
        if self.journal is not None:
            predecessor, target = self.journal
            return (f"{self.vault_root} has an unfinished upgrade from {predecessor} to {target}, a tag this "
                    f"LearnLoop does not know. {known}")
        return f"{self.vault_root} is at {self.tag}, a tag this LearnLoop does not know. {known}"


def may_open_below_floor(vault_root: Path) -> bool:
    """Whether this vault opens below the floor here: only a test that built it on purpose (or its copies)."""

    return _TEST_OPEN[0] or Path(vault_root).resolve() in _TEST_ROOTS


def refuse_below_floor(vault_root: Path, config) -> None:
    """Raise :class:`BelowOldestSupported` if the vault's config (a ``LearnLoopConfig`` loaded from its
    ``learnloop.toml``) is below the floor, or names no tag, unless this vault may be opened anyway."""

    algorithms = config.algorithms
    # The field has a default for configs built in code; a vault's file must say which tag it is at.
    tag = algorithms.algorithm_version if "algorithm_version" in algorithms.model_fields_set else None
    if is_unknown(tag):
        raise UnknownAlgorithmVersion(Path(vault_root).resolve(), tag)
    if is_below_floor(tag) and not may_open_below_floor(vault_root):
        recurrence = getattr(config, "recurrence", None)
        raise BelowOldestSupported(Path(vault_root).resolve(), tag,
                                   guard_required=bool(getattr(recurrence, "require_guard", False)))


def refuse_journal_below_floor(vault_root: Path, predecessor: str, target: str) -> None:
    """Raise :class:`BelowOldestSupported` for a journalled upgrade from below the floor, unless allowed."""

    if is_unknown(predecessor) or is_unknown(target):
        raise UnknownAlgorithmVersion(Path(vault_root).resolve(), target, journal=(predecessor, target))
    if is_below_floor(predecessor) and not may_open_below_floor(vault_root):
        raise BelowOldestSupported(Path(vault_root).resolve(), target, journal=(predecessor, target))


def allow_below_floor_in_tests(vault_root: Path) -> None:
    """Let a test's vault below the floor, and for the rest of that test any vault, open
    (``tests/helpers.py``'s ``allow_below_floor`` only)."""

    _TEST_ROOTS.add(Path(vault_root).resolve())
    _TEST_OPEN[0] = True


def end_test_allowance() -> None:
    """Close the running test's allowance (``tests/conftest.py``, after each test)."""

    _TEST_OPEN[0] = False


__all__ = [
    "FLOOR_ROUTE",
    "PRE_FLOOR_TAG",
    "SECOND_FLOOR_TAG",
    "BelowOldestSupported",
    "UnknownAlgorithmVersion",
    "allow_below_floor_in_tests",
    "end_test_allowance",
    "is_below_floor",
    "is_unknown",
    "may_open_below_floor",
    "refuse_below_floor",
    "refuse_journal_below_floor",
    "refused_tag",
    "route_tags",
    "upgrade_commands",
]
