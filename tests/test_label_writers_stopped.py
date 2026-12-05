"""No writer sets the model-estimated difficulty label any more, and what an existing item stores keeps its bytes:
the content hash hashes the stored value as written (a frozen hash input), whole-item dumps still carry it, and a
proposal stored before the authoring schemas lost the label applies without writing one."""

from __future__ import annotations

from learnloop.content.proposals.patches import apply_accepted_items
from learnloop.db.repositories import Repository
from learnloop.vault.hashes import practice_item_hash
from learnloop.vault.loader import load_vault
from learnloop.vault.models import PracticeItem
from learnloop.vault.yaml_io import read_yaml

from tests import apply_write_ahead_helpers as helpers
from tests.helpers import MIGRATION_HEAD_FIXTURE, NOW_ISO, create_basic_vault

LABELLED = "pi_opening_direction_from_a"
#: The item's ``practice_item_hash`` at the label's last writer (the tracked YAML; the fixture's stored state hashes
#: the text before it was sanitized, so it is not this value).
LABELLED_HASH = "cbb79459b3db7f1b06d59138e8fd33eb0d317a6c70423d44a363b62bfd9e8f85"


def _fixture_item() -> PracticeItem:
    path = MIGRATION_HEAD_FIXTURE / "subjects" / "parabolas" / "practice-items" / f"{LABELLED}.yaml"
    return PracticeItem.model_validate(read_yaml(path))


def test_an_existing_labelled_items_hash_keeps_its_bytes_on_the_head_fixture():
    item = _fixture_item()
    assert (item.difficulty, item.difficulty_source) == (0.22, "llm_estimate")
    assert practice_item_hash(item) == LABELLED_HASH
    # The label is a hash input as stored: a reader that dropped it would move this item's hash.
    assert practice_item_hash(item.model_copy(update={"difficulty": None})) != LABELLED_HASH
    # Whole-item dumps (A9, A19) still carry the stored fields.
    dumped = item.model_dump(mode="json")
    assert dumped["difficulty"] == 0.22 and dumped["difficulty_source"] == "llm_estimate"


def test_a_stored_proposal_carrying_a_label_applies_without_writing_one(tmp_path, monkeypatch):
    paths = helpers.create_vault_registering_application(tmp_path / "vault")
    repository = Repository(paths.sqlite_path)
    monkeypatch.setattr(helpers, "_LO_PAYLOAD",
                        {**helpers._LO_PAYLOAD, "difficulty_prior": 0.7, "difficulty_source": "llm_estimate"})
    monkeypatch.setattr(helpers, "_PI_PAYLOAD",
                        {**helpers._PI_PAYLOAD, "difficulty": 0.7, "difficulty_source": "llm_estimate"})
    helpers._seed_lo_and_pi_proposal(repository)
    assert apply_accepted_items(paths.root, "patch_wa").applied_count == 2
    vault = load_vault(paths.root)
    learning_object, item = vault.learning_objects[helpers.LO_ID], vault.practice_items[helpers.PI_ID]
    assert (learning_object.difficulty_prior, learning_object.difficulty_source) == (None, None)
    assert (item.difficulty, item.difficulty_source) == (None, None)


def _update_proposal(repository, patch_id: str, item_type: str, entity_id: str, payload: dict) -> str:
    helpers._seed_agent(repository, f"agent_{patch_id}")
    item_id = f"item_{patch_id}"
    repository.persist_proposal_batch(
        {"id": patch_id, "agent_run_id": f"agent_{patch_id}", "purpose": "authoring", "source_refs": [],
         "summary": "update", "created_at": NOW_ISO},
        [{"id": item_id, "client_item_id": f"client_{patch_id}", "item_type": item_type, "operation": "update",
          "target_entity_type": item_type, "target_entity_id": entity_id, "payload": payload,
          "validation_status": "valid", "validation_errors": [], "created_at": NOW_ISO}])
    return item_id


def test_an_owners_edited_payload_keeps_the_label_it_sets_or_clears(tmp_path):
    """The owner's ``edited_payload`` is applied as given, an explicit null included (it is a hand edit); only a
    generated payload loses the label's keys. The basic vault's item is labelled 0.55, its LO 0.55."""

    from learnloop.content.proposals.patches import compute_target_hash

    paths = create_basic_vault(tmp_path / "vault")
    repository = Repository(paths.sqlite_path)
    vault = load_vault(paths.root)
    item_hash = compute_target_hash(vault, "practice_item", "pi_svd_define_001")
    lo_hash = compute_target_hash(vault, "learning_object", "lo_svd_definition")

    # Generated: the label keys are dropped, the entities keep their own values.
    _update_proposal(repository, "gen_pi", "practice_item", "pi_svd_define_001",
                     {"difficulty": None, "difficulty_source": "llm_estimate", "expected_target_hash": item_hash})
    assert apply_accepted_items(paths.root, "gen_pi").applied_count == 1
    assert load_vault(paths.root).practice_items["pi_svd_define_001"].difficulty == 0.55

    # The owner's edit clears the item's label (an explicit null) and sets the LO's prior.
    item_hash = compute_target_hash(load_vault(paths.root), "practice_item", "pi_svd_define_001")
    edited_item = _update_proposal(repository, "own_pi", "practice_item", "pi_svd_define_001",
                                   {"difficulty": 0.9, "expected_target_hash": item_hash})
    repository.update_proposal_item_edited_payload(
        edited_item, edited_payload={"difficulty": None, "difficulty_source": None, "expected_target_hash": item_hash},
        validation_status="valid", validation_errors=[])
    edited_lo = _update_proposal(repository, "own_lo", "learning_object", "lo_svd_definition",
                                 {"expected_target_hash": lo_hash})
    repository.update_proposal_item_edited_payload(
        edited_lo, edited_payload={"difficulty_prior": 0.3, "difficulty_source": "author",
                                   "expected_target_hash": lo_hash},
        validation_status="valid", validation_errors=[])
    assert apply_accepted_items(paths.root, "own_pi").applied_count == 1
    assert apply_accepted_items(paths.root, "own_lo").applied_count == 1
    after = load_vault(paths.root)
    item, learning_object = after.practice_items["pi_svd_define_001"], after.learning_objects["lo_svd_definition"]
    assert (item.difficulty, item.difficulty_source) == (None, None)
    assert (learning_object.difficulty_prior, learning_object.difficulty_source) == (0.3, "author")
