// Layout and legibility on every screen. Appearance is judged by eye; these catch what breaks.
import { expect, test, type Page } from '@playwright/test';

/** Text whose colour does not reach 4.5:1 against the nearest solid background. */
function faintText(page: Page) {
  return page.evaluate(() => {
    const rgb = (css: string) => css.match(/[\d.]+/g)!.map(Number);
    const light = ([r, g, b]: number[]) => {
      const f = (v: number) => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
      return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
    };
    const behind = (el: Element | null): number[] => {
      for (; el; el = el.parentElement) {
        const c = rgb(getComputedStyle(el).backgroundColor);
        if ((c[3] ?? 1) > 0.9) return c;
      }
      return [255, 255, 255];
    };
    const bad: string[] = [];
    for (const el of document.querySelectorAll('body *')) {
      const text = [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent!.trim()).join('');
      if (!text || el.closest('.sr, [disabled], option') || !el.getClientRects().length) continue;
      const style = getComputedStyle(el);
      const fg = rgb(el instanceof SVGElement ? style.fill : style.color);
      const [a, b] = [light(fg), light(behind(el))].sort((x, y) => y - x);
      const ratio = (a + 0.05) / (b + 0.05);
      if (ratio < 4.5) bad.push(`"${text.slice(0, 30)}" ${ratio.toFixed(2)}`);
    }
    return bad;
  });
}

async function check(page: Page, screen: string) {
  await page.evaluate(() => document.fonts.ready);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect.soft(overflow, `${screen}: sideways scroll`).toBeLessThanOrEqual(0);
  expect.soft(await faintText(page), `${screen}: faint text`).toEqual([]);
}

for (const [label, width] of [['desktop', 1280], ['phone', 375]] as const) {
  test(`every screen is legible and fits: ${label}`, async ({ page }) => {
    const errors: string[] = [];
    const outside: string[] = [];
    page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
    page.on('request', (r) => !/^(http:\/\/127\.0\.0\.1|blob:|data:)/.test(r.url()) && outside.push(r.url()));
    await page.setViewportSize({ width, height: 800 });
    const click = (name: string | RegExp) => page.getByRole('button', { name }).click();

    await page.goto('/');
    await page.getByRole('button', { name: /4×4 reference/ }).waitFor();
    await check(page, 'home');
    const desk = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    expect(desk).not.toBe('rgb(251, 252, 253)');
    const fonts = await page.evaluate(async () => {
      await document.fonts.ready;
      return [...document.fonts].filter((f) => f.status === 'loaded').map((f) => f.family.replace(/"/g, ''));
    });
    expect(fonts).toContain('Source Sans 3 Variable');
    expect(fonts).toContain('Source Serif 4 Variable');

    await click('New audit');
    await check(page, 'new audit');
    await click('CellGuard');
    await click(/4×4 reference/);
    await check(page, 'table');
    await click('Continue');
    await check(page, 'protection');
    await click('Run audit');
    await page.getByText('All 9 hidden cells checked.').waitFor();
    await click(/R1, C3: exactly/);
    await check(page, 'results');
    if (width === 375) {
      const cut = await page.locator('.grid.results').evaluate((t) => t.scrollWidth - t.parentElement!.clientWidth);
      expect.soft(cut, 'the sample result table fits a phone').toBeLessThanOrEqual(0);
    }
    await click('Graph');
    await check(page, 'graph');
    await click('Repair');
    await click('Suggest cells to hide');
    await page.getByRole('button', { name: 'Accept' }).waitFor();
    await check(page, 'repair');
    await click('Export');
    await check(page, 'export');

    expect(errors).toEqual([]);
    expect(outside).toEqual([]);
  });
}

for (const [label, width] of [['desktop', 1280], ['phone', 375]] as const) {
  test(`error, expanded and repaired states are legible and fit: ${label}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    const click = (name: string | RegExp) => page.getByRole('button', { name }).click();

    await page.goto('/');
    await click('New audit');
    await page.getByLabel('Audit name').fill('States');
    await click('Continue');
    await click('Continue');
    await page.getByRole('alert').waitFor();
    await check(page, 'validation errors');
    // short page after a long one: no leftover height
    const spare = await page.evaluate(() => document.documentElement.scrollHeight - document.querySelector('#root')!.getBoundingClientRect().height);
    expect(spare).toBeLessThanOrEqual(1);

    await click('CellGuard');
    await click(/Clinic visits/);
    await click('Continue');
    await click('Apply rule');
    await page.getByRole('button', { name: /: sensitive/ }).first().waitFor();
    await check(page, 'marked cells');

    await click('CellGuard');
    await click(/4×4 reference/);
    await click('Continue');
    await click('Run audit');
    await click(/R1, C3: exactly/);
    for (const part of ['Show equations', 'Show certificate', 'Show example tables']) await click(part);
    await check(page, 'expanded proof');
    await click('Repair');
    await click('Suggest cells to hide');
    await click('Accept');
    await check(page, 'stale');
    await click('Re-audit');
    await page.getByText('All 10 hidden cells checked.').waitFor();
    await check(page, 'before and after');
    await page.getByRole('button', { name: 'Table', exact: true }).click();
    await check(page, 'repaired table');
  });
}
