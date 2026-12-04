"""Shared provenance values, decoding and replay write guard; independent of either store."""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

Ref = tuple[str, str]


def _contracts(values: Iterable[Any]) -> tuple[str | None, ...]:
    found = {None if value in (None, "") else str(value) for value in values}
    return tuple(sorted(found, key=lambda value: (value is not None, value or "")))


def _source_key(ref: Mapping[str, Any]) -> str:
    return json.dumps(ref, sort_keys=True, ensure_ascii=False, default=str)


def source_ref(ref: Any) -> dict[str, Any] | None:
    """A source ref as a record keeps it: where its text lies (extraction,
    spans, locator, revision, source), from a mapping or a vault model."""

    def get(name: str) -> Any:
        return ref.get(name) if isinstance(ref, Mapping) else getattr(ref, name, None)

    value: dict[str, Any] = {}
    for name in ("ref_type", "ref_id", "source_id", "revision_id", "extraction_id", "locator"):
        found = get(name)
        if found not in (None, ""):
            value[name] = str(found)
    spans = get("span_ids")
    if spans:
        value["span_ids"] = sorted({str(span) for span in spans if span})
    span = get("span_id")
    if span:
        value["span_ids"] = sorted({*value.get("span_ids", []), str(span)})
    if value.get("ref_type") == "canonical_source" and "source_id" not in value and value.get("ref_id"):
        # A canonical-source ref names its source by ``ref_id``.
        value["source_id"] = value["ref_id"]
    return value or None


@dataclass(frozen=True)
class Inputs:
    """What a writer read (see the module doc). Every field is closed under
    :meth:`union`; ``answers`` and ``questions`` keep every contract any
    writer read them under."""

    answers: Mapping[str, tuple[str | None, ...]] = field(default_factory=dict)
    items: frozenset[str] = frozenset()
    solution_items: frozenset[str] = frozenset()
    topics: frozenset[str] = frozenset()
    sources: tuple[Mapping[str, Any], ...] = ()
    questions: Mapping[str, tuple[str | None, ...]] = field(default_factory=dict)

    @classmethod
    def of(
        cls,
        *,
        answers: Mapping[str, Any] | Iterable[tuple[str, Any]] = (),
        items: Iterable[Any] = (),
        solution_items: Iterable[Any] = (),
        topics: Iterable[Any] = (),
        sources: Iterable[Any] = (),
        questions: Mapping[str, Any] | Iterable[tuple[str, Any]] = (),
    ) -> Inputs:
        def pairs(value: Any) -> dict[str, tuple[str | None, ...]]:
            found: dict[str, set[Any]] = {}
            for key, contract in (value.items() if isinstance(value, Mapping) else value):
                if not key:
                    continue
                contracts = contract if isinstance(contract, (tuple, list, set, frozenset)) else (contract,)
                found.setdefault(str(key), set()).update(contracts)
            return {key: _contracts(contracts) for key, contracts in found.items()}

        refs: dict[str, dict[str, Any]] = {}
        for ref in sources:
            value = source_ref(ref)
            if value:
                refs[_source_key(value)] = value
        return cls(
            answers=pairs(answers),
            items=frozenset(str(value) for value in items if value),
            solution_items=frozenset(str(value) for value in solution_items if value),
            topics=frozenset(str(value) for value in topics if value),
            sources=tuple(refs[key] for key in sorted(refs)),
            questions=pairs(questions),
        )

    def union(self, other: Inputs) -> Inputs:
        answers = {key: set(value) for key, value in self.answers.items()}
        for key, value in other.answers.items():
            answers.setdefault(key, set()).update(value)
        questions = {key: set(value) for key, value in self.questions.items()}
        for key, value in other.questions.items():
            questions.setdefault(key, set()).update(value)
        refs = {_source_key(ref): dict(ref) for ref in (*self.sources, *other.sources)}
        return Inputs(
            answers={key: _contracts(value) for key, value in answers.items()},
            items=self.items | other.items,
            solution_items=self.solution_items | other.solution_items,
            topics=self.topics | other.topics,
            sources=tuple(refs[key] for key in sorted(refs)),
            questions={key: _contracts(value) for key, value in questions.items()},
        )

    @property
    def empty(self) -> bool:
        return not (self.answers or self.items or self.solution_items or self.topics or self.sources
                    or self.questions)

    def as_json(self) -> dict[str, Any]:
        return {
            "answers": {key: list(self.answers[key]) for key in sorted(self.answers)},
            "items": sorted(self.items),
            "solution_items": sorted(self.solution_items),
            "topics": sorted(self.topics),
            "sources": [dict(ref) for ref in self.sources],
            "questions": {key: list(self.questions[key]) for key in sorted(self.questions)},
        }

    @classmethod
    def from_json(cls, value: Any) -> Inputs:
        value = value if isinstance(value, Mapping) else {}
        return cls.of(
            answers={str(key): tuple(contracts or (None,)) for key, contracts in
                     (value.get("answers") or {}).items()},
            items=value.get("items") or (),
            solution_items=value.get("solution_items") or (),
            topics=value.get("topics") or (),
            sources=value.get("sources") or (),
            questions={str(key): tuple(contracts or (None,)) for key, contracts in
                       (value.get("questions") or {}).items()},
        )


