"""The layout check end to end: a real sandboxed marimo session whose frame is a headless Chromium page, through the
CLI. The broken fixture notebook's cells are each caught by their check, keyed by the run record's cell names and
states, in the locked and the released state; clean cells pass; the tracked sample lesson is clean. Skipped where
bubblewrap or a user manager is missing (like every sandbox test); with the extra installed and no browser, the
browser fixture fails with how to install it."""
from __future__ import annotations

import json

import pytest
from typer.testing import CliRunner

from learnloop.notebook_runtime.sandbox import missing_requirements
from tests.notebook_authoring_helpers import external_report_directory
from tests.notebook_layout_helpers import BREAKS, EXCEPTED, HTML_CELLS, broken_layout_notebook
from tests.notebook_runtime_helpers import LESSON_NOTEBOOK, SYNTHETIC_NOTEBOOK

pytestmark = [pytest.mark.notebook_sandbox, pytest.mark.slow,
              pytest.mark.skipif(bool(missing_requirements()), reason="; ".join(missing_requirements()) or "ok")]
pytest.importorskip('playwright')


@pytest.fixture(scope='module', autouse=True)
def browser(tmp_path_factory):
    from learnloop.cli.notebook_browser import BrowserUnavailable, check_browser

    try:
        check_browser(tmp_path_factory.mktemp('browser'))
    except BrowserUnavailable as exc:
        pytest.fail(f'The notebook extra is installed but its browser is not: {exc}', pytrace=False)


def layout(source: str, name: str):
    from learnloop.cli import app

    with external_report_directory() as base:
        path = base / f'{name}.py'
        path.write_text(source)
        result = CliRunner().invoke(app, ['notebook', 'check', str(path), '--scope', 'layout',
                                          '--out', str(base / 'report')])
        report = json.loads((base / 'report' / 'layout.json').read_text())
    return result, report


@pytest.fixture(scope='module')
def broken():
    return layout(broken_layout_notebook(), 'broken')


def test_each_broken_cell_is_caught_in_every_measured_state(broken):
    result, report = broken
    assert result.exit_code == 1, result.output
    assert [(s['state'], s['pass']) for s in report['layout']['states']] == [('locked', 0), ('released', 0)]
    assert all(s['measured'] and s['settled'] for s in report['layout']['states'])
    # The page showed the revision's cells, found by marimo's container attribute, in file order.
    assert all(s['page_cells'] == report['layout']['cells'] for s in report['layout']['states'])
    found = {(f['check'], f['cells'][0], f['state']) for f in report['findings'] if f['cells']}
    for check, cells in BREAKS.items():
        if check == 'placement':
            continue
        for cell in cells:
            for state in ('locked#0', 'released#0'):
                assert (f'layout.{check}', cell, state) in found, (check, cell, state)


def test_clean_cells_pass_and_the_run_itself_is_clean(broken):
    result, report = broken
    assert report['run_findings'] == []
    broken_cells = {cell for check, cells in BREAKS.items() if check != 'placement' for cell in cells}
    flagged = {f['cells'][0] for f in report['findings'] if f['cells']}
    assert flagged == broken_cells
    covered = {(row['cell'], row['check']) for row in report['excepted']}
    assert {(cell, check) for cell, (check, _exception) in EXCEPTED.items()} <= covered


def test_placement_is_measured_and_judged_only_under_the_owners_values(broken):
    from learnloop.notebook_authoring.layout_record import check_placement

    _result, report = broken
    assert not any(f['kind'] in ('narrow_output', 'off_center') for f in report['findings'])
    narrow = next(row for row in report['placements'] if row['cell'] == 'narrow_box' and row['state'] == 'locked#0')
    assert narrow['narrower_by'] > 300 and narrow['off_center'] < -100
    judged = check_placement({**report['layout'], 'presentation': {'narrow_output_px': 300,
                                                                   'off_center_px': None}}, {})
    assert ('narrow_box', 'locked#0') in {(f['cells'][0], f['state']) for f in judged}


def test_the_report_keeps_no_output_text(broken):
    _result, report = broken
    dumped = json.dumps(report)
    assert 'far too long' not in dumped and 'first label' not in dumped and 'revealed once' not in dumped
    assert all(phrase not in dumped for phrase in ('a box the page has no colour for',))
    assert HTML_CELLS  # the fixture's phrases above are its own


def test_the_tracked_lesson_is_clean_and_the_synthetic_notebooks_slider_is_off_the_pages_palette():
    result, report = layout(LESSON_NOTEBOOK, 'lesson')
    assert result.exit_code == 0, result.output
    result, report = layout(SYNTHETIC_NOTEBOOK, 'synthetic')
    # marimo's slider paints Tailwind's slate and blue, which the paper theme's variables do not reach (ledger).
    assert {(f['kind'], f['cells'][0]) for f in report['findings']} == {('off_palette', 'controls')}
