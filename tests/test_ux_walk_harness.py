"""The UX walk harness's plain logic (scripts/ux_walk/; docs/reviews/ux-walk-harness.md).

No browser here: the command table against the Rust shell's source, the
observation's text rendering on small static pages, the file protocol's order
and timeouts, the fake model's answers and the bridge's helpers. The one test
that drives Chromium is marked ``ux_walk_browser`` and runs only when
``LEARNLOOP_UX_WALK_BROWSER=1``, so neither gate starts a browser.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WALK = ROOT / "scripts" / "ux_walk"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"ux_walk_{name}", WALK / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
    return module


commands = _load("walk_commands")
perceive = _load("walk_perceive")
protocol = _load("walk_protocol")
client = _load("walk_client")
fake = _load("fake_model")


# -- the command table ---------------------------------------------------------------------------


def test_every_registered_command_has_a_classified_route():
    table = commands.load_table()
    registered = commands.registered_commands(commands.MAIN_RS.read_text(encoding="utf-8"))
    assert list(table) == registered
    assert {command.kind for command in table.values()} <= {"passthrough", "forward", "special"}
    assert {name for name, command in table.items() if command.kind == "special"} == set(commands.SPECIAL_COMMANDS)
    assert table["load_vault"].watches_vault and table["select_vault"].watches_vault


def test_every_command_the_frontend_calls_is_in_the_table():
    source = (ROOT / "apps" / "learnloop-tauri" / "src" / "api" / "client.ts").read_text(encoding="utf-8")
    called = set(re.findall(r'\bcall(?:<[^\n]*?>)?\(\s*"([a-z0-9_]+)"', source))
    assert len(called) > 300
    assert called - set(commands.load_table()) == set()


def test_forward_arguments_follow_the_rust_signature():
    table = commands.load_table()
    feedback = table["get_feedback"]
    assert feedback.params_for({"attemptId": "a1"}) == {"attemptId": "a1", "recordOpen": True}
    assert feedback.params_for({"attemptId": "a1", "recordOpen": False}) == {"attemptId": "a1", "recordOpen": False}
    item = table["get_practice_item"].params_for({"practiceItemId": "p"})
    assert item == {"practiceItemId": "p", "sessionId": None, "proposalId": None, "sourceExerciseImportId": None}
    with pytest.raises(commands.MissingArgument, match="missing required key sessionId"):
        table["get_session"].params_for({})
    assert table["reader_ask"].method == "reader.ask"
    # The desktop's request to end a check with no next question is a plain forward of the answer's id.
    assert table["end_probe_block_for_answer"].method == "end_probe_block_for_answer"
    assert table["end_probe_block_for_answer"].params_for({"attemptId": "a1"}) == {"attemptId": "a1"}
    assert table["reader_ask"].params_for({"input": {"q": 1}}) == {"q": 1}
    with pytest.raises(commands.MissingArgument):
        table["reader_ask"].params_for({})


def test_a_command_whose_body_is_not_a_plain_forward_stops_the_bridge(tmp_path):
    rust = commands.COMMANDS_RS.read_text(encoding="utf-8") + '''
#[tauri::command]
pub async fn open_in_finder(
    path: String,
    sidecar: State<'_, SidecarManager>,
) -> Result<Value, CommandError> {
    reveal(&path)?;
    blocking_sidecar_call(sidecar, "note_reveal", json!({"path": path})).await
}
'''
    main = commands.MAIN_RS.read_text(encoding="utf-8").replace("reader_pause_arc\n", "reader_pause_arc,\n open_in_finder\n")
    (tmp_path / "commands.rs").write_text(rust, encoding="utf-8")
    (tmp_path / "main.rs").write_text(main, encoding="utf-8")
    assert commands.parse_commands(rust)["open_in_finder"].kind == "unknown"
    with pytest.raises(ValueError, match="open_in_finder"):
        commands.load_table(tmp_path / "commands.rs", tmp_path / "main.rs")
    plain = rust.replace("    reveal(&path)?;\n", "")
    (tmp_path / "commands.rs").write_text(plain, encoding="utf-8")
    assert commands.load_table(tmp_path / "commands.rs", tmp_path / "main.rs")["open_in_finder"].kind == "forward"
    renamed = plain.replace('json!({"path": path})', 'json!({"target": other})')
    assert commands.parse_commands(renamed)["open_in_finder"].kind == "unknown"


def test_tauri_names_arguments_in_camel_case():
    assert commands.camel("source_exercise_import_id") == "sourceExerciseImportId"
    assert commands.camel("path") == "path"


# -- the observation's text ------------------------------------------------------------------------

PAGE = """
<html><head><title>LearnLoop</title><style>.x{}</style></head><body>
<nav><button class="nav-btn" data-testid="tab-today" aria-current="page">Today</button>
<a href="#lib">Library</a></nav>
<main>
  <h1>Good morning</h1>
  <p>You have <b>3</b> questions due.</p>
  <span hidden>secret hidden text</span>
  <div style="display: none">also hidden</div>
  <ul><li>First thing</li><li>Second thing</li></ul>
  <label for="answer">Your answer</label>
  <input id="answer" type="text" value="12" data-walk-focused>
  <input id="other" type="text" placeholder="search all sources…">
  <label><input type="checkbox" checked> Quick checks</label>
  <span id="lbl">Minutes</span><select aria-labelledby="lbl"><option>25 m</option></select>
  <button disabled>Submit</button>
  <button aria-expanded="false" aria-label="More options"><svg></svg></button>
  <div role="status">Saved</div>
  <img src="x.png" alt="A diagram of two vectors">
