# Architecture

## Request flow

```
┌───────────┐  record    ┌───────────┐  enqueue   ┌───────────┐
│ extension │ ─────────▶ │    api    │ ─────────▶ │   redis   │
└───────────┘            └───────────┘            └───────────┘
                              │                          │
                              │ SSE                      │ BLPOP
                              ▼                          ▼
                         ┌──────────┐  publish     ┌──────────┐
                         │   web    │ ◀─────────── │  worker  │
                         └──────────┘              └──────────┘
                                                        │
                                          ┌─────────────┼─────────────┐
                                          ▼             ▼             ▼
                                     ┌─────────┐  ┌─────────┐  ┌──────────┐
                                     │postgres │  │ qdrant  │  │playwright│
                                     │ (state) │  │(repairs)│  │ (browser)│
                                     └─────────┘  └─────────┘  └──────────┘
```

## Service responsibilities

**`apps/api`** — auth, CRUD over workflows/runs, enqueues runs into Redis,
streams events to the dashboard via SSE. Stateless behind a load balancer.

**`apps/worker`** — long-running BLPOP loop. For each run: spins up an
isolated Playwright context, drives a LangGraph state machine through the
workflow steps, invokes the repair sub-agent on failure, persists new
workflow versions, publishes events to Redis. Horizontally scaled.

**`apps/web`** — Next.js dashboard. Server components do the CRUD reads,
client components subscribe to the SSE event stream for live runs.

**`apps/extension`** — WXT MV3 Chrome extension. Captures user actions as
intent-based steps, POSTs the workflow to the api on save.

## The repair loop

The differentiator. Defined in [`apps/worker/sbp_worker/executor.py`](../apps/worker/sbp_worker/executor.py).

1. **Step fails** — selector resolution miss, Playwright timeout, assertion
2. **Snapshot** — capture accessibility tree (filtered to interactive roles)
3. **Cache lookup** — Qdrant, keyed by `(workflow_id, step_index, dom_hash)`
4. **LLM proposes patch** — only if cache miss. Cached after success.
5. **Validate** — patch must parse against the Zod-generated `Step` schema
6. **Retry** — patched step runs in the same browser context
7. **Persist** — successful patch creates `workflow_version + 1`. Running
   executions stay pinned to the version they started with.
8. **Budget** — at most `MAX_REPAIRS_PER_RUN` per run (default 3). Beyond
   that the run fails. Per-run budget caps cost-per-failure.

## Multi-tenant isolation

| Layer | Mechanism |
|---|---|
| Auth | Dev: `X-Org-Id` header; prod: Clerk JWT → org_id claim |
| Data | Every query filters by `org_id`. Postgres RLS planned for week 5. |
| Browser | New `BrowserContext` per run. Closed at end. Never reused. |
| Egress | Per-tenant proxy planned. Currently shared. |
| Storage | Cookies/storage encrypted-at-rest per `(tenant, workflow)`. Planned. |

## The schema as contract

`packages/workflow-schema/src/index.ts` is the single source of truth. Zod
schema generates TypeScript types directly (extension, web) and a Pydantic
mirror at `apps/{api,worker}/sbp_*/schema_gen.py` (api, worker). CI runs
`pnpm schema:check` and rejects PRs that change the Zod schema without
regenerating Python.

## Observability layers (planned, see ADR 0005)

- **Errors** — Sentry SDK in api + worker + web
- **Agent traces** — LangSmith on the LangGraph executor
- **Metrics + logs** — OpenTelemetry → Grafana Cloud

Three tools because they answer different questions: "did anything blow up,"
"what did the agent think," and "what does steady-state look like."

## Why these choices

The interesting tradeoffs live in `docs/adr/`. The summaries:

- **0002** — LangGraph over CrewAI: state machine fits the executor/repair split better than role-playing agents
- **0003** — Clerk over Auth.js: ships in a day, includes orgs and SSO
- **0004** — Qdrant over pgvector: hot path doesn't compete with OLTP for cache
- **0005** — Three observability tools instead of one because they're not interchangeable
