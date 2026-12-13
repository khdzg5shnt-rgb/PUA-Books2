#!/usr/bin/env python3
"""Build a deterministic, portable reader and the matching GitHub practice book."""
import argparse
import json
import re
from urllib.parse import quote
from knowledge import ROOT, KnowledgeCatalog, operation_catalog
from reply_examples import basis_for, load_examples, KIND
from route import select_route

VERSION = '2.0.0'
OFFLINE = 'docs/Books2.html'
BOOK = 'docs/practice.md'
ROUTE_PAGE = 'system/SCENARIO_ROUTER.md'


def read_config(root, name):
    return json.loads((root / 'system' / (name + '.json')).read_text(encoding='utf-8'))


def load_practice(catalog):
    data = read_config(catalog.root, 'method_practice')
    cards = data['methods']
    if data['schema_version'] != 2 or set(cards) != set(catalog.methods):
        raise ValueError('Each method needs a practice card')
    for mid, card in cards.items():
        if any(not isinstance(card[key], str) or not card[key].strip()
               for key in ('look_for','do','avoid','exercise','criterion','transfer')):
            raise ValueError('Incomplete practice card ' + mid)
        ref = card['source']
        if not any(s['path'] == ref['path'] and ref['heading'] in catalog.headings(s)
                   for s in catalog.methods[mid]['sources']):
            raise ValueError('Practice source must belong to its method ' + mid)
        section = catalog.resolve(ref)
        ref.update(line=section['line'], end_line=section['end_line'])
    return cards


def dialogues_for(catalog, routes):
    bank = read_config(catalog.root, 'dialogues')
    if bank['schema_version'] != 2 or bank['kind'] != KIND:
        raise ValueError('Expected fictional training examples only')
    rows = bank['dialogues']
    covered = set()
    ids = set()
    for row in rows:
        if (not re.fullmatch('D[0-9]{2}', row['id']) or row['id'] in ids
                or len(row['branches']) != 2 or not row['turns']):
            raise ValueError('Invalid training dialogue')
        ids.add(row['id'])
        for branch in row['branches']:
            decision = select_route(branch['facts'], catalog.root, catalog=catalog)
            if ((decision['route_id'], decision['primary_method']['id'], decision['action'])
                    != (branch['route'], branch['method'], branch['action'])):
                raise ValueError('Outdated decision in ' + row['id'])
            if (branch['action'] != 'draft' and branch['reply'] is not None):
                raise ValueError('Never draft for a non-draft branch ' + row['id'])
            branch['basis_ref'] = basis_for(branch, catalog)
            covered.add(branch['route'])
    if covered != {route['id'] for route in routes}:
        raise ValueError('Dialogue coverage differs from live routes')
    return rows


def reader_data(root=ROOT, catalog=None):
    catalog = operation_catalog(root, catalog)
    router = read_config(root, 'router')
    if router['version'] != VERSION or read_config(root,'methods')['version'] != VERSION:
        raise ValueError('Reader, router and methods must have the same release version')
    routes = router['routes']
    exercises = load_practice(catalog)
    dialogues = dialogues_for(catalog, routes)
    examples = load_examples(root)
    entries = read_config(root,'example_match')['entries']
    for row in examples:
        row['cues'] = entries[row['id']]['cues']
        row['basis_ref'] = basis_for(row, catalog)
    methods = []
    for mid, card in catalog.methods.items():
        source = catalog.preferred(mid)
        excerpt = re.sub(r'^#+[^\n]*\n?', '', source['excerpt']).strip()
        source['excerpt'] = excerpt[:560] + ('…' if len(excerpt)>560 else '')
        cases = []
        for ref in card['sources']:
            match = re.match(r'^knowledge/cases/(C\d\d)-', ref['path'])
            if match:
                cases.append(basis_for({'basis':match[1],'method':mid}, catalog))
        methods.append(dict(id=mid, name=card['name'], summary=card['use_when'],
                            steps=re.split(r'(?<=。)\s+',card['operation']),
                            limits=re.split(r'(?<=。)\s+',card['avoid']),
                            source=source, cases=cases, practice=exercises[mid]))
    return dict(version=VERSION, examples=examples, dialogues=dialogues,
                routes=routes, methods=methods)


def render_html(root, data):
    def read(name):
        return (root/'ui'/name).read_text(encoding='utf-8')
    page = read('index.html')
    encoded = json.dumps(data, ensure_ascii=False, separators=(',',':'))
    encoded = encoded.replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
    tokens = {'/*BOOKS2_CSS*/': read('style.css'), '/*BOOKS2_JS*/': read('app.js'),
              '__BOOKS2_DATA__': encoded}
    if any(page.count(key) != 1 for key in tokens):
        raise ValueError('Each template slot must occur exactly once')
    return re.sub('|'.join(map(re.escape, tokens)), lambda hit: tokens[hit[0]], page)


def reference(ref):
    return f"[{ref['heading']}](../{quote(ref['path'])}?plain=1#L{ref['line']}-L{ref['end_line']})"