</main>
</body></html>
"""


def _seen(html: str) -> object:
    return perceive.perceive(perceive.dump_static_html(html))


def test_the_screen_reads_in_order_with_roles_names_and_states():
    seen = _seen(PAGE)
    text = seen.text
    assert seen.title == "LearnLoop"
    order = ["Today", "Library", "# Good morning", "You have 3 questions due.", "- First thing", "- Second thing",
             'textbox "Your answer"', "Quick checks", 'combobox "Minutes"', 'button "Submit" (disabled)',
             'button "More options" (collapsed)', "Saved", "[image: A diagram of two vectors]"]
    positions = [text.index(fragment) for fragment in order]
    assert positions == sorted(positions)
    assert '[1] button "Today" (current)' in text
    assert '[2] link "Library"' in text
    assert 'textbox "Your answer" (focused) value "12"' in text
    assert 'textbox placeholder "search all sources…"' in text
    assert 'checkbox "Quick checks" (checked)' in text
    assert seen.focus == '[3] textbox "Your answer" (focused)'
    assert seen.notices == ["status: Saved"]
    numbers = [element.number for element in seen.elements]
    assert numbers == list(range(1, len(numbers) + 1))


def test_nothing_imperceptible_reaches_the_observation():
    rendered = perceive.render_observation(_seen(PAGE), header=["Step 1: look"])
    for hidden in ("secret hidden text", "also hidden", "nav-btn", "tab-today", "data-testid", "id=", "class",
                   ".x{}", "lbl", "x.png"):
        assert hidden not in rendered


def test_a_modal_dialog_is_read_first_and_named():
    html = """<html><body><h1>Behind</h1><button>Under</button>
    <div role="dialog" aria-modal="true" aria-labelledby="t"><h2 id="t">Add to your library</h2>
    <button>Choose a file…</button></div></body></html>"""
    seen = _seen(html)
    assert seen.dialogs == ['dialog "Add to your library" (modal)']
    lines = seen.text.splitlines()
    assert lines.index("--- behind the dialog ---") > lines.index('[1] button "Choose a file…"')
    assert '[2] button "Under"' in seen.text


def test_math_reads_as_its_tex_and_scrolling_is_announced():
    dump = {"title": "t", "nodes": [
        {"i": 0, "parent": -1, "tag": "body", "attrs": {}, "visible": True, "display": "block"},
        {"i": 1, "parent": 0, "tag": "p", "attrs": {}, "visible": True, "display": "block",
         "scroll": {"top": 0, "height": 900, "client": 300}},
        {"i": 2, "parent": 1, "text": "Write ", "visible": True},
        {"i": 3, "parent": 1, "tag": "span", "attrs": {}, "visible": True, "display": "inline", "math": "A=QDQ^T"},
        {"i": 4, "parent": 1, "text": "below the fold", "visible": False},
    ], "pageScroll": {"top": 0, "height": 880, "client": 880}}
    seen = perceive.perceive(dump)
    assert seen.text == "Write $A=QDQ^T$"
    assert seen.more == ["More below (scroll down)."]


def test_an_indeterminate_progress_bar_is_busy_and_a_value_is_not():
    busy = _seen('<html><body><div role="progressbar" aria-label="Loading"></div></body></html>')
    assert busy.busy == ["progress Loading"]
    reading = _seen('<html><body><div role="progressbar" aria-label="Read" aria-valuenow="40"></div></body></html>')
    assert reading.busy == [] and '[progress "Read" 40]' in reading.text


# -- the file protocol ----------------------------------------------------------------------------


def test_concurrent_steps_take_distinct_numbers_and_run_in_order(tmp_path):
    channel = tmp_path / "channel"
    numbers: list[int] = []
    lock = threading.Lock()

    def submit(index: int) -> None:
        seq = client.submit(channel, {"verb": "say", "text": str(index)})
        with lock:
            numbers.append(seq)

    threads = [threading.Thread(target=submit, args=(index,)) for index in range(12)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(numbers) == list(range(1, 13))
    done = 0
    order = []
    while (found := protocol.next_action(channel, done)) is not None:
        seq, action = found
        assert action["seq"] == seq
        order.append(seq)
        done = seq
    assert order == list(range(1, 13))
    assert not list(channel.glob(".pending-*"))


def test_a_gap_is_reported_not_skipped(tmp_path):
    channel = tmp_path / "channel"
    channel.mkdir()
    (channel / "action-0002.json").write_text(json.dumps({"verb": "look", "seq": 2}), encoding="utf-8")
    seq, action = protocol.next_action(channel, 0)
    assert seq == 2 and action["verb"] == "_malformed" and "step 1 is missing" in action["error"]


def test_a_finished_step_is_read_whole_and_a_dead_driver_is_named(tmp_path):
    channel = tmp_path / "channel"
    channel.mkdir()
    protocol.heartbeat(channel, last=0)
    assert client.driver_alive(channel)
    seq = client.submit(channel, {"verb": "look"})
    protocol.write_done(channel, seq, {"ok": True, "observation": "observations/0001.txt"})
    assert client.wait_done(channel, seq, limit=2)["observation"] == "observations/0001.txt"
    assert protocol.last_done(channel) == 1

    started = time.monotonic()
    second = client.submit(channel, {"verb": "look"})
    with pytest.raises(client.WalkError, match="No answer from the screen after 0 s"):
        client.wait_done(channel, second, limit=0.3)
    assert time.monotonic() - started < 2

    (channel / "driver.json").write_text(json.dumps({"beat": time.time() - 60}), encoding="utf-8")
    assert not client.driver_alive(channel)
    with pytest.raises(client.WalkError, match="driver is not running"):
        client.wait_done(channel, second, limit=5)


def test_the_walk_command_line():
    assert client.parse(["click", "7"]) == {"verb": "click", "target": {"number": 7}}
    assert client.parse(["click", "Start", "session"]) == {"verb": "click", "target": {"text": "Start session"}}
    assert client.parse(["click", "--role", "button", "Next"])["target"] == {"role": "button", "name": "Next"}
    typed = client.parse(["type", "my answer", "--into", "4", "--enter"])
    assert typed == {"verb": "type", "text": "my answer", "enter": True, "clear": False, "into": {"number": 4}}
    assert client.parse(["wait", "--for", "Saved", "--limit", "20"]) == {"verb": "wait", "text": "Saved", "limit": 20.0}
    assert client.parse(["upload", "--folder", "lib"]) == {"verb": "upload", "folder": "lib"}
    assert client.parse(["resize", "phone"]) == {"verb": "resize", "preset": "phone"}
    assert client.limit_for({"verb": "wait", "limit": 20}) == 20 + client.MARGIN_SECONDS
    with pytest.raises(client.WalkError):
        client.parse(["dance"])


def test_select_takes_a_phrase_a_span_or_an_element():
    assert client.parse(["select", "the spectral", "theorem"]) == {"verb": "select",
                                                                   "target": {"text": "the spectral theorem"}}
    assert client.parse(["select", "A symmetric matrix", "--to", "real eigenvalues."]) == {
        "verb": "select", "target": {"text": "A symmetric matrix"}, "to": "real eigenvalues."}
    assert client.parse(["select", "--to", "end.", "Start"]) == {"verb": "select", "target": {"text": "Start"},
                                                                "to": "end."}
    assert client.parse(["select", "14"]) == {"verb": "select", "target": {"number": 14}}
    for bad in (["select"], ["select", "--to", "x"], ["select", "14", "--to", "x"], ["select", "a", "--to", " "]):
        with pytest.raises(client.WalkError):
            client.parse(bad)
    assert "walk select" in (client.__doc__ or "")


def test_the_selection_is_in_the_observation_while_one_exists():
    dump = perceive.dump_static_html("<html><body><p>Some text</p></body></html>")
    assert "Selection:" not in perceive.render_observation(perceive.perceive(dump), header=["Step 1: look"])
    dump["selection"] = "  A symmetric\n matrix  "
    rendered = perceive.render_observation(perceive.perceive(dump), header=["Step 1: look"])
    assert 'Selection: "A symmetric matrix"' in rendered
    assert rendered.index("Focus:") < rendered.index("Selection:") < rendered.index("--- screen ---")
    dump["selection"] = "word " * 100
    line = next(line for line in perceive.render_observation(perceive.perceive(dump), header=[]).splitlines()
                if line.startswith("Selection: "))
    assert len(line) == len('Selection: ""') + perceive.SELECTION_LIMIT and line.endswith('…"')


def test_every_verb_the_client_sends_is_in_the_protocols_table():
    examples = [["look"], ["click", "1"], ["select", "x"], ["type", "x"], ["key", "Enter"], ["scroll"], ["back"],
                ["hover", "1"], ["wait"], ["upload", "--cancel"], ["resize", "phone"], ["say", "x"]]
    assert {client.parse(argv)["verb"] for argv in examples} == set(protocol.VERBS)


@pytest.fixture(scope="module")
def driver_module():
    saved_path = list(sys.path)
    try:
        yield _load("driver")
    finally:
        sys.path[:] = saved_path
        for name in ("walk_perceive", "walk_protocol"):
            sys.modules.pop(name, None)


class _RecordingWebDriver:
    def __init__(self):
        self.requests = []

    def request(self, method, path, body=None, timeout=120):
        self.requests.append((method, path))
        return None


def _offline_driver(driver_module, tmp_path, viewport):
    import argparse

    args = argparse.Namespace(walk_root=str(tmp_path / viewport), url="http://127.0.0.1:9/", bridge="http://127.0.0.1:9",
                              viewport=viewport, chromedriver="", chromium="", settle=0.0)
    driver = driver_module.Driver(args)
    driver.bridge_state = lambda: {}
    driver.webdriver = _RecordingWebDriver()
    return driver


def test_back_is_refused_on_the_desktop_and_is_the_phones_back(driver_module, tmp_path):
    assert protocol.refusal("back", "desktop") == protocol.DESKTOP_HAS_NO_BACK
    assert protocol.refusal("back", "phone") is None and protocol.refusal("click", "desktop") is None
    assert "Escape" in protocol.DESKTOP_HAS_NO_BACK and "no Back button" in protocol.DESKTOP_HAS_NO_BACK
    desktop = _offline_driver(driver_module, tmp_path, "desktop")
    with pytest.raises(driver_module.StepFailed, match="no Back button"):
        desktop.run({"verb": "back"})
    assert desktop.webdriver.requests == []
    phone = _offline_driver(driver_module, tmp_path, "phone")
    assert phone.run({"verb": "back"}) == ("back", {})
    assert phone.webdriver.requests == [("POST", "/back")]


class _ScrollingWebDriver(_RecordingWebDriver):
    """Answers the page size and an element's box, and keeps each actions body."""

    def __init__(self, box=None):
        super().__init__()
        self.box = box
        self.sent = []

    def execute(self, script, *args):
        return self.box if args else [390, 844]

    def actions(self, sources):
        self.sent.append(sources)


