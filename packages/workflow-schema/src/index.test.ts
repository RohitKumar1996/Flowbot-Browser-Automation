import { describe, expect, it } from 'vitest';
import { Step, WorkflowInput } from './index.js';

describe('Step', () => {
  it('parses a click step', () => {
    expect(Step.parse({ kind: 'click', intent: 'apply button' })).toMatchObject({
      kind: 'click',
      intent: 'apply button',
    });
  });

  it('rejects unknown kinds', () => {
    expect(() => Step.parse({ kind: 'teleport', intent: 'x' })).toThrow();
  });

  it('requires non-empty intent', () => {
    expect(() => Step.parse({ kind: 'click', intent: '' })).toThrow();
  });
});

describe('WorkflowInput', () => {
  it('requires at least one step', () => {
    expect(() => WorkflowInput.parse({ name: 'x', steps: [] })).toThrow();
  });

  it('accepts a minimal workflow', () => {
    const w = WorkflowInput.parse({
      name: 'Login',
      steps: [
        { kind: 'navigate', url: 'https://example.com' },
        { kind: 'fill', intent: 'email field', value: '{{email}}' },
        { kind: 'click', intent: 'sign in' },
      ],
    });
    expect(w.steps).toHaveLength(3);
  });
});
