import { useState } from 'react';
import * as api from '../lib/api';
import { key, toPayload, type Draft } from '../lib/draft';

type Props = { draft: Draft; onChange: (d: Draft) => void; onRun: () => void };

export function Configure({ draft, onChange, onRun }: Props) {
  const [problem, setProblem] = useState('');
  const preparing = draft.mode === 'prepare';
  const set = (next: Partial<Draft>) => {
    setProblem('');
    onChange({ ...draft, ...next, accepted: [], rejected: [] });
  };
  const suppressed = (r: number, c: number) => draft.cells[r][c].trim().toUpperCase() === 'S';
  const anyHidden =
    draft.marked.length > 0 || draft.cells.some((line, r) => line.some((_, c) => suppressed(r, c)));

  const toggle = (k: string) =>
    set({ marked: draft.marked.includes(k) ? draft.marked.filter((x) => x !== k) : [...draft.marked, k] });

  const applyRule = async () => {
    const { payload } = toPayload({ ...draft, marked: [], accepted: [], atMost: false, atLeast: false });
    if (!payload) return;
    try {
      const found = await api.validate(payload, draft.includeZero);
      set({ marked: found.small_cells.map(([r, c]) => key(r, c)) });
    } catch (failure) {
      setProblem((failure as Error).message);
    }
  };

  const run = async () => {
    const { payload, errors } = toPayload(draft);
    if (!payload) return setProblem(errors[0].message);
    try {
      const found = await api.validate(payload, draft.includeZero);
      if (found.issues.length) setProblem(found.issues.map((i) => i.message).join(' '));
      else onRun();
    } catch (failure) {
      setProblem((failure as Error).message);
    }
  };

  const number = (label: string, value: number, apply: (n: number) => void) => (
    <label className="field short">{label}
      <input type="number" min={1} step={1} value={value}
        onChange={(e) => {
          const n = Math.floor(Number(e.target.value));
          if (n >= 1) apply(n);
        }} />
    </label>
  );

  const cell = (label: string, r: number, c: number) => {
    const value = draft.cells[r][c];
    const k = key(r, c);
    const marked = draft.marked.includes(k);
    const hidden = marked || suppressed(r, c);
    const state = marked ? 'sensitive' : hidden ? 'hidden' : 'published';
    if (!preparing && !suppressed(r, c)) return <td key={c}>{value}</td>;
    return (
      <td key={c} className={hidden ? 'hatched' : ''}>
        <button className="cell" aria-pressed={marked} aria-label={`${label}, ${draft.cols[c]}: ${state}`}
          onClick={() => toggle(k)}>
          {suppressed(r, c) ? '' : value}
          {marked && <span className="badge">sensitive</span>}
        </button>
      </td>
    );
  };

  return (
    <>
      <h1>Protection</h1>
      <div className="split">
        <div>
          <p>{preparing
            ? 'Click a cell to hide it as sensitive (primary suppression). Click again to publish it.'
            : 'Click a hidden cell to mark it as sensitive. If you mark none, every hidden cell counts as sensitive.'}</p>
          <div className="scroll">
            <table className="grid">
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
                    {draft.cells[r].map((_, c) => cell(label, r, c))}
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
        </div>
        <div>
          {preparing && (
            <fieldset>
              <legend>Suppression rule</legend>
              {number('Hide counts from 1 to', draft.threshold, (n) => set({ threshold: n }))}
              <label>
                <input type="checkbox" checked={draft.includeZero}
                  onChange={(e) => set({ includeZero: e.target.checked })} /> Also hide zeros
              </label>
              <button onClick={() => void applyRule()}>Apply rule</button>
            </fieldset>
          )}
          <fieldset>
            <legend>What counts as safe</legend>
            {number('Smallest acceptable uncertainty (highest minus lowest possible value)', draft.requiredWidth,
              (n) => set({ requiredWidth: n }))}
          </fieldset>
          <fieldset>
            <legend>What the attacker also knows (applies to cells you marked sensitive)</legend>
            {!preparing && number('Suppression threshold', draft.threshold, (n) => set({ threshold: n }))}
            <label>
              <input type="checkbox" checked={draft.atMost}
                onChange={(e) => set({ atMost: e.target.checked })} /> They are at most {draft.threshold}
            </label>
            <label>
              <input type="checkbox" checked={draft.atLeast}
                onChange={(e) => set({ atLeast: e.target.checked })} /> They are at least 1
            </label>
          </fieldset>
        </div>
      </div>
      {problem && <p className="problem" role="alert">{problem}</p>}
      {!anyHidden && <p>Hide at least one cell to run an audit.</p>}
      <p className="actions">
        <button className="primary" disabled={!anyHidden} onClick={() => void run()}>Run audit</button>
      </p>
    </>
  );
}
