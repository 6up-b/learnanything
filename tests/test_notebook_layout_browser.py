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


# -- the review's fix round -----------------------------------------------------------------------------------------

#: ICE gathering against a STUN and a TURN-over-TCP server on loopback: what model-written widget code could do to
#: send traffic Playwright's router never sees.
_GATHER = ("async function gather(port){const C=window.RTCPeerConnection||window.webkitRTCPeerConnection;"
           "if(!C)return 'no RTCPeerConnection';const pc=new C({iceServers:[{urls:'stun:127.0.0.1:'+port},"
           "{urls:'turn:127.0.0.1:'+port+'?transport=tcp',username:'u',credential:'p'}]});"
           "pc.createDataChannel('x');let n=0;pc.onicecandidate=e=>{if(e.candidate)n++};"
           "await pc.setLocalDescription(await pc.createOffer());await new Promise(r=>setTimeout(r,2000));"
           "pc.close();return 'candidates '+n;}")
_IN_A_FRAME = r'''async ([port, how]) => {
  const results = {top: await gather(port)};
  const inFrame = (how) => new Promise(done => {
    const frame = document.createElement('iframe');
    const answer = e => { if (e.source === frame.contentWindow) { removeEventListener('message', answer); done(e.data); } };
    addEventListener('message', answer);
    const code = `<script>${gather.toString()};gather(${port}).then(r => parent.postMessage(r, '*'))<\/script>`;
    if (how === 'srcdoc') frame.srcdoc = code;
    if (how === 'data') frame.src = 'data:text/html,' + encodeURIComponent(code);
    if (how === 'blob') frame.src = URL.createObjectURL(new Blob([code], {type: 'text/html'}));
    document.body.appendChild(frame);
    setTimeout(() => done('no answer'), 6000);
  });
  results.frame = await inFrame(how);
  const blank = document.createElement('iframe');
  document.body.appendChild(blank);
  results.blank = typeof blank.contentWindow.RTCPeerConnection;
  return results;
}'''


def test_no_frame_of_the_page_can_start_webrtc_and_nothing_reaches_a_loopback_listener(browser_workdir):
    import socket

    from learnloop.cli.notebook_browser import browser_context

    # One port number free for both UDP and TCP: the kernel hands out a free UDP port, and another process (a
    # parallel test worker) may hold that number for TCP, so take another until both bind.
    for _ in range(50):
        udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp.bind(('127.0.0.1', 0))
        port = udp.getsockname()[1]
        tcp = socket.socket()
        try:
            tcp.bind(('127.0.0.1', port))
        except OSError:
            udp.close()
            tcp.close()
            continue
        break
    else:
        raise AssertionError('no port free for both UDP and TCP')
    udp.setblocking(False)
    tcp.listen()
    tcp.setblocking(False)

    async def go():
        results = {}
        async with browser_context(browser_workdir, layout_probe.VIEWPORT) as context:
            # A page per kind of frame: the headless shell's renderer crashed running all of them in one page,
            # with or without the WebRTC removal.
            for how in ('srcdoc', 'data', 'blob'):
                page = await context.new_page()
                await page.set_content(f'<script>{_GATHER}</script><p>a widget</p>')
                results[how] = await page.evaluate(_IN_A_FRAME, [port, how])
                await page.close()
        return results

    try:
        results = asyncio.run(go())
        received = []
        try:
            received.append(udp.recvfrom(2048))
        except BlockingIOError:
            pass
        try:
            received.append(tcp.accept())
        except BlockingIOError:
            pass
    finally:
        udp.close()
        tcp.close()
    none = 'no RTCPeerConnection'
    assert results == {how: {'top': none, 'frame': none, 'blank': 'undefined'} for how in ('srcdoc', 'data', 'blob')}
    assert received == []


def _layout(observed, names):
    run_record = {'activity_sha256': sha256(SOURCE).hexdigest(), 'notebook_pins': PINS,
                  'cells': [{'name': name} for name in names]}
    return build_layout([{'state': 'locked', 'pass_index': 0, 'outcome': 'completed', 'observed': observed}],
                        run_record)


