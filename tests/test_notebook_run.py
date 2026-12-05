"""The run record and its checks, on marimo-shaped message streams (no sandbox): a clean run passes every check,
and the harness self-test holds one deliberate break per check, each of which that check must catch."""
from __future__ import annotations

from copy import deepcopy
import json
import re

import pytest

from learnloop.notebook_authoring import run_record
from learnloop.notebook_authoring.run_record import RUN_CHECKS, build_record, reduce_state, run_findings
from tests.notebook_authoring_helpers import external_report_directory

pytest.importorskip('marimo')

PINS = {'marimo': '0.25.2', 'wigglystuff': '0.6.0'}
LIMITS = {'memory_mib': 2048, 'scratch_mib': 256}
#: (name, depends on, held): ``reveal`` is held and reads ``controls``; ``after`` reads ``reveal``.
CELLS = [('imports', [], False), ('controls', ['0'], False), ('square', ['0', '1'], False),
         ('reveal', ['0', '1'], True), ('after', ['3'], False)]
IDS = ['Hbol', 'MJUe', 'vblA', 'bkHC', 'lEQa']
ARTIFACT = b'# the notebook bytes under review\n'


def structure():
    return [{'id': str(i), 'name': name, 'depends_on': deps, 'options': {'disabled': True} if held else {}}
            for i, (name, deps, held) in enumerate(CELLS)]


def message(op, **data):
    return json.dumps({'op': op, 'data': {'op': op, **data}})


def kernel_ready():
    return message('kernel-ready', cell_ids=IDS, names=[n for n, _, _ in CELLS], codes=['' for _ in CELLS],
                   configs=[{'disabled': held, 'hide_code': False} for _, _, held in CELLS])


def cell_run(index, *, start, ms=5.0, output=('text/markdown', 'shown'), error=None, stdout=''):
    cell = IDS[index]
    rows = [message('cell-op', cell_id=cell, status='queued', timestamp=start),
            message('cell-op', cell_id=cell, status='running', timestamp=start)]
    if stdout:
        rows.append(message('cell-op', cell_id=cell, status=None, timestamp=start,
                            console=[{'channel': 'stdout', 'mimetype': 'text/plain', 'data': stdout}]))
    if error is not None:
        rows.append(message('cell-op', cell_id=cell, status=None, timestamp=start, output={
            'channel': 'marimo-error', 'mimetype': 'application/vnd.marimo+error', 'data': [error]}))
    elif output is not None:
        rows.append(message('cell-op', cell_id=cell, status=None, timestamp=start,
                            output={'channel': 'output', 'mimetype': output[0], 'data': output[1]}))
    rows.append(message('cell-op', cell_id=cell, status='idle', timestamp=start + ms / 1000))
    return rows


def state(name, index, rows, *, released=(), outcome='completed'):
    return {'state': name, 'pass_index': index, 'outcome': outcome, 'reason': None, 'seconds': 1.0,
            'released': list(released), 'session': {'restarts': 0},
            'messages': [(n * 0.01, text) for n, text in enumerate(rows)]}


def locked(index, *, slider_id='aa59'):
    rows = [kernel_ready()]
    rows += cell_run(0, start=100.0, output=('text/plain', ''))
    rows += cell_run(1, start=100.1, output=(
        'text/html', f"<marimo-ui-element object-id='MJUe-0' random-id='{slider_id}'></marimo-ui-element>"))
    rows += cell_run(2, start=100.2, output=('text/markdown', 'square=9'), stdout='hello\n')
    return state('locked', index, rows + [message('completed-run', run_id='r', outcome='succeeded')])


def released():
    rows = cell_run(3, start=200.0, output=('text/markdown', 'revealed=3'))
    rows += cell_run(4, start=200.1, output=('text/markdown', 'after'))
    return state('released', 0, rows + [message('completed-run', run_id='s', outcome='succeeded')],
                 released=['reveal'])


