"""A recorded sandboxed run of one notebook revision, and the checks that read it.

The record is data: what marimo said, state by state, reduced to per-cell receipts (whether the cell ran, how often,
whether it finished, its errors, its output's kind, size and digest, its console sizes, its time by the kernel's own
clock). It holds no output text and no message, only digests and sizes, and it names the artifact bytes and the
pins it ran on, so a later stage can tell a stale run from a current one.

Each check is a pure function over a record (and the artifact facts it is compared with) in :data:`RUN_CHECKS`; a
new check is one entry there plus a deliberate break in the harness self-test (``tests/test_notebook_run.py``),
which fails the build when a check has none. The checks find disagreements between what the notebook declares and
what ran; none limits what an author may build (no output size, run time or widget is refused here).
"""
from __future__ import annotations

from hashlib import sha256
import json
import re
from collections.abc import Callable, Iterable, Sequence
from typing import Any

SCHEMA = 'notebook-run-record-v1'
LOCKED, RELEASED, COMPLETED = 'locked', 'released', 'completed'
#: How many locked passes a record needs: two runs of the same revision in fresh sessions, so a cell whose output
#: changes between them (an unseeded draw, a clock) is seen (same-seed reproducibility).
LOCKED_PASSES = 2

# -- marimo's WebSocket messages, as the pinned marimo sends them (checked by ``marimo_message_problems``) ----------
KERNEL_READY_OP = 'kernel-ready'
CELL_OP = 'cell-op'
COMPLETED_RUN_OP = 'completed-run'
MODEL_LIFECYCLE_OP = 'model-lifecycle'
#: What marimo's server tells the page about the session itself ("Kernel stopped" with its exit code, say).
BANNER_OP = 'banner'
ERROR_MIMETYPE = 'application/vnd.marimo+error'
#: The error marimo shows below a cell that ``mo.stop`` halted: control flow the author chose, not a failure.
STOPPED_ERROR = 'ancestor-stopped'
BUSY_STATUSES = frozenset({'queued', 'running'})
#: Per-render identifiers marimo writes into a UI element's HTML; they differ on every run of the same code.
_RANDOM_ID = re.compile(r"random-id='[^']*'")
#: The longest error message kept in a receipt (a traceback is not kept at all: it is the author's to rerun).
ERROR_MESSAGE_CHARS = 500


def _load(message: str) -> tuple[str | None, dict[str, Any]]:
    try:
        data = json.loads(message)
    except ValueError:
        return None, {}
    if not isinstance(data, dict):
        return None, {}
    body = data.get('data', data)
    return data.get('op'), body if isinstance(body, dict) else {}


def _normalized(data: Any, model_ids: dict[str, str], volatile: Sequence[re.Pattern[str]]) -> str:
    text = data if isinstance(data, str) else json.dumps(data, sort_keys=True, default=str)
    text = _RANDOM_ID.sub("random-id=''", text)
    for model_id, placeholder in model_ids.items():
        text = text.replace(model_id, placeholder)
    for pattern in volatile:
        text = pattern.sub('', text)
    return text


def _errors(output: dict[str, Any]) -> list[dict[str, Any]]:
    data = output.get('data')
    rows = data if isinstance(data, list) else [data]
    return [{'type': str(row.get('type')), 'exception_type': row.get('exception_type'),
             'msg': str(row.get('msg') or '')[:ERROR_MESSAGE_CHARS], 'raising_cell': row.get('raising_cell')}
            for row in rows if isinstance(row, dict)]


