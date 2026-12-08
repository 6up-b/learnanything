"""An append's new coverage applies by itself (owner, KX4, 2026-12-07; refactor bug K2-6).

An append's newly created concepts, facets, learning objects and their questions apply when they pass the gates and
everything they depend on applies with them; restructures, merges into registered facets, notation mappings, conflicts
and anything depending on what waits stay for a look (``source_append.new_coverage_plan``). The run's
``ingest_auto_apply`` record names why each item waits, the book card counts only what waits, the book's one-tap Undo
takes the applied coverage back out, and a later chapter's append reconciles against an earlier chapter's applied
concept instead of minting it again. Every model call is a house fake.
"""

from __future__ import annotations

import pytest

from learnloop import provenance
from learnloop.content.pipeline.add_source import (
    AddSourceOptions,
    add_source,
    advance_reading_build,
    outline_chapters,
    source_status_line,
    undo_source_questions,
)
from learnloop.content.sources.source_outline import build_source_outline, resolve_extraction_id
from learnloop.content.synthesis.ai_contracts import (
    AppendConflict,
    AppendNotationMapping,
    AppendReconciliation,
    AppendRestructure,
    SynthBlueprint,
    SynthConcept,
    SynthCriterion,
    SynthCriterionTarget,
    SynthFacet,
    SynthLearningObject,
    SynthPracticeItem,
    SynthRecipe,
    SynthRecipeComponent,
    SynthSpanRef,
)
from learnloop.content.synthesis.source_append import append_source
from learnloop.content.synthesis.source_set_synthesis import INGEST_AUTO_APPLY
from learnloop.vault.loader import load_vault

from tests.source_append_helpers import FakeAppendClient, _bootstrap_and_add, _default_append, _first_new_span
from tests.source_set_synthesis_helpers import _CLOCK
from tests.ux_phase1_auto_build_helpers import _jobs
from tests.ux_phase1_support import CLOCK, FakeBookSynthesisClient, fake_services, fresh_library, grant_consent, write_book

UPFRONT = {"practice_items": "upfront"}


def _prov(context, relation="primary"):
    ext, unit, span = _first_new_span(context)
    return [SynthSpanRef(extraction_id=ext, unit_id=unit, span_id=span, relation=relation)]


def _item(client, lo_client, facet_client, prompt, *, lo_id="", prov=()):
    return SynthPracticeItem(
        client_item_id=client, id=client, learning_object_client_id=lo_client, learning_object_id=lo_id,
        practice_mode="retrieval", prompt=prompt, expected_answer="The sum of its diagonal entries.",
        evidence_facet_client_ids=[facet_client] if facet_client else [],
        criteria=[SynthCriterion(
            id=f"{client}_states", points=1.0, description="States what the trace is.", correlation_group=client,
            targets=[SynthCriterionTarget(facet_client_id=facet_client, capability="schema_interpretation",
                                          role="primary")] if facet_client else [],
        )],
        provenance=list(prov),
    )


def _trace_coverage(context, *, concept_title="Matrix trace", concept_id="concept_matrix_trace"):
    """A new concept, a facet on it, a learning object with a question recipe, and one question."""

    prov = _prov(context)
    return dict(
        concepts=[SynthConcept(client_item_id="c_trace", id=concept_id, title=concept_title)],
        facets=[SynthFacet(
            client_item_id="f_trace", id="facet_trace_definition", concept_client_id="c_trace", kind="definition",
            claim="The trace of a square matrix is the sum of the entries on its main diagonal.",
            preconditions=["the matrix is square"], error_signatures=["adds every entry instead of the diagonal"],
            instructional_repairs=["point at the main diagonal before adding"], provenance=prov,
        )],
        learning_objects=[SynthLearningObject(
            client_item_id="lo_trace", id="lo_compute_trace", concept_client_id="c_trace",
            title="Compute the trace of a matrix", summary="Add the main-diagonal entries of a square matrix.",
            provenance=prov,
        )],
        blueprints=[SynthBlueprint(
            client_item_id="bp_trace", id="bp_compute_trace", learning_object_client_id="lo_trace",
            recipes=[SynthRecipe(id="recipe_trace", all_of=[
                SynthRecipeComponent(facet_client_id="f_trace", capability="schema_interpretation")])],
        )],
        practice_items=[_item("pi_trace", "lo_trace", "f_trace", "State the definition of the trace of a matrix.",
                              prov=prov)],
    )


def _append(root, repo, builder, **kwargs):
    return append_source(root, "set_la", client=FakeAppendClient(builder=builder), new_revision_ids=["rev_alt"],
                         repository=repo, clock=_CLOCK, brief=UPFRONT, **kwargs)


def _by_client(repo, proposal_id):
    return {item["client_item_id"]: item for item in repo.proposal_items(proposal_id)}


#: Where learner evidence lives (raw ledgers and what is derived from them), compared before and after an append.
_EVIDENCE_TABLES = ("practice_attempts", "grading_evidence", "learning_object_mastery", "facet_capability_evidence",
                    "facet_recall_state")


def _evidence(repo):
    with repo.connection() as connection:
        return {table: {tuple(row) for row in connection.execute(f"SELECT * FROM {table}")} for table in _EVIDENCE_TABLES}


def _record(repo, proposal_id):
    with repo.connection() as connection:
        (record, *_older) = provenance.read_naming(connection, proposal_id, kind=INGEST_AUTO_APPLY)
    return record


# -- the rule, on the real append path ---------------------------------------------------------------------------


