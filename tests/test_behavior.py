"""Run the real javascript: URLs in headless Chromium against small pages."""
import pytest
from playwright.sync_api import sync_playwright

import bookmarklets as hook

URLS = {b.name: hook.to_url(b.variants[None]) for b in hook.load(hook.ROOT)}


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def page(browser):
    page = browser.new_page()
    page.errors = []
    page.alerts = []
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.on("dialog", lambda d: (page.alerts.append(d.message), d.accept()))
    yield page
    assert page.errors == []
    page.close()


def run(page, name):
    page.evaluate("url => { location.href = url }", URLS[name])
    page.wait_for_timeout(200)


def test_remember_passwords(page):
    page.set_content('<form autocomplete="off" onsubmit="return false"><input autocomplete="off"></form>')
    run(page, "remember-passwords")
    assert page.get_attribute("form", "autocomplete") == "on"
    assert page.get_attribute("input", "autocomplete") == "on"
    assert "from 1 form and from 1 form element" in page.alerts[0]


def test_view_passwords(page):
    page.set_content('<input type="password" value="x">')
    run(page, "view-passwords")
    assert page.get_attribute("input", "type") == "text"


def test_allow_copy_paste(page):
    page.set_content('<p oncopy="return false" onpaste="return false">x</p>')
    run(page, "allow-copy-paste")
    assert page.evaluate("[document.querySelector('p').oncopy === null, document.querySelector('p').onpaste === null]") == [True, True]


def test_allow_right_click(page):
    page.set_content("<p>x</p><script>document.addEventListener('contextmenu', e => e.preventDefault())</script>")
    run(page, "allow-right-click")
    assert page.evaluate(
        "document.querySelector('p').dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true}))")


def test_disable_focus_api(page):
    page.set_content("""<input><script>
      window.seen = [];
      window.addEventListener('blur', () => seen.push('early window blur'));
      window.onfocus = () => seen.push('onfocus');
      document.addEventListener('visibilitychange', () => seen.push('visibility'));
      document.querySelector('input').addEventListener('blur', () => seen.push('input'));
    </script>""")
    run(page, "disable-focus-api")
    page.evaluate("""() => {
      seen.length = 0;
      window.addEventListener('blur', () => seen.push('late window blur'));
      window.dispatchEvent(new Event('blur'));
      window.dispatchEvent(new Event('focus'));
      document.dispatchEvent(new Event('visibilitychange', {bubbles: true}));
      const i = document.querySelector('input'); i.focus(); i.blur();
    }""")
    # A window listener that predates the bookmarklet cannot be silenced; see the README.
    assert page.evaluate("seen") == ["early window blur", "input"]
    assert page.evaluate("[document.hidden, document.visibilityState, document.hasFocus()]") == [False, "visible", True]


@pytest.mark.parametrize("css", [
    "body { overflow: hidden }",
    "html { overflow: hidden }",
    "html, body { overflow: hidden !important; height: 100% }",
    "body { position: fixed; top: -300px; width: 100% }",
])
def test_restore_scroll(page, css):
    page.set_content(f"<!doctype html><style>{css}</style><div style='height:5000px'>x</div>")
    run(page, "restore-scroll")
    page.mouse.move(100, 100)
    before = page.evaluate("scrollY")
    page.mouse.wheel(0, 400)
    page.wait_for_timeout(300)
    assert page.evaluate("scrollY") > before


@pytest.mark.parametrize("path, expected", [
    ("/document/d/abc/edit", "/document/d/abc/mobilebasic"),
    ("/document/u/1/d/abc/edit?tab=t.0", "/document/u/1/d/abc/mobilebasic?tab=t.0"),
])
def test_enable_gdocs_copy_opens_plain_view(page, path, expected):
    page.route("**/*", lambda r: r.fulfill(body="<p>doc</p>", content_type="text/html"))
    page.goto("https://docs.google.com" + path)
    run(page, "enable-gdocs-copy")
    assert page.url == "https://docs.google.com" + expected


def test_enable_gdocs_copy_elsewhere_says_so(page):
    page.set_content("<p>x</p>")
    run(page, "enable-gdocs-copy")
    assert page.alerts == ["Open a Google Doc first, then run this bookmarklet."]


def test_own_this_page(page):
    page.set_content("""<style>body { overflow: hidden }</style>
      <form autocomplete="off"><input></form><p oncopy="return false">x</p>""")
    run(page, "own-this-page")
    assert page.get_attribute("form", "autocomplete") == "on"
    assert page.evaluate("document.querySelector('p').oncopy === null")
    assert page.evaluate("document.hasFocus()")
    assert page.evaluate("getComputedStyle(document.body).overflowY") == "visible"
