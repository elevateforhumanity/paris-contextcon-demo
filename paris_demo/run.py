import argparse
import asyncio
import json
import statistics
from pathlib import Path
from .core import LocalMemory, NoMemory, Trace, resolve, canonical, digest
from .meko import live_run

ROOT = Path(__file__).resolve().parents[1]

async def batch(tickets, memory, executor=None):
    trace = Trace()
    results = [await resolve(ticket,memory,trace,executor) for ticket in tickets]
    if not Trace.verify(trace.rows):
        raise RuntimeError('Trace chain invalid')
    return results, trace.rows

def summarize(rows):
    groups = {'all':rows,'first_time':[r for r in rows if not r['reused']],
              'repeat':[r for r in rows if r['reused']]}
    out = {}
    for name, group in groups.items():
        out[name] = {'count':len(group),'resolved':sum(r['resolved'] for r in group),
                     'diagnostic_steps':sum(r['diagnostic_steps'] for r in group),
                     'mean_elapsed_ms':round(statistics.mean(r['elapsed_ms'] for r in group),4) if group else None,
                     'model_tokens':sum(r['model_tokens'] for r in group) if group and all(r['model_tokens'] is not None for r in group) else None,
                     'model_calls':sum(r['model_calls'] for r in group)}
    return out

async def main(args):
    tickets = json.loads((ROOT/'data/tickets.json').read_text())
    out = Path(args.output)
    out.mkdir(parents=True,exist_ok=False)
    executor = None
    if args.executor == 'model':
        from .model import OpenAIRepairExecutor
        executor = OpenAIRepairExecutor()
    baseline, bt = await batch(tickets, NoMemory(), executor)
    async def compare(memory):
        learned, lt = await batch(tickets,memory,executor)
        report = {'backend':memory.name,'agent_mode':executor.name if executor else 'deterministic-tool-policy',
                  'live_meko_verified':memory.name == 'meko-live',
                  'submission_ready':False,
                  'technical_acceptance_passed':memory.name == 'meko-live' and executor is not None and all(r['resolved'] for r in learned) and sum(r['reused'] for r in learned)>0,
                  'model_inference_verified':executor is not None,
                  'dataset_sha256':digest(tickets),'ticket_count':len(tickets),
                  'baseline':summarize(baseline),'shared_context':summarize(learned),
                  'diagnostic_step_reduction':round(1-sum(r['diagnostic_steps'] for r in learned)/sum(r['diagnostic_steps'] for r in baseline),6),
                  'cross_agent_reuses':sum(r['reused'] for r in learned),
                  'limitations':['Model tokens are provider usage only in model mode; cost is unmeasured.',
                    'Elapsed times are wall-clock measurements of this synthetic harness, not customer support SLAs.',
                    'Local contract double is not a qualifying Meko integration.',
                    'Behavioral checks operate on a small simulated application, not a browser or production system.']}
        for name,value in [('baseline.json',baseline),('shared.json',learned),
                           ('baseline-trace.json',bt),('shared-trace.json',lt),('report.json',report)]:
            (out/name).write_text(json.dumps(value,indent=2)+'\n')
        if hasattr(memory,'rpc_evidence'):
            (out/'meko-rpc-receipts.json').write_text(json.dumps(memory.rpc_evidence,indent=2)+'\n')
        print(json.dumps(report,indent=2))
        return report
    if args.backend == 'meko':
        await live_run(compare,args.run_id)
    else:
        await compare(LocalMemory())

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--backend',choices=['local','meko'],default='local')
    p.add_argument('--output',required=True)
    p.add_argument('--executor',choices=['deterministic','model'],default='deterministic')
    p.add_argument('--run-id',default='contextcon-synthetic-demo')
    args = p.parse_args()
    try:
        asyncio.run(main(args))
    except Exception as error:
        # Never echo provider response bodies, keys, request headers, or exception contents.
        print('Run stopped safely ('+type(error).__name__+'). Check private configuration and required tool schemas.')
        raise SystemExit(1)
