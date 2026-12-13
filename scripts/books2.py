#!/usr/bin/env python3
"""Books2 — one local entry for decisions, guided practice and source lookups."""
import argparse
import json
import sys
import subprocess
from build_workbench import ROOT, VERSION, read_config
from delivery import outcome, STATUS
from knowledge import KnowledgeCatalog
from runtime_io import read_request
from search_knowledge import search


def practice(code, branch, reveal):
    bank = read_config(ROOT,'dialogues')['dialogues']
    if not code:
        return '\n'.join(d['id']+'　'+d['title'] for d in bank)
    item = next((d for d in bank if d['id']==code.upper()),None)
    if not item:
        raise ValueError('No such exercise')
    lines = [item['title'],item['context']]
    for row in item['turns']:
        lines.append(('我' if row['speaker']=='user' else '对方')+'　'+row['text'])
    b = item['branches'][branch-1]
    lines.append('现在　'+b['incoming'])
    if reveal:
        lines.extend([STATUS[b['action']]+'　'+(b['reply'] or ''),b['reason'],
                      b['basis']+'　'+b['lesson']])
    else:
        lines.append('换你来。想好再加 --reveal 看这次的处理。')
    return '\n'.join(lines)


def run(args):
    brief, result = outcome(read_request(args.request),root=ROOT,
                            task=args.task,case_key=args.case_key)
    if args.json:
        print(json.dumps(dict(output=result,brief=brief),ensure_ascii=False,indent=2))
        return
    print(result['text'])
    if result['kind'] in {'guide','analysis','review','meaning'}:
        for item in brief['current_limits']:
            print('留意　'+item)
    if args.explain:
        d = brief['decision']
        print('\n'+d['route_id']+' · '+d['scenario']+' · '+brief['primary_method']['id'])
        ex = brief.get('teaching_example',{})
        if ex.get('match') == 'topic':
            print(ex['example_id']+' · '+ex['topic']+'　'+ex['move'])
            if 'source_move' in ex:
                print(ex['source_move'])
            ref = ex['basis']
        else:
            ref = brief['read_next']
        print(ref['path']+'#L'+str(ref['line'])+'　'+ref['heading'])


def check(args):
    from validate_os import validate
    status = validate()
    if not status['ok']:
        for err in status['errors']:
            print(err,file=sys.stderr)
        return 1
    print('Books2 '+VERSION+'　结构、资料来源和生成页面通过检查。',flush=True)
    if args.full:
        return subprocess.run([sys.executable,'-m','unittest','discover','-s','tests',
                               '-p','test_*.py'],cwd=ROOT).returncode
    return 0


def main():
    parser = argparse.ArgumentParser(description='Books2 2.0 · 本地练习与回复辅助')
    parser.add_argument('--version', action='version',version=VERSION)
    sub = parser.add_subparsers(dest='cmd')
    r = sub.add_parser('run',help='处理一轮核实过的事实')
    r.add_argument('--request',default='-',help='JSON 路径，默认从标准输入读')
    r.add_argument('--case',dest='case_key')
    r.add_argument('--task',choices=['reply','meaning','analysis','review','training'])
    out = r.add_mutually_exclusive_group()
    out.add_argument('--json',action='store_true',help='输出完整内部提纲')
    out.add_argument('--explain',action='store_true',help='附本轮接法和出处')
    p = sub.add_parser('practice',help='不填编号时列出所有练习')
    p.add_argument('code',nargs='?')
    p.add_argument('--branch',type=int,choices=[1,2],default=1)
    p.add_argument('--reveal',action='store_true')
    s = sub.add_parser('find',help='按方法或案例查笔记中的一段')
    s.add_argument('query',nargs='?',default='')
    s.add_argument('--case')
    s.add_argument('--method')
    c = sub.add_parser('check',help='检查资料和界面，--full 加跑测试')
    c.add_argument('--full',action='store_true')
    args = parser.parse_args()
    try:
        if args.cmd=='run':
            run(args)
        elif args.cmd=='practice':
            print(practice(args.code,args.branch,args.reveal))
        elif args.cmd=='check':
            return check(args)
        elif args.cmd=='find':
            catalog = KnowledgeCatalog(ROOT)
            hits = search(args.query,1,case=args.case,method=args.method,catalog=catalog)
            if not hits or (args.query and not hits[0]['query_matched']):
                print('未找到匹配段落。')
            else:
                ref = catalog.resolve(hits[0])
                print(ref['path']+'#L'+str(ref['line'])+'\n'+ref['excerpt'])
        else:
            parser.print_help()
    except (ValueError,OSError,RecursionError) as error:
        if isinstance(error,ValueError) and not isinstance(error,(json.JSONDecodeError,UnicodeError)):
            parser.exit(2,str(error)+'\n')
        parser.exit(2,'请检查输入格式或本地文件。\n')


if __name__=='__main__':
    raise SystemExit(main())
