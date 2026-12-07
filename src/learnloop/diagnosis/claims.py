"""Claim cards: a hypothesis with its case file (evidence packets spec §4.2, step EP1).

Six places show a model the learner's hypotheses (the Decider's card, the chat packet, the diagnoser's context,
follow-up authoring, and the research arm; the action model's card shows none), and each used to read its own rows.
They now read one value: :func:`claim_cards` gathers every row a card is built from in one read
(:func:`read_claim_rows`, a fixed handful of queries whatever the number of claims) and builds the cards with a pure
function over those rows (:func:`build_claims`).

**Which claims a packet holds stays the packet's.** The renderings select differently on purpose: the daily plan's
resolution predicate for the Decider's card and chat, the diagnoser's history as of its target, the hypothesis set a
follow-up probe is authored against. Each passes the heads it selected (:class:`ClaimHead`); the card adds the case
file. Old renderings read their fields from :attr:`Claim.head` and :attr:`Claim.legacy` and are unchanged byte for
byte; the new fields are not rendered until EP3/EP4.

**Support is only what tested this hypothesis version** (:attr:`Claim.supported_by`, :attr:`Claim.against`): an
admitted discriminating observation that pinned a bundle of this version and matched it (support) or matched a rival
or the open set (against), and a cold verification whose diagnosis delta for it is not zero. A repair's cold result
with a zero diagnosis delta proves the repair, not the diagnosis (the writer refuses otherwise:
``causal_probe_coherence``), so it is listed in :attr:`Claim.context`, never as support or against. A rival that was
never measured gets nothing from an observation that did not pin it.

**Later work on the same skill** (:attr:`Claim.since`) comes from an injected source (:data:`SkillAttemptSource`):
the learner field derives each attempt's facets and surface group at read, and this package may not import the
field. Without a source the card says ``since`` was not read. Every list is complete: a bound on rows is a
rendering's, under its byte limit, and the manifest of what was sent records it (EP2).

**As of when.** Every row is admitted by the read's :class:`~learnloop.db.evidence_cutoff.Cutoff`: everything under
``Cutoff.current()`` (the router's and chat's cards); records written before the target under ``history_v1`` (the
diagnoser and the research arm), learner marks by their own rule. Corrections are today's (a status as it stands);
no status history exists yet (§7.4, EP2s), so a status's date is "since at least" the version's creation.

Nothing here is a weight: a card moves no probability, mastery or schedule (§4.3). It is never dumped whole into a
cache key, seed, hash or prompt.
"""

from __future__ import annotations

import json
import logging
import sqlite3
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from learnloop.attempts.facts import AttemptFacts, ConnectionReader, collect_facts
from learnloop.db.evidence_cutoff import CURRENT, HISTORY_V1, Cutoff

SCHEMA = "claim_card/1"

_LOG = logging.getLogger(__name__)

#: The kinds of head a rendering selects. Only a causal hypothesis has tested evidence; the other two are typed
#: records the diagnoser shows beside it.
CAUSAL = "causal_hypothesis"
FACTOR = "unresolved_factor"
MISCONCEPTION = "misconception"

#: The open-set arm a discriminating observation names when no bundle matched (``probe_hypotheses.H_OTHER``).
OPEN_SET = "other_or_unknown"

#: Coverage of one part of a card.
READ = "read"
NOT_READ = "not_read"
ABSENT = "absent"
NOT_APPLICABLE = "not_applicable"
#: A part only the card reads (no old rendering shows it) could not be read: the card says so and the old renderings
#: are unaffected.
FAILED = "failed"

#: A discriminating observation tests a hypothesis only when it discriminated: one or several bundles matched, or
#: none did (open-set evidence). ``all_bundles_matched``, ``cohort_mismatch`` and ``unparsed_features`` tested
#: nothing and are context.
_DISCRIMINATING = frozenset({"matched_single", "matched_multiple", "no_bundle_matched"})

#: The learner's feedback on a diagnosis, as chat has counted it since the hypothesis packet was built.
_CONFIRMING = ("believed_candidate", "partly")
_DISPUTING = ("diagnosis_wrong", "slipped", "not_same_mistake")


