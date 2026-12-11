// Recent audits stay in this browser and are off until the user opts in. Tables are kept only if
// the user also asks for that.
import type { Draft } from './draft';

export type Recent = { name: string; date: string; draft?: Draft };
export type Saved = { remember: boolean; keepTables: boolean; items: Recent[] };

const KEY = 'cellguard';
const OFF: Saved = { remember: false, keepTables: false, items: [] };

export function load(): Saved {
  try {
    return { ...OFF, ...JSON.parse(localStorage.getItem(KEY) ?? '{}') };
  } catch {
    return OFF;
  }
}

export function store(saved: Saved): Saved {
  try {
    localStorage.setItem(KEY, JSON.stringify(saved));
  } catch {
    // storage full or blocked: the app works without it
  }
  return saved;
}

export function remember(draft: Draft): void {
  const saved = load();
  if (!saved.remember) return;
  const item: Recent = { name: draft.name || 'Untitled audit', date: new Date().toISOString().slice(0, 10) };
  if (saved.keepTables) item.draft = draft;
  store({ ...saved, items: [item, ...saved.items.filter((x) => x.name !== item.name)].slice(0, 10) });
}
