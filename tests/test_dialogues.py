"""核对虚构对话的前情、分支、来源和实际路由。"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from coach import check_candidate
from knowledge import KnowledgeCatalog
from reply_examples import basis_for, pick_example
from route import select_route


def read(filename):
    return json.loads((ROOT / 'system' / filename).read_text(encoding='utf-8'))


class DialogueExercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = KnowledgeCatalog(ROOT)
        cls.bank = read('dialogues.json')
        cls.dialogues = cls.bank['dialogues']
        cls.branches = [(row['id'], b) for row in cls.dialogues for b in row['branches']]
        cls.routes = {r['id']: r for r in read('router.json')['routes']}

    def test_synthetic_bank_and_public_fields(self):
        self.assertEqual({'schema_version', 'kind', 'dialogues'}, set(self.bank))
        self.assertEqual(2, self.bank['schema_version'])
        self.assertEqual('synthetic_not_user_chat', self.bank['kind'])
        self.assertGreaterEqual(len(self.dialogues), 36)
        for key in ('id', 'title', 'context'):
            self.assertEqual(len(self.dialogues), len({d[key] for d in self.dialogues}), key)
        for row in self.dialogues:
            with self.subTest(dialogue=row['id']):
                self.assertRegex(row['id'], r'^D[0-9]{2,}$')
                self.assertEqual({'id', 'title', 'tags', 'context', 'turns', 'branches'}, set(row))
                self.assertTrue(row['tags'])
                self.assertEqual(len(row['tags']), len(set(row['tags'])))
                self.assertGreaterEqual(len(row['turns']), 2)
                self.assertEqual({'user', 'other'}, {t['speaker'] for t in row['turns']})
                for turn in row['turns']:
                    self.assertEqual({'speaker', 'text'}, set(turn))
                for text in [row['title'], row['context'], *row['tags'],
                             *(t['text'] for t in row['turns'])]:
                    self.assertTrue(text.strip())

    def test_two_distinct_continuations_for_one_history(self):
        for row in self.dialogues:
            with self.subTest(dialogue=row['id']):
                left, right = row['branches']
                for key in ('incoming', 'reason', 'lesson'):
                    self.assertNotEqual(left[key], right[key], key)
                self.assertNotEqual((left['action'], left['reply']),
                                    (right['action'], right['reply']))
                for branch in (left, right):
                    self.assertEqual({'incoming', 'facts', 'route', 'method', 'action',
                                      'reply', 'reason', 'basis', 'lesson'}, set(branch))
                    for key in ('incoming', 'reason', 'lesson'):
                        self.assertTrue(branch[key].strip(), key)

    def test_all_routes_reached_through_the_real_router(self):
        reached = set()
        for did, branch in self.branches:
            with self.subTest(dialogue=did, route=branch['route']):
                decision = select_route(branch['facts'], catalog=self.catalog)
                self.assertEqual(branch['route'], decision['route_id'])
                self.assertEqual(branch['method'], decision['primary_method']['id'])
                self.assertEqual(branch['action'], decision['action'])
                reached.add(decision['route_id'])
        self.assertEqual(set(self.routes), reached)

    def test_case_or_own_method_resolves_to_one_section(self):
        cases = set()
        for did, branch in self.branches:
            with self.subTest(dialogue=did, basis=branch['basis']):
                ref = basis_for(branch, self.catalog)
                self.assertLessEqual(ref['line'], ref['end_line'])
                if ref['id'].startswith('C'):
                    self.assertTrue(ref['path'].startswith('knowledge/cases/' + ref['id'] + '-'))
                    cases.add(ref['id'])
                else:
                    self.assertEqual(branch['method'], ref['id'])
                    self.assertEqual('knowledge/topics/conversation-turns.md', ref['path'])
                    self.assertTrue(ref['heading'].startswith(branch['method'] + '｜'))
        self.assertTrue({f'C{i:02d}' for i in range(1, 19)} <= cases)

    def test_only_drafts_contain_a_message(self):
        for did, branch in self.branches:
            with self.subTest(dialogue=did, action=branch['action']):
                route = self.routes[branch['route']]
                reply = branch['reply']
                if route['action'] == 'draft':
                    self.assertIsInstance(reply, str)
                    self.assertTrue(reply.strip())
                else:
                    self.assertIsNone(reply)
                limit = 0 if route.get('acknowledgement_only') else 1
                result = check_candidate(reply or '', 'reply', route['action'], max_questions=limit)
                self.assertTrue(result['ok'], result['issues'])

    def test_d07_same_question_route_but_different_answers(self):
        branches = next(d['branches'] for d in self.dialogues if d['id'] == 'D07')
        # 主题由读者按前后文核定，不能只看“你呢”两个字。
        for branch, focus, expected in zip(branches, ['你呢', '几点能走'], ['E022', 'E024']):
            with self.subTest(focus=focus):
                self.assertIn(focus, branch['incoming'])
                decision = select_route(branch['facts'], catalog=self.catalog)
                self.assertEqual('R18', decision['route_id'])
                guide = pick_example(decision, focus, [], self.catalog)
                self.assertEqual(expected, guide['example_id'])
                self.assertEqual(branch['basis'], guide['basis']['id'])
                self.assertNotEqual(guide['illustration'], branch['reply'])

    def test_new_questions_keep_the_original_scoped_boundary(self):
        for did, scope in [('D25', 'channel'), ('D28', 'physical')]:
            with self.subTest(dialogue=did):
                refusal, question = next(d['branches'] for d in self.dialogues if d['id'] == did)
                self.assertEqual(scope, refusal['facts']['refusal_scope'])
                self.assertEqual(scope, question['facts']['refusal_scope'])
                initial = select_route(refusal['facts'], catalog=self.catalog)
                later = select_route(question['facts'], catalog=self.catalog)
                self.assertTrue(initial['boundary_acknowledgement'])
                self.assertFalse(later['boundary_acknowledgement'])
                self.assertTrue(initial['current_limits'])
                self.assertTrue(set(initial['current_limits']) <= set(later['current_limits']))


if __name__ == '__main__':
    unittest.main()
