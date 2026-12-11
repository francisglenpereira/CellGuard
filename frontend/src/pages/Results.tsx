import { useCallback, useEffect, useRef, useState } from 'react';
import { AuditTable } from '../components/AuditTable';
import { CellDetail } from '../components/CellDetail';
import { ExportPanel, exportAudit } from '../components/ExportPanel';
import { GraphView } from '../components/GraphView';
import { RepairPanel } from '../components/RepairPanel';
import { key, toPayload, type Draft } from '../lib/draft';
import { interval } from '../lib/names';
import { remember } from '../lib/storage';
import type { Finding, Status } from '../lib/types';
import { useAudit } from '../lib/useAudit';

type Props = { draft: Draft; onChange: (d: Draft) => void };
const TABS = ['Table', 'Graph', 'Repair', 'Export'] as const;
const COUNTS: [Status, string][] = [['exact', 'exact disclosure'], ['narrow', 'narrow'],
  ['no_disclosure', 'with no disclosure detected'], ['unverified', 'unverified']];

export function Results({ draft, onChange }: Props) {
  const [tab, setTab] = useState<(typeof TABS)[number]>('Table');
  const [selected, setSelected] = useState<string | null>(null);
  const [onlyExposed, setOnlyExposed] = useState(false);
  const [audited, setAudited] = useState('');
  const latest = useRef(draft);
  useEffect(() => {
    latest.current = draft;
  }, [draft]);

  const onDone = useCallback((findings: Finding[]) => {
    if (!latest.current.accepted.length) {
      const baseline = Object.fromEntries(findings.map((f) => [key(...f.cell), interval(f)]));
      latest.current = { ...latest.current, baseline };
      onChange(latest.current);
    }
    remember(latest.current);
  }, [onChange]);
  const { run, start, cancel } = useAudit(onDone);

  const reaudit = useCallback(() => {
    const { payload } = toPayload(latest.current);
    if (!payload) return;
    setAudited(latest.current.accepted.join(';'));
    void start(payload);
  }, [start]);

  useEffect(() => {
    reaudit();
  }, [reaudit]);

  const stale = audited !== draft.accepted.join(';');
  const total = run.order.length;
  const count = (s: Status) =>
    run.findings.filter((f) => f.status === s).length +
    (s === 'unverified' && run.phase !== 'running' ? total - run.findings.length : 0);
  const finding = run.findings.find((f) => key(...f.cell) === selected);
  const ready = run.phase === 'done';

  const accept = (cells: string[]) => {
    const history = [...draft.history, draft.accepted];
    onChange({ ...draft, history, accepted: [...draft.accepted, ...cells] });
  };
  const undo = () => {
    onChange({ ...draft, accepted: draft.history[draft.history.length - 1], history: draft.history.slice(0, -1) });
  };

  return (
    <>
      <h1>Results</h1>
      {run.phase === 'running' && (
        <div role="status">
          Checking {run.findings.length} of {total || '…'} hidden cells <button onClick={cancel}>Cancel</button>
          <progress max={total || 1} value={run.findings.length} aria-label="Audit progress" />
        </div>
      )}
      {ready && <p role="status">All {total} hidden cells checked.</p>}
      {(run.phase === 'incomplete' || run.phase === 'cancelled') && (
        <p className="problem" role="alert">
          The audit {run.phase === 'cancelled' ? 'was cancelled and ' : ''}did not finish. Cells without a result
          are unverified; nothing here is a pass for them. <button onClick={reaudit}>Run again</button>
        </p>
      )}
      {run.phase === 'error' && (
        <p className="problem" role="alert">{run.message} <button onClick={reaudit}>Run again</button></p>
      )}

      {total > 0 && (
        <>
          <ul className="summary" data-testid="summary">
            <li>{total} hidden cells</li>
            {COUNTS.map(([status, label]) => (
              <li key={status} className={count(status) ? status : ''}>{count(status)} {label}</li>
            ))}
          </ul>
          <div className="tabs" role="group" aria-label="Result views">
            {TABS.map((t) => <button key={t} aria-pressed={tab === t} onClick={() => setTab(t)}>{t}</button>)}
          </div>
          <div className={tab === 'Table' || tab === 'Graph' ? 'split' : ''}>
            <div>
              {tab === 'Table' && (
                <>
                  <label>
                    <input type="checkbox" checked={onlyExposed} onChange={(e) => setOnlyExposed(e.target.checked)} />
                    Highlight exposed cells only
                  </label>
                  <AuditTable draft={draft} order={run.order} findings={run.findings} selected={selected}
                    onlyExposed={onlyExposed} onSelect={setSelected} />
                </>
              )}
              {tab === 'Graph' && (
                <GraphView draft={draft} findings={run.findings} selected={selected} onSelect={setSelected} />
              )}
              {tab === 'Repair' && (
                <RepairPanel draft={draft} findings={run.findings} baseline={draft.baseline} history={draft.history}
                  ready={ready} stale={stale} onAccept={accept} onUndo={undo} onReaudit={reaudit}
                  onReject={(cells) => onChange({ ...draft, rejected: [...draft.rejected, ...cells] })}
                  onClearRejected={() => onChange({ ...draft, rejected: [] })} />
              )}
              {tab === 'Export' && <ExportPanel draft={draft} ready={ready && !stale} />}
            </div>
            {(tab === 'Table' || tab === 'Graph') && (finding
              ? <CellDetail key={selected} draft={draft} finding={finding} order={run.order}
                  witnesses={run.witnesses}
                  onDownloadProof={() => void exportAudit(draft, 'bundle', 'proof_bundle.json')} />
              : <p className="detail">Select a hidden cell to see what can be calculated about it and why.</p>)}
          </div>
        </>
      )}
    </>
  );
}
