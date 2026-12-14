# PARIS: Never Solve It Twice

ContextCon demonstration · Agentic support track · December 14, 2026

**Status: 36-ticket live Meko integration verified; source and captioned walkthrough published. Model-backed PARIS inference remains unverified. No contest submission is claimed.**

[Watch the 2 minute 20 second captioned walkthrough](walkthrough/PARIS-walkthrough.mp4) | [Explore the captured evidence](index.html)

The video displays actual command output and replays evidence from the completed Meko run. It is not a screen recording of a new live Meko run or proof of model inference.

One support agent discovers a repair, Zora tests it, and another agent retrieves the verified outcome from shared context before the next repair. All tickets, application state, identities and responses in this package are fictional. This is an isolated Python adaptation of PARIS architectural contracts, not a fork of the production LMS and not evidence of production recovery.

## Run locally

Python 3.12 was used for the recorded tests. No credentials, third-party packages, network calls or external services are needed for the deterministic local run. The full test suite also tests the live adapters and requires the pinned dependencies below:

```sh
python -m paris_demo.run --backend local --output evidence/my-local-run
python -m paris_demo.inspect evidence/my-local-run
```

Each output directory must be new. Existing evidence is never overwritten. Local mode uses an explicitly labeled in-memory contract double. Do not present it as Meko or as model inference.

For the full test suite or real Meko and AI mode, install the pinned dependencies in a private virtual environment:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Configure `MEKO_API_KEY`, `MEKO_DATAPACK_ID`, `OPENAI_API_KEY`, and `PARIS_DEMO_MODEL` privately in that shell. The model name must be available to the account. `.env.example` contains empty variable names only; the app does not load it. Never paste keys into chat, source files or command-line arguments. Never use production credentials, production Meko datapacks or production databases.

Create/select a dedicated private Meko datapack named for this contest experiment. Set its returned ID explicitly; this code never chooses or provisions a default datapack. Then run:

```sh
python -m paris_demo.run --backend meko --executor model \
  --run-id contextcon-synthetic-unique-run-001 --output evidence/live-run-001
python -m paris_demo.inspect evidence/live-run-001
```

A full comparison can invoke 72 model calls (36 no-memory baseline + 36 shared-context cases). Meko mode performs 36 context searches, up to 36 explicit memory writes if retrieval misses, four agent conversations plus two checking-session conversations, and 144 conversation turns. Meko can additionally extract memories from conversations. Search pacing is at least 6.2 seconds apart; expect several minutes plus model latency. It makes no model-cost or speed guarantee. Do not rerun an uncertain memory write; use a fresh isolated run after inspecting Meko receipts. No broad delete, promotion, publication or production mutation API exists in this app.

## Actual production architecture inspected

The read-only source reference is `elevate-for-humanity/Elevate-lms` at commit `f9611658eb5beb1b4c6fb1720eb6bb84259481d0`. See `submission/architecture-review.md` and `submission/source-provenance.json` for exact files and blob identities. No production source or records are distributed in this package.

The source uses a single scope-keyed memory store, role-enforced executor delegation and a consolidated result. This adaptation preserves the role ownership:

| Role | Agent | Demonstration behavior |
| --- | --- | --- |
| Repair | PARIS | Diagnoses the sandbox state, optionally obtains a real model decision, applies one allowlisted action and saves a verified outcome |
| Check | ELLIE | Searches shared context first; checks provenance and preconditions; hands a candidate to PARIS |
| Produce | LIZZY (Lizzie) | Produces a synthetic resolution artifact with a state hash |
| Verify | ZORA | Tests behavior and unrelated-state preservation before learning is allowed |

ELLIE's retrieval of a PARIS-authored, ZORA-verified solution is the cross-agent learning outcome. Roles are application workers; in deterministic mode they are not separate LLMs. Model mode invokes one real PARIS repair executor; the other roles remain bounded tool workers. This meets the intended single-or-multi support architecture; it must not be advertised as four independently demonstrated AI coding tools.

## Why the support track

| Requirement | Coding-agent track | Support-agent track |
| --- | --- | --- |
| Meko context layer | Required; separate coding-tool integration unverified | Required; real MCP integration verified on 36 synthetic tickets |
| Distinct agents | At least two different coding agents/tools; not established by four role names | Single or multi support agents; compatible with the four-role architecture |
| Workload | Feature from design to merged code | At least 30 synthetic tickets with repeats; 36 provided |
| Learning evidence | A different coding tool follows an earlier decision | ELLIE reuses PARIS's independently checked outcome |
| Comparison | Rule violations/rework/repeated prompts | Time, tokens and resolution steps; steps and wall time recorded; tokens only when a model runs |
| Current strength | Additional independent coding tools and lifecycle evidence missing | Stronger match; isolated support harness and reproducible contract evidence available |

Selected: **Agentic support / Never Solve It Twice**. Final entry readiness remains conditional on real model-backed execution and a recorded demo. The live Meko layer is verified; a local cache was not substituted for it.

## Benchmark method and limits

36 tickets comprise six issues repeated six times: workbook save endpoint, checkout idempotency, caught onboarding notification failures, visible portal main content, clock timezone and media readiness. The workload is balanced and intentionally simple. Ticket descriptions vary, but service identity is supplied in application observations; semantic diagnosis or multilingual understanding is not tested.

Both arms process identical fresh ticket states in the same order with identical policies, probes, verifier and optional model. The baseline forgets every solution. The treatment starts with empty local context, or uses a fresh run namespace in a dedicated Meko datapack. Both search before diagnosis; only the treatment retains successful outcomes. A repeat requires the earlier source ticket, PARIS writer, ZORA verdict, exact scope/run, policy allowlist and matching precondition. The fix is independently tested again on the new ticket.

