"""The capture policy occupies one immediate successor in the upgrade chain."""

from types import SimpleNamespace

from learnloop.algorithm_versions import (
    DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as TAG,
    NOT_RIGHT_NOW_ALGORITHM_VERSION as OLD,
    SUCCESSOR_CHAIN,
)
from learnloop.ai.input_capture import enabled
from tests.below_floor_upgrades import ALL_UPGRADES as UPGRADES
import pytest
from tests.below_floor_upgrades import below_floor_upgrades  # noqa: F401  (the fixture, used by name)

#: The rows the second floor removed, for the upgrades across them below (tests/below_floor_upgrades.py).
pytestmark = pytest.mark.usefixtures("below_floor_upgrades")


def test_capture_tag_is_the_immediate_successor_and_has_an_activation():
    assert SUCCESSOR_CHAIN[SUCCESSOR_CHAIN.index(OLD) + 1:] == (TAG, "mvp-0.83", "mvp-0.84", "mvp-0.85", "mvp-0.86", "mvp-0.87")
    link = next(link for link in UPGRADES if link.tag == TAG)
    assert link.predecessor == OLD


def test_capture_gate_uses_the_real_successor():
    def vault(tag):
        return SimpleNamespace(config=SimpleNamespace(algorithms=SimpleNamespace(algorithm_version=tag)))

    assert not enabled(vault(OLD))
    assert enabled(vault(TAG))
