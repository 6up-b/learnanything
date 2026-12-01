"""The run check against a real sandbox: the tracked sample notebooks end to end through the CLI, an error behind a
gate, a cell past its budget, a server that dies mid-run, an unseeded draw, and an installed example slice. Every
session is a sandboxed marimo server of the notebook runtime, joined headlessly through its frame proxy. Skipped
where bubblewrap, a user manager or the notebook extra is missing."""
from __future__ import annotations

from dataclasses import asdict
import json
import os

import pytest
from typer.testing import CliRunner

from learnloop.notebook_runtime.sandbox import missing_requirements
from tests.notebook_authoring_helpers import external_report_directory
from tests.notebook_runtime_helpers import LESSON_NOTEBOOK, LIMITS, SYNTHETIC_NOTEBOOK

pytestmark = [pytest.mark.notebook_sandbox,
              pytest.mark.skipif(bool(missing_requirements()), reason="; ".join(missing_requirements()) or "ok")]

RECORD_LIMITS = {'memory_mib': LIMITS.memory_mib, 'scratch_mib': LIMITS.scratch_mib}


class Spawned:
    """The sandbox backend, remembering each server it spawned (to show none outlives the run)."""

    def __init__(self):
        from learnloop.notebook_runtime.sandbox import scope_available
        from learnloop.notebook_runtime.supervisor import SandboxBackend

        backend = self
        self.groups: list[int] = []

        class Backend(SandboxBackend):
            async def spawn(self, session):
                process = await super().spawn(session)
                backend.groups.append(process.pid)
                return process

        self.backend = Backend(scoped=scope_available())

    def runtime(self, base):
        from learnloop.notebook_runtime.runtime import NotebookRuntime

        return NotebookRuntime(base_dir=base, backend=self.backend)

    def alive(self) -> list[int]:
        left = []
        for group in self.groups:
            try:
                os.killpg(group, 0)
            except ProcessLookupError:
                continue
            left.append(group)
        return left


def run_once(source: str, *, state_seconds: float = 60.0, spawned: Spawned | None = None):
    from learnloop.notebook_authoring.run_check import record_run
    from learnloop.cli.notebook_headless import run_headless

    def run(data, *, held, locked_passes, state_seconds):
        return [asdict(state) for state in run_headless(
            data, held=held, limits=LIMITS, locked_passes=locked_passes, state_seconds=state_seconds,
            make_runtime=spawned.runtime if spawned is not None else None)]

    return record_run(source.encode(), run=run, limits=RECORD_LIMITS, state_seconds=state_seconds)


def notebook(*cells: str, held: tuple[int, ...] = ()) -> str:
    parts = ['import marimo', '', '__generated_with = "0.25.2"', 'app = marimo.App()', '']
    for index, code in enumerate(cells):
        parts += ['', '@app.cell(disabled=True)' if index in held else '@app.cell', f'def cell_{index}():',
                  *(f'    {line}' for line in code.splitlines()), '    return', '']
    return '\n'.join(parts + ['', 'if __name__ == "__main__":', '    app.run()', ''])


def kinds(result):
    return sorted({(finding['kind'], finding['state']) for finding in result['findings']})


def test_the_tracked_sample_notebooks_run_clean_end_to_end_through_the_cli():
    from learnloop.cli import app

    with external_report_directory() as base:
        for name, source in (('synthetic', SYNTHETIC_NOTEBOOK), ('lesson', LESSON_NOTEBOOK)):
            path = base / f'{name}.py'
            path.write_text(source)
            result = CliRunner().invoke(app, ['notebook', 'check', str(path), '--scope', 'run',
                                              '--out', str(base / f'{name}-report')])
            assert result.exit_code == 0, result.output
            report = json.loads((base / f'{name}-report' / 'run.json').read_text())
            states = {f"{s['state']}#{s['pass']}": s for s in report['record']['states']}
            assert list(states) == ['locked#0', 'released#0', 'locked#1']
            assert all(state['outcome'] == 'completed' for state in states.values())
            held = {cell['name'] for cell in report['record']['cells'] if cell['held']}
            for receipt in states['locked#0']['receipts']:
                assert receipt['ran'] is (receipt['cell'] not in held), receipt
                assert receipt['errors'] == []
            ran_released = {r['cell'] for r in states['released#0']['receipts'] if r['ran']}
            assert held <= ran_released
            square = next(r for r in states['locked#0']['receipts'] if r['cell'] in ('square', 'echo'))
            assert square['output']['mimetype'] == 'text/markdown' and square['output']['bytes'] > 0
            assert square['ms'] is not None and states['locked#0']['session']['restarts'] == 0


