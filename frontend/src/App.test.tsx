import { cleanup, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import recorded from './test/recorded.json';
import { serve } from './test/server';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
beforeEach(() => localStorage.clear());

const click = async (name: string | RegExp) => userEvent.click(await screen.findByRole('button', { name }));

async function toResults() {
  render(<App />);
  await click(/4×4 reference table/);
  await click('Continue');
  await click('Run audit');
  await screen.findByText('All 9 hidden cells checked.');
}

describe('home', () => {
  it('offers a new audit and the samples, with recent audits off', async () => {
    serve();
    render(<App />);
    expect(screen.getByRole('heading', { level: 1 }).textContent).toContain('gives away');
    expect(await screen.findByRole('button', { name: /4×4 reference table/ })).toBeTruthy();
    expect((screen.getByLabelText('Remember audits in this browser') as HTMLInputElement).checked).toBe(false);
  });

  it('warns on the public demo', async () => {
    serve({ '/api/health': () => new Response(JSON.stringify({ ...recorded.health, demo: true })) });
    render(<App />);
    expect(await screen.findByText(/Use sample or synthetic data only/)).toBeTruthy();
  });
});

describe('preparing a table', () => {
  it('will not continue with a blank cell and says where it is', async () => {
    const calls = serve();
    render(<App />);
    await click('New audit');
    await userEvent.type(screen.getByLabelText('Audit name'), 'Mine');
    await click('Continue');
    await click('Continue');
    expect(screen.getByRole('alert').textContent).toContain('Row 1, column 1');
    expect(calls.some((c) => c.url === '/api/validate')).toBe(false);
  });

  it('shows problems found by the server', async () => {
    serve({
      '/api/validate': () => new Response(JSON.stringify({
        issues: [{ row: 2, col: null, message: 'Row 2: published cells exceed the total by 3.' }],
        hidden: [], sensitive: [], small_cells: [],
      })),
    });
    render(<App />);
    await click(/4×4 reference table/);
    await click('Continue');
    expect((await screen.findByRole('alert')).textContent).toContain('exceed the total by 3');
  });
});

describe('results', () => {
  it('summarises, marks the exposed cell and shows its proof', async () => {
    serve();
    await toResults();
    expect(screen.getByTestId('summary').textContent).toContain('1 exact disclosure');
    await click(/R1, C3: exactly disclosed/);
    const detail = screen.getByRole('region', { name: 'Cell R1, C3' });
    expect(within(detail).getAllByText('(17 + 14) − (13 + 15) = 3').length).toBeGreaterThan(0);
    expect(within(detail).getByText('Certificate verified')).toBeTruthy();
    await click('Show example tables');
    expect(within(detail).getAllByRole('table')).toHaveLength(2);
  });

  it('never presents an unfinished run as a result', async () => {
    const partial = recorded.events.slice(0, 3).map((e) => JSON.stringify(e)).join('\n') + '\n';
    serve({ '/api/audit': () => new Response(partial) });
    render(<App />);
    await click(/4×4 reference table/);
    await click('Continue');
    await click('Run audit');
    expect(await screen.findByText(/did not finish/)).toBeTruthy();
    expect(screen.getByTestId('summary').textContent).toContain('7 unverified');
    expect(screen.queryByText(/hidden cells checked/)).toBeNull();
  });

  it('reports a server error', async () => {
    const line = JSON.stringify({ type: 'error', code: 'infeasible', message: 'No table matches.' });
    serve({ '/api/audit': () => new Response(line + '\n') });
    render(<App />);
    await click(/4×4 reference table/);
    await click('Continue');
    await click('Run audit');
    expect((await screen.findByRole('alert')).textContent).toContain('No table matches.');
  });

  it('draws the graph and names the bridge', async () => {
    serve();
    await toResults();
    await click('Graph');
    expect(screen.getByRole('button', { name: 'R1 to C3, bridge' })).toBeTruthy();
    expect(screen.getAllByRole('button', { name: / to C\d/ })).toHaveLength(9);
  });

  it('suggests a repair, applies it, re-audits and can undo', async () => {
    const calls = serve();
    await toResults();
    await click('Repair');
    await click('Suggest cells to hide');
    expect(await screen.findByText(/Also hide R4, C1/)).toBeTruthy();
    await click('Accept');
    await click('Re-audit');
    const audits = () => calls.filter((c) => c.url === '/api/audit');
    await vi.waitFor(() => expect(audits()).toHaveLength(2));
    expect(audits()[1].body).toMatchObject({ config: { complementary: [[3, 0]] } });
    await click('Repair');
    await click('Undo');
    await click('Re-audit');
    await vi.waitFor(() => expect(audits()).toHaveLength(3));
    expect(audits()[2].body).toMatchObject({ config: { complementary: [] } });
  });

  it('sends a rejected cell back so it is not suggested again', async () => {
    const calls = serve();
    await toResults();
    await click('Repair');
    await click('Suggest cells to hide');
    await click('Reject and suggest another');
    const repairs = calls.filter((c) => c.url === '/api/repair');
    expect(repairs[1].body).toMatchObject({ rejected: [[3, 0]] });
  });

  it('downloads an export built by the server', async () => {
    const calls = serve({ '/api/export/protected': () => new Response('Row,Total\n') });
    URL.createObjectURL = vi.fn(() => 'blob:x');
    URL.revokeObjectURL = vi.fn();
    const clicked = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
    await toResults();
    await click('Export');
    await click('Protected table (CSV)');
    await vi.waitFor(() => expect(clicked).toHaveBeenCalled());
    expect(calls.at(-1)?.url).toBe('/api/export/protected');
  });

  it('remembers an audit only after opting in, without its table', async () => {
    serve();
    render(<App />);
    await userEvent.click(screen.getByLabelText('Remember audits in this browser'));
    await click(/4×4 reference table/);
    await click('Continue');
    await click('Run audit');
    await screen.findByText('All 9 hidden cells checked.');
    expect(localStorage.getItem('cellguard')).toContain('reference table');
    expect(localStorage.getItem('cellguard')).not.toContain('147');
    await click('CellGuard');
    expect(await screen.findByRole('button', { name: /Delete/ })).toBeTruthy();
  });
});

describe('navigating away and back', () => {
  it('keeps the repair history and the before values', async () => {
    serve();
    await toResults();
    await click('Repair');
    await click('Suggest cells to hide');
    await click('Accept');
    await click('Re-audit');
    await screen.findByText('All 9 hidden cells checked.');
    await click('2. Protection');
    await click('Run audit');
    await click('Repair');
    expect(screen.getByRole('button', { name: 'Undo' })).toHaveProperty('disabled', false);
    expect(screen.getByRole('row', { name: /R1, C3 3 3/ })).toBeTruthy();
  });
});
