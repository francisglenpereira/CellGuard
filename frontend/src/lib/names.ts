import type { Draft } from './draft';
import type { Finding, Pair, Status } from './types';

export const cellName = (d: Draft, [r, c]: Pair) => `${d.rows[r]}, ${d.cols[c]}`;

export const STATUS: Record<Status, { label: string; icon: string }> = {
  exact: { label: 'Exactly disclosed', icon: '!!' },
  narrow: { label: 'Narrow interval', icon: '!' },
  no_disclosure: { label: 'No disclosure detected', icon: '✓' },
  unverified: { label: 'Unverified', icon: '?' },
};

export function interval(f: Finding): string {
  if (!f.lower || !f.upper) return 'unknown';
  return f.lower.bound === f.upper.bound ? `${f.lower.bound}` : `${f.lower.bound} to ${f.upper.bound}`;
}

export const exposed = (f: Finding) => f.sensitive && (f.status === 'exact' || f.status === 'narrow');