def _finger_points(source):
    return [(step["x"], step["y"]) for step in source["actions"] if step["type"] == "pointerMove"]


def test_the_phone_scrolls_by_a_swipe_and_the_desktop_by_the_wheel(driver_module, tmp_path):
    # chromedriver answers "invalid argument" to wheel input under mobile emulation with touch.
    phone = _offline_driver(driver_module, tmp_path, "phone")
    phone.webdriver = _ScrollingWebDriver()
    assert phone.run(client.parse(["scroll", "down"])) == ("scroll down", {})
    (source,) = phone.webdriver.sent[-1]
    assert source["type"] == "pointer" and source["parameters"] == {"pointerType": "touch"}
    (sx, sy), (ex, ey) = _finger_points(source)
    assert sx == ex and sy - ey == int(844 * 0.8)  # the finger moves up the screen by the page step
    assert all(0 < y < 844 for y in (sy, ey))
    phone.run(client.parse(["scroll", "up", "--lines", "3"]))
    (sx, sy), (ex, ey) = _finger_points(phone.webdriver.sent[-1][0])
    assert ey - sy == 120
    # Within a region the drag starts inside the region's visible part and stays on the screen.
    phone.webdriver = _ScrollingWebDriver(box=[0, 600, 390, 760])
    phone.last_elements = {3: ("ref-3", "region", "answer")}
    assert phone.run(client.parse(["scroll", "down", "--in", "3"])) == ('scroll down in region "answer"', {})
    (sx, sy), (ex, ey) = _finger_points(phone.webdriver.sent[-1][0])
    assert 600 < sy < 760 and 0 < ey < sy
    desktop = _offline_driver(driver_module, tmp_path, "desktop")
    desktop.webdriver = _ScrollingWebDriver()
    desktop.run(client.parse(["scroll", "down"]))
    (source,) = desktop.webdriver.sent[-1]
    assert source["type"] == "wheel" and source["actions"][0]["deltaY"] == int(844 * 0.8)


