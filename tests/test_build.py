"""The build hook: how bookmarklet folders become buttons."""
import json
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


def test_url_is_a_readable_stamp_then_the_encoded_source():
    source = '(function () {\n  // 100% "quoted" #hash\n  return;\n})();\n'
    url = hook.to_url(hook.Bookmarklet("a-b", "t", "s", "", "1.2.3"), source)
    prefix = f"javascript:/*a-b_1.2.3_{hook.SITE_URL}bookmarklets/a-b/_*/"
    assert url.startswith(prefix)
    code = url[len(prefix):]
    assert not set(code) & set(' "\n#<>')
    assert unquote(code) == source
    assert " " not in url


def test_source_block_is_what_the_button_runs(tmp_path):
    make(tmp_path, "a", {"a.js": "A()\n"})
    item = load(tmp_path)["a"]
    block = hook.page(item, {"a": "a"}).split("````javascript\n")[1].split("\n````")[0]
    header, code = block.split("\n", 1)
    assert hook.to_url(item, item.variants[None]) == f"javascript:{header}" + hook.quote(code + "\n", safe="!'()*-._~")


def test_every_variant_button_is_stamped(tmp_path):
    make(tmp_path, "a", {"a-firefox.js": "F()", "a-chrome.js": "C()"})
    (tmp_path / ".release-please-manifest.json").write_text(json.dumps({"bookmarklets/a": "1.2.0"}))
    assert hook.buttons(load(tmp_path)["a"]).count('href="javascript:/*a_1.2.0_https://') == 2


@pytest.mark.parametrize("heading", [
    "## 1.2.0 (2026-01-02)",
    "## [1.2.0](https://example.test/compare/a-v1.1.0...a-v1.2.0) (2026-01-02)",
])
def test_stamp_carries_this_versions_release_date(heading):
    changelog = f"# Changelog\n\n{heading}\n\n## 1.1.0 (2025-05-05)\n"
    assert hook.Bookmarklet("a", "t", "s", "", "1.2.0", changelog).stamp == "a_1.2.0_2026-01-02"


def test_site_url_matches_the_site_config():
    assert f"site_url: {hook.SITE_URL}\n" in (hook.ROOT / "properdocs.yaml").read_text()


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
    assert bundle.variants == {
        None: "/*two_unreleased*/\nTWO()\n;\n/*one_unreleased*/\nONE() // trailing comment\n"}


def test_bundle_splits_per_browser_when_a_member_does(tmp_path):
    make(tmp_path, "one", {"one.js": "ONE()"})
    make(tmp_path, "two", {"two-firefox.js": "F()", "two-chrome.js": "C()"})
    make(tmp_path, "all", {"all.bundle": "one\ntwo\n"})
    assert load(tmp_path)["all"].variants == {
        "chrome": "/*one_unreleased*/\nONE()\n;\n/*two_unreleased*/\nC()\n",
        "firefox": "/*one_unreleased*/\nONE()\n;\n/*two_unreleased*/\nF()\n",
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


def test_buttons_are_named_by_the_readme_title(tmp_path):
    make(tmp_path, "a", {"a.js": "1"}, readme="# Copy & paste\n\nDoes a.\n")
    assert ">Copy &amp; paste</a>" in hook.buttons(load(tmp_path)["a"])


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
    assert (found.version, found.variants) == ("1.10.0", {None: "TAGGED"})
    assert "## 1.10.0" in found.changelog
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
    bundle = released(tmp_path)["all"]
    assert hook.to_url(bundle, "").startswith("javascript:/*all_1.0.0_https://")
    assert bundle.variants == {None: "/*one_1.0.1*/\nONE2\n;\n/*two_1.0.0*/\nTWO\n"}
