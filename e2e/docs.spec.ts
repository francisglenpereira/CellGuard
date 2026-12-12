// The documentation: the practice website and the two HTML documents, opened as local files.
import { expect, test, type Page } from '@playwright/test';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const root = resolve(__dirname, '..');
const read = (path: string) => readFileSync(resolve(root, path), 'utf8');
const url = (path: string) => pathToFileURL(resolve(root, path)).href;
const SITE = 'docs/interview-prep/index.html';

// the dataset, read independently of the site's own code
const data = () => JSON.parse(read('docs/interview-prep/data.js').replace(/^[^=]*=\s*/, '').replace(/;\s*$/, ''));
const sources = () => read('docs/tools/content/questions-1.md') + read('docs/tools/content/questions-2.md');

const problems: string[] = [];
test.beforeEach(async ({ page }) => {
  problems.length = 0;
  page.on('console', (m) => m.type() === 'error' && problems.push(m.text()));
  page.on('pageerror', (e) => problems.push(e.message));
  page.on('request', (r) => !/^(file|data):/.test(r.url()) && problems.push(`outside request: ${r.url()}`));
});
test.afterEach(() => expect(problems).toEqual([]));

const questions = (page: Page) => page.locator('article.question');
const visible = (page: Page) => page.locator('article.question:not([hidden])');
const count = (page: Page) => page.getByTestId('count');
const title = (page: Page, n: number) => questions(page).nth(n).locator('.question-title');

test('every question in the sources reaches the site and the guide', async ({ page }) => {
  const total = (sources().match(/^=== /gm) ?? []).length;
  expect(total).toBeGreaterThanOrEqual(80);
  expect(data().questions).toHaveLength(total);
  expect((read('docs/INTERVIEW_PREPARATION_GUIDE.md').match(/^\*\*Question:\*\*/gm) ?? [])).toHaveLength(total);
  await page.goto(url(SITE));
  await expect(questions(page)).toHaveCount(total);
  await expect(count(page)).toHaveText(`${total} of ${total} questions`);
  await expect(page.getByRole('heading', { level: 1 })).toContainText('CellGuard');
});

test('search and filters show exactly the matching questions', async ({ page }) => {
  const all = data().questions as { category: string; level: string }[];
  await page.goto(url(SITE));
  const categories = [...new Set(all.map((q) => q.category))];
  for (const category of categories) {
    await page.getByLabel('Category').selectOption(category);
    await expect(visible(page)).toHaveCount(all.filter((q) => q.category === category).length);
  }
  await page.getByLabel('Category').selectOption('');
  await page.getByLabel('Level').selectOption('hard');
  await expect(visible(page)).toHaveCount(all.filter((q) => q.level === 'hard').length);
  await page.getByLabel('Level').selectOption('');

  await page.getByLabel('Search questions').fill('unimodular');
  await expect(visible(page).first()).toBeVisible();
  expect(await visible(page).count()).toBeLessThan(all.length);
  for (const text of await visible(page).evaluateAll((els) => els.map((e) => e.textContent!.toLowerCase())))
    expect(text).toContain('unimodular');
  await page.getByLabel('Search questions').fill('zzzz-nothing');
  await expect(visible(page)).toHaveCount(0);
  await expect(page.getByText('No question matches.')).toBeVisible();
});

