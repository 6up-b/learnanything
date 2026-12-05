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
from tests.helpers import MIGRATION_HEAD_FIXTURE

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
