import { useState } from 'react';
import { key, type Draft } from '../lib/draft';
import { STATUS, cellName, interval } from '../lib/names';
import type { Explanation, Finding, Pair, Proof } from '../lib/types';

type Props = {
  draft: Draft;
  finding: Finding;
  order: Pair[];
  witnesses: number[][];
  onDownloadProof: () => void;
};

export function CellDetail({ draft, finding, order, witnesses, onDownloadProof }: Props) {
  const [open, setOpen] = useState({ equations: false, certificate: false, examples: false });
  const name = cellName(draft, finding.cell);
  const { lower, upper } = finding;
  const verified = lower !== null && upper !== null;
  const lineName = (kind: string, index: number) =>
    `${kind === 'row' ? 'row' : 'column'} ${(kind === 'row' ? draft.rows : draft.cols)[index]}`;

  const story = (title: string, e: Explanation) => (
    <section>
      <h3>{title}</h3>
      <ul>
        {e.terms.map((t) => (
          <li key={t.kind + t.index}>
            {t.coefficient.startsWith('-') ? 'Subtract' : 'Add'} the hidden cells of {lineName(t.kind, t.index)}:{' '}
            {t.total} − {t.published} = {t.hidden_sum}
          </li>
        ))}
        {e.adjustments.map((a) => (
          <li key={key(...a.cell)}>
            {cellName(draft, a.cell)} is left over ({a.coefficient}), so its limit {a.limit} is used.
          </li>
        ))}
      </ul>
      <p className="sum">{e.arithmetic}</p>
    </section>
  );

  /** The equations an outsider can write down: hidden cells of a line add to total minus published. */
  const equations = () => {
    const hidden = new Set(order.map((c) => key(...c)));
    return (['row', 'col'] as const).flatMap((kind) => {
      const axis = kind === 'row' ? 0 : 1;
      return (kind === 'row' ? draft.rows : draft.cols).flatMap((_, index) => {
        const cells = order.filter((c) => c[axis] === index);
        if (!cells.length) return [];
        let rhs = Number((kind === 'row' ? draft.rowTotals : draft.colTotals)[index]);
        draft.cells.forEach((row, r) =>
          row.forEach((v, c) => {
            if ((kind === 'row' ? r : c) === index && !hidden.has(key(r, c))) rhs -= Number(v);
          }),
        );
        return [{ kind, index, cells, rhs }];
      });
    });
  };

  const example = (title: string, proof: Proof) => {
    const filling = new Map(order.map((c, i) => [key(...c), witnesses[proof.witness]?.[i]]));
    const target = key(...finding.cell);
    return (
      <div className="scroll">
        <table className="grid small" aria-label={title}>
          <caption>{title}</caption>
          <tbody>
            {draft.rows.map((label, r) => (
              <tr key={r}>
                <th scope="row">{label}</th>
                {draft.cols.map((_, c) => {
                  const k = key(r, c);
                  const tone = k === target ? 'leak' : filling.has(k) ? 'hatched' : '';
                  return <td key={c} className={tone}>{filling.has(k) ? filling.get(k) : draft.cells[r][c]}</td>;
                })}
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
  };

  const toggle = (part: keyof typeof open, label: string) => (
    <button aria-expanded={open[part]} onClick={() => setOpen({ ...open, [part]: !open[part] })}>
      {open[part] ? 'Hide' : 'Show'} {label}
    </button>
  );

  const fixed = verified && lower.bound === upper.bound;

  return (
    <section className="detail" aria-label={`Cell ${name}`}>
      <h2>{name}</h2>
      <p className={`verdict ${finding.status}`}>
        <span aria-hidden="true">{STATUS[finding.status].icon}</span> {STATUS[finding.status].label}
        {finding.sensitive ? ' (sensitive)' : ''}
      </p>
      <p>Possible values: <strong>{interval(finding)}</strong></p>
      <p className={verified ? 'good' : 'problem'}>
        {verified ? 'Certificate verified' : 'Not verified: do not rely on this cell'}
      </p>
      {finding.known_small && <p>A reader can tell this count is at most {draft.threshold}.</p>}
      {finding.bridge && <p>This cell is a bridge in the graph: no loop of hidden cells passes through it.</p>}
      {fixed
        ? finding.upper_explanation && story('Why the value is fixed', finding.upper_explanation)
        : <>
            {finding.lower_explanation && story('Why it cannot be lower', finding.lower_explanation)}
            {finding.upper_explanation && story('Why it cannot be higher', finding.upper_explanation)}
          </>}
      <div className="toolbar">
        {toggle('equations', 'equations')}
        {toggle('certificate', 'certificate')}
        {verified && toggle('examples', 'example tables')}
        <button disabled={!verified} onClick={onDownloadProof}>Download proof</button>
      </div>
      {open.equations && (
        <ul>
          {equations().map((l) => (
            <li key={l.kind + l.index}>
              {lineName(l.kind, l.index)}: {l.cells.map((c) => `x(${cellName(draft, c)})`).join(' + ')} = {l.rhs}
            </li>
          ))}
        </ul>
      )}
      {open.certificate && (
        <>
          <p>Multiply each equation by its number and add them. The result bounds this cell.</p>
          {([['Lower', lower], ['Upper', upper]] as const).map(([title, proof]) => proof && (
            <p key={title}>
              {title} bound {proof.bound}:{' '}
              {proof.multipliers.length
                ? proof.multipliers.map(([kind, index, y]) => `${y} × (${lineName(kind, index)})`).join(', ')
                : 'no equations needed, the cell limit is enough'}
            </p>
          ))}
        </>
      )}
      {open.examples && lower && upper && (
        <>
          <p>Both tables below match every published figure.</p>
          {example(`Lowest possible: ${lower.bound}`, lower)}
          {example(`Highest possible: ${upper.bound}`, upper)}
        </>
      )}
    </section>
  );
}
