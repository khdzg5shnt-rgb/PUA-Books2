"""Render a single local response. Teaching examples never supply personal facts."""
import re
from coach import build_brief, check_candidate

# Each programmatic draft needs the user's own verified words. Incoming chat is
# deliberately not an input slot. Editorial decisions stay with the reader.
SLOTS = {
    'R18': (('answer',), ('detail',)),
    'R16': (('answer',), ('detail',)),
    'R04N': (('update',), ()),
    'R25': (('observation','reaction'), ()),
    'R26': (('observation','reaction'), ()),
    'R27': (('reaction',), ('observation',)),
    'R15': (('reaction',), ()),
    'R17': (('reaction',), ()),
    'R29': (('reaction',), ()),
    'R19': (('reaction',), ()),
    'R12': (('correction',), ()),
    'R07': (('impact','remedy'), ()),
    'R08': (('time',), ()),
    'R20': (('time','activity'), ()),
}
ACK = {'R02':'好，我知道了。','R03':'好，明白。','R05':'好，知道了。',
       'R10':'好，那这次先算啦。','R11':'好，那就不去了。','R10W':'好，等你消息。'}
VOICE = re.compile(r'声音|嗓音|音色|声线|听见|听着|配乐|唱得|口音|和声|笑声|原声')
MOTION = re.compile(r'转身|回头|一抬眼|走过来|突然|那一秒|慢慢|动起来|飘起来|吹起来|转场')
TAIL = re.compile(r'(?:吗|嘛|么|什么|咋样|怎么样|呢|几时|哪天|行不行|要不要)[呀啊啦~。！\s]*$')
STATUS = {'draft':'可以回','hold':'先不发','clarify':'先核对','stop':'停止联系'}


def gate(material, brief, selected):
    if not isinstance(material,dict) or material.get('verified') is not True:
        raise ValueError('Composition requires explicitly verified material')
    if ((selected is None and 'case_key' in material) or
            (selected is not None and material.get('case_key')!=selected)):
        raise ValueError('Material belongs to another case')
    window = brief.get('screen_window')
    anchor = material.get('turn_anchor')
    if window:
        if (not isinstance(anchor,dict) or set(anchor)!={'last_id','reply_to_id'} or
                any(type(v) is not int or window[k]!=v for k,v in anchor.items())):
            raise ValueError('Check which sent turn this material belongs to')
    elif 'turn_anchor' in material:
        raise ValueError('A turn anchor requires screens or events')
    fields = {k:v for k,v in material.items() if k not in ('case_key','turn_anchor','verified')}
    for value in fields.values():
        if (not isinstance(value,str) or not value.strip(' ，。！') or len(value)>60 or
                any(not c.isprintable() for c in value)):
            raise ValueError('Use short, nonempty single-line phrases')
    return {k:v.strip().rstrip('，。') for k,v in fields.items()}


def review_line(text, brief):
    if not isinstance(text,str):
        return []
    notes = []
    ex = brief.get('teaching_example',{})
    if text.strip() and text.strip()==ex.get('illustration'):
        notes.append('这句与练习示范相同，先核经历和时间是否确实属于本轮。')
    media = brief.get('evidence',{}).get('media','unknown')
    if media in ('muted','photo','cover','unavailable') and VOICE.search(text):
        notes.append('没核过声音，去掉声音或配乐的描述。')
    if media in ('cover','photo','unavailable') and MOTION.search(text):
        notes.append('目前不能确认连续动作，保留静态细节。')
    if brief['output_contract'].get('max_questions') == 0 and TAIL.search(text):
        notes.append('这句话可能仍在追问。')
    if brief['decision']['route_id'] == 'R04N' and re.search('不回|回我|理我|在吗|一起去',text):
        notes.append('只补必须通知的新情况，去掉催回或邀约。')
    return notes


