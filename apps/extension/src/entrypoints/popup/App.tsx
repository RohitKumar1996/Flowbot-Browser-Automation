import { useEffect, useState } from 'react';
import type { Step } from '@sbp/workflow-schema';
import { clear, getState, setState, subscribe, type RecordingState } from '../../lib/storage';

const API_URL = 'http://localhost:8000';

export function App() {
  const [state, setLocal] = useState<RecordingState>({
    active: false,
    startedAt: null,
    steps: [],
  });
  const [name, setName] = useState('My workflow');
  const [orgId, setOrgId] = useState('org_local');
  const [saving, setSaving] = useState(false);
  const [saveMsg, setSaveMsg] = useState<string | null>(null);

  useEffect(() => {
    getState().then(setLocal);
    return subscribe(setLocal);
  }, []);

  async function start() {
    setSaveMsg(null);
    await setState({ active: true, startedAt: new Date().toISOString(), steps: [] });
  }

  async function stop() {
    await setState({ ...state, active: false });
  }

  async function save() {
    setSaving(true);
    setSaveMsg(null);
    try {
      const res = await fetch(`${API_URL}/workflows`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Org-Id': orgId },
        body: JSON.stringify({ name, description: '', steps: dedupe(state.steps) }),
      });
      if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
      await clear();
      setSaveMsg('Saved — see the dashboard.');
    } catch (e) {
      setSaveMsg(e instanceof Error ? e.message : 'save failed');
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      <h3 style={{ margin: '0 0 8px' }}>SBP Recorder</h3>

      <div style={{ marginBottom: 8 }}>
        <label className="muted">Workflow name</label>
        <input value={name} onChange={(e) => setName(e.target.value)} />
      </div>
      <div style={{ marginBottom: 8 }}>
        <label className="muted">Org ID</label>
        <input value={orgId} onChange={(e) => setOrgId(e.target.value)} />
      </div>

      <div className="row" style={{ marginBottom: 8 }}>
        {!state.active ? (
          <button onClick={start}>● Record</button>
        ) : (
          <button onClick={stop} className="secondary">
            ■ Stop
          </button>
        )}
        <button onClick={save} disabled={!state.steps.length || saving || state.active}>
          {saving ? 'Saving…' : 'Save to dashboard'}
        </button>
        <button onClick={() => clear()} className="secondary" disabled={!state.steps.length}>
          Clear
        </button>
      </div>

      {saveMsg ? <p className="muted">{saveMsg}</p> : null}

      <div>
        <div className="muted" style={{ marginBottom: 4 }}>
          {state.steps.length} steps recorded
        </div>
        <div style={{ maxHeight: 220, overflowY: 'auto' }}>
          {state.steps.map((s, i) => (
            <div key={i} className="step">
              {i + 1}. {summary(s)}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function summary(s: Step): string {
  if (s.kind === 'navigate') return `navigate → ${s.url}`;
  if (s.kind === 'click') return `click → ${s.intent}`;
  if (s.kind === 'fill') return `fill ${s.intent} ← ${s.secret ? '[secret]' : s.value}`;
  if (s.kind === 'extract') return `extract ${s.intent} as ${s.as}`;
  if (s.kind === 'wait') return `wait → ${s.condition}`;
  return `assert → ${s.intent}`;
}

function dedupe(steps: Step[]): Step[] {
  // The content script can emit duplicate navigate events on SPA route changes.
  const out: Step[] = [];
  for (const s of steps) {
    const last = out[out.length - 1];
    if (
      s.kind === 'navigate' &&
      last?.kind === 'navigate' &&
      last.url === s.url
    ) {
      continue;
    }
    out.push(s);
  }
  return out;
}
