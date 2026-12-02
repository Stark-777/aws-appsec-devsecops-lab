# F-2026-001 — Uppercase UUID lookup misses an owned document

- Status: Open; functional defect, not a confirmed security vulnerability
- Severity: Informational
- First observed / last verified: 2026-11-30 / 2026-12-01
- Affected version, route and environment: `3c243f8`, `GET /documents/{id}`, local Express server on `127.0.0.1`
- Reporter / owner: TASK-005 assessment / unassigned
- Related requirement and threat: INPUT-01; no demonstrated authorization bypass
- CWE classification: Not assigned; the observed impact is functional
- OWASP classification: Not assigned; no demonstrated security impact

## Summary and impact

The ID validator accepts hexadecimal UUIDs regardless of letter case, but the repository looks up the exact string. An owner can receive a 404 for their existing document if a client uppercases its ID. This is an availability and API consistency defect for that document request. The same behavior does not grant another user access.

## Reproduction

1. Run `npm run build`, then `node security/assessments/local-api.collection.mjs` with Node 26. The collection starts a localhost server with ephemeral synthetic credentials.
2. Case A01 creates Alice's document and records the generated ID in memory. Case A11 requests its original ID and receives 200. Case A29 requests `id.toUpperCase()` with the same Alice token.
3. Expected: 200 for a syntactically accepted UUID referring to Alice's document. Observed: A29 returns 404 `{"code":"not_found","message":"Document not found."}`. The collection never prints the ID or bearer token.

Evidence: [TASK-005 report](../assessments/TASK-005-report.md), probes A01, A11 and A29. The validation regex is case insensitive in `src/http/validation.ts`; `InMemoryDocumentRepository.ownedDocument` performs an exact `Map.get(id)` in `src/core/document-repository.ts`.

## Root cause

The input validator returns the supplied case unchanged, while generated IDs are stored in canonical lowercase form.

## Remediation and verification

After review, normalize accepted UUIDs to canonical lowercase before repository lookup and add an owner lookup regression for uppercase IDs. Also verify that Bob still receives the same 404 for Alice's ID in either case. No fix was made in TASK-005; verification of remediation is pending.

## Residual risk

No cross-user access or information disclosure was demonstrated. Other storage backends may handle IDs differently; retest this behavior after repository replacement.
