"""Deterministic retrieval inside one route. Inputs never become example text."""
import json
import re
import unicodedata
from graphlib import TopologicalSorter

INDEX = 'system/example_match.json'
VARIANTS = ('reply', 'alternate', 'literal')
# Unknown retains the fictional exercises. It is not evidence for a real response.
MEDIA = {'unknown': 3, 'unavailable': 0, 'photo': 1, 'cover': 1, 'muted': 2, 'video': 3}
NEEDS = {'still': 1, 'motion': 2, 'sound': 3}


def load_index(root):
    data = json.loads((root / INDEX).read_text(encoding='utf-8'))
    if (not isinstance(data, dict) or set(data) != {'version', 'entries'} or
            type(data['version']) is not int or data['version'] != 1 or
            not isinstance(data['entries'], dict)):
        raise ValueError('Invalid example index')
    return data['entries']


def _compact(text):
    return re.sub(r'[\W_]', '', unicodedata.normalize('NFKC', text).casefold())


def validate_index(rows, entries):
    """Keep new case IDs append-only and review every piece of the lexical index."""
    def check_words(words):
        if (not isinstance(words, list) or not words or
                any(not isinstance(w, str) or not w or w != _compact(w) for w in words)
                or len(words) != len(set(words))):
            raise ValueError('Expected distinct, normalized example cues')

    expected = [f'E{i:03d}' for i in range(1, len(rows) + 1)]
    if (not rows or any(not isinstance(r, dict) for r in rows) or
            [r.get('id') for r in rows] != expected or set(entries) != set(expected)):
        raise ValueError('Missing, reordered or duplicate example ID')
    allowed = {'topic', 'cues', 'together', 'needs', 'implicit_question', 'sound_variant',
               'refines'}
    by_id = {r['id']: r for r in rows}
    for row in rows:
        entry = entries[row['id']]
        if (not isinstance(entry, dict) or set(entry) - allowed or
                not isinstance(row.get('topics'), list) or not row['topics'] or
                entry.get('topic') != row['topics'][0]):
            raise ValueError('Stale or invalid example index entry')
        check_words(entry.get('cues'))
        refinements = entry.get('refines', [])
        if (not isinstance(refinements, list) or any(not isinstance(e, str) for e in refinements)
                or len(set(refinements)) != len(refinements)):
            raise ValueError('Invalid example refinements')
        for other in refinements:
            target = by_id.get(other)
            if (not target or target['id'] == row['id'] or
                    any(target.get(k) != row.get(k) for k in ('route', 'method', 'when'))):
                raise ValueError('Example refinements cannot cross a verified group')
        pairs = entry.get('together', [])
        if not isinstance(pairs, list):
            raise ValueError('Invalid example cue pairs')
        for pair in pairs:
            if not isinstance(pair, list) or len(pair) != 2:
                raise ValueError('A paired cue needs two groups')
            for words in pair:
                check_words(words)
        if 'needs' in entry and entry['needs'] not in tuple(NEEDS):
            raise ValueError('Unknown example media requirement')
        for key in ('implicit_question', 'sound_variant'):
            if key in entry and (entry[key] not in VARIANTS or not row.get(entry[key])):
                raise ValueError('Rule targets a missing example variant')
    # A cycle would silently remove every matching example in the cycle.
    TopologicalSorter({k: entry.get('refines', []) for k, entry in entries.items()}).prepare()


def validate_used_variants(used, rows):
    """Accept only public IDs, never the previous draft or private messages."""
    if (not isinstance(used, (tuple, list)) or len(used) > len(VARIANTS) or
            any(not isinstance(v, str) for v in used) or len(set(used)) != len(used)):
        raise ValueError('Expected up to three distinct example variant IDs')
    if used:
        valid = {r['id'] + '.' + key for r in rows for key in VARIANTS if r.get(key)}
        if set(used) - valid or len({v.split('.')[0] for v in used}) != 1:
            raise ValueError('Expected valid variants from one example')