def clean_states():
    return [locked(0), released(), locked(1, slider_id='17b4')]


def record(states=None):
    return build_record(clean_states() if states is None else states, artifact=ARTIFACT, structure=structure(),
                        pins=PINS, limits=LIMITS, state_seconds=120.0)


def findings(recorded):
    return run_findings(recorded, artifact=ARTIFACT, pins=PINS)


def _receipt(recorded, state_index, cell):
    return next(r for r in recorded['states'][state_index]['receipts'] if r['cell'] == cell)


# -- the harness self-test: one deliberate break per check --------------------------------------------------------

def _timed_out(recorded):
    recorded['states'][0]['outcome'] = 'timed_out'


def _held_cell_raises(recorded):
    _receipt(recorded, 1, 'reveal')['errors'] = [{'type': 'exception', 'exception_type': 'KeyError',
                                                   'msg': "'\\\\frac'", 'raising_cell': None}]


def _due_cell_never_ran(recorded):
    _receipt(recorded, 0, 'square').update(ran=False, runs=0, finished=False)


def _cell_left_running(recorded):
    _receipt(recorded, 2, 'square').update(finished=False, status='running')


def _one_locked_pass(recorded):
    del recorded['states'][2]


def _unseeded_draw(recorded):
    _receipt(recorded, 2, 'square')['output']['sha256'] = '0' * 64


def _other_bytes(recorded):
    recorded['activity_sha256'] = '1' * 64


SELF_TEST_BREAKS = {
    'outcomes': _timed_out,
    'errors': _held_cell_raises,
    'due_cells_ran': _due_cell_never_ran,
    'cells_finished': _cell_left_running,
    'coverage': _one_locked_pass,
    'reproducible': _unseeded_draw,
    'bound': _other_bytes,
}


def test_every_check_has_a_deliberate_break():
    assert set(SELF_TEST_BREAKS) == set(RUN_CHECKS)


def test_a_clean_run_passes_every_check():
    assert findings(record()) == []


@pytest.mark.parametrize('check', sorted(SELF_TEST_BREAKS))
def test_each_break_fails_its_check(check):
    broken = deepcopy(record())
    SELF_TEST_BREAKS[check](broken)
    assert check in {finding['check'] for finding in findings(broken)}
    assert RUN_CHECKS[check](broken, {'activity_sha256': record()['activity_sha256'], 'notebook_pins': PINS})


# -- the record ----------------------------------------------------------------------------------------------------

def test_receipts_say_what_ran_where_with_kinds_sizes_and_kernel_time():
    recorded = record()
    first, release = recorded['states'][0], recorded['states'][1]
    square = _receipt(recorded, 0, 'square')
    assert square['ran'] and square['finished'] and square['runs'] == 1 and square['ms'] == 5.0
    assert square['output']['mimetype'] == 'text/markdown' and square['output']['bytes'] == len('square=9')
    assert square['console'] == {'stdout': len('hello\n'), 'stderr': 0}
    # Held, and downstream of held: not due and not run while locked; due and run once released.
    assert [(r['cell'], r['due'], r['ran']) for r in first['receipts'][3:]] == [('reveal', False, False),
                                                                             ('after', False, False)]
    assert [(r['cell'], r['due'], r['ran']) for r in release['receipts'][3:]] == [('reveal', True, True),
                                                                               ('after', True, True)]
    assert release['kernel_cells'] == [n for n, _, _ in CELLS]
    assert 'square=9' not in json.dumps(recorded) and 'hello' not in json.dumps(recorded)
    assert recorded['cells'][3] == {'name': 'reveal', 'held': True, 'behind_held': False}
    assert recorded['cells'][4]['behind_held']


