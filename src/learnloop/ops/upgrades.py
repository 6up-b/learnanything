"""``learnloop upgrade``: the vault upgrade table, from the oldest supported tag up.

Each successor tag that changes persisted meaning has one row here, :class:`Link`: its tag and how it activates
(:data:`idempotent_projection`, :data:`whole_vault_rebuild`, or an :class:`Activation` of its own). A link's
predecessor is the tag before it in ``SUCCESSOR_CHAIN``; the table starts at the floor (``OLDEST_SUPPORTED``,
ADR-019), so the first row's predecessor is the floor. The upgrade from below the floor is the code tagged
``pre-floor`` (``version_floor.upgrade_commands``).

Every link activates the same way (playbook step 3), in ONE ``BEGIN IMMEDIATE`` transaction under the vault
mutation lock: the predecessor's parameter manifest is frozen, the link's activation runs under the tag, the
registry is refreshed, the journal (``predecessor``, ``target``) is written durably beside the database, and the
config's ``[algorithms] algorithm_version`` setting is published LAST by an atomic rename and read back from the
renamed file; the commit follows. So the database never holds the
successor's state under the predecessor's label, and a label without its database is always journalled: a death
between the publication and the commit leaves the journal, and the next opener that may write completes the
activation from it (``activation_journal`` runs :func:`complete_interrupted_activation`, which the CLI and the
desktop sidecar install). A failure before the commit restores the predecessor's label and removes the journal,
so the old config stays readable. Completion is read from the activation's own receipt, written in its
transaction, so a re-run after a committed activation does nothing.

A vault at a tag behind ``--to`` walks the rows from its own tag, one activation per row.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Sequence
from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from learnloop import activation_journal
from learnloop.algorithm_versions import (
    AD_LABEL_SIGNAL_RETIRED_ALGORITHM_VERSION,
    EXAM_STRATA_RETIRED_ALGORITHM_VERSION,
    OWN_DISCLOSURE_ALGORITHM_VERSION,
    REVEAL_VERDICT_ALGORITHM_VERSION,
    OPEN_LESSONS_ALGORITHM_VERSION,
    DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION,
    APPLICATION_ORDER_ALGORITHM_VERSION,
    COMMITTED_CHECK_DELIVERY_ALGORITHM_VERSION,
    EVIDENCE_READING_FIX_ALGORITHM_VERSION,
    FACET_BELIEF_FIX_ALGORITHM_VERSION,
    GRADE_CHANNEL_FIX_ALGORITHM_VERSION,
    LATEST_ALGORITHM_VERSION,
    FORECAST_SCORING_ALGORITHM_VERSION,
    SELECTED_FORECAST_ALGORITHM_VERSION,
    LESSON_WEIGHT_CURVES_ALGORITHM_VERSION,
    LESSON_WEIGHT_FACTS_ALGORITHM_VERSION,
    OUTCOME_FIXES_ALGORITHM_VERSION,
    PROBE_ROUTER_FIXES_ALGORITHM_VERSION,
    DELAYED_GENERATED_ALGORITHM_VERSION,
    WB3_ALGORITHM_VERSION,
    REVISED_PROBE_READING_ALGORITHM_VERSION,
    NOT_RIGHT_NOW_ALGORITHM_VERSION,
    LIFECYCLE_INPUTS_ALGORITHM_VERSION,
    MASTERY_SEED_ALGORITHM_VERSION,
    PAD_TEXT_ALGORITHM_VERSION,
    INLINE_CHECK_ALGORITHM_VERSION,
    PROBE_ROUTER_ALGORITHM_VERSION,
    LABEL_RETIRED_ALGORITHM_VERSION,
    SECTION_END_ALGORITHM_VERSION,
    SUCCESSOR_CHAIN,
    UNTAKEN_EPISODE_END_ALGORITHM_VERSION,
)
from learnloop.attempts.attempts import reproject_revised_probe_beliefs
from learnloop.attempts.lifecycle_inputs import reconstructing_legacy_lifecycle_inputs
from learnloop.attempts.surprise import score_bucket
from learnloop.learner.mastery_seed import reconstructing_legacy_mastery_seeds
from learnloop.clock import Clock, utc_now_iso
from learnloop.config import load_config
from learnloop.db.stores.attempts import rank_legacy_attempts
from learnloop.db.stores.grade_curves import snapshot_grade_curves
from learnloop.db.stores.legacy_captures import reconstruct_legacy
from learnloop.db.stores.practice_state import record_legacy_mastery_seeds
from learnloop.db import writer_fence
from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop.db.stores.attempts import record_legacy_lifecycle_inputs
from learnloop.ops.settings_store import updated_config_text
from learnloop.params import parameter_registry as registry_service
from learnloop.substrate.p0_projection import activate_p0_projection
from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state
from learnloop.vault.loader import load_vault
from learnloop.vault.models import LoadedVault
from learnloop.vault.paths import VaultPaths
from learnloop.vault.repository import open_vault_repository
from learnloop.vault_lock import vault_mutation_lock
from learnloop.version_floor import BelowOldestSupported, refuse_journal_below_floor


@dataclass
class UpgradeResult:
    upgraded: bool
    from_version: str
    to_version: str
    problems: list[str] = field(default_factory=list)
    # Advisory lines printed with the result; never a refusal reason.
    notes: list[str] = field(default_factory=list)


class UnpublishedTag(RuntimeError):
    """The config read back after the publication does not name the successor; the activation does not commit."""


@dataclass(frozen=True)
class Activation:
    """How a link activates: ``run`` derives the tag's state inside the activation's transaction, and
    ``committed`` reads the receipt that transaction writes, so it is true exactly when an activation committed."""

    description: str
    run: Callable[[LoadedVault, Repository, str, Clock | None], None]
    committed: Callable[[Repository, str], bool]
    # A failed rebuild may be retried after the predecessor has regenerated its projections.
    snapshot: Callable[[Repository, str], bool] | None = None


def _project(vault: LoadedVault, repository: Repository, predecessor: str, clock: Clock | None) -> None:
    activate_p0_projection(vault, repository, from_version=predecessor, clock=clock)


def _projection_committed(repository: Repository, tag: str) -> bool:
    with repository.connection() as connection:
        row = connection.execute(
            "SELECT 1 FROM derived_state_rebuilds WHERE scope = 'p0_projection_activation' "
            "AND algorithm_version = ? LIMIT 1",
            (tag,),
        ).fetchone()
    return row is not None


def _rebuild(vault: LoadedVault, repository: Repository, predecessor: str, clock: Clock | None) -> None:
    rebuild_all_derived_state(vault, repository, clock=clock)


def _rebuild_committed(repository: Repository, tag: str) -> bool:
    return repository.has_whole_vault_rebuild(algorithm_version=tag)


#: A link that changes nothing already derived: the idempotent rebuild of the projection namespace, recorded
#: under the tag. Most successors are this (new behaviour behind the tag for new events only).
idempotent_projection = Activation("its projection activation", _project, _projection_committed)

#: A link that changes what is derived from history (a projection, or what each attempt stored from it): every
#: learning object replays under the tag, and the rebuild's receipt records the switches it derived under.
whole_vault_rebuild = Activation("a whole-vault rebuild under it", _rebuild, _rebuild_committed)


def _rank_then_rebuild(vault: LoadedVault, repository: Repository, predecessor: str, clock: Clock | None) -> None:
    # The replay under the tag folds by the application sequence, so every attempt needs one before it starts; the
    # attempts applied before the upgrade keep the predecessor's (created_at, id) order, which is all that is known.
    with repository.connection() as connection:
        rank_legacy_attempts(
            connection,
            algorithm_version=vault.config.algorithms.algorithm_version,
            recorded_at=utc_now_iso(clock),
        )
    rebuild_all_derived_state(vault, repository, clock=clock)


#: mvp-0.65: rank the legacy attempts' application order, then a whole-vault rebuild under the tag. Both run in the
#: activation's one transaction, and the rebuild's receipt is the completion record, so a re-run after a committed
#: activation does nothing and one after a death before the commit ranks from an empty table again.
legacy_order_then_rebuild = Activation(
    "the legacy attempts' application order, then a whole-vault rebuild under it", _rank_then_rebuild,
    _rebuild_committed,
)


class _ObservationOnly(Exception):
    """Unwinds the observation pass's savepoint: it reads what the predecessor's replay reads and keeps nothing."""


def _observe_legacy_lifecycle_inputs(vault: LoadedVault, repository: Repository, clock: Clock | None):
    # The predecessor's own replay of the whole vault, inside a savepoint that is rolled back: for every attempt
    # without a record it reads the required facets the way the predecessor did (from the item lifecycle as it stands
    # now, attempted items reset as replay resets them), and nothing it wrote survives (no receipt, no appended
    # version). Reconstructing the set from the flags directly would have to repeat every reset and re-close replay
    # does on the way.
    with reconstructing_legacy_lifecycle_inputs() as observed:
        try:
            with repository.atomic():
                rebuild_all_derived_state(vault, repository, clock=clock)
                raise _ObservationOnly
        except _ObservationOnly:
            pass
    return dict(observed)


def _reconstruct_then_rebuild(vault: LoadedVault, repository: Repository, predecessor: str, clock: Clock | None) -> None:
    observed = _observe_legacy_lifecycle_inputs(vault, repository, clock)
    with repository.connection() as connection:
        record_legacy_lifecycle_inputs(connection, observed, recorded_at=utc_now_iso(clock))
    rebuild_all_derived_state(vault, repository, clock=clock)


#: mvp-0.66: record, for every attempt applied before the tag, the required facet set the predecessor's replay reads
#: at it ('legacy_reconstructed'), then a whole-vault rebuild under the tag, which reads those records. Both run in the
#: activation's one transaction, and the rebuild's receipt is the completion record, so a re-run after a committed
#: activation does nothing and one after a death before the commit reconstructs from no records again.
legacy_lifecycle_inputs_then_rebuild = Activation(
    "the legacy attempts' lifecycle inputs, reconstructed, then a whole-vault rebuild under it",
    _reconstruct_then_rebuild,
    _rebuild_committed,
)


def _observe_legacy_mastery_seeds(vault: LoadedVault, repository: Repository, clock: Clock | None):
    # The predecessor's own whole-vault rebuild, inside a savepoint that is rolled back: for every learning object
    # without a record it takes the seed that rebuild gives it (a practised one from the claims made before its first
    # attempt, an attempt-free one from the claims in force now), and nothing it wrote survives. Re-deriving those
    # claim sets beside the rebuild would have to repeat where the claim stream places each claim.
    with reconstructing_legacy_mastery_seeds() as observed:
        try:
            with repository.atomic():
                rebuild_all_derived_state(vault, repository, clock=clock)
                raise _ObservationOnly
        except _ObservationOnly:
            pass
    return dict(observed)


def _seed_then_rebuild(vault: LoadedVault, repository: Repository, predecessor: str, clock: Clock | None) -> None:
    observed = _observe_legacy_mastery_seeds(vault, repository, clock)
    with repository.connection() as connection:
        record_legacy_mastery_seeds(connection, observed, recorded_at=utc_now_iso(clock))
    rebuild_all_derived_state(vault, repository, clock=clock)


#: mvp-0.67: record, for every learning object without a record, the claims the predecessor's rebuild seeds it from
#: ('legacy_reconstructed', when it was first materialized unknown), then a whole-vault rebuild under the tag, which
#: seeds from those records. Both run in the activation's one transaction, and the rebuild's receipt is the
#: completion record, so a re-run after a committed activation does nothing and one after a death before the commit
#: reconstructs from no records again.
legacy_mastery_seeds_then_rebuild = Activation(
    "the legacy mastery seeds, reconstructed, then a whole-vault rebuild under it",
    _seed_then_rebuild,
    _rebuild_committed,
)


def _freeze_grade_curves(repository: Repository, predecessor: str) -> bool:
    with repository.connection() as connection:
        return snapshot_grade_curves(connection, predecessor,
                                     score_bucket=lambda fraction: score_bucket(fraction, 1))


frozen_grade_curves_then_rebuild = Activation(
    "the predecessor grade curves frozen before a whole-vault rebuild", _rebuild, _rebuild_committed,
    snapshot=_freeze_grade_curves,
)


def _revised_beliefs_then_rebuild(
    vault: LoadedVault, repository: Repository, predecessor: str, clock: Clock | None,
) -> None:
    # The stored misconception marginals are not derived state a rebuild clears (``learner_state_beliefs`` is COMPAT),
    # so the episodes whose answers a grading revision released or replaced before the upgrade are persisted again
    # here, as the tag reads them; the rebuild that follows changes nothing the revisions feed.
    reproject_revised_probe_beliefs(vault, repository, clock=clock)
    rebuild_all_derived_state(vault, repository, clock=clock)


#: mvp-0.79: the episodes holding a presented answer a grading revision released or replaced get their stored
#: misconception marginals as the tag reads them, then a whole-vault rebuild under the tag. Both run in the
#: activation's one transaction, and the rebuild's receipt is the completion record.
revised_probe_beliefs_then_rebuild = Activation(
    "the revised probe answers' episode beliefs, persisted again, then a whole-vault rebuild under it",
    _revised_beliefs_then_rebuild,
    _rebuild_committed,
)


def _legacy_inputs_then_project(
    vault: LoadedVault, repository: Repository, predecessor: str, clock: Clock | None,
) -> None:
    tag = vault.config.algorithms.algorithm_version
    # First the predecessor's own replay, kept: from the tag on an ordinary rebuild writes no raw provenance and
    # refuses to materialize an interpretation history never recorded, so whatever the predecessor's replay still
    # appends (a hypothesis version of an old diagnosis never materialized) is appended here, as the predecessor
    # appends it, before it is frozen. On a vault the predecessor already rebuilt this appends nothing.
    vault.config.algorithms.algorithm_version = predecessor
    try:
        rebuild_all_derived_state(vault, repository, clock=clock)
    finally:
        vault.config.algorithms.algorithm_version = tag
    with repository.connection() as connection:
        from learnloop.vault.required_method import presented_prompt

        reconstruct_legacy(connection, algorithm_version=tag, recorded_at=utc_now_iso(clock), presented=presented_prompt)
    activate_p0_projection(vault, repository, from_version=predecessor, clock=clock)


#: The capture tag: every text written before it is frozen once as an input capture (certified only where evidence
#: bound to its producer's call and fields proves the names it showed and the revisions it read, else labelled
#: incomplete with its row kept),
#: after the predecessor's replay has appended what it still owed; then the idempotent projection, whose receipt
#: commits with the captures. No model is called and nothing already derived is reinterpreted.
legacy_diagnosis_inputs_then_projection = Activation(
    "the historical text writes frozen as input captures, then its projection activation",
    _legacy_inputs_then_project,
    _projection_committed,
)


@dataclass(frozen=True)
class Link:
    tag: str
    activate: Activation

    @property
    def predecessor(self) -> str:
        return SUCCESSOR_CHAIN[SUCCESSOR_CHAIN.index(self.tag) - 1]


#: The upgrade table, oldest first: one row per successor from the floor up. A successor adds its row.
UPGRADES: tuple[Link, ...] = (
    # The facet-belief fixes move the belief and what each attempt derived from it.
    Link(FACET_BELIEF_FIX_ALGORITHM_VERSION, whole_vault_rebuild),
    # The grade channel fixes re-read, once, the answers whose live observation earlier rebuilds never superseded,
    # which moves canonical facet cells.
    Link(GRADE_CHANNEL_FIX_ALGORITHM_VERSION, whole_vault_rebuild),
    # The evidence reading fixes move what a rebuild derives from stored history: a replacement grade's channel and
    # source, a 0.0 confidence, the diagnosis receipts of answers with an unassessed criterion, and the episode
    # posteriors that held an exposed probe answer.
    Link(EVIDENCE_READING_FIX_ALGORITHM_VERSION, whole_vault_rebuild),
    # The committed-check credit changes how new decisions value a lesson offer; nothing already derived moves.
    Link(COMMITTED_CHECK_DELIVERY_ALGORITHM_VERSION, idempotent_projection),
    # A section's end finishes it: only new reading events behave differently (no completion, end or exposure already
    # recorded is reinterpreted, and no end recorded before the upgrade finishes anything).
    Link(SECTION_END_ALGORITHM_VERSION, idempotent_projection),
    # An untaken repair episode ends: only sweeps after the upgrade behave differently (no episode, task or outcome
    # already recorded is reinterpreted; an episode open at the upgrade is ended by the first sweep after it).
    Link(UNTAKEN_EPISODE_END_ALGORITHM_VERSION, idempotent_projection),
    # Same-second grades fold in the order they were applied: every prefix reader's order moves for tied attempts,
    # so what a rebuild derives moves. The attempts applied before the upgrade are ranked first, in the
    # predecessor's order.
    Link(APPLICATION_ORDER_ALGORITHM_VERSION, legacy_order_then_rebuild),
    # A grade application's required facets are the ones captured with its attempt: what a rebuild derives moves
    # wherever a sibling's lifecycle changed between answers. The attempts applied before the upgrade get the
    # predecessor's reading first, labelled a reconstruction.
    Link(LIFECYCLE_INPUTS_ALGORITHM_VERSION, legacy_lifecycle_inputs_then_rebuild),
    # A learning object's mastery seeds from the claims recorded where its row was first persisted: what a rebuild
    # derives moves wherever a claim that does not re-anchor was made after a learning object was materialized. The
    # learning objects materialized before the upgrade get the predecessor's seed first, labelled a reconstruction.
    Link(MASTERY_SEED_ALGORITHM_VERSION, legacy_mastery_seeds_then_rebuild),
    # A scratchpad's committed words are learner text: only blocks committed from the upgrade on are emitted (the
    # pads' own sweep then queues the words standing at the upgrade), and nothing already derived reads a pad.
    Link(PAD_TEXT_ALGORITHM_VERSION, idempotent_projection),
    # Inline checks: only administrations from the upgrade on behave differently (none exists before migration 270),
    # and every effect on evidence is an ordinary attempt or reveal row, which the projection already reads.
    Link(INLINE_CHECK_ALGORITHM_VERSION, idempotent_projection),
    # The router decides the automatic lane's probe: only decisions made after the upgrade behave differently (no
    # recorded decision, probe, observation or episode is reinterpreted, and replay runs no decision policy).
    Link(PROBE_ROUTER_ALGORITHM_VERSION, idempotent_projection),
    # The difficulty label leaves mastery and surprise: what is derived from every past answer moves (mastery without
    # the item term; surprise scored against AD's recorded forecast, else mastery's own, marked), so the vault is
    # rebuilt under the tag. No past answer has a grade-time receipt: none is made up, they fall back to mastery.
    Link(LABEL_RETIRED_ALGORITHM_VERSION, whole_vault_rebuild),
    # The lesson-weight fit reads the curve the grader used: the predecessor's curves (label-free from the retirement)
    # and missing markers are frozen before any projection is cleared, then the whole vault is rebuilt (the fit refits
    # on them).
    Link(LESSON_WEIGHT_CURVES_ALGORITHM_VERSION, frozen_grade_curves_then_rebuild),
    Link(FORECAST_SCORING_ALGORITHM_VERSION, whole_vault_rebuild),
    Link(SELECTED_FORECAST_ALGORITHM_VERSION, whole_vault_rebuild),
    # Mastery records each application's facts and the fit reads them: the rebuild rewrites every attempt's record.
    Link(LESSON_WEIGHT_FACTS_ALGORITHM_VERSION, whole_vault_rebuild),
    # An answer mastery did not apply resolves no lesson check: the rebuild refits the lesson weight on the outcomes
    # that remain (no stored row is rewritten by hand).
    Link(OUTCOME_FIXES_ALGORITHM_VERSION, whole_vault_rebuild),
    # The probe router's re-review fixes: only decisions made after the upgrade behave differently (a forced head's
    # propensity, a learned draw's, the probe ranking, the prior an episode administers); no recorded decision,
    # episode or observation is reinterpreted, and replay runs no decision policy.
    Link(PROBE_ROUTER_FIXES_ALGORITHM_VERSION, idempotent_projection),
    # WB3 (mvp-0.78): only blocks, deferrals, pause days, reactions and setup-only reps created from the upgrade on
    # behave differently; nothing already derived changes.
    Link(WB3_ALGORITHM_VERSION, idempotent_projection),
    # Released holds and regrades feed the probe episode's belief: every presented answer a later grading revision
    # released or replaced is read anew, so the episodes holding one believe otherwise and their stored misconception
    # marginals are persisted again; no raw row is rewritten.
    Link(REVISED_PROBE_READING_ALGORITHM_VERSION, revised_probe_beliefs_then_rebuild),
    # Teacher TE6: only lessons whose nodes land after the upgrade draw a generated check, and the fit's difficulty
    # offset reads only a generated check's answer; no stored check, forecast or attempt is reinterpreted.
    Link(DELAYED_GENERATED_ALGORITHM_VERSION, idempotent_projection),
    # "Not right now" lets go of the question: serving and the open plan read the deferral rows from the upgrade on
    # (a row still inside its backoff at the upgrade holds its item too: the learner's own recent choice); nothing
    # stored is derived from them, so nothing is rebuilt.
    Link(NOT_RIGHT_NOW_ALGORITHM_VERSION, idempotent_projection),
    # Model-written text is released only by the capture of what its writer was shown: history is frozen once,
    # certified where its retained prompt proves it and labelled incomplete elsewhere; nothing derived moves.
    Link(DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION, legacy_diagnosis_inputs_then_projection),
    # Adaptive difficulty reads no difficulty label: its state over every past answer moves (no z_llm signal, its
    # weight out of the priors), so AD's derived tables are re-derived by the rebuild. Serve-input rows and the
    # forecasts recorded from them stay as written; surprise keeps reading those recorded forecasts.
    Link(AD_LABEL_SIGNAL_RETIRED_ALGORITHM_VERSION, whole_vault_rebuild),
    # A new exam reservation ties on no difficulty stratum: only reservations made after the upgrade differ, and a
    # reservation is a raw row, never replayed; recorded reservations keep their stratum as written.
    Link(EXAM_STRATA_RETIRED_ALGORITHM_VERSION, idempotent_projection),
    # An answer's own key display is no exposure of it: the intervention outcomes, a replayed projection, move for
    # past answers, and the whole-vault rebuild is the one existing activation that re-derives them (the projection
    # activation does not run their replayer). Coldness receipts are raw receipts: those written before keep v4.
    Link(OWN_DISCLOSURE_ALGORITHM_VERSION, whole_vault_rebuild),
    # A shown tutor reply is judged by the Decider and read by its verdict: only displays judged after the upgrade
    # have one (the job, never the activation, judges a window still open), so nothing derived from history moves.
    Link(REVEAL_VERDICT_ALGORITHM_VERSION, idempotent_projection),
    # Open lessons: only a lesson opened at the tag writes partial receipts (a lesson opened before it keeps its
    # predecessor's record until it closes), and the resume candidate reads only the lessons table as it is; no stored
    # receipt, check or opportunity is reinterpreted.
    Link(OPEN_LESSONS_ALGORITHM_VERSION, idempotent_projection),
)


def targets(links: Sequence[Link] | None = None) -> tuple[str, ...]:
    """The tags ``learnloop upgrade --to`` accepts."""

    return tuple(link.tag for link in (UPGRADES if links is None else links))


def upgrade(
    root: Path, *, to: str = LATEST_ALGORITHM_VERSION, clock: Clock | None = None, links: Sequence[Link] | None = None
) -> UpgradeResult:
    """Bring the vault at ``root`` to ``to`` through the table, one activation per row from its own tag.

    On a vault already at ``to`` whose activation did not commit (the process died after publishing the config,
    or the vault was born at the tag), it completes the activation. A vault below the floor is refused with the
    route through ``pre-floor``."""

    root = Path(root)
    with vault_mutation_lock(root, purpose="upgrade"):
        try:
            return _upgrade(root, to=to, clock=clock, links=UPGRADES if links is None else links)
        except BelowOldestSupported as refused:
            return UpgradeResult(upgraded=False, from_version=refused.tag or "no algorithm_version", to_version=to,
                                 problems=[str(refused)])
        except activation_journal.InterruptedActivation as refused:
            # Raised before anything is written: a journal this process cannot read.
            return UpgradeResult(upgraded=False, from_version=_named_or_unknown(root), to_version=to,
                                 problems=[str(refused)])


def _named_or_unknown(root: Path) -> str:
    try:
        return published_algorithm_version(root / "learnloop.toml") or "no algorithm_version"
    except Exception:  # the result's label only; the refusal itself is the problem reported
        return "unknown"


def _upgrade(root: Path, *, to: str, clock: Clock | None, links: Sequence[Link]) -> UpgradeResult:
    by_tag = {link.tag: link for link in links}
    if to not in by_tag:
        raise ValueError(f"no upgrade to {to!r}; this LearnLoop upgrades to {', '.join(by_tag)}")
    completed = complete_interrupted_activation(root, clock=clock, links=links)
    vault = load_vault(root)
    original = vault.config.algorithms.algorithm_version
    sqlite_path = VaultPaths(vault.root, vault.config).sqlite_path
    if activation_journal.pending(sqlite_path):
        return UpgradeResult(upgraded=False, from_version=original, to_version=to,
                             problems=[_unknown_journal(sqlite_path)])
    # The walk starts from the database's tag (the writer fence's row) when it has one.
    original, repaired, refused = _start_from_the_database(root, sqlite_path, original)
    if refused is not None:
        return UpgradeResult(upgraded=False, from_version=original, to_version=to, problems=[refused])
    result = _walk_to(root, to=to, original=original, completed=completed, clock=clock, links=links, by_tag=by_tag)
    result.notes[:0] = repaired
    return result


def _start_from_the_database(root: Path, sqlite_path: Path, named: str) -> tuple[str, list[str], str | None]:
    """The tag the walk starts from, the notes of a repair, and a refusal. A config that disagrees with the database's
    tag (restored from an older copy, or edited by hand; no journal stands) is set back to it first: walking from the
    file would move the database's tag back or sideways, and answering "already" would leave the file behind it.

    A vault with no database yet (its content only) has no recorded tag: the walk goes on, and the repository opener
    creates the database as it always did. An existing database that cannot be read still stops the walk."""

    if not sqlite_path.exists():
        return named, [], None
    with closing(connect(sqlite_path, read_only=True)) as connection:
        recorded = writer_fence.recorded_tag(connection)
    if recorded is None or recorded == named:
        return named, [], None
    if recorded not in SUCCESSOR_CHAIN:
        return named, [], (
            f"this vault's database is at {recorded}, a tag this LearnLoop does not know (a newer LearnLoop "
            f"upgraded it), while learnloop.toml names {named}: open it with that LearnLoop"
        )
    publish_algorithm_version(root / "learnloop.toml", named, recorded)
    return recorded, [f"learnloop.toml named {named} but the vault's database is at {recorded}: the config names "
                      f"{recorded} again"], None


def _walk_to(root: Path, *, to: str, original: str, completed: str | None, clock: Clock | None,
             links: Sequence[Link], by_tag: dict[str, Link]) -> UpgradeResult:
    if original == to:
        if completed == to:
            return UpgradeResult(upgraded=True, from_version=to, to_version=to,
                                 notes=[f"completed the interrupted activation of {to}"])
        link = by_tag[to]
        if not _activate(root, link, publish=False, clock=clock):
            return UpgradeResult(upgraded=False, from_version=original, to_version=to,
                                 problems=[f"vault is already {to}"])
        return UpgradeResult(upgraded=True, from_version=to, to_version=to,
                             notes=[f"completed the activation of {to} ({link.activate.description})"])
    walk = _walk(links, original, to)
    if walk is None:
        return UpgradeResult(
            upgraded=False, from_version=original, to_version=to,
            problems=[
                f"cannot upgrade from {original!r} to {to!r}: only {links[0].predecessor!r} to "
                f"{by_tag[to].predecessor!r} upgrade to it"
            ],
        )
    for link in walk:
        _activate(root, link, publish=True, clock=clock)
    return UpgradeResult(upgraded=True, from_version=original, to_version=to)


def _walk(links: Sequence[Link], original: str, to: str) -> list[Link] | None:
    """The rows from the one whose predecessor is ``original`` through ``to``; None when there is no such path (a
    jump: ``original`` is no predecessor in the table, or is past ``to``)."""

    tags = [link.tag for link in links]
    start = next((index for index, link in enumerate(links) if link.predecessor == original), None)
    end = tags.index(to)
    if start is None or start > end:
        return None
    return list(links[start:end + 1])


def _unknown_journal(sqlite_path: Path) -> str:
    return (
        f"{activation_journal.journal_path(sqlite_path).name} beside the database names an upgrade this LearnLoop "
        f"has no row for ({activation_journal.message(sqlite_path)})"
    )


def complete_interrupted_activation(
    root: Path, *, vault: LoadedVault | None = None, clock: Clock | None = None, links: Sequence[Link] | None = None
) -> str | None:
    """Finish an activation a dead process left journalled; the tag it completed, or None.

    Safe to call on every vault open: without a journal it checks one path (beside the database of ``vault``, the
    loaded vault at ``root`` when the caller has it) and returns. Under the vault mutation lock (re-entrant), so
    it waits for an upgrade still running in another process rather than racing it. A journal naming a tag the
    table has no row for is left standing, so the opener refuses with the upgrade message."""

    root = Path(root)
    if not _journal_path(vault if vault is not None else load_vault(root)).exists():
        return None
    with vault_mutation_lock(root, purpose="upgrade_recovery"):
        # This context is the activation's own writer: its opens complete nothing and are not refused while the
        # journal stands.
        with activation_journal.completing_activation():
            vault = load_vault(root)
            journal_path = _journal_path(vault)
            # Raises, keeping the journal, when it cannot be read.
            journal = activation_journal.read(VaultPaths(vault.root, vault.config).sqlite_path)
            if journal is None:
                return None
            if journal == "torn":
                # Torn before its fsync, which precedes the publication: the config never named the target, so
                # nothing of that activation is in force.
                journal_path.unlink(missing_ok=True)
                return None
            predecessor, target = journal
            # Completing it would run a link this code no longer has.
            refuse_journal_below_floor(root, predecessor, target)
            if vault.config.algorithms.algorithm_version != target:
                # The publication never took effect (the transaction rolled back with it), or the vault names another
                # tag since: nothing of that activation is in force.
                journal_path.unlink(missing_ok=True)
                return None
            link = next((link for link in (UPGRADES if links is None else links) if link.tag == target), None)
            if link is None:
                return None
            # False: the process died between the commit and the journal's removal (already complete).
            activated = _activate(root, link, publish=False, clock=clock)
            journal_path.unlink(missing_ok=True)
            return target if activated else None


def _activate(root: Path, link: Link, *, publish: bool, clock: Clock | None) -> bool:
    """Activate ``link`` in one transaction; ``publish``: the config still names its predecessor.

    Without ``publish`` the config already names the tag: this completes an activation that did not commit, and
    does nothing (returning False) once one has."""

    with activation_journal.completing_activation():
        root = Path(root).resolve()
        sqlite_path = VaultPaths(root, load_config(root / "learnloop.toml", load_environment=False)).sqlite_path
        # The writer fence: the activation's connections write under both tags, the predecessor's for what it
        # freezes before the database's tag moves and the successor's for what it derives after.
        with writer_fence.writing_under(sqlite_path, link.predecessor, link.tag):
            activated = _activate_as_writer(root, link, publish=publish, clock=clock)
        # Committed (or already committed): this process now writes under the successor's tag.
        writer_fence.observe(sqlite_path, link.tag)
        return activated


@contextmanager
def _activation_transaction(repository: Repository, link: Link, *, snapshot_history: bool, publish: bool):
    # Each first snapshot commits before replay can clear its source. Recheck under BEGIN IMMEDIATE:
    # an already attached predecessor writer could have applied another grade between transactions.
    while True:
        with repository.atomic():
            if snapshot_history and link.activate.snapshot and (publish or not link.activate.committed(repository, link.tag)):
                if link.activate.snapshot(repository, link.predecessor):
                    continue
            yield
            return


def _activate_as_writer(root: Path, link: Link, *, publish: bool, clock: Clock | None) -> bool:
    vault = load_vault(root)
    predecessor, target = link.predecessor, link.tag
    expected = predecessor if publish else target
    if vault.config.algorithms.algorithm_version != expected:  # pragma: no cover - the caller read it under the lock
        raise RuntimeError(f"{root}: algorithm_version changed during the upgrade to {target}")
    sqlite_path = VaultPaths(vault.root, vault.config).sqlite_path
    repository = open_vault_repository(vault.root, sqlite_path)
    config_path = root / "learnloop.toml"
    journal_path = _journal_path(vault)
    # A vault born at the tag has no predecessor projection to freeze.
    snapshot_history = publish or journal_path.exists()
    published = False
    try:
        with _activation_transaction(repository, link, snapshot_history=snapshot_history, publish=publish):
            if not publish and link.activate.committed(repository, target):
                return False
            # The predecessor's manifest, frozen from its own config (only the version line differs).
            vault.config.algorithms.algorithm_version = predecessor
            registry_service.freeze_manifest(vault, repository, algorithm_version=predecessor, clock=clock)
            # The database's tag moves here, inside the transaction: it commits with the successor's state and
            # never before it, so a writer still at the predecessor is refused from the commit on.
            with repository.connection() as connection:
                # From the predecessor only, under this transaction's lock: never back or sideways.
                writer_fence.advance(connection, predecessor=predecessor, target=target,
                                     recorded_at=utc_now_iso(clock))
            vault.config.algorithms.algorithm_version = target
            link.activate.run(vault, repository, predecessor, clock)
            registry_service.refresh(vault, repository, clock=clock)
            if publish:
                write_activation_journal(journal_path, predecessor, target)

                def renamed() -> None:
                    nonlocal published
                    published = True

                publish_algorithm_version(config_path, predecessor, target, renamed=renamed)
                # Read back from the renamed file as an opener will read it: committing while the config names
                # anything else would serve the successor's state under another tag's behaviour.
                named = published_algorithm_version(config_path)
                if named != target:
                    raise UnpublishedTag(f"{config_path} names {named!r} after publishing {target}")
    except BaseException as failure:
        if not publish:
            raise
        restored = True
        if published:
            # The transaction rolled back after the rename: name the predecessor again, whatever the renamed file
            # names (its read-back can be what failed).
            try:
                publish_algorithm_version(config_path, None, predecessor)
            except Exception as restore_failure:  # pragma: no cover - a second failure on the same file
                restored = False
                failure.add_note(
                    f"{config_path} may still name {target} over the {predecessor} database "
                    f"({restore_failure}); the activation journal stays, so the next start or "
                    f"`learnloop upgrade --to {target}` completes it"
                )
        if restored:
            journal_path.unlink(missing_ok=True)
        raise
    journal_path.unlink(missing_ok=True)
    return True


def _journal_path(vault: LoadedVault) -> Path:
    return activation_journal.journal_path(VaultPaths(vault.root, vault.config).sqlite_path)


def write_activation_journal(path: Path, predecessor: str, target: str) -> None:
    """Write the journal durably: temporary file, fsync, rename, directory fsync."""

    tmp = path.with_name(path.name + ".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as handle:
            handle.write(json.dumps({"predecessor": predecessor, "target": target}, sort_keys=True))
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    tmp.replace(path)
    _fsync_directory(path.parent)


def publish_algorithm_version(
    config_path: Path, from_version: str | None, to_version: str, *, renamed: Callable[[], None] | None = None
) -> None:
    """The config's durable publication: the rename lands before the caller commits, and after a power loss it is
    never older than the commit (the temporary file is fsynced before the rename, the directory after it).

    ``renamed`` is called once the rename has landed and before the directory's fsync, which can still fail: from
    then on the config names ``to_version``."""

    rewrite_algorithm_version(config_path, from_version, to_version, durable=True)
    if renamed is not None:
        renamed()
    _fsync_directory(config_path.parent)


def published_algorithm_version(config_path: Path) -> str | None:
    """The tag the config at ``config_path`` names, parsed as every opener parses it; None when it names none."""

    algorithms = load_config(config_path, load_environment=False).algorithms
    return algorithms.algorithm_version if "algorithm_version" in algorithms.model_fields_set else None


def rewrite_algorithm_version(
    config_path: Path, from_version: str | None, to_version: str, *, durable: bool = False
) -> None:
    """Atomically set the config's ``[algorithms] algorithm_version`` to ``to_version`` (write-temp + rename),
    keeping every comment and the layout. ``from_version``: the tag the config must name now (None: any).

    The setting is found by parsing the TOML: a comment or another table holding the same text matched first and
    left the setting as it was. ``durable`` fsyncs the temporary file before the rename (a failure there removes
    it and leaves the config untouched), so the rename is the last step and anything that can fail after it is the
    caller's."""

    text = config_path.read_text(encoding="utf-8")
    if from_version is not None and published_algorithm_version(config_path) != from_version:
        raise ValueError(f"{config_path} does not name algorithm_version = \"{from_version}\" under [algorithms]")
    updated = updated_config_text(text, {("algorithms", "algorithm_version"): to_version}, source=config_path)
    tmp = config_path.with_suffix(config_path.suffix + ".tmp")
    if not durable:
        tmp.write_text(updated, encoding="utf-8")
        tmp.replace(config_path)
        return
    try:
        with open(tmp, "w", encoding="utf-8") as handle:
            handle.write(updated)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    tmp.replace(config_path)


def _fsync_directory(directory: Path) -> None:
    handle = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(handle)
    finally:
        os.close(handle)


__all__ = [
    "UPGRADES",
    "Activation",
    "Link",
    "UnpublishedTag",
    "UpgradeResult",
    "complete_interrupted_activation",
    "idempotent_projection",
    "legacy_lifecycle_inputs_then_rebuild",
    "legacy_mastery_seeds_then_rebuild",
    "legacy_order_then_rebuild",
    "publish_algorithm_version",
    "published_algorithm_version",
    "rewrite_algorithm_version",
    "targets",
    "upgrade",
    "whole_vault_rebuild",
    "write_activation_journal",
]
