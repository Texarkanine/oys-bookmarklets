"""The build hook: how bookmarklet folders become buttons."""
import json
import re
import subprocess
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


def git(root, *args):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.test",
                    "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args], check=True, capture_output=True)


def release(root, *tags):
    git(root, "add", "-A")
    git(root, "commit", "-qm", "x", "--allow-empty")
    for tag in tags:
        git(root, "tag", tag)


def released(root):
    return {b.name: b for b in hook.load(root, released=True)}


def test_released_build_reads_the_latest_tag_not_the_working_copy(tmp_path):
    git(tmp_path, "init", "-q")
    make(tmp_path, "a", {"a.js": "OLD"})
    release(tmp_path, "a-v1.9.0")
    (tmp_path / "bookmarklets/a/a.js").write_text("TAGGED")
    (tmp_path / "bookmarklets/a/CHANGELOG.md").write_text("# Changelog\n\n## 1.10.0\n")
    release(tmp_path, "a-v1.10.0")
    (tmp_path / "bookmarklets/a/a.js").write_text("UNRELEASED")
    found = released(tmp_path)["a"]
    assert found.variants == {None: "TAGGED"}
    assert re.fullmatch(r"\d{4}-\d\d-\d\d-[0-9a-f]{7,}", found.version)
    assert load(tmp_path)["a"].variants == {None: "UNRELEASED"}


def test_released_build_hides_what_was_never_released(tmp_path):
    git(tmp_path, "init", "-q")
    make(tmp_path, "a", {"a.js": "A"})
    make(tmp_path, "b", {"b.js": "B"})
    release(tmp_path, "a-v1.0.0")
    assert list(released(tmp_path)) == ["a"]


def test_released_bundle_uses_each_members_latest_release(tmp_path):
    git(tmp_path, "init", "-q")
    make(tmp_path, "one", {"one.js": "ONE"})
    make(tmp_path, "two", {"two.js": "TWO"})
    make(tmp_path, "all", {"all.bundle": "one\ntwo\n"})
    release(tmp_path, "all-v1.0.0", "one-v1.0.0")
    assert list(released(tmp_path)) == ["one"]  # the bundle waits for every member
    release(tmp_path, "two-v1.0.0")
    (tmp_path / "bookmarklets/one/one.js").write_text("ONE2")
    release(tmp_path, "one-v1.0.1")
    assert released(tmp_path)["all"].variants == {None: "ONE2\n;\nTWO\n"}


def test_releases_are_named_by_date_and_commit_not_semver(tmp_path):
    git(tmp_path, "init", "-q")
    make(tmp_path, "a", {"a.js": "1"})
    release(tmp_path, "a-v1.0.0")
    (tmp_path / "bookmarklets/a/CHANGELOG.md").write_text(
        "# Changelog\n\n## [1.0.1](https://example.test/compare) (2000-01-01)\n\n* two\n\n## 1.0.0 (2000-01-01)\n")
    release(tmp_path, "a-v1.0.1")
    found = released(tmp_path)["a"]
    first = released_label(tmp_path, "a-v1.0.0")
    assert found.version == released_label(tmp_path, "a-v1.0.1") != first
    assert f"## [{found.version}](https://example.test/compare)\n" in found.changelog
    assert f"## {first}\n" in found.changelog
    assert "1.0." not in found.changelog


def test_working_copy_is_not_labelled_as_a_release(tmp_path):
    make(tmp_path, "a", {"a.js": "1"})
    assert load(tmp_path)["a"].version is None


def released_label(root, tag):
    out = subprocess.run(["git", "-C", str(root), "log", "-1", "--format=%cs-%h", tag],
                         check=True, capture_output=True, text=True)
    return out.stdout.strip()
