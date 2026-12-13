#!/usr/bin/env python3
"""Find local method sections; retrieval order is not a psychological score."""
import argparse
from heapq import nsmallest
import json
import re
from knowledge import ROOT, operation_catalog


def _result(row, method, terms, matched, basis=None, *, read=False):
    # Build snippets and copy lists only for the returned hits. Callers never
    # get the catalog's internal note dictionary or its membership lists.
    section = row.section
    lines = section['text'].splitlines()
    snippet = next((line for line in lines
                    if any(term in line.casefold() for term in terms)), None)
    if snippet is None:
        snippet = '\n'.join(lines[1:])
    mids = [mid for mid in row.preferred if not method or method == mid]
    kind = ('preferred_section' if mids else
            'cited_source_section' if row.bound else
            'cited_file_section' if row.cited else 'related_note')
    result = {k: section[k] for k in ('path', 'title', 'heading', 'line', 'end_line')}
    result.update(snippet=snippet[:240], method_ids=mids, section_method_ids=list(row.bound),
                  source_method_ids=list(row.cited), match_kind=kind, query_matched=matched)
    if basis:
        result['match_basis'] = basis
    if read:
        result['text'] = section['text']
    return result


def _alias_target(catalog, method, query):
    # Different targets in one phrase must not silently pick a winner.
    matched = {(rule['reference']['path'], rule['reference']['heading'])
               for rule in catalog.focus_aliases(method)
               if any(p.casefold() in query for p in rule['phrases'])}
    return next(iter(matched)) if len(matched) == 1 else None


def search(query, limit=8, root=ROOT, method=None, *, catalog=None, case=None, read=False):
    if not isinstance(query, str) or type(limit) is not int or limit < 0:
        raise ValueError('Use a text query and a nonnegative integer limit')
    if case is not None:
        if not isinstance(case, str) or not re.fullmatch('C[0-9]{2}', case.upper()):
            raise ValueError('Use a case ID such as C07')
        case = case.upper()
    catalog = operation_catalog(root, catalog)
    explicit = re.findall(r'\bM\d{2}\b', query.upper())
    if method is None and len(set(explicit)) == 1:
        method = explicit[0]
    if method is not None and (not isinstance(method, str) or method not in catalog.methods):
        raise ValueError('Unknown method ID')
    if not isinstance(read, bool) or (read and not (method or case)):
        raise ValueError('Reading one bound section requires a method or case ID')
    content_query = re.sub(r'\bM\d{2}\b', ' ', query, flags=re.I).casefold()
    terms = content_query.split()
    if not limit or not (terms or method or case):
        return []
    folded = query.casefold()
    lookup = catalog.lookup['methods']
    # A case filter is literal. Method aliases must not pull an unrelated
    # preferred section into a case just because its method name matches.
    aliases = {}
    if not case:
        for mid in ([method] if method else catalog.methods):
            names = (alias.casefold() for alias in lookup[mid]['aliases'])
            aliases[mid] = max((len(name) for name in names if name in folded), default=0)

    def candidates():
        primary_only = bool(method and not terms and not case)
        for row in catalog.index.sections(catalog, method, case, primary_only):
            preferred = method in row.preferred if method else bool(row.preferred)
            alias_length = max((aliases.get(mid, 0) for mid in row.preferred), default=0)
            content_hits = sum(term in row.folded_text for term in terms)
            matched = bool(content_hits or alias_length or (case and not terms))
            if not matched and not (method and preferred and not case):
                continue
            path = row.section['path']
            rank = (matched, alias_length, sum(term in row.folded_heading for term in terms),
                    content_hits, preferred, path.startswith('knowledge/topics/'))
            if method and terms:
                rank = (bool(content_hits),) + rank
            key = tuple(-int(x) for x in rank) + (path, row.section['line'])
            yield key, row, matched

    # Ranking is complete, but only the best k rows and their snippets survive.
    count = 1 if read else min(limit, 20)
    hits = nsmallest(count, candidates(), key=lambda hit: hit[0])
    if method and terms and not case and not any(hit[2] for hit in hits):
        target = _alias_target(catalog, method, content_query)
        if target:
            # One curated phrase may fill a literal miss in this method only.
            row = next((r for r in catalog.index.sections(catalog, method)
                        if (r.section['path'], r.section['heading']) == target), None)
            if row is None:
                raise ValueError('Focus alias must target an indexed method section')
            hits = [hit for hit in hits if hit[1] is not row]
            first = _result(row, method, (), True, 'curated_phrase', read=read)
            return [first] + [_result(r, method, terms, matched)
                              for _, r, matched in hits[:count - 1]]
    # An unrelated preferred result may guide navigation in ordinary search,
    # but never expand it as if the requested content had been found.
    return [_result(row, method, terms, matched, read=read) for _, row, matched in hits
            if not read or not terms or matched]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query', nargs='?', default='')
    parser.add_argument('--method', help='Read sources of one method, such as M14')
    parser.add_argument('--case', help='Only sections bound in one case note, such as C07')
    parser.add_argument('--read', action='store_true',
                        help='Expand only the first bound section for a method or case')
    parser.add_argument('--limit', type=int, default=8)
    args = parser.parse_args()
    try:
        result = search(args.query, args.limit, method=args.method, case=args.case, read=args.read)
    except (ValueError, OSError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
