"""One diagnosis: assemble the context, call the diagnoser, validate (§5).

This is the unit both M1 (offline, into a scratch copy) and M2 (the async
worker) run. It never writes; the caller persists the outcome as a
``attempt_diagnoses``-shaped row plus a context receipt.
"""

from __future__ import annotations

import time
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from learnloop.ai.errors import AIInterrupted, AIProviderUnavailable
from learnloop.ai.spend import SpendLimitExceeded
from learnloop.ai.transport import READ_ONLY_WORKSPACE, OperationClient
from learnloop.diagnosis.split.context import (
    AssembledContext,
    CurrentAttempt,
    HistoryRetriever,
    RegistryRetriever,
    assemble_diagnosis_context,
)
from learnloop.diagnosis.split.contract import (
    diagnosis_prompt,
    diagnosis_prompt_version,
    request_diagnosis_proposal,
)
from learnloop.diagnosis.split.history import HistoryStore
from learnloop.diagnosis.split.settings import (
    DIAGNOSIS_PROMPT_VERSION,
    DiagnosisSettings,
    HistoryMode,
)
from learnloop.diagnosis.split.snapshot import snapshot_workspace
from learnloop.diagnosis.split.validation import validate_diagnosis_proposal
from learnloop.vault.models import LoadedVault, PracticeItem, Rubric

#: (purpose, estimated prompt tokens) -> context admitting one paid request.
CallGuard = Callable[[str, int], AbstractContextManager]

SKIPPED_NO_WORKSPACE = "provider_lacks_read_only_workspace"


@dataclass
class DiagnosisOutcome:
    attempt_id: str
    mode: str
    status: str  # completed | failed | validation_rejected | skipped
    proposal: dict[str, Any] | None = None
    validation_report: dict[str, Any] = field(default_factory=dict)
    receipt: dict[str, Any] = field(default_factory=dict)
    anchoring_suspect: bool = False
    validated_citations: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None
    provider: str | None = None
    model: str | None = None
    prompt_version: str = DIAGNOSIS_PROMPT_VERSION
    latency_seconds: float | None = None
    context_hash: str | None = None
    prompt_tokens: int | None = None
    #: What the diagnoser read (``provenance.DiagnosisReads``); None when
    #: nothing was sent.
    reads: Any = None
    #: Its closed record (``write_provenance.WriteRecord``), frozen when the
    #: context (and the snapshot export) was built, before the diagnoser ran
    #: (codex review F3); the diagnosis records exactly this.
    record: Any = None
    capture_id: str | None = None
    capture_selection: list[dict[str, Any]] | None = None

    @property
    def unknown_id_count(self) -> int:
        return int(self.validation_report.get("unknown_id_count") or 0)


def supports_snapshot(client: Any) -> bool:
    supports = getattr(client, "supports", None)
    return bool(callable(supports) and supports(READ_ONLY_WORKSPACE))


def _call(
    client: OperationClient,
    assembled: AssembledContext,
    *,
    guard: CallGuard | None,
    workspace: Path | None,
    captured_prompt: str | None = None,
    capture_owner: Any = None,
    prepared: Any = None,
) -> tuple[Any, int, str | None]:
    prompt_tokens = (len(diagnosis_prompt(assembled).encode("utf-8")) + 3) // 4
    if workspace is not None and getattr(client, "inlines_workspace", False) is True:
        # The transport puts the whole export into the prompt (the Codex
        # transport since the tool lockdown's round 3): admit what it sends.
        prompt_tokens += (_workspace_bytes(workspace) + 3) // 4
    from learnloop.clock import utc_now_iso
    from learnloop.ai.input_capture import capture_requests

    tracking = capture_requests(capture_owner.repository, prepared, owner_guard=capture_owner.guard,
                                recorded_at=utc_now_iso(capture_owner.clock)) if capture_owner else nullcontext()
    with tracking as dispatched, (guard("diagnosis", prompt_tokens) if guard is not None else nullcontext()):
        proposal = request_diagnosis_proposal(client, assembled, workspace=workspace, captured_prompt=captured_prompt)
        return proposal, prompt_tokens, dispatched.capture_id if dispatched else None


def _workspace_bytes(root: Path) -> int:
    return sum(path.stat().st_size for path in Path(root).rglob("*") if path.is_file())


