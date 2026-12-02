# F-2026-001 — Uppercase UUID lookup misses an owned document

- Status: Remediated in TASK-006 branch; functional defect, not a confirmed security vulnerability
- Severity: Informational
- First observed / last verified: 2026-11-30 / 2026-12-01
- Affected version, route and environment: `3c243f8`, document metadata/content/deletion ID lookup, local Express server on `127.0.0.1`
- Reporter / owner: TASK-005 assessment / unassigned
- Related requirement and threat: INPUT-01; no demonstrated authorization bypass
- CWE classification: Not assigned; the observed impact is functional
- OWASP classification: Not assigned; no demonstrated security impact

## Summary and impact

The ID validator accepts hexadecimal UUIDs regardless of letter case, but the repository looks up the exact string. An owner can receive a 404 for their existing document if a client uppercases its ID. This is an availability and API consistency defect for that document request. The same behavior does not grant another user access.

## Reproduction

1. On the affected baseline commit `af1c5ec` (TASK-005 PR #4), run `npm run build`, then `node security/assessments/local-api.collection.mjs` with Node 26. The collection starts a localhost server with ephemeral synthetic credentials. The current TASK-006 collection instead asserts the fixed behavior.
2. Case A01 creates Alice's document and records the generated ID in memory. Case A11 requests its original ID and receives 200. Case A29 requests `id.toUpperCase()` with the same Alice token.
3. Expected: 200 for a syntactically accepted UUID referring to Alice's document. Observed: A29 returns 404 `{"code":"not_found","message":"Document not found."}`. The collection never prints the ID or bearer token.

Evidence: [TASK-005 report](../assessments/TASK-005-report.md), probes A01, A11 and A29. The validation regex is case insensitive in `src/http/validation.ts`; `InMemoryDocumentRepository.ownedDocument` performs an exact `Map.get(id)` in `src/core/document-repository.ts`.

## Root cause

The input validator returns the supplied case unchanged, while generated IDs are stored in canonical lowercase form.

## Remediation and verification

The approved fix validates the UUID and then lowercases it in `parseDocumentId` before owner-scoped repository lookup. The service and repository ownership checks were not changed. The [OpenAPI 0.1.2 contract](../../docs/api-contract.yaml) now states that valid uppercase and mixed-case UUIDs are accepted and response IDs are canonical lowercase.

Verification on the TASK-006 branch (2026-12-01): `npm test` passed **36 tests, 0 failures, 0 skips**. New UUID-01 verifies Alice can read metadata and content and delete with uppercase and mixed-case IDs. New UUID-02 verifies Bob receives the same 404 body as a nonexistent ID for metadata, content and deletion in both case forms, with no content load or removal; Alice's metadata and bytes remain available. Existing M02/R02/D02/D03 owner-isolation tests also passed. `node security/assessments/local-api.collection.mjs` passed **42 probes**; A29 now returns 200 with Alice's canonical ID. No cloud behavior was tested.

## Residual risk

No cross-user access or information disclosure was demonstrated. Other storage backends may handle IDs differently; retest this behavior after repository replacement. The local synthetic identity adapter does not verify real JWTs.
