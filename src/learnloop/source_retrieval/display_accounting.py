"""Accounting for text and passages displayed by tutoring and source retrieval.

Callers retain their admission, event identity and transaction boundaries. These writers
preserve each surface's amounts and failure policy; they do not acknowledge delivery.
"""
from __future__ import annotations

from contextlib import closing
from typing import Any, Callable, Mapping, Sequence

from learnloop.clock import Clock
from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop.source_retrieval.corpus import item_exclusions
from learnloop.source_retrieval.policy import CallerContext
from learnloop.vault.models import LoadedVault, PracticeItem


def record_comparison(vault: LoadedVault, repository: Repository, caller: CallerContext,
                              result: Any, *, clock: Clock | None) -> None:
    """A ``post_attempt`` comparison that returns the item's own passage is a full reveal of it,
    whichever way it returned: a fresh comparison, a reused stored one, one book only
    (``too_few_sources``), or a route skipped or down with the passages listed. Read from the final
    passage list, at the one exit every return passes, so a branch added later cannot skip it; each
    call that returns the passage is a presentation, as Find Sources counts its own."""

    if result.policy != "post_attempt" or not caller.item_id or not result.sources:
        return
    item = vault.practice_items.get(caller.item_id)
    if item is None:
        return
    shown = {(str(entry.get("extraction_id")), str(span))
             for entry in result.sources
             for span in [entry.get("span_id"), *(entry.get("span_ids") or [])] if span}
    if not shown & set(item_exclusions(repository, item).spans):
        return
    from learnloop.attempts.reveal_ledger import record_reveal

    result.manifest["reveal_id"] = record_reveal(
        repository, practice_item_id=item.id, learning_object_id=item.learning_object_id,
        source_kind="source_review", amount=1.0, basis="compare_sources:post_attempt", clock=clock)


def record_retrieval(repository: Repository, item: PracticeItem, hits: Sequence[Mapping[str, Any]], *,
                     leaks_expected: Callable[[str, Any], bool], clock: Clock | None) -> str | None:
    """A ``post_attempt`` display of the item's own passages or solutions is a
    reveal: the family is treated as revealed afterwards (§5.1, §5.4 rule 2)."""

    from learnloop.attempts.reveal_ledger import record_reveal

    own = item_exclusions(repository, item).spans
    shown = [hit for hit in hits if (hit["extraction_id"], hit["span_id"]) in own
             or str(hit.get("block_type") or "").lower() == "solution" or hit.get("role") == "solution"]
    if not shown and not any(leaks_expected(str(hit["text"]), item.expected_answer) for hit in hits):
        return None
    return record_reveal(repository, practice_item_id=item.id, learning_object_id=item.learning_object_id,
                         source_kind="source_review", amount=1.0, basis="find_sources:post_attempt", clock=clock)


def record_shown_spans(repository: Repository, keys: Sequence[str], *, context: str, entity_type: str,
                       entity_id: str, source_versions: Mapping[str, Any] | None = None,
                       clock: Clock | None = None, exposure_fields: Mapping[str, Any] | None = None) -> list[str]:
    """One ``source_exposure_events`` row per span whose text became visible.

    Written whatever ``source_service.interventions`` says: the exposure rule
    (§5.4 rule 3), the coldness receipts and the Reader's progress read these
    rows, so a passage shown on any surface stops being "unseen".
    """

    parsed = []
    for key in keys:
        extraction_id, _, span_id = str(key).partition(":")
        if extraction_id and span_id:
            parsed.append((extraction_id, span_id))
    if not parsed:
        return []
    from learnloop.db.stores.source_block_fts import blocks_by_key
    from learnloop.ingest.locators import format_block_span

    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        blocks = blocks_by_key(connection, parsed)
    versions = dict(source_versions or {})
    ids = []
    for extraction_id, span_id in dict.fromkeys(parsed):
        block = blocks.get((extraction_id, span_id))
        revision_id = versions.get(extraction_id)
        if revision_id is None:
            revision_id = (repository.get_extraction_run(extraction_id) or {}).get("revision_id")
        revision = repository.get_source_revision(str(revision_id or "")) or {}
        ids.append(repository.insert_source_exposure_event({
            "context": context, "extraction_id": extraction_id, "span_id": span_id,
            "revision_id": revision_id, "source_id": revision.get("source_id"),
            "entity_type": entity_type, "entity_id": entity_id,
            "page": getattr(block, "page", None), "locator": format_block_span(extraction_id, span_id),
            "section_path": list(getattr(block, "section_path", None) or []),
            **dict(exposure_fields or {}),
        }, clock=clock))
    return ids


