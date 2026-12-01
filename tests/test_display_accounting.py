"""The extraction preserves the original display payloads byte for byte."""

from pathlib import Path

from tests.display_accounting_helpers import display_snapshot
from tests.protection_matrix_helpers import build_world


def test_display_writer_payloads_and_outputs_are_unchanged(tmp_path):
    before = (Path(__file__).parent / "goldens" / "display_accounting.json").read_bytes()
    after = display_snapshot(build_world(tmp_path / "vault")).encode()
    assert after == before
