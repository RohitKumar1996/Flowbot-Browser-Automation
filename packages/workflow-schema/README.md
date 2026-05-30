# @sbp/workflow-schema

The contract between extension, api, web, and worker. Zod is the source of
truth; Pydantic models are generated and committed.

## Why a single schema

Workflows flow:

```
extension ──POST──▶ api ──enqueue──▶ worker ──SSE──▶ api ──SSE──▶ web
```

Every hop deserializes and reserializes. If the shape drifts in one place,
runs fail at runtime in another. A single schema with generated Python types
catches drift at compile/CI time instead.

## Editing

1. Edit `src/index.ts`
2. Run `pnpm schema:sync` to regenerate `apps/{api,worker}/sbp_*/schema_gen.py`
3. Commit both the Zod change and the regenerated Python
4. CI runs `pnpm schema:check` and rejects the PR if anything's missing

## Why hand-written generator

Generic Zod → JSON-Schema → datamodel-codegen pipelines produce noisy Python
that's hard to review. The schema is small enough that a hand-written mapping
is clearer and forces us to make explicit decisions (discriminated unions,
field aliases like `as_`/`as`).