def reduce_state(messages: Iterable[tuple[float, str]], *,
                 volatile: Sequence[re.Pattern[str]] = ()) -> dict[str, Any]:
    """One state's messages to per-cell observations keyed by marimo's cell id, with the cells marimo reported."""

    kernel: list[dict[str, Any]] | None = None
    cells: dict[str, dict[str, Any]] = {}
    started: dict[str, float] = {}
    model_ids: dict[str, str] = {}
    notices: list[dict[str, str]] = []
    completed_runs = count = size = 0
    for _seconds, message in messages:
        count += 1
        size += len(message.encode('utf-8'))
        op, body = _load(message)
        if op == KERNEL_READY_OP:
            ids, names = list(body.get('cell_ids') or []), list(body.get('names') or [])
            # Untrusted input (the sandbox writes it): short lists pair what they can, never raise.
            configs = list(body.get('configs') or []) + [None] * len(ids)
            kernel = [{'id': str(cell_id), 'name': str(name),
                       'held': bool(isinstance(config, dict) and config.get('disabled'))}
                      for cell_id, name, config in zip(ids, names, configs, strict=False)]
        elif op == COMPLETED_RUN_OP:
            completed_runs += 1
        elif op == BANNER_OP:
            notices.append({'title': str(body.get('title') or '')[:ERROR_MESSAGE_CHARS],
                            'description': str(body.get('description') or '')[:ERROR_MESSAGE_CHARS]})
        elif op == MODEL_LIFECYCLE_OP and isinstance(body.get('model_id'), str):
            model_ids.setdefault(body['model_id'], f'model-{len(model_ids)}')
        elif op == CELL_OP and isinstance(body.get('cell_id'), str):
            cell = cells.setdefault(body['cell_id'], {'ran': False, 'runs': 0, 'finished': False, 'status': None,
                                                      'ms': None, 'errors': [], 'stopped': False, 'output': None,
                                                      'rendered': False, 'console': {'stdout': 0, 'stderr': 0}})
            status, stamp = body.get('status'), body.get('timestamp')
            if status == 'running':
                cell.update(ran=True, runs=cell['runs'] + 1, finished=False, errors=[], stopped=False, output=None,
                            console={'stdout': 0, 'stderr': 0})
                if isinstance(stamp, (int, float)):
                    started[body['cell_id']] = float(stamp)
            elif status is not None and status not in BUSY_STATUSES and cell['ran']:
                cell['finished'] = True
                if isinstance(stamp, (int, float)) and body['cell_id'] in started:
                    cell['ms'] = round((cell['ms'] or 0.0) + max(0.0, stamp - started.pop(body['cell_id'])) * 1000, 1)
            if status is not None:
                cell['status'] = status
            output = body.get('output')
            if isinstance(output, dict) and output.get('mimetype') is not None:
                if not cell['ran'] and output.get('mimetype') != ERROR_MIMETYPE:
                    # marimo's kernel renders a cell that is only Markdown itself when the notebook is
                    # instantiated, and never runs it: the output arrives with no run before it.
                    cell['rendered'] = True
                if output.get('mimetype') == ERROR_MIMETYPE:
                    errors = _errors(output)
                    cell['stopped'] = any(error['type'] == STOPPED_ERROR for error in errors)
                    cell['errors'] = [error for error in errors if error['type'] != STOPPED_ERROR]
                raw = output.get('data')
                cell['output'] = {
                    'mimetype': str(output['mimetype']), 'channel': output.get('channel'),
                    'bytes': len((raw if isinstance(raw, str) else json.dumps(raw, default=str)).encode('utf-8')),
                    'sha256': sha256(_normalized(raw, model_ids, volatile).encode('utf-8')).hexdigest()}
            console = body.get('console')
            for line in console if isinstance(console, list) else [console] if isinstance(console, dict) else []:
                if isinstance(line, dict) and line.get('channel') in ('stdout', 'stderr'):
                    data = line.get('data')
                    cell['console'][line['channel']] += len(str(data if data is not None else '').encode('utf-8'))
    return {'kernel_cells': kernel, 'cells': cells, 'completed_runs': completed_runs, 'notices': notices,
            'messages': count, 'message_bytes': size}


