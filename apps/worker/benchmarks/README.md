# Healing benchmark suite

Runs nightly via `.github/workflows/nightly-healing.yml`. Measures the percentage
of workflows that self-heal across a fixed set of DOM mutations.

## Structure

```
benchmarks/
├── fixtures/             # HTML pages we host locally + mutation variants
├── workflows/            # canonical workflows that should run on the originals
├── mutations.py          # 5 mutation classes applied to each fixture
└── run_benchmark.py      # entrypoint — runs workflows × mutations, reports rate
```

## Mutation classes

1. **Renamed button text** — `Apply` → `Apply now`
2. **Restructured DOM** — same content, different nesting / ARIA labels
3. **Added modal** — a cookie banner appears before the target element
4. **A/B variant** — alternate layout for the same page
5. **Hostile** — buttons swapped, decoy buttons added with similar text

## Pass criterion

CI fails the nightly job (and pages on-call) if healing rate drops below 70%.
This guards the differentiator — the moment self-heal regresses, we know.

## Skeleton — TODO

Real fixtures live in `fixtures/` (currently empty). The `run_benchmark.py`
loop, mutation engine, and metrics reporter are stubs ready for week-4 work.
