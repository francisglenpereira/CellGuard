import { useEffect, useState } from 'react';
import * as api from '../lib/api';
import type { Draft } from '../lib/draft';
import { load, store } from '../lib/storage';
import type { Sample } from '../lib/types';

type Props = { onNew: () => void; onSample: (s: Sample) => void; onOpen: (d: Draft) => void };

// The reference table. R1,C3 looks suppressed but equals (17 + 14) - (13 + 15).
const HERO = [['S', 'S', '3', '12', '29'], ['S', 'S', '11', '14', '39'], ['15', '13', 'S', 'S', '39'],
  ['10', '16', 'S', 'S', '40'], ['38', '44', '27', '38', '147']];

export function Home({ onNew, onSample, onOpen }: Props) {
  const [samples, setSamples] = useState<Sample[]>([]);
  const [saved, setSaved] = useState(load);

  useEffect(() => {
    api.samples().then((s) => setSamples(s.samples), () => setSamples([]));
  }, []);

  const tone = (r: number, c: number, v: string) => {
    if (r === 0 && c === 2) return 'leak';
    if (v === 'S') return 'hatched';
    return r === 4 || c === 4 ? 'total' : '';
  };

  return (
    <>
      <section className="hero">
        <div>
          <h1>Find what your published table gives away.</h1>
          <p>Hiding a small count is not enough when the totals are printed next to it. CellGuard works out
            what can still be calculated, proves it, and suggests what else to hide.</p>
          <p className="actions"><button className="primary" onClick={onNew}>New audit</button></p>
          <h2>Load a sample project</h2>
          <ul className="samples">
            {samples.map((s) => (
              <li key={s.id}>
                <button onClick={() => onSample(s)}>
                  <strong>{s.name}</strong> <span>{s.description}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
        <figure>
          <table className="grid" aria-label="Example: one suppressed value recovered from totals">
            <tbody>
              {HERO.map((line, r) => (
                <tr key={r}>
                  {line.map((v, c) => (
                    <td key={c} className={tone(r, c, v)}>{v === 'S' ? <span className="sr">hidden</span> : v}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
          <figcaption>
            The red 3 was suppressed. Anyone can get it back:
            <span className="sum">(17 + 14) − (13 + 15) = 3</span>
          </figcaption>
        </figure>
      </section>

      <section className="recent">
        <h2>Recent audits</h2>
        <label>
          <input type="checkbox" checked={saved.remember}
            onChange={(e) => setSaved(store({ ...saved, remember: e.target.checked,
              items: e.target.checked ? saved.items : [] }))} />
          Remember audits in this browser
        </label>
        {saved.remember && (
          <label>
            <input type="checkbox" checked={saved.keepTables}
              onChange={(e) => setSaved(store({ ...saved, keepTables: e.target.checked,
                items: e.target.checked ? saved.items : saved.items.map(({ name, date }) => ({ name, date })) }))} />
            Keep the table too, so it can be reopened
          </label>
        )}
        <ul>
          {saved.items.map((item) => (
            <li key={item.name}>
              {item.name}, {item.date}
              {item.draft && <button onClick={() => onOpen(item.draft!)}>Open {item.name}</button>}
              <button onClick={() => setSaved(store({ ...saved, items: saved.items.filter((x) => x !== item) }))}>
                Delete {item.name}
              </button>
            </li>
          ))}
        </ul>
      </section>

      <section className="explain">
        <div>
          <h2>How it works</h2>
          <p>Each hidden cell is an unknown whole number. Each total is an equation. CellGuard finds the smallest
            and largest value every unknown can take, and checks both answers with exact arithmetic.</p>
        </div>
        <div>
          <h2>What it does not guarantee</h2>
          <p>It handles two-way count tables with all totals published. A result of "no disclosure detected"
            assumes the reader has only these figures. Other data or other releases can reveal more. This is
            not differential privacy and not a promise of anonymity.</p>
        </div>
      </section>
    </>
  );
}
