# TASK-005 — Independent local security assessment

**Assessment date:** 2026-12-01

**Baseline:** `3c243f8` (merged TASK-004) on `security/local-assessment`

**Target:** temporary SecureDocs process bound to `127.0.0.1`; two synthetic accounts; in-memory documents
**Scope:** source review and bounded black-box requests; no AWS, public target, vulnerability injection or remediation

## Input and method

No manual assessment results or location were supplied with TASK-005, and no manual-results artifact was found in the repository. They were requested separately. This report therefore records **independent observations only**; it does not attribute any result to the user's manual work.

### Owner-reported manual execution (TASK-006 follow-up)

The project owner later stated that the following four scenarios were executed. The owner did not supply observed HTTP statuses, response bodies, timestamps, or other result evidence. The results below remain **not provided**; the independent A-series probes elsewhere in this report must not be presented as the owner's observations.

| Scenario executed by owner | Owner's observed result |
| --- | --- |
| Bob attempted to read Alice's document content | Not provided |
| Bob attempted to delete Alice's document | Not provided |
| Alice read her document after Bob's attempt | Not provided |
| Bob listed his own documents | Not provided |

Read `src/http/app.ts`, `identity.ts`, `validation.ts`, `errors.ts`, `src/core/document-service.ts`, `document-repository.ts`, and the local identity/server adapters. Compared behavior with the [API contract](../../docs/api-contract.yaml), [authorization matrix](../../docs/authorization-matrix.md), and [requirements](../../docs/security-requirements.md). Built with `npm run build` and ran the [reproducible localhost collection](local-api.collection.mjs) under Node 26. The collection starts its own server, generates distinct random synthetic tokens, creates only synthetic text, and prints redacted paths/statuses/response metadata. It does not print IDs, tokens or document contents. Each run starts from empty in-memory state.

The initial 39-probe run passed and exposed the uppercase UUID mismatch. The final 42-probe run passed all collection assertions, including equal cross-user/missing-document 404 bodies, owner-scoped list contents, unchanged owner content after Bob's rejected delete, and no record creation after rejected extra fields. A bounded 1,000,001-byte raw body returned 413. These results cover observed responses and selected state checks, not load capacity or future cloud behavior.

## Results and classifications

| Class | Result |
| --- | --- |
| Confirmed security vulnerabilities | None in the tested scope. This is not proof that the API is vulnerability-free. |
| Confirmed functional defect | [F-2026-001](../findings/F-2026-001-uppercase-uuid-lookup.md): an uppercase form of an owned, syntactically valid UUID returns 404. No security impact was demonstrated; CWE and OWASP classification are not assigned. |
| Known limitations | Synthetic opaque bearer tokens do not verify JWT signature, issuer, audience or expiry. No rate or total-document quota, pagination, persistence, cloud authorization or cost control is implemented. Express also serves authenticated `HEAD` and `OPTIONS` responses and accepts case/trailing-slash route variants; unsupported `PUT` receives its default HTML 404. These are route-surface and response-consistency decisions to review, not demonstrated bypasses. |
| Unverified hypotheses | Timing may distinguish existing-other-owner and absent IDs; high document counts or request rates may exhaust memory/CPU. Neither was measured as an exploit in this bounded assessment. Cloud identity, IAM, S3 and API Gateway behavior were not tested. |

## Observed black-box evidence

All requests targeted localhost. `A1` and `B1` below mean newly created synthetic documents owned by Alice and Bob; `U1` means a random absent UUID. Statuses and response codes came from the final run. The collection records exact response lengths, types and security headers for each standard probe. `no-store` and `nosniff` were present and `X-Powered-By` absent on sampled documented responses. IDs and token values were deliberately omitted from saved evidence.

