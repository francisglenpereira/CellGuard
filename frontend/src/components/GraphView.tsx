import { key, type Draft } from '../lib/draft';
import { cellName } from '../lib/names';
import type { Finding } from '../lib/types';

type Props = { draft: Draft; findings: Finding[]; selected: string | null; onSelect: (k: string) => void };

const GAP = 54;
const LEFT = 150;
const RIGHT = 450;

export function GraphView({ draft, findings, selected, onSelect }: Props) {
  const height = Math.max(draft.rows.length, draft.cols.length) * GAP + 20;
  const y = (i: number) => 36 + i * GAP;
  const chosen = findings.find((f) => key(...f.cell) === selected);
  const loop = new Map((chosen?.cycle ?? []).map((m) => [key(...m.cell), m.delta]));
  const used = (axis: 0 | 1, i: number) => findings.some((f) => f.cell[axis] === i);

  let message = 'Select a line to see how its value can move.';
  if (chosen) {
    message = chosen.cycle
      ? `${cellName(draft, chosen.cell)} can change. Along the highlighted loop, add 1 on lines marked + and subtract 1 on lines marked −.`
      : `${cellName(draft, chosen.cell)} has no loop to move along, so its value is fixed.`;
  }

  return (
    <>
      <p>Rows are on the left, columns on the right, and each hidden cell is a line between its row and column.
        Values can only change around a closed loop. A thick red line is a bridge, which is on no loop.</p>
      <p role="status">{message}</p>
      <div className="scroll">
        <svg className="graph" viewBox={`0 0 600 ${height}`}
          role="group" aria-label="Graph of hidden cells">
          {findings.map((f) => {
            const k = key(...f.cell);
            const [r, c] = f.cell;
            const delta = loop.get(k);
            return (
              <g key={k} role="button" tabIndex={0} aria-pressed={selected === k}
                aria-label={`${draft.rows[r]} to ${draft.cols[c]}${f.bridge ? ', bridge' : ''}`}
                className={`edge${f.bridge ? ' bridge' : ''}${delta ? ' loop' : ''}${selected === k ? ' on' : ''}`}
                onClick={() => onSelect(k)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    onSelect(k);
                  }
                }}>
                <line className="hit" x1={LEFT} y1={y(r)} x2={RIGHT} y2={y(c)} />
                <line className="stroke" x1={LEFT} y1={y(r)} x2={RIGHT} y2={y(c)} />
                {/* a third of the way along, so labels of crossing lines do not collide */}
                {(delta || f.bridge) && (
                  <text x={LEFT + (RIGHT - LEFT) / 3} y={y(r) + (y(c) - y(r)) / 3 - 6}>
                    {delta ? (delta > 0 ? '+' : '−') : 'bridge'}
                  </text>
                )}
              </g>
            );
          })}
          {draft.rows.map((label, r) => (
            <g key={r} className={used(0, r) ? 'node' : 'node unused'}>
              <circle cx={LEFT} cy={y(r)} r={7} />
              <text x={LEFT - 16} y={y(r) + 5} textAnchor="end">{label}</text>
            </g>
          ))}
          {draft.cols.map((label, c) => (
            <g key={c} className={used(1, c) ? 'node' : 'node unused'}>
              <rect x={RIGHT - 7} y={y(c) - 7} width={14} height={14} />
              <text x={RIGHT + 16} y={y(c) + 5}>{label}</text>
            </g>
          ))}
        </svg>
      </div>
    </>
  );
}