def test_a_cell_below_one_that_raised_is_not_counted_again_as_not_run():
    raised = {'type': 'exception', 'exception_type': 'ValueError', 'msg': 'no', 'raising_cell': None}

    def broken(index):
        rows = [kernel_ready()] + cell_run(0, start=100.0, output=('text/plain', ''))
        rows += cell_run(1, start=100.1, error=raised)  # ``square`` reads ``controls`` and so never runs
        return state('locked', index, rows + [message('completed-run', run_id='r', outcome='succeeded')])

    recorded = record([broken(0), released(), broken(1)])
    assert _receipt(recorded, 0, 'square')['behind_error'] and not _receipt(recorded, 0, 'square')['ran']
    assert sorted({f['check'] for f in findings(recorded)}) == ['errors']
    # Without the raise, the same silence is a cell that did not run.
    _receipt(recorded, 0, 'square')['behind_error'] = False
    assert 'due_cells_ran' in {f['check'] for f in findings(recorded)}
    # A cell marimo refused to run with an error of its own (a name defined twice, a cycle) is the error only.
    _receipt(recorded, 0, 'square')['errors'] = [{'type': 'multiple-defs', 'exception_type': None, 'msg': 'x',
                                                  'raising_cell': None}]
    assert sorted({f['check'] for f in findings(recorded)}) == ['errors']


def test_a_markdown_cell_the_kernel_rendered_without_a_run_is_not_a_cell_not_run():
    # marimo renders a Markdown-only cell at instantiate and never runs it: its output arrives with no run before.
    def rendered(index):
        rows = [kernel_ready(), message('cell-op', cell_id=IDS[2], status='idle', timestamp=100.0,
                                        output={'channel': 'output', 'mimetype': 'text/markdown', 'data': 'prose'})]
        rows += cell_run(0, start=100.0, output=('text/plain', ''))
        rows += cell_run(1, start=100.1, output=('text/html', "<marimo-ui-element object-id='MJUe-0'>"))
        return state('locked', index, rows + [message('completed-run', run_id='r', outcome='succeeded')])

    recorded = record([rendered(0), released(), rendered(1)])
    square = _receipt(recorded, 0, 'square')
    assert square['rendered'] and not square['ran'] and square['output']['mimetype'] == 'text/markdown'
    assert findings(recorded) == []
    # A due cell that neither ran nor was rendered is still one.
    _receipt(recorded, 0, 'square')['rendered'] = False
    assert [f['check'] for f in findings(recorded)] == ['due_cells_ran']
    # And a rendered output that differs between the locked passes is still caught.
    again = record([rendered(0), released(), rendered(1)])
    _receipt(again, 2, 'square')['output']['sha256'] = '0' * 64
    assert [f['check'] for f in findings(again)] == ['reproducible']


def test_marimos_per_run_identifiers_do_not_count_as_a_changed_output():
    a = reduce_state(locked(0, slider_id='one')['messages'])['cells']['MJUe']['output']['sha256']
    b = reduce_state(locked(1, slider_id='two')['messages'])['cells']['MJUe']['output']['sha256']
    assert a == b
    model = [(0.0, message('model-lifecycle', model_id='81f7a2')),
             *[(0.0, text) for text in cell_run(1, start=1.0, output=('text/html', "data-model-id='81f7a2'"))]]
    other = [(0.0, message('model-lifecycle', model_id='0c33e1')),
             *[(0.0, text) for text in cell_run(1, start=1.0, output=('text/html', "data-model-id='0c33e1'"))]]
    assert reduce_state(model)['cells']['MJUe']['output'] == reduce_state(other)['cells']['MJUe']['output']