class _RegionWebDriver(_ScrollingWebDriver):
    """The desktop as round 4's walks met it: the middle of the window falls on a book window's frame,
    beside its text column, where nothing scrolls; the page answers with the regions that can, and,
    after the wheel, with what actually moved (``moved``: what its scroll positions say)."""

    def __init__(self, driver_module, found, moved=None):
        super().__init__()
        self.module = driver_module
        self.found = found
        self.moved = moved
        self.asked = []

    def execute(self, script, *args):
        if script == getattr(self.module, "SCROLL_REGIONS_JS", None):
            self.asked.append(args)
            return self.found
        if script == getattr(self.module, "SCROLL_MARK_JS", None):
            return 0
        if script == getattr(self.module, "SCROLL_MOVED_JS", None):
            return self.moved
        return [1380, 880]


def _wheel_at(driver):
    (source,) = driver.webdriver.sent[-1]
    (step,) = source["actions"]
    assert source["type"] == "wheel" and step["origin"] == "viewport"
    return step["x"], step["y"]


TEXT = "Chapter 5, 5.1 Eigenvalues"


def test_the_desktop_wheel_turns_over_the_region_that_scrolls_not_the_frame_beside_it(driver_module, tmp_path):
    # UX audit part 4, section 1 (a): exam-r4 #49-68, notes-r4 #53-61, beginner-r4 #78-94.
    text = {"name": TEXT, "steps": 3, "area": 640 * 760, "x": 340, "y": 470}
    pads = {"name": "pads", "steps": 4, "area": 300 * 500, "x": 1200, "y": 400}
    moved = {"moved": 704, "page": False, "name": TEXT}
    desktop = _offline_driver(driver_module, tmp_path, "desktop")
    desktop.webdriver = _RegionWebDriver(driver_module, {"regions": [pads, text]}, moved)
    said, detail = desktop.run(client.parse(["scroll", "down"]))
    assert _wheel_at(desktop) == (340, 470)
    assert desktop.webdriver.sent[-1][0]["actions"][0]["deltaY"] == int(880 * 0.8)
    assert said == f'scroll down in "{TEXT}"' and detail == {"aimed_at": TEXT, "moved": TEXT}
    # Nothing named: the element under the middle of the screen is where the pointer rests.
    assert desktop.webdriver.asked[-1] == (None, 0, int(880 * 0.8), None)

    # --in a control in the window's header: the wheel goes to that window's text, never the control.
    desktop.last_elements = {7: ("ref-7", "button", "window menu")}
    assert desktop.run(client.parse(["scroll", "up", "--in", "7"]))[0] == f'scroll up in "{TEXT}"'
    named, dx, dy, label = desktop.webdriver.asked[-1]
    assert named == {driver_module.ELEMENT_KEY: "ref-7"} and (dx, dy, label) == (0, -int(880 * 0.8), None)
    assert _wheel_at(desktop) == (340, 470)

    # --in the name the observation gives a region with no number ("More below in “…”").
    desktop.dump = lambda: (perceive.perceive({"nodes": [], "elements": []}), [])
    said, _ = desktop.run(client.parse(["scroll", "down", "--in", "5.1 Eigenvalues"]))
    assert desktop.webdriver.asked[-1][3] == "5.1 Eigenvalues"
    assert said == f'scroll down in "{TEXT}"'

    # No region can move that way: the page's own scroll, at the middle, as before.
    desktop.webdriver = _RegionWebDriver(driver_module, {"regions": []}, {"moved": 300, "page": True, "name": ""})
    assert desktop.run(client.parse(["scroll", "down"])) == ("scroll down", {"aimed_at": None, "moved": "the page"})
    assert _wheel_at(desktop) == (690, 440)