def compose(brief, material, selected):
    rid = brief['decision']['route_id']
    if material is None:
        return None, '本轮没有提供核实过的表达素材。'
    fields = gate(material, brief, selected)
    rev = brief.get('draft_revision',{})
    if rev and not rev['applied']:
        return None, '旧稿对应的消息已经变化，重新核对这轮内容。'
    if brief.get('turn_coverage',{}).get('additional_request_ids'):
        return None, '同一轮还有待答的问题，先核要合在一起答的内容。'
    if 'different' in rev.get('constraints',[]):
        return None, '换个角度要另选一处真实细节。可以加 --explain 查接法，别只把原句重排。'
    if rid in ACK:
        if fields or rev:
            return None, '如有必要，只简短确认收到，不再追问。'
        line = ACK[rid]
    elif rid not in SLOTS:
        return None, '这个场景要看原话和语气，按提示自己写一句。'
    else:
        required, optional = SLOTS[rid]
        if not set(required) <= set(fields) or set(fields) - set(required+optional):
            raise ValueError('Unexpected material for this route; see docs/quickstart.md')
        media = brief.get('evidence',{}).get('media','unknown')
        if rid in {'R25','R26'} and media in {'unavailable','unknown'}:
            return None,'请先核到实际能看到的具体细节。'
        if rid in {'R25','R26','R27'} and brief['teaching_example'].get('reason')=='media_limit':
            return None,'想说的细节超出了可见内容，换成能核实的细节。'
        if rid == 'R08':
            if not brief['availability_verified']:
                return None,'先核自己的时间，不替你答应。'
            line = fields['time']+'我可以。'
        elif rid == 'R20':
            if brief['current_limits'] or brief['output_contract']['max_questions']==0:
                return None,'这轮不自动拼邀约，先核范围和原话。'
            line = fields['time']+'一起'+fields['activity']+'？'
        else:
            order = ('observation','reaction') if rid=='R27' else required+optional
            if 'shorter' in rev.get('constraints',[]) and rid=='R18':
                order = required
            text = '，'.join(fields[k] for k in order if k in fields)
            line = text if text.endswith(('!','！','？','?','~','…')) else text+'。'
    checks = check_candidate(line,'reply','draft',max_questions=brief['output_contract']['max_questions'])
    issues = checks['issues'] + review_line(line,brief)
    if issues:
        return None,issues[0]
    return line,None


def outcome(request, *, root, task=None, case_key=None, catalog=None):
    """Input remains ephemeral. Only explicit compose fields can appear in a draft."""
    if not isinstance(request,dict):
        raise ValueError('Request must be an object')
    req = dict(request)
    material = req.pop('material',None)
    brief = build_brief(req,root,task=task,case_key=case_key,catalog=catalog)
    d = brief['decision']
    mode = brief['task']
    action = d['action']
    card = brief['practice']
    key = case_key if case_key is not None else req.get('case_key')
    selected = req['cases'][key] if 'cases' in req else req.get('facts',{})
    brief['availability_verified'] = selected.get('user_availability_known') is True
    if 'candidate_check' in brief:
        brief['candidate_check']['review_notes'] = review_line(req['candidate'],brief)
    if action=='clarify':
        return brief,{'kind':'clarify','text':brief['clarification']['question']}
    if mode=='reply':
        if action!='draft':
            return brief,{'kind':action,'text':brief['user_output']}
        if 'candidate_check' in brief:
            if material is not None:
                raise ValueError('Check a draft or supply parts, not both')
            check = brief['candidate_check']
            notes = check['issues']+check['review_notes']
            return brief,{'kind':'review_line','text':notes[0] if notes else
                          '结构上没发现问题。再核对事实和口吻，草稿不会发出。'}
        line,note = compose(brief,material,key)
        if line:
            return brief,{'kind':'draft','text':line}
        return brief,{'kind':'guide','text':note+'\n'+card['do']}
    observation = brief['reading']['observed']
    uncertain = brief['reading']['uncertain']
    if mode=='training':
        text = '\n'.join([d['scenario'],card['exercise'],'自检　'+card['criterion']])
    elif mode=='review':
        if d['route_id']=='R07':
            conclusion = '能调整的是这次已经核实的具体影响。'+card['do']
        else:
            conclusion = '单凭这个情形不能认定你做错了什么。'
        text = '\n'.join([observation,uncertain,conclusion])
    elif mode=='meaning':
        text = observation+uncertain
    else:
        text = '\n'.join([observation,uncertain,'下一步　'+card['do']])
    return brief,{'kind':mode,'text':text}
