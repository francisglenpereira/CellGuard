// The audit being edited. Cells stay as typed text until they are checked, so a blank can never
// silently become zero.
import type { Issue, Pair, Payload, TableData } from './types';

export type Mode = 'prepare' | 'check';

export type Draft = {
  name: string;
  description: string;
  mode: Mode;
  rows: string[];
  cols: string[];
  cells: string[][];
  rowTotals: string[];
  colTotals: string[];
  grandTotal: string;
  marked: string[]; // sensitive cells (primary suppression)
  accepted: string[]; // repair suggestions the user accepted (complementary suppression)
  rejected: string[];
  history: string[][]; // earlier accepted sets, for Undo
  baseline: Record<string, string>; // intervals before any repair
  requiredWidth: number;
  threshold: number;
  includeZero: boolean;
  atMost: boolean;
  atLeast: boolean;
};

export const key = (r: number, c: number) => `${r},${c}`;
export const pair = (k: string) => k.split(',').map(Number) as Pair;

export function emptyDraft(rows = 3, cols = 3): Draft {
  return {
    name: '',
    description: '',
    mode: 'check',
    rows: Array.from({ length: rows }, (_, i) => `Row ${i + 1}`),
    cols: Array.from({ length: cols }, (_, i) => `Column ${i + 1}`),
    cells: Array.from({ length: rows }, () => Array<string>(cols).fill('')),
    rowTotals: Array<string>(rows).fill(''),
    colTotals: Array<string>(cols).fill(''),
    grandTotal: '',
    marked: [],
    accepted: [],
    rejected: [],
    history: [],
    baseline: {},
    requiredWidth: 5,
    threshold: 4,
    includeZero: false,
    atMost: false,
    atLeast: false,
  };
}

/** Spread into a draft whenever the figures or the protection settings change. */
export const NO_REPAIRS = { accepted: [], rejected: [], history: [], baseline: {} };

export function fromTable(base: Draft, table: TableData): Draft {
  return {
    ...base,
    rows: table.row_labels,
    cols: table.col_labels,
    cells: table.values.map((line) => line.map((v) => (v === null ? 'S' : String(v)))),
    rowTotals: table.row_totals.map(String),
    colTotals: table.col_totals.map(String),
    grandTotal: String(table.grand_total),
    marked: [],
    ...NO_REPAIRS,
  };
}

const COUNT = /^\d+$/;

export function toPayload(d: Draft): { payload: Payload | null; errors: Issue[] } {
  const errors: Issue[] = [];
  const number = (text: string, row: number | null, col: number | null, what: string) => {
    const t = text.trim();
    if (COUNT.test(t) && Number(t) <= 1_000_000_000) return Number(t);
    const problem =
      t === ''
        ? 'is empty; type a number, 0, or S for suppressed'
        : 'must be a whole number from 0 to 1,000,000,000';
    errors.push({ row, col, message: `${what} ${problem}.` });
    return 0;
  };
  const values = d.cells.map((line, r) =>
    line.map((text, c) =>
      text.trim().toUpperCase() === 'S' ? null : number(text, r + 1, c + 1, `Row ${r + 1}, column ${c + 1}`),
    ),
  );
  const table: TableData = {
    row_labels: d.rows.map((s) => s.trim()),
    col_labels: d.cols.map((s) => s.trim()),
    values,
    row_totals: d.rowTotals.map((t, r) => number(t, r + 1, null, `The total of row ${r + 1}`)),
    col_totals: d.colTotals.map((t, c) => number(t, null, c + 1, `The total of column ${c + 1}`)),
    grand_total: number(d.grandTotal, null, null, 'The grand total'),
  };
  if (errors.length) return { payload: null, errors };
  return {
    errors,
    payload: {
      table,
      config: {
        required_width: d.requiredWidth,
        threshold: d.threshold,
        primary: d.marked.map(pair),
        complementary: d.accepted.map(pair),
        primary_at_most_threshold: d.atMost,
        primary_at_least_one: d.atLeast,
      },
    },
  };
}

export function computeTotals(d: Draft): Draft {
  if (!d.cells.every((line) => line.every((t) => COUNT.test(t.trim())))) return d;
  const rows = d.cells.map((line) => line.reduce((sum, t) => sum + Number(t), 0));
  const cols = d.cols.map((_, c) => d.cells.reduce((sum, line) => sum + Number(line[c]), 0));
  return {
    ...d,
    rowTotals: rows.map(String),
    colTotals: cols.map(String),
    grandTotal: String(rows.reduce((a, b) => a + b, 0)),
  };
}

export function resize(d: Draft, dRows: number, dCols: number, max = 50): Draft {
  const rows = Math.min(max, Math.max(1, d.rows.length + dRows));
  const cols = Math.min(max, Math.max(1, d.cols.length + dCols));
  const fit = <T,>(list: T[], size: number, fill: (i: number) => T) =>
    Array.from({ length: size }, (_, i) => (i < list.length ? list[i] : fill(i)));
  const inside = (k: string) => pair(k)[0] < rows && pair(k)[1] < cols;
  return {
    ...d,
    rows: fit(d.rows, rows, (i) => `Row ${i + 1}`),
    cols: fit(d.cols, cols, (i) => `Column ${i + 1}`),
    cells: fit(d.cells, rows, (): string[] => []).map((line) => fit(line, cols, () => '')),
    rowTotals: fit(d.rowTotals, rows, () => ''),
    colTotals: fit(d.colTotals, cols, () => ''),
    marked: d.marked.filter(inside),
    accepted: d.accepted.filter(inside),
    rejected: d.rejected.filter(inside),
    history: [],
    baseline: {},
  };
}