def test_the_step_reports_what_actually_moved_not_what_was_aimed_at(driver_module, tmp_path):
    # A scrollable panel inside the aimed-at region can take the wheel: the step says so, and says when nothing moved.
    desktop = _offline_driver(driver_module, tmp_path, "desktop")
    aimed = {"name": "Reader", "steps": 1, "area": 900 * 800, "x": 450, "y": 400}
    desktop.webdriver = _RegionWebDriver(driver_module, {"regions": [aimed]}, {"moved": 120, "page": False, "name": "Notes"})
    assert desktop.run(client.parse(["scroll", "down"])) == ('scroll down in "Notes"', {"aimed_at": "Reader", "moved": "Notes"})
    desktop.webdriver = _RegionWebDriver(driver_module, {"regions": [aimed]}, None)
    said, detail = desktop.run(client.parse(["scroll", "down"]))
    assert said == "scroll down (nothing moved: nothing there scrolls that way)" and detail["moved"] is None


_NESTED_PAGE = (
    "<!doctype html><html><body style='margin:0'>"
    "<div aria-label='Reader' style='position:absolute;left:0;top:0;width:700px;height:800px;overflow:auto'>"
    + "<p>reading</p>" * 300
    + "<div aria-label='Notes' style='position:absolute;left:200px;top:250px;width:300px;height:300px;"
    "overflow:auto;background:#eee'>" + "<p>note</p>" * 200 + "</div></div></body></html>")


@pytest.mark.ux_walk_browser
@pytest.mark.skipif(os.environ.get("LEARNLOOP_UX_WALK_BROWSER") != "1",
                    reason="drives Chromium; set LEARNLOOP_UX_WALK_BROWSER=1 to run it")
def test_in_chromium_a_panel_nested_in_the_region_never_takes_the_wheel_and_the_step_names_what_moved(
        driver_module, tmp_path):
    import argparse
    import shutil
    import urllib.parse

    chromedriver, chromium = shutil.which("chromedriver"), shutil.which("chromium")
    if not chromedriver or not chromium:
        pytest.skip("chromedriver and chromium are not installed")
    args = argparse.Namespace(walk_root=str(tmp_path / "walk"), url="data:text/html," + urllib.parse.quote(_NESTED_PAGE),
                              bridge="http://127.0.0.1:9", viewport="desktop", chromedriver=chromedriver,
                              chromium=chromium, settle=1.0)
    driver = driver_module.Driver(args)
    driver.bridge_state = lambda: {}
    driver.start()
    try:
        driver.dump = lambda: (perceive.perceive({"nodes": [], "elements": []}), [])
        said, detail = driver.scroll({"verb": "scroll", "direction": "down", "amount": "page",
                                      "within": {"text": "Reader"}})
        tops = driver.webdriver.execute(
            "return ['Reader', 'Notes'].map((n) => document.querySelector(`[aria-label=${n}]`).scrollTop);")
        assert tops[0] > 0 and tops[1] == 0, tops
        assert said == 'scroll down in "Reader"' and detail["moved"] == "Reader"
    finally:
        driver.webdriver.request("DELETE", "")
        driver.process.terminate()


def test_the_wheel_prefers_the_innermost_region_holding_the_place_then_the_nearest_relative(driver_module):
    size = {"width": 1380, "height": 880}
    holding = {"name": "inner", "steps": 1, "area": 10, "x": 1, "y": 2}
    outer = {"name": "outer", "steps": 5, "area": 10_000, "x": 3, "y": 4}
    assert driver_module.scroll_target({"regions": [outer, holding]}, size) == (1, 2, holding)
    big = {"name": "big", "steps": 2, "area": 900, "x": 5, "y": 6}
    small = {"name": "small", "steps": 2, "area": 100, "x": 7, "y": 8}
    assert driver_module.scroll_target({"regions": [small, big]}, size)[2] is big
    assert driver_module.scroll_target(None, size) == (690, 440, None)


def test_a_date_field_takes_the_date_a_person_would_pick(driver_module):
    value = driver_module.native_value
    us, uk = ["month", "day", "year"], ["day", "month", "year"]
    assert value("date", "2026-12-09", us) == "2026-12-09"
    assert value("date", "12/09/2026", us) == "2026-12-09"
    assert value("date", "9/12/2026", uk) == "2026-12-09"
    assert value("date", "December 9, 2026", us) == "2026-12-09"
    assert value("date", "9 Dec 2026", us) == "2026-12-09"
    assert value("month", "2026-12") == value("month", "12/2026") == value("month", "December 2026") == "2026-12"
    assert value("time", "14:30") == value("time", "2:30 PM") == "14:30"
    assert value("datetime-local", "2026-12-09T14:30") == value("datetime-local", "12/09/2026, 2:30 pm", us) \
        == "2026-12-09T14:30"
    for kind, text in (("date", "13/45/2026"), ("date", "261209"), ("time", "25:00"), ("month", "soon")):
        with pytest.raises(ValueError):
            value(kind, text, us)
    assert driver_module.shown_format("date", us) == "mm/dd/yyyy"


# -- start.py --------------------------------------------------------------------------------------


@pytest.fixture()
def start_module():
    return _load("start")


