# oys-bookmarklets

Bookmarklets you can drag to your bookmarks bar: <https://texarkanine.github.io/oys-bookmarklets/>

## Add a bookmarklet

1. Create `bookmarklets/<name>/README.md`. Start it with `# <name>`, a blank line, and a one-paragraph summary.
2. Add one of these beside it:
   - `<name>.js` for one script that works everywhere
   - `<name>-<browser>.js` for each browser (`chrome`, `edge`, `firefox`, `safari`)
   - `<name>.bundle`, a list of other bookmarklets to run in order
3. Add the folder to `release-please-config.json`.
4. Run `.summem/summem start bookmarklets/<name>`.

The build fails if a folder breaks these rules.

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

Each folder is its own [release-please](https://github.com/googleapis/release-please) component, with tags such as `view-passwords-v1.0.0`. Use [Conventional Commits](https://www.conventionalcommits.org/). Merge pull requests without squashing, so each bookmarklet keeps its own changelog entries.