# -- what a rendering selected --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ClaimHead:
    """One hypothesis (or typed record) as a rendering selected it, with the fields that rendering shows today.

    A causal hypothesis's ``id`` is its version row; ``status`` is the status the selecting read saw; ``lifecycle``
    is the diagnoser's typed lifecycle where it differs. ``target_ref`` is authoring's stored target, passed through
    as read."""

    id: str
    kind: str = CAUSAL
    learning_object_id: str | None = None
    statement: str = ""
    cause_scope: str | None = None
    status: str | None = None
    lifecycle: str | None = None
    created_at: str | None = None
    attempt_id: str | None = None
    error_event_id: str | None = None
    promoted_misconception_id: str | None = None
    target_facets: tuple[str, ...] = ()
    target_ref: Any = field(default=None, compare=False)
    validated_evidence_count: int | None = None
    last_updated: str | None = None
    repair_class_id: str | None = None

    @classmethod
    def from_open_row(cls, row: Mapping[str, Any]) -> ClaimHead:
        """A row of ``db.stores.daily_plans.open_learner_state_hypotheses`` (the Decider's card, chat)."""

        return cls(
            id=str(row["id"]), learning_object_id=row["learning_object_id"], statement=row["statement"],
            cause_scope="learner_state", status=row["status"], created_at=row["created_at"],
            attempt_id=row["attempt_id"], error_event_id=row["error_event_id"],
            promoted_misconception_id=row.get("promoted_misconception_id"))

    @classmethod
    def from_record(cls, record: Any) -> ClaimHead:
        """A typed history record (``diagnosis.split.history.HypothesisRecord``: the diagnoser, the research arm)."""

        return cls(
            id=str(record.id), kind=str(record.kind), learning_object_id=record.learning_object_id,
            statement=record.statement, cause_scope=record.scope, status=record.status, lifecycle=record.lifecycle,
            attempt_id=record.source_attempt_id, target_facets=tuple(record.target_facets),
            validated_evidence_count=record.validated_evidence_count, last_updated=record.last_updated,
            repair_class_id=record.repair_class_id)

    @classmethod
    def from_stored(cls, row: Mapping[str, Any]) -> ClaimHead:
        """A stored hypothesis as the repository returns it (``Repository.causal_hypothesis``: follow-up authoring)."""

        return cls(
            id=str(row["id"]), learning_object_id=row.get("learning_object_id"),
            statement=row.get("statement") or "", cause_scope=row.get("cause_scope"), status=row.get("status"),
            created_at=row.get("created_at"), attempt_id=row.get("attempt_id"),
            error_event_id=row.get("error_event_id"), target_ref=row.get("target_ref"),
            repair_class_id=row.get("repair_class_id"))


# -- the case file --------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ClaimEvidence:
    """One observation on a claim, with the row it came from. ``revision`` is the claim revision (the hypothesis
    version row) or the grade revision it was read at, so one observation cited twice is recognizable as one."""

    kind: str
    source: str
    source_id: str
    at: str | None
    attempt_id: str | None = None
    revision: str | None = None
    detail: tuple[tuple[str, Any], ...] = ()


@dataclass(frozen=True)
class SkillAttempt:
    """One attempt as the learner field derives it at read (``field.claim_attempts``): its facets and surface group
    under the field's own derivation, so an attempt made after the last rebuild is there."""

    attempt_id: str
    created_at: str
    learning_object_id: str | None
    item_id: str | None
    surface_group_id: str | None
    facets: frozenset[str]
    outcome: float | None
    revision_status: str | None = None
    received_at: str | None = None


#: ``(learning object ids, facet ids) -> attempts``: every attempt the source can derive on those learning objects or
#: measuring those facets, in ``(created_at, id)`` order. The card keeps those after the raising attempt.
SkillAttemptSource = Callable[[Sequence[str], Sequence[str]], Sequence[SkillAttempt]]


@dataclass(frozen=True)
class SinceEntry:
    """A later attempt that bears on the claim's skill: sharing a target facet, or its learning object where the
    claim names no facet. ``relation`` is to the raising attempt's item: ``same_item``, ``same_family`` (surface
    group) or ``another_family`` (``unknown`` when the raising attempt was not derived)."""

    attempt_id: str
    at: str
    outcome: float | None
    relation: str
    shares: str
    facts: AttemptFacts | None = None