def test_a_phone_walk_refuses_before_the_vault_when_the_phone_app_is_not_built(start_module, tmp_path, monkeypatch):
    monkeypatch.setattr(start_module, "PHONE_APP_INDEX", tmp_path / "app" / "index.html")
    with pytest.raises(SystemExit) as refused:
        start_module.main(["p1", "--from", "established", "--phone", "--walks-dir", str(tmp_path / "walks")])
    message = str(refused.value)
    assert "phone app is not built" in message and "npm ci" in message and "npm run build" in message
    assert "apps/learnloop-mobile" in message
    assert not (tmp_path / "walks").exists()
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "index.html").write_text("<html></html>", encoding="utf-8")
    assert start_module.phone_app_refusal() is None


def test_a_walk_without_files_gets_every_sample_document(start_module):
    names = [path.name for path in start_module.default_files()]
    on_disk = sorted(path.name for path in (ROOT / "samples").rglob("*") if path.is_file())
    assert "NOTICE" not in names and sorted(names + ["NOTICE"]) == on_disk
    assert "mit-18.06-spring-2010-quiz1-solutions.pdf" in names


def test_a_walk_from_a_copy_takes_only_a_prepared_vault_and_copies_it_again(start_module, tmp_path, monkeypatch,
                                                                         capsys):
    import sqlite3

    monkeypatch.setattr(start_module, "ROOT", tmp_path)
    prepared = tmp_path / "fixtures-local" / "copies" / "v1"
    prepared.mkdir(parents=True)
    (prepared / "learnloop.toml").write_text("[ai]\n", encoding="utf-8")
    (prepared / "notes").mkdir()
    (prepared / "notes" / "a.md").write_text("kept", encoding="utf-8")
    database = sqlite3.connect(prepared / "state.sqlite")
    database.execute("PRAGMA journal_mode=WAL")
    database.execute("CREATE TABLE t (x)")
    database.execute("INSERT INTO t VALUES (1)")
    database.commit()

    # A vault anywhere else (a person's own library) is refused before anything is made.
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    assert "under fixtures-local/" in start_module.copy_refusal(outside)
    empty = tmp_path / "fixtures-local" / "copies" / "empty"
    empty.mkdir()
    assert "not a vault" in start_module.copy_refusal(empty)
    assert start_module.copy_refusal(prepared) is None
    with pytest.raises(SystemExit) as refused:
        start_module.main(["c1", "--from", "copy", "--vault-copy", str(outside), "--walks-dir", str(tmp_path / "w")])
    assert "under fixtures-local/" in str(refused.value) and not (tmp_path / "w").exists()
    with pytest.raises(SystemExit) as refused:
        start_module.main(["c1", "--from", "copy", "--walks-dir", str(tmp_path / "w")])
    assert refused.value.code == 2 and "--vault-copy" in capsys.readouterr().err

    # While the prepared copy is open in WAL mode, the walk's vault gets a whole database and no companions.
    destination = tmp_path / "walk" / "vault"
    start_module.copy_vault(prepared, destination)
    database.close()
    assert (destination / "notes" / "a.md").read_text(encoding="utf-8") == "kept"
    assert not any(destination.glob("state.sqlite-*"))
    copied = sqlite3.connect(destination / "state.sqlite")
    assert copied.execute("SELECT x FROM t").fetchall() == [(1,)]
    copied.close()
    assert (prepared / "state.sqlite").is_file()


def test_the_decider_choice_needs_a_live_walk(start_module, tmp_path, capsys):
    with pytest.raises(SystemExit) as refused:
        start_module.main(["d1", "--from", "fresh", "--decider", "perplexity", "--walks-dir", str(tmp_path)])
    assert refused.value.code == 2 and "--models live" in capsys.readouterr().err
    assert not (tmp_path / "d1").exists()


def test_the_perplexity_decider_is_written_and_its_routes_classified(bridge, tmp_path, monkeypatch):
    from learnloop.config import load_config
    from learnloop.ops.settings_store import apply_config_updates
    from tests.helpers import create_basic_vault

    vault = create_basic_vault(tmp_path / "vault").root
    # The fake-model mode's machinery: walk_fake active and forced, as the bridge sets it up.
    apply_config_updates(vault / "learnloop.toml", fake.provider_table("http://127.0.0.1:9/fake-model/v1"))
    apply_config_updates(vault / "learnloop.toml", bridge.decider_table("perplexity"))
    monkeypatch.setenv("LEARNLOOP_AI_PROVIDER", fake.FAKE_PROFILE)
    config = load_config(vault / "learnloop.toml", load_environment=False)
    profile = config.ai.providers["perplexity_decider"]
    assert (profile.type, profile.api, profile.model, profile.base_url, profile.api_key_env) == (
        "decider", "perplexity", "pplx-decider-v1.3", "https://api.perplexity.ai", "PERPLEXITY_API_KEY")
    assert {task: getattr(config.ai.routing, task) for task in bridge.DECIDER_TASKS} == dict.fromkeys(
        bridge.DECIDER_TASKS, "perplexity_decider")

    route_check = _load("route_check")
    monkeypatch.delenv("PERPLEXITY_API_KEY", raising=False)
    unreachable = route_check.classify(vault, fake.FAKE_PROFILE)
    for task in bridge.DECIDER_TASKS:
        route = unreachable["routes"][task]
        assert (route["provider"], route["kind"]) == ("perplexity_decider", "unreachable")
        assert "PERPLEXITY_API_KEY" in route["message"]
    assert not set(bridge.DECIDER_TASKS) & set(unreachable["live"])

    monkeypatch.setenv("PERPLEXITY_API_KEY", "walk-test-not-a-key")
    live = route_check.classify(vault, fake.FAKE_PROFILE)
    assert set(bridge.DECIDER_TASKS) <= set(live["live"])
    for task in bridge.DECIDER_TASKS:
        assert live["routes"][task] == {"provider": "perplexity_decider", "kind": "live", "status": "ready"}
    assert all("message" not in route for route in live["routes"].values() if route["kind"] == "live")


