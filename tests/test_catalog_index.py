"""Public synthetic notes exercise read scope and exact case retrieval."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from knowledge import KnowledgeCatalog
from search_knowledge import search


class CaseIndex(unittest.TestCase):
    shared = 'knowledge/cases/C07-demo.md'
    primary = 'knowledge/topics/question.md'
    separate = 'knowledge/books/B001.md'

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for folder in ('system', 'knowledge/cases', 'knowledge/topics', 'knowledge/books'):
            (self.root / folder).mkdir(parents=True)
        (self.root / self.primary).write_text('# First\nPrimary text.\n', encoding='utf-8')
        (self.root / self.separate).write_text('# Different\nAnother book.\n', encoding='utf-8')
        (self.root / self.shared).write_text(
            '# Case note\n## A\nShared detail.\n## B\nBanter only.\n'
            '## C\nUnbound example.\n', encoding='utf-8')
        self.methods = [
            {'id': 'M04', 'sources': [{'path': self.primary, 'locator': 'First'},
                                     {'path': self.shared, 'section_headings': ['A']}]},
            {'id': 'M06', 'sources': [{'path': self.shared, 'locator': 'B'},
                                     {'path': self.shared, 'locator': 'A'}]},
            {'id': 'M03', 'sources': [{'path': self.shared, 'locator': 'page 9'},
                                     {'path': self.separate, 'locator': 'Different'}]},
        ]
        self.write_methods()
        lookup = {'methods': {mid: {'aliases': ['alias_' + mid],
                                    'preferred': {'path': path, 'heading': heading}}
                              for mid, path, heading in [('M04', self.primary, 'First'),
                                                        ('M06', self.shared, 'B'),
                                                        ('M03', self.separate, 'Different')]}}
        (self.root / 'system/knowledge_map.json').write_text(json.dumps(lookup), encoding='utf-8')
        self.catalog = KnowledgeCatalog(self.root)

    def write_methods(self):
        (self.root / 'system/methods.json').write_text(
            json.dumps({'methods': self.methods}), encoding='utf-8')

    def find(self, query='', **options):
        return search(query, root=self.root, catalog=self.catalog, **options)

    def test_method_search_never_opens_another_methods_book(self):
        (self.root / self.separate).unlink()
        result = self.find('shared', method='M04')[0]
        self.assertEqual(set(self.catalog._sections), {self.primary, self.shared})
        self.assertEqual(result['section_method_ids'], ['M04', 'M06'])
        self.assertEqual(result['source_method_ids'], ['M03', 'M04', 'M06'])
        self.assertEqual(result['method_ids'], [])
        self.assertEqual(result['match_kind'], 'cited_source_section')

    def test_bare_method_loads_just_its_preferred_note(self):
        self.assertEqual(self.find('M04')[0]['heading'], 'First')
        self.assertEqual(set(self.catalog._sections), {self.primary})

    def test_case_without_query_returns_only_bound_sections(self):
        results = self.find(case='c07')
        self.assertEqual({h['heading'] for h in results}, {'A', 'B'})
        self.assertTrue(all(h['query_matched'] for h in results))
        self.assertEqual(set(self.catalog._sections), {self.shared})

    def test_intersection_never_borrows_a_fallback(self):
        self.assertEqual([h['heading'] for h in self.find(case='C07', method='M04')], ['A'])
        self.assertEqual(self.find('banter', case='C07', method='M04'), [])
        self.assertEqual(self.find('alias_M06', case='C07', method='M06'), [])
        self.assertEqual(self.find(case='C07', method='M03'), [])
        self.assertEqual(self.find('primary', case='C07'), [])
        self.assertEqual(set(self.catalog._sections), {self.shared})

    def test_unknown_case_and_invalid_paths_do_not_trigger_a_global_search(self):
        self.assertEqual(self.find(case='C99'), [])
        for value in ('', 'C7', '../C07', 'C07-other', 7, ['C07']):
            with self.assertRaises(ValueError):
                self.find(case=value)
        self.assertEqual(self.catalog._sections, {})

    def test_duplicate_explicit_heading_rejected(self):
        with (self.root / self.shared).open('a', encoding='utf-8') as source:
            source.write('## A\nAnother section.\n')
        with self.assertRaisesRegex(ValueError, 'unique existing headings'):
            self.find(case='C07')

    def test_header_counts_shared_across_all_queries_and_references(self):
        with patch('catalog_index.Counter', wraps=Counter) as counter:
            self.find('shared', case='C07')
            self.find('banter', method='M06')
            self.catalog.headings(self.methods[0]['sources'][1])
        self.assertEqual(counter.call_count, 1)

    def test_hits_are_detached_and_index_does_not_store_old_queries(self):
        files = set(self.root.rglob('*'))
        self.find('SYNTHETIC_UNIQUE_QUERY', method='M04')
        hit = self.find('shared', case='C07')[0]
        hit['section_method_ids'].clear()
        hit['source_method_ids'].clear()
        hit['heading'] = 'Changed'
        new_hit = self.find('shared', case='C07')[0]
        self.assertEqual(new_hit['heading'], 'A')
        self.assertEqual(new_hit['section_method_ids'], ['M04', 'M06'])
        self.assertEqual(new_hit['source_method_ids'], ['M03', 'M04', 'M06'])
        self.assertNotIn('SYNTHETIC_UNIQUE_QUERY', repr(vars(self.catalog.index)))
        self.assertEqual(files, set(self.root.rglob('*')))

    def test_refresh_reads_rebound_case_and_updated_text(self):
        self.assertEqual(self.find('unbound', method='M04', case='C07'), [])
        self.methods[0]['sources'][1]['section_headings'] = ['C']
        self.write_methods()
        path = self.root / self.shared
        path.write_text(path.read_text(encoding='utf-8').replace('Unbound', 'Rebound'),
                        encoding='utf-8')
        hit = search('rebound', method='M04', case='C07', root=self.root)[0]
        self.assertEqual((hit['heading'], hit['line'], hit['end_line']), ('C', 6, 7))

    def test_global_search_keeps_uncited_sections_distinct_and_limits_tied_results(self):
        self.assertEqual(self.find('unbound')[0]['match_kind'], 'cited_file_section')
        self.assertEqual(self.find('unbound', case='C07'), [])
        (self.root / 'knowledge/books/extra.md').write_text(
            ''.join(f'## Row {i}\nunique_word\n' for i in range(25)), encoding='utf-8')
        hits = search('unique_word', root=self.root, limit=50)
        self.assertEqual([h['line'] for h in hits], list(range(1, 41, 2)))
        self.assertEqual(hits[0]['match_kind'], 'related_note')
        self.assertEqual(self.find('shared', case='C07', limit=0), [])

    def test_read_expands_exactly_one_section_and_never_an_unmatched_fallback(self):
        self.assertNotIn('text', self.find('shared', case='C07')[0])
        hit, = self.find('shared', case='C07', read=True)
        self.assertEqual(hit['text'], '## A\nShared detail.')
        self.assertEqual(self.find('SYNTHETIC_MISS', method='M04', read=True), [])
        self.assertEqual(self.find(method='M04', read=True)[0]['text'], '# First\nPrimary text.')
        with self.assertRaises(ValueError):
            self.find('unbound', read=True)

    def test_real_case_cli_matches_selected_method_only(self):
        command = [sys.executable, str(ROOT / 'scripts/search_knowledge.py'),
                   '--case', 'C07', '--method', 'M06', '回扣', '--read']
        process = subprocess.run(command, text=True, capture_output=True)
        self.assertEqual(process.returncode, 0, process.stderr)
        hits = json.loads(process.stdout)
        self.assertEqual(len(hits), 1)
        self.assertIn('回扣', hits[0]['text'])
        for hit in hits:
            self.assertTrue(hit['path'].startswith('knowledge/cases/C07-'))
            self.assertIn('M06', hit['section_method_ids'])


if __name__ == '__main__':
    unittest.main()
