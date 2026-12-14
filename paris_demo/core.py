import copy
import hashlib
import json
import time
from dataclasses import dataclass, asdict

SCOPE = ('contextcon-synthetic', 'demo-owner')
ROLES = {'repair': 'PARIS', 'check': 'ELLIE', 'produce': 'LIZZY', 'verify': 'ZORA'}
# No network, filesystem execution, production records, or arbitrary commands in actions.
POLICIES = [
    ('workbook', 'save_endpoint', 'legacy', 'v2'),
    ('checkout', 'idempotency', False, True),
    ('onboarding', 'notification_caught', False, True),
    ('portal', 'main_visible', False, True),
    ('clock', 'timezone', 'UTC', 'America/New_York'),
    ('course', 'media_ready', False, True),
]

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)

def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()

def scope_ok(scope):
    if not isinstance(scope, tuple) or len(scope) != 2 or any(not isinstance(x, str) or not x.strip() for x in scope):
        raise ValueError('Explicit tenant and user scope required')
    return scope

class Trace:
    def __init__(self):
        self.rows = []
    def add(self, ticket, agent, role, event, details):
        if ROLES.get(role) != agent:
            raise ValueError('Role ownership violation')
        row = dict(sequence=len(self.rows), ticket=ticket, agent=agent, role=role,
                   event=event, details=copy.deepcopy(details),
                   previous=self.rows[-1]['hash'] if self.rows else '0'*64)
        row['hash'] = digest(row)
        self.rows.append(row)
    @staticmethod
    def verify(rows):
        previous = '0'*64
        for i, row in enumerate(rows):
            unsigned = {k: v for k, v in row.items() if k != 'hash'}
            if row['sequence'] != i or row['previous'] != previous or digest(unsigned) != row['hash']:
                return False
            previous = row['hash']
        return True

@dataclass(frozen=True)
class Solution:
    schema: str
    scope: tuple
    service: str
    field: str
    before: object
    after: object
    writer: str
    verifier: str
    verdict: str
    evidence_hash: str
    source_ticket: str
    approval: str = 'sandbox-verifier'

    def valid(self, scope, service):
        policy = next((p for p in POLICIES if p[0] == service), None)
        return (self.schema == 'paris-solution-v1' and tuple(self.scope) == scope_ok(scope)
                and self.service == service and self.writer == 'PARIS' and self.verifier == 'ZORA'
                and self.verdict == 'pass' and self.approval in ('sandbox-verifier', 'synthetic-human-approved')
                and len(self.evidence_hash) == 64 and all(c in '0123456789abcdef' for c in self.evidence_hash)
                and policy is not None and (self.field, self.before, self.after) == policy[1:])

class LocalMemory:
    """Contract-test double; this is never represented as Meko."""
    name = 'local-contract-double'
    def __init__(self):
        self.entries = {}
    async def search(self, scope, service, reader):
        scope_ok(scope)
        return copy.deepcopy(self.entries.get((scope, service))), {'backend': self.name, 'reader': reader}
    async def remember(self, solution):
        if not solution.valid(tuple(solution.scope), solution.service):
            raise ValueError('Unverified or unsafe solution refused')
        self.entries[(tuple(solution.scope), solution.service)] = copy.deepcopy(solution)
        return {'backend': self.name, 'memory_id': digest(asdict(solution))}
    async def record(self, ticket, rows):
        return None

class NoMemory(LocalMemory):
    name = 'baseline-no-memory'
    async def search(self, scope, service, reader):
        scope_ok(scope)
        return None, {'backend': self.name, 'reader': reader}
    async def remember(self, solution):
        return {'backend': self.name, 'stored': False}

class Sandbox:
    def __init__(self, ticket):
        self.state = copy.deepcopy(ticket['state'])
        self.original = copy.deepcopy(self.state)
        self.probes = 0
    def inspect(self, field):
        self.probes += 1
        return self.state.get(field)
    def apply(self, solution):
        if not solution.valid(SCOPE, self.state['service']):
            raise ValueError('Unsafe action')
        if self.state.get(solution.field) != solution.before:
            raise ValueError('Stale precondition')
        self.state[solution.field] = solution.after
    def verify(self):
        # An independent behavioral check plus preservation of all other state.
        service = self.state['service']
        field = {'workbook':'save_endpoint','checkout':'idempotency','onboarding':'notification_caught',
                 'portal':'main_visible','clock':'timezone','course':'media_ready'}[service]
        expected = {'workbook':'v2','checkout':True,'onboarding':True,'portal':True,
                    'clock':'America/New_York','course':True}[service]
        before_other = {k:v for k,v in self.original.items() if k != field}
        after_other = {k:v for k,v in self.state.items() if k != field}
        # Exercise functional outcomes, rather than accepting a proposed verdict.
        if service == 'checkout':
            keys = ['synthetic-event', 'synthetic-event']
            activations = len(set(keys)) if self.state[field] else len(keys)
            behavior = activations == 1
        elif service == 'workbook':
            persisted = {'answer': 'synthetic-answer'} if self.state[field] == 'v2' else {}
            behavior = persisted.get('answer') == 'synthetic-answer'
        else:
            behavior = self.state[field] == expected
        return {'pass': behavior and self.state[field] == expected and before_other == after_other,
                'behavior_checked': service, 'preserved_other_state': before_other == after_other,
                'before_hash': digest(self.original), 'after_hash': digest(self.state)}

