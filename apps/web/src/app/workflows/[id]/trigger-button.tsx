'use client';

import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { triggerRun } from '@/lib/api';

export function TriggerButton({ workflowId }: { workflowId: string }) {
  const router = useRouter();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function go() {
    setPending(true);
    setError(null);
    try {
      const run = await triggerRun(workflowId);
      router.push(`/runs/${run.id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'unknown error');
      setPending(false);
    }
  }

  return (
    <div className="flex flex-col items-end gap-1">
      <button
        type="button"
        onClick={go}
        disabled={pending}
        className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-bg disabled:opacity-50"
      >
        {pending ? 'Starting…' : 'Run now'}
      </button>
      {error ? <span className="text-xs text-err">{error}</span> : null}
    </div>
  );
}
