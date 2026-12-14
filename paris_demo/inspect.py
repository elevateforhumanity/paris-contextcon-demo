"""Offline evidence inspection with no services or credentials."""
import json
import sys
from pathlib import Path
from .core import Trace

def main():
    folder=Path(sys.argv[1])
    report=json.loads((folder/'report.json').read_text())
    rows=json.loads((folder/'shared-trace.json').read_text())
    baseline=json.loads((folder/'baseline.json').read_text())
    shared=json.loads((folder/'shared.json').read_text())
    if not Trace.verify(rows):
        raise SystemExit('FAIL: altered trace')
    if [x['ticket'] for x in baseline] != [x['ticket'] for x in shared]:
        raise SystemExit('FAIL: unequal workloads')
    first={r['ticket']:r for r in shared if not r['reused']}
    for row in shared:
        if row['reused']:
            if row['source_ticket'] not in first or not first[row['source_ticket']]['resolved']:
                raise SystemExit('FAIL: missing verified origin')
    print('Trace integrity: PASS (hash chain, not a signature)')
    print('Workload:',len(shared),'tickets')
    print('Backend:',report['backend'])
    print('Mode:',report['agent_mode'])
    print('Meko verified:',report['live_meko_verified'])
    print('Model verified:',report.get('model_inference_verified',False))
    print('Cross-agent reuses:',report['cross_agent_reuses'])
    print('Diagnostic probes:',sum(x['diagnostic_steps'] for x in baseline),'->',sum(x['diagnostic_steps'] for x in shared))
    print('Submission ready:',report.get('submission_ready',False))

if __name__=='__main__':main()