def test_an_appends_new_coverage_applies_with_its_routine_link(tmp_path):
    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")

    def builder(context, _n):
        return _default_append(context).model_copy(update=_trace_coverage(context))

    result = _append(root, repo, builder)

    items = _by_client(repo, result.proposal_id)
    created = ["c_trace", "f_trace", "lo_trace", "bp_trace", "pi_trace"]
    assert {client: items[client]["decision"] for client in [*created, "plink_alt"]} == dict.fromkeys(
        [*created, "plink_alt"], "accepted")
    assert result.review_item_ids == []
    assert set(result.auto_applied_item_ids) == {items[client]["id"] for client in [*created, "plink_alt"]}
    vault = load_vault(root)
    assert "concept_matrix_trace" in vault.concepts
    assert "facet_trace_definition" in vault.evidence_facets
    assert vault.learning_objects["lo_compute_trace"].status == "active"
    assert vault.practice_items["pi_trace"].learning_object_id == "lo_compute_trace"

    record = _record(repo, result.proposal_id)
    assert (record.status, record.rule) == ("chosen", "applied")
    assert record.facts == {"mode": "append", "applied_count": 6, "waiting_count": 0}
    assert record.alternatives == ()


def test_restructures_merges_notation_conflicts_and_their_dependents_wait(tmp_path):
    from learnloop.db.repositories import MasteryState

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")
    before = load_vault(root)
    # The registered learning object carries evidence (written by hand: this test never rebuilds).
    repo.upsert_mastery_state(MasteryState(
        learning_object_id="lo_diagonalize_symmetric", logit_mean=0.4, logit_variance=0.8, evidence_count=3,
        last_evidence_at="2026-07-13T12:00:00Z", algorithm_version=before.config.algorithms.algorithm_version,
        updated_at="2026-07-13T12:00:00Z",
    ))
    evidence_before = _evidence(repo)
    assert evidence_before["learning_object_mastery"]
    registered_lo = before.learning_objects["lo_diagonalize_symmetric"].model_dump(mode="json")
    registered_concept = before.concepts["concept_symmetric_matrix"].model_dump(mode="json")

    def builder(context, _n):
        prov = _prov(context)
        ref = prov[0]
        coverage = _trace_coverage(context)
        coverage["concepts"] += [
            # A create carrying a registered concept's id never takes it over.
            SynthConcept(client_item_id="c_taken", id="concept_symmetric_matrix", title="Symmetric matrix"),
            # A concept a source conflict names, and a learning object and question built on it.
            SynthConcept(client_item_id="c_disputed", id="concept_skew_matrix", title="Skew-symmetric matrix"),
        ]
        coverage["facets"] += [
            # A candidate carrying a registered facet's id rewords that facet.
            SynthFacet(
                client_item_id="f_reword", id="facet_symmetry_definition", concept_id="concept_symmetric_matrix",
                kind="definition", claim="A real square matrix A is symmetric exactly when it equals its transpose.",
                preconditions=["the matrix is real and square"], provenance=prov,
            ),
        ]
        coverage["learning_objects"] += [SynthLearningObject(
            client_item_id="lo_skew", id="lo_recognize_skew", concept_client_id="c_disputed",
            title="Recognize a skew-symmetric matrix", summary="Check A^T = -A.", provenance=prov,
        )]
        coverage["practice_items"] += [
            _item("pi_skew", "lo_skew", "f_trace", "State when a matrix is skew-symmetric.", prov=prov),
            # A question for a learning object this append does not create.
            _item("pi_existing_lo", "", "", "State the definition of a symmetric matrix.",
                  lo_id="lo_diagonalize_symmetric", prov=prov),
            # A selected-response question with no options: the instrument gate holds it.
            _item("pi_held", "lo_trace", "f_trace", "Which of the following statements defines the trace?",
                  prov=prov),
        ]
        return _default_append(context).model_copy(update={
            **coverage,
            "restructures": [AppendRestructure(
                client_item_id="restructure_lo", target_entity_type="learning_object",
                target_entity_id="lo_diagonalize_symmetric", operation="update",
                payload={"title": "Diagonalize a real symmetric matrix"},
            )],
            "notation_mappings": [AppendNotationMapping(
                client_item_id="notation", target_entity_type="facet", target_entity_id="facet_symmetry_definition",
                canonical_notation="A^T", alternate_notation="A'", context="transpose", span=ref,
            )],
            "conflicts": [AppendConflict(
                client_item_id="conflict_skew", entity_type="concept", entity_id="concept_skew_matrix",
                statement="the sources disagree on whether a skew-symmetric matrix may have a nonzero diagonal",
                left=SynthSpanRef(extraction_id="ext_text", unit_id="chapter_symmetry", span_id="s1"), right=ref,
            )],
        })

    result = _append(root, repo, builder)

    items = _by_client(repo, result.proposal_id)
    decisions = {client: item["decision"] for client, item in items.items()}
    applied = {"c_trace", "f_trace", "lo_trace", "bp_trace", "pi_trace", "plink_alt"}
    assert {client for client, decision in decisions.items() if decision == "accepted"} == applied
    reasons = {alt["ref"]: alt["lost_by"] for alt in _record(repo, result.proposal_id).alternatives}
    waiting = {client: reasons[item["id"]] for client, item in items.items() if client not in applied}
    assert waiting == {
        "restructure_lo": "changes_existing:learning_object",
        "f_reword": "changes_existing:facet",
        "c_taken": "collides_with_existing",
        "c_disputed": "conflicts_with_existing",
        "lo_skew": "depends_on_waiting",
        "pi_skew": "depends_on_waiting",
        "pi_existing_lo": "review_only:practice_item",
        "pi_held": "invalid",
        "notation": "review_only:notation_mapping",
        "conflict_skew": "review_only:source_conflict",
    }
    assert sorted(result.review_item_ids) == sorted(items[client]["id"] for client in waiting)
    record = _record(repo, result.proposal_id)
    assert record.facts == {"mode": "append", "applied_count": len(applied), "waiting_count": len(waiting)}

    # Nothing the learner already had changed identity or content.
    after = load_vault(root)
    assert after.learning_objects["lo_diagonalize_symmetric"].model_dump(mode="json") == registered_lo
    assert after.concepts["concept_symmetric_matrix"].model_dump(mode="json") == registered_concept
    assert after.evidence_facets["facet_symmetry_definition"] == before.evidence_facets["facet_symmetry_definition"]
    assert "lo_recognize_skew" not in after.learning_objects and "pi_existing_lo" not in after.practice_items
    # No evidence the learner had moved, changed or went away; anything new is about the new coverage only.
    evidence_after = _evidence(repo)
    for table in _EVIDENCE_TABLES:
        assert evidence_before[table] <= evidence_after[table], table
    assert evidence_after["practice_attempts"] == evidence_before["practice_attempts"]
    assert evidence_after["grading_evidence"] == evidence_before["grading_evidence"]


