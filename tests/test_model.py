import unittest
from unittest.mock import patch
from paris_demo.core import LocalMemory, Trace, resolve
from test_demo import ticket
from paris_demo.model import OpenAIRepairExecutor

class ModelSeamTests(unittest.IsolatedAsyncioTestCase):
    async def test_model_decision_and_usage_in_evidence(self):
        class Executor:
            async def decide(self,ticket,proposed,reused):
                return {'model':'test-double-not-live','field':proposed['field'],
                        'explanation':'Synthetic test decision.',
                        'usage':{'prompt_tokens':10,'completion_tokens':5,'total_tokens':15}}
        trace=Trace()
        result=await resolve(ticket(),LocalMemory(),trace,Executor())
        self.assertEqual(result['model_tokens'],15)
        self.assertEqual(result['model_calls'],1)
        self.assertTrue(any(r['event']=='model-decision' for r in trace.rows))

    async def test_model_refusal_prevents_apply_and_learning(self):
        class Executor:
            async def decide(self,*args): raise ValueError('Refused')
        store=LocalMemory()
        trace=Trace()
        with self.assertRaises(ValueError):
            await resolve(ticket(),store,trace,Executor())
        self.assertEqual(store.entries,{})
        self.assertFalse(any(r['event']=='apply' for r in trace.rows))

    def test_credentials_missing_never_fall_back(self):
        with patch.dict('os.environ',{},clear=True):
            with self.assertRaises(RuntimeError):
                OpenAIRepairExecutor()

class ModelHTTPTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_executor_parses_provider_usage(self):
        from unittest.mock import AsyncMock
        class Response:
            headers={'x-request-id':'synthetic-request'}
            def raise_for_status(self): pass
            def json(self):
                return {'choices':[{'message':{'content':'{"approve":true,"field":"save_endpoint","after":"v2","explanation":"The observed legacy endpoint does not persist the synthetic answer."}'}}],
                        'usage':{'prompt_tokens':80,'completion_tokens':20,'total_tokens':100}}
        client=AsyncMock()
        client.__aenter__.return_value=client
        client.post.return_value=Response()
        with patch.dict('os.environ',{'OPENAI_API_KEY':'synthetic-test-key','PARIS_DEMO_MODEL':'synthetic-test-model'}):
            executor=OpenAIRepairExecutor()
            with patch('httpx.AsyncClient',return_value=client):
                out=await executor.decide(ticket(),{'field':'save_endpoint','after':'v2'},False)
        self.assertEqual(out['usage']['total_tokens'],100)
        self.assertEqual(out['request_id'],'synthetic-request')
        self.assertNotIn('synthetic-test-key',str(out))

    async def test_real_executor_rejects_model_action_change(self):
        from unittest.mock import AsyncMock
        class Response:
            headers={}
            def raise_for_status(self): pass
            def json(self):
                return {'choices':[{'message':{'content':'{"approve":true,"field":"learner_progress","after":0,"explanation":"Unsafe change."}'}}]}
        client=AsyncMock()
        client.__aenter__.return_value=client
        client.post.return_value=Response()
        with patch.dict('os.environ',{'OPENAI_API_KEY':'synthetic-test-key','PARIS_DEMO_MODEL':'synthetic-test-model'}):
            executor=OpenAIRepairExecutor()
            with patch('httpx.AsyncClient',return_value=client):
                with self.assertRaises(ValueError):
                    await executor.decide(ticket(),{'field':'save_endpoint','after':'v2'},False)
