import { useState } from 'react';
import * as api from '../lib/api';
import { key, pair, toPayload, type Draft } from '../lib/draft';
import { cellName, exposed, interval } from '../lib/names';
import type { Finding, RepairPlan } from '../lib/types';

type Props = {
  draft: Draft;
  findings: Finding[];
  baseline: Record<string, string>;
  history: string[][];
  ready: boolean;
  stale: boolean;
  onAccept: (cells: string[]) => void;
  onUndo: () => void;
  onReject: (cells: string[]) => void;
  onClearRejected: () => void;
  onReaudit: () => void;
};

export function RepairPanel(props: Props) {
  const { draft, findings, stale } = props;
  const [plan, setPlan] = useState<RepairPlan | null>(null);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState('');
  const open = findings.filter(exposed);

  const suggest = async (rejected = draft.rejected) => {
    const { payload } = toPayload(draft);
    if (!payload) return;
    setBusy(true);
    setProblem('');
    setPlan(null);
    try {
      setPlan(await api.repair(payload, rejected.map(pair)));
    } catch (failure) {
      setProblem((failure as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const name = (k: string) => cellName(draft, pair(k));
  const value = (k: string) => draft.cells[pair(k)[0]][pair(k)[1]];
  const added = plan?.added.map((c) => key(...c)) ?? [];

  return (
    <div>
      {draft.mode === 'check' && (
        <p className="warn">This table is already published. Hiding more cannot withdraw figures that are out;
          a suggestion only helps a future release whose figures differ.</p>
      )}
      <p>{open.length
        ? `${open.length} sensitive ${open.length === 1 ? 'cell is' : 'cells are'} exposed: ${open
          .map((f) => `${cellName(draft, f.cell)} (${interval(f)})`)
          .join('; ')}.`
        : 'No sensitive cell is exposed under the current settings.'}</p>
      <div className="toolbar">
        <button className="primary" disabled={!props.ready || stale || busy || !open.length}
          onClick={() => void suggest()}>
          {busy ? 'Searching…' : 'Suggest cells to hide'}
        </button>
        <button disabled={!props.history.length} onClick={() => { setPlan(null); props.onUndo(); }}>Undo</button>
        <button className={stale ? 'primary' : ''} disabled={!stale} onClick={props.onReaudit}>Re-audit</button>
      </div>
      {stale && <p role="status">You changed which cells are hidden. Re-audit to see the effect.</p>}
      {problem && <p className="problem" role="alert">{problem}</p>}

      {plan && added.length > 0 && (
        <section className="suggestion" aria-label="Suggestion">
          <h3>Also hide {added.map((k) => `${name(k)} (value ${value(k)})`).join(' and ')}</h3>
          {plan.steps.map((s, i) => (
            <p key={i}>
              This closes a loop through {cellName(draft, s.target)}, so values can shift around it:{' '}
              {s.cycle.map((m) => `${m.delta > 0 ? '+1' : '−1'} on ${cellName(draft, m.cell)}`).join(', ')}.
            </p>
          ))}
          <ul>
            {plan.after.map((a) => (
              <li key={key(...a.cell)}>{cellName(draft, a.cell)} would range from {a.lower} to {a.upper}.</li>
            ))}
          </ul>
          <p>This is a heuristic suggestion, not the smallest possible set.</p>
          <div className="toolbar">
            <button className="primary" onClick={() => { setPlan(null); props.onAccept(added); }}>Accept</button>
            <button onClick={() => {
              const next = [...draft.rejected, ...added];
              props.onReject(added);
              void suggest(next);
            }}>
              Reject and suggest another
            </button>
          </div>
        </section>
      )}
      {plan?.unresolved.map((u) => (
        <p key={key(...u.cell)} className="problem">
          No repair was found for {cellName(draft, u.cell)}.{' '}
          {u.reason === 'unverified'
            ? 'The calculation could not be completed.'
            : draft.rejected.length
              ? 'With the rejected cells kept published, hiding everything else is still not enough.'
              : 'Even hiding every other cell would not be enough. Consider merging categories.'}
        </p>
      ))}

      {draft.rejected.length > 0 && (
        <p>
          Rejected: {draft.rejected.map(name).join('; ')}.{' '}
          <button onClick={props.onClearRejected}>Clear rejections</button>
        </p>
      )}

      {draft.accepted.length > 0 && (
        <section>
          <h3>Before and after</h3>
          <p>Added for protection: {draft.accepted.map(name).join('; ')}.</p>
          <table className="grid small">
            <thead>
              <tr>
                <th scope="col">Cell</th>
                <th scope="col">Before</th>
                <th scope="col">{stale ? 'Last audit' : 'After'}</th>
              </tr>
            </thead>
            <tbody>
              {findings.map((f) => (
                <tr key={key(...f.cell)}>
                  <th scope="row">{cellName(draft, f.cell)}</th>
                  <td>{props.baseline[key(...f.cell)] ?? 'published'}</td>
                  <td>{interval(f)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </div>
  );
}
