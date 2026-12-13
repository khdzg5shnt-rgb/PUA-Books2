"""End-to-end regression tests. No chat logs, external APIs or user identifiers."""
import json
import subprocess
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from books2 import practice
from build_workbench import read_config, render_html, sync, VERSION
from coach import build_brief
from delivery import outcome
from knowledge import KnowledgeCatalog
from route import select_route

VERIFIED = {'speaker_verified':True,'text_legible':True}
QUESTION = VERIFIED | {'latest_sender':'other','function':'question'}


def incoming(i,**kwargs):
    return {'id':i,'sender':'other',**kwargs}


def sent(i):
    return {'id':i,'sender':'user'}


class Timeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = KnowledgeCatalog()

    def decide(self,*events,**fields):
        return select_route(VERIFIED | {'events':list(events)} | fields,catalog=self.catalog)

    def test_current_request_has_last_update_but_not_old_question(self):
        result = self.decide(incoming(13,function='question',invitation='settled'),
                             sent(9),incoming(8,function='question'),
                             incoming(3,function='logistics',invitation='cancelled_without_repair'),
                             reply_to_id=8)
        self.assertEqual(result['timeline']['pending_ids'],[8])
        self.assertEqual(result['timeline']['plan']['id'],3)
        self.assertEqual(result['route_id'],'R18')
        self.assertEqual(result['draft_context']['invitation'],'cancelled_without_repair')
        self.assertEqual(result['screen_window']['last_id'],3)

    def test_sticky_boundaries_follow_one_case_across_rounds(self):
        events = [incoming(8,limit='channel'),sent(1),incoming(6,limit='topic'),
                  incoming(3,function='question',current_scope_relation='different')]
        result = self.decide(*events)
        self.assertEqual(result['route_id'],'R18')
        self.assertEqual([x['scope'] for x in result['timeline']['limits']],['channel','topic'])
        self.assertGreaterEqual(len(result['current_limits']),2)
        changed = self.decide(*events,sent(11),incoming(2,reopen='topic',function='sharing'))
        self.assertEqual(changed['timeline']['limits'],[{'scope':'channel','id':8}])

    def test_explicit_stop_cannot_be_reopened_or_inferred_away(self):
        events = [incoming(1,limit='contact'),sent(2),incoming(3,function='question')]
        self.assertEqual(self.decide(*events)['action'],'stop')
        with self.assertRaises(ValueError):
            self.decide(*events,incoming(4,reopen='contact'))

    def test_old_appointment_cannot_become_a_new_proposal(self):
        result = self.decide(incoming(1,invitation='alternative'),sent(2),
                             incoming(3,function='banter'),reciprocity='mutual')
        self.assertEqual(result['route_id'],'R24')
        self.assertEqual(result['timeline']['plan']['id'],1)

    def test_preserve_all_limits_when_checking_a_conflicting_arrangement(self):
        result = self.decide(incoming(1,limit='channel'),incoming(2,limit='activity'),sent(3),
                             incoming(4,invitation='accepted',function='logistics'))
        self.assertEqual(result['route_id'],'R00S')
        self.assertTrue(any('联系方式' in x for x in result['current_limits']))

    def test_old_resolutions_do_not_contaminate_next_round(self):
        events = [incoming(2,function='advice_request'),incoming(1,resolves=[2],function='closing')]
        self.assertEqual(self.decide(*events)['timeline']['pending_ids'],[])
        events += [sent(3),incoming(6,function='question')]
        self.assertEqual(self.decide(*events)['timeline']['pending_ids'],[6])
        with self.assertRaises(ValueError):
            self.decide(*events,incoming(7,resolves=[2]))

    def test_invalid_events_and_contradictory_inputs(self):
        for events in [[],[sent(3),sent(3)],[sent(1)|{'reopen':'topic'}],
                       [sent(3)|{'function':'question'}],[incoming(1,limit='madeup')],
                       [incoming(1,reopen='topic')],[incoming(True)],[incoming(2,text='fake')],
                       [incoming(2,limit='topic',reopen='channel')],[incoming(3,resolves=[4])],
                       [incoming(1,invitation='none')],[{'id':1,'sender':'unknown'}]]:
            with self.subTest(events=events),self.assertRaises(ValueError):
                self.decide(*events)
        for key in ('latest_sender','function','screen_links','invitation','refusal_scope'):
            with self.assertRaises(ValueError):
                self.decide(sent(1),**{key:'unknown'})

    def test_missing_tail_is_never_a_known_request(self):
        result = self.decide(incoming(2,function='question'),turn_gap='missing')
        self.assertEqual(result['action'],'clarify')
        self.assertIsNone(result['timeline']['pending_ids'])

    def test_user_sent_while_waiting_never_drafts_for_either_plan(self):
        for status in ('accepted','settled','will_update','alternative'):
            self.assertEqual(self.decide(incoming(8,invitation=status),sent(7))['action'],'hold')


