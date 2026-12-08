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
    assert record.facts == {"mode": "append", "applied_count": 6, "waiting_count": 0,
                            "applied": result.auto_applied_item_ids}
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
    assert record.facts == {"mode": "append", "applied_count": len(applied), "waiting_count": len(waiting),
                            "applied": result.auto_applied_item_ids}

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


def _coverage_services(sent=None, *, notation_on_new=False):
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
                client_item_id="notation", target_entity_type="facet",
                target_entity_id=facet_id if notation_on_new else "facet_symmetry_definition",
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


# -- Undo of an append (the orchestrator's ruling on review blocker 6) ----------------------------------------


def _vault_files(root):
    return {str(path.relative_to(root)): path.read_bytes() for path in sorted(root.rglob("*.yaml"))}


def _built_chapter_three(tmp_path, **services):
    root, repo, jobs, source_id, extraction_id, by_label = _book(tmp_path, _coverage_services(**services))
    advance_reading_build(jobs, extraction_id, by_label["2 Conditional probability"])
    (proposal_id,) = _append_proposals(repo)
    vault = load_vault(root)
    lo_id = next(lo for lo in vault.learning_objects if lo.startswith("lo_eigen_"))
    facet_id = next(facet for facet in vault.evidence_facets if facet.startswith("facet_eigen_"))
    return root, repo, jobs, source_id, proposal_id, lo_id, facet_id


def _removal_record(repo, proposal_id):
    from learnloop.content.pipeline.undo_removal import INGEST_UNDO_REMOVAL

    with repo.connection() as connection:
        return [record for record in provenance.read_naming(connection, proposal_id, kind=INGEST_UNDO_REMOVAL)
                if record.chosen_ref == proposal_id]


def test_undo_removes_what_an_append_applied_by_itself_when_nothing_uses_it(tmp_path):
    root, repo, jobs, source_id, proposal_id, lo_id, facet_id = _built_chapter_three(tmp_path)
    assert "concept_eigenvector" in load_vault(root).concepts

    undo_source_questions(jobs, source_id, clock=CLOCK)

    vault = load_vault(root)
    assert "concept_eigenvector" not in vault.concepts
    assert facet_id not in vault.evidence_facets
    assert lo_id not in vault.learning_objects
    items = {item["client_item_id"]: item["decision"] for item in repo.proposal_items(proposal_id)}
    assert items == {"c_eig": "rejected", "f_new": "rejected", "lo_new": "rejected", "notation": "pending"}
    (record,) = _removal_record(repo, proposal_id)
    assert {entry["entity_id"] for entry in record.facts["removed"]} == {"concept_eigenvector", facet_id, lo_id}
    assert record.facts["kept"] == []
    with repo.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM entity_source_links WHERE entity_id IN (?, ?) "
                                  "AND status != 'removed'", (facet_id, lo_id)).fetchone()[0] == 0
    # The bootstrap's topics keep the earlier Undo: dormant, not removed.
    assert vault.learning_objects["lo_diagonalize_symmetric"].status == "dormant"
    # Nothing left refers to what went: a whole-vault rebuild runs, and doctor finds no new error.
    from learnloop.ops.doctor import run_doctor
    from learnloop.substrate.replay import rebuild_derived_state

    rebuild_derived_state(vault, repo, clock=CLOCK)
    assert lo_id not in repo.mastery_states()
    assert [issue for issue in run_doctor(root).issues if issue.severity == "error"] == []
    line = source_status_line(repo, vault, source_id)
    assert line["text"] == "Questions for this book were taken back out" and line["details"] is None


def test_after_undo_a_later_append_neither_matches_nor_builds_on_the_removed_or_dormant_content(tmp_path):
    root, repo, jobs, source_id, proposal_id, lo_id, facet_id = _built_chapter_three(tmp_path)
    undo_source_questions(jobs, source_id, clock=CLOCK)
    sent = []
    source_set = next(s for s in load_vault(root).source_sets if s.id == f"sset_quickadd_{source_id}")
    revision_id = source_set.members[0].revision_id

    def builder(context, _n):
        sent.append(context)
        return AppendReconciliation(summary="nothing")

    append_source(root, source_set.id, client=FakeAppendClient(builder=builder), new_revision_ids=[revision_id],
                  repository=repo, clock=CLOCK)

    (context,) = sent
    shown = {entry["id"] for kind in ("concepts", "facets", "learning_objects")
             for entry in context.neighborhood.get(kind) or []}
    assert not shown & {"concept_eigenvector", facet_id, lo_id}
    dormant = {lo for lo, item in load_vault(root).learning_objects.items() if item.status == "dormant"}
    assert dormant and not shown & dormant


def test_the_neighbourhood_skips_a_dormant_learning_object(tmp_path):
    from learnloop.vault.writer import upsert_learning_object

    root, repo = _bootstrap_and_add(tmp_path, add_role="primary_textbook")
    upsert_learning_object(root, {"id": "lo_diagonalize_symmetric", "status": "dormant",
                                  "subjects": ["linear-algebra"]}, clock=_CLOCK)
    sent = []

    def builder(context, _n):
        sent.append(context)
        return AppendReconciliation(summary="nothing")

    _append(root, repo, builder)

    (context,) = sent
    assert "concept_symmetric_matrix" in {entry["id"] for entry in context.neighborhood["concepts"]}
    assert context.neighborhood["learning_objects"] == []
    assert context.neighborhood["blueprints"] == []


