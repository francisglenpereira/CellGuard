// Builds the guide, the HTML documents and the practice site's data from the sources in content/.
//
//   cd e2e && npm ci && npx playwright install chromium     (renders the diagrams)
//   cd docs/tools && npm ci && node build.mjs
//
// Every [[path#symbol]] and every "R:" line is checked against the source tree, so a reference to a
// file or function that does not exist stops the build.
import katex from 'katex';
import { Marked } from 'marked';
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '..', '..');
const read = (path) => readFileSync(resolve(root, path), 'utf8').replace(/\r\n/g, '\n');
const write = (path, text) => writeFileSync(resolve(root, path), text);
const REPO = 'https://github.com/francisglenpereira/CellGuard/blob';
// code links point at the newest commit that touched application code, so line numbers stay right
const COMMIT = execFileSync('git', ['log', '-1', '--format=%H', '--', 'backend', 'frontend', 'e2e/workflow.spec.ts',
  'e2e/design.spec.ts', 'scripts', 'samples', '.github', 'Dockerfile', 'render.yaml'], { cwd: root })
  .toString().trim();

// ---------- source references ----------

function reference(spec) {
  const [path, symbol] = spec.trim().split('#');
  if (!existsSync(resolve(root, path))) throw new Error(`No such file: ${path}`);
  let line;
  if (symbol) {
    const name = symbol.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const defined = new RegExp(`\\b(def|class|function|const)\\s+${name}\\b`);
    line = read(path).split('\n').findIndex((text) => defined.test(text)) + 1;
    if (!line) throw new Error(`No "${symbol}" in ${path}`);
  }
  const file = path.split('/').pop();
  return {
    path,
    symbol: symbol ?? null,
    label: symbol ? `${symbol} (${file})` : file,
    url: `${REPO}/${COMMIT}/${path}${line ? `#L${line}` : ''}`,
  };
}

// ---------- markdown ----------

const slug = (text) => text.toLowerCase().replace(/<[^>]+>/g, '').replace(/&[a-z]+;/g, '')
  .replace(/[^\p{L}\p{N}\s_-]/gu, '').trim().replace(/\s/g, '-');
const escapeHtml = (text) => text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const tex = (source, display) => {
  const math = katex.renderToString(source, { output: 'mathml', displayMode: display, strict: false });
  return display ? `<span class="equation">${math}</span>` : math;
};

