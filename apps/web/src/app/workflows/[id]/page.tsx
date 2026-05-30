import Link from 'next/link';
import { notFound } from 'next/navigation';
import { getWorkflow, listRuns, listWorkflowVersions } from '@/lib/api';
import { TriggerButton } from './trigger-button';

export default async function WorkflowDetailPage({ params }: { params: { id: string } }) {
  let workflow;
  try {
    workflow = await getWorkflow(params.id);
  } catch {
    notFound();
  }
  const [versions, runs] = await Promise.all([
    listWorkflowVersions(params.id).catch(() => []),
    listRuns(params.id).catch(() => []),
  ]);

  return (
    <div className="space-y-8">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">{workflow.name}</h1>
          <p className="mt-1 text-sm text-muted">
            Latest version <span className="text-text">v{workflow.version}</span> ·{' '}
            {workflow.steps.length} steps
          </p>
        </div>
        <TriggerButton workflowId={workflow.id} />
      </div>

      <section>
        <h2 className="mb-2 text-lg font-medium">Steps</h2>
        <ol className="space-y-2 rounded-lg border border-border bg-surface p-4 text-sm">
          {workflow.steps.map((step, i) => (
            <li key={i} className="flex gap-3">
              <span className="w-6 text-right text-muted">{i + 1}.</span>
              <span className="rounded bg-bg px-2 py-0.5 font-mono text-xs text-accent">
                {step.kind}
              </span>
              <span className="flex-1">{stepLabel(step)}</span>
            </li>
          ))}
        </ol>
      </section>

      <section>
        <h2 className="mb-2 text-lg font-medium">Versions</h2>
        <ul className="divide-y divide-border rounded-lg border border-border bg-surface text-sm">
          {versions.map((v) => (
            <li key={v.version} className="flex items-center justify-between px-4 py-2">
              <span>
                v{v.version}{' '}
                {v.version === 0 ? (
                  <span className="text-muted">initial</span>
                ) : (
                  <span className="text-warn">repaired</span>
                )}
              </span>
              <span className="text-xs text-muted">
                {new Date(v.updatedAt).toLocaleString()}
              </span>
            </li>
          ))}
        </ul>
      </section>

      <section>
        <h2 className="mb-2 text-lg font-medium">Recent runs</h2>
        {runs.length === 0 ? (
          <p className="text-sm text-muted">No runs yet — trigger one above.</p>
        ) : (
          <ul className="divide-y divide-border rounded-lg border border-border bg-surface text-sm">
            {runs.map((r) => (
              <li key={r.id} className="px-4 py-2">
                <Link href={`/runs/${r.id}`} className="flex items-center justify-between">
                  <span>
                    <span className={statusClass(r.status)}>{r.status}</span> · v
                    {r.workflowVersion}
                  </span>
                  <span className="text-xs text-muted">
                    {new Date(r.startedAt).toLocaleString()}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

function stepLabel(step: { kind: string; [k: string]: unknown }): string {
  if (step.kind === 'navigate') return String(step.url ?? '');
  if (step.kind === 'fill') return `${step.intent} ← ${step.value}`;
  return String(step.intent ?? step.condition ?? '');
}

function statusClass(s: string): string {
  if (s === 'succeeded') return 'text-ok';
  if (s === 'failed') return 'text-err';
  if (s === 'running') return 'text-warn';
  return 'text-muted';
}
