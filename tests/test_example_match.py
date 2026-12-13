"""Use fictional cues and public illustration IDs, never a transcript."""
import copy
import itertools
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from example_match import find_example, load_index, validate_index
from knowledge import KnowledgeCatalog
from reply_examples import KIND, load_examples, pick_example
from route import select_route

VERIFIED = {'speaker_verified': True, 'text_legible': True, 'latest_sender': 'other'}
QUESTION = {'function': 'question'}
BANTER = {'function': 'banter', 'reciprocity': 'mutual'}


class ExampleMatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = KnowledgeCatalog()
        cls.rows = load_examples(ROOT)
        cls.entries = load_index(ROOT)

    def pick(self, facts, focus, *constraints, used=(), media='unknown'):
        decision = select_route(VERIFIED | facts, catalog=self.catalog)
        before = copy.deepcopy(decision)
        guide = pick_example(decision, focus, constraints, self.catalog,
                             used_variants=used, media=media)
        self.assertEqual(before, decision)
        self.assertEqual(guide['kind'], KIND)
        self.assertEqual('illustration' in guide, 'variant_id' in guide)
        return guide

    def test_matching_uses_words_and_pairs_in_any_order(self):
        for facts, cue, eid, rule in [
            (QUESTION, '周末有没有空，你呢？', 'E024', 'paired_cues'),
            (QUESTION, '你呢？一般去哪玩，周末', 'E022', 'paired_cues'),
            (QUESTION, '问平常是做啥的呀', 'E023', 'paired_cues'),
            (QUESTION, '平时做什么工作', 'E023', 'phrase'),
            (QUESTION, '你呢，前面聊的工作', 'E023', 'paired_cues'),
            (BANTER, '她拿时差调侃我刚醒', 'E033', 'paired_cues'),
            (BANTER, '她调侃我，说我嘴还挺甜的', 'E035', 'paired_cues'),
            ({'function': 'opening'}, '刚匹配，想用视频打招呼', 'E002', 'paired_cues'),
            ({'goal': 'appreciate'}, '视频里回头笑，夸气质', 'E008', 'paired_cues'),
            ({'function': 'distress'}, '改稿好累，只想吐槽，别给建议', 'E043', 'paired_cues'),
            ({'function': 'sharing'}, '旅行 共同爱好逛菜市场', 'E017', 'paired_cues'),
            ({'function': 'post_date'}, '刚刚约会完 报平安到家', 'E070', 'paired_cues'),
            ({'function': 'good_news'}, '终于考完啦', 'E047', 'phrase'),
            (QUESTION, '  问 工 作？', 'E023', 'exact_topic'),
        ]:
            with self.subTest(cue=cue):
                guide = self.pick(facts, cue)
                self.assertEqual((eid, rule), (guide['example_id'], guide['reason']))
                self.assertEqual(guide['match'], 'topic')
                self.assertEqual(guide['variant_id'], eid + '.reply')

    def test_every_configured_cue_and_both_pair_orders_reach_their_example(self):
        # Isolate lexical conflicts. test_reply_examples covers real route reachability.
        defaults = json.loads((ROOT / 'system/router.json').read_text(encoding='utf-8'))['defaults']
        for row in self.rows:
            decision = {'route_id': row['route'], 'primary_method': {'id': row['method']},
                        'draft_context': defaults | row.get('when', {})}
            entry = self.entries[row['id']]
            hints = list(entry['cues'])
            for pair in entry.get('together', []):
                for one, two in itertools.product(*pair):
                    hints.extend((one + two, two + one))
            for hint in hints:
                with self.subTest(eid=row['id'], hint=hint):
                    match, _, _ = find_example(decision, self.rows, self.entries,
                                               '想聊' + hint, 'unknown')
                    self.assertEqual((match or {}).get('id'), row['id'])

    def test_misses_and_conflicts_never_keep_an_unrelated_scene(self):
        for facts, cue, reason in [
            (QUESTION, '你呢，喜欢什么颜色', 'no_match'),
            (QUESTION, '问工作，也问周末有没有空', 'ambiguous'),
            (QUESTION, '问时间 问工作', 'ambiguous'),
            (QUESTION, '没空又问', 'no_match'),  # would require a verified rejection
            (BANTER, '一起逛街散步', 'no_match'),
            (BANTER, '刚起晚，嘴甜', 'ambiguous'),
            (BANTER, '  🙃？！', 'no_match'),
            ({'function': 'opening'}, '视频开场 照片开场', 'ambiguous'),
        ]:
            with self.subTest(cue=cue):
                guide = self.pick(facts, cue)
                self.assertEqual((reason, 'route_only'), (guide['reason'], guide['match']))
                self.assertFalse({'illustration', 'example_id', 'variant_id', 'source_move'} & guide.keys())
                self.assertNotRegex(str(guide), '旧书店|猫|上班|审稿人')
                self.assertTrue(guide['move'])
                self.assertTrue(guide['basis']['id'].startswith('M'))

    def test_verified_conditions_take_priority_without_supplying_new_facts(self):
        confirmed = self.pick(QUESTION | {'invitation': 'cancelled_without_repair'}, '你呢')
        self.assertEqual(('E026', 'verified_context'),
                         (confirmed['example_id'], confirmed['reason']))
        self.assertNotIn('illustration', self.pick(
            QUESTION | {'invitation': 'cancelled_without_repair'}, '不相关主题'))
        accepted = {'function': 'logistics', 'invitation': 'accepted'}
        self.assertEqual('E060', self.pick(accepted, '得先去取快递')['example_id'])
        self.assertEqual('ambiguous', self.pick(accepted, '先办事 地点没定')['reason'])
        self.assertEqual('no_match', self.pick(accepted, '天气')['reason'])

    def test_default_is_an_exercise_and_input_is_not_echoed(self):
        default = self.pick(BANTER, '')
        self.assertEqual('default_practice', default['reason'])
        self.assertIn('虚构', default['instruction'])
        guide = self.pick(BANTER, '匿名测试代号XYZ时差')
        self.assertNotIn('XYZ', json.dumps(guide, ensure_ascii=False))
        self.assertEqual('E033', guide['example_id'])
        source = guide['basis']
        self.assertTrue(guide['source_move'])
        resolved = self.catalog.resolve({k: source[k] for k in ('path', 'heading')})
        self.assertEqual(source['line'], resolved['line'])
        self.assertEqual(source['end_line'], resolved['end_line'])

    def test_media_filters_apply_to_the_whole_example_and_to_individual_lines(self):
        intro = {'function': 'opening'}
        praise = {'goal': 'appreciate'}
        for facts, cue, media in [
            (intro, '视频开场', 'muted'),
            (intro, '静音弹唱', 'video'),
            (praise, '夸视频', 'photo'),
            (praise, '只有封面想夸视频', 'unknown'),
            (praise, '夸气质', 'cover'),
            (praise, '夸照片', 'unavailable'),
        ]:
            with self.subTest(cue=cue, media=media):
                guide = self.pick(facts, cue, media=media)
                self.assertEqual('media_limit', guide['reason'])
                self.assertNotIn('illustration', guide)
                self.assertNotRegex(str(guide), '和声|回头笑|接得真自然')
        self.assertEqual('E008', self.pick(praise, '夸视频', media='muted')['example_id'])
        self.assertEqual('E007', self.pick(praise, '夸穿搭', media='cover')['example_id'])
        self.assertNotIn('illustration', self.pick(
            {'function': 'sharing'}, '发照片', 'different', media='photo'))
        self.assertNotIn('illustration', self.pick(intro, '', media='cover'))
        with self.assertRaises(ValueError):
            self.pick(intro, '', media='arbitrary')

    def test_turn_history_reuses_an_angle_only_once(self):
        seen = []
        lines = set()
        for key in ['reply', 'alternate', 'literal']:
            guide = self.pick(BANTER, '时差' if not seen else '', used=seen)
            self.assertEqual('E033.' + key, guide['variant_id'])
            self.assertNotIn(guide['illustration'], lines)
            lines.add(guide['illustration'])
            seen.append(guide['variant_id'])
        self.assertNotIn('illustration', self.pick(BANTER, '时差', 'different', used=seen))
        self.assertNotIn('illustration', self.pick(QUESTION, '', used=seen))
        self.assertNotIn('illustration', self.pick(
            {'function': 'sharing', 'shared_callback_available': True}, '饼干', 'plain',
            used=['E029.alternate']))  # E029.literal shares its text with alternate

    def test_intersect_all_style_constraints(self):
        line = self.pick(BANTER, '嘴甜', 'shorter', 'no_question', 'different',
                         'plain', used=['E035.reply'])
        self.assertEqual('E035.literal', line['variant_id'])
        self.assertNotIn('illustration', self.pick(
            BANTER, '嘴甜', 'shorter', used=['E035.literal']))
        self.assertNotIn('illustration', self.pick(
            BANTER, '嘴甜', 'no_teasing', used=['E035.literal']))
        self.assertEqual('E016.literal', self.pick(
            {'function': 'sharing'}, '追剧', 'no_question')['variant_id'])
        self.assertEqual('E003.alternate', self.pick(
            {'function': 'opening'}, '照片开场', 'no_question')['variant_id'])
        self.assertNotIn('illustration', self.pick(
            {'function': 'opening'}, '视频开场', 'different', 'no_question'))

    def test_invalid_history_is_rejected_without_echo(self):
        for invalid in ['E032.reply', [None], ['E999.reply'], ['E001.alternate'],
                        ['E032.reply'] * 2, ['private-draft'], ['E032.reply'] * 4,
                        ['E032.reply', 'E033.reply']]:
            with self.subTest(value=invalid), self.assertRaises(ValueError) as raised:
                self.pick(BANTER, '审稿', used=invalid)
            self.assertNotIn('private-draft', str(raised.exception))

    def test_index_validation_checks_ids_phrases_scopes_and_targets(self):
        validate_index(self.rows, self.entries)
        with self.assertRaises(ValueError):
            validate_index(self.rows[::-1], self.entries)
        for change in [{'topic': '错位'}, {'cues': []}, {'cues': ['重复', '重复']},
                       {'together': [[['单边']]]}, {'refines': ['E023']}, {'needs': 'x'},
                       {'refines': ['E002']},  # creates a cycle with E002 -> E001
                       {'sound_variant': 'alternate'}, {'implicit_question': 'literal'},
                       {'raw_text': 'x'}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_index(self.rows, self.entries | {'E001': self.entries['E001'] | change})


if __name__ == '__main__':
    unittest.main()
