# tests/conftest.py
import json
import shutil
import socket
import sys
import threading
import time
from pathlib import Path

import pytest
import uvicorn

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from tierup_app import make_app  # noqa: E402
from trainer import library  # noqa: E402

TINY = HERE / "tiny_sop"


def expect(target):
    from playwright.sync_api import expect as playwright_expect

    return playwright_expect(target)


@pytest.fixture
def tiny():
    return library.load(TINY)


def _change(folder, edit):
    source = folder / "sop.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    edit(data)
    source.write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture
def tiny_with(tmp_path):
    """The small procedure with its sop.json changed by a function, in a folder of its own."""
    def change(edit):
        folder = tmp_path / "tiny_sop"
        shutil.rmtree(folder, ignore_errors=True)
        shutil.copytree(TINY, folder)
        _change(folder, edit)
        return folder
    return change


@pytest.fixture(scope="session")
def shelf_dir(tmp_path_factory):
    """The procedures the test site serves: the small one, a draft of it, and every real one."""
    root = tmp_path_factory.mktemp("sops")
    shutil.copytree(TINY, root / "tiny_sop")
    shutil.copytree(TINY, root / "tiny_draft")
    _change(root / "tiny_draft", lambda data: data.update(title="Feed the office plant", questions=["Which food?", "How often?"]))
    for source in (HERE.parent / "sops").glob("*/sop.json"):
        shutil.copytree(source.parent, root / source.parent.name)
    return root


@pytest.fixture
def edit_tiny(shelf_dir):
    """Edits the small procedure while the site is running, and puts it back afterwards."""
    yield lambda edit: _change(shelf_dir / "tiny_sop", edit)
    shutil.copy(TINY / "sop.json", shelf_dir / "tiny_sop" / "sop.json")


@pytest.fixture
def broken_tiny(shelf_dir):
    """Makes the small procedure's file unreadable, and gives back a function that mends it."""
    source = shelf_dir / "tiny_sop" / "sop.json"

    def mend():
        shutil.copy(TINY / "sop.json", source)

    def spoil():
        source.write_text("{", encoding="utf-8")
        return mend
    yield spoil
    mend()


@pytest.fixture(scope="session")
def site(shelf_dir):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(make_app(shelf_dir), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        assert time.monotonic() < deadline, "the trainer did not start in 10 seconds"
        time.sleep(0.02)
    yield f"http://127.0.0.1:{port}/"
    server.should_exit = True
    thread.join(timeout=10)


@pytest.fixture(scope="module")
def browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        chromium = playwright.chromium.launch()
        yield chromium
        chromium.close()


@pytest.fixture
def page(browser, site):
    """The first page, in a browser that has never been here, without fetching web fonts."""
    context = browser.new_context(viewport={"width": 1280, "height": 860})
    context.route("**/*.g*.com/**", lambda route: route.abort())
    opened = context.new_page()
    opened.set_default_timeout(5000)
    opened.goto(site)
    yield opened
    context.close()


def past_the_lesson(page):
    """Waits for a run to open, and goes straight to its work when it starts with a lesson."""
    page.locator("#hint:visible, #skip:visible, .finished:visible").first.wait_for()
    if page.locator("#skip").is_visible():
        page.click("#skip")


def bring(page, name, press):
    """Brings the screen that holds a control to the front, the way a learner would."""
    if page.locator(f"#page-run [data-do='{name}']:visible").count() == 0:
        panel = page.locator(f".panel:has([data-do='{name}'])").first.get_attribute("id")
        press(f"#{panel.replace('panel-', 'tab-')}")


@pytest.fixture
def run(page, site):
    """Starts a run, guided or a challenge, and gives back a function that presses controls in turn."""
    def press(*names):
        for name in names:
            name, _, value = name.partition("=")
            quoted = value.replace('"', '\\"')
            answer = page.locator(f'[id="answer-{quoted}"]')
            if answer.count():
                if not page.locator("#confirm").count():
                    with page.expect_response("**/run/*"):
                        answer.click()
                    page.wait_for_timeout(30)
                    continue
                answer.check()
                with page.expect_response("**/run/*"):
                    page.click("#confirm")
                continue
            bring(page, name, page.click)
            control = page.locator(f"#page-run [data-do='{name}']:visible")
            with page.expect_response("**/run/*"):
                if control.evaluate("node => node.tagName") == "FORM":
                    control.locator("[name=value]").fill(value)
                    control.locator("[name=value]").press("Enter")
                elif value:
                    control.select_option(value)
                else:
                    control.click()
            page.wait_for_timeout(30)
        return page

    def start(sop="tiny_sop", at=None):
        if at or not page.locator("#page-shelf").is_visible():
            page.goto(f"{site}#/{sop}/results" if at else f"{site}#/")
        page.click(f"#pick-{sop}")
        page.click(f"#{at.replace('/', '-')}" if at else f"#learn-{sop}")
        past_the_lesson(page)
        return press
    return start


@pytest.fixture
def reach(page):
    """Moves with Tab alone until the keyboard is on a control."""
    def tab_to(selector):
        for _ in range(80):
            if page.evaluate("wanted => document.activeElement.matches(wanted)", selector):
                return
            page.keyboard.press("Tab")
        raise AssertionError(f"Tab never reaches {selector}")
    return tab_to


FAINT = r"""(within) => {
    const parts = (color) => color.match(/[\d.]+/g).map(Number);
    const light = (color) => {
        const [r, g, b] = parts(color).map((each) => each / 255).map((each) => (each <= .04045 ? each / 12.92 : ((each + .055) / 1.055) ** 2.4));
        return .2126 * r + .7152 * g + .0722 * b;
    };
    const behind = (node) => {
        const color = getComputedStyle(node).backgroundColor;
        const [, , , alpha = 1] = parts(color);
        return alpha || !node.parentElement ? color : behind(node.parentElement);
    };
    const ratio = (one, other) => {
        const [low, high] = [light(one), light(other)].sort((a, b) => a - b);
        return (high + .05) / (low + .05);
    };
    const speaks = (node) => node.matches('input, select') || [...node.childNodes].some((each) => each.nodeType === 3 && each.data.trim());
    const seen = [...document.querySelectorAll(`${within} *`)].filter((node) => node.checkVisibility() && !node.closest('svg, option, .unseen'));
    const bright = seen.filter((node) => light(behind(node)) > .6).map((node) => `${node.className || node.tagName} is bright`);
    const words = seen.filter(speaks).map((node) => [node.textContent.trim().slice(0, 40), ratio(getComputedStyle(node).color, behind(node))])
        .filter(([, got]) => got < 4.5).map(([text, got]) => `${text}: ${got.toFixed(2)}`);
    return [...new Set([...words, ...bright])];
}"""


@pytest.fixture
def faint(page):
    """What is hard to see inside a selector: text under 4.5 to 1 on what is behind it, and anything still on a bright ground."""
    return lambda within="body": page.evaluate(FAINT, within)


@pytest.fixture
def sideways(page):
    """How far the page scrolls sideways at phone width."""
    def measure():
        page.set_viewport_size({"width": 390, "height": 844})
        return page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    return measure
