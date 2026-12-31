# oys-bookmarklets

Bookmarklets you can drag to your bookmarks bar: <https://texarkanine.github.io/oys-bookmarklets/>

## Add a bookmarklet

1. Create `bookmarklets/<name>/README.md`. Start it with `# <display name>`, a blank line, and a one-paragraph summary. The display name labels the button and becomes the bookmark's name.
2. Add one of these beside it:
   - `<name>.js` for one script that works everywhere
   - `<name>-<browser>.js` for each browser (`chrome`, `edge`, `firefox`, `safari`)
   - `<name>.bundle`, a list of other bookmarklets to run in order
3. Add the folder to `release-please-config.json`.
4. Run `.summem/summem start bookmarklets/<name>`.

The build fails if a folder breaks these rules.

Each bookmark starts with a `/*<name>_<version>_<release date>_<page URL>_*/` comment. The build adds it from the release, so do not write a version in the script.

## Work on the site

```bash
make            # preview the site, strict (same as `make docs`)
make docs-dev   # preview without strict mode
make build      # strict build, as CI runs it
```

To run the tests:

```bash
uv sync --all-groups
uv run playwright install chromium
uv run pytest
```

## Releases

Each folder is its own [release-please](https://github.com/googleapis/release-please) component with its own release pull request, changelog and tags such as `view-passwords-v1.0.0`.

The deployed site builds each bookmarklet from its latest tag, so a change appears only when you merge that bookmarklet's release pull request. A bookmarklet with no release is not published. `own-this-page` uses the latest release of each member.

Use [Conventional Commits](https://www.conventionalcommits.org/); only `feat` and `fix` cause a release.

### How to merge

- **release-please pull requests:** rebase-merge.
- **Feature pull requests:** squash-merge. The pull request title becomes the changelog entry of every bookmarklet the pull request touches, so change one bookmarklet per pull request.

Local preview shows your working copy. To preview what would be deployed, run `BOOKMARKLETS_SOURCE=released make`.