| ID | Request / condition | Observed evidence | Requirement / matrix |
| --- | --- | --- | --- |
| A01 | Alice creates A1 | 201; `Location`; keys `id,byteSize,createdAt` only | AUTH-01, AUTHZ-01, INPUT-01, FILE-02 / C01 |
| A02 | Bob creates B1 | 201; same public metadata keys | AUTH-01, AUTHZ-01 / C01 |
| A03 | Alice lists | 200; exactly A1, no B1 | AUTHZ-01, DATA-01 / L01 |
| A04 | Bob lists | 200; exactly B1, no A1 | AUTHZ-01 / L02 |
| A05 | Bob reads A1 metadata | 404 `not_found`, 52-byte body | AUTHZ-01 / M02 |
| A06 | Bob reads U1 metadata | 404; body exactly equals A05 | AUTHZ-01 / M03 |
| A07 | Bob reads A1 content | 404 `not_found`, 52-byte body | AUTHZ-01 / R02 |
| A08 | Bob reads U1 content | 404; body exactly equals A07 | AUTHZ-01 / R03 |
| A09 | Bob deletes A1 | 404 `not_found` | AUTHZ-01 / D02 |
| A10 | Alice reads A1 content after A09 | 200 `text/plain`; original synthetic bytes unchanged | AUTHZ-01, DATA-01 / D02, R01 |
| A11 | Alice reads A1 metadata | 200; public keys only | AUTHZ-01, DATA-01 / M01 |
| A12 | Alice reads B1 metadata | 404 `not_found` | AUTHZ-01 / M02 |
| A13 | Missing token on list | 401 `unauthorized` | AUTH-01 / L04 |
| A14 | Unknown token on list | 401 `unauthorized` | AUTH-01 / L04 |
| A15 | Bob token plus `X-User-Id: synthetic-alice` | 200; exactly B1, no A1 | AUTH-01, AUTHZ-01 / L02 |
| A16 | Identity header without bearer token | 401 `unauthorized` | AUTH-01 / L04 |
| A17 | POST with `ownerId` | 400 `bad_request` | AUTHZ-01, INPUT-01 / C04 |
| A18 | POST with `storageKey` | 400 `bad_request` | AUTHZ-01, FILE-02 / C04 |
| A19 | POST with `role` | 400 `bad_request` | AUTHZ-01, INPUT-01 / C04 |
| A20 | Alice lists after A17–A19 | 200; still exactly A1 | AUTHZ-01, INPUT-01 / C04 |
| A21 | Duplicate literal `content` key | 400 `bad_request` | INPUT-01 / C07 |
| A22 | Duplicate key via JSON Unicode escape | 400 `bad_request` | INPUT-01 / C07 |
| A23 | Truncated JSON | 400 `bad_request` | INPUT-01 / C07 |
| A24 | Raw malformed UTF-8 in JSON string | 400 `bad_request` | INPUT-01 / C07 |
| A25 | `text/plain` POST | 415 `unsupported_media_type` | INPUT-01, FILE-01 / C05 |
| A26 | Exactly 100,000 decoded UTF-8 bytes | 201; returned `byteSize=100000` | INPUT-01, FILE-01 / C08 |
| A27 | 100,001 decoded UTF-8 bytes | 413 `content_too_large` | INPUT-01, FILE-01 / C06 |
| A28 | No token plus bad media and malformed JSON | 401 `unauthorized` | AUTH-01 / C02 |
| A29 | Alice GET with uppercase A1 UUID | 404 although original-case A11 was 200 | INPUT-01 / F-2026-001 |
| A30 | Authenticated `HEAD /documents/{id}` | 200; zero response bytes | Route review / no matrix ID |
| A31 | Authenticated `OPTIONS /documents` | 200 `text/plain`, 15 bytes | Route review / no matrix ID |
| A32 | Authenticated unsupported `PUT` | 404 `text/html`, 185 bytes | Route review / no matrix ID |
| A33 | Authenticated uppercase `/DOCUMENTS` | 200; Alice list of two documents | Route review / no matrix ID |
| A34 | Authenticated trailing-slash `/documents/` | 200; same Alice list | Route review / no matrix ID |
| A35 | Unknown query on A1 metadata | 400 `bad_request` | INPUT-01 / L05 analogue |
| A36 | POST with unsupported `Content-Encoding: gzip` | 415 `unsupported_media_type` | INPUT-01 / C05 analogue |
| A37 | Alice deletes A1 | 204; empty body | AUTHZ-01 / D01 |
| A38 | Alice reads deleted A1 | 404 `not_found` | AUTHZ-01 / D01 |
| A39 | Bob lists after Alice deletion | 200; B1 remains | AUTHZ-01 / L02 |
| A40 | Raw body of 1,000,001 bytes | 413 `content_too_large` | INPUT-01, FILE-01 / C06 analogue |
| A41 | No token plus malformed ID | 401 `unauthorized` | AUTH-01 / M04 |
| A42 | Unknown token plus bad media/JSON | 401 `unauthorized` | AUTH-01 / C03 |

