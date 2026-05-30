#!/usr/bin/env bash
# Run the same checks CI runs, locally. Exit non-zero on the first failure.
set -euo pipefail

cd "$(dirname "$0")/.."

echo "==> pnpm install"
pnpm install --frozen-lockfile

echo "==> uv sync"
uv sync

echo "==> lint"
pnpm lint
uv run ruff check apps packages

echo "==> typecheck"
pnpm typecheck
uv run mypy apps/api apps/worker

echo "==> schema sync check"
pnpm schema:check

echo "==> test"
pnpm test
uv run pytest

echo "==> build"
pnpm build

echo "OK"
