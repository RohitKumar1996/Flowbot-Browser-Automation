# Contributing

## Branch naming

`<type>/<short-slug>` where type is one of `feat`, `fix`, `chore`, `docs`, `refactor`, `test`.
Example: `feat/repair-agent-cache`.

## Commit format

[Conventional Commits](https://www.conventionalcommits.org/). Enforced by `commitlint`
in the pre-commit hook.

```
feat(worker): cache repair patches in qdrant
fix(api): respect tenant scope on workflow list
docs(adr): add 0007 — choosing langgraph over crewai
```

## Pull requests

1. Open against `main`, fill in the PR template
2. Wait for green CI — lint, typecheck, unit, build, schema sync, e2e smoke
3. At least one approving review (code-owner review required for `infra/`,
   `packages/workflow-schema/`, `apps/api/migrations/`)
4. Squash merge — keeps `main` history linear and revertable

## Architectural changes

Anything that affects how services talk to each other, what's stored where, or
which technologies we use needs an ADR. Copy `docs/adr/0001-record-architecture-decisions.md`
to a new file and number it. ADRs are immutable once merged — supersede with a
new ADR.

## Workflow schema changes

`packages/workflow-schema/` is the contract between extension, api, and worker.
After editing the Zod schema, run:

```bash
pnpm schema:sync     # regenerates Pydantic models
pnpm schema:check    # fails if generated files are out of date
```

CI runs `schema:check` and rejects the PR if generated files weren't committed.

## Local preflight

`scripts/preflight.sh` runs the same checks CI runs. Run it before pushing.
