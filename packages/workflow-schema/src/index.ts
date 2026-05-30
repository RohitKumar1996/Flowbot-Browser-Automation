import { z } from 'zod';

// Action kinds the executor understands. Each kind has its own input shape.
// All actions are *intent-based*: we never store CSS selectors. The selector
// is resolved at execution time against the live accessibility tree.
export const NavigateStep = z.object({
  kind: z.literal('navigate'),
  url: z.string().url(),
  waitFor: z.enum(['load', 'domcontentloaded', 'networkidle']).default('load'),
});

export const ClickStep = z.object({
  kind: z.literal('click'),
  intent: z.string().min(1).describe('Plain-English description of what to click'),
  role: z.string().optional().describe('Optional ARIA role hint (button, link, ...)'),
});

export const FillStep = z.object({
  kind: z.literal('fill'),
  intent: z.string().min(1).describe('Plain-English description of the field'),
  value: z.string().describe('Literal value or {{templated}} reference to run input'),
  secret: z.boolean().default(false),
});

export const ExtractStep = z.object({
  kind: z.literal('extract'),
  intent: z.string().min(1).describe('What to extract — "all job titles", "the price"'),
  as: z.string().min(1).describe('Variable name to bind the result to'),
  multiple: z.boolean().default(false),
});

export const WaitStep = z.object({
  kind: z.literal('wait'),
  condition: z.string().min(1).describe('Plain-English condition to wait for'),
  timeoutMs: z.number().int().positive().max(60_000).default(10_000),
});

export const AssertStep = z.object({
  kind: z.literal('assert'),
  intent: z.string().min(1).describe('Condition that must be true for the run to continue'),
});

export const Step = z.discriminatedUnion('kind', [
  NavigateStep,
  ClickStep,
  FillStep,
  ExtractStep,
  WaitStep,
  AssertStep,
]);
export type Step = z.infer<typeof Step>;

export const WorkflowInput = z.object({
  name: z.string().min(1),
  description: z.string().default(''),
  steps: z.array(Step).min(1),
});
export type WorkflowInput = z.infer<typeof WorkflowInput>;

export const Workflow = WorkflowInput.extend({
  id: z.string().uuid(),
  orgId: z.string().min(1),
  version: z.number().int().nonnegative(),
  createdAt: z.string().datetime(),
  updatedAt: z.string().datetime(),
});
export type Workflow = z.infer<typeof Workflow>;

export const RunStatus = z.enum(['pending', 'running', 'succeeded', 'failed', 'cancelled']);
export type RunStatus = z.infer<typeof RunStatus>;

export const StepResult = z.object({
  stepIndex: z.number().int().nonnegative(),
  status: z.enum(['ok', 'repaired', 'failed', 'skipped']),
  startedAt: z.string().datetime(),
  finishedAt: z.string().datetime().nullable(),
  output: z.unknown().optional(),
  error: z.string().nullable().default(null),
  repairPatch: Step.optional(),
});
export type StepResult = z.infer<typeof StepResult>;

export const Run = z.object({
  id: z.string().uuid(),
  orgId: z.string().min(1),
  workflowId: z.string().uuid(),
  workflowVersion: z.number().int().nonnegative(),
  status: RunStatus,
  input: z.record(z.unknown()).default({}),
  results: z.array(StepResult).default([]),
  startedAt: z.string().datetime(),
  finishedAt: z.string().datetime().nullable(),
  error: z.string().nullable().default(null),
});
export type Run = z.infer<typeof Run>;

// Wire format for the SSE log stream from worker → api → web.
export const RunEvent = z.discriminatedUnion('type', [
  z.object({
    type: z.literal('run.started'),
    runId: z.string().uuid(),
    at: z.string().datetime(),
  }),
  z.object({
    type: z.literal('step.started'),
    runId: z.string().uuid(),
    stepIndex: z.number().int(),
    at: z.string().datetime(),
  }),
  z.object({
    type: z.literal('step.finished'),
    runId: z.string().uuid(),
    stepIndex: z.number().int(),
    result: StepResult,
    at: z.string().datetime(),
  }),
  z.object({
    type: z.literal('repair.started'),
    runId: z.string().uuid(),
    stepIndex: z.number().int(),
    originalError: z.string(),
    at: z.string().datetime(),
  }),
  z.object({
    type: z.literal('repair.finished'),
    runId: z.string().uuid(),
    stepIndex: z.number().int(),
    patch: Step,
    at: z.string().datetime(),
  }),
  z.object({
    type: z.literal('run.finished'),
    runId: z.string().uuid(),
    status: RunStatus,
    at: z.string().datetime(),
  }),
]);
export type RunEvent = z.infer<typeof RunEvent>;