def test_an_error_behind_a_gate_is_found_once_the_gate_is_released():
    # The prototype's crash: braces in LaTeX passed through ``mo.md(...).batch()``, in a held cell.
    source = notebook('import marimo as mo', 'x = 2\nmo.md(f"x={x}")',
                      r'mo.md(r"$\frac{a}{b}$ is {value}").batch(value=mo.md("shown"))', held=(2,))
    result = run_once(source)
    assert kinds(result) == [('cell_error', 'released#0')]
    error = result['findings'][0]
    assert error['cells'] == ['cell_2'] and error['errors'][0]['type'] == 'exception'


def test_a_cell_past_its_budget_is_unfinished_and_its_server_stopped():
    spawned = Spawned()
    result = run_once(notebook('import time\ntime.sleep(300)', 'y = 1'), state_seconds=4.0, spawned=spawned)
    assert ('run_incomplete', 'locked#0') in kinds(result) and ('cell_unfinished', 'locked#0') in kinds(result)
    states = result['record']['states']
    assert [s['outcome'] for s in states] == ['timed_out', 'timed_out']
    assert len(spawned.groups) == 2 and spawned.alive() == []


def test_a_server_that_dies_mid_run_is_a_crash_and_nothing_is_left_running():
    spawned = Spawned()
    result = run_once(notebook('import os, signal\nos.kill(os.getppid(), signal.SIGKILL)', 'z = 1'),
                      spawned=spawned)
    states = result['record']['states']
    assert [s['outcome'] for s in states] == ['crashed', 'crashed']
    assert ('run_incomplete', 'locked#0') in kinds(result)
    assert spawned.groups and spawned.alive() == []
    # A kernel that exits is the same outcome, and marimo's own word for it is kept.
    result = run_once(notebook('import os\nos._exit(3)', 'z = 1'), spawned=spawned)
    states = result['record']['states']
    assert [s['outcome'] for s in states] == ['crashed', 'crashed']
    assert any('exit' in notice['description'] for notice in states[0]['notices'])
    assert spawned.alive() == []


def test_an_unseeded_draw_is_not_reproducible_and_a_seeded_one_is():
    unseeded = run_once(notebook('import random\nrandom.random()'))
    assert kinds(unseeded) == [('not_reproducible', 'locked#1')]
    seeded = run_once(notebook('import random\nrandom.Random(7).random()'))
    assert seeded['findings'] == []


def test_a_widget_example_slice_from_the_installed_toolbox_executes():
    from learnloop.notebook_authoring.catalog import Catalog
    from learnloop.notebook_authoring.run_check import execute_example
    from learnloop.cli.notebook_headless import run_headless

    catalog = Catalog()
    row = catalog.examples[min(id_ for id_, row in catalog.examples.items() if row['tools'] == ['Slider2D'])]
    assert row['execution'] == 'pending'

    def run(data, *, held, locked_passes, state_seconds):
        return [asdict(state) for state in run_headless(data, held=held, limits=LIMITS,
                                                        locked_passes=locked_passes, state_seconds=state_seconds)]

    done = execute_example(row, run=run, limits=RECORD_LIMITS, state_seconds=60.0)
    assert done['execution'] == 'passed', done['execution_receipt']
    assert done['render'] == 'pending'
