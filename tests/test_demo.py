import copy
import json
import unittest
from dataclasses import asdict, replace
from pathlib import Path
from paris_demo.core import (SCOPE, POLICIES, Solution, Sandbox, Trace, LocalMemory,
                             NoMemory, resolve, digest)
from paris_demo.meko import MARKER, MekoMemory, select_solution
from paris_demo.run import batch

ROOT = Path(__file__).resolve().parents[1]

def ticket(service='workbook',ordinal=0):
    _,field,bad,_ = next(p for p in POLICIES if p[0] == service)
    return {'id':f'TEST-{ordinal}','ordinal':ordinal,'message':'Synthetic issue',
            'state':{'service':service,field:bad,'learner_progress':73}}

def solution():
    return Solution('paris-solution-v1',SCOPE,'workbook','save_endpoint','legacy','v2',
                    'PARIS','ZORA','pass','a'*64,'TEST-0')

class CoreTests(unittest.IsolatedAsyncioTestCase):
    async def test_36_ticket_quality_equal_and_less_diagnosis(self):
        tickets=json.loads((ROOT/'data/tickets.json').read_text())
        baseline,_=await batch(tickets,NoMemory())
        shared,traces=await batch(tickets,LocalMemory())
        self.assertEqual(len(tickets),36)
        self.assertTrue(all(r['resolved'] for r in baseline+shared))
        self.assertEqual(sum(r['reused'] for r in shared),30)
        self.assertEqual(sum(r['diagnostic_steps'] for r in baseline),126)
        self.assertEqual(sum(r['diagnostic_steps'] for r in shared),51)
        self.assertTrue(Trace.verify(traces))
        handoffs=[r for r in traces if r['event']=='handoff']
        self.assertEqual(len(handoffs),30)
        self.assertTrue(all(r['agent']=='ELLIE' and r['details']['memory_writer']=='PARIS' for r in handoffs))

    async def test_all_roles_contribute_each_ticket(self):
        trace=Trace()
        await resolve(ticket(),LocalMemory(),trace)
        self.assertEqual({r['agent'] for r in trace.rows},{'PARIS','ELLIE','LIZZY','ZORA'})

    async def test_memory_read_is_scope_bound_and_writer_preserved(self):
        store=LocalMemory()
        await store.remember(solution())
        found,_=await store.search(SCOPE,'workbook','ELLIE-session-1')
        self.assertEqual(found.writer,'PARIS')
        self.assertIsNone((await store.search(('another-tenant','demo-owner'),'workbook','ELLIE'))[0])
        self.assertIsNone((await store.search(('contextcon-synthetic','other-user'),'workbook','ELLIE'))[0])
        with self.assertRaises(ValueError):
            await store.search(('',''),'workbook','ELLIE')

    async def test_unverified_memory_never_saved(self):
        store=LocalMemory()
        with self.assertRaises(ValueError):
            await store.remember(replace(solution(),verdict='fail'))
        self.assertEqual(store.entries,{})

    async def test_unknown_problem_escalates_without_learning(self):
        store=LocalMemory()
        t=ticket()
        t['state']['save_endpoint']='unexpected-v0'
        with self.assertRaises(ValueError):
            await resolve(t,store,Trace())
        self.assertEqual(store.entries,{})

    async def test_failing_verifier_never_learns(self):
        from unittest.mock import patch
        store=LocalMemory()
        with patch.object(Sandbox,'verify',return_value={'pass':False}):
            with self.assertRaises(ValueError):
                await resolve(ticket(),store,Trace())
        self.assertEqual(store.entries,{})

    def test_stale_precondition_refused(self):
        sandbox=Sandbox(ticket())
        sandbox.state['save_endpoint']='v2'
        with self.assertRaises(ValueError):
            sandbox.apply(solution())

    def test_memory_injection_cannot_select_arbitrary_action(self):
        malicious=replace(solution(),field='learner_progress',before=73,after=0)
        self.assertFalse(malicious.valid(SCOPE,'workbook'))
        with self.assertRaises(ValueError):
            Sandbox(ticket()).apply(malicious)

    def test_verifier_detects_collateral_change(self):
        sandbox=Sandbox(ticket())
        sandbox.apply(solution())
        sandbox.state['learner_progress']=0
        self.assertFalse(sandbox.verify()['pass'])

    def test_duplicate_checkout_event_activates_once(self):
        sandbox=Sandbox(ticket('checkout'))
        self.assertFalse(sandbox.verify()['pass'])
        sandbox.apply(replace(solution(),service='checkout',field='idempotency',before=False,after=True))
        self.assertTrue(sandbox.verify()['pass'])

    def test_trace_tampering_and_role_impersonation(self):
        trace=Trace()
        trace.add('T','ZORA','verify','verdict',{'pass':True})
        self.assertTrue(Trace.verify(trace.rows))
        trace.rows[0]['details']['pass']=False
        self.assertFalse(Trace.verify(trace.rows))
        with self.assertRaises(ValueError):
            trace.add('T','PARIS','verify','verdict',{})