def record_tutor_display(repository: Any, item: Any, *, leak_overlap: float, episode: str | None,
                         context: str, event_id: str, attempt_id: str | None, bound_item: Any,
                         citations: Sequence[Mapping[str, Any]], reader_view: Any,
                         source_span_provider: Any, measure_citations: Callable[..., float],
                         measure_span: Callable[[str, Any], float], clock: Clock | None) -> None:
    """Record the answer and the displayed chips/excerpt with their existing separate amounts."""
    from learnloop.attempts.reveal_ledger import record_reveal

    if item is not None:
        record_reveal(
            repository,
            practice_item_id=item.id,
            learning_object_id=item.learning_object_id,
            remediation_episode_id=episode,
            source_kind="tutor_answer",
            amount=leak_overlap,
            basis=f"tutor_qa:{context}",
            question_event_id=event_id,
            attempt_id=attempt_id,
            clock=clock,
        )
        if bound_item is not None and (citations or (reader_view or {}).get("excerpt")):
            # Measure only the chip and verified excerpt; the full passage is a separate display.
            span_overlap = max(
                measure_citations(citations, item.expected_answer),
                measure_span(str(((reader_view or {}).get("excerpt") or {}).get("quote") or ""),
                                    item.expected_answer),
            )
            record_reveal(
                repository,
                practice_item_id=item.id,
                learning_object_id=item.learning_object_id,
                remediation_episode_id=episode,
                source_kind="source_review",
                amount=span_overlap,
                basis="tutor_qa:reader:workbench_cited_source_span",
                question_event_id=event_id,
                attempt_id=attempt_id,
                clock=clock,
            )
        if citations and bound_item is None and source_span_provider is not None:
            # Bound Reader citations were counted above. With retrieval disabled, keep its predecessor's debit.
            span_overlap = measure_citations(citations, item.expected_answer)
            record_reveal(
                repository,
                practice_item_id=item.id,
                learning_object_id=item.learning_object_id,
                remediation_episode_id=episode,
                source_kind="source_review",
                amount=span_overlap,
                basis=f"tutor_qa:{context}:cited_source_span",
                question_event_id=event_id,
                attempt_id=attempt_id,
                clock=clock,
            )


def record_lesson_display(repository: Any, items: Sequence[Any], message: str, passages: Sequence[str], *,
                          basis: str, measure_answer: Callable[[str, Any], float],
                          measure_span: Callable[[str, Any], float], clock: Clock | None,
                          attempt_id: str | None = None) -> set[str]:
    """Strict writes stay inside the accepted lesson turn's transaction; a failure rolls it back. ``attempt_id``
    links each row to the attempt the displayed text belongs to (a served question's own attempt), so that attempt's
    own reads leave them out, as they leave out its own feedback."""
    from learnloop.attempts.reveal_ledger import record_reveal_strict as record_reveal

    exposed_items: set[str] = set()
    # Linked only when given: every other display's writes keep their arguments as they were.
    linked = {"attempt_id": attempt_id} if attempt_id is not None else {}
    with repository.atomic():
        for item in items:
            amount = measure_answer(message, item.expected_answer)
            record_reveal(repository, practice_item_id=item.id, source_kind="tutor_answer", amount=amount,
                          learning_object_id=item.learning_object_id, basis=basis, clock=clock, **linked)
            exposed = max(measure_span(text, item.expected_answer) for text in passages) if passages else 0.0
            if passages:
                record_reveal(repository, practice_item_id=item.id, source_kind="source_review", amount=exposed,
                              learning_object_id=item.learning_object_id, basis=basis, clock=clock, **linked)
            if amount > 0 or exposed > 0:
                exposed_items.add(item.id)
    return exposed_items