def test_a_real_finding_behind_more_covered_candidates_than_the_cap_is_still_found(browser_workdir):
    cap = layout_probe.CANDIDATES_PER_KIND
    steps = ''.join(f'<div style="position:relative;height:30px">'
                    f'<div class="formula-animation__slot" style="opacity: 0.35; position:absolute; top:0">step {i}</div>'
                    f'<div class="formula-animation__slot" style="opacity: 1; position:absolute; top:3px; left:6px">'
                    f'shown {i}</div></div>' for i in range(cap + 5))
    real = ('<div style="position:relative;height:30px"><span style="position:absolute;left:0;top:0">one label</span>'
            '<span style="position:absolute;left:12px;top:2px">other label</span></div>')
    colours = ''.join(f'--c{i}: rgb({i}, {i}, {i});' for i in range(cap + 5))
    boxes = ''.join(f'<div style="background: var(--c{i}); height: 2px"></div>' for i in range(cap + 5))
    palette = f'<style>:root {{ {colours} }}</style>{boxes}<div style="background: rgb(255, 0, 255)">off</div>'
    cells = {'many_covered_then_real': steps + real, 'many_in_palette_then_off': palette}
    recorded = _layout(measure(browser_workdir, cells), list(cells))
    found = {(f['check'], f['cells'][0]) for f in layout_findings(recorded, artifact=SOURCE, pins=PINS)}
    assert ('layout.overlap', 'many_covered_then_real') in found
    assert ('layout.palette', 'many_in_palette_then_off') in found
    covered = [row for row in excepted(recorded) if row['cell'] == 'many_covered_then_real']
    assert covered and all(row['check'] == 'overlap' for row in covered)


def test_a_page_that_never_settles_is_measured_as_unsettled_within_its_budget(browser_workdir):
    import time

    from learnloop.cli.notebook_browser import browser_context, measure_page, settle

    async def go():
        async with browser_context(browser_workdir, layout_probe.VIEWPORT) as context:
            page = await context.new_page()
            # A face whose file never arrives: the page's fonts are never ready.
            await page.route('**/never.woff2', lambda route: asyncio.Event().wait())
            font = ('<style>@font-face { font-family: Never; src: url(http://127.0.0.1:9/never.woff2); }'
                    'p { font-family: Never; }</style>')
            await page.set_content(static_page({'waiting': font + '<p>text set in a face that never loads</p>'}),
                                   wait_until='domcontentloaded')
            began = time.monotonic()
            measured = await measure_page(page, layout_probe.PROBE, probe_args(), lambda: settle(page, 1.0))
            return measured, time.monotonic() - began

    measured, seconds = asyncio.run(go())
    assert seconds < 10
    recorded = _layout(measured, ['waiting'])
    assert [f['kind'] for f in layout_findings(recorded, artifact=SOURCE, pins=PINS)] == ['layout_incomplete']


def test_a_measurement_that_never_returns_is_an_error_within_the_hosts_deadline(browser_workdir):
    import time

    from learnloop.cli.notebook_browser import browser_context, measure_within, settle

    async def go():
        async with browser_context(browser_workdir, layout_probe.VIEWPORT) as context:
            page = await context.new_page()
            await page.set_content(static_page({'cell': '<p>x</p>'}))
            began = time.monotonic()
            # A probe that never answers stands in for a wedged renderer.
            result = await measure_within(page, '() => new Promise(() => {})', {}, lambda: settle(page, 1.0), 2.0)
            return result, time.monotonic() - began

    result, seconds = asyncio.run(go())
    assert result.get('timed_out') and 'not measured within 2 s' in result['error']
    assert seconds < 8
    recorded = _layout(result, ['cell'])
    assert [f['kind'] for f in layout_findings(recorded, artifact=SOURCE, pins=PINS)] == ['layout_incomplete']
