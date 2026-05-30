import type { Run, Workflow } from '@sbp/workflow-schema';

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';
const ORG_ID = process.env.NEXT_PUBLIC_DEV_ORG_ID ?? 'org_local';

function headers(): HeadersInit {
  return {
    'Content-Type': 'application/json',
    'X-Org-Id': ORG_ID,
  };
}

async function jsonOrThrow<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const body = await res.text().catch(() => '');
    throw new Error(`${res.status} ${res.statusText}: ${body}`);
  }
  return res.json();
}

export async function listWorkflows(): Promise<Workflow[]> {
  // Dashboard renders fresh on every load — no need to cache between server requests.
  const res = await fetch(`${API_URL}/workflows`, { headers: headers(), cache: 'no-store' });
  return jsonOrThrow(res);
}

export async function getWorkflow(id: string, version?: number): Promise<Workflow> {
  const q = version !== undefined ? `?version=${version}` : '';
  const res = await fetch(`${API_URL}/workflows/${id}${q}`, {
    headers: headers(),
    cache: 'no-store',
  });
  return jsonOrThrow(res);
}

export async function listWorkflowVersions(id: string): Promise<Workflow[]> {
  const res = await fetch(`${API_URL}/workflows/${id}/versions`, {
    headers: headers(),
    cache: 'no-store',
  });
  return jsonOrThrow(res);
}

export async function listRuns(workflowId?: string): Promise<Run[]> {
  const q = workflowId ? `?workflow_id=${workflowId}` : '';
  const res = await fetch(`${API_URL}/runs${q}`, { headers: headers(), cache: 'no-store' });
  return jsonOrThrow(res);
}

export async function getRun(id: string): Promise<Run> {
  const res = await fetch(`${API_URL}/runs/${id}`, { headers: headers(), cache: 'no-store' });
  return jsonOrThrow(res);
}

export async function triggerRun(workflowId: string, input: Record<string, unknown> = {}): Promise<Run> {
  const res = await fetch(`${API_URL}/workflows/${workflowId}/runs`, {
    method: 'POST',
    headers: headers(),
    body: JSON.stringify(input),
  });
  return jsonOrThrow(res);
}

export function runEventsUrl(runId: string): string {
  // SSE endpoint — read by the client component with EventSource.
  // Auth via header isn't possible with the built-in EventSource; in production
  // we'll switch to fetch-based streaming or move the org_id into a signed cookie.
  return `${API_URL}/runs/${runId}/events`;
}

export const dev = { orgId: ORG_ID };
