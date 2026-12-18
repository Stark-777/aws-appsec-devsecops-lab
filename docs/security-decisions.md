# Security decisions

These architecture decision records (ADRs) distinguish accepted phase constraints from proposed implementation choices.

## ADR-001 — Local assessment before cloud deployment

- **Status:** Accepted for the current phase, 2026-11-24.
- **Context:** The brief requires cloud evidence but authorizes documentation only now and limits spend.
- **Decision:** Build and assess the API locally first. Review the Terraform plan, cost and IAM before requesting explicit deployment approval.
- **Trade-off:** Cloud integration evidence arrives later; early authorization testing is faster and cost-free.

## ADR-002 — Private storage and API-owned authorization

- **Status:** Accepted for the MVP design, 2026-11-26; local owner-scoped path implemented and tested, cloud storage pending.
- **Context:** Clients can guess IDs or supply another user's key.
- **Decision:** Store ownership in DynamoDB and bytes in private S3 after approved deployment. Check authenticated subject against stored policy on every operation. Generate UUIDs and storage keys server-side. Use API-mediated content access, with no presigned URLs in the MVP.
- **Trade-off:** API-mediated transfers simplify authorization but increase Lambda/API cost and constrain file size. Presigned URLs need a separate authorization and expiry design if adopted later.

## ADR-003 — Cognito for cloud identity

- **Status:** Proposed.
- **Context:** Cloud authentication needs a managed issuer; local tests need deterministic synthetic identities.
- **Decision:** Use Cognito in cloud and an isolated local identity adapter for tests. The adapter must not accept a client-chosen subject header as authority or be deployable to AWS. Verify issuer, audience/client, expiry and signature at the chosen cloud integration.
- **Trade-off:** Local identity tests do not prove Cognito integration; cloud negative-token tests remain necessary.

## ADR-004 — Separate OIDC deployment and runtime roles

- **Status:** Proposed.
- **Context:** Long-lived GitHub secrets are avoidable; CI and Lambda need different permissions.
- **Decision:** Restrict OIDC trust by audience, repository and branch/protected environment. Give Lambda a separate role with only required data actions.
- **Trade-off:** OIDC removes static keys but a compromised authorized workflow can still use its role; workflow and policy review remain essential.

## ADR-005 — Bounded scanning and monitoring

- **Status:** Proposed.
- **Context:** Logging, CloudTrail data events and DAST traffic can exceed the cost target or expose sensitive data.
- **Decision:** Use redacted events and short retention, initially focus on management-event audit, and run scoped, rate-limited ZAP only against owned local or approved cloud targets.
- **Trade-off:** Minimal event selection may miss object-level audit detail; record this residual risk and revisit after cost review.

## ADR-006 — Immutable owner, narrow text content, and uniform document 404

- **Status:** Accepted for the MVP design, 2026-11-26; local API behavior implemented and tested, cloud behavior pending.
- **Context:** The API needs a small, testable authorization model with no public vulnerable deployment. User-controlled owner/key fields and guessed IDs create BOLA risk; arbitrary file uploads add content and malware risk.
- **Decision:** Use Alice and Bob as synthetic users; one immutable owner from authenticated identity; no sharing or admin routes. Accept only a JSON `content` string representing UTF-8 text, with a maximum of 100,000 encoded bytes (decimal 100 KB). Reject unknown fields, including owner/role/storage key, and duplicate JSON keys. Return 401 for missing/invalid authentication; for valid document UUIDs, return the same 404 body when a document is absent or belongs to another user. Malformed UUIDs return 400. Do not expose internal storage keys.
- **Trade-off:** Uniform 404 reduces direct existence disclosure but does not remove timing or volume side channels. JSON text is simple and avoids arbitrary file upload handling, but limits document types. API-mediated content adds compute/transfer cost. The 100 KB decimal interpretation and byte-count validation are explicit because Unicode character counts differ from UTF-8 bytes.
- **Evidence required:** [OpenAPI contract](api-contract.yaml), [authorization matrix](authorization-matrix.md), and later positive/negative tests. This ADR records a design decision, not an implemented control.

## ADR-007 — Authenticate before bounded raw JSON parsing

