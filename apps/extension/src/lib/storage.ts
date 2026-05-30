// Recorder state lives in chrome.storage.local so the popup, content script,
// and background can all observe it.
import type { Step } from '@sbp/workflow-schema';

const KEY = 'sbp:recording';

export interface RecordingState {
  active: boolean;
  startedAt: string | null;
  steps: Step[];
}

const EMPTY: RecordingState = { active: false, startedAt: null, steps: [] };

export async function getState(): Promise<RecordingState> {
  const out = await chrome.storage.local.get(KEY);
  return (out[KEY] as RecordingState) ?? EMPTY;
}

export async function setState(next: RecordingState): Promise<void> {
  await chrome.storage.local.set({ [KEY]: next });
}

export async function appendStep(step: Step): Promise<void> {
  const s = await getState();
  if (!s.active) return;
  await setState({ ...s, steps: [...s.steps, step] });
}

export async function clear(): Promise<void> {
  await setState(EMPTY);
}

export function subscribe(cb: (s: RecordingState) => void): () => void {
  const handler = (changes: Record<string, chrome.storage.StorageChange>, area: string) => {
    if (area !== 'local' || !(KEY in changes)) return;
    cb((changes[KEY]!.newValue as RecordingState) ?? EMPTY);
  };
  chrome.storage.onChanged.addListener(handler);
  return () => chrome.storage.onChanged.removeListener(handler);
}