def test_a_learner_tap_after_the_append_still_applies_what_waits(tmp_path):
    """What waits is an ordinary review item: accepting the conflict-named concept lets its dependants apply."""

    from learnloop.content.proposals.patches import apply_accepted_items

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")

    def builder(context, _n):
        prov = _prov(context)
        return AppendReconciliation(
            summary="a disputed concept",
            concepts=[SynthConcept(client_item_id="c_disputed", id="concept_skew_matrix", title="Skew-symmetric")],
            learning_objects=[SynthLearningObject(
                client_item_id="lo_skew", id="lo_recognize_skew", concept_client_id="c_disputed",
                title="Recognize a skew-symmetric matrix", summary="Check A^T = -A.", provenance=prov)],
            conflicts=[AppendConflict(
                client_item_id="conflict_skew", entity_type="concept", entity_id="concept_skew_matrix",
                statement="the sources disagree", right=prov[0],
                left=SynthSpanRef(extraction_id="ext_text", unit_id="chapter_symmetry", span_id="s1"))],
        )

    result = _append(root, repo, builder)
    items = _by_client(repo, result.proposal_id)
    assert result.auto_applied_item_ids == []
    assert {client: item["decision"] for client, item in items.items()} == dict.fromkeys(items, "pending")
    record = _record(repo, result.proposal_id)
    assert (record.status, record.rule) == ("deferred", "nothing_routine")

    apply_accepted_items(root, result.proposal_id, item_ids=[items["c_disputed"]["id"], items["lo_skew"]["id"]],
                         clock=_CLOCK)
    assert load_vault(root).learning_objects["lo_recognize_skew"].status == "active"


def test_with_apply_off_new_coverage_waits_with_the_lanes_reason(tmp_path):
    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")

    def builder(context, _n):
        return AppendReconciliation(summary="coverage only", **_trace_coverage(context))

    result = _append(root, repo, builder, auto_apply=False)
    items = _by_client(repo, result.proposal_id)
    assert all(item["decision"] == "pending" for item in items.values())
    record = _record(repo, result.proposal_id)
    assert (record.status, record.rule) == ("deferred", "apply_not_requested")
    assert {alt["lost_by"] for alt in record.alternatives} == {"apply_not_requested"}


# -- the automatic build: the card, Undo, and the next chapter (K2-6) -------------------------------------------


def _coverage_services(sent=None):
    """The house services, with an append that answers new coverage on the concept every fake chapter mentions
    ("eigenvector"): it declares the concept unless the map it was shown already holds it, as a model reconciling
    against its neighbourhood does, and adds one notation mapping, which waits. An automatic build writes its
    questions as the learner reads (``practice_items = "as_you_read"``), so its append proposes none."""

    def builder(context, _n):
        if sent is not None:
            sent.append(context)
        prov = _prov(context)
        unit = prov[0].unit_id
        known = {concept["id"] for concept in context.neighborhood.get("concepts") or []}
        concepts = [] if "concept_eigenvector" in known else [
            SynthConcept(client_item_id="c_eig", id="concept_eigenvector", title="Eigenvector")]
        concept = {"concept_id": "concept_eigenvector"} if "concept_eigenvector" in known else {
            "concept_client_id": "c_eig"}
        facet_id = f"facet_eigen_{unit}"
        return AppendReconciliation(
            summary="new coverage",
            concepts=concepts,
            facets=[SynthFacet(
                client_item_id="f_new", id=facet_id, kind="definition", **concept,
                claim=f"An eigenvector of A is a nonzero vector v with Av parallel to v ({unit}).",
                preconditions=["A is square"], provenance=prov)],
            learning_objects=[SynthLearningObject(
                client_item_id="lo_new", id=f"lo_eigen_{unit}", title=f"Find eigenvectors ({unit})",
                summary="Solve (A - lambda I)v = 0.", provenance=prov, **concept)],
            notation_mappings=[AppendNotationMapping(
                client_item_id="notation", target_entity_type="facet", target_entity_id=facet_id,
                canonical_notation="v", alternate_notation="x", context="eigenvector", span=prov[0])],
        )

    def synthesis(ctx):
        client = FakeBookSynthesisClient()
        client.append.builder = builder
        return client

    return fake_services(synthesis_client_factory=synthesis)


def _book(tmp_path, services):
    root = fresh_library(tmp_path)
    grant_consent(root)
    repo, jobs = _jobs(root, services)
    item = add_source(load_vault(root), jobs, str(write_book(tmp_path)), AddSourceOptions(), clock=CLOCK)
    extraction_id = resolve_extraction_id(repo, item["source_id"])
    by_label = {chapter.label: chapter.unit_id
                for chapter in outline_chapters(build_source_outline(repo, extraction_id))}
    return root, repo, jobs, item["source_id"], extraction_id, by_label


def _append_proposals(repo):
    """The proposals of the book's appends (a planned build's job runs the append once a map exists)."""

    return [job["result"]["proposal_id"] for job in repo.ingest_jobs_by_types(("bootstrap_synthesis", "append_synthesis"))
            if job["status"] == "completed" and "change_kind" in (job.get("result") or {})]


def test_the_card_counts_only_what_waits_after_new_coverage_applies(tmp_path):
    root, repo, jobs, source_id, extraction_id, by_label = _book(tmp_path, _coverage_services())

    advance_reading_build(jobs, extraction_id, by_label["2 Conditional probability"])

    (proposal_id,) = _append_proposals(repo)
    decisions = {item["client_item_id"]: item["decision"] for item in repo.proposal_items(proposal_id)}
    assert decisions == {"c_eig": "accepted", "f_new": "accepted", "lo_new": "accepted", "notation": "pending"}
    line = source_status_line(repo, load_vault(root), source_id)
    assert line["text"] == "1 change need a look"
    assert line["action"] == {"kind": "open_changes", "label": "Review"}


