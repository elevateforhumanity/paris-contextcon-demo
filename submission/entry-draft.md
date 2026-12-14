# PARIS: Never Solve It Twice

**Track:** Agentic support — Never Solve It Twice

**One sentence:** A support repair learned by PARIS becomes a reusable, independently tested solution that Ellie can find for the next ticket.

## Problem

Support teams repeatedly diagnose familiar issues because solutions remain trapped in individual conversations. Remembering an incorrect or unverified fix can also spread mistakes. PARIS separates repair, checking, artifact production and verification so shared memory contains tested outcomes.

## Demonstration

A fictional learning platform receives 36 support tickets across six recurring issues. Ellie searches collective context before diagnosis. PARIS repairs a bounded synthetic application, Lizzie produces a resolution artifact, and Zora checks behavior and preservation of unrelated state. Only a passing outcome can be stored. Later tickets retain the original source ticket, writer, verifier, precondition and evidence hash, so a reviewer can inspect exactly what was reused.

## Meko use

A real MCP adapter targets a dedicated Meko datapack. It discovers tool schemas and uses context_search, memory_add and role-specific conversations. Meko is mandatory for the completed entry. A separate authenticated Meko run has now verified storage, searches, shared retrieval and role conversations for all 36 synthetic tickets. The included local run remains clearly labeled as a contract test.

## Measured development result

Both arms resolved 36/36 synthetic tickets. The no-memory arm performed 126 diagnostic probes; both the local and live Meko shared-context arms performed 51, with 30 verified-solution reuses. This is 59.52% fewer diagnostic probes in this controlled sandbox. It is not a claim of 59.52% fewer total calls, model tokens, elapsed time or cost. No support model ran in the included evidence; token savings remain unmeasured. The live Meko arm was slower overall than the simple in-process baseline; its benefit here was verified reuse and fewer diagnostic probes.

## Safety and auditability

No student data, credentials, production services or deployment workflows are used. Repairs are limited to an allowlist and checked against current state. Every repair is reverified. Scope mismatches, conflicting records and source errors stop reuse. Decision traces contain brief evidence summaries and tool outcomes rather than private chain-of-thought.

## Current status — do not remove until verified

Development package only. Live Meko verified on all 36 tickets. Real model-backed PARIS inference remains unverified. Sanitized public repository and captioned evidence walkthrough available. Not submitted. Replace this status and measurement section only with evidence from the actual live run, reviewed sanitized repository commit and genuine recorded walkthrough.

Repository URL: https://github.com/elevateforhumanity/paris-contextcon-demo
Demo video URL: https://github.com/elevateforhumanity/paris-contextcon-demo/blob/main/walkthrough/PARIS-walkthrough.mp4 (2 minutes 20 seconds; actual command output and saved live-evidence replay; no live model inference)
Live Meko run and receipts: evidence/live-meko-001/ (192 successful tool receipts; 30 reuses).
Submission confirmation: pending.