class LocalUse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=KnowledgeCatalog()
    def get(self,req,**kwargs):
        return outcome(req,root=ROOT,catalog=self.catalog,**kwargs)
    def test_previous_question_beats_generic_focus(self):
        for topic,idx in [('availability','E024'),('work','E023'),('preference','E022')]:
            r = self.get({'facts':QUESTION,'focus':'你呢？','context':{'previous_question':topic}})[0]
            self.assertEqual(r['teaching_example']['example_id'],idx)
        for c in (None,{'previous_question':'private'}, {'media':[]},{'text':'x'}):
            with self.assertRaises(ValueError):
                self.get({'facts':QUESTION,'context':c})

    def test_grounded_material_only(self):
        req = read_config(ROOT,'EXAMPLE_TIMELINE')
        out = self.get(req)[1]
        self.assertEqual(out,{'kind':'draft','text':'周六得加班，周日倒是空着。'})
        req.pop('material')
        self.assertEqual(self.get(req)[1]['kind'],'guide')
        self.assertNotIn('周日得上班',self.get(req)[1]['text'])

    def test_revision_does_not_replay_same_material(self):
        req=read_config(ROOT,'EXAMPLE_TIMELINE')
        req['revision']={'draft_state':'unsent','requested':['different'],
                         'turn_anchor':req['material']['turn_anchor']}
        out=self.get(req)[1]
        self.assertEqual(out['kind'],'guide')
        self.assertNotIn('周六得加班',out['text'])
        req['revision']['requested']=['shorter']
        self.assertEqual(self.get(req)[1]['text'],'周六得加班。')

    def test_context_and_material_cannot_follow_another_case(self):
        req = {'cases':{'a':QUESTION,'b':QUESTION},'case_key':'a',
               'context':{'case_key':'a','previous_question':'work'}}
        with self.assertRaises(ValueError):
            self.get(req,case_key='b')
        req.pop('context')
        req['material']={'case_key':'a','verified':True,'answer':'做展陈'}
        self.assertEqual(self.get(req)[1]['text'],'做展陈。')
        with self.assertRaises(ValueError):
            self.get(req,case_key='b')

    def test_reject_outdated_anchors_and_unverified_fragments(self):
        for change in [{'turn_anchor':{'last_id':4,'reply_to_id':3}},
                       {'turn_anchor':{'last_id':3,'reply_to_id':True}},
                       {'verified':1},{'detail':'\n'},{'answer':'x'*61},{'detail':{}},
                       {'unexpected':'x'}]:
            req = read_config(ROOT,'EXAMPLE_TIMELINE')
            req['material'].update(change)
            with self.subTest(change=change),self.assertRaises(ValueError):
                self.get(req)

    def test_only_answer_the_known_portion_of_a_compound_turn(self):
        req = read_config(ROOT,'EXAMPLE_TIMELINE')
        req['facts']['events'].insert(2,incoming(4,function='question'))
        self.assertEqual(self.get(req)[1]['kind'],'guide')

    def test_direct_workflow_plus_review_and_hold(self):
        for name,outcome_kind in [('EXAMPLE_MEDIA','draft'),('EXAMPLE_HOLD','hold')]:
            req = read_config(ROOT,name)
            self.assertEqual(self.get(req)[1]['kind'],outcome_kind)
        for task in ('analysis','meaning','review','training'):
            brief,out = self.get({'facts':QUESTION,'task':task})
            self.assertNotIn('teaching_example',brief)
            self.assertEqual(out['kind'],task)
            if task=='training':
                self.assertIn(brief['practice']['criterion'],out['text'])
            if task=='review':
                self.assertIn('不能认定',out['text'])

    def test_media_insufficient(self):
        req = read_config(ROOT,'EXAMPLE_MEDIA')
        for scope in ('cover','unavailable','photo','unknown'):
            req['context']['media']=scope
            self.assertEqual(self.get(req)[1]['kind'],'guide')
        req['context']['media']='muted'
        req['material']['reaction']='你声音真好听'
        self.assertEqual(self.get(req)[1]['kind'],'guide')

    def test_wait_and_stop_overrule_old_material(self):
        for name,fields in [('hold',{'latest_sender':'user'}),('stop',{'refusal_scope':'contact'}),
                            ('clarify',{'text_legible':False})]:
            brief,out=self.get({'facts':QUESTION|fields,'material':{'answer':'SIMULATED_PRIVATE'}})
            self.assertEqual(out['kind'],name)
            self.assertNotIn('SIMULATED_PRIVATE',json.dumps([brief,out]))

    def test_available_time_must_be_verified(self):
        f=VERIFIED|{'latest_sender':'other','function':'logistics','invitation':'alternative'}
        req={'facts':f,'material':{'verified':True,'time':'周日'}}
        self.assertEqual(self.get(req)[1]['kind'],'guide')
        f['user_availability_known']=True
        self.assertEqual(self.get(req)[1]['text'],'周日我可以。')

    def test_used_variants_belong_to_one_anchor(self):
        req={'facts':VERIFIED|{'events':[incoming(5,function='banter')],'reciprocity':'mutual'},
             'revision':{'draft_state':'unsent','requested':['different'],
                         'turn_anchor':{'last_id':5,'reply_to_id':5},'used_variants':['E032.reply']}}
        self.assertEqual(self.get(req)[0]['teaching_example']['variant_id'],'E032.alternate')
        req['facts']['events'].append(sent(8))
        self.assertFalse(self.get(req)[0]['draft_revision']['applied'])
        self.assertEqual(self.get(req)[1]['kind'],'hold')
        req['revision']['used_variants']=['E032.reply','E033.reply']
        with self.assertRaises(ValueError):
            self.get(req)

    def test_candidate_no_echo_and_implicit_question(self):
        request={'facts':QUESTION,'candidate':'SYNTHETIC_PRIVATE吗',
                 'revision':{'requested':['no_question'],'draft_state':'unsent'}}
        brief,out = self.get(request)
        self.assertTrue(brief['candidate_check']['review_notes'])
        self.assertNotIn('SYNTHETIC_PRIVATE',json.dumps([brief,out]))

    def test_cli_stdin_and_malformed_request(self):
        command=[sys.executable,str(ROOT/'scripts/books2.py'),'run']
        for data in ('{"facts":{},"facts":{},"secret":"PRIVATE_MARKER"}',
                     '{"facts":{"events":[{"text":"PRIVATE_MARKER"}]}}'):
            run = subprocess.run(command,input=data,capture_output=True,text=True)
            self.assertEqual(run.returncode,2)
            self.assertNotIn('PRIVATE_MARKER',run.stderr+run.stdout)
        run=subprocess.run(command,input=json.dumps(read_config(ROOT,'EXAMPLE_TIMELINE')),
                           capture_output=True,text=True,check=True)
        self.assertEqual(run.stdout.strip(),'周六得加班，周日倒是空着。')

    def test_generated_html_is_deterministic_and_treats_text_as_data(self):
        self.assertFalse(sync(ROOT))
        html=render_html(ROOT,{'value':'</script><script>alert(1)</script>'})
        self.assertNotIn('</script><script>alert(1)</script>',html)
        self.assertIn('connect-src',html)
        self.assertNotIn('localStorage',html)

    def test_dialogue_stage_does_not_disclose_answer_early(self):
        self.assertNotIn('我得等到八点才能走',practice('D07',2,False))
        self.assertIn('我得等到八点才能走',practice('D07',2,True))
        self.assertIn('D07',practice(None,1,False))
        self.assertEqual(VERSION,'2.0.0')


if __name__=='__main__':
    unittest.main()
