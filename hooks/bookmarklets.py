"""ProperDocs hook: turn each bookmarklets/<name>/ folder into a page.

A folder holds a README.md and exactly one of:
  <name>.js            one button
  <name>-<browser>.js  one button per browser
  <name>.bundle        the names of other bookmarklets, run in order

By default pages are built from the working copy. With BOOKMARKLETS_SOURCE=released
(the deployed site), each folder is read from its latest <name>-v<x.y.z> tag, and a
bookmarklet with no tag is left out.
"""
import html
import json
import os
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

from properdocs.structure.files import File

ROOT = Path(__file__).resolve().parent.parent
BROWSERS = {"chrome": "Chrome", "edge": "Edge", "firefox": "Firefox", "safari": "Safari"}
CATALOG_MARKER = "<!-- catalog -->"
SITE_URL = "https://texarkanine.github.io/oys-bookmarklets/"  # as site_url in properdocs.yaml


class BuildError(Exception):
    pass


@dataclass
class Bookmarklet:
    name: str
    title: str
    summary: str
    body: str
    version: str | None
    changelog: str = ""
    variants: dict = field(default_factory=dict)  # browser (None = all) -> source
    members: list = field(default_factory=list)

    @property
    def stamp(self):
        """Name, version and, once released, the release date from the changelog."""
        parts = [self.name, self.version or "unreleased"]
        heading = rf"^## \[?{re.escape(self.version or '')}\b.*\((\d{{4}}-\d\d-\d\d)\)\s*$"
        released = self.version and re.search(heading, self.changelog, re.M)
        if released:
            parts.append(released[1])
        return "_".join(parts)  # no spaces: Chromium shows them as %20

    @property
    def header(self):
        """The comment that opens both the bookmark URL and the Source block."""
        return f"/*{self.stamp}_{SITE_URL}bookmarklets/{self.name}/_*/"


def to_url(item, source):
    # The stamp stays unencoded so it can be read in the browser's "edit bookmark" box.
    return f"javascript:{item.header}" + quote(source, safe="!'()*-._~")


def _git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, encoding="utf-8").stdout


def _latest_release(root, name):
    """Return (version, tag) for the highest release tag of *name*, or None."""
    found = []
    for tag in _git(root, "tag", "--list", f"{name}-v*").split():
        match = re.fullmatch(re.escape(name) + r"-v(\d+)\.(\d+)\.(\d+)", tag)
        if match:
            found.append((tuple(map(int, match.groups())), tag))
    if not found:
        return None
    version, tag = max(found)
    return ".".join(map(str, version)), tag


def _files_at(root, tag, name):
    paths = _git(root, "ls-tree", "--name-only", tag, f"bookmarklets/{name}/").splitlines()
    return {Path(p).name: _git(root, "show", f"{tag}:{p}") for p in paths if Path(p).suffix in (".md", ".js", ".bundle")}


def _files_on_disk(folder):
    return {p.name: p.read_text(encoding="utf-8") for p in folder.iterdir()
            if p.is_file() and p.suffix in (".md", ".js", ".bundle")}


def _read_readme(name, files):
    if "README.md" not in files:
        raise BuildError(f"{name}: no README.md")
    match = re.match(r"# ([^\n]+)\n\n((?:[^\n]+\n?)+)(.*)", files["README.md"], re.S)
    if not match:
        raise BuildError(f"{name}: README.md must start with '# Title', a blank line, and a summary")
    title, summary, body = match.groups()
    return title.strip(), " ".join(summary.split()), body.strip()


def _scripts(name, files):
    found = {}
    for filename in sorted(f for f in files if f.endswith(".js")):
        stem = filename.removesuffix(".js")
        if stem == name:
            browser = None
        else:
            browser = stem.removeprefix(f"{name}-")
            if browser == stem or browser not in BROWSERS:
                raise BuildError(f"{name}: unexpected script {filename}; use {name}.js or {name}-<browser>.js "
                                 f"with a browser from {sorted(BROWSERS)}")
        found[browser] = files[filename]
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
            parts.append(f"/*{member.stamp}*/\n" + source.rstrip("\n"))
        bundle.variants[browser] = "\n;\n".join(parts) + "\n"


