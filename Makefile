# `make` alone previews the docs site. Requires uv: https://docs.astral.sh/uv/

.PHONY: docs docs-dev build sync

docs: sync
	uv run properdocs serve --strict

# Same preview, but warnings (such as a broken link mid-edit) do not stop it.
docs-dev: sync
	uv run properdocs serve --no-strict

build: sync
	uv run properdocs build --strict

sync:
	@command -v uv >/dev/null || { echo "uv is not installed: https://docs.astral.sh/uv/" >&2; exit 1; }
	uv sync --group docs --frozen
