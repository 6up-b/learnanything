"""A lesson step's own inventory of the vault's practice items.

A step withholds a teacher turn that states an item's answer key and records which items each display reveals; both
read an item map. The map a host hands a step (the sidecar's snapshot, a phone host's) can lag the files: an item
another thread or process wrote since the host last adopted the vault is not in it, so a turn could state its key
unguarded and no reveal row would name it. So a step does not trust the host's map. At admission it reads every item
file itself and keeps, per file, the digest of the bytes it read together with the item parsed from those same bytes;
at each display or accounting boundary it reads every file again and re-parses only the files whose bytes changed.
Every item whose file a boundary read is then in that boundary's guards and reveal rows, whoever wrote it.

Invariants:

* The inventory belongs to the step. It starts from the files, never from the host's map, and it is never written back
  into the host's snapshot or the database: the watcher decides the database's item state by comparing files with the
  host's map, and an item written into that map behind its back would make it skip that work.
* An entry's digest and item come from one read. A host can hold an item that no longer matches the file (it replaced
  its item while the file changed back), so nothing is taken from it.
* The item map is built in the loader's order (subject folders sorted, files sorted, the last file of a duplicate id
  winning), so it names the same revision a fresh load would.
* An id the inventory held that no current file owns any more (deleted, renamed to another id, now unparsable) becomes
  a retained revision: still guarded and still accounted, since a host that loaded it earlier may serve it, but never in
  the item map, so never chosen as a candidate for a check, a forecast or a publication.
* Admission is complete only when every file settled: it parsed, or it failed to parse twice with the same bytes. A file
  whose bytes keep changing past one bound for the whole admission refuses the admission, before any model request. A
  refresh during a step never refuses: an unsettled file keeps its previous revision, or stays out until read whole.

A file written in place by an outside tool that pauses after a valid prefix parses as an item; no number of reads can
tell it from a finished save. LearnLoop's own item writes replace the file whole, so they never produce one.
"""

from __future__ import annotations

import hashlib
import time
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

from learnloop.vault.loader import (
    SETTLE_ATTEMPTS,
    SETTLE_PAUSE_SECONDS,
    load_learning_object_file,
    load_practice_item_file,
    subject_directories,
)
from learnloop.vault.models import LoadedVault, PracticeItem

UNSETTLED_CODE = "vault_unsettled"
UNSETTLED_MESSAGE = "One of your files is being saved; try again in a moment."

CURRENT = "current"
INVALID = "invalid"


class InventoryUnsettled(Exception):
    """Some item file kept changing for the whole admission bound: the inventory cannot be called complete."""

    def __init__(self, files: Sequence[str]) -> None:
        super().__init__(UNSETTLED_MESSAGE)
        self.files = list(files)


@dataclass(frozen=True)
class Entry:
    """One item file as last read: the digest of its bytes, the item parsed from them (None when they did not parse),
    and its status."""

    path: Path
    digest: bytes
    item: PracticeItem | None
    status: str


@dataclass(eq=False)
class StepVault(LoadedVault):
    """A step's vault: the host's vault for everything but items, which come from the step's own inventory."""

    inventory: Any = field(default=None, repr=False, compare=False)


