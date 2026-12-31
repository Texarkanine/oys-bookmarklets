"""The build hook: how bookmarklet folders become buttons."""
import json
from urllib.parse import unquote

import pytest

import bookmarklets as hook


def make(root, name, files, readme=None):
    folder = root / "bookmarklets" / name
    folder.mkdir(parents=True)
    (folder / "README.md").write_text(readme or f"# {name}\n\nDoes {name}.\n")
    for filename, text in files.items():
        (folder / filename).write_text(text)


def load(root):
    return {b.name: b for b in hook.load(root)}


def test_url_round_trips_source():
    source = '(function () {\n  // 100% "quoted" #hash\n  return;\n})();\n'
    url = hook.to_url(source)
    assert url.startswith("javascript:")
    assert not set(url) & set(' "\n#<>')
    assert unquote(url[len("javascript:"):]) == source


def test_single_script_gets_one_button(tmp_path):
    make(tmp_path, "a-b", {"a-b.js": "A()"})
    assert load(tmp_path)["a-b"].variants == {None: "A()"}


def test_suffixed_scripts_become_browser_variants(tmp_path):
    make(tmp_path, "a", {"a-firefox.js": "F()", "a-chrome.js": "C()"})
    assert load(tmp_path)["a"].variants == {"chrome": "C()", "firefox": "F()"}


@pytest.mark.parametrize("files", [
    {},
    {"a.js": "1", "a-firefox.js": "2"},
    {"a-firefx.js": "1"},
    {"other.js": "1"},
    {"a.js": "1", "a.bundle": "a"},
])
def test_likely_mistakes_fail_the_build(tmp_path, files):
    make(tmp_path, "a", files)
    with pytest.raises(hook.BuildError):
        hook.load(tmp_path)


def test_bundle_runs_members_in_order(tmp_path):
    make(tmp_path, "one", {"one.js": "ONE() // trailing comment"})
    make(tmp_path, "two", {"two.js": "TWO()"})
    make(tmp_path, "all", {"all.bundle": "# comment\ntwo\n\none\n"})
    bundle = load(tmp_path)["all"]
    assert bundle.members == ["two", "one"]
    assert bundle.variants == {None: "TWO()\n;\nONE() // trailing comment\n"}


def test_bundle_splits_per_browser_when_a_member_does(tmp_path):
    make(tmp_path, "one", {"one.js": "ONE()"})
    make(tmp_path, "two", {"two-firefox.js": "F()", "two-chrome.js": "C()"})
    make(tmp_path, "all", {"all.bundle": "one\ntwo\n"})
    assert load(tmp_path)["all"].variants == {
        "chrome": "ONE()\n;\nC()\n",
        "firefox": "ONE()\n;\nF()\n",
    }


def test_bundle_rejects_unknown_member(tmp_path):
    make(tmp_path, "all", {"all.bundle": "nope\n"})
    with pytest.raises(hook.BuildError):
        hook.load(tmp_path)


def test_version_comes_from_release_manifest(tmp_path):
    make(tmp_path, "a", {"a.js": "1"})
    make(tmp_path, "b", {"b.js": "1"})
    (tmp_path / ".release-please-manifest.json").write_text(json.dumps({"bookmarklets/a": "1.2.0"}))
    found = load(tmp_path)
    assert (found["a"].version, found["b"].version) == ("1.2.0", None)


def test_every_folder_is_registered_for_release():
    names = {b.name for b in hook.load(hook.ROOT)}
    config = json.loads((hook.ROOT / "release-please-config.json").read_text())
    assert set(config["packages"]) == {f"bookmarklets/{n}" for n in names}
    for name in names:
        assert config["packages"][f"bookmarklets/{name}"]["component"] == name
        assert (hook.ROOT / "bookmarklets" / name / ".summem" / "config.toml").is_file()


def test_summary_is_only_the_first_paragraph(tmp_path):
    make(tmp_path, "a", {"a.js": "1"}, readme="# a\n\nFirst\nparagraph.\n\n## More\n\n- one\n- two\n")
    found = load(tmp_path)["a"]
    assert (found.summary, found.body) == ("First paragraph.", "## More\n\n- one\n- two")


def test_overview_lists_bundles_last(tmp_path):
    make(tmp_path, "a-bundle", {"a-bundle.bundle": "zed\n"})
    make(tmp_path, "zed", {"zed.js": "1"})
    listing = hook.catalog(hook.load(tmp_path))
    assert listing.index("## [zed]") < listing.index("## [a-bundle]")
