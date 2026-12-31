"""Run the real javascript: URLs in headless Chromium against small pages."""
import pytest
from playwright.sync_api import sync_playwright

import bookmarklets as hook

SOURCES = {b.name: b.variants[None] for b in hook.load(hook.ROOT)}
URLS = {b.name: hook.to_url(b, SOURCES[b.name]) for b in hook.load(hook.ROOT)}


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


def open_bookmark(page, name):
    """As a bookmark click does: browser-initiated, so Trusted Types lets the javascript: URL run."""
    page.context.new_cdp_session(page).send("Page.navigate", {"url": URLS[name]})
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
    with page.expect_popup() as popup:
        open_bookmark(page, "enable-gdocs-copy")
    popup.value.wait_for_url("https://docs.google.com" + expected)


def test_enable_gdocs_copy_elsewhere_says_so(page):
    page.set_content("<p>x</p>")
    run(page, "enable-gdocs-copy")
    assert page.alerts == ["Open a Google Doc first, then run this bookmarklet."]


def drag_across(page, selector):
    box = page.locator(selector).bounding_box()
    y = box["y"] + box["height"] / 2
    page.mouse.move(box["x"] + 1, y)
    page.mouse.down()
    page.mouse.move(box["x"] + box["width"] - 1, y, steps=5)
    page.mouse.up()
    return page.evaluate("getSelection().toString()")


@pytest.mark.parametrize("html", [
    "<style>body { user-select: none }</style><p>secret words</p>",
    "<style>#a p.b { user-select: none !important }</style><div id=a><p class=b>secret words</p></div>",
    "<p style='user-select: none !important'>secret words</p>",
    "<p onselectstart='return false'>secret words</p>",
    "<p>secret words</p><script>document.addEventListener('selectstart', e => e.preventDefault())</script>",
    "<p>secret words</p><script>window.onselectstart = () => false</script>",
])
def test_allow_text_selection(page, html):
    page.set_content("<style>p { width: max-content; font-size: 30px }</style>" + html)
    assert drag_across(page, "p") == ""
    run(page, "allow-text-selection")
    assert "secret" in drag_across(page, "p")


def test_allow_text_selection_under_trusted_types_shadow_roots_and_frames(page):
    page.route("**/*", lambda r: r.fulfill(
        content_type="text/html",
        headers={"Content-Security-Policy": "require-trusted-types-for 'script'"},
        body="<p>x</p>" if "frame" in r.request.url else
        "<div id=host></div><iframe src=/frame></iframe><script>"
        "host.attachShadow({mode: 'open'}).appendChild(document.createElement('p'))</script>"))
    page.goto("https://example.test/")
    frame = page.frames[1]
    frame.wait_for_selector("p")
    # Trusted Types blocks a javascript: URL that page script navigates to (not a clicked bookmark), so run the source.
    page.evaluate(SOURCES["allow-text-selection"].rstrip().rstrip(";"))
    style = "getComputedStyle({}).userSelect"
    assert page.evaluate(style.format("host.shadowRoot.querySelector('p')")) == "text"
    assert frame.evaluate(style.format("document.querySelector('p')")) == "text"


LOCKED = """<style>* { user-select: none }</style><div oncopy="return false"><p>doc</p></div><script>
  for (const t of ["selectstart", "copy", "contextmenu", "keydown"])
    document.addEventListener(t, e => e.preventDefault(), true)
</script>"""


def serve_locked(page):
    csp = {"Content-Security-Policy": "style-src 'none'; require-trusted-types-for 'script'"}
    page.context.route("**/*", lambda r: r.fulfill(body=LOCKED, content_type="text/html", headers=csp))


def assert_unlocked(page):
    page.wait_for_function("getComputedStyle(document.querySelector('p')).userSelect === 'text'")
    for event in ("new Event('selectstart'", "new ClipboardEvent('copy'", "new MouseEvent('contextmenu'",
                  "new KeyboardEvent('keydown'"):
        assert page.evaluate(
            f"() => document.querySelector('p').dispatchEvent({event}, {{bubbles: true, cancelable: true}}))"), event


def test_enable_gdocs_copy_opens_and_unlocks_in_one_click(page):
    serve_locked(page)
    page.goto("https://docs.google.com/document/d/abc/edit")
    with page.expect_popup() as popup:
        open_bookmark(page, "enable-gdocs-copy")
    assert_unlocked(popup.value)


def test_enable_gdocs_copy_blocked_popup_uses_same_tab(page):
    serve_locked(page)
    page.goto("https://docs.google.com/document/d/abc/edit")
    page.evaluate("window.open = () => null")
    open_bookmark(page, "enable-gdocs-copy")
    page.wait_for_url("https://docs.google.com/document/d/abc/mobilebasic")


def test_enable_gdocs_copy_unlocks_plain_view(page):
    serve_locked(page)
    url = "https://docs.google.com/document/d/abc/mobilebasic"
    page.goto(url)
    open_bookmark(page, "enable-gdocs-copy")
    assert_unlocked(page)
    assert page.alerts == ["Selecting and copying are unlocked on this page."]
    assert page.url == url


def test_own_this_page(page):
    page.set_content("""<style>body { overflow: hidden }</style>
      <form autocomplete="off"><input></form><p oncopy="return false" style="user-select: none">x</p>""")
    run(page, "own-this-page")
    assert page.get_attribute("form", "autocomplete") == "on"
    assert page.evaluate("document.querySelector('p').oncopy === null")
    assert page.evaluate("getComputedStyle(document.body).overflowY") == "visible"
    assert page.evaluate("getComputedStyle(document.querySelector('p')).userSelect") == "text"
