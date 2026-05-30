# ADR 0003 — Clerk for auth

**Status**: accepted · **Date**: 2026-05-29

## Context

We need multi-tenant auth with organizations, member roles, and SSO on the
higher tier — all from week 1. Auth.js, Supabase Auth, WorkOS, and Clerk
were the candidates.

## Decision

Clerk.

- Orgs primitive built-in — no schema design to ship in week 1
- SSO on the higher tier without us touching SAML
- React/Next.js components are well-maintained; ships in a day
- JWT format means our FastAPI gateway can verify with a public key — no
  callback round trips

## Consequences

**Good**: we get auth out of the critical path. The team's auth knowledge
goes into product features instead.

**Bad**: vendor lock-in on a critical path. The exit door:
- Our `Principal` dataclass is the only thing the rest of the app knows
- A `clerk_verify_jwt()` function returns a `Principal`
- Swapping providers means replacing one function

**Cost**: ~$25/month base, scales with MAUs. We'll re-evaluate at 5K MAU
when it crosses ~$500/month and a custom build is worth a week.

## Migration path

Today: `DEV_AUTH=1` trusts the `X-Org-Id` header. Production cutover is
implementing `Principal require_principal()` to verify the Clerk JWT — see
TODO in `apps/api/sbp_api/auth.py`.
