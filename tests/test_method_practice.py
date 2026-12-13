"""Verify the 2.0 exercises directly against the public notes and method links."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from knowledge import KnowledgeCatalog, citation_headings


def unique_fields(pairs):
    """Catch a duplicated card or field before the JSON decoder silently drops it."""
    record = {}
    for key, value in pairs:
        if key in record:
            raise ValueError(f'Duplicate practice key: {key}')
        record[key] = value
    return record


class MethodPractice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = KnowledgeCatalog(ROOT)
        data = (ROOT / 'system' / 'method_practice.json').read_text(encoding='utf-8')
        cls.document = json.loads(data, object_pairs_hook=unique_fields)
        cls.cards = cls.document['methods']

    def test_complete_method_coverage(self):
        self.assertEqual(2, self.document['schema_version'])
        self.assertEqual(set(self.catalog.methods), set(self.cards))
        self.assertEqual({f'M{n:02d}' for n in range(1, 27)}, set(self.cards))

    def test_distinct_exercises_and_self_checks(self):
        fields = {'look_for', 'do', 'avoid', 'exercise', 'criterion', 'transfer'}
        for mid, card in self.cards.items():
            with self.subTest(method=mid):
                self.assertEqual(fields | {'source'}, set(card))
                for key in fields:
                    value = card[key]
                    self.assertIsInstance(value, str, key)
                    self.assertTrue(value.strip(), key)
                    self.assertEqual(value.strip(), value, key)
                self.assertNotEqual(card['exercise'], card['criterion'])
                self.assertNotEqual(card['do'], card['criterion'])
        for key in ('exercise', 'criterion', 'transfer'):
            texts = {''.join(card[key].split()) for card in self.cards.values()}
            self.assertEqual(len(self.cards), len(texts), key)

    def test_one_exact_book_or_case_section_bound_to_this_method(self):
        for mid, card in self.cards.items():
            with self.subTest(method=mid):
                ref = card['source']
                self.assertEqual({'path', 'heading'}, set(ref))
                self.assertRegex(ref['path'], r'^knowledge/(books|cases)/.+[.]md$')
                sources = self.catalog.methods[mid]['sources']
                sections = self.catalog.sections(ref['path'])
                bound = {heading for source in sources if source['path'] == ref['path']
                         for heading in citation_headings(source, sections)}
                self.assertIn(ref['heading'], bound)
                excerpt = self.catalog.resolve(ref)['excerpt']
                self.assertTrue(excerpt.partition('\n')[2].strip(), 'Empty source section')


if __name__ == '__main__':
    unittest.main()
