# Architecture review and track selection

Read-only review of the existing Elevate-lms source at f9611658eb5beb1b4c6fb1720eb6bb84259481d0, December 14, 2026. Exact files and blob hashes are in source-provenance.json. This inspection does not certify any production release.

| Existing implementation | What was found | Isolated adaptation |
| --- | --- | --- |
| roles.ts | Repair belongs to PARIS, check to ELLIE, produce to LIZZY, verify to ZORA | Same ownership enforced by Trace.add; repair executor is optional model seam |
| shared-memory.ts | Explicit tenant and user scope; agent identity is provenance, not partition key | Explicit synthetic tenant/user; one shared adapter for all roles; exact content/run filtering plus dedicated Meko datapack |
| shared-chat.ts | Role-enforced executor seam; scope-bound memory; missing or failed contributions remain incomplete | Tool workers contribute trace events; errors abort evidence generation; live mode never falls back to cache |
| consolidated-result.ts | Complete only with all role contributions and Zora pass | One ticket result only after artifact creation and behavioral pass; tests require all four role contributions |

The existing source supports the architectural fit, not a claim that Meko is already installed. No Meko integration was found in the inspected four files. We did not exhaustively audit the entire production repository, import production runtime modules, or establish two different coding tools sharing a Meko datapack.

Support is therefore the strongest current approach. Its workload can safely be synthetic, and one model support agent plus checking/production/verification workers can demonstrate reuse. Coding would require distinct coding clients and design-to-merge evidence in addition to the current roles. Naming four workers is insufficient evidence for that track.

The demo intentionally runs a small fixed repair domain. It demonstrates governed reuse, bounded application actions and observable handoffs. Novel root-cause discovery, real browser behavior, production execution, separate-user ACLs and signed repair certification remain outside this isolated experiment.

## Event sequence

1. ELLIE searches the same Meko datapack for the synthetic service and run, with a separate checking session identity.
2. On a valid match, ELLIE checks the repair precondition and hands PARIS the earlier source ticket and evidence hash.
3. On a miss, PARIS uses bounded diagnostic probes against synthetic state.
4. Optional model mode requires PARIS to approve the allowlisted candidate using observed evidence, and records actual provider usage.
5. PARIS applies one repair; LIZZY produces a state-hash artifact.
6. ZORA exercises the simulated behavior and checks unrelated data preservation.
7. Only a passing first-time outcome is saved as a durable PARIS memory. Role-specific conversations preserve the trace for later retrieval.

Hash-linked traces are tamper-evident local records, not signatures or production release evidence. Meko memory provenance labels are not independently authenticated; the action allowlist and new-ticket verification remain mandatory even on a retrieved record.