- **Status:** Accepted and implemented for the local API, 2026-11-27.
- **Context:** Express JSON parsing would discard duplicate object keys and decode before the application can reject malformed UTF-8. A 100,000-byte decoded content limit must also allow JSON Unicode escaping, which can make a valid raw request much larger.
- **Decision:** Run authentication before content-type, query, ID, or body validation. For create requests, accept only `application/json` with optional UTF-8 charset; parse at most 1,000,000 raw bytes without compression; decode with fatal UTF-8 checking; reject duplicate top-level keys, unknown fields, invalid Unicode strings and malformed JSON; then enforce 100,000 UTF-8 bytes on decoded content. The raw cap accommodates six-byte `\u0061` escaping of 100,000 ASCII characters plus a bounded envelope. Set `Cache-Control: no-store`, disable Express ETags, and send `X-Content-Type-Options: nosniff` on API responses.
- **Trade-off:** A raw cap permits more bytes than the stored content limit, so sustained request volume still needs rate controls. The purpose-built duplicate-key check is narrow to the one-field MVP schema; expand or replace it if nested request objects are introduced. Compressed request bodies are rejected.
- **Contract change:** [OpenAPI 0.1.1](api-contract.yaml) adds the raw body limit and broadens the 413 description. This documents a separate HTTP bound without changing the 100,000-byte document limit.
- **Evidence:** [API tests](../test/api-security.test.ts) C02, C04–C08 and raw-body limit case; cloud gateway behavior is unverified.

## ADR-008 — Inject identity; isolate the synthetic adapter

- **Status:** Accepted and implemented for the local entry point, 2026-11-27.
- **Context:** A client-selected identity header would make BOLA tests meaningless and could create an accidental deployment bypass.
- **Decision:** The HTTP app accepts an `IdentityProvider` interface that receives only the bearer token. The localhost entry point uses two distinct, environment-supplied synthetic tokens and binds to `127.0.0.1`; tests inject their own provider. Neither the app nor the repository trusts `X-User-Id`, owner, or role headers. No cloud entry point exists in this task.
- **Trade-off:** Local tokens make authorization tests deterministic but prove nothing about JWT cryptography or Cognito claims. A later cloud entry point must inject a separate verified provider and must not import `src/local`.
- **Contract change:** The local OpenAPI server URL now uses `127.0.0.1` to match the actual listener rather than relying on `localhost` DNS resolution.
- **Evidence:** [identity and route code](../src/http/identity.ts), [local adapter](../src/local/identity.ts), and tests C02–C03, L04, M04, R04, D04 plus spoofed-header case.

## ADR-009 — Patch test-runner transitive dependencies narrowly

- **Status:** Accepted for this local toolchain, 2026-11-27.
- **Context:** Initial `npm audit` found one high, three moderate and one low advisory through Mocha 11. Mocha 12 removed the high/low findings but still resolved affected `glob` and `minimatch` versions.
- **Decision:** Use Mocha 12 and exact `glob` 14.0.6 / `minimatch` 11.0.9 overrides in the lockfile. Re-run type checking, tests, `npm ci`, and audit because the overrides cross transitive major ranges.
- **Trade-off:** Future Mocha upgrades may make the overrides unnecessary or incompatible. Review them during dependency maintenance; do not assume a zero-advisory audit proves all dependencies safe.

## ADR-010 — Canonicalize valid document UUIDs before owner-scoped lookup

- **Status:** Accepted for the local API, 2026-12-01; cloud behavior pending.
- **Context:** F-2026-001 showed that the validator accepted uppercase UUID syntax but preserved input case, while the repository used exact lowercase keys. The owner approved accepting uppercase and mixed-case UUIDs.
- **Decision:** Validate the UUID shape, then lowercase it at the HTTP input boundary before passing it to the existing service and owner-scoped repository methods. Preserve the authenticated subject as the authorization input. Return canonical lowercase IDs in metadata.
- **Trade-off:** Case normalization makes accepted UUID forms resolve consistently, but it cannot substitute for ownership checks. Other storage implementations must preserve the same canonical form and owner constraint. Malformed UUIDs still return 400 after authentication.
- **Evidence:** [UUID-01 and UUID-02 regressions](../test/api-security.test.ts), original owner/cross-user matrix tests, and the [42-probe local collection](../security/assessments/local-api.collection.mjs). The OpenAPI contract advances to 0.1.2.

## ADR-011 — Four independent local CI and security checks before Terraform

- **Status:** Accepted for TASK-007, 2026-12-04; required merge enforcement awaits owner-approved GitHub settings.
- **Context:** The owner prioritized secure CI/CD ahead of Terraform and requires no paid service or AWS credentials. A green build alone does not detect simple unsafe-code patterns, known dependency advisories, or committed secrets. At TASK-007 inception GitHub had no `main` protection.
- **Decision:** Use separate API-test, Semgrep CE, npm audit, and Gitleaks jobs on PRs to `main`, pushes to `main`, and manual dispatch. Pin GitHub actions by full commit SHA, Node via `.nvmrc`, Semgrep to 1.187.0 with local reviewed rules, and Gitleaks to a checksum-verified 8.30.1 archive. Block on all SAST findings/errors, npm High/Critical findings/errors, and detected secrets/errors. Give workflows only `contents: read`, disable persisted checkout credentials, and provide no secrets or AWS/OIDC permissions. Require the four checks through a future owner-approved `main` ruleset.
- **Trade-off:** A small local SAST rule set is reproducible but misses many vulnerability classes; Python transitive dependencies for Semgrep are not hash locked. Gitleaks may miss unknown secret formats and full-history scanning may reveal historical findings. npm advisory data changes over time. The owner subsequently enabled four required checks, verified in ADR-012. TASK-009 adds a fifth job pending owner configuration.
- **Evidence:** [Pipeline design and gate evidence](security-pipeline.md), [workflows](../.github/workflows/ci.yml), [Semgrep rules](../security/semgrep-rules.yml), and [negative gate script](../scripts/validate-negative-gate.sh). PR #6's first CI and Security runs passed; run URLs and limits are recorded in the pipeline document. Branch protection remains unconfigured.