def _descendants(structure: list[dict[str, Any]], roots: set[str]) -> set[str]:
    """Cell ids (the parser's) downstream of ``roots`` in marimo's dataflow graph, roots excluded."""

    children: dict[str, set[str]] = {}
    for cell in structure:
        for parent in cell['depends_on']:
            children.setdefault(parent, set()).add(cell['id'])
    found: set[str] = set()
    pending = [child for root in roots for child in children.get(root, ())]
    while pending:
        cell_id = pending.pop()
        if cell_id not in found:
            found.add(cell_id)
            pending.extend(children.get(cell_id, ()))
    return found


def build_record(states: Sequence[dict[str, Any]], *, artifact: bytes, structure: list[dict[str, Any]],
                 pins: dict[str, str], limits: dict[str, Any], state_seconds: float,
                 volatile: Sequence[re.Pattern[str]] = ()) -> dict[str, Any]:
    """The record of a run: ``states`` as the headless runner returns them (as mappings), joined with the
    artifact's parsed cells (``structure``: the static parser's cells, in file order) so each receipt names its cell
    and says whether it was due
    to run in that state."""

    held = {cell['id'] for cell in structure if cell.get('options', {}).get('disabled')}
    behind = _descendants(structure, held)
    cells = [{'name': cell['name'], 'held': cell['id'] in held, 'behind_held': cell['id'] in behind}
             for cell in structure]
    rows = []
    session_cells: dict[int, list[dict[str, Any]]] = {}
    for state in states:
        reduced = reduce_state(state.get('messages') or (), volatile=volatile)
        # marimo names the cells once per session, when the frame joins; a release later in the same session
        # reads them from there.
        if reduced['kernel_cells'] is not None:
            session_cells[state['pass_index']] = reduced['kernel_cells']
        kernel = session_cells.get(state['pass_index'], []) if state['state'] == RELEASED else (
            reduced['kernel_cells'] or [])
        if state['state'] == RELEASED:
            # Released: the held cells and everything downstream of them run again; nothing else does.
            released_ids = {cell['id'] for cell in structure if cell['name'] in set(state.get('released') or ())}
            due = released_ids | _descendants(structure, released_ids)
        else:
            due = {cell['id'] for cell in structure} - held - behind
        receipts = []
        for index, cell in enumerate(structure):
            marimo_id = kernel[index]['id'] if index < len(kernel) else None
            seen = reduced['cells'].get(marimo_id) if marimo_id is not None else None
            receipts.append({'index': index, 'cell': cell['name'], 'due': cell['id'] in due,
                             **(seen or {'ran': False, 'runs': 0, 'finished': False, 'status': None, 'ms': None,
                                         'errors': [], 'stopped': False, 'output': None, 'rendered': False,
                                         'console': {'stdout': 0, 'stderr': 0}})})
        # marimo does not run what reads a cell that raised; the raise is the finding, the cells below it are not.
        raised = {structure[r['index']]['id'] for r in receipts if r['errors']}
        below = _descendants(structure, raised)
        for receipt in receipts:
            receipt['behind_error'] = structure[receipt['index']]['id'] in below
        rows.append({'state': state['state'], 'pass': state['pass_index'], 'outcome': state['outcome'],
                     'reason': state.get('reason'), 'seconds': state.get('seconds'),
                     'released': list(state.get('released') or ()), 'session': dict(state.get('session') or {}),
                     'kernel_cells': [cell['name'] for cell in kernel], 'completed_runs': reduced['completed_runs'],
                     'notices': reduced['notices'],
                     'messages': reduced['messages'], 'message_bytes': reduced['message_bytes'],
                     'receipts': receipts})
    return {'schema': SCHEMA, 'activity_sha256': sha256(artifact).hexdigest(), 'notebook_pins': dict(pins),
            'limits': dict(limits), 'state_seconds': state_seconds, 'locked_passes': LOCKED_PASSES,
            'cells': cells, 'states': rows}


# -- the checks ------------------------------------------------------------------------------------------------------

Finding = dict[str, Any]


def _finding(kind: str, message: str, *, cells: Sequence[str] = (), state: str | None = None,
             **extra: Any) -> Finding:
    return {'kind': kind, 'cells': list(cells), 'state': state, 'message': message, **extra}


