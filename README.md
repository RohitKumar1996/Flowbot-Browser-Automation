# Semantic Browser Automation Platform

Record browser workflows once. An AI agent runs them forever. When the target
site changes, a repair sub-agent reads the live DOM, patches the workflow, and
keeps going.

## Status

Early scaffold. The full execution plan lives in
[docs/execution-plan.md](docs/execution-plan.md). What's implemented:

| Surface | State |
|---|---|
| `apps/api` (FastAPI) | Workflows + runs CRUD, SSE log stream, Redis enqueue |
| `apps/worker` (LangGraph + Playwright) | Executor with intent-resolving tools, repair sub-agent, version-pinned runs |
| `apps/web` (Next.js) | Workflows list/detail, live run logs, version diff |
| `apps/extension` (WXT) | Recorder MVP: click/fill/navigate capture |
| `packages/workflow-schema` | Zod source of truth, generated Pydantic mirror |
| `docker-compose.yml` | Postgres, Redis, Qdrant, MinIO for local dev |
| CI | Lint, typecheck, unit tests, schema-sync check, container build |

What's stubbed (TODOs in code):

- Auth (Clerk integration) — current dev mode trusts `X-Org-Id` header
- Stripe billing
- Production deploys (Vercel / Fly / Helm)
- LLM client uses `ANTHROPIC_API_KEY` if set, otherwise a deterministic mock
- Healing benchmark suite (skeleton only)

## Quickstart

```bash
# Prerequisites: Node 20.11+, pnpm 9+, Python 3.12+, uv, Docker

pnpm bootstrap                  # install JS deps, copy .env files
docker compose up -d            # postgres, redis, qdrant, minio
uv sync                         # python deps for api + worker

# Run DB migrations
cd apps/api && uv run alembic upgrade head && cd ../..

# Start everything (api, worker, web, extension) in parallel
pnpm dev
```

Then:

- Dashboard: http://localhost:3000
- API docs: http://localhost:8000/docs
- Load extension: `chrome://extensions` → "Load unpacked" → `apps/extension/.output/chrome-mv3`

## Repository layout

See [docs/architecture.md](docs/architecture.md) for a tour. The short version:

```
apps/        # web, extension, api, worker, landing
packages/    # workflow-schema (the contract), ui, sdks
infra/       # terraform, helm, docker
docs/        # architecture, runbook, ADRs
.github/     # CI, PR template, CODEOWNERS
```

## How the repair loop works

1. Executor hits a step that fails (selector resolution, timeout, assertion)
2. Worker pauses, snapshots accessibility tree + screenshot
3. Repair sub-agent receives `(original_intent, dom_snapshot, error)` and proposes
   a patched step
4. Executor retries with the patch; on success the patch is persisted as a new
   workflow version
5. Running executions are pinned to the version they started with — patches
   never poison parallel runs

Patches are cached in Qdrant keyed by `(workflow_id, step_index, dom_hash)` so
the same break heals from cache on the next run.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a PR. The short rules:
Conventional Commits, one ADR per architectural change, branch protection on
`main` requires all CI checks plus one approving review.

## License

TBD — currently unlicensed (all rights reserved) while we decide between
Apache-2.0 and a source-available license.
# Flowbot-Browser-Automation
