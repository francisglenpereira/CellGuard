import { describe, expect, it } from 'vitest';
import recorded from '../test/recorded.json';
import { computeTotals, emptyDraft, fromTable, key, resize, toPayload, type Draft } from './draft';

function draft(): Draft {
  const d = emptyDraft(2, 2);
  return { ...d, cells: [['1', 'S'], ['0', '4']], rowTotals: ['3', '4'], colTotals: ['1', '6'], grandTotal: '7' };
}

describe('toPayload', () => {
  it('sends S as hidden and 0 as a real zero', () => {
    const result = toPayload(draft());
    expect(result.errors).toEqual([]);
    expect(result.payload?.table.values).toEqual([[1, null], [0, 4]]);
  });

  it.each(['', '-1', '1.5', 'NA', '1e3'])('rejects %j instead of treating it as zero', (bad) => {
    const d = draft();
    d.cells = [[bad, '2'], ['0', '4']];
    const result = toPayload(d);
    expect(result.payload).toBeNull();
    expect(result.errors[0]).toMatchObject({ row: 1, col: 1 });
  });

  it('requires totals', () => {
    expect(toPayload({ ...draft(), rowTotals: ['', '4'] }).payload).toBeNull();
    expect(toPayload({ ...draft(), grandTotal: 'S' }).payload).toBeNull();
  });

  it('maps marks to primary and accepted suggestions to complementary', () => {
    const d = { ...draft(), marked: [key(0, 1)], accepted: [key(1, 0)], atMost: true };
    expect(toPayload(d).payload?.config).toMatchObject({
      primary: [[0, 1]], complementary: [[1, 0]], primary_at_most_threshold: true,
    });
  });
});

describe('editing helpers', () => {
  it('computes totals only when every cell is a number', () => {
    const full = computeTotals({ ...draft(), cells: [['1', '2'], ['3', '4']] });
    expect([full.rowTotals, full.colTotals, full.grandTotal]).toEqual([['3', '7'], ['4', '6'], '10']);
    expect(computeTotals(draft()).rowTotals).toEqual(['3', '4']);
  });

  it('resizes without losing typed values and drops marks that fall outside', () => {
    const d = { ...draft(), marked: [key(1, 1)] };
    expect(resize(d, 1, 0).cells).toEqual([['1', 'S'], ['0', '4'], ['', '']]);
    expect(resize(d, -1, 0)).toMatchObject({ rows: ['Row 1'], cells: [['1', 'S']], marked: [] });
    expect(resize(emptyDraft(1, 1), -1, -1).cells).toEqual([['']]);
  });

  it('loads a parsed table into the grid', () => {
    const d = fromTable(emptyDraft(), recorded.table);
    expect(d.cells[0]).toEqual(['S', 'S', 'S', '12']);
    expect(d.grandTotal).toBe('147');
  });
});
