"""Compile verified, ordered events into the same input used for overlapping views.

Event numbers are local identities. Only list order is chronology. No raw speech,
private identifiers, timestamps, saved history or guessed transition is needed.
"""
from screen_window import BUBBLE_FIELDS, STATE_FIELDS, read_bubble, _needs_answer

SCOPES = ('contact', 'physical', 'romance', 'channel', 'activity', 'topic')
SINGLE = BUBBLE_FIELDS | STATE_FIELDS
DERIVED = {'screens', 'screen_links', 'latest_sender', 'pending_reply', 'refusal_scope',
           'boundary_expressed'} | SINGLE


def compile_events(facts, config):
    if set(facts) & DERIVED:
        raise ValueError('Events own all bubble, direction, plan and limit observations')
    base = dict(facts)
    events = base.pop('events')
    if not isinstance(events,list) or not 1 <= len(events) <= 500:
        raise ValueError('Provide 1 to 500 verified sent events, oldest first')
    seen, pending, active = set(), set(), {}
    plan = None
    bubbles = []
    turn_start = 0
    for event in events:
        if (not isinstance(event,dict) or set(event) - SINGLE -
                {'id','sender','limit','reopen','resolves'}):
            raise ValueError('Use the verified event fields only')
        bubble = {k:v for k,v in event.items() if k in ('id','sender','resolves')}
        bubble['facts'] = {k:v for k,v in event.items() if k in SINGLE}
        eid, sender, obs, resolutions = read_bubble(bubble,config)
        if eid in seen or sender == 'unknown':
            raise ValueError('Events need unique IDs and known senders; otherwise use screens')
        seen.add(eid)
        if sender == 'user':
            if obs or 'limit' in event or 'reopen' in event:
                raise ValueError('Outgoing events cannot assert what the other person agreed to')
            pending.clear()
            turn_start = len(bubbles)+1
        else:
            if 'limit' in event and 'reopen' in event:
                raise ValueError('Use separate explicit events for different changes of scope')
            if 'limit' in event:
                limit = event['limit']
                if limit not in SCOPES:
                    raise ValueError('Unknown limit')
                active[limit] = eid
            if 'reopen' in event:
                scope = event['reopen']
                if scope not in SCOPES or scope == 'contact' or scope not in active:
                    raise ValueError('Only a current non-contact limit may be explicitly withdrawn')
                del active[scope]
            if resolutions:
                if not set(resolutions) <= pending:
                    raise ValueError('Resolve only earlier pending requests in the same incoming turn')
                pending.difference_update(resolutions)
            if _needs_answer(obs):
                pending.add(eid)
            if 'invitation' in obs:
                plan = {'id':eid,'invitation':obs['invitation']}
        bubbles.append(bubble)
    # Old request resolutions have been verified above. They are not part of the
    # current turn and must not be passed as fresh annotations to the view resolver.
    for bubble in bubbles[:turn_start]:
        bubble.pop('resolves',None)
    if plan:
        base['invitation'] = plan['invitation']
    scopes = [s for s in SCOPES if s in active]
    chosen = next((s for s in scopes if s!='topic'),'none')
    # Active plans that might revive a refused activity require a scope check.
    if ('activity' in active and 'contact' not in active and plan and
            plan['invitation'] in {'accepted','alternative','cancelled_with_repair',
                                   'open_to_activity','settled'}):
        chosen = 'activity'
    base.update(screens=[bubbles],refusal_scope=chosen,boundary_expressed='topic' in active)
    state = {'count':len(events), 'plan':plan,
             'limits':[{'scope':s,'id':active[s]} for s in scopes],
             'pending_ids':[b['id'] for b in bubbles if b['id'] in pending]}
    return base,state


def context_for(value, key):
    """Context describes what was seen, not what an example says happened."""
    if not isinstance(value,dict) or set(value)-{'case_key','media','previous_question'}:
        raise ValueError('Use context.media and context.previous_question only')
    if key is not None and value.get('case_key')!=key or key is None and 'case_key' in value:
        raise ValueError('Context must belong to the selected case')
    media = value.get('media','unknown')
    if media not in ('unknown','unavailable','cover','photo','muted','video'):
        raise ValueError('Unsupported media evidence')
    previous = value.get('previous_question','unknown')
    if previous not in ('unknown','availability','preference','work','location'):
        raise ValueError('Use a verified question category')
    return media,previous
