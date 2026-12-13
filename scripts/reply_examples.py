"""Pick one public, fictional illustration after a reply decision. No chat storage."""
import json
import re
from collections import defaultdict

from example_match import (choose_variant, find_example, load_index, validate_index,
                           validate_used_variants)
from knowledge import ROOT, KnowledgeCatalog, citation_headings

DATA = 'system/reply_examples.json'
PAGE = 'docs/reply-examples.md'
FIELDS = ('invitation', 'user_availability_known', 'refusal_scope',
          'repair_needed', 'urgent_practical_need')
KIND = 'synthetic_not_user_chat'


def load_examples(root):
    data = json.loads((root / DATA).read_text(encoding='utf-8'))
    if data.get('kind') != KIND or not isinstance(data.get('examples'), list):
        raise ValueError('Only public fictional teaching examples may be used')
    return data['examples']


def basis_for(row, catalog):
    """A case ID or the same method's turn note must name one exact section."""
    basis, mid = row['basis'], row['method']
    if basis == mid:
        path = 'knowledge/topics/conversation-turns.md'
        refs = [s for s in catalog.methods[mid]['sources'] if s['path'] == path]
    elif re.fullmatch(r'C[0-9]{2}', basis):
        refs = [s for s in catalog.methods[mid]['sources']
                if s['path'].startswith('knowledge/cases/' + basis + '-')]
    else:
        raise ValueError('Unknown example basis')
    if len(refs) != 1:
        raise ValueError('Example needs a unique method-bound source')
    path = refs[0]['path']
    headings = citation_headings(refs[0], catalog.sections(path))
    if len(headings) != 1 or (basis == mid and not headings[0].startswith(mid + '｜')):
        raise ValueError('Example needs exactly one matching source section')
    section = catalog.resolve({'path': path, 'heading': headings[0]})
    return {'id': basis, **{k: section[k] for k in ('path', 'heading', 'line', 'end_line')}}


def pick_example(decision, focus, constraints, catalog, *, used_variants=(), media='unknown'):
    """Offer at most one fictional exercise, without creating new facts."""
    rows, entries = load_examples(catalog.root), load_index(catalog.root)
    validate_used_variants(used_variants, rows)
    row, reason, visibility = find_example(decision, rows, entries, focus, media, used_variants)
    guide = {'kind': KIND, 'match': 'route_only', 'reason': reason,
             'instruction': '只借接话方式，先核前提，再用本轮的事实和口吻重写。情境不符就舍弃。'
                            '不向对方输出例句标签、来源或教学说明。'}
    if decision['acknowledgement_only']:
        guide['instruction'] += '可以不回，若回只简短承接。'
    if 'different' in constraints:
        guide['instruction'] += '保留同一事实，换一个回应角度，别只改语气词。'
    if row is None:
        mid = decision['primary_method']['id']
        topic = '事实纠正' if decision['route_id'] == 'R12' else decision['scenario']
        guide.update(topic=topic, context='没有可直接对照的前情。', move=decision['purpose'],
                     basis=basis_for({'basis': mid, 'method': mid}, catalog))
        guide['instruction'] += '只按已核内容处理，不补示范情节。'
        return guide

    if reason in ('exact_topic', 'paired_cues', 'phrase'):
        guide['match'] = 'topic'
    else:
        guide['instruction'] += '这是同场景的虚构练习，未核实为本轮细节。'
    guide.update(example_id=row['id'], topic=row['topics'][0], context=row['context'],
                 move=row['move'], basis=basis_for(row, catalog))
    if 'source_move' in row:
        guide['source_move'] = row['source_move']
    if row.get('playful') and {'no_teasing', 'plain'} & set(constraints):
        guide['move'] = '只接原话的字面意思，去掉调侃与角色设定。'
    if row['reply'] is None:
        return guide
    key = choose_variant(row, entries[row['id']], constraints, used_variants, visibility,
                         decision['acknowledgement_only'])
    if key:
        guide.update(illustration=row[key], variant_id=row['id'] + '.' + key)
    else:
        guide['instruction'] += '没有符合要求的新例句。只学接法，不重复旧句或换一个故事。'
    return guide