def test_undo_keeps_a_topic_the_learner_answered_dormant_with_its_idea_and_says_so(tmp_path):
    root, repo, jobs, source_id, proposal_id, lo_id, facet_id = _built_chapter_three(tmp_path)
    with repo.connection() as connection:
        connection.execute(
            "INSERT INTO practice_attempts (id, practice_item_id, learning_object_id, practice_mode, attempt_type, "
            "learner_answer_md, correctness, rubric_score, hints_used, created_at) "
            "VALUES ('att_1', 'pi_on_the_topic', ?, 'short_answer', 'independent_attempt', 'my answer', 1.0, 4.0, 0, "
            "'2026-10-13T10:00:00Z')", (lo_id,))
        connection.commit()
    evidence = _evidence(repo)

    undo_source_questions(jobs, source_id, clock=CLOCK)

    vault = load_vault(root)
    assert vault.learning_objects[lo_id].status == "dormant"
    assert "concept_eigenvector" in vault.concepts
    assert facet_id not in vault.evidence_facets  # nothing answered names it, nothing uses it
    (record,) = _removal_record(repo, proposal_id)
    assert {(entry["entity_id"], entry["reason"]) for entry in record.facts["kept"]} == {
        (lo_id, "has_answers"), ("concept_eigenvector", "topic_kept")}
    assert _evidence(repo)["practice_attempts"] == evidence["practice_attempts"]
    details = source_status_line(repo, vault, source_id)["details"]
    assert details.startswith("Kept: ")
    assert "(it has your answers)" in details and "the idea “Eigenvector” (its topic is kept)" in details


def test_undo_keeps_an_idea_another_books_topic_uses_and_says_so(tmp_path):
    from learnloop.vault.writer import upsert_learning_object

    root, repo, jobs, source_id, proposal_id, lo_id, facet_id = _built_chapter_three(tmp_path)
    subject = load_vault(root).learning_objects[lo_id].subjects[0]
    upsert_learning_object(root, {"id": "lo_other_book", "title": "Another book's topic", "summary": "Elsewhere.",
                                  "knowledge_type": "concept", "concept": "concept_eigenvector", "subjects": [subject]},
                           clock=CLOCK)
    other_before = load_vault(root).learning_objects["lo_other_book"].model_dump(mode="json")
    evidence = _evidence(repo)

    undo_source_questions(jobs, source_id, clock=CLOCK)

    vault = load_vault(root)
    assert "concept_eigenvector" in vault.concepts
    assert vault.learning_objects["lo_other_book"].model_dump(mode="json") == other_before
    assert lo_id not in vault.learning_objects and facet_id not in vault.evidence_facets
    (record,) = _removal_record(repo, proposal_id)
    assert [(entry["entity_id"], entry["reason"]) for entry in record.facts["kept"]] == [
        ("concept_eigenvector", "used_elsewhere")]
    assert "the idea “Eigenvector” (other material uses it)" in source_status_line(repo, vault, source_id)["details"]
    after = _evidence(repo)
    assert after["practice_attempts"] == evidence["practice_attempts"]
    assert after["grading_evidence"] == evidence["grading_evidence"]
    assert {row for row in evidence["learning_object_mastery"] if lo_id not in row} <= after["learning_object_mastery"]


def test_undo_twice_changes_nothing_the_second_time(tmp_path):
    root, repo, jobs, source_id, proposal_id, lo_id, facet_id = _built_chapter_three(tmp_path)
    undo_source_questions(jobs, source_id, clock=CLOCK)
    files, evidence, records = _vault_files(root), _evidence(repo), _removal_record(repo, proposal_id)
    decisions = {item["id"]: item["decision"] for item in repo.proposal_items(proposal_id)}

    assert undo_source_questions(jobs, source_id, clock=CLOCK) == 0

    assert _vault_files(root) == files
    assert _evidence(repo) == evidence
    assert len(_removal_record(repo, proposal_id)) == len(records)
    assert {item["id"]: item["decision"] for item in repo.proposal_items(proposal_id)} == decisions


def test_undo_keeps_a_skill_a_waiting_change_uses_and_says_so(tmp_path):
    root, repo, jobs, source_id, proposal_id, lo_id, facet_id = _built_chapter_three(tmp_path, notation_on_new=True)

    undo_source_questions(jobs, source_id, clock=CLOCK)

    vault = load_vault(root)
    assert facet_id in vault.evidence_facets and "concept_eigenvector" in vault.concepts
    assert lo_id not in vault.learning_objects
    (record,) = _removal_record(repo, proposal_id)
    assert {(entry["entity_id"], entry["reason"]) for entry in record.facts["kept"]} == {
        (facet_id, "waiting_change"), ("concept_eigenvector", "topic_kept")}
    details = source_status_line(repo, vault, source_id)["details"]
    assert "(a change waiting for your look uses it)" in details
