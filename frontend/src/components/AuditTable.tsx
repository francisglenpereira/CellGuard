import { key, type Draft } from '../lib/draft';
import { STATUS, exposed, interval } from '../lib/names';
import type { Finding, Pair } from '../lib/types';

type Props = {
  draft: Draft;
  order: Pair[];
  findings: Finding[];
  selected: string | null;
  onlyExposed: boolean;
  onSelect: (k: string) => void;
};

export function AuditTable({ draft, order, findings, selected, onlyExposed, onSelect }: Props) {
  const byCell = new Map(findings.map((f) => [key(...f.cell), f]));
  const hidden = new Set(order.map((c) => key(...c)));

  const cell = (label: string, r: number, c: number) => {
    const k = key(r, c);
    if (!hidden.has(k)) return <td key={c}>{draft.cells[r][c]}</td>;
    const finding = byCell.get(k);
    if (!finding) return <td key={c} className="hatched"><span className="sr">not checked</span></td>;
    const flagged = exposed(finding);
    const status = STATUS[finding.status];
    return (
      <td key={c} className={`${flagged ? 'leak' : 'hatched'}${onlyExposed && !flagged ? ' faded' : ''}`}>
        <button className="cell" aria-pressed={selected === k} onClick={() => onSelect(k)}
          aria-label={`${label}, ${draft.cols[c]}: ${status.label.toLowerCase()}, ${interval(finding)}`}>
          <span className="value">{interval(finding)}</span>
          <span className="state"><span aria-hidden="true">{status.icon}</span> <span className="word">{status.label}</span></span>
          {draft.accepted.includes(k) && <span className="badge">added</span>}
        </button>
      </td>
    );
  };

  return (
    <div className="scroll">
      <table className="grid results">
        <thead>
          <tr>
            <td />
            {draft.cols.map((c, i) => <th key={i} scope="col">{c}</th>)}
            <th scope="col">Total</th>
          </tr>
        </thead>
        <tbody>
          {draft.rows.map((label, r) => (
            <tr key={r}>
              <th scope="row">{label}</th>
              {draft.cols.map((_, c) => cell(label, r, c))}
              <td className="total">{draft.rowTotals[r]}</td>
            </tr>
          ))}
          <tr>
            <th scope="row">Total</th>
            {draft.colTotals.map((t, i) => <td key={i} className="total">{t}</td>)}
            <td className="total">{draft.grandTotal}</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}
