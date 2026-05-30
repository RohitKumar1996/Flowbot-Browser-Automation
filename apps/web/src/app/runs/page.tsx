import Link from 'next/link';
import { listRuns } from '@/lib/api';

export default async function RunsPage() {
  const runs = await listRuns().catch(() => []);
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Runs</h1>
      {runs.length === 0 ? (
        <p className="text-sm text-muted">No runs yet.</p>
      ) : (
        <ul className="divide-y divide-border rounded-lg border border-border bg-surface text-sm">
          {runs.map((r) => (
            <li key={r.id} className="px-4 py-2">
              <Link href={`/runs/${r.id}`} className="flex items-center justify-between">
                <span>
                  <span className={statusClass(r.status)}>{r.status}</span>
                  <span className="ml-2 font-mono text-xs text-muted">
                    {r.id.slice(0, 8)}
                  </span>
                </span>
                <span className="text-xs text-muted">
                  {new Date(r.startedAt).toLocaleString()}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function statusClass(s: string): string {
  if (s === 'succeeded') return 'text-ok';
  if (s === 'failed') return 'text-err';
  if (s === 'running') return 'text-warn';
  return 'text-muted';
}