def load(root=ROOT, released=None):
    root = Path(root)
    if released is None:
        released = os.environ.get("BOOKMARKLETS_SOURCE") == "released"
    manifest = root / ".release-please-manifest.json"
    versions = json.loads(manifest.read_text()) if manifest.is_file() else {}
    found = {}
    for folder in sorted(p for p in (root / "bookmarklets").iterdir() if p.is_dir()):
        name = folder.name
        if released:
            release = _latest_release(root, name)
            if not release:
                continue
            version, files = release[0], _files_at(root, release[1], name)
        else:
            version, files = versions.get(f"bookmarklets/{name}"), _files_on_disk(folder)
        item = Bookmarklet(name, *_read_readme(name, files), version, files.get("CHANGELOG.md", ""))
        item.variants = _scripts(name, files)
        bundle = files.get(f"{name}.bundle")
        if bundle is not None:
            if item.variants:
                raise BuildError(f"{name}: has both a bundle list and scripts")
            lines = (line.strip() for line in bundle.splitlines())
            item.members = [line for line in lines if line and not line.startswith("#")]
        elif not item.variants:
            raise BuildError(f"{name}: no {name}.js, {name}-<browser>.js or {name}.bundle")
        found[name] = item
    for item in list(found.values()):
        if not item.members:
            continue
        if released and not all(member in found for member in item.members):
            del found[item.name]  # a bundle waits until every member has a release
            continue
        _combine(item, found)
    return list(found.values())


def buttons(item):
    links = []
    for browser, source in item.variants.items():
        label = item.title if browser is None else f"{item.title} ({BROWSERS[browser]})"
        links.append(f'<a class="md-button md-button--primary bookmarklet" href="{html.escape(to_url(item, source))}" '
                     f'title="Drag to your bookmarks bar">{html.escape(label)}</a>')
    return f'<p class="bookmarklets">{" ".join(links)}</p>'


def page(item, titles):
    out = [f"# {item.title}", "", item.summary, "",
           "**Drag to your bookmarks bar:**", "", buttons(item), "",
           f"Version: {item.version or 'unreleased'}", "", item.body, ""]
    if item.members:
        out += ["## Includes", ""] + [f"- [{titles[m]}](../{m}/index.md)" for m in item.members] + [""]
    for browser, source in item.variants.items():
        heading = "Source" if browser is None else f"Source for {BROWSERS[browser]}"
        out += [f"## {heading}", "", "````javascript", item.header, source.rstrip("\n"), "````", ""]
    return "\n".join(out)


def catalog(items):
    items = sorted(items, key=lambda i: bool(i.members))  # bundles after what they bundle
    return "\n".join(
        f"## [{i.title}](bookmarklets/{i.name}/index.md)\n\n{i.summary}\n\n{buttons(i)}\n" for i in items)


def changelog_page(item):
    entries = re.sub(r"\A# [^\n]*\n", "", item.changelog).strip()
    return f"# Changelog\n\n{entries or 'No releases yet.'}\n"


def on_files(files, config):
    items = load()
    titles = {item.name: item.title for item in items}
    for item in items:
        for filename, content in (("index.md", page(item, titles)), ("changelog.md", changelog_page(item))):
            files.append(File.generated(config, f"bookmarklets/{item.name}/{filename}", content=content))
    return files


def on_nav(nav, config, files):
    """Name each bookmarklet's section by its title, not as a prettified folder name."""
    titles = {item.name: item.title for item in load()}
    def walk(entries):
        for entry in entries:
            if entry.is_section:
                for child in entry.children:
                    parts = child.file.src_uri.split("/") if child.is_page else []
                    if parts[:1] == ["bookmarklets"] and parts[2:] == ["index.md"]:
                        entry.title = titles[parts[1]]
                walk(entry.children)
    walk(nav.items)
    return nav


def on_page_markdown(markdown, page, **kwargs):
    if CATALOG_MARKER in markdown:
        return markdown.replace(CATALOG_MARKER, catalog(load()))
    return markdown


def on_serve(server, config, builder):
    server.watch(str(ROOT / "bookmarklets"))
    return server