def _visibility(media, query):
    if not isinstance(media, str) or media not in MEDIA:
        raise ValueError('Unknown media scope')
    # A hint may limit the permitted detail, never authorize additional detail.
    level = MEDIA[media]
    for maximum, limits in (
            (0, ('看不到内容', '没有画面', '打不开', '没看到图', '未加载')),
            (1, ('只有封面', '只看了封面', '只有截图', '只有照片', '看不了视频', '没看视频', '无法播放')),
            (2, ('静音', '无声', '没声音', '听不到', '没听到', '没听原声'))):
        if any(term in query for term in limits):
            return min(level, maximum)
    return level


def _signal(query, row, entry):
    """Return a rule, not a score. Generic labels alone need an exact lookup."""
    if any(query == _compact(tag) for tag in row['topics']):
        return 'exact_topic'
    if any(all(any(word in query for word in group) for group in pair)
           for pair in entry.get('together', [])):
        return 'paired_cues'
    if any(word in query for word in entry['cues']):
        return 'phrase'
    return None


def find_example(decision, rows, entries, focus, media, used=()):
    """Narrow by verified conditions before consulting any free-form hint."""
    query = _compact(focus)
    visibility = _visibility(media, query)
    facts = decision['draft_context']
    scoped = [r for r in rows if r['route'] == decision['route_id']
              and r['method'] == decision['primary_method']['id']]
    eligible = [r for r in scoped if all(facts[k] == v for k, v in r.get('when', {}).items())]
    if not eligible:
        raise ValueError('Missing default example for reply route')

    def priority(row):
        when = row.get('when', {})
        return when.get('urgent_practical_need', False), len(when)

    best = max(map(priority, eligible))
    group = [r for r in eligible if priority(r) == best]
    if not focus.strip() and used:
        prior_id = used[-1].split('.')[0]
        prior = next((row for row in group if row['id'] == prior_id), None)
        if prior is None:
            return None, 'no_match', visibility
        if NEEDS.get(entries[prior_id].get('needs'), 0) > visibility:
            return None, 'media_limit', visibility
        return prior, 'previous_example', visibility
    if not focus.strip() and media == 'unknown':
        return group[0], 'default_practice', visibility
    if not query:
        return None, 'no_match', visibility

    signals = {r['id']: _signal(query, r, entries[r['id']]) for r in scoped}
    hits = [r for r in group if signals[r['id']] == 'exact_topic']
    if not hits and 'exact_topic' not in signals.values():
        matches = [r for r in group if signals[r['id']]]
        # Only explicitly reviewed parent/child topics disambiguate each other.
        # More matched tokens cannot settle two independent details.
        generic = {eid for r in matches for eid in entries[r['id']].get('refines', [])}
        hits = [r for r in matches if r['id'] not in generic]
    if len(hits) > 1:
        return None, 'ambiguous', visibility
    if hits:
        row = hits[0]
        reason = signals[row['id']]
    else:
        # A stale but recognizable topic (e.g. an earlier invitation) cannot
        # undo a verified update. No recognized topic means no invented story.
        if (len(group) != 1 or 'exact_topic' not in signals.values() or
                not (group[0].get('when') or decision['route_id'] == 'R08')):
            return None, 'no_match', visibility
        row, reason = group[0], 'verified_context'
    if NEEDS.get(entries[row['id']].get('needs'), 0) > visibility:
        return None, 'media_limit', visibility
    return row, reason, visibility


def choose_variant(row, entry, constraints, used, visibility, acknowledgement_only):
    """Keep the selected example fixed while intersecting style and history."""
    previous = [row[v.split('.')[1]] for v in used if v.startswith(row['id'] + '.')]
    plain = row.get('playful') and {'plain', 'no_teasing'} & set(constraints)
    if plain:
        keys = ['literal']
    elif 'different' in constraints and not previous:
        keys = ['alternate']
    else:
        keys = VARIANTS
    candidates = []
    for key in keys:
        line = row.get(key)
        if not line or line in previous:
            continue
        if visibility < NEEDS['sound'] and key == entry.get('sound_variant'):
            continue
        if ('no_question' in constraints or acknowledgement_only) and (
                re.search('[?？]', line) or key == entry.get('implicit_question')):
            continue
        if 'shorter' in constraints and previous and len(line) >= len(previous[-1]):
            continue
        candidates.append(key)
    if not candidates:
        return None
    if 'shorter' in constraints:
        return min(candidates, key=lambda k: len(row[k]))
    return candidates[0]