@dataclass(frozen=True)
class WriteRecord:
    """A writer's closed record: its inputs, whether it could account for
    everything it read (``complete``; ``missing`` names what it could not),
    and the derived texts whose records were folded in (``derived_from``)."""

    inputs: Inputs = field(default_factory=Inputs)
    complete: bool = True
    missing: tuple[str, ...] = ()
    derived_from: tuple[Ref, ...] = ()

    @classmethod
    def incomplete(cls, reason: str, *, inputs: Inputs | None = None) -> WriteRecord:
        return cls(inputs=inputs or Inputs(), complete=False, missing=(str(reason),))

    def join(self, *others: WriteRecord) -> WriteRecord:
        inputs, complete = self.inputs, self.complete
        missing = list(self.missing)
        derived = list(self.derived_from)
        for other in others:
            inputs = inputs.union(other.inputs)
            complete = complete and other.complete
            missing += [reason for reason in other.missing if reason not in missing]
            derived += [ref for ref in other.derived_from if ref not in derived]
        return WriteRecord(inputs=inputs, complete=complete, missing=tuple(missing), derived_from=tuple(derived))

    def with_inputs(self, inputs: Inputs) -> WriteRecord:
        return WriteRecord(self.inputs.union(inputs), self.complete, self.missing, self.derived_from)

    def as_json(self) -> dict[str, Any]:
        """A JSON form (a job's progress keeps a record across retries)."""

        return {"inputs": self.inputs.as_json(), "complete": bool(self.complete), "missing": list(self.missing),
                "derived_from": [list(ref) for ref in self.derived_from]}

    @classmethod
    def from_json(cls, value: Any) -> WriteRecord:
        if not isinstance(value, Mapping):
            return cls.incomplete("the recorded inputs were lost")
        try:
            return cls(
                inputs=Inputs.from_json(value.get("inputs")),
                complete=bool(value.get("complete")),
                missing=tuple(str(reason) for reason in value.get("missing") or ()),
                derived_from=tuple((str(ref[0]), str(ref[1])) for ref in value.get("derived_from") or ()
                                   if isinstance(ref, (list, tuple)) and len(ref) == 2),
            )
        except (TypeError, ValueError, AttributeError):
            return cls.incomplete("the recorded inputs could not be read")

    def as_row(self) -> dict[str, Any]:
        return {
            "complete": 1 if self.complete else 0,
            "incomplete_reasons_json": json.dumps(list(self.missing), ensure_ascii=False),
            "inputs_json": json.dumps(self.inputs.as_json(), sort_keys=True, ensure_ascii=False),
            "derived_from_json": json.dumps([list(ref) for ref in self.derived_from], ensure_ascii=False),
        }


@dataclass(frozen=True)
class StoredRecord:
    """A text's provenance as stored: the union of every row written for it,
    and the hash of the text the LATEST row covers."""

    record: WriteRecord
    text_sha256: str | None
    rows: int
    writers: tuple[str, ...] = ()


class CaptureIntegrityError(RuntimeError):
    """Recorded evidence is missing or inconsistent; only a live repair may replace it."""


class ProvenanceWriteInReplay(CaptureIntegrityError):
    """A rebuild at the capture tag reached a write of input provenance: replay reproduces what live recorded and
    never records a model input itself, so the missing record needs a live repair, not a backfill."""


_NO_PROVENANCE_WRITES: ContextVar[bool] = ContextVar("no_provenance_writes", default=False)


@contextmanager
def no_provenance_writes(active: bool = True) -> Iterator[None]:
    """Refuse every text-write record and input capture while this is open (an ordinary rebuild at the capture
    tag). ``active`` False opens nothing, for a caller below the tag."""

    token = _NO_PROVENANCE_WRITES.set(bool(active) or _NO_PROVENANCE_WRITES.get())
    try:
        yield
    finally:
        _NO_PROVENANCE_WRITES.reset(token)


def refuse_provenance_write_in_replay(what: str) -> None:
    if _NO_PROVENANCE_WRITES.get():
        raise ProvenanceWriteInReplay(f"a rebuild cannot record {what}; live repair required")


@dataclass(frozen=True)
class CapturedWriteRecord(WriteRecord):
    """A live producer's reference and ownership check, consumed at insertion."""
    capture_id: str | None = None
    guard: Any = None
    capture_selection: list[dict[str, Any]] | None = None


def _decode(row: Mapping[str, Any]) -> WriteRecord:
    try:
        inputs = Inputs.from_json(json.loads(row["inputs_json"] or "{}"))
        missing = tuple(str(value) for value in json.loads(row["incomplete_reasons_json"] or "[]"))
        derived = tuple((str(ref[0]), str(ref[1])) for ref in json.loads(row["derived_from_json"] or "[]")
                        if isinstance(ref, (list, tuple)) and len(ref) == 2)
    except (TypeError, ValueError, KeyError, IndexError, AttributeError):
        return WriteRecord.incomplete("the record could not be read")
    return WriteRecord(inputs=inputs, complete=bool(row["complete"]), missing=missing, derived_from=derived)