The algorithm inspects candidate fields until finding the defective field. Retrieval can reduce that work to one precondition probe. This is a controlled ablation of diagnostic work, not a randomized field trial. Policies already know the possible repairs; the experiment measures reuse, not invention of novel fixes. No sleep or artificial latency is inserted in local runs.

Recorded local run: `evidence/local-run-final/report.json`.

- Baseline: 36/36 resolved; 126 diagnostic probes.
- Shared context: 36/36 resolved; 51 diagnostic probes; 30 cross-agent reuses.
- Diagnostic probes reduced 59.52%. Total tool calls are not reduced by this percentage: memory writes, retrieval and tracing add overhead.
- Wall time varies between runs and may be slower with memory. Live Meko latency is measured below; model latency is unmeasured. Do not claim faster or cheaper service from the probe counts.
- No model was invoked in the included run. Token usage and model cost are unmeasured, not zero savings. Payload bytes are exact application JSON sizes, not token counts or wire bytes.


### Verified live Meko result

`evidence/live-meko-001/` contains the real authenticated MCP run: 36/36 resolved, six first-time repairs and 30 cross-agent reuses. Every service family resolved six tickets and reused its original solution five times. The same 126-to-51 diagnostic-probe result was reproduced through Meko, with 192 successful tool receipts and a valid trace hash chain. `evidence/source-hashes.json` matches the Python source used in that run.

Measured mean end-to-end time was 32.831 seconds for first-time tickets and 21.111 seconds for repeat tickets, including Meko recording and connection setup. The no-memory in-process baseline averaged 0.152 milliseconds. Remote context was therefore slower overall than this trivial local baseline. Cold-versus-repeat timing is descriptive and confounded by initial conversation setup. The useful demonstrated improvement is reuse and reduced diagnostic work, not an established cost or end-to-end speed benefit.

The live run used deterministic workers. Application-level model calls were zero and provider token usage was not measured. Meko may perform its own internal inference; the app does not measure or claim that usage is zero. All 36 ticket memories and role conversations target a dedicated contest datapack; no private datapack configuration is distributed. No production LMS, student, payment or stabilization resource was used.

## Meko implementation

`paris_demo/meko.py` uses the official MCP Python SDK against `https://mcp.mekodata.ai/mcp`, with Bearer authorization and Meko's required User-Agent. It initializes a session, discovers live tool schemas, validates tool arguments, explicitly passes the dedicated datapack, and calls `context_search`, `memory_add`, `conversation_create`, and `conversation_add_message`. There is no local fallback in live mode. Returned errors and failed sources stop the run.

Memory remains in one user's namespaces, which Meko documents as searchable across agent IDs within a datapack. No private-to-team promotion is performed. This demonstrates agents under one contest owner, not a separately tested multi-user ACL system. Scoping inside retrieved content is defense in depth, not a replacement for Meko authorization.

The adapter's contract tests use fake MCP responses and observed tool schemas. The separate live run verified actual authentication, schemas, writes, searches, conversation recording, retrieval success and cross-agent visibility. It did not separately measure indexing delay. A miss is diagnosed afresh and recorded; it is never fabricated into a hit. An ambiguous/conflicting memory requires escalation. No automatic provider retries risk duplicate memory writes.

## Evidence and security boundaries

`shared-trace.json` contains role, session, source ticket, retrieval receipt, action, outcome and artifact hashes in a hash-linked sequence. These are public decision summaries and tool outcomes, not hidden reasoning. The hash chain detects edits to the saved sequence, but is not a digital signature and does not prove who produced an untrusted file. A hostile actor with file-write access could rewrite the chain; keep source and evidence hashes anchored in the eventual repository commit.

Zora checks functional simulated outcomes and preservation of unrelated state. Workbook readback and checkout duplicate-event behavior are exercised; the other four checks are small state-model assertions. This is not authenticated browser E2E evidence, signed production certification or a production release SHA.

Actions cannot execute arbitrary code, access a database, reset learner progress or call production APIs. Memory is treated as untrusted structured data; only exact allowlisted repairs with a matching precondition can execute. Even a forged provenance label cannot expand the action allowlist. Tests cover cross-owner reads, failed-verdict suppression, unknown defects, source failures, conflicting memory, arbitrary-action injection, precondition drift, collateral-state changes and trace tampering.

## Submission readiness

`submission_ready` stays false in generated reports: external assets and the submission receipt are not assessed by a runtime flag. `technical_acceptance_passed` is true only after successful live Meko + model execution, all cases resolved and at least one verified cross-agent reuse. More comprehensive judging evidence should show repeat reuse across every issue family.

Before final submission, verify model-backed execution and real model/token metrics, review the published video and source, and complete the organizer form truthfully. This repository and the recorded captioned walkthrough are available. A competition submission confirmation does not yet exist. The live Meko result is complete, while model-backed execution remains unverified. Final contest submission must accurately disclose the remaining model-backed execution gap.

Submission draft, demo script, architecture review and requirements mapping are in `submission/`. The recorded deadline is January 17, 2027, 11:59 p.m. Pacific (January 18 at 2:59 a.m. Eastern). Recheck the official page before submitting.

## Official sources

- https://www.hackerearth.com/lp/challenges/contextcon
- https://docs.mekodata.ai/reference/mcp-server/
- https://docs.mekodata.ai/use-meko/connect/

Reviewed December 14, 2026. This package contains original demonstration code; no production licensing grant or organizer endorsement is implied.