def test_a_later_chapter_reconciles_against_an_earlier_chapters_applied_concept(tmp_path):
    sent = []
    root, repo, jobs, source_id, extraction_id, by_label = _book(tmp_path, _coverage_services(sent))

    advance_reading_build(jobs, extraction_id, by_label["2 Conditional probability"])  # builds Ch. 3
    advance_reading_build(jobs, extraction_id, by_label["3 Random variables"])  # builds Ch. 4

    assert len(sent) == 2
    assert "concept_eigenvector" not in {concept["id"] for concept in sent[0].neighborhood.get("concepts") or []}
    # Ch. 3's concept applied, so Ch. 4's append was shown it and built on it instead of minting it again.
    assert "concept_eigenvector" in {concept["id"] for concept in sent[1].neighborhood.get("concepts") or []}
    assert len(_append_proposals(repo)) == 2
    concept_creates = [item for proposal in _append_proposals(repo) for item in repo.proposal_items(proposal)
                       if item["item_type"] == "concept"]
    assert [item["payload"]["id"] for item in concept_creates] == ["concept_eigenvector"]
    vault = load_vault(root)
    eigen = [concept_id for concept_id, concept in vault.concepts.items() if concept.title == "Eigenvector"]
    assert eigen == ["concept_eigenvector"]
    chapter_los = [lo for lo in vault.learning_objects.values() if lo.id.startswith("lo_eigen_")]
    assert len(chapter_los) == 2 and {lo.concept for lo in chapter_los} == {"concept_eigenvector"}


def test_undo_treats_an_appends_auto_applied_coverage_as_it_treats_a_first_builds(tmp_path):
    """Undo of an append behaves exactly as Undo of a first build does for the same kinds: an auto-applied topic goes
    dormant (every one the append applied), a link between ideas is removed, and ideas, skills and question recipes
    stay registered; what waited still waits; nothing outside the book's builds changes."""

    from learnloop.vault.writer import upsert_concept, upsert_learning_object

    root, repo, jobs, source_id, extraction_id, by_label = _book(tmp_path, _coverage_services())
    subject = next(iter(load_vault(root).subjects))
    upsert_concept(root, "concept_elsewhere", {"title": "Elsewhere"}, clock=CLOCK)
    upsert_learning_object(root, {"id": "lo_elsewhere", "title": "Not from this book", "summary": "Elsewhere.",
                                  "knowledge_type": "concept", "concept": "concept_elsewhere",
                                  "subjects": [subject]}, clock=CLOCK)
    advance_reading_build(jobs, extraction_id, by_label["2 Conditional probability"])
    (append_proposal,) = _append_proposals(repo)
    bootstrap_proposal = next(
        job["result"]["proposal_id"] for job in repo.ingest_jobs_by_types(("bootstrap_synthesis",))
        if job["status"] == "completed" and "change_kind" not in (job.get("result") or {}))
    before = load_vault(root)
    elsewhere = (before.learning_objects["lo_elsewhere"].model_dump(mode="json"),
                 before.concepts["concept_elsewhere"].model_dump(mode="json"))
    evidence = _evidence(repo)

    assert undo_source_questions(jobs, source_id, clock=CLOCK) > 0

    after = load_vault(root)

    def outcome(proposal_id):
        """Per kind of auto-applied item: what Undo left of it (its decision, and its state in the vault)."""

        result = {}
        for item in repo.proposal_items(proposal_id):
            kind, entity_id = item["item_type"], (item.get("payload") or {}).get("id")
            if kind == "learning_object":
                state = after.learning_objects[entity_id].status
            elif kind == "concept":
                state = "registered" if entity_id in after.concepts else "gone"
            elif kind == "facet":
                state = "registered" if entity_id in after.evidence_facets else "gone"
            else:
                continue
            result.setdefault(kind, set()).add((item["decision"], state))
        return result

    first, appended = outcome(bootstrap_proposal), outcome(append_proposal)
    assert first == appended == {"learning_object": {("rejected", "dormant")},
                                 "concept": {("accepted", "registered")}, "facet": {("accepted", "registered")}}
    # Every topic the append applied went dormant; what waited still waits.
    appended_los = [lo for lo in after.learning_objects if lo.startswith("lo_eigen_")]
    assert appended_los and all(after.learning_objects[lo].status == "dormant" for lo in appended_los)
    items = {item["client_item_id"]: item["decision"] for item in repo.proposal_items(append_proposal)}
    assert items["notation"] == "pending"
    # Nothing outside the book's builds changed.
    assert (after.learning_objects["lo_elsewhere"].model_dump(mode="json"),
            after.concepts["concept_elsewhere"].model_dump(mode="json")) == elsewhere
    assert _evidence(repo) == evidence
    assert source_status_line(repo, after, source_id)["text"] == "Questions for this book were taken back out"


# -- under the vault lock: one snapshot, the gate again, the registry again (second review) -----------------


def test_a_learner_edit_made_while_the_append_waited_is_judged_as_compiled(tmp_path, monkeypatch):
    """Review 2, finding 3: the learner edits the waiting concept create to an existing id while the append waits
    for the lock; the edited row is what would be compiled, so it is what is judged: it waits, the existing concept
    untouched."""

    from learnloop.content.proposals import patches
    from learnloop.content.proposals.proposals import edit_proposal_item

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")
    before, evidence = _registered(root), _evidence(repo)
    real_lock = patches.vault_mutation_lock

    def edit_then_lock(vault_root, *, purpose):
        # The learner's edit lands just before the apply takes the lock.
        if purpose == "proposal_accept":
            with repo.connection() as connection:
                patch_id = connection.execute("SELECT proposed_patch_id FROM proposed_patch_items "
                                              "WHERE client_item_id = 'c_trace' AND decision = 'pending'").fetchone()[0]
            concept = next(item for item in repo.pending_proposal_items(patch_id) if item["client_item_id"] == "c_trace")
            edit_proposal_item(root, concept["proposed_patch_id"], concept["id"], {
                **concept["payload"], "id": "concept_symmetric_matrix", "title": "The learner's edit"})
        return real_lock(vault_root, purpose=purpose)

    monkeypatch.setattr(patches, "vault_mutation_lock", edit_then_lock)

    # The concept alone: nothing else in the proposal refuses the acceptance on its behalf.
    result = _append(root, repo, lambda context, _n: _default_append(context).model_copy(update={
        "concepts": [SynthConcept(client_item_id="c_trace", id="concept_matrix_trace", title="Matrix trace")]}))

    reasons = _reasons(repo, result.proposal_id)
    assert reasons == {"c_trace": "collides_with_existing", "plink_alt": "applied"}
    assert load_vault(root).concepts["concept_symmetric_matrix"].title == "Symmetric matrix"
    _assert_unchanged(root, before, repo, evidence)


