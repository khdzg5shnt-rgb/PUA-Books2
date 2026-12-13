"""Run the bundled UI handlers with Node and a small in-memory DOM. No browser or network.

Checks the generated file, events, displayed content and answer transitions.
CSS layout and native browser behavior still require a visual check.
"""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DOM = r"""
const assert = require('node:assert/strict');
const vm = require('node:vm');
const {ids, data, source} = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const book = JSON.parse(data);
function test(narrow) {
  class Element {
    constructor(name) {
      this.name = name;
      this.children = [];
      this.dataset = {};
      this.classList = {
        add: cls => { this.className = (this.className || '') + ' ' + cls; },
        toggle: (cls, active) => { this[cls] = active; },
      };
    }
    setAttribute(name, value) { this[name] = value; }
    removeAttribute(name) { delete this[name]; }
    addEventListener(name, fn) { this['on' + name] = fn; }
    click() { if (!this.disabled) this.onclick(); }
    append(...nodes) {
      for (const node of nodes) {
        if (typeof node === 'string') this.textContent = (this.textContent || '') + node;
        else this.children.push(node);
      }
    }
    replaceChildren(...nodes) { this.children = []; this.append(...nodes); }
    get firstElementChild() { return this.children[0]; }
    getBoundingClientRect() { return {top:0}; }
    focus() { document.activeElement = this; }
    showModal() { this.open = true; }
    close() { this.open = false; }
    querySelectorAll(key) {
      const found = this.children.filter(el => key === '[aria-current]' ? el['aria-current']
        : key.startsWith('.') ? el.className === key.slice(1) : el.name === key);
      return found.concat(this.children.flatMap(el => el.querySelectorAll(key)));
    }
    querySelector(key) { return this.querySelectorAll(key)[0]; }
  }
  const nodes = Object.fromEntries(ids.map(id => [id, new Element(id)]));
  const get = id => nodes[id];
  const document = {getElementById:get, createElement:n=>new Element(n),
    createElementNS:(_,n)=>new Element(n)};
  const window = {matchMedia:()=>({matches:narrow, addEventListener(){}}),scrollTo(){}};
  get('book-data').textContent = data;
  vm.runInNewContext(source, {document, window}, {timeout: 5000});
  assert.equal(get('desk').hidden, false);
  assert.equal(get('unavailable').hidden, true);
  const find = selector => get('reader').querySelector(selector);
  const results = () => get('results').querySelectorAll('button');
  const choose = id => results().find(r => r.dataset.entry === id).click();
  const search = text => {get('q').value = text; get('q').oninput({});};
  const tab = key => get('nav').children.find(c => c.dataset.deck === key).click();
  get('help-open').click();
  assert(get('help').open);
  get('help-close').click();
  if (narrow) get('drawer-open').click();
  assert.equal(results().length, book.examples.length);
  get('filters').children[1].click();
  assert(results().length > 0 && results().length < book.examples.length);
  get('filters').children[0].click();
  search('夸视频');
  assert(results().some(n => n.dataset.entry === 'E008'));
  get('q').onkeydown({key:'Enter'});
  assert(!get('drawer').open);
  search('no-such-entry');
  assert(find('.empty'));
  find('button').click();
  const github = 'https://github.com/khdzg5shnt-rgb/PUA-Books2/blob/main/';
  for (const row of book.examples) {
    choose(row.id);
    assert.equal(find('.context').textContent, row.context);
    assert(find('a').href.startsWith(github));
    const route = book.routes.find(r => r.id === row.route);
    const notes = find('details').querySelectorAll('p').map(n => n.textContent);
    assert(notes.includes(route.observed) && notes.includes(route.uncertain));
    const versions = [row.reply, row.alternate, row.literal].filter(Boolean);
    versions.forEach((text, i) => {
      if (i) find('.variants').children[i].click();
      assert.equal(find('.quote').textContent, text);
    });
  }
  get('paging').children[3].click();
  assert.equal(find('h1').textContent, book.examples[0].topics[0]);
  tab('dialogues');
  for (const row of book.dialogues) {
    choose(row.id);
    row.branches.forEach((b, i) => {
      find('.branch-tabs').children[i].click();
      assert.equal(find('.incoming').textContent, b.incoming);
      assert(find('.feedback').hidden);
      const choices = find('.test').querySelectorAll('.choice');
      const pair = row.branches[0].action === row.branches[1].action;
      const correct = pair ? 'option' + i : b.action;
      choices.find(c => c.dataset.pick !== correct).click();
      assert(!find('.feedback').hidden);
      assert.equal(choices.find(c => c.expected).dataset.pick, correct);
      assert.equal(find('.quote')?.textContent ?? null, b.reply);
      find('.lesson-actions').children[0].click();
      assert(find('.feedback').hidden);
      choices.find(c => c.dataset.pick === correct).click();
      assert(find('.feedback').querySelector('h3').textContent.includes('一致'));
      assert(find('.lesson').querySelector('a').href.startsWith(github));
    });
  }
  tab('methods');
  for (const row of book.methods) {
    choose(row.id);
    assert.equal(find('h1').textContent, row.name);
    assert.equal(find('.steps').children.length, row.steps.length);
    assert(find('details').querySelectorAll('p').some(p => p.textContent === row.practice.exercise));
  }
  choose('M04');
  find('article').querySelectorAll('button').find(b => b.textContent.startsWith('练一练')).click();
  assert.equal(find('.incoming').textContent, book.dialogues[0].branches[1].incoming);
  console.log((narrow ? 'narrow' : 'wide') + ' handlers passed: ' +
    book.examples.length + ' examples, ' + book.dialogues.length * 2 +
    ' branches, ' + book.methods.length + ' methods');
}
test(false);
test(true);
"""


def main():
    html = (ROOT / 'docs/Books2.html').read_text(encoding='utf-8')
    markup, rest = html.split('<script type="application/json" id="book-data">')
    data, rest = rest.split('</script>', 1)
    source = rest.split('<script>', 1)[1].split('</script>', 1)[0]
    ids = re.findall(r'\bid="([^"]+)"', markup) + ['book-data']
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate id')
    if source != (ROOT / 'ui/app.js').read_text(encoding='utf-8'):
        raise ValueError('Rebuild docs/Books2.html first')
    payload = json.dumps(dict(ids=ids, data=data, source=source))
    subprocess.run(['node', '-e', DOM], input=payload, text=True, check=True)


if __name__ == '__main__':
    main()