def render_practice(data, catalog):
    rows = data['dialogues']
    routes = {r['id']:r['name'] for r in data['routes']}
    labels = {'draft':'可以回','stop':'停止联系','hold':'不用补发','clarify':'先核对'}
    lines = ['# 选一句，看看下一轮怎么变','',
             f"同一段前情，换一个结尾，你还会回同一句吗？共 {len(rows)} 组虚构练习。先看两种来信，自己想一句，再展开对照。每个分支单独发生，不能接着上一支发。",'',
             '[查短示范](reply-examples.md) · [回到首页](../README.md) · [按方法练习](#按方法练习)','']
    for row in rows:
        lines.append(f"- [{row['id']}　{row['title']}](#{row['id'].lower()})")
    for row in rows:
        lines.extend(['',f"## {row['id']}",'',f"**{row['title']}**　{row['context']}",''])
        for speech in row['turns']:
            label = '我' if speech['speaker']=='user' else '对方'
            lines.extend([f"> {label}　{speech['text']}",'>'])
        lines.append('')
        for num, b in enumerate(row['branches']):
            lines.extend([f"**{'甲乙'[num]}　{b['incoming']}**",'','<details>',
                          '<summary>展开看这次怎么处理</summary>','',
                          f"**{labels[b['action']]}**　{b['reply'] or ''}",'',
                          b['reason'],'',b['lesson'],'',
                          f"{routes[b['route']]} · [{b['method']}](#{b['method'].lower()}) · "
                          + reference(b['basis_ref']),'','</details>',''])
    lines.extend(['## 按方法练习','','每次只做一题。读完标准，再回原段落核对这条做法适用到哪里。',''])
    for m in data['methods']:
        c = m['practice']
        lines.extend([f"### {m['id']}",'',f"**{m['name']}**　{c['look_for']}",'',
                      f"- 怎么做　{c['do']}",f"- 容易出错　{c['avoid']}",'',
                      f"**试一试**　{c['exercise']}",'',
                      f"**检查**　{c['criterion']}",'',c['transfer'],'',
                      reference(catalog.resolve(c['source'])),''])
    return '\n'.join(lines).replace('　\n','\n')


def render_routes(data):
    names = {m['id']:m['name'] for m in data['methods']}
    lines = ['# 现在发生了什么','',
             '按表格顺序找第一条符合事实的情形。点练习编号，比较同样的前情下换一句来信会怎样。规则编号只用来定位。','',
             '[看本轮流程](RUNBOOK.md) · [看截图怎么核](SCREENSHOT_PROTOCOL.md) · [查输入字段](INPUT_FACTS.md) · [原始条件](router.json)','',
             '| 顺序 | 规则 | 情形 | 用哪张卡 | 怎么处理 | 对照练习 |',
             '| --- | --- | --- | --- | --- | --- |']
    for number, route in enumerate(data['routes'],1):
        rid = route['id']
        mid = route['method_ids'][0]
        slug = re.sub(r'[^\w -]','',names[mid]).lower().replace(' ','-')
        links = ' '.join(f"[{d['id']}](../docs/practice.md#{d['id'].lower()})"
                         for d in data['dialogues'] if any(b['route']==rid for b in d['branches']))
        lines.append(f"| {number} | {rid} | {route['name']} | [{mid}](METHOD_CARDS.md#{mid.lower()}-{slug}) | {route['purpose']} | {links} |")
    lines.extend(['','## 两件事同时出现时','',
                  '先看是否明确要求停止联系。确认是自己发了最后一句且没有独立必要事务，可以等。已核实的首次开场没有末句可读。解释原话、实际求助、必要通知仍要看清内容。','',
                  '明确求助优先于单纯道歉或纠错。有错用更正后的事实，保留该承担的具体责任。对方没有请你想办法时，别把普通诉苦写成解决方案。','',
                  '旧邀约、完整短答和早先几轮的投入情况都不能代替眼前的新问题。明确限制的范围继续有效。几个问题都要答，也只交付一条。','',
                  '## 每种情况能判断到哪儿','',
                  '这张表只供核对含义。先选情形，再看这一行，不能按下方文字反推对方心理。','',
                  '| 规则 | 已经核实的内容 | 还要注意什么 |','| --- | --- | --- |'])
    for route in data['routes']:
        lines.append(f"| {route['id']} | {route['observed']} | {route['uncertain']} |")
    return '\n'.join(lines)+'\n'


def artifacts(root=ROOT, catalog=None):
    catalog = operation_catalog(root, catalog)
    data = reader_data(root, catalog)
    return {OFFLINE:render_html(root, data), BOOK:render_practice(data, catalog),
            ROUTE_PAGE:render_routes(data)}


def sync(root=ROOT, write=False, catalog=None):
    stale = []
    for path, body in artifacts(root, catalog).items():
        dest = root/path
        if write:
            dest.write_bytes(body.encode('utf-8'))
        elif not dest.is_file() or dest.read_bytes()!=body.encode('utf-8'):
            stale.append(path)
    return stale


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--write',action='store_true')
    mode.add_argument('--check',action='store_true')
    missing = sync(write=parser.parse_args().write)
    if missing:
        raise SystemExit('Regenerate: ' + ', '.join(missing))
    print('Books2 ' + VERSION + ' · ' + OFFLINE + ' · ' + BOOK)
