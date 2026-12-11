import { useEffect, useState } from 'react';
import * as api from './lib/api';
import { emptyDraft, fromTable, type Draft } from './lib/draft';
import type { Health, Sample } from './lib/types';
import { Configure } from './pages/Configure';
import { Create } from './pages/Create';
import { Home } from './pages/Home';
import { Prepare } from './pages/Prepare';
import { Results } from './pages/Results';

type View = 'home' | 'create' | 'prepare' | 'configure' | 'results';
const STEPS: [View, string][] = [['prepare', 'Table'], ['configure', 'Protection'], ['results', 'Results']];

export default function App() {
  const [view, setView] = useState<View>('home');
  const [draft, setDraft] = useState<Draft>(emptyDraft);
  const [info, setInfo] = useState<Health | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api.health().then(setInfo, () => setError('The CellGuard server could not be reached.'));
  }, []);

  const go = (next: View) => {
    setError('');
    setView(next);
  };

  const openSample = async (sample: Sample) => {
    try {
      const table = await api.parseCsv(sample.csv);
      const base = { ...emptyDraft(), name: sample.name, description: sample.description, mode: sample.mode };
      setDraft(fromTable(base, table));
      go('prepare');
    } catch (failure) {
      setError((failure as Error).message);
    }
  };

  const reached = STEPS.findIndex(([v]) => v === view);
  return (
    <>
      <header className="bar">
        <button className="brand" onClick={() => go('home')}>CellGuard</button>
        {reached >= 0 && (
          <nav aria-label="Audit steps">
            <ol>
              {STEPS.map(([step, label], i) => (
                <li key={step}>
                  <button aria-current={step === view ? 'step' : undefined} disabled={i > reached}
                    onClick={() => go(step)}>
                    {i + 1}. {label}
                  </button>
                </li>
              ))}
            </ol>
          </nav>
        )}
      </header>
      {info?.demo && <p className="demo">Public demo. Use sample or synthetic data only.</p>}
      <main>
        {error && <p className="problem" role="alert">{error}</p>}
        {view === 'home' && (
          <Home onNew={() => { setDraft(emptyDraft()); go('create'); }} onSample={openSample}
            onOpen={(saved) => { setDraft(saved); go('prepare'); }} />
        )}
        {view !== 'home' && (
          <div className={`sheet ${view}`}>
            {view === 'create' && <Create draft={draft} onChange={setDraft} onContinue={() => go('prepare')} />}
            {view === 'prepare' && (
              <Prepare draft={draft} maxSide={info?.limits.max_side ?? 50} onChange={setDraft}
                onContinue={() => go('configure')} />
            )}
            {view === 'configure' && <Configure draft={draft} onChange={setDraft} onRun={() => go('results')} />}
            {view === 'results' && <Results draft={draft} onChange={setDraft} />}
          </div>
        )}
      </main>
    </>
  );
}
