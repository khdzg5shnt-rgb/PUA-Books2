"""Fictional test inputs for the single post-decision illustration."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from coach import build_brief
from knowledge import KnowledgeCatalog, citation_headings
from reply_examples import (KIND, PAGE, basis_for, load_examples,
                            pick_example, render_examples)
from route import select_route

VERIFIED = {'speaker_verified': True, 'text_legible': True, 'latest_sender': 'other'}
BANTER = VERIFIED | {'function': 'banter', 'reciprocity': 'mutual'}


def read(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def revise(*constraints):
    return {'draft_state': 'unsent', 'requested': list(constraints)}


class ReplyExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = KnowledgeCatalog()
        cls.router = read('system/router.json')
        cls.bank = load_examples(ROOT)
        cls.scenarios = read('tests/synthetic_scenarios.json')

    def test_exact_citations_across_all_eighteen_notes(self):
        cases = set()
        for method in self.catalog.methods.values():
            for ref in method['sources']:
                path = ref['path']
                if path.startswith('knowledge/cases/'):
                    labels = citation_headings(ref, self.catalog.sections(path))
                    self.assertEqual(1, len(labels), path)
                    self.catalog.resolve({'path': path, 'heading': labels[0]})
                    cases.add(Path(path).name[:3])
        self.assertEqual({f'C{i:02d}' for i in range(1, 19)}, cases)

    def test_rendered_page_and_required_defaults(self):
        self.assertEqual((ROOT / PAGE).read_text(encoding='utf-8'),
                         render_examples(self.catalog, self.router))
        without_group = [r for r in self.bank if r['route'] != 'R25']
        with patch('reply_examples.load_examples', return_value=without_group):
            with self.assertRaises(ValueError):
                render_examples(self.catalog, self.router)

    def test_all_rows_reachable_and_only_use_local_verified_conditions(self):
        for row in self.bank:
            with self.subTest(topic=row['topics'][0]):
                # Exercise the real normalizer and router, including the invitation variants.
                for sc in self.scenarios:
                    if sc['expect_route'] != row['route'] or 'screens' in sc['facts']:
                        continue
                    decision = select_route(sc['facts'] | row.get('when', {}), catalog=self.catalog)
                    if decision['route_id'] == row['route'] and pick_example(
                            decision, row['topics'][0], [], self.catalog)['context'] == row['context']:
                        break
                else:
                    self.fail('No eligible routed decision for ' + row['topics'][0])
                for tag in row['topics']:
                    got = pick_example(decision, tag, [], self.catalog)
                    self.assertEqual('topic', got['match'])
                    self.assertEqual(row['context'], got['context'])
                    self.assertEqual(row['reply'], got.get('illustration'))
                    self.assertEqual(row.get('source_move'), got.get('source_move'))
                other = pick_example(decision, row['topics'][0], ['different'], self.catalog)
                self.assertEqual(row.get('alternate'), other.get('illustration'))
                plain = pick_example(decision, row['topics'][0], ['plain'], self.catalog)
                if row.get('playful'):
                    self.assertEqual(row['literal'], plain['illustration'])

    def test_invalid_scope_or_missing_source_explanation_rejected(self):
        row = next(r for r in self.bank if 'source_move' in r)
        with self.assertRaises(ValueError):
            basis_for(row | {'basis': 'C99'}, self.catalog)
        for bad in [row | {'route': 'R04'}, row | {'when': {'raw_text': 'x'}},
                    row | {'when': {'user_availability_known': 'false'}},
                    row | {'alternate': row['reply']}, row | {'reply': '？再问？'},
                    {k: v for k, v in row.items() if k != 'source_move'}]:
            with self.subTest(change=bad), patch('reply_examples.load_examples', return_value=[bad] + self.bank):
                with self.assertRaises(ValueError):
                    render_examples(self.catalog, self.router)

    def test_existing_scenarios_only_reply_drafts_receive_examples(self):
        seen = set()
        for case in self.scenarios:
            with self.subTest(scenario=case['id']):
                result = build_brief({'facts': case['facts']})
                self.assertEqual(case['expect_route'], result['decision']['route_id'])
                self.assertEqual(case['expect_action'], result['decision']['action'])
                if case['expect_action'] == 'draft':
                    seen.add(case['expect_route'])
                    self.assertEqual(KIND, result['teaching_example']['kind'])
                    self.assertEqual(1, result['output_contract']['max_candidates'])
                    if result['output_contract']['max_questions'] == 0:
                        self.assertNotRegex(result['teaching_example'].get('illustration', ''), r'[?？]')
                else:
                    self.assertNotIn('teaching_example', result)
        self.assertEqual({r['id'] for r in self.router['routes'] if r['action'] == 'draft'}, seen)

    def test_other_tasks_and_unanswered_turn_do_not_get_examples(self):
        for task in ['meaning', 'analysis', 'review', 'training']:
            result = build_brief({'task': task, 'facts': BANTER, 'focus': '双向接梗'})
            self.assertNotIn('teaching_example', result)
        result = build_brief({'facts': BANTER | {'latest_sender': 'user'}, 'focus': '双向接梗',
                              'revision': revise('different')})
        self.assertEqual('hold', result['decision']['action'])
        self.assertNotIn('teaching_example', result)

    def test_same_word_different_prior_turn(self):
        facts = VERIFIED | {'function': 'question'}
        a, b = [build_brief({'facts': facts, 'focus': topic}) for topic in ['你呢', '问时间']]
        self.assertEqual(a['decision'], b['decision'])
        self.assertIn('旧书店', a['teaching_example']['illustration'])
        self.assertIn('上班', b['teaching_example']['illustration'])
        self.assertNotEqual(a['teaching_example']['basis'], b['teaching_example']['basis'])

    def test_opening_and_video_compliment_are_distinct(self):
        for sender in ('none', 'other'):
            a = build_brief({'facts': VERIFIED | {'latest_sender': sender, 'function': 'opening'},
                             'focus': '视频开场'})
            self.assertEqual('视频开场', a['teaching_example']['topic'])
        b = build_brief({'facts': VERIFIED | {'goal': 'appreciate'}, 'focus': '夸视频'})
        self.assertEqual('夸视频', b['teaching_example']['topic'])
        self.assertNotEqual(a['decision']['route_id'], b['decision']['route_id'])

    def test_same_draft_one_alternate_or_plain_and_no_question(self):
        request = read('system/EXAMPLE_CASE_REPLY.json')
        base = build_brief({'facts': BANTER})['teaching_example']
        revised = build_brief(request)
        self.assertEqual('C07', base['basis']['id'])
        self.assertEqual(0, revised['output_contract']['max_questions'])
        self.assertIn('审稿人', revised['teaching_example']['illustration'])
        self.assertNotEqual(base['illustration'], revised['teaching_example']['illustration'])
        plain = build_brief(request | {'revision': revise('no_teasing')})['teaching_example']
        self.assertNotIn('审稿人', plain['illustration'])
        self.assertNotIn('盖章', plain['illustration'])
        a = build_brief({'facts': VERIFIED | {'function': 'sharing'}, 'focus': '旅行',
                         'revision': revise('no_question')})
        self.assertNotRegex(a['teaching_example']['illustration'], '[?？]')
        b = build_brief({'facts': VERIFIED | {'function': 'question'}, 'focus': '你呢',
                         'revision': revise('shorter')})
        self.assertEqual('我周末经常去逛旧书店。', b['teaching_example']['illustration'])

    def test_changed_plan_and_old_revision_cannot_be_restored_by_focus(self):
        screens = [[{'id': 1, 'sender': 'user'},
                    {'id': 2, 'sender': 'other', 'facts': {'function': 'question'}},
                    {'id': 3, 'sender': 'other', 'facts': {'function': 'logistics',
                                               'invitation': 'cancelled_without_repair'}}]]
        facts = {'speaker_verified': True, 'text_legible': True, 'screens': screens,
                 'reply_to_id': 2, 'invitation': 'settled'}
        r = build_brief({'facts': facts, 'focus': '你呢',
                         'revision': revise('different') | {'turn_anchor': {'last_id': 2, 'reply_to_id': 2}}})
        self.assertFalse(r['draft_revision']['applied'])
        self.assertEqual('拒约后提问', r['teaching_example']['topic'])
        self.assertEqual('展到这个月底。', r['teaching_example']['illustration'])

    def test_user_availability_and_urgent_task_override_a_topic(self):
        a = VERIFIED | {'invitation': 'alternative', 'function': 'logistics'}
        for known in (False, True):
            r = build_brief({'facts': a | {'user_availability_known': known}, 'focus': '能赴约'})
            self.assertEqual(known, '周五中午可以' in r['teaching_example']['illustration'])
        u = VERIFIED | {'urgent_practical_need': True, 'repair_needed': True}
        r = build_brief({'facts': u, 'focus': '需要纠错'})
        self.assertEqual('急事', r['teaching_example']['topic'])

    def test_there_is_no_cross_case_or_cross_method_transfer(self):
        cases = {'a': BANTER, 'b': VERIFIED | {'function': 'correction'}}
        b = build_brief({'cases': cases, 'case_key': 'b', 'focus': '双向接梗'})
        self.assertEqual('M20', b['primary_method']['id'])
        self.assertEqual('route_only', b['teaching_example']['match'])
        self.assertEqual('事实纠正', b['teaching_example']['topic'])
        with self.assertRaises(ValueError):
            build_brief({'cases': cases, 'case_key': 'b',
                         'revision': revise('different') | {'case_key': 'a'}})


if __name__ == '__main__':
    unittest.main()
