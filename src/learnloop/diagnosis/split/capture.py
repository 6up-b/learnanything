"""Prepared inline and exported diagnosis inputs, owned by their live job."""

from dataclasses import dataclass
from typing import Any, Callable

from learnloop.clock import utc_now_iso
from learnloop.db.stores.input_captures import CaptureIntegrityError, canonical, digest, require
from learnloop.db.stores.write_provenance import WriteRecord
from learnloop.input_capture import Fragment, NamedFragment, capture_context
from learnloop.diagnosis.split.contract import diagnosis_prompt, diagnosis_prompt_version
from learnloop.diagnosis.split.provenance import (
    SNAPSHOT_OUTSIDE, SNAPSHOT_UNREPORTED, diagnosis_record, served_entries,
)


@dataclass(frozen=True)
class DiagnosisOwner:
    repository: Any
    owner_id: str
    revision: str
    algorithm_version: str
    guard: Callable[[], None]
    clock: Any = None

    def freeze(self, *, purpose, read, render, prompt_version, cutoff):
        return capture_context(
            self.repository, owner_kind="diagnosis_job", owner_id=self.owner_id,
            owner_revision=self.revision, purpose=purpose, algorithm_version=self.algorithm_version,
            builder_version="diagnosis_capture_v1", prompt_version=prompt_version, cutoff=cutoff,
            read=read, render=render, owner_guard=lambda connection: self.guard(),
            recorded_at=utc_now_iso(self.clock),
        )


def prepare(owner, store, assembled, manifest=None):
    stamps = tuple(sorted(getattr(store, "grading_marks", lambda: {})().items()))

    def read(connection):
        record = diagnosis_record(connection, assembled.reads)
        common = dict(record=record, prior_read=True, grading_stamps=stamps)
        return (Fragment(id="request", text=diagnosis_prompt(assembled), **common), *(
            NamedFragment(id=f"name:{index}", text=name, topic_id=topic, name_role="title", **common)
            for index, (topic, name) in enumerate(assembled.reads.titles)
        ), *(
            Fragment(id=f"item:{item}", text=canonical(assembled.current), source_kind="practice_item",
                     source_id=item, source_revision=digest(canonical(assembled.current)), **common)
            for item in assembled.reads.solution_items
        ))

    inline = owner.freeze(purpose="diagnosis", read=read, render=lambda values: values[0],
                          prompt_version=diagnosis_prompt_version(assembled), cutoff=assembled.receipt)
    exported = None
    if manifest is not None:
        def export_read(connection):
            fragments = [Fragment(
                id=path, text=(manifest.root / path).read_text(encoding="utf-8"),
                record=manifest.entries.records[path], source_kind="snapshot_entry", source_id=path,
                prior_read=True, grading_stamps=stamps,
                names=tuple((topic, "title", name) for topic, name in manifest.entries.entries[path].titles),
            ) for path in manifest.files]
            fragments.extend((
                Fragment(id="@unreported", text="", record=WriteRecord.incomplete(SNAPSHOT_UNREPORTED)),
                Fragment(id="@outside", text="", record=WriteRecord.incomplete(SNAPSHOT_OUTSIDE)),
            ))
            return tuple(fragments)

        exported = owner.freeze(purpose="diagnosis_export", read=export_read, render=lambda values: "",
                                prompt_version=diagnosis_prompt_version(assembled), cutoff=assembled.receipt)
    return inline, exported


def selection(manifest, opened, capture_id):
    how, paths = served_entries(manifest.entries, opened)
    selected = list(paths)
    if how in ("unreported", "outside"):
        selected.append(f"@{how}")
    return [{"capture_id": capture_id, "fragments": selected}] if selected else []


def validate(connection, capture_id, selections, *, owner_id, algorithm_version):
    for ref, purpose in [(capture_id, "diagnosis"), *(
        (entry["capture_id"], "diagnosis_export") for entry in selections or []
    )]:
        frozen = require(connection, ref)
        if (frozen.owner_kind, frozen.owner_id, frozen.algorithm_version, frozen.purpose) != (
            "diagnosis_job", owner_id, algorithm_version, purpose,
        ):
            raise CaptureIntegrityError("diagnosis capture owner or algorithm changed; live repair required")
    from learnloop.db.stores.input_captures import resolve_references

    resolve_references(connection, capture_id, canonical(selections or []))


def restore(owner, saved, payload):
    from learnloop.diagnosis.split.diagnoser import DiagnosisOutcome
    from learnloop.db.stores.input_captures import get

    with owner.repository.connection() as connection:
        refs = [saved.get("capture_id"), *(entry["capture_id"] for entry in saved.get("capture_selection") or [])]
        frozen = [get(connection, ref) if ref else None for ref in refs]
        for item in frozen:
            if item is not None and (item.owner_kind, item.owner_id) != ("diagnosis_job", owner.owner_id):
                raise CaptureIntegrityError("diagnosis capture belongs to another job; live repair required")
        reason = "capture_missing" if any(item is None for item in frozen) else (
            "stale_algorithm" if any(item.algorithm_version != owner.algorithm_version for item in frozen) else None)
        if reason:
            changes = {"captured_outcome": None, "capture_repairs": [*(payload.get("capture_repairs") or []), {
                "replaced_capture_id": saved.get("capture_id"), "reason": reason,
                "algorithm_version": owner.algorithm_version, "recorded_at": utc_now_iso(owner.clock),
            }]}
            if not owner.repository.checkpoint_post_attempt_job(owner.owner_id, epoch=int(owner.revision), changes=changes):
                owner.guard()
            payload.update(changes)
            return None
        validate(connection, saved["capture_id"], saved.get("capture_selection"), owner_id=owner.owner_id,
                 algorithm_version=owner.algorithm_version)
    values = dict(saved)
    values["record"] = WriteRecord.from_json(values["record"])
    return DiagnosisOutcome(**values)


def checkpoint(owner, result):
    from dataclasses import fields

    values = {field.name: getattr(result, field.name) for field in fields(result) if field.name != "reads"}
    values["record"] = result.record.as_json()
    if not owner.repository.checkpoint_post_attempt_job(owner.owner_id, epoch=int(owner.revision),
                                                       changes={"captured_outcome": values}):
        owner.guard()
