// Practice site. Plain JavaScript so it opens from a folder. Progress stays in this browser.
(() => {
  const { questions, diagrams } = window.CELLGUARD;
  const KEY = 'cellguard-study';
  const $ = (selector) => document.querySelector(selector);
  const el = (tag, attributes = {}, ...children) => {
    const node = document.createElement(tag);
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
    node.append(...children);
    return node;
  };
  // the dataset is generated from files in this repository, so its HTML is trusted
  const html = (tag, attributes, content) => {
    const node = el(tag, attributes);
    node.innerHTML = content;
    return node;
  };

  function load() {
    let saved = null;
    try {
      saved = JSON.parse(localStorage.getItem(KEY));
    } catch {
      // unreadable or blocked storage: start fresh
    }
    const ids = (list) => new Set(Array.isArray(list) ? list : []);
    return { bookmarks: ids(saved?.bookmarks), understood: ids(saved?.understood) };
  }
  const state = load();
  function save() {
    try {
      localStorage.setItem(KEY, JSON.stringify({ bookmarks: [...state.bookmarks], understood: [...state.understood] }));
    } catch {
      // the page still works without saving
    }
  }

  const depth = () => $('input[name=depth]:checked').value;
  const practising = () => $('#practice').checked;

  function card(q) {
    const answerId = `answer-${q.id}`;
    const title = html('button', { type: 'button', class: 'question-title', 'aria-expanded': 'false', 'aria-controls': answerId }, q.question);
    const answer = el('div', { class: 'answer', id: answerId });
    answer.hidden = true;

    const toggle = (label, set) => {
      const button = el('button', { type: 'button', 'aria-pressed': String(set.has(q.id)) }, label);
      button.addEventListener('click', () => {
        if (!set.delete(q.id)) set.add(q.id);
        button.setAttribute('aria-pressed', String(set.has(q.id)));
        save();
        article.classList.toggle('understood', state.understood.has(q.id));
        article.classList.toggle('bookmarked', state.bookmarks.has(q.id));
        progress();
      });
      return button;
    };
    const bookmark = toggle('Bookmark', state.bookmarks);
    const understood = toggle('Understood', state.understood);

    const reveal = el('button', { type: 'button', class: 'reveal' }, 'Reveal answer');
    const body = el('div', { class: 'body' },
      el('h3', {}, 'Say this (20 to 30 seconds)'), html('p', { class: 'short' }, q.short),
      el('div', { class: 'full' },
        el('h3', {}, 'Why'), html('p', {}, q.deep),
        el('h3', {}, 'Likely follow-up'), html('p', { class: 'followup' }, q.followup),
        el('h3', {}, 'Follow-up answer'), html('p', {}, q.followupAnswer),
        el('p', { class: 'refs' }, 'In the code: ',
          ...q.refs.flatMap((r, i) => [i ? ', ' : '', el('a', { href: r.url, target: '_blank', rel: 'noopener' }, r.label)]))));
    reveal.addEventListener('click', () => {
      reveal.hidden = true;
      body.hidden = false;
      body.querySelector('h3').setAttribute('tabindex', '-1');
      body.querySelector('h3').focus();
    });
    answer.append(reveal, body, el('div', { class: 'marks' }, bookmark, understood));

    title.addEventListener('click', () => open(article, answer.hidden));
    const article = el('article', { class: 'question' },
      el('h2', {}, title),
      el('p', { class: 'meta' }, `${q.category}, ${q.level}`),
      answer);
    article.classList.toggle('understood', state.understood.has(q.id));
    article.classList.toggle('bookmarked', state.bookmarks.has(q.id));
    const plain = el('div');
    plain.innerHTML = [q.question, q.short, q.deep, q.followup, q.followupAnswer, q.category].join(' ');
    article.search = `${plain.textContent} ${q.refs.map((r) => r.label).join(' ')}`.toLowerCase();
    article.q = q;
    return article;
  }

  function open(article, show) {
    const answer = article.querySelector('.answer');
    answer.hidden = !show;
    article.querySelector('.question-title').setAttribute('aria-expanded', String(show));
    if (show) {
      answer.querySelector('.reveal').hidden = !practising();
      answer.querySelector('.body').hidden = practising();
    }
  }

  const cards = questions.map(card);
  $('#list').append(...cards);
  const shown = () => cards.filter((c) => !c.hidden);

  function progress() {
    const done = questions.filter((q) => state.understood.has(q.id)).length;
    $('[data-testid=progress]').textContent = `${done} of ${questions.length} understood`;
    $('#bar').max = questions.length;
    $('#bar').value = done;
  }

  function filter() {
    const words = $('#search').value.toLowerCase().split(/\s+/).filter(Boolean);
    const category = $('#category').value;
    const level = $('#level').value;
    const show = $('#show').value;
    for (const c of cards) {
      c.hidden = !(words.every((w) => c.search.includes(w))
        && (!category || c.q.category === category)
        && (!level || c.q.level === level)
        && (show !== 'bookmarked' || state.bookmarks.has(c.q.id))
        && (show !== 'todo' || !state.understood.has(c.q.id)));
    }
    $('[data-testid=count]').textContent = `${shown().length} of ${cards.length} questions`;
    $('#none').hidden = shown().length > 0;
  }

  for (const category of new Set(questions.map((q) => q.category)))
    $('#category').append(el('option', { value: category }, category));
  for (const id of ['#category', '#level', '#show']) $(id).addEventListener('change', filter);
  $('#search').addEventListener('input', filter);
  const showDepth = () => document.body.classList.toggle('short-only', depth() === 'short');
  for (const radio of document.querySelectorAll('input[name=depth]')) radio.addEventListener('change', showDepth);
  $('#practice').addEventListener('change', () => cards.forEach((c) => open(c, false)));

  let last = null;
  function random() {
    const choices = shown().filter((c) => c !== last);
    const list = choices.length ? choices : shown();
    if (!list.length) return;
    cards.forEach((c) => open(c, false));
    last = list[Math.floor(Math.random() * list.length)];
    open(last, true);
    last.querySelector('.question-title').focus();
    last.scrollIntoView({ block: 'start' });
  }
  $('#random').addEventListener('click', random);

  $('#reset').addEventListener('click', () => {
    if (!window.confirm('Forget all bookmarks and understood marks?')) return;
    state.bookmarks.clear();
    state.understood.clear();
    save();
    for (const c of cards) {
      c.classList.remove('bookmarked', 'understood');
      for (const b of c.querySelectorAll('.marks button')) b.setAttribute('aria-pressed', 'false');
    }
    progress();
    filter();
  });

  function step(direction) {
    const list = shown();
    if (!list.length) return;
    const at = list.indexOf(document.activeElement.closest('article'));
    const next = at < 0 ? 0 : Math.min(list.length - 1, Math.max(0, at + direction));
    list[next].querySelector('.question-title').focus();
  }

  document.addEventListener('keydown', (event) => {
    const typing = event.target.matches('input:not([type=checkbox]):not([type=radio]), select, textarea');
    if (typing || event.ctrlKey || event.metaKey || event.altKey || $('#questions').hidden) return;
    const current = document.activeElement.closest('article');
    const mark = (label) => [...(current?.querySelectorAll('.marks button') ?? [])].find((b) => b.textContent === label)?.click();
    const action = {
      '/': () => $('#search').focus(),
      j: () => step(1),
      k: () => step(-1),
      r: random,
      b: () => mark('Bookmark'),
      u: () => mark('Understood'),
    }[event.key];
    if (action) {
      event.preventDefault();
      action();
    }
  });

  for (const d of diagrams)
    $('#diagrams').append(el('figure', {}, el('figcaption', {}, d.title), html('div', { class: 'drawing' }, d.svg)));
  for (const button of document.querySelectorAll('nav button[data-view]')) {
    button.addEventListener('click', () => {
      for (const view of ['questions', 'diagrams']) $(`#${view}`).hidden = view !== button.dataset.view;
      for (const other of document.querySelectorAll('nav button[data-view]')) other.removeAttribute('aria-current');
      button.setAttribute('aria-current', 'page');
    });
  }

  progress();
  filter();
})();
