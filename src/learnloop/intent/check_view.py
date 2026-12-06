"""What a read may return while an inline check is open and its answer can still be cold (the check's view).

One predicate for the reads the desktop's door acts on (``learnloop_sidecar.check_door``): :func:`view` says whether
an inline administration is open and, if so, whether its answer can still settle the check cold (``COLD``) or not
(``PRACTICE``). While it is cold:

* a book passage in the give-away set (:class:`GiveAway`, the set the inline check held before this door existed)
  is not sent: the read keeps its place and sends no text, unless the learner opened it (a grant, below);
* a pad block's words are not sent if they were already in a pad when the check began (the ``BEGUN`` marker), or if
  they are new but the learner did not write them (a transcription or a copied reply landing after the begin: the
  version's recorded provenance), unless an opening measured exactly them.

**Openings.** ``inline_administration.expose`` measures what the server stores and sends for the opened thing (a
passage's text, a pad block's body, an exchange's question and answer) with the existing overlap rule and cutoff, and
records exactly that as a grant: the passage, or the block or exchange with the digest of the words measured. An
opening that cannot be measured is charged at the priming threshold, which leaves no candidate cold.

**Practice and release.** The view is cold while the administration is not released and some current candidate of the
check can be served cold now (the Check once decision over the reveal ledger: ``CheckState.eligible``). The first time
it is found otherwise a ``RELEASED`` event is written on the administration (``inline_administration.mark_released``),
and :func:`released` reads it first: the same administration is never cold again, even after a hold lapses.

Nothing here writes. It reads the administration, the serving view, coverage (injected: ``intent`` must not import
``source_retrieval``) and the pads' version rows.
"""
from __future__ import annotations

import hashlib
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from learnloop.algorithm_versions import inline_checks_on
from learnloop.clock import Clock, SystemClock
from learnloop.db.stores import check_administrations as store

#: No inline administration is open (or the vault is below the inline checks' tag).
NONE = "none"
#: The exposure event begin writes first: the last pad block version that existed when the check began (a monotonic
#: row number, never a time), so the reads can tell words written since from words that were already there.
BEGUN = "begun"
#: The exposure event written the first time the administration is found no longer cold (``inline_administration``):
#: from then on it is never cold again.
RELEASED = "released"
#: The pad versions the learner wrote (``pad_block_versions.provenance``): only their new words show while cold. Words a
#: transcription, a copied reply, a quote or LearnLoop wrote after the begin are held as words already there are.
LEARNER_WRITES = frozenset({"learner", "learner_correction"})
#: An administration is open and some candidate of its check can still be answered cold now.
COLD = "cold"
#: An administration is open and no candidate can be answered cold now: nothing is held.
PRACTICE = "practice"

#: ``covered(learning_object_ids) -> {lo_id: {(extraction_id, section_id)}} | None``, as ``inline_administration``
#: takes it: per LO, the sections judged to treat it; None when coverage cannot be read at all.
Covered = Callable[[Sequence[str]], "dict[str, set[tuple[str, str]]] | None"]
#: ``host_places(repository, learning_object_ids) -> (sections, readings)``: where each LO is taught as the desks place
#: it (``inline_administration.host_places``, passed in: that module builds on this one).
HostPlaces = Callable[[Any, Iterable[str]], "tuple[set[tuple[str, str]], set[str]]"]


def digest(text: str) -> str:
    """The fingerprint a grant keeps of the words it measured (what was shown is exactly what was measured)."""

    return hashlib.sha256(str(text or "").encode("utf-8")).hexdigest()


def exchange_text(question_md: Any, answer_md: Any) -> str:
    """An exchange's words as an opening measures them and a grant fingerprints them."""

    return f"{question_md or ''}\n{answer_md or ''}"


@dataclass(frozen=True)
class Grants:
    """What openings measured and so may be sent while the check is cold."""

    spans: frozenset[tuple[str, str]] = frozenset()
    #: (block_id, digest of the body measured)
    blocks: frozenset[tuple[str, str]] = frozenset()
    #: (question event id, digest of its question and answer measured)
    exchanges: frozenset[tuple[str, str]] = frozenset()

    @classmethod
    def of(cls, exposure: Iterable[Mapping[str, Any]]) -> Grants:
        spans: set[tuple[str, str]] = set()
        blocks: set[tuple[str, str]] = set()
        exchanges: set[tuple[str, str]] = set()
        for event in exposure:
            granted = event.get("granted") or {}
            spans.update((str(a), str(b)) for a, b in granted.get("spans") or ())
            blocks.update((str(a), str(b)) for a, b in granted.get("blocks") or ())
            exchanges.update((str(a), str(b)) for a, b in granted.get("exchanges") or ())
        return cls(frozenset(spans), frozenset(blocks), frozenset(exchanges))


