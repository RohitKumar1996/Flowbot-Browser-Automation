# Runbook

Incident playbooks. Linked from every PagerDuty alert. Update after every
incident — the post-mortem is incomplete without a runbook delta.

## Top-priority alerts

### 1. `api_5xx_rate > 1%` (5m window)

**Most likely**: DB down or Redis unreachable. Hit `/ready` from the alert
dashboard — it pings both. Check Sentry for the actual exception.

**Quick checks**:
```bash
curl https://api.sbp.example/ready
fly logs --app sbp-api-prod | tail -200
```

**Mitigations**:
- DB connection exhaustion → restart api (Fly): `flyctl machine restart`
- Redis cluster down → fail over (managed) or scale down workers to drain queue
- Bad deploy → `flyctl releases rollback`

### 2. `worker_queue_depth > 500`

**Most likely**: workers are stuck (page hung, browser leaked) or there's a
traffic spike. Check the Grafana dashboard for run latency p95.

**Mitigations**:
- Scale workers: `kubectl scale deploy/sbp-worker -n sbp --replicas=20`
- If individual pods are pinned: `kubectl delete pod -l app=sbp-worker --field-selector=status.phase=Running` (rolling)
- Check `RUN_TIMEOUT_S` — runs over budget should be killing themselves; if not, the LangGraph recursion limit may need bumping

### 3. `healing_rate < 70%` (nightly benchmark)

The repair sub-agent regressed. **Do not deploy** until resolved.

**Investigation**:
1. Download the artifact: `gh run download <run-id>`
2. Diff against last week's report — which mutation class regressed?
3. Check `repair_cache` hit rate — a poisoned cache entry can mask the real failure
4. If a recent PR changed `apps/worker/sbp_worker/llm.py` or `repair_cache.py`, revert and re-benchmark

### 4. `llm_cost_per_run > $0.50` (1h window)

The cache isn't doing its job. Hot path is hitting the LLM every run.

**Quick checks**:
- `redis-cli --scan --pattern 'runs:queue' | wc -l` — queue full?
- Qdrant health: `curl http://qdrant:6333/healthz`
- LangSmith — which step is repeatedly failing?

**Mitigations**:
- Increase cache TTL if a target site is consistently churning
- Throttle the offending workflow: `UPDATE workflows SET disabled=true WHERE id=...`
- Drop the run cap on a known-broken workflow to surface it to the user faster

### 5. Stripe webhook backlog

Billing reconciliation is failing. Treat as P1 — money on the line.

```bash
# Check Stripe dashboard → Developers → Webhooks → recent deliveries
# Then in our logs:
fly logs --app sbp-api-prod | grep stripe.webhook
```

Stripe retries with backoff for 3 days. We have time, but don't let it pile up.

### 6. Target site is blocking us (mass CAPTCHA)

Customer reports their runs all started failing the same minute. Look at
`error LIKE '%captcha%' OR error LIKE '%blocked%'` across runs.

**Mitigations**:
- Rotate the residential proxy pool
- Suggest the customer add a 2Captcha key to their workspace
- If the site is unrecoverable, communicate to the customer — this is honest, not weak

## Post-incident

1. File the incident in the on-call channel within 1 hour
2. Postmortem doc in `docs/incidents/YYYY-MM-DD-slug.md`
3. PR adds: (a) a runbook section if a new failure class, (b) an alert if we
   didn't get paged, (c) a regression test
4. Schedule the review meeting within 5 business days