class MekoParsingTests(unittest.TestCase):
    def result(self,sol=None,run='contextcon-synthetic-test'):
        return {'content':[{'type':'text','text':json.dumps({'memory':{'results':[
            {'text':MARKER+json.dumps({'run_id':run,'solution':asdict(sol or solution())})}]}})}]}

    def test_realistic_nested_search_result(self):
        found=select_solution(self.result(),SCOPE,'workbook','contextcon-synthetic-test')
        self.assertEqual(found,solution())

    def test_wrong_run_scope_and_failed_verdict_rejected(self):
        self.assertIsNone(select_solution(self.result(),SCOPE,'workbook','other-run'))
        self.assertIsNone(select_solution(self.result(),('other','user'),'workbook','contextcon-synthetic-test'))
        self.assertIsNone(select_solution(self.result(replace(solution(),verdict='fail')),
                                         SCOPE,'workbook','contextcon-synthetic-test'))

    def test_conflicting_memory_escalates(self):
        a=self.result()['content']
        b=self.result(replace(solution(),source_ticket='different'))['content']
        with self.assertRaises(RuntimeError):
            select_solution({'content':a+b},SCOPE,'workbook','contextcon-synthetic-test')

class MekoContractTests(unittest.IsolatedAsyncioTestCase):
    async def test_tool_error_fails_closed(self):
        class Error:
            isError=True
            def model_dump(self,**kwargs): return {'isError':True,'content':[]}
        class Session:
            async def call_tool(self,*args): return Error()
        schema={'type':'object','properties':{'datapack_id':{'type':'string'}},'required':['datapack_id']}
        store=MekoMemory(Session(),{'context_search':schema},'isolated-test','contextcon-synthetic-test')
        with self.assertRaises(RuntimeError):
            await store.call('context_search',{})
        self.assertEqual(store.rpc_evidence,[])

    async def test_schema_drift_cannot_drop_datapack(self):
        store=MekoMemory(None,{'context_search':{'type':'object','properties':{}}},
                         'isolated-test','contextcon-synthetic-test')
        with self.assertRaises(RuntimeError):
            await store.call('context_search',{})

    async def test_source_error_is_not_a_cache_miss(self):
        class Error:
            isError=False
            def model_dump(self,**kwargs):
                return {'structuredContent':{'memory':{'status':'failed','error':'source down'}}}
        class Session:
            async def call_tool(self,*args): return Error()
        schema={'type':'object','properties':{'datapack_id':{'type':'string'}}}
        store=MekoMemory(Session(),{'context_search':schema},'isolated-test','contextcon-synthetic-test')
        with self.assertRaises(RuntimeError):
            await store.call('context_search',{})

if __name__=='__main__':
    unittest.main()

class ObservedMekoSchemaTests(unittest.IsolatedAsyncioTestCase):
    async def test_observed_metadata_string_and_conversation_id(self):
        schemas=json.loads((ROOT/'tests/meko-observed-schemas.json').read_text())
        calls=[]
        class Result:
            isError=False
            def model_dump(self,**kwargs):
                return {'content':[{'type':'text','text':'{"id":"synthetic-conversation-id"}'}]}
        class Session:
            async def call_tool(self,name,args):
                calls.append((name,args))
                return Result()
        store=MekoMemory(Session(),schemas,'synthetic-datapack','contextcon-synthetic-test')
        receipt=await store.remember(solution())
        self.assertEqual(receipt['backend'],'meko-live')
        self.assertEqual(calls[1][1]['conversation_id'],'synthetic-conversation-id')
        self.assertIsInstance(calls[1][1]['metadata'],str)
        self.assertEqual(json.loads(calls[1][1]['metadata'])['verifier'],'ZORA')
        with self.assertRaises(RuntimeError):
            await store.remember(solution())