class Inventory:
    def __init__(self, base: LoadedVault) -> None:
        values = {f.name: getattr(base, f.name) for f in fields(LoadedVault)}
        # Copies of the maps the step changes, so nothing it adds reaches the host's snapshot.
        values.update(practice_items={}, learning_objects=dict(base.learning_objects), concepts=dict(base.concepts),
                      issues=list(base.issues))
        self.vault = StepVault(**values, inventory=self)
        # The loader's own traversal, not the folders of the subject map: two folders declaring one subject id both
        # load their items, and the map keeps only one of them.
        self._folders = subject_directories(base.root)
        self._entries: dict[Path, Entry] = {}
        self._order: list[Path] = []
        self._added: dict[str, PracticeItem] = {}
        self.retained: dict[str, PracticeItem] = {}

    # -- reading ------------------------------------------------------------------------------------------------------

    def _listing(self) -> list[Path]:
        return [path for folder in self._folders for path in sorted((folder / "practice-items").glob("*.yaml"))]

    @staticmethod
    def _bytes(path: Path) -> tuple[bytes, bytes] | None:
        try:
            data = path.read_bytes()
        except FileNotFoundError:
            return None
        except OSError:
            # Unreadable for now: treated as bytes that do not parse, so settling decides whether it stays so.
            data = b"\x00unreadable"
        return data, hashlib.sha256(data).digest()

    def _parse(self, path: Path, data: bytes, digest: bytes) -> Entry:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            return Entry(path, digest, None, INVALID)
        from learnloop.vault.yaml_io import read_yaml_text

        # The loader's own item parser, fed the text already read (its fallback parser included), so the item is the
        # revision the digest names even if the file changes again meanwhile.
        item = load_practice_item_file(path, self.vault, issues=[], read_yaml_file=lambda _path: read_yaml_text(text))
        return Entry(path, digest, item, CURRENT if item is not None else INVALID)

    def _read(self, path: Path) -> Entry | None:
        read = self._bytes(path)
        return None if read is None else self._parse(path, *read)

    # -- admission ----------------------------------------------------------------------------------------------------

    def admit(self, *, wait_s: float, refuse: bool) -> None:
        """Read every item file; settle those that did not parse within one bound for the whole read (``wait_s`` from
        now). ``refuse``: raise :class:`InventoryUnsettled` when some file is still changing at the bound; otherwise
        leave it out, as a loader omits a file it cannot read.

        The bound is checked before each pause and before each re-read. The first scan always completes and a single
        read is never interrupted, so the whole effort can exceed the bound by at most one scan and one file read."""

        deadline = time.monotonic() + max(0.0, float(wait_s))
        self._order = self._listing()
        pending: dict[Path, Entry] = {}
        for path in self._order:
            entry = self._read(path)
            if entry is None:
                continue
            if entry.status == CURRENT:
                self._entries[path] = entry
            else:
                pending[path] = entry
        # The bound covers the whole effort: it is checked before each pause and before each re-read, so a first scan
        # that used it up is not followed by one more pause and pass.
        while pending and time.monotonic() < deadline:
            time.sleep(min(SETTLE_PAUSE_SECONDS, max(0.0, deadline - time.monotonic())))
            for path, last in list(pending.items()):
                if time.monotonic() >= deadline:
                    break
                entry = self._read(path)
                if entry is None:
                    del pending[path]
                elif entry.status == CURRENT or entry.digest == last.digest:
                    # Parsed now, or failed twice on the same bytes: settled either way.
                    self._entries[path] = entry
                    del pending[path]
                else:
                    pending[path] = entry
        if pending and refuse:
            raise InventoryUnsettled(sorted(_relative(self.vault.root, path) for path in pending))
        self._rebuild()

    # -- refreshing ---------------------------------------------------------------------------------------------------

    def refresh(self) -> None:
        """Read every item file again; parse only the files whose bytes changed. Writes nothing anywhere."""

        self._order = self._listing()
        listed = set(self._order)
        for path in [path for path in self._entries if path not in listed]:
            del self._entries[path]
        for path in self._order:
            read = self._bytes(path)
            if read is None:
                self._entries.pop(path, None)
                continue
            data, digest = read
            previous = self._entries.get(path)
            if previous is not None and previous.digest == digest:
                continue
            entry = self._parse(path, data, digest)
            if entry.status != CURRENT:
                entry = self._settle(path, entry)
                if entry is None:
                    continue  # still changing: the previous revision (if any) stands until a refresh reads it whole
            self._entries[path] = entry
        self._rebuild()

    def _settle(self, path: Path, first: Entry) -> Entry | None:
        """A changed file that did not parse, read again within the loader's own retry allowance: parsed, or the same
        bytes twice (settled invalid); None when it kept changing."""

        last = first
        for _attempt in range(max(1, SETTLE_ATTEMPTS - 1)):
            time.sleep(SETTLE_PAUSE_SECONDS)
            entry = self._read(path)
            if entry is None:
                return None
            if entry.status == CURRENT or entry.digest == last.digest:
                return entry
            last = entry
        return None

    def _rebuild(self) -> None:
        previous = self.vault.practice_items
        current: dict[str, PracticeItem] = {}
        for path in self._order:
            entry = self._entries.get(path)
            if entry is not None and entry.status == CURRENT and entry.item is not None:
                # Assigned in the loader's order: a duplicate id resolves to the last file, as a fresh load does.
                current[entry.item.id] = entry.item
        for item_id in [item_id for item_id in self._added if item_id in current]:
            del self._added[item_id]  # its own file has been read back
        for item_id, item in self._added.items():
            current.setdefault(item_id, item)
        for item_id, item in previous.items():
            if item_id not in current:
                self.retained[item_id] = item
        for item_id in current:
            self.retained.pop(item_id, None)
        self.vault.practice_items = current

    # -- the step's own writes ----------------------------------------------------------------------------------------

    def add_item(self, item: PracticeItem) -> None:
        """An item the step wrote itself, known before its file is read back by the next refresh."""

        self._added[item.id] = item
        self.vault.practice_items[item.id] = item
        self.retained.pop(item.id, None)