def test_a_replayed_step_names_its_element_by_role_and_name():
    sys.path.insert(0, str(WALK))
    try:
        replay = _load("replay")
    finally:
        sys.path.remove(str(WALK))
        sys.modules.pop("walk_client", None)
    record = {"step": 4, "action": {"verb": "click", "target": {"number": 19}, "seq": 4},
              "detail": {"target": '[19] button "Submit ^↵" (focused)'}}
    assert replay.replayable(record) == {"verb": "click", "target": {"role": "button", "name": "Submit ^↵"}}
    assert replay.replayable({"action": {"verb": "say", "text": "hm", "seq": 2}}) == {"verb": "say", "text": "hm"}
    assert replay.replayable({"action": {"verb": "_malformed"}}) is None


# -- the fake model --------------------------------------------------------------------------------


def test_the_fake_model_answers_any_strict_schema_and_echoes_the_request():
    schema = {
        "type": "object", "additionalProperties": False,
        "required": ["attempt_id", "kind", "score", "confidence", "note", "items", "detail"],
        "properties": {
            "attempt_id": {"type": "string"},
            "kind": {"type": "string", "enum": ["miss", "hit"]},
            "score": {"type": "integer", "minimum": 0, "maximum": 4},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "note": {"anyOf": [{"type": "string"}, {"type": "null"}]},
            "items": {"type": "array", "items": {"type": "string"}},
            "detail": {"$ref": "#/$defs/Detail"},
        },
        "$defs": {"Detail": {"type": "object", "properties": {"why": {"type": "string", "minLength": 3}},
                             "required": ["why"], "additionalProperties": False}},
    }
    body = {"model": "m", "messages": [{"role": "user", "content": 'Grade this: {"attempt_id": "att_9"}'}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "Probe", "schema": schema}}}
    completion, record = fake.FakeModel().answer(body)
    answer = json.loads(completion["choices"][0]["message"]["content"])
    assert answer == {"attempt_id": "att_9", "kind": "miss", "score": 2, "confidence": 0.5, "note": None,
                      "items": [], "detail": {"why": "[walk fake model: why]"}}
    assert record["schema"] == "Probe"


def test_a_grade_covers_the_rubric_and_decision_routes_are_declined():
    rubric = {"rubric": {"criteria": [{"id": "correctness", "points": 3}, {"id": "reasoning", "points": 1}]}}
    schema = {"type": "object", "properties": {
        "criterion_evidence": {"type": "array", "items": {"type": "object", "properties": {}}},
        "rubric_score": {"type": "integer", "minimum": 0}, "grader_confidence": {"type": "number"}}}
    body = {"messages": [{"role": "user", "content": json.dumps(rubric)}],
            "response_format": {"json_schema": {"name": "BlindGradingProposal", "schema": schema}}}
    answer = json.loads(fake.FakeModel().answer(body)[0]["choices"][0]["message"]["content"])
    assert [entry["criterion_id"] for entry in answer["criterion_evidence"]] == ["correctness", "reasoning"]
    assert answer["rubric_score"] == 1 and answer["grader_confidence"] == 0.9
    declined = {"messages": [], "response_format": {"json_schema": {"name": "RouterLLMChoiceV3", "schema": {}}}}
    with pytest.raises(fake.Declined):
        fake.FakeModel().answer(declined)


def test_the_fake_profile_is_an_ordinary_openai_chat_profile():
    table = fake.provider_table("http://127.0.0.1:9/fake-model/v1")
    assert table[("ai", "active_provider")] == fake.FAKE_PROFILE
    assert table[("ai", "providers", fake.FAKE_PROFILE, "type")] == "openai_chat"
    assert table[("ai", "providers", fake.FAKE_PROFILE, "base_url")].startswith("http://127.0.0.1:")
    assert 'active_provider = "walk_fake"' in fake.ai_defaults_toml("http://127.0.0.1:9/fake-model/v1")


# -- the bridge's helpers --------------------------------------------------------------------------


@pytest.fixture(scope="module")
def bridge():
    # bridge.py imports its siblings by name; leave neither the path nor those modules behind.
    saved_path = list(sys.path)
    try:
        yield _load("bridge")
    finally:
        sys.path[:] = saved_path
        for name in ("fake_model", "walk_commands"):
            sys.modules.pop(name, None)


def test_the_apps_csp_maps_its_schemes_onto_the_bridge(bridge):
    conf = (ROOT / "apps" / "learnloop-tauri" / "src-tauri" / "tauri.conf.json").read_text(encoding="utf-8")
    csp = bridge._browser_csp(conf)
    assert "llpdf:" not in csp and "ipc:" not in csp and "tauri://" not in csp
    assert "connect-src 'self'" in csp and "script-src 'self' 'wasm-unsafe-eval'" in csp
    html = "<script>let a = 1;</script><script src='/x.js'></script>"
    hashes = bridge.inline_script_hashes(html)
    assert len(hashes) == 1 and hashes[0].startswith("'sha256-")
    assert bridge.csp_with_hashes(csp, hashes).count("'sha256-") == 1


