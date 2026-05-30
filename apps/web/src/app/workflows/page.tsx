import Link from 'next/link';
import { listWorkflows } from '@/lib/api';

export default async function WorkflowsPage() {
  const workflows = await listWorkflows().catch(() => []);
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Workflows</h1>
        <span className="text-sm text-muted">
          Record new ones with the Chrome extension.
        </span>
      </div>
      {workflows.length === 0 ? (
        <div className="rounded-lg border border-border bg-surface p-8 text-center text-muted">
          No workflows yet. Install the extension and record one.
        </div>
      ) : (
        <ul className="divide-y divide-border rounded-lg border border-border bg-surface">
          {workflows.map((w) => (
            <li key={w.id} className="px-4 py-3">
              <Link href={`/workflows/${w.id}`} className="flex items-center justify-between">
                <span className="font-medium text-text">{w.name}</span>
                <span className="text-xs text-muted">
                  v{w.version} · {w.steps.length} steps
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