/** Run `change` on everything that is not inside a code block or code span. */
const outsideCode = (markdown, change) =>
  markdown.split(/(```[\s\S]*?```|`[^`\n]*`)/).map((part, i) => (i % 2 ? part : change(part))).join('');

function toHtml(markdown, { diagrams = [], inline = false } = {}) {
  const math = [];
  const hold = (source, display) => `\u0000${math.push(tex(source, display)) - 1}\u0000`;
  const prepared = outsideCode(markdown, (part) => part
    .replace(/\$\$([\s\S]+?)\$\$/g, (_, source) => hold(source, true))
    .replace(/\$([^$\n]+?)\$/g, (_, source) => hold(source, false)));
  const marked = new Marked({ gfm: true });
  const used = new Map();
  marked.use({
    renderer: {
      heading({ tokens, depth, text }) {
        const base = slug(text);
        const seen = used.get(base) ?? 0;
        used.set(base, seen + 1);
        return `<h${depth} id="${seen ? `${base}-${seen}` : base}">${this.parser.parseInline(tokens)}</h${depth}>\n`;
      },
      code({ text, lang }) {
        if (lang === 'mermaid') return `<figure class="diagram">${diagrams[0] === undefined ? '' : diagrams.shift()}</figure>\n`;
        return `<pre><code>${escapeHtml(text)}</code></pre>\n`;
      },
      table(token) {
        const cell = (c, tag) => `<${tag}${c.align ? ` class="${c.align}"` : ''}>${this.parser.parseInline(c.tokens)}</${tag}>`;
        const head = token.header.map((c) => cell(c, 'th')).join('');
        const body = token.rows.map((r) => `<tr>${r.map((c) => cell(c, 'td')).join('')}</tr>`).join('');
        return `<div class="scroll"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>\n`;
      },
    },
  });
  const html = inline ? marked.parseInline(prepared) : marked.parse(prepared);
  return html.replace(/\u0000(\d+)\u0000/g, (_, i) => math[Number(i)]);
}

async function renderDiagrams(sources) {
  const require = createRequire(resolve(root, 'e2e', 'package.json'));
  const { chromium } = require('@playwright/test');
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.setContent('<!doctype html><body></body>');
  await page.addScriptTag({ path: resolve(here, 'node_modules', 'mermaid', 'dist', 'mermaid.min.js') });
  const svgs = [];
  for (const [i, source] of sources.entries()) {
    svgs.push(await page.evaluate(async ([code, id]) => {
      window.mermaid.initialize({ startOnLoad: false, theme: 'base', securityLevel: 'strict',
        fontFamily: 'system-ui, sans-serif',
        themeVariables: { primaryColor: '#eef4f4', primaryBorderColor: '#0a6470', primaryTextColor: '#122b33',
          lineColor: '#4d6a73', secondaryColor: '#f4f1e8', tertiaryColor: '#ffffff', fontSize: '15px' } });
      return (await window.mermaid.render(id, code)).svg;
    }, [source, `diagram-${i}`]));
  }
  await browser.close();
  return svgs;
}

// ---------- question bank ----------

function questions() {
  const text = ['questions-1.md', 'questions-2.md'].map((f) => read(`docs/tools/content/${f}`)).join('\n');
  return text.split(/^=== /m).filter((block) => block.trim()).map((block, index) => {
    const [head, ...lines] = block.trim().split('\n');
    const [category, level] = head.split('|').map((s) => s.trim());
    const fields = Object.fromEntries(lines.map((line) => [line.slice(0, line.indexOf(':')), line.slice(line.indexOf(':') + 2)]));
    for (const key of ['Q', 'S', 'D', 'F', 'A', 'R'])
      if (!fields[key]) throw new Error(`Question ${index + 1} has no ${key}: line`);
    if (!['easy', 'medium', 'hard'].includes(level)) throw new Error(`Question ${index + 1}: bad level ${level}`);
    return { id: index + 1, category, level, fields, refs: fields.R.split(',').map(reference) };
  });
}

function bankMarkdown(bank) {
  const groups = [...new Set(bank.map((q) => q.category))];
  const out = ['## 11. Question bank', '',
    `${bank.length} questions in ${groups.length} categories. To practise with hidden answers, use the ` +
    '[practice website](interview-prep/index.html).', '',
    '| Category | Questions |', '|---|--:|',
    ...groups.map((g) => `| [${g}](#${slug(g)}-questions) | ${bank.filter((q) => q.category === g).length} |`), ''];
  let number = 0;
  for (const group of groups) {
    out.push(`### ${group} questions`, '');
    for (const q of bank.filter((x) => x.category === group)) {
      const f = q.fields;
      out.push(`#### Q${++number}. ${f.Q}`, '', `*Level: ${q.level}*`, '',
        `**Question:** ${f.Q}`, '', `**Short spoken answer:** ${f.S}`, '', `**Deep explanation:** ${f.D}`, '',
        `**Likely follow-up:** ${f.F}`, '', `**Follow-up answer:** ${f.A}`, '',
        `**Code reference:** ${q.refs.map((r) => `[${r.label}](${r.url})`).join(', ')}`, '');
    }
  }
  return out.join('\n');
}

// GitHub eats the backslash in \{ before its math renderer sees it
const forGitHub = (markdown) => outsideCode(markdown, (part) =>
  part.replace(/\$[^$]+\$/g, (math) => math.replace(/\\\{/g, '\\lbrace ').replace(/\\\}/g, '\\rbrace ')));

const resolveRefs = (markdown) => markdown.replace(/\[\[([^\]]+)\]\]/g, (_, spec) => {
  const r = reference(spec);
  return `[\`${r.symbol ?? r.path.split('/').pop()}\`](${r.url})`;
});

// ---------- HTML documents ----------