def _label(state: dict[str, Any]) -> str:
    return f"{state['state']}#{state['pass']}"


def check_outcomes(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]:
    """Every recorded state finished: none timed out, crashed, failed to start or was refused."""

    return [_finding('run_incomplete', f"The {_label(s)} state ended {s['outcome']}: {s['reason'] or 'no reason'}.",
                     state=_label(s)) for s in record['states'] if s['outcome'] != COMPLETED]


def check_errors(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]:
    """No cell's last run ended in an error (``mo.stop`` is not one), in any state: held cells included."""

    return [_finding('cell_error', f"Cell {r['cell']} raised in the {_label(s)} state: "
                     + '; '.join(f"{e['exception_type'] or e['type']}: {e['msg']}" for e in r['errors']),
                     cells=[r['cell']], state=_label(s), errors=r['errors'])
            for s in record['states'] for r in s['receipts'] if r['errors']]


def check_due_cells_ran(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]:
    """Every cell due in a state ran there (not held, not downstream of a held cell; in the released state, the
    released cells and their dependents), or, for a Markdown-only cell, was rendered by the kernel without a run.
    A cell marimo refused to run with an error (a name defined twice, a cycle), or downstream of one that raised,
    is not counted again: the error is the ``errors`` check's."""

    return [_finding('cell_not_run', f"Cell {r['cell']} was due to run in the {_label(s)} state and did not.",
                     cells=[r['cell']], state=_label(s))
            for s in record['states'] for r in s['receipts']
            if r['due'] and not r['ran'] and not r['errors'] and not r.get('rendered') and not r.get('behind_error')]


def check_cells_finished(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]:
    """Every cell that started a run finished it."""

    return [_finding('cell_unfinished', f"Cell {r['cell']} started in the {_label(s)} state and never finished.",
                     cells=[r['cell']], state=_label(s))
            for s in record['states'] for r in s['receipts'] if r['ran'] and not r['finished']]


def check_coverage(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]:
    """The record covers what the revision owes: ``LOCKED_PASSES`` locked states, a released state when any cell is
    held, and in each state a receipt for every cell marimo reported under the names the parser reads."""

    findings = []
    names = [cell['name'] for cell in record['cells']]
    locked = sum(1 for s in record['states'] if s['state'] == LOCKED)
    if locked < LOCKED_PASSES:
        findings.append(_finding('coverage_gap', f'{locked} locked passes recorded; {LOCKED_PASSES} are owed.'))
    held = [cell['name'] for cell in record['cells'] if cell['held']]
    released = [s for s in record['states'] if s['state'] == RELEASED]
    if held and not any(set(held) <= set(s['released']) for s in released):
        findings.append(_finding('coverage_gap', 'No recorded state released every held cell: '
                                 + ', '.join(held) + '.', cells=held))
    for s in record['states']:
        if s['outcome'] == 'failed_to_start':
            continue
        if s['kernel_cells'] != names or [r['cell'] for r in s['receipts']] != names:
            findings.append(_finding('coverage_gap', f"The {_label(s)} state ran cells {s['kernel_cells']}, not the "
                                     f"revision's {names}.", state=_label(s)))
    return findings


def check_reproducible(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]:
    """Each cell's output is the same in every locked pass (marimo's own per-run identifiers, and any pattern a
    tool's entry declares ``volatile``, are taken out first)."""

    passes = [s for s in record['states'] if s['state'] == LOCKED and s['outcome'] == COMPLETED]
    findings = []
    for other in passes[1:]:
        for first, again in zip(passes[0]['receipts'], other['receipts'], strict=False):
            if (not ((first['finished'] or first.get('rendered')) and (again['finished'] or again.get('rendered')))
                    or first['errors'] or again['errors']):
                continue
            if (first['output'] or {}).get('sha256') != (again['output'] or {}).get('sha256'):
                findings.append(_finding('not_reproducible', f"Cell {first['cell']} showed different output in "
                                         f"locked passes {passes[0]['pass']} and {other['pass']}.",
                                         cells=[first['cell']], state=_label(other)))
    return findings


