"""The layout record and its checks on recorded page measurements (no browser, no sandbox): a clean record passes
every check, the harness self-test holds one deliberate break per check, registered exceptions and the rendering
tolerance behave, the owner's two presentation values are unset and fail nothing, and the CLI says how to get a
browser instead of starting a sandbox without one."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json

import pytest
from typer.testing import CliRunner

from learnloop.notebook_authoring import layout_probe, layout_record
from learnloop.notebook_authoring.layout_record import (LAYOUT_CHECKS, LAYOUT_EXCEPTIONS, PRESENTATION_SETTINGS,
                                                        RENDER_TOLERANCE_PX, build_layout, excepted,
                                                        layout_findings)
from tests.notebook_authoring_helpers import external_report_directory
from tests.notebook_layout_helpers import BREAKS

pytest.importorskip('marimo')

PINS = {'marimo': '0.25.2', 'wigglystuff': '0.6.0', 'playwright': '1.65.2'}
ARTIFACT = b'# the notebook bytes under review\n'
NAMES = ['imports', 'figure', 'reveal']
PALETTE = ['247,245,240', '31,30,28', '255,255,255']


def measured_cell(name, *, empty=False, **lists):
    cell = {'cell': name, 'found': True, 'settled': True, 'box': [4, 40, 508, 60], 'texts': 0,
            **{kind: [] for kind in ('overlaps', 'clipped_text', 'overflow', 'svg_text', 'katex', 'backgrounds')},
            'placement': {'empty': True, 'box': [4, 40, 508, 60]} if empty else {
                'empty': False, 'box': [4, 40, 508, 60], 'content': [104, 40, 308, 60], 'left_gap': 100,
                'right_gap': 100, 'narrower_by': 200, 'off_center': 0, 'prose_only': False}}
    cell.update(lists)
    return cell


def observed(cells=None):
    return {'page': {'viewport': dict(layout_probe.VIEWPORT), 'palette': PALETTE, 'cells': 3},
            'cells': cells if cells is not None else [measured_cell('imports', empty=True),
                                                       measured_cell('figure', backgrounds=[
                                                           {'colour': '255,255,255', 'elements': 1, 'area': 10.0,
                                                            'first': 'div', 'excepted_by': []}]),
                                                       measured_cell('reveal', empty=True)],
            'settled': True, 'refused_origins': [], 'console_errors': 0}


def run_record():
    return {'activity_sha256': sha256(ARTIFACT).hexdigest(), 'notebook_pins': PINS,
            'cells': [{'name': name} for name in NAMES]}


def states():
    return [{'state': 'locked', 'pass_index': 0, 'outcome': 'completed', 'observed': observed()},
            {'state': 'released', 'pass_index': 0, 'outcome': 'completed', 'observed': observed()},
            {'state': 'locked', 'pass_index': 1, 'outcome': 'completed', 'observed': None}]


def record():
    return build_layout(states(), run_record())


def findings(recorded):
    return layout_findings(recorded, artifact=ARTIFACT, pins=PINS)


def _cell(recorded, state_index, name):
    return next(c for c in recorded['states'][state_index]['cells'] if c['cell'] == name)


# -- the harness self-test: one deliberate break per check ---------------------------------------------------------

def _state_not_measured(recorded):
    recorded['states'][1].update(measured=False, error='TimeoutError: page closed')


def _labels_overlap(recorded):
    _cell(recorded, 0, 'figure')['overlaps'] = [{'a': 'span', 'b': 'span', 'x': 34, 'y': 15, 'rects': [],
                                                 'excepted_by': []}]


def _text_cut_off(recorded):
    _cell(recorded, 0, 'figure')['clipped_text'] = [{'el': 'div', 'by': 'div', 'x': 179, 'y': 0, 'rect': [],
                                                     'excepted_by': []}]


def _table_past_the_cell(recorded):
    _cell(recorded, 1, 'figure')['overflow'] = [{'el': 'output-area', 'x': 594, 'y': 0, 'box': [],
                                                 'scroll': [1102, 20], 'client': [508, 20], 'excepted_by': []}]


def _label_past_the_viewbox(recorded):
    _cell(recorded, 0, 'figure')['svg_text'] = [{'el': 'svg > text', 'x': 223, 'y': 0, 'rect': [], 'viewbox': [],
                                                 'excepted_by': []}]


def _display_math_cut_off(recorded):
    _cell(recorded, 0, 'figure')['katex'] = [{'el': 'span.katex-display', 'by': 'its own box', 'x': 1843.9, 'y': 0,
                                              'math': [], 'box': [], 'excepted_by': []}]


def _white_box_on_another_page(recorded):
    recorded['states'][0]['page']['palette'] = ['247,245,240', '31,30,28']


def _narrow_output_under_owner_values(recorded):
    recorded['presentation'] = {'narrow_output_px': 150, 'off_center_px': None}


def _other_probe(recorded):
    recorded['probe_sha256'] = '0' * 64


SELF_TEST_BREAKS = {
    'measured': _state_not_measured,
    'overlap': _labels_overlap,
    'clipped_text': _text_cut_off,
    'overflow': _table_past_the_cell,
    'svg_text': _label_past_the_viewbox,
    'katex_display': _display_math_cut_off,
    'palette': _white_box_on_another_page,
    'placement': _narrow_output_under_owner_values,
    'bound': _other_probe,
}


def test_every_check_has_a_deliberate_break_and_a_broken_cell():
    assert set(SELF_TEST_BREAKS) == set(LAYOUT_CHECKS)
    # Checks about the page have a broken cell in the browser self-test's fixture too.
    assert set(BREAKS) == set(LAYOUT_CHECKS) - {'measured', 'bound'}


def test_a_clean_record_passes_every_check():
    assert findings(record()) == []


@pytest.mark.parametrize('check', sorted(SELF_TEST_BREAKS))
def test_each_break_fails_its_check(check):
    broken = deepcopy(record())
    SELF_TEST_BREAKS[check](broken)
    assert f'layout.{check}' in {finding['check'] for finding in findings(broken)}
    context = {'activity_sha256': sha256(ARTIFACT).hexdigest(), 'notebook_pins': PINS}
    assert LAYOUT_CHECKS[check](broken, context)


def test_findings_are_keyed_by_the_run_records_cell_names_and_states():
    broken = deepcopy(record())
    _labels_overlap(broken)
    _table_past_the_cell(broken)
    keyed = {(f['check'], tuple(f['cells']), f['state']) for f in findings(broken)}
    assert keyed == {('layout.overlap', ('figure',), 'locked#0'), ('layout.overflow', ('figure',), 'released#0')}


# -- the record ------------------------------------------------------------------------------------------------------

def test_only_the_first_sessions_states_are_measured_and_a_page_with_other_cells_is_a_gap():
    recorded = record()
    assert [(s['state'], s['pass']) for s in recorded['states']] == [('locked', 0), ('released', 0)]
    assert recorded['measured_passes'] == [0]
    changed = deepcopy(states())
    changed[0]['observed']['cells'] = changed[0]['observed']['cells'][:2]
    messages = [f['message'] for f in findings(build_layout(changed, run_record()))]
    assert any("showed cells ['imports', 'figure'], not the revision's" in m for m in messages)
    lost = deepcopy(states())
    lost[1]['observed']['cells'][1]['found'] = False
    assert [f['cells'] for f in findings(build_layout(lost, run_record()))] == [['figure']]


def test_a_function_cells_mark_on_the_page_is_its_name_and_findings_carry_the_cells_position():
    marked = deepcopy(states())
    marked[0]['observed']['cells'][1]['cell'] = '*figure'
    marked[0]['observed']['cells'][1]['overlaps'] = [{'a': 'span', 'b': 'span', 'x': 9, 'y': 9, 'rects': [],
                                                      'excepted_by': []}]
    found = findings(build_layout(marked, run_record()))
    assert [(f['kind'], f['cells'], f['index']) for f in found] == [('text_overlap', ['figure'], 1)]


def test_a_cell_or_state_measured_on_a_page_that_was_not_quiet_is_a_layout_gap():
    # A cell measured before the page settled may not have rendered what it is for (lazy display math, say).
    unsettled = deepcopy(states())
    unsettled[0]['observed']['cells'][1]['settled'] = False
    found = findings(build_layout(unsettled, run_record()))
    assert [(f['kind'], f['cells'], f['state']) for f in found] == [('layout_incomplete', ['figure'], 'locked#0')]
    whole = deepcopy(states())
    whole[1]['observed']['settled'] = False
    found = findings(build_layout(whole, run_record()))
    assert [(f['kind'], f['state']) for f in found] == [('layout_incomplete', 'released#0')]


def test_a_measurement_that_ran_out_of_time_is_a_layout_gap():
    timed_out = deepcopy(states())
    timed_out[0]['observed'] = {'error': 'the page was not measured within 120 s', 'timed_out': True}
    found = findings(build_layout(timed_out, run_record()))
    assert [(f['kind'], f['state']) for f in found] == [('layout_incomplete', 'locked#0')]
    assert 'not measured within 120 s' in found[0]['message']


def test_candidates_the_page_set_aside_for_an_exception_are_reported_as_excepted():
    recorded = record()
    _cell(recorded, 0, 'figure')['excepted'] = [{'kind': 'overlaps', 'check': 'overlap',
                                                 'exceptions': ['FormulaAnimation-off-stage-steps']}]
    assert findings(recorded) == []
    assert excepted(recorded) == [{'state': 'locked#0', 'cell': 'figure', 'check': 'overlap',
                                   'exceptions': ['FormulaAnimation-off-stage-steps']}]


def test_a_state_that_did_not_complete_is_the_run_checks_not_a_layout_gap():
    crashed = deepcopy(states())
    crashed[1].update(outcome='crashed', observed=None)
    assert findings(build_layout(crashed, run_record())) == []


def test_candidates_within_the_rendering_tolerance_are_not_findings():
    recorded = record()
    _cell(recorded, 0, 'figure')['overflow'] = [{'el': 'div', 'x': RENDER_TOLERANCE_PX, 'y': 0, 'box': [],
                                                 'scroll': [121, 20], 'client': [120, 20], 'excepted_by': []}]
    assert findings(recorded) == []
    _cell(recorded, 0, 'figure')['overflow'][0]['x'] = RENDER_TOLERANCE_PX + 0.5
    assert [f['check'] for f in findings(recorded)] == ['layout.overflow']


def test_a_registered_exception_covers_only_its_own_checks_and_is_kept_in_view():
    recorded = record()
    step = 'FormulaAnimation-off-stage-steps'
    _cell(recorded, 0, 'figure')['overlaps'] = [{'a': 'div.formula-animation__slot', 'b': 'div', 'x': 73, 'y': 13,
                                                 'rects': [], 'excepted_by': [step]}]
    assert findings(recorded) == []
    assert excepted(recorded) == [{'state': 'locked#0', 'cell': 'figure', 'check': 'overlap', 'exceptions': [step]}]
    # The same exception does not cover a check it does not name.
    _cell(recorded, 0, 'figure')['svg_text'] = [{'el': 'text', 'x': 9, 'y': 0, 'rect': [], 'viewbox': [],
                                                 'excepted_by': [step]}]
    assert [f['check'] for f in findings(recorded)] == ['layout.svg_text']


def test_exceptions_are_declarative_entries_with_selectors_checks_and_reasons():
    assert {'collapsed-details', 'FormulaAnimation-off-stage-steps'} <= set(LAYOUT_EXCEPTIONS)
    for name, entry in LAYOUT_EXCEPTIONS.items():
        assert set(entry) == {'selector', 'checks', 'why'}, name
        assert entry['selector'] and entry['why'], name
        assert set(entry['checks']) <= set(LAYOUT_CHECKS) - {'measured', 'placement', 'bound'}, name
    assert layout_record.probe_args()['exceptions'] == {
        n: {'selector': e['selector'], 'checks': e['checks']} for n, e in LAYOUT_EXCEPTIONS.items()}


def test_the_owners_presentation_values_are_unset_and_placement_fails_nothing_while_unset():
    assert {name: entry['value'] for name, entry in PRESENTATION_SETTINGS.items()} == {
        'narrow_output_px': None, 'off_center_px': None}
    recorded = record()
    _cell(recorded, 0, 'figure')['placement'].update(narrower_by=480, off_center=-230)
    assert findings(recorded) == []
    rows = layout_record.placements(recorded)
    assert {'state': 'locked#0', 'cell': 'figure', 'index': 1, 'box_width': 508, 'content_width': 308, 'narrower_by': 480,
            'off_center': -230, 'prose_only': False} in rows
    recorded['presentation'] = {'narrow_output_px': None, 'off_center_px': 200}
    assert [(f['kind'], f['state']) for f in findings(recorded)] == [('off_center', 'locked#0')]


def test_the_palette_is_the_pages_own_and_compared_exactly():
    recorded = record()
    _cell(recorded, 0, 'figure')['backgrounds'] = [{'colour': '255,255,254', 'elements': 2, 'area': 4.0,
                                                    'first': 'div.card', 'excepted_by': []}]
    found = findings(recorded)
    assert [(f['kind'], f['cells']) for f in found] == [('off_palette', ['figure'])]
    assert 'rgb(255,255,254) on 2 box(es)' in found[0]['message']


def test_a_record_of_other_bytes_pins_or_schema_is_stale():
    for change in ({'activity_sha256': '1' * 64}, {'notebook_pins': {'marimo': '0.25.3'}},
                   {'schema': 'notebook-layout-record-v0'}):
        broken = {**record(), **change}
        assert [f['kind'] for f in findings(broken)] == ['stale_layout']


def test_the_probe_keys_on_what_the_pinned_marimos_page_has():
    assert layout_probe.marimo_page_problems() == []


# -- the report and the CLI ------------------------------------------------------------------------------------------

def test_the_layout_report_holds_run_and_layout_findings_and_says_it_is_not_acceptance(tmp_path):
    from learnloop.notebook_authoring.layout_check import check_layout

    source = ('import marimo\n\napp = marimo.App()\n\n\n@app.cell\ndef imports():\n    import marimo as mo\n'
              '    return (mo,)\n\n\n@app.cell\ndef figure(mo):\n    mo.md("x")\n    return\n')
    path = tmp_path / 'nb.py'
    path.write_text(source)
    calls = []

    def run(src, *, held, locked_passes, state_seconds):
        calls.append(locked_passes)
        cells = [measured_cell('imports', empty=True), measured_cell('figure', clipped_text=[
            {'el': 'div', 'by': 'div', 'x': 40, 'y': 0, 'rect': [], 'excepted_by': []}])]
        return [{'state': 'locked', 'pass_index': index, 'outcome': 'completed', 'reason': None, 'seconds': 1.0,
                 'released': [], 'session': {}, 'messages': [],
                 'observed': observed(cells) if index == 0 else None} for index in range(locked_passes)]

    with external_report_directory() as out:
        report, summary = check_layout(path, out / 'report', run=run, limits={}, state_seconds=120.0)
        written = json.loads((out / 'report' / 'layout.json').read_text())
    assert calls == [2]
    assert written['scope'] == 'layout' and written['accepted'] is False and written['layout_status'] == 'failed'
    assert written['review_layers_performed'] == ['layout']
    kinds = [f['kind'] for f in written['findings']]
    assert 'text_clipped' in kinds and 'cell_not_run' in kinds  # the fake run's messages ran nothing
    assert written['layout']['presentation'] == {'narrow_output_px': None, 'off_center_px': None}
    assert 'not set by the owner' in summary and 'not acceptance' in summary


def test_the_cli_refuses_a_layout_run_without_a_browser_and_says_how_to_install_it(tmp_path, monkeypatch):
    from learnloop.cli import notebook_browser, notebook_headless
    from learnloop.cli import app

    def no_browser(workdir):
        raise notebook_browser.BrowserUnavailable(
            f"Playwright's Chromium is not in /nowhere. {notebook_browser.install_hint(tmp_path)}")

    def never(*args, **kwargs):
        raise AssertionError('no sandbox may start without a browser')

    monkeypatch.setattr(notebook_browser, 'check_browser', no_browser)
    monkeypatch.setattr(notebook_headless, 'run_headless', never)
    path = tmp_path / 'nb.py'
    path.write_text('import marimo\n\napp = marimo.App()\n')
    with external_report_directory() as out:
        result = CliRunner().invoke(app, ['notebook', 'check', str(path), '--scope', 'layout',
                                          '--out', str(out / 'report')])
        assert not (out / 'report').exists()
    assert result.exit_code == 2
    assert 'Layout refused' in result.output and 'playwright install chromium' in result.output