def render_examples(catalog, router):
    """Validate the bank and render one human-readable view from the same data."""
    draft = {r['id']: r for r in router['routes'] if r['action'] == 'draft'}
    groups = defaultdict(list)
    seen = set()
    defaults = set()
    required = {'id', 'route', 'method', 'topics', 'context', 'reply', 'move', 'basis'}
    optional = {'alternate', 'playful', 'when', 'literal', 'source_move'}
    rows = load_examples(catalog.root)
    validate_index(rows, load_index(catalog.root))
    for row in rows:
        if not required <= set(row) <= required | optional:
            raise ValueError('Invalid example fields')
        rid = row['route']
        if rid not in draft or draft[rid]['method_ids'] != [row['method']]:
            raise ValueError('Examples are scoped to one draft route and method')
        when = row.get('when', {})
        if not isinstance(when, dict) or set(when) - set(FIELDS):
            raise ValueError('Invalid example condition')
        for key, value in when.items():
            if (type(value) is not type(router['defaults'][key]) or
                    (key in router['enums'] and value not in router['enums'][key])):
                raise ValueError('Invalid example condition value')
        if not when:
            defaults.add(rid)
        if not isinstance(row['topics'], list) or not row['topics'] or type(row.get('playful', False)) is not bool:
            raise ValueError('Invalid topic or style')
        for topic in row['topics']:
            key = (rid, topic, tuple(sorted(when.items())))
            if key in seen:
                raise ValueError('Duplicate topic in the same example group')
            seen.add(key)
        replies = [] if row['reply'] is None else [row['reply']]
        if 'alternate' in row:
            if not replies or row['alternate'] in replies:
                raise ValueError('Rewriting needs a distinct example')
            replies.append(row['alternate'])
        if row['basis'].startswith('C') != ('source_move' in row):
            raise ValueError('Every case illustration must explain the source exchange')
        if row.get('playful', False) != ('literal' in row):
            raise ValueError('Playful examples need a plain version')
        if 'literal' in row:
            if not replies or row['literal'] == row['reply']:
                raise ValueError('The plain version must remove the joke')
            replies.append(row['literal'])
        for part in [row['context'], row['move'], row.get('source_move', '-'), *row['topics'], *replies]:
            if not isinstance(part, str) or not part.strip() or any(c in part for c in '|\n\r'):
                raise ValueError('Invalid example text')
        limit = 0 if draft[rid].get('acknowledgement_only') else 1
        if any(len(re.findall('[?？]', s)) > limit for s in replies):
            raise ValueError('Example exceeds reply question limit')
        groups[rid].append((row, basis_for(row, catalog)))
    if defaults != set(draft):
        raise ValueError('Each draft route needs a default example')

    out = ['# 看上一句，学一句怎么接', '',
           '每一行都是独立新写的虚构对话。右边的链接用来核接话思路和限制，例句由本库另写。'
           '先对照前情，找一个最像的。把例子里的时间、地点、经历、称呼全拿掉，换成眼前真实的细节。', '',
           '已发等回复、已经收尾、要求停止联系、关键信息待核时，直接按[当前一轮](../system/CURRENT_TURN.md)处理。'
           '本页只供拟稿时参考。用户只要一句时，别把依据和其他版本也发出去。', '',
           '在手机里可以直接搜“你呢”“夸视频”“她调侃你”“改期”。'
           '第一列有示范编号和检索词，见[怎么选例子](example-matching.md)。C 开头的链接是原案例笔记，M 开头的链接是对话判断笔记。', '',
           ' · '.join('[' + draft[rid]['name'] + '](#' + rid.lower() + '-' +
                      draft[rid]['name'] + ')' for rid in groups), '']
    for rid, items in groups.items():
        out += [f'## {rid} ' + draft[rid]['name'], '', draft[rid]['purpose'], '',
                '| 查找 | 前情和这句话 | 一句示范 | 学哪一点 | 依据 |', '| --- | --- | --- | --- | --- |']
        for r, ref in items:
            link = f'[{ref["id"]}](../{ref["path"]}?plain=1#L{ref["line"]}-L{ref["end_line"]})'
            lesson = r['source_move'] if 'source_move' in r else r['move']
            out.append('| ' + ' | '.join((r['id'] + ' · ' + ' / '.join(r['topics']), r['context'],
                       r['reply'] or '（可以收住）', lesson, link)) + ' |')
        out.append('')
    out += ['[回实战工作页](../CHAT_GUIDANCE_PLAYBOOK.md) · [案例索引](../knowledge/cases/README.md)'
            ' · [同一句话的两种前情](conversation-practice.md)', '',
            '维护时同步修改 `system/reply_examples.json` 和 `system/example_match.json`，再运行 `python scripts/reply_examples.py --write`。'
            '本页只显示首例。同稿改写时有些行另有一个不同角度，运行时最多取一句。', '']
    return '\n'.join(out)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    config = json.loads((ROOT / 'system/router.json').read_text(encoding='utf-8'))
    page = render_examples(KnowledgeCatalog(), config)
    if args.write:
        (ROOT / PAGE).write_text(page, encoding='utf-8')
    elif (ROOT / PAGE).read_text(encoding='utf-8') != page:
        parser.exit(1, 'Regenerate the reply examples page\n')
    print(PAGE, len(load_examples(ROOT)))
