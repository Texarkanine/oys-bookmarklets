"""ProperDocs hook: turn each bookmarklets/<name>/ folder into a page.

A folder holds a README.md and exactly one of:
  <name>.js            one button
  <name>-<browser>.js  one button per browser
  <name>.bundle        the names of other bookmarklets, run in order
"""
import html
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

from properdocs.structure.files import File

ROOT = Path(__file__).resolve().parent.parent
BROWSERS = {"chrome": "Chrome", "edge": "Edge", "firefox": "Firefox", "safari": "Safari"}
CATALOG_MARKER = "<!-- catalog -->"


class BuildError(Exception):
    pass


@dataclass
class Bookmarklet:
    name: str
    title: str
    summary: str
    body: str
    version: str | None
    variants: dict = field(default_factory=dict)  # browser (None = all) -> source
    members: list = field(default_factory=list)


def to_url(source):
    return "javascript:" + quote(source, safe="!'()*-._~")


def _read_readme(folder):
    readme = folder / "README.md"
    if not readme.is_file():
        raise BuildError(f"{folder.name}: no README.md")
    match = re.match(r"# ([^\n]+)\n\n((?:[^\n]+\n?)+)(.*)", readme.read_text(encoding="utf-8"), re.S)
    if not match:
        raise BuildError(f"{folder.name}: README.md must start with '# Title', a blank line, and a summary")
    title, summary, body = match.groups()
    return title.strip(), " ".join(summary.split()), body.strip()


def _scripts(folder):
    name = folder.name
    found = {}
    for path in sorted(folder.glob("*.js")):
        if path.name == f"{name}.js":
            browser = None
        else:
            browser = path.stem.removeprefix(f"{name}-")
            if browser == path.stem or browser not in BROWSERS:
                raise BuildError(f"{name}: unexpected script {path.name}; use {name}.js or {name}-<browser>.js "
                                 f"with a browser from {sorted(BROWSERS)}")
        found[browser] = path.read_text(encoding="utf-8")
    if None in found and len(found) > 1:
        raise BuildError(f"{name}: has both {name}.js and browser variants")
    return found


def _combine(bundle, found):
    members = [found.get(m) for m in bundle.members]
    if not members or any(m is None or m.members for m in members):
        raise BuildError(f"{bundle.name}: the bundle must list existing bookmarklets that are not bundles")
    browsers = sorted({b for m in members for b in m.variants if b}) or [None]
    for browser in browsers:
        parts = []
        for member in members:
            source = member.variants.get(browser, member.variants.get(None))
            if source is None:
                raise BuildError(f"{bundle.name}: {member.name} has no script for {browser}")
            parts.append(source.rstrip("\n"))
        bundle.variants[browser] = "\n;\n".join(parts) + "\n"


def load(root=ROOT):
    root = Path(root)
    manifest = root / ".release-please-manifest.json"
    versions = json.loads(manifest.read_text()) if manifest.is_file() else {}
    found = {}
    for folder in sorted(p for p in (root / "bookmarklets").iterdir() if p.is_dir()):
        name = folder.name
        item = Bookmarklet(name, *_read_readme(folder), versions.get(f"bookmarklets/{name}"))
        item.variants = _scripts(folder)
        bundle = folder / f"{name}.bundle"
        if bundle.is_file():
            if item.variants:
                raise BuildError(f"{name}: has both a bundle list and scripts")
            lines = (line.strip() for line in bundle.read_text(encoding="utf-8").splitlines())
            item.members = [line for line in lines if line and not line.startswith("#")]
        elif not item.variants:
            raise BuildError(f"{name}: no {name}.js, {name}-<browser>.js or {name}.bundle")
        found[name] = item
    for item in found.values():
        if item.members:
            _combine(item, found)
    return list(found.values())


def buttons(item):
    links = []
    for browser, source in item.variants.items():
        label = item.name if browser is None else f"{item.name} ({BROWSERS[browser]})"
        links.append(f'<a class="md-button md-button--primary bookmarklet" href="{html.escape(to_url(source))}" '
                     f'title="Drag to your bookmarks bar">{label}</a>')
    return f'<p class="bookmarklets">{" ".join(links)}</p>'


def page(item):
    out = [f"# {item.title}", "", item.summary, "",
           "**Drag to your bookmarks bar:**", "", buttons(item), "",
           f"Version: {item.version or 'unreleased'}", "", item.body, ""]
    if item.members:
        out += ["## Includes", ""] + [f"- [{m}]({m}.md)" for m in item.members] + [""]
    for browser, source in item.variants.items():
        heading = "Source" if browser is None else f"Source for {BROWSERS[browser]}"
        out += [f"## {heading}", "", "````javascript", source.rstrip("\n"), "````", ""]
    return "\n".join(out)


def catalog(items):
    items = sorted(items, key=lambda i: bool(i.members))  # bundles after what they bundle
    return "\n".join(
        f"## [{i.name}](bookmarklets/{i.name}.md)\n\n{i.summary}\n\n{buttons(i)}\n" for i in items)


def on_files(files, config):
    for item in load():
        files.append(File.generated(config, f"bookmarklets/{item.name}.md", content=page(item)))
    return files


def on_page_markdown(markdown, page, **kwargs):
    if CATALOG_MARKER in markdown:
        return markdown.replace(CATALOG_MARKER, catalog(load()))
    return markdown


def on_serve(server, config, builder):
    server.watch(str(ROOT / "bookmarklets"))
    return server