class _GateClosingAfter:
    """An automatic build's gate that is open for its first ``open_for`` reads and then closed by an Undo."""

    def __init__(self, open_for: int):
        self.open_for, self.reads, self.refusal = open_for, 0, None

    def __call__(self):
        self.reads += 1
        self.refusal = None if self.reads <= self.open_for else "undone"
        return self.refusal is None


def test_an_undo_while_the_append_waited_for_the_lock_keeps_everything_out(tmp_path):
    """Review 2, finding 4: the gate is read again under the lock; an Undo in between applies nothing."""

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")
    before, evidence = _registered(root), _evidence(repo)
    gate = _GateClosingAfter(1)

    result = _append(root, repo, lambda context, _n: _default_append(context).model_copy(
        update=_trace_coverage(context)), apply_gate=gate)

    assert gate.reads == 2
    assert result.auto_applied_item_ids == []
    assert set(_reasons(repo, result.proposal_id).values()) == {"undone"}
    record = _record(repo, result.proposal_id)
    assert (record.status, record.rule, record.facts["applied_count"]) == ("deferred", "undone", 0)
    _assert_unchanged(root, before, repo, evidence)
    assert "lo_compute_trace" not in load_vault(root).learning_objects


def test_an_undo_before_the_routine_link_fallback_keeps_the_links_out_too(tmp_path, monkeypatch):
    """Review 2, finding 4: when the acceptance refuses the new coverage, the gate is read again before the routine
    links apply alone."""

    from learnloop.content.proposals import patches

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")
    before, evidence = _registered(root), _evidence(repo)
    real_apply, calls = patches.apply_accepted_items, []

    def refusing_first(root_, patch_id, item_ids=None, **kwargs):
        calls.append(list(item_ids or []))
        if len(calls) == 1:
            raise patches.PatchApplicationError("refused at the facet-meaning chokepoint")
        return real_apply(root_, patch_id, item_ids, **kwargs)

    monkeypatch.setattr(patches, "apply_accepted_items", refusing_first)
    gate = _GateClosingAfter(1)

    result = _append(root, repo, lambda context, _n: _default_append(context).model_copy(
        update=_trace_coverage(context)), apply_gate=gate)

    assert len(calls) == 2 and gate.reads == 2
    assert result.auto_applied_item_ids == []
    assert _reasons(repo, result.proposal_id)["plink_alt"] == "undone"
    assert _record(repo, result.proposal_id).rule == "undone"
    _assert_unchanged(root, before, repo, evidence)


def test_a_facet_registered_by_another_build_meanwhile_holds_the_new_facets(tmp_path):
    """Review 2, finding 8: the duplicate and mint checks read the registry as it was at synthesis; another build
    registering a facet meanwhile changes it, so every new facet (and what depends on it) waits."""

    from learnloop.vault.writer import upsert_facet

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")

    def builder(context, _n):
        # Another book's append, applied while this one is being written: the same skill, its own id.
        upsert_facet(root, {"id": "facet_trace_from_another_book", "concept_id": "concept_symmetric_matrix",
                            "kind": "definition", "status": "reviewed",
                            "claim": "The trace of a square matrix is the sum of the entries on its main diagonal."},
                     clock=_CLOCK)
        return _default_append(context).model_copy(update=_trace_coverage(context))

    before_append = load_vault(root)
    result = _append(root, repo, builder)

    reasons = _reasons(repo, result.proposal_id)
    assert reasons["f_trace"] == "possible_duplicate"
    assert reasons["bp_trace"] == reasons["pi_trace"] == "depends_on_waiting"
    assert "facet_trace_definition" not in load_vault(root).evidence_facets
    after = load_vault(root)
    for lo_id, lo in before_append.learning_objects.items():
        assert after.learning_objects[lo_id] == lo
    for facet_id, facet in before_append.evidence_facets.items():
        assert after.evidence_facets[facet_id] == facet


def test_the_record_names_what_the_apply_accepted_not_the_plan(tmp_path, monkeypatch):
    """Review 2, finding 6: the record counts what ``apply_accepted_items`` returned as applied."""

    from learnloop.content.proposals import patches

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")
    real_apply = patches.apply_accepted_items

    def links_only(root_, patch_id, item_ids=None, *, admit=None, **kwargs):
        def admit_links(current, rows):
            return [item_id for item_id in admit(current, rows)
                    if next(row for row in rows if row["id"] == item_id)["item_type"] == "provenance_link"]
        return real_apply(root_, patch_id, item_ids, admit=admit_links if admit else None, **kwargs)

    monkeypatch.setattr(patches, "apply_accepted_items", links_only)
    result = _append(root, repo, lambda context, _n: _default_append(context).model_copy(
        update=_trace_coverage(context)))

    items = _by_client(repo, result.proposal_id)
    assert result.auto_applied_item_ids == [items["plink_alt"]["id"]]
    record = _record(repo, result.proposal_id)
    assert (record.facts["applied_count"], record.facts["waiting_count"]) == (1, 5)