@dataclass(frozen=True)
class ClaimWeight:
    """What the diagnosis and the probes say, side by side and never folded: the diagnosis's prior weight (a
    normalized verbalized prior, never a measurement), a probe's stored posterior labelled as that, and the learner's
    latest mark beside them."""

    prior: float | None = None
    prior_basis: str | None = None
    posterior: float | None = None
    posterior_source: str | None = None
    posterior_at: str | None = None
    posterior_episode: str | None = None
    learner_mark: str | None = None
    learner_mark_at: str | None = None


@dataclass(frozen=True)
class RepairTried:
    episode_id: str
    state: str
    started_at: str | None
    completed_at: str | None


@dataclass(frozen=True)
class ClaimLegacy:
    """The counts the old renderings show, labelled as such until EP4 replaces them: the diagnoser's evidence count
    and "last updated" (the newest version's creation), and chat's counts for and against, which count every cold
    check and every learner response on the episode whatever it tested."""

    validated_evidence_count: int | None = None
    last_updated: str | None = None
    answers_in_episode: int = 0
    recurrence_class_count: int = 0
    learner_confirmed: int = 0
    cold_checks_failed: int = 0
    learner_disputed: int = 0
    cold_checks_passed: int = 0
    repairs_tried: tuple[RepairTried, ...] = ()


@dataclass(frozen=True)
class Claim:
    ref: str
    head: ClaimHead
    cutoff: Cutoff
    episode_key: str | None = None
    version: int | None = None
    #: The answers the hypothesis's episode rests on (every version's attempt): the leakage rule's input.
    episode_attempts: frozenset[str] = frozenset()
    raised_at: str | None = None
    raised_attempt_id: str | None = None
    #: No status history exists yet (EP2s): the status is "since at least" this version's creation.
    status_since_at_least: str | None = None
    weight: ClaimWeight = ClaimWeight()
    supported_by: tuple[ClaimEvidence, ...] = ()
    against: tuple[ClaimEvidence, ...] = ()
    last_tested: str | None = None
    context: tuple[ClaimEvidence, ...] = ()
    since: tuple[SinceEntry, ...] = ()
    legacy: ClaimLegacy = ClaimLegacy()
    coverage: tuple[tuple[str, str], ...] = ()
    schema: str = SCHEMA

    @property
    def id(self) -> str:
        return self.head.id

    @property
    def statement(self) -> str:
        """The stored statement. Withholding it is the rendering's (each applies its own leakage rule)."""

        return self.head.statement

    @property
    def cause_class(self) -> str | None:
        return self.head.cause_scope

    @property
    def status(self) -> str | None:
        return self.head.status

    @property
    def untested(self) -> bool:
        return not self.supported_by and not self.against


# -- one read -------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ClaimRows:
    """Every row the cards are built from, gathered by :func:`read_claim_rows`."""

    tables: frozenset[str] = frozenset()
    versions: tuple[Mapping[str, Any], ...] = ()
    observations: tuple[Mapping[str, Any], ...] = ()
    verifications: tuple[Mapping[str, Any], ...] = ()
    repairs: tuple[Mapping[str, Any], ...] = ()
    feedback: tuple[Mapping[str, Any], ...] = ()
    recurrence: tuple[Mapping[str, Any], ...] = ()
    marks: tuple[Mapping[str, Any], ...] = ()
    posteriors: tuple[Mapping[str, Any], ...] = ()
    later: tuple[SkillAttempt, ...] | None = None
    facts: Mapping[str, AttemptFacts] = field(default_factory=dict)
    failed: frozenset[str] = frozenset()


def _marks(values: Sequence[Any]) -> str:
    return ",".join("?" for _ in values)


def _loads(raw: Any, default: Any) -> Any:
    if raw is None or raw == "":
        return default
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return default


def _rows(reader: Any, table: str, sql: str, values: Sequence[Any]) -> tuple[dict[str, Any], ...]:
    cursor = reader.connection.execute(sql, tuple(values))
    names = [column[0] for column in cursor.description or ()]
    return tuple(reader.visible(table, [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]))