def check_bound(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]:
    """The record is of this artifact's bytes on the pins installed now; anything else is a stale run."""

    findings = []
    if record.get('schema') != SCHEMA:
        findings.append(_finding('stale_run', f"The record's schema is {record.get('schema')!r}, not {SCHEMA}."))
    if record.get('activity_sha256') != context['activity_sha256']:
        findings.append(_finding('stale_run', 'The record is of other notebook bytes than the artifact under review.'))
    if record.get('notebook_pins') != context['notebook_pins']:
        findings.append(_finding('stale_run', 'The record ran on other notebook pins than the installed ones.'))
    return findings


#: Every check a recorded run passes through: one entry each, and one deliberate break each in the self-test.
RUN_CHECKS: dict[str, Callable[[dict[str, Any], dict[str, Any]], list[Finding]]] = {
    'outcomes': check_outcomes,
    'errors': check_errors,
    'due_cells_ran': check_due_cells_ran,
    'cells_finished': check_cells_finished,
    'coverage': check_coverage,
    'reproducible': check_reproducible,
    'bound': check_bound,
}


def run_findings(record: dict[str, Any], *, artifact: bytes, pins: dict[str, str]) -> list[Finding]:
    context = {'activity_sha256': sha256(artifact).hexdigest(), 'notebook_pins': dict(pins)}
    findings = []
    for name, check in RUN_CHECKS.items():
        findings.extend({**finding, 'check': name} for finding in check(record, context))
    return findings


def volatile_patterns(tool_notes: dict[str, dict[str, Any]]) -> list[re.Pattern[str]]:
    """The ``volatile`` patterns tool entries declare: per-run identifiers a tool writes into its output."""

    return [re.compile(note['volatile']) for _name, note in sorted(tool_notes.items()) if note.get('volatile')]


def marimo_message_problems() -> list[str]:
    """Every marimo message fact above that the installed marimo no longer has; empty when all hold."""

    import importlib

    problems = []
    try:
        notification = importlib.import_module('marimo._messaging.notification')
        errors = importlib.import_module('marimo._messaging.errors')
    except ImportError as exc:
        return [f'a marimo module the run record reads is gone: {exc}']
    for name, op, fields in (('KernelReadyNotification', KERNEL_READY_OP, ('cell_ids', 'names', 'configs')),
                             ('BannerNotification', BANNER_OP, ('title', 'description')),
                             ('CellNotification', CELL_OP, ('cell_id', 'output', 'console', 'status', 'timestamp')),
                             ('CompletedRunNotification', COMPLETED_RUN_OP, ('run_id',)),
                             ('ModelLifecycleNotification', MODEL_LIFECYCLE_OP, ('model_id',))):
        struct = getattr(notification, name, None)
        if struct is None or getattr(getattr(struct, '__struct_config__', None), 'tag', None) != op:
            problems.append(f'the {op!r} message is gone')
        elif not set(fields) <= set(getattr(struct, '__struct_fields__', ())):
            problems.append(f'the {op!r} message no longer has {fields}')
    stopped = getattr(errors, 'MarimoAncestorStoppedError', None)
    if stopped is None or getattr(getattr(stopped, '__struct_config__', None), 'tag', None) != STOPPED_ERROR:
        problems.append(f'mo.stop no longer shows the {STOPPED_ERROR!r} error')
    raised = getattr(errors, 'MarimoExceptionRaisedError', None)
    if raised is None or not {'msg', 'exception_type'} <= set(getattr(raised, '__struct_fields__', ())):
        problems.append('a raised exception no longer carries msg and exception_type')
    import typing

    mimetypes = importlib.import_module('marimo._messaging.mimetypes')
    if ERROR_MIMETYPE not in typing.get_args(getattr(mimetypes, 'KnownMimeType', None)):
        problems.append(f'errors are no longer shown as {ERROR_MIMETYPE}')
    return problems