def run_diagnosis(
    client: OperationClient,
    *,
    vault: LoadedVault,
    item: PracticeItem,
    rubric: Rubric,
    store: HistoryStore,
    current: CurrentAttempt,
    settings: DiagnosisSettings,
    mode: HistoryMode | None = None,
    retriever: HistoryRetriever | None = None,
    guard: CallGuard | None = None,
    snapshot_parent: Path | None = None,
    token_budget: int | None = None,
    registry_retriever: RegistryRetriever | None = None,
    prior_analysis: Any = None,
    capture_owner: Any = None,
) -> DiagnosisOutcome:
    """Diagnose one blind-graded attempt in one history mode.

    Provider failures and invalid output become ``status='failed'`` with the
    error class recorded; a spend refusal or cancellation propagates, because
    the caller must stop rather than record a diagnosis that never ran.

    ``prior_analysis`` (learner-blindness relax): the prior-analysis arm and
    its reader (``prior_analysis.PriorAnalysis``), handed to the context
    assembly; None assembles exactly as before.
    """

    mode = mode or settings.history_mode
    outcome = DiagnosisOutcome(
        attempt_id=current.attempt_id,
        mode=mode,
        status="failed",
        provider=getattr(client, "provider_name", None),
        model=getattr(client, "model", None),
    )
    if mode == "snapshot" and not supports_snapshot(client):
        outcome.status = "skipped"
        outcome.error = SKIPPED_NO_WORKSPACE
        return outcome
    started = time.monotonic()
    try:
        if mode == "snapshot":
            with snapshot_workspace(vault, store, current.ref(), parent=snapshot_parent) as manifest:
                assembled = assemble_diagnosis_context(
                    vault,
                    store,
                    current,
                    settings,
                    mode=mode,
                    snapshot_manifest=manifest.as_context_note(),
                    token_budget=token_budget,
                    registry_retriever=registry_retriever,
                    prior_analysis=prior_analysis,
                )
                outcome.receipt = dict(assembled.receipt)
                outcome.context_hash = assembled.context_hash
                outcome.prompt_version = diagnosis_prompt_version(assembled)
                from learnloop.diagnosis.split.provenance import frozen_record, snapshot_reads, snapshot_record

                # What the context shows, frozen before the diagnoser runs (F3).
                frozen = frozen_record(store, assembled.reads)
                prepared, exported = None, None
                if capture_owner is not None:
                    from learnloop.diagnosis.split.capture import prepare

                    prepared, exported = prepare(capture_owner, store, assembled, manifest,
                                                 render=diagnosis_prompt, prompt_version=diagnosis_prompt_version)
                    outcome.capture_id = prepared.capture_id
                proposal, outcome.prompt_tokens, outcome.capture_id = _call(
                    client, assembled, guard=guard, workspace=manifest.root,
                    captured_prompt=prepared.request if prepared else None, capture_owner=capture_owner, prepared=prepared)
                activity = getattr(client, "workspace_activity", None)
                opened = activity() if callable(activity) else None
                outcome.receipt["snapshot"] = {
                    **manifest.as_receipt(),
                    "opened": opened,
                    "opened_reported": opened is not None,
                }
                # The export entries the reported reads served, recorded with
                # the diagnosis (never inferred from what it wrote): their
                # records as frozen when the export was written.
                from learnloop.diagnosis.split.provenance import served_entries

                how, served = served_entries(manifest.entries, opened)
                # "whole" and "outside" serve every entry: the count, not the
                # paths, keeps the receipt small on a large vault.
                outcome.receipt["snapshot"]["served"] = {
                    "how": how,
                    "entry_count": len(served),
                    "paths": list(served) if how == "entries" else [],
                }
                outcome.reads = assembled.reads.join(snapshot_reads(manifest.entries, opened))
                outcome.record = frozen.join(snapshot_record(manifest.entries, opened))
                if exported is not None:
                    from learnloop.diagnosis.split.capture import selection

                    outcome.capture_selection = selection(manifest, opened, exported.capture_id)
                validated = validate_diagnosis_proposal(
                    proposal,
                    assembled=assembled,
                    current=current,
                    vault=vault,
                    item=item,
                    rubric=rubric,
                    store=store,
                    snapshot_known=manifest.known,
                )
        else:
            assembled = assemble_diagnosis_context(
                vault,
                store,
                current,
                settings,
                mode=mode,
                retriever=retriever,
                token_budget=token_budget,
                registry_retriever=registry_retriever,
                prior_analysis=prior_analysis,
            )
            outcome.receipt = dict(assembled.receipt)
            outcome.context_hash = assembled.context_hash
            outcome.prompt_version = diagnosis_prompt_version(assembled)
            outcome.reads = assembled.reads
            from learnloop.diagnosis.split.provenance import frozen_record

            # What the context shows, frozen before the diagnoser runs (F3).
            outcome.record = frozen_record(store, assembled.reads)
            prepared = None
            if capture_owner is not None:
                from learnloop.diagnosis.split.capture import prepare

                prepared, _ = prepare(capture_owner, store, assembled,
                                      render=diagnosis_prompt, prompt_version=diagnosis_prompt_version)
                outcome.capture_id = prepared.capture_id
            proposal, outcome.prompt_tokens, outcome.capture_id = _call(
                client, assembled, guard=guard, workspace=None,
                captured_prompt=prepared.request if prepared else None, capture_owner=capture_owner, prepared=prepared)
            validated = validate_diagnosis_proposal(
                proposal,
                assembled=assembled,
                current=current,
                vault=vault,
                item=item,
                rubric=rubric,
                store=store,
            )
    except (AIInterrupted, SpendLimitExceeded):
        raise
    except (AIProviderUnavailable, ValueError) as exc:
        outcome.error = type(exc).__name__
        outcome.latency_seconds = round(time.monotonic() - started, 3)
        return outcome
    outcome.latency_seconds = round(time.monotonic() - started, 3)
    outcome.status = validated.status
    outcome.proposal = validated.proposal
    outcome.validation_report = validated.report
    outcome.anchoring_suspect = validated.anchoring_suspect
    outcome.validated_citations = validated.citations_as_dicts()
    outcome.receipt["anchoring_suspect"] = validated.anchoring_suspect
    outcome.receipt["validated_citations"] = outcome.validated_citations
    return outcome


__all__ = [
    "CallGuard",
    "DiagnosisOutcome",
    "SKIPPED_NO_WORKSPACE",
    "run_diagnosis",
    "supports_snapshot",
]
