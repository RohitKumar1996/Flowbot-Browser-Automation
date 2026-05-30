import { notFound } from 'next/navigation';
import { getRun } from '@/lib/api';
import { LiveRunLog } from './live-log';

export default async function RunDetailPage({ params }: { params: { id: string } }) {
  let run;
  try {
    run = await getRun(params.id);
  } catch {
    notFound();
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Run</h1>
        <p className="mt-1 text-sm text-muted">
          <span className={statusClass(run.status)}>{run.status}</span> · workflow v
          {run.workflowVersion} · started {new Date(run.startedAt).toLocaleString()}
        </p>
        {run.error ? (
          <pre className="mt-2 rounded bg-surface p-3 text-xs text-err">{run.error}</pre>
        ) : null}
      </div>

      <section>
        <h2 className="mb-2 text-lg font-medium">Live log</h2>
        <LiveRunLog runId={run.id} terminal={['succeeded', 'failed', 'cancelled'].includes(run.status)} />
      </section>
    </div>
  );
}

function statusClass(s: string): string {
  if (s === 'succeeded') return 'text-ok';
  if (s === 'failed') return 'text-err';
  if (s === 'running') return 'text-warn';
  return 'text-muted';
}
