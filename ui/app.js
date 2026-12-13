/* The reader operates on fictional exercises and published notes, in memory only. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const book = JSON.parse($('book-data').textContent);
  const routes = new Map(book.routes.map(row => [row.id, row]));
  const methods = new Map(book.methods.map(row => [row.id, row]));
  const narrow = window.matchMedia('(max-width: 820px)');
  const played = new Map();
  const decks = {
    examples: {
      title: '查案例', noun: '案例', icon: 'case', hint: '搜夸视频、你呢、改期…',
      rows: book.examples,
      label: row => row.topics[0],
      snippet: row => row.context,
      keywords: row => [...row.topics, ...(row.cues || []), row.basis, row.move, routes.get(row.route).name],
    },
    dialogues: {
      title: '练一轮', noun: '练习', icon: 'play', hint: '搜邀约、开场、见面…',
      rows: book.dialogues,
      label: row => row.title,
      snippet: row => row.context,
      keywords: row => [...row.tags, ...row.turns.map(turn => turn.text),
                        ...row.branches.map(b => b.incoming)],
    },
    methods: {
      title: '看方法', noun: '方法', icon: 'book', hint: '搜具体欣赏、补发、见面…',
      rows: book.methods,
      label: row => row.name,
      snippet: row => row.summary,
      keywords: row => [...row.steps, ...row.limits, ...row.cases.map(c => c.id),
                        row.practice?.look_for || '', row.practice?.exercise || ''],
    },
  };
  const categories = {
    '开场': ['M25', 'M09', 'M08'],
    '日常': ['M03', 'M04', 'M10', 'M18', 'M26'],
    '玩笑': ['M05', 'M06', 'M07'],
    '倾听': ['M11', 'M12', 'M13'],
    '见面': ['M14', 'M15', 'M16', 'M17', 'M24'],
    '分寸': ['M01', 'M02', 'M19', 'M20', 'M21', 'M22', 'M23'],
  };
  const actions = {draft: '回一句', hold: '先不发', clarify: '先核实', stop: '停止联系'};
  const matches = new Map();
  const normalize = text => String(text).normalize('NFKC').toLowerCase().trim();
  for (const [name, deck] of Object.entries(decks)) {
    deck.current = name === 'examples'
      ? deck.rows.find(row => row.topics.includes('双向接梗')) || deck.rows[0]
      : deck.rows[0];
    deck.filter = '';
    deck.query = '';
    deck.linked = '';
    for (const row of deck.rows) {
      const ids = row.branches ? row.branches.map(b => b.method) : [row.method || row.id];
      const topics = Object.keys(categories).filter(g => ids.some(id => categories[g].includes(id)));
      const search = [row.id, deck.label(row), deck.snippet(row), ...deck.keywords(row), ...ids,
                      ...topics, ...ids.map(id => methods.get(id).name)].map(normalize);
      matches.set(row, {ids, topics, search});
    }
  }

  let mode = 'examples';
  let deck = decks[mode];
  let visible = [];
  const tag = (name, cls, value) => {
    const node = document.createElement(name);
    if (cls) node.className = cls;
    if (value != null) node.textContent = value;
    return node;
  };
  const span = (cls, text) => tag('span', cls, text);
  function icon(name, cls = 'icon') {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('class', cls);
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS(ns, 'use');
    use.setAttribute('href', '#' + name);
    svg.append(use);
    return svg;
  }
  function button(label, fn, cls, picture) {
    const node = tag('button', cls);
    node.type = 'button';
    if (picture) node.append(icon(picture));
    if (label) node.append(label);
    node.addEventListener('click', fn);
    return node;
  }
  function toggle(label, on, fn, cls = 'pill', picture) {
    const node = button(label, fn, cls, picture);
    node.setAttribute('aria-pressed', String(on));
    return node;
  }
  function section(title, cls = '') {
    const node = tag('section', cls);
    node.append(tag('h3', '', title));
    return node;
  }
  function disclosure(title) {
    const node = tag('details');
    const summary = tag('summary');
    summary.append(span('', title), icon('chevron'));
    node.append(summary);
    return node;
  }
  function cite(ref) {
    const link = tag('a', 'source');
    const lines = ref.line ? '?plain=1#L' + ref.line + (ref.end_line ? '-L' + ref.end_line : '') : '';
    link.href = 'https://github.com/khdzg5shnt-rgb/PUA-Books2/blob/main/' +
      ref.path.split('/').map(encodeURIComponent).join('/') + lines;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    const title = ref.heading || ref.path;
    link.append(span('', ref.id && !title.startsWith(ref.id) ? ref.id + ' · ' + title : title), icon('next'));
    link.title = '联网打开 GitHub 笔记（新窗口）';
    return link;
  }
  function related(title, fn) {
    const node = button(title, fn, 'link');
    node.append(icon('arrow'));
    return node;
  }
  const say = text => { $('notice').textContent = text; };
  const position = (i, count) => (i + 1) + ' / ' + count;

  // Scope a search to a shelf. No search term is interpreted as a real chat fact.
  function filterRows() {
    const words = normalize(deck.query).split(/\s+/).filter(Boolean);
    visible = deck.rows.filter(row => {
      const {ids, topics, search} = matches.get(row);
      return (!deck.filter || topics.includes(deck.filter)) &&
        (!deck.linked || ids.includes(deck.linked)) &&
        words.every(word => search.some(value => value.includes(word)));
    });
    if (words.length) {
      const score = row => words.filter(word => matches.get(row).search.includes(word)).length;
      visible.sort((a, b) => score(b) - score(a));
    }
    if (!visible.includes(deck.current)) deck.current = visible[0];
    $('count').textContent = visible.length + ' 条';
    $('search-hint').textContent = [deck.filter, deck.query, methods.get(deck.linked)?.name]
      .filter(Boolean).join(' · ') || deck.hint;
    $('selection').hidden = !deck.linked;
    if (deck.linked) {
      const reset = button(methods.get(deck.linked).name, () => {
        deck.linked = '';
        refreshFinder(true);
        $('q').focus();
      }, 'pill');
      reset.append(icon('close'));
      reset.setAttribute('aria-label', '取消方法筛选');
      $('selection').replaceChildren(reset);
    }
    $('results').replaceChildren();
    if (!visible.length) {
      const empty = tag('div', 'empty');
      empty.append(tag('p', '', '没有找到相近的内容。'), button('清空筛选', resetFilters, 'link', 'reset'));
      $('results').append(empty);
      return;
    }
    const list = tag('ul');
    for (const row of visible) {
      const li = tag('li');
      const node = button('', () => select(row, true), 'result');
      node.dataset.entry = row.id;
      node.append(span('index', row.id), span('label', deck.label(row)),
                  span('snippet', deck.snippet(row)), icon('chevron'));
      li.append(node);
      list.append(li);
    }
    $('results').append(list);
    $('results').scrollTop = 0;
  }
  function refreshFinder(rebuild = false) {
    if ($('q').value !== deck.query) $('q').value = deck.query;
    $('q').placeholder = deck.hint;
    $('finder-title').textContent = deck.noun + '目录';
    if (rebuild) {
      const options = ['', ...Object.keys(categories).filter(g =>
        deck.rows.some(row => matches.get(row).topics.includes(g)))];
      $('filters').replaceChildren(...options.map(group => toggle(group || '全部', group === deck.filter, () => {
        deck.filter = group;
        [...$('filters').children].forEach((el, i) => el.setAttribute('aria-pressed', String(options[i] === group)));
        refreshFinder();
      })));
    }
    filterRows();
    renderReader();
    say('找到 ' + visible.length + ' 条' + deck.noun);
  }
  function resetFilters() {
    deck.query = deck.filter = deck.linked = '';
    refreshFinder(true);
    $(narrow.matches && !$('drawer').open ? 'drawer-open' : 'q').focus();
  }
  function markSelected(align = false) {
    const list = $('results');
    list.querySelector('[aria-current]')?.removeAttribute('aria-current');
    if (!deck.current) return;
    const item = [...list.querySelectorAll('button')].find(el => el.dataset.entry === deck.current.id);
    if (!item) return;
    item.setAttribute('aria-current', 'true');
    if (align) {
      const offset = item.getBoundingClientRect().top - list.getBoundingClientRect().top;
      if (offset < 0 || offset + item.offsetHeight > list.clientHeight)
        list.scrollTop += offset - (list.clientHeight - item.offsetHeight) / 2;
    }
  }
  function select(row, focusReader = false) {
    deck.current = row;
    if ($('drawer').open) $('drawer').close();
    renderReader();
    if (focusReader) $('reader').focus({preventScroll: true});
    window.scrollTo(0, 0);
    say(deck.label(row));
  }
  function go(name, linked = '', rowId = '') {
    mode = name;
    deck = decks[name];
    if (linked || rowId) {
      deck.query = deck.filter = '';
      deck.linked = linked;
      deck.current = deck.rows.find(row => row.id === rowId);
      if (linked && name === 'dialogues') {
        // A method can occur only in the second continuation of a dialogue.
        for (const row of deck.rows) {
          const index = row.branches.findIndex(b => b.method === linked);
          if (index >= 0) played.set(row.id, {index, answers: played.get(row.id)?.answers || []});
        }
      }
    }
    for (const tab of $('nav').children) tab.setAttribute('aria-pressed', String(tab.dataset.deck === mode));
    refreshFinder(true);
    if (linked || rowId) $('reader').focus({preventScroll: true});
    window.scrollTo(0, 0);
  }
  function paging() {
    const idx = visible.indexOf(deck.current);
    const step = (offset, label) => {
      const b = button('', () => select(visible[(idx + offset + visible.length) % visible.length]), 'circle', 'chevron');
      b.setAttribute('aria-label', label);
      b.title = label;
      b.disabled = visible.length < 2;
      return b;
    };
    const prev = step(-1, '上一条');
    prev.classList.add('back');
    const next = step(1, '下一条');
    const shuffle = button('随机一条', () => {
      const shift = 1 + Math.floor(Math.random() * (visible.length - 1));
      select(visible[(idx + shift) % visible.length]);
    }, 'quiet', 'shuffle');
    shuffle.disabled = visible.length < 2;
    // Keep pager keyboard focus when a new article replaces the previous one.
    const focused = [...$('paging').children].indexOf(document.activeElement);
    $('paging').replaceChildren(span('numbers', deck.noun + '  ' + position(idx, visible.length)),
                                shuffle, prev, next);
    if (focused > -1) $('paging').children[focused]?.focus({preventScroll: true});
  }
  function heading(row) {
    const head = tag('div', 'feature ' + mode);
    const text = tag('div');
    const label = mode === 'examples' ? '虚构示范' : mode === 'dialogues' ? '分支练习' : '方法笔记';
    text.append(span('eyebrow', label + '  /  ' + row.id), tag('h1', '', deck.label(row)));
    head.append(text, icon('art', 'art'));
    return head;
  }
  function sourcePanel(entry, text) {
    const ref = entry.basis_ref;
    const route = routes.get(entry.route);
    const info = disclosure('这是什么意思？看依据和原笔记');
    if (route.observed) info.append(tag('h3', '', '看得出来的'), tag('p', '', route.observed));
    if (route.uncertain) info.append(tag('h3', '', '还不能确定的'), tag('p', '', route.uncertain));
    info.append(tag('h3', '', '原笔记与适用范围'));
    if (text) info.append(tag('p', '', text));
    info.append(cite(ref));
    return info;
  }
  function methodLink(id) {
    return related('看方法 · ' + methods.get(id).name, () => go('methods', '', id));
  }
  function relatedLink(name, id) {
    const count = decks[name].rows.filter(row => matches.get(row).ids.includes(id)).length;
    if (!count) return null;
    const label = name === 'dialogues' ? '练一练' : '看相关案例';
    return related(label + ' · ' + count + (name === 'dialogues' ? ' 组' : ' 条'), () => go(name, id));
  }
  function example(row, body) {
    const before = section('前一句聊了什么');
    before.append(tag('p', 'context', row.context));
    const response = section(row.reply ? '试着接一句' : '这一轮怎么做', 'sample');
    const quote = tag('p', 'quote');
    const reason = section('这里接住了什么');
    const move = tag('p', '', row.move);
    reason.append(move);
    quote.setAttribute('aria-live', 'polite');
    const versions = [['示范', row.reply || '这轮可以收住。'], ['换一个', row.alternate],
                      ['平实一点', row.literal]].filter(entry => entry[1]);
    quote.textContent = versions[0][1];
    response.append(quote);
    if (versions.length > 1) {
      const buttons = tag('div', 'variants');
      buttons.setAttribute('role', 'group');
      buttons.setAttribute('aria-label', '切换表达');
      versions.forEach(([name, value], i) => {
        buttons.append(toggle(name, !i, () => {
          [...buttons.children].forEach((el, n) => el.setAttribute('aria-pressed', String(n === i)));
          quote.textContent = value;
          move.textContent = value === row.literal ? '去掉玩笑或角色设定，只接眼前这件事。' : row.move;
        }));
      });
      response.append(buttons);
    }
    const links = tag('div', 'connections');
    links.append(methodLink(row.method));
    const practice = relatedLink('dialogues', row.method);
    if (practice) links.append(practice);
    body.append(before, response, reason, sourcePanel(row, row.source_move || routes.get(row.route).purpose), links);
  }

  // Both continuations may call for a reply. In that case compare the two
  // published methods, or their two reasons when the method is identical.
  function questionFor(row, i) {
    const [first, second] = row.branches;
    if (first.action !== second.action) {
      return {title: '接下来怎么做？', options: actions, target: row.branches[i].action};
    }
    const same = first.method === second.method;
    const options = row.branches.map((b, n) => ['option' + n, same ? b.reason : methods.get(b.method).name]);
    options.sort((a, b) => a[1].localeCompare(b[1], 'zh-CN'));
    return {title: same ? '哪条理由更符合这句话？' : '哪种接法更贴近这句话？',
            options: Object.fromEntries(options), target: 'option' + i,
            detailed: true, method: !same};
  }

  // The answer is authored in the exercise, never inferred from the user's choice.
  function dialogue(row, body) {
    const prev = section('前情');
    prev.append(tag('p', '', row.context));
    const chat = tag('ol', 'chat');
    for (const turn of row.turns) {
      const li = tag('li', turn.speaker);
      li.append(span('', turn.speaker === 'user' ? '你' : '对方'), tag('p', '', turn.text));
      chat.append(li);
    }
    prev.append(chat);
    const tabs = tag('div', 'branch-tabs');
    const prompt = tag('section', 'test');
    const feedback = tag('div', 'feedback');
    const footing = tag('div', 'lesson');
    body.append(prev, tabs, prompt, feedback, footing);
    if (!played.has(row.id)) played.set(row.id, {index: 0, answers: []});
    const game = played.get(row.id);
    function branch(i) {
      game.index = i;
      const b = row.branches[i];
      const question = questionFor(row, i);
      const choices = tag('div', question.detailed ? 'choices detailed' : 'choices');
      const ask = tag('h3', '', question.title);
      const reveal = button('直接看解析', () => answer('skip'), 'quiet');
      prompt.replaceChildren(tag('p', 'incoming', b.incoming), ask, choices, reveal);
      const setTabs = () => [...tabs.children].forEach((el, n) => {
        el.setAttribute('aria-pressed', String(n === i));
        el.textContent = '走向' + (n === 0 ? '一' : '二') + (game.answers[n] ? ' · 已看' : '');
      });
      function answer(key, manual = true) {
        game.answers[i] = key;
        setTabs();
        reveal.hidden = Boolean(key);
        feedback.hidden = footing.hidden = !key;
        feedback.replaceChildren();
        footing.replaceChildren();
        const matchesKey = key === question.target;
        for (const choice of choices.children) {
          choice.setAttribute('aria-pressed', String(choice.dataset.pick === key));
          choice.classList.toggle('expected', Boolean(key) && choice.dataset.pick === question.target);
        }
        if (!key) return;
        const title = (matchesKey ? '和示范一致 · ' : key === 'skip' ? '示范 · ' : '这轮建议 · ') + actions[b.action];
        const takeaway = tag('h3', '', title);
        takeaway.tabIndex = -1;
        feedback.append(takeaway);
        if (b.action === 'draft' && b.reply) feedback.append(tag('p', 'quote', b.reply));
        if (question.method) feedback.append(tag('p', 'answer-method', methods.get(b.method).name));
        feedback.append(tag('p', '', b.reason));
        const again = button('再练一次', () => {
          answer(null);
          choices.firstElementChild.focus();
        }, 'quiet', 'reset');
        const swap = related('换个走向', () => {
          branch(1 - i);
          tabs.children[1 - i].focus();
        });
        const controls = tag('div', 'lesson-actions');
        controls.append(again, swap);
        footing.append(controls, sourcePanel(b, b.lesson), methodLink(b.method));
        if (manual) takeaway.focus();
      }
      for (const [key, label] of Object.entries(question.options)) {
        const choice = toggle(label, false, () => answer(key), 'choice');
        choice.dataset.pick = key;
        choices.append(choice);
      }
      answer(game.answers[i], false);
    }
    row.branches.forEach((_, i) => tabs.append(toggle('', false, () => branch(i), 'branch')));
    branch(game.index);
  }
  function method(row, body) {
    const summary = section('什么时候用');
    summary.append(tag('p', 'context', row.summary));
    body.append(summary);
    for (const [name, cls, items] of [['怎么做', 'steps', row.steps], ['什么时候收住', 'limits', row.limits]]) {
      if (!items.length) continue;
      const block = section(name);
      const list = tag(cls === 'steps' ? 'ol' : 'ul', cls);
      for (const item of items) list.append(tag('li', '', item));
      block.append(list);
      body.append(block);
    }
    const p = row.practice;
    if (p) {
      const exercise = disclosure('自己练一次');
      for (const [key, label] of [['look_for', '先找'], ['do', '试着做'], ['avoid', '留意'],
                                ['exercise', '练习'], ['criterion', '自查'], ['transfer', '换个场景']]) {
        if (!p[key]) continue;
        exercise.append(tag('h3', '', label), tag('p', '', p[key]));
      }
      if (p.source) exercise.append(cite(p.source));
      body.append(exercise);
    }
    const notes = disclosure('资料与出处');
    notes.append(cite(row.source));
    if (row.source.excerpt) notes.append(tag('p', 'excerpt', row.source.excerpt.replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')));
    if (row.cases.length) {
      notes.append(tag('h3', '', '相关案例'));
      for (const ref of row.cases) notes.append(cite(ref));
    }
    body.append(notes);
    for (const name of ['examples', 'dialogues']) {
      const link = relatedLink(name, row.id);
      if (link) body.append(link);
    }
  }
  function renderReader() {
    if (!deck.current) {
      $('paging').replaceChildren();
      const empty = tag('div', 'empty');
      empty.append(tag('p', '', '没有找到相近的内容。'), button('清空筛选', resetFilters, 'link', 'reset'));
      $('reader').replaceChildren(empty);
      return;
    }
    paging();
    markSelected(true);
    const node = tag('article');
    const body = tag('div', 'body');
    node.append(heading(deck.current), body);
    ({examples: example, dialogues: dialogue, methods: method})[mode](deck.current, body);
    $('reader').replaceChildren(node);
  }

  function layout() {
    if (narrow.matches) {
      $('drawer').append($('finder'));
    } else {
      if ($('drawer').open) $('drawer').close();
      $('drawer-dock').append($('finder'));
    }
    markSelected(true);
  }
  for (const [name, entry] of Object.entries(decks)) {
    const node = toggle(entry.title, name === mode, () => go(name), 'tab', entry.icon);
    node.dataset.deck = name;
    $('nav').append(node);
  }
  $('version').textContent = book.version.split('.').slice(0, 2).join('.');
  $('help-open').onclick = () => $('help').showModal();
  $('help-close').onclick = () => $('help').close();
  $('drawer-open').onclick = () => {
    $('drawer').showModal();
    $('q').focus();
    markSelected(true);
  };
  $('drawer-close').onclick = () => $('drawer').close();
  $('q').oninput = event => {
    if (!event.isComposing) {
      deck.query = $('q').value;
      refreshFinder();
    }
  };
  $('q').oncompositionend = () => {
    deck.query = $('q').value;
    refreshFinder();
  };
  $('q').onkeydown = event => {
    if (event.isComposing) return;
    if (event.key === 'Enter' && visible.length) select(visible[0], true);
    if (event.key === 'ArrowDown') $('results').querySelector('button')?.focus();
  };
  $('results').onkeydown = event => {
    if (!['ArrowDown', 'ArrowUp'].includes(event.key)) return;
    const items = [...$('results').querySelectorAll('button')];
    const i = items.indexOf(document.activeElement);
    if (i < 0) return;
    event.preventDefault();
    (items[i + (event.key === 'ArrowDown' ? 1 : -1)] || (event.key === 'ArrowUp' ? $('q') : items[i])).focus();
  };
  for (const popup of [$('drawer'), $('help')]) {
    popup.addEventListener('click', event => {
      const r = popup.getBoundingClientRect();
      if (event.target === popup && (event.clientX < r.left || event.clientX > r.right ||
          event.clientY < r.top || event.clientY > r.bottom)) popup.close();
    });
  }
  narrow.addEventListener('change', layout);
  $('desk').hidden = false;
  layout();
  go(mode);
  $('unavailable').hidden = true;
})();