def test_media_ranges_match_the_rust_handler(bridge):
    assert bridge.slice_range(100, None) is None
    assert bridge.slice_range(100, "chunks=0-1") is None
    assert bridge.slice_range(100, "bytes=0-10,20-30") is None
    assert bridge.slice_range(100, "bytes=0-49") == (0, 49)
    assert bridge.slice_range(100, "bytes=50-") == (50, 99)
    assert bridge.slice_range(100, "bytes=-10") == (90, 99)
    assert bridge.slice_range(100, "bytes=90-500") == (90, 99)
    assert bridge.slice_range(100, "bytes=100-") is False
    assert bridge.slice_range(100, "bytes=30-10") is False
    assert bridge.slice_range(0, "bytes=-5") is False


def test_the_watcher_reports_what_the_rust_watcher_would(bridge, tmp_path):
    (tmp_path / "subjects" / "s").mkdir(parents=True)
    (tmp_path / "canonical-sources" / "raw").mkdir(parents=True)
    (tmp_path / "subjects" / "s" / "a.yaml").write_text("x", encoding="utf-8")
    (tmp_path / "canonical-sources" / "raw" / "b.json").write_text("x", encoding="utf-8")
    (tmp_path / "state.sqlite").write_text("x", encoding="utf-8")
    (tmp_path / "learnloop.toml").write_text("x", encoding="utf-8")
    before = bridge.scan(tmp_path)
    assert set(before) == {"subjects/s/a.yaml", "learnloop.toml"}
    (tmp_path / "subjects" / "s" / "a.yaml").write_text("longer", encoding="utf-8")
    (tmp_path / "subjects" / "s" / "a.yaml.tmp").write_text("x", encoding="utf-8")
    (tmp_path / "learnloop.toml").unlink()
    assert bridge.changed(before, bridge.scan(tmp_path)) == {"subjects/s/a.yaml", "learnloop.toml"}


def test_the_bridge_refuses_a_vault_outside_the_walk(tmp_path):
    result = subprocess.run(
        [sys.executable, str(WALK / "bridge.py"), "--walk-root", str(tmp_path / "walk"), "--vault",
         str(tmp_path / "elsewhere"), "--port", "1"], capture_output=True, text=True, timeout=60)
    assert result.returncode == 2 and "inside the walk directory" in result.stderr
    live = subprocess.run(
        [sys.executable, str(WALK / "bridge.py"), "--walk-root", str(tmp_path), "--vault", str(tmp_path / "v"),
         "--port", "1", "--models", "live"], capture_output=True, text=True, timeout=60)
    assert live.returncode == 2 and "--allow-live-route" in live.stderr


# -- a real walk (Chromium): never in the gates ----------------------------------------------------


@pytest.mark.ux_walk_browser
@pytest.mark.skipif(os.environ.get("LEARNLOOP_UX_WALK_BROWSER") != "1",
                    reason="drives Chromium; set LEARNLOOP_UX_WALK_BROWSER=1 to run it")
def test_an_empty_walk_shows_the_first_run_screen_and_its_file_chooser(tmp_path):
    name = f"test-{os.getpid()}"
    walks = tmp_path / "walks"
    start = subprocess.run([sys.executable, str(WALK / "start.py"), name, "--from", "empty", "--walks-dir",
                            str(walks)], capture_output=True, text=True, timeout=600)
    try:
        assert start.returncode == 0, start.stderr[-2000:]
        persona = walks / name / "persona"
        walk = [sys.executable, str(persona / "walk")]
        first = subprocess.run([*walk, "look"], capture_output=True, text=True, timeout=200)
        assert first.returncode == 0 and "Choose a file" in first.stdout
        chooser = subprocess.run([*walk, "click", "Choose a file…"], capture_output=True, text=True, timeout=200)
        assert "is open over the app" in chooser.stdout
        cancelled = subprocess.run([*walk, "upload", "--cancel"], capture_output=True, text=True, timeout=200)
        assert cancelled.returncode == 0 and "is open over the app" not in cancelled.stdout
    finally:
        subprocess.run([sys.executable, str(WALK / "stop.py"), name, "--walks-dir", str(walks)], timeout=120)


def test_a_waiting_line_that_came_and_went_during_a_step_is_in_its_observation(driver_module, tmp_path):
    """UX audit part 4, the phone re-walk (phone-r4b #5, #16, #29): the walker reads only the settled screen, so a
    waiting line shown during an eight-second step looked like no sign of work at all."""

    import argparse

    args = argparse.Namespace(walk_root=str(tmp_path / "phone"), url="http://127.0.0.1:9/", bridge="http://127.0.0.1:9",
                              viewport="phone", chromedriver="", chromium="", settle=5.0)
    driver = driver_module.Driver(args)
    driver.bridge_state = lambda: {}
    driver.webdriver = _RecordingWebDriver()

    def seen(text, notices):
        return perceive.Perception(title="LearnLoop", text=text, elements=[], focus=None, dialogs=[], notices=notices,
                                   busy=[], more=[]), []

    frames = iter([seen("Today", ["status: Reading today's plan…"]), seen("Today Begin", ["status: Saved"])])
    last = seen("Today Begin", ["status: Saved"])
    driver.dump = lambda: next(frames, last)
    driver.settle(minimum=0.0)
    path, _shot, _state = driver.observe(7, ["Step 7: click"], screenshot=False)
    text = (driver.walk_root / "persona" / path).read_text(encoding="utf-8")
    assert "Shown while waiting: status: Reading today's plan…" in text
    # What is still on the screen is read there, not as something that came and went.
    assert "Shown while waiting: status: Saved" not in text and "Notice: status: Saved" in text
    # The next step starts with nothing carried over.
    assert "Shown while waiting" not in (driver.walk_root / "persona" / driver.observe(8, ["Step 8: say"], screenshot=False)[0]
                                          ).read_text(encoding="utf-8")
