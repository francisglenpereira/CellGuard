// The real server, the real solver and a real browser. Nothing is stubbed.
import { expect, test } from '@playwright/test';
import { readFileSync } from 'node:fs';

test('published table: audit, prove, repair, re-audit, export and re-verify', async ({ page }) => {
  const errors: string[] = [];
  page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
  const outside: string[] = [];
  page.on('request', (r) => !r.url().startsWith('http://127.0.0.1') && !r.url().startsWith('blob:') && outside.push(r.url()));

  await page.goto('/');
  await page.getByRole('button', { name: /4×4 reference table/ }).click();
  await page.getByRole('button', { name: 'Continue' }).click();
  await page.getByRole('button', { name: 'Run audit' }).click();
  await expect(page.getByText('All 9 hidden cells checked.')).toBeVisible();

  await page.getByRole('button', { name: /R1, C3: exactly disclosed, 3/ }).click();
  const detail = page.getByRole('region', { name: 'Cell R1, C3' });
  await expect(detail.getByText('(17 + 14) − (13 + 15) = 3').first()).toBeVisible();
  await expect(detail.getByText('Certificate verified')).toBeVisible();

  await page.getByRole('button', { name: 'Graph' }).click();
  await expect(page.getByRole('button', { name: 'R1 to C3, bridge' })).toBeVisible();

  await page.getByRole('button', { name: 'Repair' }).click();
  await page.getByRole('button', { name: 'Suggest cells to hide' }).click();
  await expect(page.getByRole('heading', { name: 'Also hide R4, C1 (value 10)' })).toBeVisible();
  await page.getByRole('button', { name: 'Accept' }).click();
  await page.getByRole('button', { name: 'Re-audit' }).click();
  await expect(page.getByText('All 10 hidden cells checked.')).toBeVisible();
  await expect(page.getByRole('row', { name: 'R1, C3 3 0 to 16' })).toBeVisible();

  await page.getByRole('button', { name: 'Export' }).click();
  const save = async (name: string) => {
    const [download] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name }).click()]);
    return download.path();
  };
  expect(readFileSync(await save('Protected table (CSV)'), 'utf8')).toContain('R4,S,16,S,S,40');
  expect(readFileSync(await save('Findings (CSV)'), 'utf8')).toContain('R1,C3,no_disclosure,0,16');
  expect(readFileSync(await save('Audit report (HTML)'), 'utf8')).toContain('CellGuard disclosure audit');
  const bundle = await save('Proof bundle (JSON)');
  await page.getByLabel('Choose a bundle file').setInputFiles(bundle);
  await expect(page.getByText('Valid: all 10 cells re-verified.')).toBeVisible();

  expect(errors).toEqual([]);
  expect(outside).toEqual([]);
});

test('manual entry works from the keyboard and a blank is never treated as zero', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'New audit' }).click();
  await page.getByLabel('Audit name').fill('Keyboard');
  await page.getByLabel('Prepare to publish').check();
  await page.getByRole('button', { name: 'Continue' }).click();
  for (let i = 0; i < 3; i++) await page.getByRole('button', { name: 'Remove last row' }).click({ trial: false });
  await page.getByRole('button', { name: 'Add row' }).click();
  await page.getByRole('button', { name: 'Remove last column' }).click();

  await page.getByRole('button', { name: 'Continue' }).click();
  await expect(page.getByRole('alert')).toContainText('Row 1, column 1 is empty');

  await page.getByLabel('Row 1, column 1').focus();
  await page.keyboard.type('2');
  await page.keyboard.press('Tab');
  await page.keyboard.type('9');
  await page.getByLabel('Row 2, column 1').fill('8');
  await page.getByLabel('Row 2, column 2').fill('7');
  await page.getByRole('button', { name: 'Fill totals from cells' }).click();
  await page.getByRole('button', { name: 'Continue' }).click();

  await page.getByRole('button', { name: 'Apply rule' }).click();
  await expect(page.getByRole('button', { name: 'Row 1, Column 1: sensitive' })).toBeVisible();
  await page.getByRole('button', { name: 'Run audit' }).click();
  await expect(page.getByText('All 1 hidden cells checked.')).toBeVisible();
  await expect(page.getByRole('button', { name: /Row 1, Column 1: exactly disclosed, 2/ })).toBeVisible();
});

test('a bad file shows where it is wrong', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'New audit' }).click();
  await page.getByLabel('Audit name').fill('Upload');
  await page.getByRole('button', { name: 'Continue' }).click();
  await page.getByLabel('Upload CSV').setInputFiles({
    name: 'bad.csv', mimeType: 'text/csv', buffer: Buffer.from('Row,C1,Total\nR1,-4,1\nTotal,1,1\n'),
  });
  await expect(page.getByRole('alert')).toContainText('Row 1, column 1 must be a whole number');
});
