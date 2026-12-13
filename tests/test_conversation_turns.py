"""Synthetic checks for the scoped, public conversation notes."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from coach import build_brief
from knowledge import KnowledgeCatalog, citation_headings
from search_knowledge import search

NOTES = 'knowledge/topics/conversation-turns.md'
VERIFIED = {'speaker_verified': True, 'text_legible': True, 'latest_sender': 'other'}


class ConversationTurns(unittest.TestCase):
    def test_exactly_one_section_per_existing_method(self):
        catalog = KnowledgeCatalog()
        sections = catalog.sections(NOTES)
        bound = set()
        for i in range(1, 27):
            mid = f'M{i:02d}'
            with self.subTest(method=mid):
                refs = [s for s in catalog.methods[mid]['sources'] if s['path'] == NOTES]
                self.assertEqual(1, len(refs))
                headings = citation_headings(refs[0], sections)
                self.assertEqual(1, len(headings))
                self.assertTrue(headings[0].startswith(mid + '｜'))
                self.assertNotEqual(NOTES, catalog.preferred(mid)['path'])
                bound.update(headings)
        self.assertEqual(bound, {s['heading'] for s in sections[1:]})

    def test_focused_retrieval_is_scoped_to_the_selected_method(self):
        catalog = KnowledgeCatalog()
        for section in catalog.sections(NOTES)[1:]:
            mid, phrase = section['heading'].split('｜', 1)
            with self.subTest(method=mid):
                hit = search(phrase, method=mid, limit=1, catalog=catalog)[0]
                self.assertEqual((NOTES, section['heading'], [mid]),
                                 (hit['path'], hit['heading'], hit['section_method_ids']))
                self.assertIn('虚构练习', section['text'])

    def test_global_search_retains_the_bound_method_on_windows(self):
        hit = search('问几点就算约好了吗', limit=1)[0]
        self.assertEqual(NOTES, hit['path'])
        self.assertEqual(['M15'], hit['section_method_ids'])

    def test_new_question_note_does_not_change_decision(self):
        facts = VERIFIED | {'function': 'question'}
        base = build_brief({'facts': facts})
        focused = build_brief({'facts': facts, 'focus': '先找上一问'})
        self.assertEqual(base['decision'], focused['decision'])
        self.assertEqual('M04', focused['primary_method']['id'])
        self.assertEqual(NOTES, focused['read_next']['path'])
        self.assertTrue(focused['read_next']['heading'].startswith('M04｜'))

    def test_focus_does_not_restart_contact_or_interrupt_waiting(self):
        for override in ({'latest_sender': 'user'}, {'refusal_scope': 'contact'},
                         {'text_legible': False}):
            with self.subTest(override=override):
                brief = build_brief({'facts': VERIFIED | override, 'focus': '从共同兴趣到一次具体提议'})
                self.assertEqual(0, brief['output_contract']['max_candidates'])


if __name__ == '__main__':
    unittest.main()
