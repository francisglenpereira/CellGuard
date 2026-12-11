import type { Draft, Mode } from '../lib/draft';

type Props = { draft: Draft; onChange: (d: Draft) => void; onContinue: () => void };

const MODES: [Mode, string, string][] = [
  ['prepare', 'Prepare to publish', 'You have the full counts and want to decide what to hide.'],
  ['check', 'Check an already-published table', 'Hidden cells are already blank and you do not know their values.'],
];

export function Create({ draft, onChange, onContinue }: Props) {
  return (
    <form className="narrow" onSubmit={(e) => { e.preventDefault(); onContinue(); }}>
      <h1>New audit</h1>
      <label className="field">Audit name
        <input value={draft.name} maxLength={100} required
          onChange={(e) => onChange({ ...draft, name: e.target.value })} />
      </label>
      <label className="field">Description (optional)
        <textarea value={draft.description} maxLength={2000} rows={2}
          onChange={(e) => onChange({ ...draft, description: e.target.value })} />
      </label>
      <fieldset>
        <legend>What are you doing with this two-way count table?</legend>
        {MODES.map(([mode, title, hint]) => (
          <label key={mode} className="choice">
            <input type="radio" name="mode" checked={draft.mode === mode}
              onChange={() => onChange({ ...draft, mode })} />
            <span><strong>{title}</strong><br />{hint}</span>
          </label>
        ))}
      </fieldset>
      <button className="primary" type="submit">Continue</button>
    </form>
  );
}