class GiveAway:
    """The book passages a cold check's answer may be read from, before any model judges passages: exactly what the
    inline check held before this door existed: the commitment's anchors, the sections judged to treat the check's
    learning objects and their host sections, and any passage the section map cannot place (it cannot be judged). An
    item's recorded provenance and a book's recorded solution wait for the Decider's verdicts. An LO with no coverage
    judgment has its host readings held whole; with no host either, or coverage unreadable, every reading is (fail
    closed)."""

    def __init__(self, repository: Any, *, learning_object_ids: Sequence[str], exact: Iterable[tuple[str, str]],
                 covered: Covered, host_places: HostPlaces) -> None:
        from learnloop.intent.inline_checks import _Sections

        by_lo = covered(list(learning_object_ids))
        hosts, _readings = host_places(repository, learning_object_ids)
        uncovered = [lo for lo in learning_object_ids if by_lo is not None and not by_lo.get(lo)]
        uncovered_hosts = {lo: host_places(repository, [lo]) for lo in uncovered}
        self.whole_everywhere = by_lo is None or any(not places for places, _r in uncovered_hosts.values())
        self.whole_readings = {reading for _places, readings in uncovered_hosts.values() for reading in readings}
        self.sections_covered: set[tuple[str, str]] = set().union(*(by_lo or {}).values()) | hosts
        self.exact = {(str(extraction), str(span)) for extraction, span in exact if extraction and span}
        self._sections = _Sections(repository)

    @property
    def fell_back(self) -> bool:
        """Whether some reading is held whole because coverage could not say which of its passages matter."""

        return self.whole_everywhere or bool(self.whole_readings)

    def veiled(self, extraction_id: str, span_id: str) -> bool:
        extraction_id, span_id = str(extraction_id or ""), str(span_id or "")
        if self.whole_everywhere or extraction_id in self.whole_readings or (extraction_id, span_id) in self.exact:
            return True
        section_id = self._sections.section_of(extraction_id, span_id)
        # A passage the section map does not place (a span it lacks, or a reading whose structure cannot load)
        # cannot be judged: held.
        return section_id is None or (extraction_id, section_id) in self.sections_covered


@dataclass(frozen=True)
class CheckView:
    state: str = NONE
    administration_token: str | None = None
    opened_at: str = ""
    give_away: GiveAway | None = None
    grants: Grants = field(default_factory=Grants)
    #: The last pad block version row that existed when the check began (``BEGUN``); None for an administration begun
    #: before it was recorded (every pad body is then treated as already there).
    pad_versions_through: int | None = None

    @property
    def cold(self) -> bool:
        return self.state == COLD

    def passage_hidden(self, extraction_id: str, span_id: str) -> bool:
        """A book passage this read must not send (in the give-away set, not opened)."""

        if not self.cold or self.give_away is None:
            return False
        if (str(extraction_id or ""), str(span_id or "")) in self.grants.spans:
            return False
        return self.give_away.veiled(extraction_id, span_id)

    def block_shown(self, block_id: str, body_md: Any, earlier: set[str], provenance: str | None = None) -> bool:
        """A pad block's words may be sent: nothing is held, an opening measured exactly these words, or these words
        were not in any pad when the check began (``earlier``: the bodies, among those asked about, that were) and the
        learner wrote them (``provenance``, the head version's; None when unknown, taken as the learner's). A move, a
        duplicate or a kept copy of words that were already there is held, and so are new words a transcription, a
        copied reply or a quote wrote."""

        if not self.cold:
            return True
        body = str(body_md or "")
        if (str(block_id), digest(body)) in self.grants.blocks:
            return True
        return body not in earlier and (provenance is None or provenance in LEARNER_WRITES)


def earlier_bodies(repository: Any, through: int | None, bodies: Iterable[str]) -> set[str]:
    """Which of ``bodies`` some pad block version up to row ``through`` already had (all of them when ``through`` is
    unknown: an administration begun before the marker was recorded holds every pad's words)."""

    wanted = sorted({str(body or "") for body in bodies})
    if not wanted:
        return set()
    if through is None:
        return set(wanted)
    marks = ",".join("?" for _ in wanted)
    with repository.connection() as connection:
        rows = connection.execute(f"SELECT DISTINCT body_md FROM pad_block_versions WHERE rowid <= ? AND "
                                  f"COALESCE(body_md, '') IN ({marks})", (int(through), *wanted)).fetchall()
    return {str(row[0] or "") for row in rows}


def pad_versions_now(connection: Any) -> int:
    """The last pad block version row now (0 with none): what begin records as ``BEGUN``."""

    present = connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'pad_block_versions'"
                                 ).fetchone()
    row = connection.execute("SELECT COALESCE(MAX(rowid), 0) FROM pad_block_versions").fetchone() if present else None
    return int(row[0]) if row else 0