## ADR-012 — Keep diagnostics separate from gate success

The public repository needs actionable evidence without retaining raw scanner logs. Use a standard-library Python wrapper, publish selected fields for seven days and keep the original failing exit even if publication succeeds. Omit snippets, HTTP bodies, credential matches and failure traces. This reduces debugging detail and requires local reproduction. Review test names and filenames for sensitive data. The owner enabled a strict four-check ruleset with zero approvals for a solo maintainer. [PR #7](security-pipeline.md#merge-enforcement) verifies the CI requirement.

## ADR-013 — State and runtime boundaries

Use local backend defaults for offline development. No real state is needed for mocks. Treat any state, backup, plan or JSON export as sensitive even with sensitive outputs. Use encrypted local storage outside Git with owner-only permissions. Ignore rules cover conventional names only. Never rely on them for arbitrary filenames or force-adds.

After separate approval bootstrap a dedicated private S3 state bucket independently of the workload. Protect bootstrap state separately. Enable versioning, encryption, public access blocks, owner enforcement and TLS. Restrict ListBucket to the environment prefix, GetObject and PutObject to the state key, and GetObject, PutObject and DeleteObject to its .tflock file. No runtime access. Use [native S3 locking](https://developer.hashicorp.com/terraform/language/backend/s3) with use_lockfile enabled. No DynamoDB lock table. Confirm backup and recovery, then migrate under exclusive access and verify locking. For approved retirement first destroy and verify workloads, stop writers, preserve required recovery evidence securely, retire locks and all state versions and delete markers under separate authorization, then remove the bootstrap bucket last.

A shared Lambda role may get, put and delete only documents/*, query one table and get, put and delete its items. No bucket listing, table scans, logging group creation or IAM mutation. Log stream creation and writes are confined to the precreated group. Restrict PassRole separately. The API must bind operations to the verified subject. Lifecycle aborts incomplete multipart uploads after one day. Complete objects need coordinated deletion to avoid dangling metadata. Nonempty buckets block automatic destruction.

## ADR-014 — Synthetic storage exceptions

The project owner should review each proposed exception by 2027-01-15 or before deployment, whichever comes first. No production acceptance implied. Inline skips apply only to the named resource. The gate compares the complete skipped rule/resource list with an explicit allowlist.

| Rule | Resource | Rationale and compensating control | Residual risk |
| --- | --- | --- | --- |
| CKV_AWS_18 | documents bucket | Avoid a second logging bucket. Restrict access and plan redacted API audit logs. | Direct reads harder to investigate |
| CKV2_AWS_62 | documents bucket | No event consumer. Require reconciliation before use. | Delayed orphan detection |
| CKV_AWS_144 | documents bucket | Avoid regional duplicates. Regenerate synthetic fixtures. | Region loss |
| CKV_AWS_145 | documents bucket | SSE-S3 and TLS avoid customer key administration. | No independent key revocation |
| CKV_AWS_21 | documents bucket | Avoid retaining deleted test data. Recreate fixtures. | Overwrites irreversible |
| CKV_AWS_28 | metadata table | Disposable data, rebuild from fixtures instead of continuous backup. | No point-in-time recovery |
| CKV_AWS_119 | metadata table | AWS managed DynamoDB key and restricted table permissions. | Limited key policy control |
| CKV_AWS_338 | API logs | Seven days minimizes exposure and retention costs. Review promptly. | Short investigation window |
| CKV_AWS_158 | API logs | Default service encryption, restricted writers and planned redaction. | No customer key control |

## Open decisions

| Question | Planning default | Resolve by |
| --- | --- | --- |
| HTTP API or REST API Gateway? | Compare authorization features and current cost | Week 3 |
| Approve backend and region? | Review ADR-013 and current costs before bootstrap | Before deployment |
| GitHub visibility and CodeQL availability? | Confirm actual repository and plan support | Week 4 |
| Delete order and failure recovery across metadata and object stores? | Specify idempotency, retry and orphan cleanup before cloud deployment | Week 3–5 |
| Rate and total-document limits? | Limit test traffic now; set cloud controls after cost review | Week 3–5 |
| Local synthetic adapter replacement for cloud? | Implement separate JWT-verifying provider and cloud entry point; never import `src/local` | Week 5 |
