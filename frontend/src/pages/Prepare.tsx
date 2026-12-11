import { useState } from 'react';
import { DataGrid } from '../components/DataGrid';
import * as api from '../lib/api';
import { computeTotals, fromTable, resize, toPayload, type Draft } from '../lib/draft';
import type { Issue } from '../lib/types';

type Props = { draft: Draft; maxSide: number; onChange: (d: Draft) => void; onContinue: () => void };

export function Prepare({ draft, maxSide, onChange, onContinue }: Props) {
  const [issues, setIssues] = useState<Issue[]>([]);
  const [checked, setChecked] = useState(false);

  const change = (next: Draft) => {
    setIssues([]);
    setChecked(false);
    onChange(next);
  };

  const check = async (): Promise<boolean> => {
    const { payload, errors } = toPayload(draft);
    let found = errors;
    if (payload) {
      // protection settings are chosen on the next screen, so only the figures are checked here
      const config = { ...payload.config, primary: [], complementary: [],
        primary_at_most_threshold: false, primary_at_least_one: false };
      try {
        found = (await api.validate({ table: payload.table, config }, false)).issues;
      } catch (failure) {
        found = (failure as api.ApiError).issues;
      }
    }
    setIssues(found);
    setChecked(found.length === 0);
    return found.length === 0;
  };

  const upload = async (file: File | undefined) => {
    if (!file) return;
    try {
      change(fromTable(draft, await api.parseCsv(file)));
    } catch (failure) {
      setIssues((failure as api.ApiError).issues);
    }
  };

  const template = async () =>
    api.download(new Blob([(await api.samples()).template], { type: 'text/csv' }), 'cellguard_template.csv');

  const grow = (rows: number, cols: number) => change(resize(draft, rows, cols, maxSide));

  return (
    <>
      <h1>Table</h1>
      <p>Type a whole number for a published count (0 included) or <strong>S</strong> for a suppressed one.
        Blank and missing values are not accepted.</p>
      <div className="toolbar">
        <label className="file">Upload CSV
          <input type="file" accept=".csv,text/csv"
            onChange={(e) => { void upload(e.target.files?.[0]); e.target.value = ''; }} />
        </label>
        <button onClick={() => void template()}>Download CSV template</button>
        <button onClick={() => grow(1, 0)}>Add row</button>
        <button onClick={() => grow(-1, 0)}>Remove last row</button>
        <button onClick={() => grow(0, 1)}>Add column</button>
        <button onClick={() => grow(0, -1)}>Remove last column</button>
        {draft.mode === 'prepare' && (
          <button onClick={() => change(computeTotals(draft))}>Fill totals from cells</button>
        )}
      </div>
      <DataGrid draft={draft} issues={issues} onChange={change} />
      {issues.length > 0 && (
        <div className="problem" role="alert">
          <p>Fix {issues.length === 1 ? 'this problem' : 'these problems'} to continue.</p>
          <ul>{issues.slice(0, 12).map((i, n) => <li key={n}>{i.message}</li>)}</ul>
        </div>
      )}
      {checked && <p className="good" role="status">The figures are consistent.</p>}
      <p className="actions">
        <button onClick={() => void check()}>Validate</button>
        <button className="primary" onClick={() => void check().then((ok) => ok && onContinue())}>Continue</button>
      </p>
    </>
  );
}