def _relative(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.name


def admit(base: LoadedVault, *, wait_s: float | None = None) -> StepVault:
    """A step's vault with a complete item inventory read from the files now. Raises :class:`InventoryUnsettled` when a
    file keeps changing past ``wait_s`` (the lesson lock's admission wait by default), with nothing written."""

    from learnloop.teacher.step_lock import ADMISSION_WAIT_S

    inventory = Inventory(base)
    inventory.admit(wait_s=ADMISSION_WAIT_S if wait_s is None else wait_s, refuse=True)
    return inventory.vault


def read_items(base: LoadedVault) -> StepVault:
    """An item-only read for a caller outside a step (a boundary, a screen job): never refuses; a file that does not
    settle at once is left out, as a loader leaves out a file it cannot read."""

    inventory = Inventory(base)
    inventory.admit(wait_s=0.0, refuse=False)
    return inventory.vault


def at_boundary(vault: LoadedVault) -> LoadedVault:
    """The vault a display or accounting boundary reads: a step's vault refreshed in place (one fixed view until its
    next boundary), or, outside a step, a fresh item-only read."""

    inventory = vault.inventory if isinstance(vault, StepVault) else None
    if inventory is not None:
        inventory.refresh()
        return vault
    return read_items(vault)


def pinned(vault: LoadedVault) -> LoadedVault:
    """The items as ``vault`` holds them now, fixed: a later boundary refreshes a step's vault in place, and an answer
    must be graded and applied against the revision it was graded on, not one that appeared during the grader's wait."""

    copy = _copy(vault)
    copy.practice_items = dict(vault.practice_items)
    return copy


def retained_items(vault: LoadedVault) -> list[PracticeItem]:
    """Revisions a step's inventory held that no current file owns: guarded and accounted, never candidates."""

    inventory = vault.inventory if isinstance(vault, StepVault) else None
    return sorted(inventory.retained.values(), key=lambda item: item.id) if inventory is not None else []


def add_item(vault: LoadedVault, item: PracticeItem) -> None:
    """Record an item the step just wrote. Outside a step nothing is recorded: the host's map is never changed here,
    and a later boundary's read finds the file."""

    if isinstance(vault, StepVault) and vault.inventory is not None:
        vault.inventory.add_item(item)


def with_learning_objects(vault: LoadedVault, learning_object_ids: Iterable[str]) -> LoadedVault:
    """``vault`` with the learning objects the step created (and the concepts file they were written beside) read from
    their files. A step's vault is extended in place; any other vault is copied first, so a host's map never changes."""

    wanted = [str(lo) for lo in learning_object_ids if str(lo) not in vault.learning_objects]
    if not wanted:
        return vault
    target = vault if isinstance(vault, StepVault) else _copy(vault)
    from learnloop.vault.loader import load_concepts_file
    from learnloop.vault.paths import VaultPaths

    concepts = load_concepts_file(VaultPaths(target.root, target.config).concepts_path)
    if concepts is not None:
        target.concepts = dict(concepts)
    for lo_id in wanted:
        path = learning_object_file(target.root, lo_id)
        learning_object = load_learning_object_file(path, target, issues=[]) if path is not None else None
        if learning_object is not None:
            target.learning_objects[learning_object.id] = learning_object
    return target


def learning_object_file(root: Path, learning_object_id: str) -> Path | None:
    """The file a learning object is written in, found by its id (the writers' own lookup)."""

    matches = sorted(Path(root).glob(f"subjects/*/learning-objects/{learning_object_id}.yaml"))
    return matches[0] if matches else None


def _copy(base: LoadedVault) -> LoadedVault:
    values = {f.name: getattr(base, f.name) for f in fields(LoadedVault)}
    values.update(learning_objects=dict(base.learning_objects), concepts=dict(base.concepts))
    return LoadedVault(**values)


__all__ = ["CURRENT", "INVALID", "UNSETTLED_CODE", "UNSETTLED_MESSAGE", "Entry", "Inventory", "InventoryUnsettled",
           "StepVault", "add_item", "admit", "at_boundary", "pinned", "learning_object_file", "read_items", "retained_items",
           "with_learning_objects"]