def test_new_coverage_the_acceptance_refuses_waits_and_the_routine_link_still_applies(tmp_path, monkeypatch):
    from learnloop.content.proposals import patches

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")
    real_apply = patches.apply_accepted_items
    asked = []

    def refusing(root_, patch_id, item_ids=None, **kwargs):
        asked.append(list(item_ids or []))
        if len(asked) == 1:
            raise patches.PatchApplicationError("refused at the facet-meaning chokepoint")
        return real_apply(root_, patch_id, item_ids, **kwargs)

    monkeypatch.setattr(patches, "apply_accepted_items", refusing)

    def builder(context, _n):
        return _default_append(context).model_copy(update=_trace_coverage(context))

    result = _append(root, repo, builder)

    items = _by_client(repo, result.proposal_id)
    assert len(asked) == 2 and asked[1] == [items["plink_alt"]["id"]]
    assert result.auto_applied_item_ids == [items["plink_alt"]["id"]]
    assert {client: item["decision"] for client, item in items.items()} == {
        **dict.fromkeys(["c_trace", "f_trace", "lo_trace", "bp_trace", "pi_trace"], "pending"), "plink_alt": "accepted"}
    record = _record(repo, result.proposal_id)
    assert record.rule == "applied"
    assert {alt["lost_by"] for alt in record.alternatives} == {"apply_refused"}


# -- the review round (Dec 7): an auto-apply only adds what nothing existing depends on ------------------------


def _registered(root):
    """What the learner already has, as it is: every learning object (with its blueprints), concept, facet and
    edge, and every learning object's effective prerequisites."""

    from learnloop.placement.state import prerequisite_learning_objects

    vault = load_vault(root)
    return {
        "learning_objects": {lo_id: lo.model_dump(mode="json") for lo_id, lo in vault.learning_objects.items()},
        "concepts": {cid: concept.model_dump(mode="json") for cid, concept in vault.concepts.items()},
        "facets": {fid: facet.model_dump(mode="json") for fid, facet in vault.evidence_facets.items()},
        "edges": sorted(edge.id for edge in vault.edges),
        "prerequisites": {lo_id: prerequisite_learning_objects(vault, lo_id) for lo_id in vault.learning_objects},
    }


def _assert_unchanged(root, before, repo, evidence_before):
    """Every entity in ``before`` is as it was, and no evidence moved."""

    after = _registered(root)
    for kind in ("learning_objects", "concepts", "facets"):
        for entity_id, dumped in before[kind].items():
            assert after[kind][entity_id] == dumped, (kind, entity_id)
    assert set(before["edges"]) <= set(after["edges"])
    for lo_id, prerequisites in before["prerequisites"].items():
        assert after["prerequisites"][lo_id] == prerequisites, lo_id
    evidence_after = _evidence(repo)
    for table in _EVIDENCE_TABLES:
        assert evidence_before[table] <= evidence_after[table], table


def _reasons(repo, proposal_id):
    items = _by_client(repo, proposal_id)
    reasons = {alt["ref"]: alt["lost_by"] for alt in _record(repo, proposal_id).alternatives}
    return {client: ("applied" if item["decision"] == "accepted" else reasons.get(item["id"], item["decision"]))
            for client, item in items.items()}


def _onto(case):
    """An append whose blueprint and question are named only by the id of a learning object that is either an
    existing one (``"existing"``: a create reusing its id waits, the blueprint reuses a registered blueprint's id) or
    a new one waiting with the concept a conflict names (``"waiting"``)."""

    def builder(context, _n):
        prov = _prov(context)
        coverage = _trace_coverage(context)
        recipe = [SynthRecipe(id="recipe_other", all_of=[
            SynthRecipeComponent(facet_client_id="f_trace", capability="schema_interpretation")])]
        extra: dict = {}
        if case == "existing":
            coverage["learning_objects"] += [SynthLearningObject(
                client_item_id="lo_onto", id="lo_diagonalize_symmetric", concept_client_id="c_trace",
                title="Diagonalize, reworded", summary="Another reading.", provenance=prov)]
            lo_id, bp_id = "lo_diagonalize_symmetric", "bp_select_and_apply_spectral"
        else:
            coverage["concepts"] += [SynthConcept(client_item_id="c_disputed", id="concept_skew_matrix",
                                                  title="Skew-symmetric matrix")]
            coverage["learning_objects"] += [SynthLearningObject(
                client_item_id="lo_onto", id="lo_recognize_skew", concept_client_id="c_disputed",
                title="Recognize a skew-symmetric matrix", summary="Check A^T = -A.", provenance=prov)]
            lo_id, bp_id = "lo_recognize_skew", "bp_recognize_skew"
            extra["conflicts"] = [AppendConflict(
                client_item_id="conflict_skew", entity_type="concept", entity_id="concept_skew_matrix",
                statement="the sources disagree", right=prov[0],
                left=SynthSpanRef(extraction_id="ext_text", unit_id="chapter_symmetry", span_id="s1"))]
        coverage["blueprints"] += [SynthBlueprint(client_item_id="bp_onto", id=bp_id, learning_object_id=lo_id,
                                                  recipes=recipe)]
        coverage["practice_items"] += [_item("pi_onto", "", "f_trace", "State the definition of the trace once more.",
                                             lo_id=lo_id, prov=prov)]
        return _default_append(context).model_copy(update={**coverage, **extra})

    return builder


@pytest.mark.parametrize(("case", "expected"), [
    ("existing", {"lo_onto": "collides_with_existing", "bp_onto": "collides_with_existing",
                  "pi_onto": "review_only:practice_item"}),
    ("waiting", {"lo_onto": "depends_on_waiting", "bp_onto": "depends_on_waiting", "pi_onto": "depends_on_waiting"}),
])
def test_a_blueprint_or_question_never_applies_onto_an_existing_or_waiting_learning_object(tmp_path, case, expected):
    """Review blocker 1: a waiting LO create must not authorize its blueprint or question (named by the LO's id
    alone, no client reference), and an existing blueprint's id is never replaced."""

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")
    before, evidence = _registered(root), _evidence(repo)

    result = _append(root, repo, _onto(case))

    reasons = _reasons(repo, result.proposal_id)
    assert {client: reasons[client] for client in expected} == expected
    assert {client for client, why in reasons.items() if why == "applied"} == {
        "c_trace", "f_trace", "lo_trace", "bp_trace", "pi_trace", "plink_alt"}
    _assert_unchanged(root, before, repo, evidence)


