import { useState } from 'react';
import * as api from '../lib/api';
import { pair, toPayload, type Draft } from '../lib/draft';

const FILES = [
  ['protected', 'Protected table (CSV)', 'protected_table.csv', 'Safe to share: contains no hidden values.'],
  ['findings', 'Findings (CSV)', 'findings.csv', 'Internal: an exact finding is the sensitive value.'],
  ['report', 'Audit report (HTML)', 'audit_report.html',
    'Internal: explanations and decisions. Print it to make a PDF.'],
  ['bundle', 'Proof bundle (JSON)', 'proof_bundle.json',
    'Internal: certificates and example tables for re-checking.'],
] as const;

export async function exportAudit(draft: Draft, kind: string, filename: string) {
  const { payload } = toPayload(draft);
  if (!payload) return;
  const body = { ...payload, name: draft.name || 'Audit', description: draft.description,
    accepted: draft.accepted.map(pair), rejected: draft.rejected.map(pair) };
  api.download(await api.exportFile(kind, body), filename);
}

export function ExportPanel({ draft, ready }: { draft: Draft; ready: boolean }) {
  const [status, setStatus] = useState('');

  const get = async (kind: string, filename: string) => {
    setStatus('Preparing the file…');
    try {
      await exportAudit(draft, kind, filename);
      setStatus(`Downloaded ${filename}.`);
    } catch (failure) {
      setStatus((failure as Error).message);
    }
  };

  const verify = async (file: File | undefined) => {
    if (!file) return;
    try {
      const result = await api.verifyBundle(file);
      setStatus(result.valid
        ? `Valid: all ${result.checked} cells re-verified.`
        : `Not valid. ${result.problems.join(' ')}`);
    } catch (failure) {
      setStatus((failure as Error).message);
    }
  };

  return (
    <div>
      {!ready && <p className="warn">Exports are available after a completed audit of the current cells.</p>}
      <ul className="exports">
        {FILES.map(([kind, label, filename, note]) => (
          <li key={kind}>
            <button disabled={!ready} onClick={() => void get(kind, filename)}>{label}</button>
            <span>{note}</span>
          </li>
        ))}
      </ul>
      <h3>Check a proof bundle</h3>
      <label className="file">Choose a bundle file
        <input type="file" accept=".json,application/json"
          onChange={(e) => { void verify(e.target.files?.[0]); e.target.value = ''; }} />
      </label>
      <p role="status">{status}</p>
    </div>
  );
}
