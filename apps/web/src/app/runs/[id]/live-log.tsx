'use client';

import { useEffect, useRef, useState } from 'react';
import { runEventsUrl } from '@/lib/api';

type RunEvent = { type: string; at: string; [k: string]: unknown };

export function LiveRunLog({ runId, terminal }: { runId: string; terminal: boolean }) {
  const [events, setEvents] = useState<RunEvent[]>([]);
  const seenRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    const url = runEventsUrl(runId);
    const es = new EventSource(url);
    es.onmessage = (msg) => {
      try {
        const evt: RunEvent = JSON.parse(msg.data);
        const key = `${evt.type}:${evt.at}:${JSON.stringify((evt as { stepIndex?: number }).stepIndex ?? '')}`;
        if (seenRef.current.has(key)) return;
        seenRef.current.add(key);
        setEvents((prev) => [...prev, evt]);
        if (evt.type === 'run.finished') es.close();
      } catch {
        // ignore — server may emit non-JSON keepalive
      }
    };
    es.onerror = () => {
      // Browser auto-reconnects; close on terminal status.
      if (terminal) es.close();
    };
    return () => es.close();
  }, [runId, terminal]);

  if (events.length === 0) {
    return <p className="text-sm text-muted">Waiting for events…</p>;
  }

  return (
    <ol className="space-y-1 rounded-lg border border-border bg-surface p-4 font-mono text-xs">
      {events.map((evt, i) => (
        <li key={i} className={lineClass(evt.type)}>
          <span className="text-muted">[{evt.at.slice(11, 19)}]</span>{' '}
          <span className="font-semibold">{evt.type}</span>{' '}
          <Detail evt={evt} />
        </li>
      ))}
    </ol>
  );
}

function lineClass(type: string): string {
  if (type.startsWith('repair')) return 'text-warn';
  if (type === 'run.finished') return 'text-ok';
  return 'text-text';
}

function Detail({ evt }: { evt: RunEvent }) {
  if (evt.type === 'step.started') return <>step {(evt as { stepIndex: number }).stepIndex}</>;
  if (evt.type === 'step.finished') {
    const r = (evt as { result: { status: string; error?: string | null } }).result;
    return (
      <>
        step {(evt as { stepIndex: number }).stepIndex} → {r.status}
        {r.error ? <span className="text-err"> ({r.error})</span> : null}
      </>
    );
  }
  if (evt.type === 'repair.started') {
    return <>step {(evt as { stepIndex: number }).stepIndex} broke — proposing patch</>;
  }
  if (evt.type === 'repair.finished') {
    return <>step {(evt as { stepIndex: number }).stepIndex} patched</>;
  }
  if (evt.type === 'run.finished') return <>{(evt as { status: string }).status}</>;
  return null;
}