def test_a_create_whose_id_another_writer_took_meanwhile_waits(tmp_path):
    """Review blocker 2: the plan is read again under the vault lock; a concept and a learning object another
    writer made while this append was being written are not written over."""

    from learnloop.vault.writer import upsert_concept, upsert_learning_object

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")

    def builder(context, _n):
        # Another writer, while the model writes this answer.
        upsert_concept(root, "concept_matrix_trace", {"title": "Trace (the other writer's)"}, clock=_CLOCK)
        upsert_learning_object(root, {
            "id": "lo_compute_trace", "title": "The other writer's trace topic", "concept": "concept_matrix_trace",
            "summary": "Written elsewhere.", "knowledge_type": "concept", "subjects": ["linear-algebra"]}, clock=_CLOCK)
        return _default_append(context).model_copy(update=_trace_coverage(context))

    result = _append(root, repo, builder)

    reasons = _reasons(repo, result.proposal_id)
    assert reasons == {
        "c_trace": "collides_with_existing", "lo_trace": "collides_with_existing",
        "f_trace": "depends_on_waiting", "plink_alt": "applied",
        # Their learning object is now the other writer's.
        "bp_trace": "review_only:task_blueprint", "pi_trace": "review_only:practice_item",
    }
    vault = load_vault(root)
    assert vault.concepts["concept_matrix_trace"].title == "Trace (the other writer's)"
    assert vault.learning_objects["lo_compute_trace"].title == "The other writer's trace topic"
    assert vault.learning_objects["lo_compute_trace"].blueprints == []


def test_a_facet_that_may_duplicate_one_on_the_map_or_in_the_proposal_waits(tmp_path):
    """Review blocker 3: a facet D2 could not test (minted ``proposed``), or one the near-duplicate gate pairs with
    a registered facet or another new one, waits with what depends on it."""

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")
    before, evidence = _registered(root), _evidence(repo)
    registered_claim = before["facets"]["facet_symmetry_definition"]["claim"]

    def builder(context, _n):
        prov = _prov(context)
        facets = [
            # The registered facet's claim again, with nothing to test it by.
            SynthFacet(client_item_id="f_again", id="facet_symmetry_again", concept_id="concept_symmetric_matrix",
                       kind="definition", claim=registered_claim, provenance=prov),
            # Two new facets saying the same thing to each other.
            *(SynthFacet(client_item_id=f"f_twin_{n}", id=f"facet_kernel_twin_{n}", concept_id="concept_symmetric_matrix",
                         kind="definition", claim="The kernel of a matrix is the set of vectors it sends to zero.",
                         error_signatures=[f"confuses the kernel with the image ({n})"],
                         instructional_repairs=[f"map a vector and check for zero ({n})"], provenance=prov)
              for n in (1, 2)),
        ]
        learning_objects = [SynthLearningObject(
            client_item_id="lo_again", id="lo_symmetry_again", concept_id="concept_symmetric_matrix",
            title="State symmetry again", summary="Use A^T = A.", provenance=prov)]
        blueprints = [SynthBlueprint(client_item_id="bp_again", id="bp_symmetry_again", learning_object_client_id="lo_again",
                                     recipes=[SynthRecipe(id="recipe_again", all_of=[
                                         SynthRecipeComponent(facet_client_id="f_again",
                                                              capability="schema_interpretation")])])]
        return AppendReconciliation(summary="possible duplicates", facets=facets, learning_objects=learning_objects,
                                    blueprints=blueprints)

    result = _append(root, repo, builder)

    reasons = _reasons(repo, result.proposal_id)
    assert reasons["f_again"] == "possible_duplicate"
    assert reasons["f_twin_1"] == reasons["f_twin_2"] == "possible_duplicate"
    assert reasons["bp_again"] == "depends_on_waiting"
    vault = load_vault(root)
    assert not {"facet_symmetry_again", "facet_kernel_twin_1", "facet_kernel_twin_2"} & set(vault.evidence_facets)
    _assert_unchanged(root, before, repo, evidence)


def test_an_edge_that_reaches_existing_topics_waits(tmp_path):
    """Review blocker 4: a prerequisite edge into an existing concept, or a new learning object on a concept
    existing learning objects need first, would change existing topics' prerequisites: it waits. An edge whose
    effect stays on the new topic applies."""

    from learnloop.vault.writer import upsert_concept, upsert_learning_object

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")
    upsert_concept(root, "concept_transpose", {"title": "Transpose"}, clock=_CLOCK)
    upsert_learning_object(root, {"id": "lo_diagonalize_symmetric", "prerequisites": ["concept_transpose"],
                                  "subjects": ["linear-algebra"]}, clock=_CLOCK)
    before, evidence = _registered(root), _evidence(repo)

    def builder(context, _n):
        prov = _prov(context)
        return AppendReconciliation(
            summary="edges",
            concepts=[SynthConcept(client_item_id="c_new", id="concept_orthogonal_matrix", title="Orthogonal matrix"),
                      SynthConcept(client_item_id="c_after", id="concept_spectral_decomposition",
                                   title="Spectral decomposition")],
            learning_objects=[
                # On an existing concept, needing a new one first: the edge new -> existing would order every
                # existing topic on that concept.
                SynthLearningObject(client_item_id="lo_on_existing", id="lo_symmetric_needs_orthogonal",
                                    concept_id="concept_symmetric_matrix", prerequisite_concept_client_ids=["c_new"],
                                    title="Symmetric matrices, after orthogonal ones", summary="...", provenance=prov),
                # On a new concept needing an existing one: the edge's effect stays on the new topic.
                SynthLearningObject(client_item_id="lo_after", id="lo_decompose", concept_client_id="c_after",
                                    prerequisites=["concept_symmetric_matrix"], title="Decompose a symmetric matrix",
                                    summary="...", provenance=prov),
                # On a concept an existing topic needs first: that topic would gain it as a prerequisite.
                SynthLearningObject(client_item_id="lo_on_prerequisite", id="lo_transpose_rules",
                                    concept_id="concept_transpose", title="Transpose rules", summary="...",
                                    provenance=prov),
            ],
        )

    result = _append(root, repo, builder)

    items = _by_client(repo, result.proposal_id)
    reasons = _reasons(repo, result.proposal_id)
    edges = {(item["payload"]["source_concept_id"], item["payload"]["target_concept_id"]): reasons[client]
             for client, item in items.items() if item["item_type"] == "concept_edge"}
    assert edges[("concept_orthogonal_matrix", "concept_symmetric_matrix")] == "review_only:concept_edge"
    assert edges[("concept_symmetric_matrix", "concept_spectral_decomposition")] == "applied"
    assert reasons["lo_on_prerequisite"] == "changes_existing_prerequisites"
    assert reasons["lo_after"] == reasons["c_after"] == "applied"
    _assert_unchanged(root, before, repo, evidence)