def _as_reader(reader: Any) -> Any:
    """A fact reader (``attempts.facts.FactReader``: a connection and its visibility), or a bare connection."""

    return reader if hasattr(reader, "visible") and hasattr(reader, "connection") else ConnectionReader(reader)


def read_claim_rows(reader: Any, cutoff: Cutoff, heads: Sequence[ClaimHead], *,
                    since: SkillAttemptSource | None = None, facts: bool = False) -> ClaimRows:
    """Every row the cards of ``heads`` are built from, in one read: the heads' episodes, the discriminating
    observations that pinned one of their bundles, the cold verifications that name them, the repairs on them, the
    learner's feedback on their answers and marks on them, their recurrence groups and probe posteriors; and, with a
    ``since`` source, later attempts on the same skill (with their facts when ``facts``). The number of queries is
    fixed whatever the number of heads. ``cutoff`` is applied by :func:`build_claims`, not here."""

    reader = _as_reader(reader)
    connection = reader.connection
    tables = frozenset(str(row[0]) for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'"))
    ids = sorted({head.id for head in heads if head.kind == CAUSAL})
    if not ids or "causal_hypotheses" not in tables:
        later = _later(heads, since)
        return ClaimRows(tables=tables, later=later, facts=_facts(reader, cutoff, later, facts))
    versions = _rows(reader, "causal_hypotheses",
                     f"""SELECT h.id, h.episode_key, h.version, h.attempt_id, h.created_at, h.evidence_json,
                                h.repair_class_id
                           FROM causal_hypotheses h
                          WHERE h.episode_key IN (SELECT episode_key FROM causal_hypotheses WHERE id IN ({_marks(ids)}))
                          ORDER BY h.episode_key, h.version, h.id""", ids)
    episode_keys = sorted({str(row["episode_key"]) for row in versions})
    episode_attempts = sorted({str(row["attempt_id"]) for row in versions if row["attempt_id"]})
    failed: set[str] = set()

    def optional(part: str, read: Callable[[], tuple[dict[str, Any], ...]]) -> tuple[dict[str, Any], ...]:
        # Only the card reads these parts; an old rendering read none of them, so their failure must not reach one.
        try:
            return read()
        except sqlite3.Error:
            _LOG.warning("claim cards: %s not read", part, exc_info=True)
            failed.add(part)
            return ()

    observations: tuple[dict[str, Any], ...] = ()
    if {"causal_discriminating_observations", "causal_blind_prediction_bundles"} <= tables:
        observations = optional("observations", lambda: _rows(reader, "causal_discriminating_observations",
                             f"""SELECT o.id, o.factor_id, o.attempt_id, o.probe_attempt_id, o.outcome,
                                        o.classified_as_json, o.admitted, o.admission_reason, o.feature_source,
                                        o.support_authority, o.created_at, b.hypothesis_id AS tested_hypothesis_id
                                   FROM causal_discriminating_observations o,
                                        json_each(CASE WHEN json_valid(o.blind_bundle_ids_json)
                                                       THEN o.blind_bundle_ids_json ELSE '[]' END) j
                                   JOIN causal_blind_prediction_bundles b ON b.id = j.value
                                  WHERE b.hypothesis_id IN ({_marks(ids)})
                                  ORDER BY o.created_at, o.id""", ids))
    verifications: tuple[dict[str, Any], ...] = ()
    if "causal_cold_verifications" in tables:
        # Every verification, as chat has read them: its counts take each one that names the hypothesis.
        verifications = _rows(reader, "causal_cold_verifications",
                              """SELECT id, source_attempt_id, cold_attempt_id, repair_class_id, hypothesis_ids_json,
                                        success, diagnosis_support_update_json, created_at
                                   FROM causal_cold_verifications""", ())
    repairs: tuple[dict[str, Any], ...] = ()
    if "remediation_episodes" in tables:
        refs = sorted(set(ids) | set(episode_keys) | {
            str(head.promoted_misconception_id) for head in heads if head.promoted_misconception_id})
        repairs = _rows(reader, "remediation_episodes",
                        f"SELECT id, case_kind, case_ref, state, created_at, completed_at FROM remediation_episodes "
                        f"WHERE case_ref IN ({_marks(refs)}) ORDER BY created_at", refs)
    feedback: tuple[dict[str, Any], ...] = ()
    if episode_attempts and "diagnosis_feedback" in tables:
        feedback = _rows(reader, "diagnosis_feedback",
                         f"SELECT id, attempt_id, response, responded_at FROM diagnosis_feedback "
                         f"WHERE attempt_id IN ({_marks(episode_attempts)})", episode_attempts)
    recurrence: tuple[dict[str, Any], ...] = ()
    if "hypothesis_recurrence_groups" in tables:
        recurrence = _rows(reader, "hypothesis_recurrence_groups",
                           f"SELECT episode_key, class_count, group_key, root_episode_key, joined_by "
                           f"FROM hypothesis_recurrence_groups WHERE episode_key IN ({_marks(episode_keys)})",
                           episode_keys)
    marks: tuple[dict[str, Any], ...] = ()
    if "hypothesis_marks" in tables:
        marks = optional("marks", lambda: _rows(reader, "hypothesis_marks",
                         f"""SELECT id, attempt_id, hypothesis_version_id, hypothesis_key, mark, created_at
                               FROM hypothesis_marks
                              WHERE hypothesis_key IN ({_marks(episode_keys)})
                              ORDER BY created_at, id""", episode_keys))
    posteriors: tuple[dict[str, Any], ...] = ()
    if {"probe_episodes", "unresolved_cause_factors"} <= tables and episode_attempts:
        origins = (f"SELECT 'causal_factor:' || f.id FROM unresolved_cause_factors f "
                   f"WHERE f.attempt_id IN ({_marks(episode_attempts)})")
        posteriors = optional("posteriors", lambda: _rows(reader, "probe_episodes",
                              f"""SELECT e.id AS episode_id, 'probe_completion' AS source, e.completed_at AS at,
                                         e.completion_posterior_json AS posterior
                                    FROM probe_episodes e
                                   WHERE e.completed_at IS NOT NULL AND e.origin IN ({origins})""", episode_attempts))
        if {"probe_observations", "probe_presentations", "practice_attempts"} <= tables:
            posteriors += optional("posteriors", lambda: _rows(reader, "probe_observations",
                                   f"""SELECT p.probe_episode_id AS episode_id, 'probe_observation' AS source,
                                              o.created_at AS at, o.posterior_after_json AS posterior
                                         FROM probe_observations o
                                         JOIN practice_attempts a ON a.id = o.attempt_id
                                         JOIN probe_presentations p ON p.id = a.probe_presentation_id
                                        WHERE p.probe_episode_id IN (
                                              SELECT e.id FROM probe_episodes e WHERE e.origin IN ({origins}))""",
                                   episode_attempts))
    later = _later(heads, since)
    return ClaimRows(tables=tables, versions=versions, observations=observations, verifications=verifications,
                     repairs=repairs, feedback=feedback, recurrence=recurrence, marks=marks, posteriors=posteriors,
                     later=later, facts=_facts(reader, cutoff, later, facts), failed=frozenset(failed))


def _later(heads: Sequence[ClaimHead], since: SkillAttemptSource | None) -> tuple[SkillAttempt, ...] | None:
    if since is None:
        return None
    los = sorted({str(head.learning_object_id) for head in heads if head.learning_object_id})
    facets = sorted({str(facet) for head in heads for facet in head.target_facets})
    return tuple(since(los, facets))


def _facts(reader: Any, cutoff: Cutoff, later: tuple[SkillAttempt, ...] | None,
           wanted: bool) -> dict[str, AttemptFacts]:
    if not wanted or not later:
        return {}
    return collect_facts(reader, [attempt.attempt_id for attempt in later], cutoff)


# -- the pure build -------------------------------------------------------------------------------------------------


def _record_admitted(cutoff: Cutoff, written: Any) -> bool:
    """A record (an observation, a verification, a repair, a learner response) admitted by the read's cutoff: all
    of them now; written strictly before the target under ``history_v1``; otherwise by the preset's event rule."""

    if cutoff.preset == CURRENT:
        return True
    if cutoff.preset == HISTORY_V1:
        return cutoff.written_before(written)
    return written is not None and cutoff.admits(written)


def _mark_admitted(cutoff: Cutoff, created_at: Any) -> bool:
    if cutoff.preset == HISTORY_V1:
        return cutoff.mark_before(created_at)
    return _record_admitted(cutoff, created_at)


def _detail(**values: Any) -> tuple[tuple[str, Any], ...]:
    return tuple(sorted((key, value) for key, value in values.items() if value is not None))


def _float(value: Any) -> float | None:
    try:
        return None if value is None or isinstance(value, bool) else float(value)
    except (TypeError, ValueError):
        return None


def build_claims(heads: Sequence[ClaimHead], rows: ClaimRows, cutoff: Cutoff) -> list[Claim]:
    """The cards of ``heads``, in their order, from ``rows`` alone (no read)."""

    by_id = {str(row["id"]): row for row in rows.versions}
    episodes: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows.versions:
        episodes.setdefault(str(row["episode_key"]), []).append(row)
    feedback: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows.feedback:
        feedback.setdefault(str(row["attempt_id"]), []).append(row)
    recurrence = {str(row["episode_key"]): row for row in rows.recurrence}
    repairs: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows.repairs:
        repairs.setdefault(str(row["case_ref"]), []).append(row)
    verifications: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows.verifications:
        for hypothesis_id in _loads(row["hypothesis_ids_json"], []) or []:
            verifications.setdefault(str(hypothesis_id), []).append(row)
    observations: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows.observations:
        observations.setdefault(str(row["tested_hypothesis_id"]), []).append(row)
    marks: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows.marks:
        marks.setdefault(str(row["hypothesis_key"]), []).append(row)
    causal_read = READ if "causal_hypotheses" in rows.tables else ABSENT

    claims: list[Claim] = []
    for index, head in enumerate(heads):
        ref = f"H{index + 1}"
        version_row = by_id.get(head.id) if head.kind == CAUSAL else None
        if version_row is None:
            claims.append(Claim(
                ref=ref, head=head, cutoff=cutoff, status_since_at_least=head.created_at,
                legacy=ClaimLegacy(validated_evidence_count=head.validated_evidence_count,
                                   last_updated=head.last_updated),
                coverage=(("evidence", NOT_APPLICABLE if head.kind != CAUSAL else causal_read),
                          ("since", NOT_READ if rows.later is None else READ))))
            continue
        episode = str(version_row["episode_key"])
        versions = episodes.get(episode, [])
        attempts = frozenset(str(row["attempt_id"]) for row in versions if row["attempt_id"])
        first = versions[0] if versions else version_row
        evidence = _loads(version_row.get("evidence_json"), {})
        evidence = evidence if isinstance(evidence, Mapping) else {}

        supported: list[ClaimEvidence] = []
        against: list[ClaimEvidence] = []
        context: list[ClaimEvidence] = [ClaimEvidence(
            "raising_attempt", "causal_hypotheses", str(first["id"]), first["created_at"],
            attempt_id=first["attempt_id"], revision=str(first["id"]))]
        for row in observations.get(head.id, []):
            if not _record_admitted(cutoff, row["created_at"]):
                continue
            matched = [str(value) for value in _loads(row["classified_as_json"], []) or []]
            entry = ClaimEvidence(
                "discriminating_observation", "causal_discriminating_observations", str(row["id"]), row["created_at"],
                attempt_id=row["probe_attempt_id"], revision=head.id,
                detail=_detail(outcome=row["outcome"], matched=tuple(matched), admitted=bool(row["admitted"]),
                               admission_reason=row["admission_reason"], feature_source=row["feature_source"],
                               diagnosed_attempt_id=row["attempt_id"]))
            if not row["admitted"] or row["outcome"] not in _DISCRIMINATING:
                context.append(entry)
            elif head.id in matched:
                supported.append(entry)
            else:
                against.append(entry)
        for row in verifications.get(head.id, []):
            if not _record_admitted(cutoff, row["created_at"]):
                continue
            update = _loads(row["diagnosis_support_update_json"], {}) or {}
            delta = _float(update.get("delta")) if isinstance(update, Mapping) else None
            entry = ClaimEvidence(
                "cold_verification", "causal_cold_verifications", str(row["id"]), row["created_at"],
                attempt_id=row["cold_attempt_id"], revision=head.id,
                detail=_detail(success=bool(row["success"]), diagnosis_delta=delta,
                               repair_class_id=row["repair_class_id"], source_attempt_id=row["source_attempt_id"]))
            if delta:
                (supported if delta > 0 else against).append(entry)
            else:
                context.append(ClaimEvidence("repair_cold_result", entry.source, entry.source_id, entry.at,
                                             attempt_id=entry.attempt_id, revision=entry.revision,
                                             detail=entry.detail))
        group = recurrence.get(episode)
        if group is not None:
            context.append(ClaimEvidence(
                "recurrence", "hypothesis_recurrence_groups", episode, None,
                detail=_detail(class_count=int(group["class_count"]), group_key=group["group_key"],
                               root_episode_key=group["root_episode_key"], joined_by=group["joined_by"])))
        tried_rows = (repairs.get(head.id, []) + repairs.get(episode, [])
                      + repairs.get(str(head.promoted_misconception_id or ""), []))
        for row in tried_rows:
            if _record_admitted(cutoff, row["created_at"]):
                context.append(ClaimEvidence(
                    "repair", "remediation_episodes", str(row["id"]), row["created_at"],
                    detail=_detail(state=row["state"], case_kind=row["case_kind"], completed_at=row["completed_at"])))
        responses: list[Mapping[str, Any]] = [
            row for attempt in sorted(attempts) for row in feedback.get(attempt, [])]
        for row in responses:
            if _record_admitted(cutoff, row["responded_at"]):
                context.append(ClaimEvidence(
                    "learner_feedback", "diagnosis_feedback", str(row["id"]), row["responded_at"],
                    attempt_id=row["attempt_id"], detail=_detail(response=row["response"])))
        latest_mark: Mapping[str, Any] | None = None
        for row in marks.get(episode, []):
            if not _mark_admitted(cutoff, row["created_at"]):
                continue
            latest_mark = row
            context.append(ClaimEvidence(
                "learner_mark", "hypothesis_marks", str(row["id"]), row["created_at"], attempt_id=row["attempt_id"],
                revision=row["hypothesis_version_id"], detail=_detail(mark=row["mark"])))
        weight = _weight(head.id, evidence, rows.posteriors, cutoff, latest_mark)
        tested = [entry.at for entry in (*supported, *against) if entry.at]
        outcomes = [int(row["success"]) for row in verifications.get(head.id, [])]
        reply = [str(row["response"]) for row in responses]
        legacy = ClaimLegacy(
            validated_evidence_count=head.validated_evidence_count, last_updated=head.last_updated,
            answers_in_episode=len(attempts),
            recurrence_class_count=int(group["class_count"]) if group is not None else 0,
            learner_confirmed=sum(1 for response in reply if response in _CONFIRMING),
            cold_checks_failed=sum(1 for success in outcomes if not success),
            learner_disputed=sum(1 for response in reply if response in _DISPUTING),
            cold_checks_passed=sum(1 for success in outcomes if success),
            repairs_tried=tuple(RepairTried(str(row["id"]), str(row["state"]), row["created_at"], row["completed_at"])
                                for row in tried_rows))
        claims.append(Claim(
            ref=ref, head=head, cutoff=cutoff, episode_key=episode, version=int(version_row["version"]),
            episode_attempts=attempts, raised_at=first["created_at"], raised_attempt_id=first["attempt_id"],
            status_since_at_least=version_row["created_at"], weight=weight,
            supported_by=tuple(supported), against=tuple(against), last_tested=max(tested) if tested else None,
            context=tuple(context), since=_since(head, version_row, rows, cutoff), legacy=legacy,
            coverage=(("evidence", READ), ("since", NOT_READ if rows.later is None else READ),
                      *((part, FAILED) for part in sorted(rows.failed)))))
    return claims


def _weight(hypothesis_id: str, evidence: Mapping[str, Any], posteriors: Sequence[Mapping[str, Any]],
            cutoff: Cutoff, mark: Mapping[str, Any] | None) -> ClaimWeight:
    found: tuple[str, Mapping[str, Any], float] | None = None
    for row in posteriors:
        if not row["at"] or not _record_admitted(cutoff, row["at"]):
            continue
        posterior = _loads(row["posterior"], None)
        if not isinstance(posterior, Mapping) or hypothesis_id not in posterior:
            continue
        mass = _float(posterior[hypothesis_id])
        if mass is not None and (found is None or str(row["at"]) > found[0]):
            found = (str(row["at"]), row, mass)
    return ClaimWeight(
        prior=_float(evidence.get("prior_weight")), prior_basis=evidence.get("prior_weight_basis"),
        posterior=found[2] if found else None, posterior_source=str(found[1]["source"]) if found else None,
        posterior_at=found[0] if found else None, posterior_episode=str(found[1]["episode_id"]) if found else None,
        learner_mark=str(mark["mark"]) if mark is not None else None,
        learner_mark_at=mark["created_at"] if mark is not None else None)


def _since(head: ClaimHead, version_row: Mapping[str, Any], rows: ClaimRows, cutoff: Cutoff) -> tuple[SinceEntry, ...]:
    if rows.later is None:
        return ()
    raising = str(version_row["attempt_id"] or "")
    by_id = {attempt.attempt_id: attempt for attempt in rows.later}
    source = by_id.get(raising)
    after = (str(source.created_at), raising) if source is not None else (str(version_row["created_at"]), "")
    targets = frozenset(head.target_facets)
    out: list[SinceEntry] = []
    for attempt in rows.later:
        if attempt.attempt_id == raising or (str(attempt.created_at), attempt.attempt_id) <= after:
            continue
        if not cutoff.admits(attempt.created_at, attempt.received_at, attempt_id=attempt.attempt_id):
            continue
        if targets:
            if not targets & attempt.facets:
                continue
            shares = "facet"
        elif head.learning_object_id and attempt.learning_object_id == head.learning_object_id:
            shares = "learning_object"
        else:
            continue
        if source is None:
            relation = "unknown"
        elif attempt.item_id and attempt.item_id == source.item_id:
            relation = "same_item"
        elif attempt.surface_group_id and attempt.surface_group_id == source.surface_group_id:
            relation = "same_family"
        else:
            relation = "another_family"
        out.append(SinceEntry(attempt.attempt_id, attempt.created_at, attempt.outcome, relation, shares,
                              rows.facts.get(attempt.attempt_id)))
    return tuple(out)


def claim_cards(reader: Any, cutoff: Cutoff, heads: Iterable[ClaimHead], *,
                since: SkillAttemptSource | None = None, facts: bool = False) -> list[Claim]:
    """The claim cards of ``heads`` as of ``cutoff``: one read (:func:`read_claim_rows`), then the pure build.

    ``reader``: a connection, or a fact reader carrying the caller's visibility. ``since``: the later-attempt source
    (``field.claim_attempts``); without it ``since`` is not read (the coverage says so)."""

    selected = list(heads)
    if not selected:
        return []
    return build_claims(selected, read_claim_rows(reader, cutoff, selected, since=since, facts=facts), cutoff)


def unread_claims(heads: Iterable[ClaimHead], cutoff: Cutoff) -> list[Claim]:
    """Cards with no case file read (a store with no database: a planted learner's history). Every part's coverage
    is ``not_read``; the head and its legacy fields are as selected."""

    return [Claim(ref=f"H{index + 1}", head=head, cutoff=cutoff, status_since_at_least=head.created_at,
                  legacy=ClaimLegacy(validated_evidence_count=head.validated_evidence_count,
                                     last_updated=head.last_updated),
                  coverage=(("evidence", NOT_READ), ("since", NOT_READ)))
            for index, head in enumerate(heads)]


__all__ = [
    "ABSENT", "CAUSAL", "FACTOR", "FAILED", "MISCONCEPTION", "NOT_APPLICABLE", "NOT_READ", "OPEN_SET", "READ", "SCHEMA", "Claim",
    "ClaimEvidence", "ClaimHead", "ClaimLegacy", "ClaimRows", "ClaimWeight", "RepairTried", "SinceEntry",
    "SkillAttempt", "SkillAttemptSource", "build_claims", "claim_cards", "read_claim_rows", "unread_claims",
]
