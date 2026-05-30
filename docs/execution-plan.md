# Execution plan

Snapshot of the 8-week plan we're building against. Kept under version
control so it can be referenced (and revised) from PRs.

## What we're building

A multi-tenant SaaS where users record browser workflows once and an AI
agent runs them forever, self-healing when the target site changes. Three
surfaces — Chrome extension, web dashboard, public API — share one backend.

The differentiator is the **repair sub-agent**. When a step fails, the
agent reads the live DOM and a screenshot, proposes a patch, persists it as
a new workflow version, and resumes the run. Failures become a write to
the workflow, not a support ticket.

## 8-week sequence

Ordered by **technical risk**, not feature size.

| Week | Focus | Exit criterion |
|---|---|---|
| 1 | Foundation, auth, hello-world deploys | New engineer can clone, `pnpm bootstrap`, `pnpm dev`, log in within 15 min |
| 2 | Workflow schema + extension recorder | Record 5 steps on 3 sites; JSON makes sense to a human |
| 3 | Executor happy path | 80% of week-2 workflows execute end-to-end |
| 4 | Repair sub-agent + healing benchmark | ≥70% self-heal rate on the benchmark |
| 5 | Multi-tenant SaaS plumbing (RLS, Stripe metered) | Two test orgs, no cross-contamination, billing reconciles |
| 6 | Schedules, triggers, integrations | Daily 7am schedule → Slack webhook → Zapier |
| 7 | Observability + ops | Page on real failures, not noise; latency p95 per workflow |
| 8 | Polish + launch | Stranger from internet pays you without talking to a human |

## Definition of done

A user can install the extension, record a workflow on a real SaaS site,
save it, schedule it daily, run it 30 times across two weeks while the
target site ships two redesigns, and have **at least 28 of those runs
succeed** — either first try or after a transparent self-heal — without
contacting support. They're paying for it via Stripe. We have a Grafana
dashboard that proves the above to a Series A lead.

## Hard problems and their containment

| Problem | Containment |
|---|---|
| Selectors break on redesign | Steps store **intent**, never selectors. Resolved at runtime against the accessibility tree. |
| Repair agent makes things worse | Every patch is a new version with a diff. Users can revert. Healing benchmark blocks deploys below threshold. |
| CAPTCHA / bot detection | Residential proxies, fingerprint randomization, optional 2Captcha. For users' own accounts only. |
| LLM cost per run | Cache repair patches in Qdrant keyed by `(workflow_id, step_index, dom_hash)`. Same break heals from cache. |
| Multi-tenant browser isolation | One `BrowserContext` per run, never reused. gVisor sandbox in prod. |
| Concurrent runs vs. mid-run repair | Runs pin to a workflow version at start. Repair creates `version + 1`. |

## Current state

See [README.md](../README.md#status) for what's implemented vs. stubbed.
