"""Real Meko MCP adapter. No emulation or silent local fallback in live mode."""
import asyncio
import json
import os
from dataclasses import asdict
from urllib.parse import urlparse
from .core import Solution, canonical, digest, scope_ok

MARKER = 'PARIS_CONTEXTCON_VERIFIED_V1:'


def objects(value):
    """Read embedded JSON from MCP structured/text buckets; never execute content."""
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from objects(item)
    elif isinstance(value, list):
        for item in value:
            yield from objects(item)
    elif isinstance(value, str):
        text = value.strip()
        if text.startswith(MARKER):
            text = text[len(MARKER):]
        if text.startswith(('{', '[')):
            try:
                parsed = json.loads(text)
            except ValueError:
                return
            yield from objects(parsed)


def select_solution(result, scope, service, run_id):
    # Only exact-scope, exact-run, verifier-approved, allowlisted actions qualify.
    candidates = []
    for obj in objects(result):
        if obj.get('run_id') != run_id or 'solution' not in obj:
            continue
        try:
            data = obj['solution']
            candidate = Solution(**{**data, 'scope':tuple(data['scope'])})
        except (TypeError, KeyError):
            continue
        if candidate.valid(scope, service):
            candidates.append(candidate)
    unique = {digest(asdict(c)):c for c in candidates}
    if len(unique) > 1:
        raise RuntimeError('Conflicting verified memories: escalation required')
    return next(iter(unique.values()), None)


class MekoMemory:
    name = 'meko-live'
    def __init__(self, session, schemas, datapack, run_id):
        if not datapack or not run_id.startswith('contextcon-synthetic-'):
            raise ValueError('Explicit isolated datapack and synthetic run ID required')
        self.session, self.schemas = session, schemas
        self.datapack, self.run_id = datapack, run_id
        self.conversations = {}
        self.last_search = 0.0
        self.committed = set()
        self.rpc_evidence = []

    async def call(self, name, arguments):
        import jsonschema
        if name not in self.schemas:
            raise RuntimeError('Required MCP tool unavailable: ' + name)
        args = {**arguments, 'datapack_id':self.datapack}
        schema = self.schemas[name]
        props = schema.get('properties', {})
        args = {k:v for k,v in args.items() if k in props}
        # Meko's discovered schema encodes metadata as a JSON string.
        for field in ('metadata','messages'):
            if field in args and isinstance(args[field],(dict,list)):
                args[field] = canonical(args[field])
        # Do not silently lose the isolation boundary to schema drift.
        if args.get('datapack_id') != self.datapack:
            raise RuntimeError('MCP schema cannot enforce datapack isolation')
        jsonschema.validate(args, schema)
        result = await self.session.call_tool(name, args)
        raw = result.model_dump(mode='json')
        if result.isError or any(o.get('error') or o.get('status') in ('failed','error','unavailable')
                                 for o in objects(raw)):
            raise RuntimeError('Meko tool/source failure: ' + name)
        self.rpc_evidence.append({'tool':name,'response_hash':digest(raw),'ok':True})
        return raw

    async def conversation(self, agent):
        if agent not in self.conversations:
            response = await self.call('conversation_create', {
                'agent_id':agent, 'session_id':self.run_id+'-'+agent,
                'title':'PARIS synthetic contest demonstration', 'run_id':self.run_id})
            ids = [o.get('conversation_id') or o.get('id') for o in objects(response)
                   if o.get('conversation_id') or (o.get('id') and not o.get('jsonrpc'))]
            if not ids:
                raise RuntimeError('Meko conversation receipt has no conversation_id')
            self.conversations[agent] = ids[0]
        return self.conversations[agent]

    async def search(self, scope, service, reader):
        scope_ok(scope)
        # Meko's documented approximate per-user/datapack search limit is 10/min.
        now = asyncio.get_running_loop().time()
        await asyncio.sleep(max(0, self.last_search+6.2-now))
        self.last_search = asyncio.get_running_loop().time()
        conversation = await self.conversation(reader)
        response = await self.call('context_search', {
            'query':canonical({'project':self.run_id,'scope':scope,'service':service,
                               'need':'verified synthetic repair'}),
            'agent_id':reader,'conversation_id':conversation,'limit':10})
        solution = select_solution(response, scope, service, self.run_id)
        return solution, {'backend':self.name,'response_hash':digest(response),
                          'rpc_index':len(self.rpc_evidence)-1}

    async def remember(self, solution):
        if not solution.valid(tuple(solution.scope), solution.service):
            raise ValueError('Unverified solution refused')
        key = digest(asdict(solution))
        if key in self.committed:
            raise RuntimeError('Duplicate memory write refused')
        conversation = await self.conversation('PARIS')
        response = await self.call('memory_add', {
            'text':MARKER+canonical({'run_id':self.run_id,'solution':asdict(solution)}),
            'agent_id':'PARIS','conversation_id':conversation,'run_id':self.run_id,
            'metadata':{'synthetic':True,'verifier':'ZORA','evidence_hash':solution.evidence_hash}})
        self.committed.add(key)
        return {'backend':self.name,'response_hash':digest(response),'solution_hash':key}

    async def record(self, ticket, rows):
        for agent in ('PARIS','ELLIE','LIZZY','ZORA'):
            conversation = await self.conversation(agent)
            turns = [r for r in rows if r['agent'] == agent]
            await self.call('conversation_add_message', {
                'conversation_id':conversation,'agent_id':agent,
                'input':canonical({'synthetic_ticket':ticket['id'],'service':ticket['state']['service']}),
                'output':canonical(turns), 'seed':self.run_id+'-'+ticket['id']+'-'+agent,
                'metadata':{'synthetic':True,'run_id':self.run_id}})


async def live_run(callback, run_id):
    import httpx
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client
    key = os.environ.get('MEKO_API_KEY')
    datapack = os.environ.get('MEKO_DATAPACK_ID')
    if not key or not datapack:
        raise RuntimeError('Configure MEKO_API_KEY and a dedicated MEKO_DATAPACK_ID privately; no fallback')
    url = os.environ.get('MEKO_MCP_URL','https://mcp.mekodata.ai/mcp')
    if urlparse(url).scheme != 'https' or urlparse(url).netloc != 'mcp.mekodata.ai':
        raise ValueError('Only official HTTPS Meko endpoint permitted')
    async with httpx.AsyncClient(headers={'Authorization':'Bearer '+key,
              'User-Agent':'meko-mcp-installer/1.0'}, timeout=60, follow_redirects=False) as client:
        async with streamable_http_client(url, http_client=client) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                schemas = {}
                cursor = None
                while True:
                    listed = await session.list_tools(cursor=cursor)
                    schemas.update({t.name:t.inputSchema for t in listed.tools})
                    cursor = listed.nextCursor
                    if not cursor:
                        break
                required = {'context_search','memory_add','conversation_create','conversation_add_message'}
                if not required <= schemas.keys():
                    raise RuntimeError('Meko required tools missing')
                return await callback(MekoMemory(session, schemas, datapack, run_id))
