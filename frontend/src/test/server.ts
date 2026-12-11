// A stand-in for the HTTP layer only. Every response body was recorded from the real backend
// (scripts record them through the API), so no mathematics is faked here.
import { vi } from 'vitest';
import recorded from './recorded.json';

export type Call = { url: string; body: unknown };

export function serve(overrides: Record<string, () => Response> = {}): Call[] {
  const calls: Call[] = [];
  const json = (value: unknown) => new Response(JSON.stringify(value), { status: 200 });
  const routes: Record<string, () => Response> = {
    '/api/health': () => json(recorded.health),
    '/api/samples': () => json(recorded.samples),
    '/api/parse': () => json({ table: recorded.table }),
    '/api/validate': () => json(recorded.validate),
    '/api/audit': () => new Response(recorded.events.map((e) => JSON.stringify(e)).join('\n') + '\n'),
    '/api/repair': () => json(recorded.repair),
    ...overrides,
  };
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    const body = typeof init?.body === 'string' ? safeParse(init.body) : init?.body;
    calls.push({ url, body });
    const route = routes[url];
    return route ? route() : new Response('{}', { status: 404 });
  });
  return calls;
}

function safeParse(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}