const CSS = `
:root{--ink:#122b33;--soft:#4d6a73;--petrol:#113b48;--teal:#0a6470;--desk:#dde6e9;--line:#c9d5d9;--wash:#f1f6f6;--note:#f6f1e2}
*{box-sizing:border-box}
body{margin:0;background:var(--desk);color:var(--ink);font:16px/1.6 "Source Sans 3",system-ui,"Segoe UI",sans-serif}
header{background:var(--petrol);color:#fff;padding:.7rem 1rem;display:flex;gap:1.2rem;flex-wrap:wrap;align-items:baseline}
header strong{font:600 1.2rem "Source Serif 4",Georgia,serif}
header a{color:#fff}
.page{display:grid;grid-template-columns:17rem minmax(0,1fr);gap:1.5rem;max-width:84rem;margin:1.5rem auto;padding:0 1rem}
nav.contents{position:sticky;top:1rem;align-self:start;max-height:calc(100vh - 2rem);overflow:auto;font-size:.92rem}
nav.contents a{display:block;color:var(--ink);text-decoration:none;padding:.12rem 0}
nav.contents a.l3{padding-left:1rem;color:var(--soft)}
nav.contents a:hover{color:var(--teal);text-decoration:underline}
main{background:#fff;border:1px solid var(--line);border-radius:6px;padding:2rem 2.4rem;min-width:0;overflow-wrap:break-word}
h1,h2,h3,h4{font-family:"Source Serif 4",Georgia,serif;line-height:1.25;color:var(--petrol)}
h1{font-size:2rem;margin-top:0}h2{margin-top:2.6rem;border-bottom:2px solid var(--line);padding-bottom:.3rem}
h3{margin-top:1.9rem}h4{margin-top:1.6rem}
p,li{max-width:46rem}
a{color:var(--teal)}
.scroll{overflow-x:auto;margin:1rem 0}
table{border-collapse:collapse;font-size:.95rem}
th,td{border:1px solid var(--line);padding:.35rem .65rem;text-align:left;vertical-align:top}
th{background:var(--wash)}th.right,td.right{text-align:right}
blockquote{margin:1.2rem 0;padding:.6rem 1rem;border-left:4px solid var(--teal);background:var(--note)}
blockquote p{margin:.3rem 0}
code{font-family:ui-monospace,Consolas,monospace;font-size:.9em;background:var(--wash);padding:0 .2em;border-radius:3px}
pre{background:#10242b;color:#e8f1f2;padding:1rem;border-radius:5px;overflow-x:auto;font-size:.88rem;line-height:1.45}
pre code{background:none;padding:0;color:inherit}
img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:4px}
figure.diagram{margin:1.2rem 0;overflow-x:auto}figure.diagram svg{max-width:100%;height:auto}
.equation{display:block;margin:1rem 0;overflow-x:auto;overflow-y:hidden}
@media (max-width:60rem){.page{display:block}nav.contents{position:static;max-height:14rem;margin-bottom:1rem;background:#fff;border:1px solid var(--line);border-radius:6px;padding:.8rem 1rem}main{padding:1.2rem 1rem}}
@media print{body{background:#fff;font-size:11pt}header,nav.contents{display:none}.page{display:block;margin:0;max-width:none;padding:0}main{border:0;padding:0}h2,h3,h4{break-after:avoid}table,img,figure,pre,blockquote{break-inside:avoid}a{color:var(--ink)}pre{background:#f4f4f4;color:#000;white-space:pre-wrap}}
`;

/** Links that work from a folder or GitHub Pages: sibling HTML stays local, other files go to GitHub. */
const localLinks = (html) => html.replace(/href="([^"#:]+\.md)(#[^"]*)?"/g, (_, file, anchor = '') =>
  ['USER_MANUAL.md', 'INTERVIEW_PREPARATION_GUIDE.md'].includes(file)
    ? `href="${file.replace(/\.md$/, '.html')}${anchor}"`
    : `href="${REPO}/main/docs/${file}${anchor}"`);

function htmlDocument(title, body) {
  const contents = [...body.matchAll(/<h([23]) id="([^"]+)">([\s\S]*?)<\/h\1>/g)]
    .map(([, depth, id, text]) => `<a class="l${depth}" href="#${id}">${text.replace(/<a [^>]*>|<\/a>/g, '')}</a>`).join('');
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${title}</title>
<style>${CSS}</style>
</head>
<body>
<header><strong>CellGuard</strong><a href="USER_MANUAL.html">User manual</a><a href="INTERVIEW_PREPARATION_GUIDE.html">Interview guide</a><a href="interview-prep/index.html">Practice questions</a></header>
<div class="page">
<nav class="contents" aria-label="Contents">${contents}</nav>
<main>${localLinks(body)}</main>
</div>
</body>
</html>
`;
}

// ---------- build ----------

const bank = questions();
const part = (n) => resolveRefs(read(`docs/tools/content/guide-${n}.md`));
const guide = [part(1), part(2), bankMarkdown(bank), '', part(3)].join('\n');
write('docs/INTERVIEW_PREPARATION_GUIDE.md', forGitHub(guide));

const sources = [...guide.matchAll(/```mermaid\n([\s\S]*?)```/g)].map((m) => m[1]);
const diagrams = await renderDiagrams(sources);
write('docs/INTERVIEW_PREPARATION_GUIDE.html',
  htmlDocument('CellGuard Interview Preparation Guide', toHtml(guide, { diagrams: [...diagrams] })));
write('docs/USER_MANUAL.html', htmlDocument('CellGuard User Manual', toHtml(read('docs/USER_MANUAL.md'))));

// a diagram is named after the nearest heading above it
const captions = [...guide.matchAll(/```mermaid\n/g)].map((m) =>
  [...guide.slice(0, m.index).matchAll(/^#{2,3} [\d.]*\s*(.+)$/gm)].pop()[1]);
const inline = (text) => toHtml(text, { inline: true });
const site = {
  commit: COMMIT,
  diagrams: diagrams.map((svg, i) => ({ title: captions[i], svg })),
  questions: bank.map((q) => ({
    id: q.id, category: q.category, level: q.level,
    question: inline(q.fields.Q), short: inline(q.fields.S), deep: inline(q.fields.D),
    followup: inline(q.fields.F), followupAnswer: inline(q.fields.A),
    refs: q.refs.map(({ label, url }) => ({ label, url })),
  })),
};
write('docs/interview-prep/data.js', `window.CELLGUARD = ${JSON.stringify(site)};\n`);
console.log(`${bank.length} questions, ${diagrams.length} diagrams, code links at ${COMMIT.slice(0, 7)}`);
