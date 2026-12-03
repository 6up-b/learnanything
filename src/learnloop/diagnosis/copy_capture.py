"""Deterministic text copies consume frozen origins, never a new model context."""

import json
from contextlib import contextmanager
from contextvars import ContextVar

from learnloop.clock import utc_now_iso
from learnloop.db.stores.input_captures import canonical, digest
from learnloop.db.stores.write_provenance import CapturedWriteRecord, WriteRecord
from learnloop.input_capture import CapturedFragment, Fragment, IdentityFragment, capture_context

_guard = ContextVar("copy_capture_owner", default=None)


@contextmanager
def owned_copies(guard):
    token = _guard.set(guard)
    try:
        yield
    finally:
        _guard.reset(token)


def capture_copy(repository, vault, *, owner_id, text, record, refs, clock=None):
    from learnloop.diagnosis.text_gaps.capture import enabled

    if not enabled(vault):
        return record
    guard = _guard.get() or (lambda: None)

    def read(connection):
        fragments = []
        uncertainty = WriteRecord(complete=record.complete, missing=record.missing, derived_from=record.derived_from)
        for kind, source_id in refs:
            rows = connection.execute(
                "SELECT capture_id, capture_selection_json FROM text_write_provenance "
                "WHERE kind = ? AND record_id = ? ORDER BY id", (kind, source_id),
            ).fetchall()
            if not rows:
                uncertainty = uncertainty.join(record, WriteRecord.incomplete(f"copy_origin_uncaptured:{kind}:{source_id}"))
            for capture_id, selections in rows:
                if not capture_id and not selections:
                    uncertainty = uncertainty.join(record, WriteRecord.incomplete(f"copy_origin_uncaptured:{kind}:{source_id}"))
                if capture_id:
                    fragments.append(CapturedFragment(id=f"origin:{len(fragments)}", text=text, capture_id=capture_id))
                for selection in json.loads(selections or "[]"):
                    fragments.append(CapturedFragment(id=f"origin:{len(fragments)}", text=text,
                                                       capture_id=selection["capture_id"],
                                                       selection=tuple(selection["fragments"])))
        fragments.append(IdentityFragment(id="copy", text=text, record=uncertainty))
        return tuple(fragments)

    result = capture_context(
        repository, owner_kind="deterministic_copy", owner_id=owner_id, owner_revision=digest(text),
        purpose="copy", algorithm_version=vault.config.algorithms.algorithm_version,
        builder_version="text_copy_capture_v1", prompt_version="none", cutoff={}, read=read,
        render=lambda values: values[-1], owner_guard=lambda connection: guard(), recorded_at=utc_now_iso(clock),
    )
    return CapturedWriteRecord(record.inputs, record.complete, record.missing, record.derived_from,
                               capture_id=result.capture_id, guard=guard)


def capture_authored(repository, vault, *, owner_id, text, record, facets, clock=None):
    """Freeze the exact authored claims used to compose a correction."""
    from learnloop import input_capture

    if not text or not input_capture.enabled(vault):
        return record
    guard = _guard.get() or (lambda: None)
    fragments = (Fragment(id="correction", text=text, record=record), *(
        Fragment(id=f"facet:{facet.id}", text=canonical(facet.model_dump(mode="json")), record=WriteRecord(),
                 source_kind="facet", source_id=facet.id, source_revision=digest(canonical(facet.model_dump(mode="json"))))
        for facet in facets
    ))
    frozen = capture_context(
        repository, owner_kind="deterministic_copy", owner_id=owner_id, owner_revision=digest(text),
        purpose="authored_correction", algorithm_version=vault.config.algorithms.algorithm_version,
        builder_version="authored_correction_capture_v1", prompt_version="none", cutoff={},
        read=lambda connection: fragments, render=lambda values: values[0],
        owner_guard=lambda connection: guard(), recorded_at=utc_now_iso(clock),
    )
    return CapturedWriteRecord(record.inputs, record.complete, record.missing, record.derived_from,
                               capture_id=frozen.capture_id, guard=guard)