def test_a_tools_volatile_pattern_is_one_entry_and_taken_out_before_comparing():
    notes = {'SomeChart': {'volatile': r'chart-[0-9a-f]{8}'}, 'mo.md': {'gotcha': 'x'}}
    patterns = run_record.volatile_patterns(notes)
    assert [p.pattern for p in patterns] == [r'chart-[0-9a-f]{8}']
    one = [(0.0, text) for text in cell_run(2, start=1.0, output=('text/html', "<div id='chart-0123abcd'>"))]
    two = [(0.0, text) for text in cell_run(2, start=1.0, output=('text/html', "<div id='chart-89abcdef'>"))]
    assert reduce_state(one)['cells']['vblA']['output'] != reduce_state(two)['cells']['vblA']['output']
    assert (reduce_state(one, volatile=patterns)['cells']['vblA']['output']
            == reduce_state(two, volatile=patterns)['cells']['vblA']['output'])


def test_an_error_is_kept_without_its_traceback_and_mo_stop_is_not_one():
    raised = {'type': 'exception', 'exception_type': 'ZeroDivisionError', 'msg': 'division by zero',
              'raising_cell': None, 'traceback': 'secret frame'}
    seen = reduce_state([(0.0, text) for text in cell_run(2, start=1.0, error=raised)])['cells']['vblA']
    assert seen['errors'] == [{'type': 'exception', 'exception_type': 'ZeroDivisionError',
                               'msg': 'division by zero', 'raising_cell': None}]
    stopped = {'type': 'ancestor-stopped', 'msg': 'waiting for the button', 'raising_cell': 'MJUe'}
    seen = reduce_state([(0.0, text) for text in cell_run(2, start=1.0, error=stopped)])['cells']['vblA']
    assert seen['errors'] == [] and seen['stopped']


def test_a_second_run_replaces_the_first_runs_error():
    raised = {'type': 'exception', 'exception_type': 'NameError', 'msg': 'x', 'raising_cell': None}
    rows = [*cell_run(2, start=1.0, error=raised), *cell_run(2, start=2.0, output=('text/plain', 'ok'))]
    seen = reduce_state([(0.0, text) for text in rows])['cells']['vblA']
    assert seen['errors'] == [] and seen['runs'] == 2 and seen['ms'] == 10.0


def test_a_cell_marimo_names_differently_is_a_coverage_gap():
    states = clean_states()
    states[2]['messages'][0] = (0.0, kernel_ready().replace('"after"', '"renamed"'))
    assert {'coverage_gap'} == {f['kind'] for f in findings(record(states))}


def test_a_held_notebook_without_a_released_state_is_a_coverage_gap():
    states = [locked(0), locked(1)]
    kinds = [(f['kind'], f['cells']) for f in findings(record(states))]
    assert ('coverage_gap', ['reveal']) in kinds


def test_a_run_that_never_started_is_said_once_per_state():
    states = [state('locked', 0, [], outcome='failed_to_start'), state('locked', 1, [], outcome='failed_to_start')]
    found = findings(record(states))
    assert [f['kind'] for f in found if f['check'] == 'outcomes'] == ['run_incomplete', 'run_incomplete']
    assert not [f for f in found if f['check'] == 'coverage' and f['state']]


def test_the_record_names_the_pins_and_a_pin_change_is_a_stale_run():
    recorded = record()
    assert recorded['notebook_pins'] == PINS and recorded['locked_passes'] == 2
    stale = run_findings(recorded, artifact=ARTIFACT, pins={**PINS, 'marimo': '0.26.0'})
    assert [f['kind'] for f in stale] == ['stale_run']


def test_the_installed_marimo_still_sends_the_messages_the_record_reads():
    assert run_record.marimo_message_problems() == []


def test_the_runtime_recognises_a_completed_run():
    from learnloop.notebook_runtime import adapter

    assert adapter.is_completed_run(message('completed-run', run_id='r', outcome='succeeded'))
    assert not adapter.is_completed_run(message('cell-op', cell_id='x', status='idle'))
    assert not adapter.is_completed_run('{"op": "completed-run", ')


# -- the check command and example slices, with a recorded runner -------------------------------------------------

