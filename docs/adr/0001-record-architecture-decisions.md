# ADR 0001 — Record architecture decisions

**Status**: accepted · **Date**: 2026-05-29

## Context

We keep making structural decisions ("use LangGraph", "Qdrant not pgvector",
"three observability tools") and then forgetting why six months later. Code
review surfaces the "what" but not the "why we ruled out the alternatives."

## Decision

Use Architecture Decision Records, numbered and immutable. Format adapted
from Michael Nygard's template.

- Stored in `docs/adr/`, numbered sequentially
- Each ADR has: status, context, decision, consequences
- Once merged, ADRs are not edited. Supersede with a new ADR that
  references the original.
- An ADR is required for: technology choices, cross-service contracts,
  data-model decisions, security/privacy choices, anything that takes
  >2 hours to undo

## Consequences

**Good**: future-us has a paper trail. New hires read `docs/adr/` instead
of asking "why did we…?" in standup. Pull requests reference the relevant
ADR instead of relitigating it inline.

**Bad**: small friction on PRs that need an ADR. Solved by template — copy
this file, change the number.