async def resolve(ticket, memory, trace, executor=None):
    started = time.perf_counter_ns()
    sandbox = Sandbox(ticket)
    service = ticket['state']['service']
    begin = len(trace.rows)
    # Independent ELLIE checking sessions alternate; same role, different session identity.
    session = 'ELLIE-session-' + str(ticket['ordinal'] % 2)
    found, receipt = await memory.search(SCOPE, service, session)
    usable = found is not None and found.valid(SCOPE, service)
    if usable and sandbox.inspect(found.field) != found.before:
        usable = False
    trace.add(ticket['id'], 'ELLIE', 'check', 'context-search',
              {'session':session,'service':service,'retrieved':found.source_ticket if found else None,
               'accepted':usable,'receipt':receipt})
    if usable:
        solution = found
        diagnostic_steps = 1
        trace.add(ticket['id'], 'ELLIE', 'check', 'handoff',
                  {'to':'PARIS','memory_writer':found.writer,'source_ticket':found.source_ticket,
                   'evidence_hash':found.evidence_hash,'action':found.field})
    else:
        # Bounded diagnostic tool loop. Reads observations, not a ticket solution label.
        solution = None
        for _, field, bad, good in POLICIES:
            value = sandbox.inspect(field)
            if value == bad and field in sandbox.state:
                solution = Solution('paris-solution-v1', SCOPE, service, field, bad, good,
                                    'PARIS','ZORA','pass','0'*64,ticket['id'])
                break
        if solution is None:
            raise ValueError('Unknown defect: human escalation required')
        diagnostic_steps = sandbox.probes
        trace.add(ticket['id'], 'PARIS','repair','diagnose',
                  {'probes':diagnostic_steps,'field':solution.field,'source':'sandbox-observation'})
    decision = None
    if executor is not None:
        decision = await executor.decide(ticket, {
            'field':solution.field,'before':solution.before,'after':solution.after,
            'source_ticket':solution.source_ticket,'evidence_hash':solution.evidence_hash},usable)
        trace.add(ticket['id'],'PARIS','repair','model-decision',decision)
    sandbox.apply(solution)
    trace.add(ticket['id'],'PARIS','repair','apply',
              {'field':solution.field,'before':solution.before,'after':solution.after,'reused':usable})
    artifact = {'ticket':ticket['id'],'state_hash':digest(sandbox.state),'synthetic':True}
    trace.add(ticket['id'],'LIZZY','produce','artifact',artifact)
    proof = sandbox.verify()
    trace.add(ticket['id'],'ZORA','verify','behavioral-verdict',proof)
    if not proof['pass']:
        raise ValueError('Verification failed: nothing learned')
    if not usable:
        # Only the verified outcome crosses the durable-memory boundary.
        solution = Solution(**{**asdict(solution), 'evidence_hash':digest(proof)})
        receipt = await memory.remember(solution)
        trace.add(ticket['id'],'PARIS','repair','learn-verified',
                  {'verifier':'ZORA','proof_hash':digest(proof),'receipt':receipt})
    await memory.record(ticket, trace.rows[begin:])
    elapsed = (time.perf_counter_ns()-started)/1e6
    # Exact application payload size; explicitly NOT provider token usage.
    payload_bytes = len(canonical({'ticket':ticket,'solution':asdict(solution)}).encode())
    return {'ticket':ticket['id'],'service':service,'reused':usable,'source_ticket':solution.source_ticket,
            'resolved':proof['pass'],'diagnostic_steps':diagnostic_steps,'tool_probes':sandbox.probes,
            'application_payload_bytes':payload_bytes,'elapsed_ms':round(elapsed,4),
            'model_tokens':decision['usage']['total_tokens'] if decision else None,
            'model_calls':1 if decision else 0,
            'agent_mode':'model-backed-PARIS' if executor else 'deterministic-tool-policy',
            'backend':memory.name}