NOTEBOOK = '''import marimo

__generated_with = "0.25.2"
app = marimo.App()


@app.cell
def imports():
    import marimo as mo
    return (mo,)


@app.cell
def controls(mo):
    x = mo.ui.slider(1, 20, value=3)
    x
    return (x,)


@app.cell
def square(mo, x):
    mo.md(f"square={x.value * x.value}")
    return


@app.cell(disabled=True)
def reveal(mo, x):
    mo.md(f"revealed={x.value}")
    return


@app.cell
def after(mo, x):
    mo.md("after")
    return


if __name__ == "__main__":
    app.run()
'''


class Recorded:
    """A runner that returns recorded states and remembers what it was asked."""

    def __init__(self, states):
        self.states = states
        self.calls = []

    def __call__(self, source, **kwargs):
        self.calls.append((source, kwargs))
        return self.states


def test_the_run_check_writes_its_report_and_refuses_an_output_before_running():
    from learnloop.notebook_authoring.check import OutputPathError
    from learnloop.notebook_authoring.run_check import check_run

    states = clean_states()
    # The test notebook's ``after`` reads ``x``, not ``reveal``: in this revision it is due while locked.
    states[0]['messages'][-1:-1] = [(1.0, text) for text in cell_run(4, start=100.3)]
    states[2]['messages'][-1:-1] = [(1.0, text) for text in cell_run(4, start=100.3)]
    states[1]['messages'] = [m for m in states[1]['messages'] if 'lEQa' not in m[1]]
    runner = Recorded(states)
    with external_report_directory() as base:
        source = base / 'activity.py'
        source.write_text(NOTEBOOK)
        report, summary = check_run(source, base / 'report', run=runner, limits=LIMITS, state_seconds=120.0)
        assert report['findings'] == [] and summary.startswith('Run passed')
        written = json.loads((base / 'report' / 'run.json').read_text())
        assert written['run_status'] == 'passed' and written['accepted'] is False
        assert written['review_status'] == 'incomplete' and written['execution_performed'] is True
        assert (base / 'report' / 'run.txt').read_text() == summary
        assert runner.calls == [(NOTEBOOK.encode(), {'held': ['reveal'], 'locked_passes': 2,
                                                     'state_seconds': 120.0})]

        runner.states = [locked(0), locked(1)]
        report, summary = check_run(source, base / 'again', run=runner, limits=LIMITS, state_seconds=120.0)
        assert report['run_status'] == 'failed' and '[coverage_gap]' in summary

        with pytest.raises(OutputPathError):
            check_run(source, base / 'report', run=runner, limits=LIMITS, state_seconds=120.0)
        assert len(runner.calls) == 2


def test_an_example_slice_is_executed_as_a_notebook_of_its_own():
    from learnloop.notebook_authoring.run_check import example_source, execute_example

    row = {'id': 'demo@1#2', 'execution': 'pending', 'render': 'pending',
           'ancestors': [{'id': '0', 'code': 'import marimo as mo'}, {'id': '2', 'code': 'mo.md("hi")'}]}
    source = example_source(row)
    assert 'def slice_0' in source and 'def slice_2' in source

    def run(source, **kwargs):
        rows = [message('kernel-ready', cell_ids=IDS[:2], names=['slice_0', 'slice_2'], codes=['', ''],
                        configs=[{}, {}]), *cell_run(0, start=1.0), *cell_run(1, start=1.1),
                message('completed-run', run_id='r', outcome='succeeded')]
        return [state('locked', 0, rows), state('locked', 1, rows)]

    done = execute_example(row, run=run, limits=LIMITS, state_seconds=120.0)
    assert done['execution'] == 'passed' and done['render'] == 'pending'
    assert re.fullmatch('[0-9a-f]{64}', done['execution_receipt']['activity_sha256'])
    failed = execute_example({**row, 'ancestors': [{'id': '0', 'code': 'x = 1'}, {'id': '1', 'code': 'x = 2'}]},
                             run=run, limits=LIMITS, state_seconds=120.0)
    assert failed['execution'] == 'failed'
