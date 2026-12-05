"""The layout probe in a real headless Chromium, on a static page shaped like marimo's app view (no sandbox): every
broken cell of the fixture is caught by its check, every clean cell passes, and registered exceptions hold. The
browser runs isolated (its own HOME and profile under the test's directory).

With the notebook extra installed and no Playwright Chromium on the machine these tests FAIL with how to install
it, never skip: the landing gate is where the layout check is proven. Without the extra they skip like every
notebook test."""
from __future__ import annotations

import asyncio
from hashlib import sha256

import pytest

from learnloop.notebook_authoring import layout_probe
from learnloop.notebook_authoring.layout_record import build_layout, excepted, layout_findings, probe_args
from tests.notebook_layout_helpers import BREAKS, EXCEPTED, HTML_CELLS, STATIC_ONLY, static_page

pytest.importorskip('playwright')

PINS = {'marimo': '0.25.2'}
SOURCE = b'static page'


@pytest.fixture(scope='module')
def browser_workdir(tmp_path_factory):
    from learnloop.cli.notebook_browser import BrowserUnavailable, check_browser

    workdir = tmp_path_factory.mktemp('browser')
    try:
        check_browser(workdir)
    except BrowserUnavailable as exc:
        pytest.fail(f'The notebook extra is installed but its browser is not: {exc}', pytrace=False)
    return workdir


def measure(workdir, cells):
    from learnloop.cli.notebook_browser import browser_context, measure_page, settle

    async def go():
        async with browser_context(workdir, layout_probe.VIEWPORT) as context:
            page = await context.new_page()
            await page.set_content(static_page(cells))
            return await measure_page(page, layout_probe.PROBE, probe_args(), lambda: settle(page, 10.0))

    return asyncio.run(go())


@pytest.fixture(scope='module')
def fixture_record(browser_workdir):
    cells = {**{name: html for name, html in HTML_CELLS.items()}, **STATIC_ONLY}
    observed = measure(browser_workdir, cells)
    run_record = {'activity_sha256': sha256(SOURCE).hexdigest(), 'notebook_pins': PINS,
                  'cells': [{'name': name} for name in cells]}
    states = [{'state': 'locked', 'pass_index': 0, 'outcome': 'completed', 'observed': observed}]
    return build_layout(states, run_record)


def test_the_browser_runs_isolated_under_its_own_directory(browser_workdir):
    assert (browser_workdir / 'home' / 'tmp').is_dir() and (browser_workdir / 'profile').is_dir()



def test_the_driver_leaves_nothing_in_the_callers_temporary_directory(tmp_path):
    import tempfile
    from pathlib import Path

    from learnloop.cli.notebook_browser import check_browser

    def leftovers():
        return set(Path(tempfile.gettempdir()).glob('playwright-artifacts-*'))

    before = leftovers()
    check_browser(tmp_path / 'work')
    assert leftovers() == before


def test_a_missing_browser_says_how_to_install_it(tmp_path, monkeypatch):
    from learnloop.cli.notebook_browser import BROWSERS_ENV, BrowserUnavailable, check_browser

    empty = tmp_path / 'no-browsers'
    empty.mkdir()
    monkeypatch.setenv(BROWSERS_ENV, str(empty))
    with pytest.raises(BrowserUnavailable, match='playwright install chromium'):
        check_browser(tmp_path / 'work')


@pytest.mark.parametrize('check', sorted(BREAKS))
def test_each_broken_cell_is_caught_by_its_check(fixture_record, check):
    if check == 'placement':
        fixture_record = {**fixture_record, 'presentation': {'narrow_output_px': 300, 'off_center_px': None}}
    found = {(f['check'], f['cells'][0]) for f in layout_findings(fixture_record, artifact=SOURCE, pins=PINS)
             if f['cells']}
    for cell in BREAKS[check]:
        assert (f'layout.{check}', cell) in found, (check, cell)


def test_clean_cells_pass_every_check(fixture_record):
    broken = {cell for cells in BREAKS.values() for cell in cells if cell != 'narrow_box'}
    flagged = {f['cells'][0] for f in layout_findings(fixture_record, artifact=SOURCE, pins=PINS) if f['cells']}
    clean = set(fixture_record['cells']) - broken - {'katex_display_break'}
    assert flagged <= broken, flagged - broken
    assert 'math_fits' in clean and 'clean_html' in clean and 'details_excepted' in clean


def test_a_registered_exception_holds_in_the_page(fixture_record):
    covered = {(row['cell'], row['check'], tuple(row['exceptions'])) for row in excepted(fixture_record)}
    for cell, (check, exception) in EXCEPTED.items():
        assert (cell, check, (exception,)) in covered


def test_cells_with_the_same_name_are_measured_each_in_its_place(browser_workdir):
    # Every anonymous marimo cell is named "_": only the second of these is broken.
    cells = [('_', HTML_CELLS['clean_html']), ('_', HTML_CELLS['overlap_break']), ('_', HTML_CELLS['clean_html'])]
    observed = measure(browser_workdir, cells)
    run_record = {'activity_sha256': sha256(SOURCE).hexdigest(), 'notebook_pins': PINS,
                  'cells': [{'name': '_'}] * 3}
    recorded = build_layout([{'state': 'locked', 'pass_index': 0, 'outcome': 'completed', 'observed': observed}],
                            run_record)
    assert [(f['check'], f['index']) for f in layout_findings(recorded, artifact=SOURCE, pins=PINS)] == [
        ('layout.overlap', 1)]


def test_the_page_records_no_text_only_boxes(fixture_record):
    import json

    dumped = json.dumps(fixture_record)
    assert 'far too long' not in dumped and 'first label' not in dumped and 'a label far past' not in dumped
