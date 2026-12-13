#!/usr/bin/env python3
"""Find local method sections; retrieval order is not a psychological score."""
import argparse
import json
import re
from knowledge import ROOT, citation_headings, operation_catalog


def search(query, limit=8, root=ROOT, method=None, *, catalog=None):
    if not isinstance(query, str) or type(limit) is not int or limit < 0:
        raise ValueError('Use a text query and a nonnegative integer limit')
    catalog = operation_catalog(root, catalog)
    methods, lookup = catalog.methods, catalog.lookup
    explicit = re.findall(r'\bM\d{2}\b', query.upper())
    if method is None and len(set(explicit)) == 1:
        method = explicit[0]
    if method is not None and (not isinstance(method, str) or method not in methods):
        raise ValueError('Unknown method ID')
    # An explicit method selects the source collection, not a content keyword.
    content_query = re.sub(r'\bM\d{2}\b', ' ', query, flags=re.I)
    terms = [term.casefold() for term in re.split(r'\s+', content_query.strip()) if term]
    if not terms and method is None:
        return []
    selected = [method] if method else list(methods)
    paths = set()
    preferred = {}
    cited = {}
    section_cited = {}
    sections_at = catalog.sections

    for mid, card in methods.items():
        for source in card['sources']:
            cited.setdefault(source['path'], set()).add(mid)
            if source['path'].endswith('.md'):
                for heading in citation_headings(source, sections_at(source['path'])):
                    section_cited.setdefault((source['path'], heading), set()).add(mid)
        # The curated preferred reference is also an explicit section binding.
        ref = catalog.preferred(mid)
        section_cited.setdefault((ref['path'], ref['heading']), set()).add(mid)
    for mid in selected:
        item = catalog.preferred(mid)
        key = (item['path'], item['heading'])
        preferred.setdefault(key, []).append(mid)
        if method:
            paths.update(path for (path, _heading), mids in section_cited.items()
                         if mid in mids)
    if not method:
        # Match repository paths in the method bindings on every platform.
        paths.update(path.relative_to(root).as_posix() for folder in
                     ['knowledge/books', 'knowledge/topics', 'knowledge/cases']
                     for path in (root / folder).rglob('*.md'))
    paths.update(path for path, _heading in preferred)
    hits = []
    for path in sorted(paths):
        for section in sections_at(path):
            bound_methods = section_cited.get((path, section['heading']), set())
            if method and method not in bound_methods:
                continue
            body = section['text'].casefold()
            heading = section['heading'].casefold()
            mids = preferred.get((path, section['heading']), [])
            aliases = [alias.casefold() for mid in mids
                       for alias in lookup['methods'][mid]['aliases']
                       if alias.casefold() in query.casefold()]
            content_hits = sum(term in body for term in terms)
            query_matched = bool(content_hits or aliases)
            if not query_matched and not (method and mids):
                continue
            # Keep a preferred-section fallback, but let a matching cited section
            # answer a focused query before an unrelated generic paragraph.
            rank = (query_matched, max(map(len, aliases), default=0),
                    sum(term in heading for term in terms), content_hits,
                    bool(mids), path.startswith('knowledge/topics/'))
            if method and terms:
                # Once the method is fixed, an actual phrase in a bound section
                # is more useful than a shorter alias on the generic fallback.
                rank = (bool(content_hits),) + rank
            lines = section['text'].splitlines()
            matching = [line for line in lines
                        if any(term in line.casefold() for term in terms)]
            snippet = (matching[0] if matching else '\n'.join(lines[1:]))[:240]
            kind = ('preferred_section' if mids else
                    'cited_source_section' if bound_methods else
                    'cited_file_section' if path in cited else 'related_note')
            hits.append((rank, section | {'snippet': snippet, 'method_ids': mids,
                'section_method_ids': sorted(bound_methods),
                'source_method_ids': sorted(cited.get(path, set())),
                'match_kind': kind, 'query_matched': query_matched}))
    hits.sort(key=lambda item: tuple(-int(x) for x in item[0]) +
              (item[1]['path'], item[1]['line']))
    results = [{key: item[key] for key in
             ['path', 'title', 'heading', 'line', 'end_line', 'snippet', 'method_ids',
              'section_method_ids', 'source_method_ids', 'match_kind', 'query_matched']}
            for _rank, item in hits]
    # Curated phrasing only fills a miss inside an already selected method.
    # Existing literal/lookup matches always keep their original ordering.
    if method and terms and not any(item['query_matched'] for item in results):
        matched = {}
        for rule in catalog.focus_aliases(method):
            if any(phrase.casefold() in content_query.casefold() for phrase in rule['phrases']):
                ref = rule['reference']
                matched[(ref['path'], ref['heading'])] = ref
        # Different targets in the same focus phrase need a human choice;
        # do not silently select whichever alias is longer or listed first.
        if len(matched) == 1:
            key, ref = next(iter(matched.items()))
            section = next(item for item in sections_at(ref['path'])
                           if item['heading'] == ref['heading'])
            mids = preferred.get(key, [])
            row = {k: section[k] for k in ['path', 'title', 'heading', 'line', 'end_line']}
            row.update(snippet='\n'.join(section['text'].splitlines()[1:])[:240],
                       method_ids=mids, section_method_ids=sorted(section_cited[key]),
                       source_method_ids=sorted(cited.get(ref['path'], set())),
                       match_kind='preferred_section' if mids else 'cited_source_section',
                       query_matched=True, match_basis='curated_phrase')
            results = [row] + [item for item in results
                               if (item['path'], item['heading']) != key]
    return results[:min(limit, 20)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query', nargs='?', default='')
    parser.add_argument('--method', help='Read sources of one method, such as M14')
    parser.add_argument('--limit', type=int, default=8)
    args = parser.parse_args()
    try:
        result = search(args.query, args.limit, method=args.method)
    except (ValueError, OSError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
