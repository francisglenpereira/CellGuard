import type { AuditEvent, Health, Issue, Payload, RepairPlan, Sample, TableData, Validation } from './types';

export class ApiError extends Error {
  constructor(public issues: Issue[]) {
    super(issues.map((i) => i.message).join(' '));
  }
}

const problem = (message: string) => new ApiError([{ row: null, col: null, message }]);

async function send(url: string, init?: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(url, init);
  } catch (error) {
    if ((error as Error).name === 'AbortError') throw error;
    throw problem('The CellGuard server could not be reached.');
  }
  if (response.ok) return response;
  const body = await response.json().catch(() => ({}));
  if (body.issues) throw new ApiError(body.issues);
  throw problem(`The request failed (${response.status}).`);
}

const post = (url: string, body: unknown, signal?: AbortSignal) =>
  send(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body), signal });

export const health = async (): Promise<Health> => (await send('/api/health')).json();

export const samples = async (): Promise<{ template: string; samples: Sample[] }> =>
  (await send('/api/samples')).json();

export async function parseCsv(file: Blob | string): Promise<TableData> {
  const init = { method: 'POST', headers: { 'content-type': 'text/csv' }, body: file };
  return (await (await send('/api/parse', init)).json()).table;
}

export const validate = async (payload: Payload, includeZero: boolean): Promise<Validation> =>
  (await post('/api/validate', { ...payload, include_zero: includeZero })).json();

export const repair = async (payload: Payload, rejected: [number, number][]): Promise<RepairPlan> =>
  (await post('/api/repair', { ...payload, rejected })).json();

export const verifyBundle = async (
  file: Blob,
): Promise<{ valid: boolean; checked: number; problems: string[] }> =>
  (await send('/api/verify', { method: 'POST', body: file })).json();

export const exportFile = async (kind: string, body: unknown): Promise<Blob> =>
  (await post(`/api/export/${kind}`, body)).blob();

/** Streams audit events, one JSON object per line. */
export async function audit(payload: Payload, onEvent: (e: AuditEvent) => void, signal: AbortSignal): Promise<void> {
  const response = await post('/api/audit', payload, signal);
  const reader = response.body!.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  for (;;) {
    const { value, done } = await reader.read();
    buffer += decoder.decode(value, { stream: !done });
    const lines = buffer.split('\n');
    buffer = lines.pop()!;
    for (const line of lines) if (line) onEvent(JSON.parse(line) as AuditEvent);
    if (done) return;
  }
}

export function download(blob: Blob, name: string) {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = name;
  link.click();
  URL.revokeObjectURL(link.href);
}