## Source-review conclusions and boundaries

- **BOLA and destructive access:** `InMemoryDocumentRepository.ownedDocument` compares stored `ownerId` before returning metadata, loading content or removing content. `listByOwner` starts from an owner index. A05–A12 and A37–A39 support the local owner boundary; no cross-user read or mutation was observed. Source inspection and HTTP responses alone cannot prove all future repository implementations preserve this property.
- **Authentication and identity:** `authenticateWith` reads one bearer Authorization header, calls the injected provider, and stores the principal in server response locals. The local provider maps two server-configured opaque values to fixed subjects. A13–A16, A28, A41–A42 show no header spoof bypass and authentication precedence. Duplicate Authorization header handling was inspected in source but not independently black-box tested here. JWT validation is out of scope.
- **Mass assignment and parsing:** POST accepts exactly one `content` field; the parser rejects unknown fields, duplicate top-level keys, malformed JSON/UTF-8 and decoded oversize text. A17–A27 and A40 support those specific paths. The 1 MB raw cap is per request; it is not a total storage quota.
- **Routing and exposure:** Middleware is mounted on `/documents`, including the observed case and trailing-slash variants. Default Express HEAD/OPTIONS behavior broadens the documented method surface but did not bypass authentication in this run. A32's HTML 404 differs from the documented JSON errors; this is an unsupported-method response, not evidence of a stack trace or sensitive data leak. A01/A11 exposed no owner or storage key; documented responses carried `Cache-Control: no-store` and `X-Content-Type-Options: nosniff`.
- **Resource consumption:** `MAX_CONTENT_BYTES=100000` and `MAX_RAW_BODY_BYTES=1000000` are enforced per POST. The repository maps and owner index have no total-count/aggregate-byte bound, and no rate limiter is present. The small synthetic probe set does not establish an exploitable denial of service. Define rate, count, byte and pagination budgets before any public deployment.

## Reproduction and limitations

```sh
env PATH=/Users/stark/.nvm/versions/node/v26.13.1/bin:$PATH npm run build
env PATH=/Users/stark/.nvm/versions/node/v26.13.1/bin:$PATH node security/assessments/local-api.collection.mjs
```

The collection requires permission to bind/connect to `127.0.0.1`. It uses a random local port and kills the child server after the run. It creates ephemeral credentials internally, so there is no secrets file to configure. Re-run after future changes; results above describe the assessed baseline only. Neither automated local tests nor synthetic tokens establish production JWT, AWS, rate, cost or availability controls.

To reproduce this report's original A29 result after TASK-006 changes, use the collection at TASK-005 commit `af1c5ec`. The current collection asserts the remediated A29 result (200); it does not rewrite this historical observation.

## Verification record

| Command | Scope and observed result |
| --- | --- |
| `npm run build` | TypeScript build completed with exit 0. |
| `node security/assessments/local-api.collection.mjs` | Localhost-only final run: 42 probes, assertions passed, exit 0. |
| `node --check security/assessments/local-api.collection.mjs` | Collection syntax check passed, exit 0. |
| `npm test` | Existing Mocha suite: 34 passing, 0 failing, 0 skipped, exit 0. |
| Local Markdown link check (`python3 -c ...`) | Checked links in the two updated planning docs, report and finding: all local targets exist, exit 0. |
| `git diff --cached --check` | Staged diff whitespace validation passed after correcting three Markdown trailing-space lines. |
| `gitleaks git --staged --redact --no-banner .` | Exact staged assessment diff: approximately 25 KB scanned, no leaks found, exit 0. This is a pattern scan, not a guarantee that no sensitive data exists. |
