"""An operation-local, query-free index of public notes and exact citations."""
from collections import Counter, defaultdict
from dataclasses import dataclass
import re


def _headings(reference, counts):
    if 'section_headings' in reference:
        headings = reference['section_headings']
        if (not isinstance(headings, list) or not headings or
                any(not isinstance(item, str) or not item.strip() for item in headings) or
                len(headings) != len(set(headings)) or
                any(counts[item] != 1 for item in headings)):
            raise ValueError('Source section bindings must identify unique existing headings')
        return list(headings)
    locator = reference.get('locator')
    return [locator] if isinstance(locator, str) and counts[locator] == 1 else []


def citation_headings(reference, sections):
    """Only exact, unambiguous headings bind a section, never a page locator."""
    return _headings(reference, Counter(item['heading'] for item in sections))


@dataclass(frozen=True)
class IndexedSection:
    section: dict
    folded_text: str
    folded_heading: str
    preferred: tuple
    bound: tuple
    cited: tuple


class CatalogIndex:
    """Compile by file, then share resolved sections across searches in this catalog.

    No search string, ranking, user facts or conversation data enter the index.
    This object does not hold the catalog itself, so a brief can release it directly.
    """
    def __init__(self, methods, lookup):
        self._sources = defaultdict(lambda: defaultdict(list))
        self._primary = defaultdict(list)
        self._method_paths = defaultdict(set)
        self._case_paths = defaultdict(set)
        self._counts = {}
        self._rows = {}
        self._global_paths = None
        for mid, card in methods.items():
            for ref in card['sources']:
                path = ref['path']
                self._sources[path][mid].append(ref)
                if path.endswith('.md'):
                    self._method_paths[mid].add(path)
            item = lookup['methods'][mid]['preferred']
            self._primary[item['path']].append((mid, item['heading']))
        for path in self._sources:
            match = re.fullmatch(r'knowledge/cases/(C[0-9]{2})-[^/]+\.md', path)
            if match:
                self._case_paths[match[1]].add(path)

    def headings(self, reference, sections):
        path = reference['path']
        if path not in self._counts:
            self._counts[path] = Counter(item['heading'] for item in sections)
        return _headings(reference, self._counts[path])

    def _file(self, catalog, path):
        if path in self._rows:
            return self._rows[path]
        sections = catalog.sections(path)
        bound = defaultdict(set)
        primary = defaultdict(list)
        # Keep provenance for *all* methods that use this path, including those
        # bound to a different section. Do not open any of their other files.
        sources = self._sources.get(path, {})
        if path.endswith('.md'):
            for mid, refs in sources.items():
                for ref in refs:
                    for heading in self.headings(ref, sections):
                        bound[heading].add(mid)
        for mid, heading in self._primary.get(path, ()):
            catalog.preferred(mid)  # also verifies uniqueness and a cited path
            primary[heading].append(mid)
            bound[heading].add(mid)
        cited = tuple(sorted(sources))
        rows = tuple(IndexedSection(s, s['text'].casefold(), s['heading'].casefold(),
                                    tuple(primary.get(s['heading'], ())),
                                    tuple(sorted(bound.get(s['heading'], ()))), cited)
                     for s in sections)
        self._rows[path] = rows
        return rows

    def sections(self, catalog, method=None, case=None, preferred_only=False):
        """Yield only the sections eligible for this operation, before scoring."""
        if case:
            paths = self._case_paths.get(case, set())
            if method:
                paths = paths & self._method_paths[method]
        elif method:
            path = catalog.preferred(method)['path']
            paths = {path} if preferred_only else self._method_paths[method] | {path}
        else:
            if self._global_paths is None:
                self._global_paths = set(self._primary)
                for folder in ('knowledge/books', 'knowledge/topics', 'knowledge/cases'):
                    self._global_paths.update(p.relative_to(catalog.root).as_posix()
                                              for p in (catalog.root / folder).rglob('*.md'))
            paths = self._global_paths
        for path in sorted(paths):
            for row in self._file(catalog, path):
                if method and method not in row.bound:
                    continue
                if case and not row.bound:
                    continue
                if preferred_only and method not in row.preferred:
                    continue
                yield row