def test_a_revision_refresh_keeps_its_new_coverage_for_review(tmp_path):
    """Review blocker 5: the book's Undo does not take a refresh proposal back, so a refresh's new coverage waits;
    its routine link applies as before."""

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")
    before, evidence = _registered(root), _evidence(repo)

    def builder(context, _n):
        return _default_append(context).model_copy(update=_trace_coverage(context))

    result = _append(root, repo, builder, change_kind="source_revision_changed")

    assert _reasons(repo, result.proposal_id) == {
        **dict.fromkeys(["c_trace", "f_trace", "lo_trace", "bp_trace", "pi_trace"], "revision_refresh"),
        "plink_alt": "applied",
    }
    _assert_unchanged(root, before, repo, evidence)


def test_every_append_records_its_admission_policy(tmp_path):
    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")
    result = _append(root, repo, lambda context, _n: AppendReconciliation(summary="coverage", **_trace_coverage(context)),
                     auto_apply=False)
    assert _record(repo, result.proposal_id).versions == {"policy": "append_new_coverage/1"}


# -- third review (Dec 8): aliases, and the whole registry D2 reads -------------------------------------------


def test_a_new_facet_or_concept_never_takes_an_existing_alias(tmp_path):
    """Review 3, finding 1: a facet alias is how existing questions resolve, and the later facet would win it; a new
    facet whose alias is an existing facet's alias (or a new concept whose alias is an existing concept's id) waits,
    with its dependants, and the existing question still resolves to the existing facet."""

    from learnloop.vault.writer import upsert_facet, upsert_practice_item

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")
    upsert_facet(root, {"id": "facet_symmetry_definition", "aliases": ["symmetry_condition"]}, clock=_CLOCK)
    upsert_practice_item(root, {"id": "pi_identify_symmetry", "learning_object_id": "lo_diagonalize_symmetric",
                                "evidence_facets": ["symmetry_condition"]}, clock=_CLOCK)
    assert load_vault(root).practice_items["pi_identify_symmetry"].evidence_facets == ["facet_symmetry_definition"]
    before, evidence = _registered(root), _evidence(repo)

    def builder(context, _n):
        coverage = _trace_coverage(context)
        coverage["facets"] = [coverage["facets"][0].model_copy(update={"aliases": ["symmetry_condition"]})]
        coverage["concepts"] += [SynthConcept(client_item_id="c_alias", id="concept_symmetric_form",
                                              title="Symmetric form", aliases=["concept_symmetric_matrix"])]
        return _default_append(context).model_copy(update=coverage)

    result = _append(root, repo, builder)

    reasons = _reasons(repo, result.proposal_id)
    assert reasons["f_trace"] == reasons["c_alias"] == "collides_with_existing"
    assert reasons["bp_trace"] == reasons["pi_trace"] == "depends_on_waiting"
    vault = load_vault(root)
    assert vault.canonical_facet_id("symmetry_condition") == "facet_symmetry_definition"
    assert vault.practice_items["pi_identify_symmetry"].evidence_facets == ["facet_symmetry_definition"]
    _assert_unchanged(root, before, repo, evidence)


def test_two_new_facets_claiming_one_name_both_wait(tmp_path):
    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")

    def builder(context, _n):
        coverage = _trace_coverage(context)
        twin = coverage["facets"][0].model_copy(update={
            "client_item_id": "f_twin", "id": "facet_trace_sum", "aliases": ["facet_trace_definition"],
            "claim": "Adding the diagonal entries of a square matrix gives a number called its trace.",
            "error_signatures": ["multiplies the diagonal entries"], "instructional_repairs": ["add, do not multiply"]})
        coverage["facets"] += [twin]
        return _default_append(context).model_copy(update=coverage)

    result = _append(root, repo, builder)

    reasons = _reasons(repo, result.proposal_id)
    assert reasons["f_trace"] == reasons["f_twin"] == "collides_with_existing"
    assert not {"facet_trace_definition", "facet_trace_sum"} & set(load_vault(root).evidence_facets)


def test_a_neighbour_gaining_a_repair_during_synthesis_holds_the_new_facets(tmp_path):
    """Review 3, finding 2: D2 reads a registered facet's error signatures and repairs too; one changing while the
    append is written changes what the new facet would join, so the new facets wait."""

    from learnloop.vault.writer import upsert_facet

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")
    before = load_vault(root).evidence_facets["facet_symmetry_definition"]

    def builder(context, _n):
        upsert_facet(root, {"id": "facet_symmetry_definition", "instructional_repairs": [
            *before.instructional_repairs, "point at the main diagonal before adding"]}, clock=_CLOCK)
        return _default_append(context).model_copy(update=_trace_coverage(context))

    result = _append(root, repo, builder)

    reasons = _reasons(repo, result.proposal_id)
    assert reasons["f_trace"] == "possible_duplicate"
    assert reasons["bp_trace"] == reasons["pi_trace"] == "depends_on_waiting"
    after = load_vault(root).evidence_facets["facet_symmetry_definition"]
    assert (after.title, after.claim, after.aliases) == (before.title, before.claim, before.aliases)
    assert "facet_trace_definition" not in load_vault(root).evidence_facets
