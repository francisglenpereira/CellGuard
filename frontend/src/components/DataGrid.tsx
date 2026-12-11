import type { Draft } from '../lib/draft';
import type { Issue } from '../lib/types';

type Props = { draft: Draft; issues: Issue[]; onChange: (d: Draft) => void };

export function DataGrid({ draft, issues, onChange }: Props) {
  const bad = (row: number | null, col: number | null) => issues.some((i) => i.row === row && i.col === col);
  const edit = (next: Partial<Draft>) => onChange({ ...draft, ...next, accepted: [], rejected: [] });
  const replace = (list: string[], i: number, v: string) => list.map((x, j) => (j === i ? v : x));

  const field = (label: string, value: string, set: (v: string) => void, invalid = false) => (
    <input aria-label={label} aria-invalid={invalid || undefined} value={value}
      className={value.trim().toUpperCase() === 'S' ? 'hatched' : ''} onChange={(e) => set(e.target.value)} />
  );

  return (
    <div className="scroll">
      <table className="grid editor">
        <thead>
          <tr>
            <th scope="col"><span className="sr">Row label</span></th>
            {draft.cols.map((name, c) => (
              <th key={c} scope="col">
                {field(`Label of column ${c + 1}`, name, (v) => edit({ cols: replace(draft.cols, c, v) }))}
              </th>
            ))}
            <th scope="col">Total</th>
          </tr>
        </thead>
        <tbody>
          {draft.rows.map((name, r) => (
            <tr key={r}>
              <th scope="row">
                {field(`Label of row ${r + 1}`, name, (v) => edit({ rows: replace(draft.rows, r, v) }))}
              </th>
              {draft.cells[r].map((value, c) => (
                <td key={c}>
                  {field(`Row ${r + 1}, column ${c + 1}`, value,
                    (v) => edit({ cells: draft.cells.map((line, i) => (i === r ? replace(line, c, v) : line)) }),
                    bad(r + 1, c + 1))}
                </td>
              ))}
              <td className="total">
                {field(`Total of row ${r + 1}`, draft.rowTotals[r],
                  (v) => edit({ rowTotals: replace(draft.rowTotals, r, v) }), bad(r + 1, null))}
              </td>
            </tr>
          ))}
          <tr>
            <th scope="row">Total</th>
            {draft.colTotals.map((value, c) => (
              <td key={c} className="total">
                {field(`Total of column ${c + 1}`, value,
                  (v) => edit({ colTotals: replace(draft.colTotals, c, v) }), bad(null, c + 1))}
              </td>
            ))}
            <td className="total">{field('Grand total', draft.grandTotal, (v) => edit({ grandTotal: v }))}</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}
