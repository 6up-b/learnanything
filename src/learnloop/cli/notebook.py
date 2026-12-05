"""Explicit owner-side artifact checks, with optional dependencies loaded on use."""
from enum import Enum
from pathlib import Path
from typing import Annotated

import typer

notebook_app = typer.Typer(help='Inspect owner-authored notebooks without executing them.')


class Scope(str, Enum):
    structure = 'structure'
    contract = 'contract'
    run = 'run'
    layout = 'layout'


@notebook_app.command('check')
def check(
    path: Annotated[Path, typer.Argument(help='Marimo Python notebook to inspect.')],
    scope: Annotated[Scope, typer.Option('--scope', help='Checks to perform; structure does not imply acceptance.')],
    out: Annotated[Path, typer.Option('--out', help='Explicit report directory outside the checkout; no symlinks.')],
) -> None:
    """Write static findings and a summary. Exit 1 for findings, 2 for refusal."""
    from learnloop.notebook_authoring.check import OutputPathError, check_structure

    try:
        if scope is Scope.contract:
            from learnloop.notebook_authoring.contract_check import check_contract
            report, summary = check_contract(path, out)
        elif scope is Scope.run:
            report, summary = _check_run(path, out)
        elif scope is Scope.layout:
            report, summary = _check_layout(path, out)
        else:
            report, summary = check_structure(path, out)
    except OutputPathError as exc:
        typer.echo(f'Output refused: {exc}', err=True)
        raise typer.Exit(2) from exc
    except (OSError, ValueError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    typer.echo(summary, nl=False)
    raise typer.Exit(1 if report['findings'] else 0)


def _check_run(path: Path, out: Path):
    """The one place the harness meets the runtime: the run check gets the runtime's headless runner, with the
    session caps every notebook gets (the notebooks settings' defaults; no vault is read). A runtime that cannot
    run here is a refusal (exit 2), said before anything starts."""
    from dataclasses import asdict

    from learnloop.config.schema import NotebooksConfig
    from learnloop.notebook_authoring.run_check import check_run
    from learnloop.cli.notebook_headless import STATE_SECONDS, run_headless
    from learnloop.notebook_runtime.sandbox import Limits, RuntimeUnavailable

    limits = Limits.from_config(NotebooksConfig())

    def run(source, *, held, locked_passes, state_seconds):
        try:
            states = run_headless(source, held=held, limits=limits, locked_passes=locked_passes,
                                  state_seconds=state_seconds)
        except RuntimeUnavailable as exc:
            raise ValueError(f'Run refused: {exc}') from exc
        return [asdict(state) for state in states]

    return check_run(path, out, run=run, limits=asdict(limits), state_seconds=STATE_SECONDS)


def _check_layout(path: Path, out: Path):
    """The run check with a browser page as each session's frame, measured by the harness's probe once each state
    settles. A missing browser is a refusal (exit 2) with how to install one, said before any sandbox starts. The
    browser's home, profile and temporary files live in a directory of their own, removed afterwards."""
    import tempfile
    from dataclasses import asdict

    from learnloop.config.schema import NotebooksConfig
    from learnloop.notebook_authoring import layout_probe
    from learnloop.notebook_authoring.layout_check import check_layout
    from learnloop.notebook_authoring.layout_record import MEASURED_PASSES, probe_args
    from learnloop.cli.notebook_browser import BrowserUnavailable, browser_frames, check_browser
    from learnloop.cli.notebook_headless import STATE_SECONDS, run_headless
    from learnloop.notebook_runtime.sandbox import Limits, RuntimeUnavailable

    limits = Limits.from_config(NotebooksConfig())
    with tempfile.TemporaryDirectory(prefix='learnloop-layout-') as scratch:
        workdir = Path(scratch)
        try:
            check_browser(workdir)
        except BrowserUnavailable as exc:
            raise ValueError(f'Layout refused: {exc}') from exc
        open_frame = browser_frames(workdir=workdir, viewport=layout_probe.VIEWPORT, probe=layout_probe.PROBE,
                                    probe_args=probe_args(), passes=MEASURED_PASSES)

        def run(source, *, held, locked_passes, state_seconds):
            try:
                states = run_headless(source, held=held, limits=limits, locked_passes=locked_passes,
                                      state_seconds=state_seconds, open_frame=open_frame)
            except RuntimeUnavailable as exc:
                raise ValueError(f'Run refused: {exc}') from exc
            return [asdict(state) for state in states]

        return check_layout(path, out, run=run, limits=asdict(limits), state_seconds=STATE_SECONDS)