NO_CHECK = CheckView()


def open_administration(repository: Any) -> dict[str, Any] | None:
    """The open inline administration, or None (no table yet: none)."""

    with repository.connection() as connection:
        return store.open_administration(connection) if store.table_present(connection) else None


def check_state(vault: Any, repository: Any, commitment_id: str, *, clock: Clock | None = None) -> Any:
    """The check's serving state now (``CheckState``), or None when it is no pending check."""

    from learnloop.scheduling.intent.serving import intent_serving

    serving = intent_serving(vault, repository, now=(clock or SystemClock()).now(), force=True)
    return None if serving is None else serving.checks.get(commitment_id)


def view(vault: Any, repository: Any, *, covered: Covered, host_places: HostPlaces, clock: Clock | None = None,
         admin: Mapping[str, Any] | None = None) -> CheckView:
    """The check's view now (module docstring). ``admin``: the open administration when the caller read it."""

    if vault is None or repository is None or not inline_checks_on(vault.config):
        return NO_CHECK
    admin = admin if admin is not None else open_administration(repository)
    if admin is None or admin.get("state") != "open":
        return NO_CHECK
    token = str(admin["administration_token"])
    if released(admin):
        return CheckView(state=PRACTICE, administration_token=token, opened_at=str(admin.get("opened_at") or ""))
    check = check_state(vault, repository, str(admin["commitment_id"]), clock=clock)
    if check is None or not check.pending or not check.eligible:
        return CheckView(state=PRACTICE, administration_token=token, opened_at=str(admin.get("opened_at") or ""))
    give_away = give_away_for(vault, repository, admin, check, covered=covered, host_places=host_places)
    begun = next((event for event in admin.get("exposure") or () if event.get("kind") == BEGUN), None)
    return CheckView(state=COLD, administration_token=token, opened_at=str(admin.get("opened_at") or ""),
                     give_away=give_away, grants=Grants.of(admin.get("exposure") or ()),
                     pad_versions_through=int(begun["pad_versions_through"]) if begun else None)


def released(admin: Mapping[str, Any]) -> bool:
    """Whether this administration's answer stopped being cold for good: a ``RELEASED`` event was written on it (the
    first time no candidate could be served cold, for whatever reason), its item opened as practice, or an opening
    was charged on it (an unmeasured one, leaving the desks, or a measured one with any amount on the administered
    item, which today's rule makes practice or puts on the check's hold). Read from the administration's own exposure
    record, so a hold that later lapses does not make the same administration cold again; a new begin is a new
    administration."""

    if not admin.get("cold", True):
        return True
    if any(event.get("kind") == RELEASED for event in admin.get("exposure") or ()):
        return True
    item = str(admin.get("practice_item_id") or "")
    for event in admin.get("exposure") or ():
        kind = event.get("kind")
        if kind == "left":
            return True
        if kind == "opened_veil" and (not event.get("measured", True) or event.get("unmeasured_notes")
                                      or float((event.get("amounts") or {}).get(item) or 0.0) > 0.0):
            return True
    return False


def give_away_for(vault: Any, repository: Any, admin: Mapping[str, Any] | None, check: Any, *,
                  covered: Covered, host_places: HostPlaces) -> GiveAway:
    """The give-away set of a check, from its current candidates (and the ones its administration froze)."""

    candidates = [str(item) for item in getattr(check, "candidates", ()) or ()]
    for entry in (admin or {}).get("candidates") or ():
        if str(entry["practice_item_id"]) not in candidates:
            candidates.append(str(entry["practice_item_id"]))
    los = {str(vault.practice_items[item].learning_object_id) for item in candidates if item in vault.practice_items}
    los.update(str(lo) for lo in _commitment_learning_objects(repository, str(getattr(check, "commitment_id", ""))))
    provenance = dict(getattr(check, "provenance", None) or {})
    anchors = {(str(provenance.get("extraction_id") or ""), str(span))
               for span in provenance.get("anchor_span_ids") or ()}
    return GiveAway(repository, learning_object_ids=tuple(sorted(los)), exact=anchors, covered=covered,
                    host_places=host_places)


def _commitment_learning_objects(repository: Any, commitment_id: str) -> set[str]:
    from learnloop.scheduling.intent.resolution import load_snapshots

    with repository.connection() as connection:
        return {str(lo) for snapshot in load_snapshots(connection) if snapshot.id == commitment_id
                for lo in snapshot.learning_object_targets}


__all__ = ["BEGUN", "COLD", "CheckView", "Covered", "GiveAway", "Grants", "HostPlaces", "LEARNER_WRITES", "NONE",
           "NO_CHECK", "PRACTICE",
           "RELEASED", "check_state", "digest", "earlier_bodies", "exchange_text", "give_away_for", "open_administration",
           "pad_versions_now", "released", "view"]