test('answers expand, collapse, and switch between short and full', async ({ page }) => {
  await page.goto(url(SITE));
  const answer = questions(page).nth(0).locator('.answer');
  await expect(answer).toBeHidden();
  await title(page, 0).click();
  await expect(title(page, 0)).toHaveAttribute('aria-expanded', 'true');
  await expect(answer.locator('.short')).toBeVisible();
  await expect(answer.locator('.full')).toBeVisible();
  await expect(answer.locator('.refs a').first()).toHaveAttribute('href', /github\.com\/francisglenpereira\/CellGuard\/blob\//);
  await page.getByLabel('Short answers').check();
  await expect(answer.locator('.full')).toBeHidden();
  await expect(answer.locator('.short')).toBeVisible();
  await title(page, 0).click();
  await expect(answer).toBeHidden();
});

test('practice mode hides each answer until it is revealed', async ({ page }) => {
  await page.goto(url(SITE));
  await page.getByLabel('Practice mode').check();
  await title(page, 1).click();
  const card = questions(page).nth(1);
  await expect(card.locator('.short')).toBeHidden();
  await card.getByRole('button', { name: 'Reveal answer' }).click();
  await expect(card.locator('.short')).toBeVisible();
  await title(page, 1).click();
  await title(page, 1).click();
  await expect(card.locator('.short')).toBeHidden();
});

test('bookmarks and understood marks survive a reload', async ({ page }) => {
  const total = data().questions.length;
  await page.goto(url(SITE));
  await expect(page.getByTestId('progress')).toHaveText(`0 of ${total} understood`);
  await title(page, 2).click();
  await questions(page).nth(2).getByRole('button', { name: 'Bookmark' }).click();
  await questions(page).nth(2).getByRole('button', { name: 'Understood' }).click();
  await page.reload();
  await expect(page.getByTestId('progress')).toHaveText(`1 of ${total} understood`);
  await page.getByLabel('Show').selectOption('bookmarked');
  await expect(visible(page)).toHaveCount(1);
  await title(page, 2).click();
  await expect(questions(page).nth(2).getByRole('button', { name: 'Bookmark' })).toHaveAttribute('aria-pressed', 'true');
  await expect(questions(page).nth(2).getByRole('button', { name: 'Understood' })).toHaveAttribute('aria-pressed', 'true');
  await page.getByLabel('Show').selectOption('todo');
  await expect(visible(page)).toHaveCount(total - 1);

  page.once('dialog', (d) => void d.accept());
  await page.getByRole('button', { name: 'Reset progress' }).click();
  await expect(page.getByTestId('progress')).toHaveText(`0 of ${total} understood`);
});

test('damaged saved progress does not break the page', async ({ page }) => {
  await page.goto(url(SITE));
  for (const bad of ['not json', 'null', '{"bookmarks":5}']) {
    await page.evaluate((value) => localStorage.setItem('cellguard-study', value), bad);
    await page.reload();
    await expect(page.getByTestId('progress')).toContainText('0 of');
    await expect(questions(page).first()).toBeVisible();
  }
});

test('random question opens one of the questions being shown', async ({ page }) => {
  await page.goto(url(SITE));
  await page.getByLabel('Category').selectOption('Mathematics');
  for (let i = 0; i < 4; i++) {
    await page.getByRole('button', { name: 'Random question' }).click();
    const open = page.locator('article.question .question-title[aria-expanded="true"]');
    await expect(open).toHaveCount(1);
    await expect(open).toBeFocused();
    await expect(page.locator('article.question[hidden] .question-title[aria-expanded="true"]')).toHaveCount(0);
  }
});

test('works from the keyboard', async ({ page }) => {
  await page.goto(url(SITE));
  await page.keyboard.press('/');
  await expect(page.getByLabel('Search questions')).toBeFocused();
  await page.keyboard.type('jkbur/');
  await expect(page.getByLabel('Search questions')).toHaveValue('jkbur/');
  await page.getByLabel('Search questions').fill('');
  await page.getByLabel('Search questions').blur();
  await page.keyboard.press('j');
  await expect(title(page, 0)).toBeFocused();
  await page.keyboard.press('j');
  await expect(title(page, 1)).toBeFocused();
  await page.keyboard.press('k');
  await expect(title(page, 0)).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(title(page, 0)).toHaveAttribute('aria-expanded', 'true');
  await page.keyboard.press('b');
  await page.keyboard.press('u');
  await expect(questions(page).nth(0).getByRole('button', { name: 'Bookmark' })).toHaveAttribute('aria-pressed', 'true');
  await expect(page.getByTestId('progress')).toContainText('1 of');
});

test('navigation shows the diagrams and returns to the questions', async ({ page }) => {
  await page.goto(url(SITE));
  await page.getByRole('button', { name: 'Diagrams' }).click();
  await expect(page.locator('#diagrams figure svg').first()).toBeVisible();
  expect(await page.locator('#diagrams figure').count()).toBeGreaterThanOrEqual(4);
  await expect(questions(page).first()).toBeHidden();
  await page.getByRole('button', { name: 'Questions' }).click();
  await expect(questions(page).first()).toBeVisible();
});

const PAGES = [SITE, 'docs/USER_MANUAL.html', 'docs/INTERVIEW_PREPARATION_GUIDE.html'];

for (const path of PAGES) {
  test(`no broken links or images: ${path}`, async ({ page }) => {
    await page.goto(url(path));
    const found = await page.evaluate(() => ({
      links: [...document.querySelectorAll('a[href]')].map((a) => a.getAttribute('href')!),
      ids: [...document.querySelectorAll('[id]')].map((e) => e.id),
      brokenImages: [...document.images].filter((i) => !i.complete || !i.naturalWidth).map((i) => i.src),
    }));
    expect(found.brokenImages).toEqual([]);
    expect(found.links.length).toBeGreaterThan(0);
    const broken = found.links.filter((href) => {
      if (href.startsWith('#')) return !found.ids.includes(decodeURIComponent(href.slice(1)));
      const code = href.match(/^https:\/\/github\.com\/francisglenpereira\/CellGuard\/blob\/[0-9a-f]{40}\/([^#]+)(?:#L(\d+))?$/);
      if (code) {
        const file = resolve(root, code[1]);
        return !existsSync(file) || Number(code[2] ?? 1) > readFileSync(file, 'utf8').split('\n').length;
      }
      if (/^https?:/.test(href)) return false;
      return !existsSync(resolve(root, dirname(path), href.split('#')[0]));
    });
    expect(broken).toEqual([]);
  });

  test(`fits a phone without sideways scrolling: ${path}`, async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 700 });
    await page.goto(url(path));
    if (path === SITE) await title(page, 0).click();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  });
}

test('the manual and guide render their pictures, diagrams and equations', async ({ page }) => {
  await page.goto(url('docs/USER_MANUAL.html'));
  expect(await page.locator('img').count()).toBeGreaterThanOrEqual(20);
  await page.goto(url('docs/INTERVIEW_PREPARATION_GUIDE.html'));
  expect(await page.locator('figure.diagram svg').count()).toBeGreaterThanOrEqual(4);
  expect(await page.locator('math').count()).toBeGreaterThan(50);
  const text = await page.locator('main').innerText();
  expect(text).not.toContain('$$');
  expect(text).not.toContain('[[');
  expect(text).not.toContain('```');
});
