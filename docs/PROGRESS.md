# Project progress

- **As of:** 2026-12-01
- **Milestone:** TASK-005 independent local security assessment
- **Status:** TASK-004 was merged as PR [#3](https://github.com/Stark-777/aws-appsec-devsecops-lab/pull/3). The TASK-005 assessment is documented on `security/local-assessment` for review. No cloud deployment, JWT/Cognito integration, or AWS resources exist.

## Completed

- Inspected the starter repository and preserved its existing `.gitignore`.
- Drafted the eight-week roadmap, architecture/trust boundaries, ASVS-aligned requirements, cost plan, ADRs, STRIDE worksheet, findings template, backlog, and project README.
- Reviewed scope against the 48-hour budget and separated minimum evidence from stretch tools and features.
- Defined the five-route [OpenAPI 3.1 contract](api-contract.yaml) and Alice/Bob [authorization matrix](authorization-matrix.md). Recorded the approved MVP choices in ADR-006 and updated route-specific STRIDE risks. These are design artifacts, not runtime evidence.
- Implemented the five local Express routes with separate identity, validation, service and owner-scoped in-memory repository layers. The local server binds to `127.0.0.1` and requires two distinct environment-supplied synthetic tokens.
- Added strict UTF-8 and duplicate-key rejection, a 100,000-byte decoded content cap, a separate 1,000,000-byte raw body cap, authentication-first processing, uniform document 404 responses, and response security headers.
- Added [API security tests](../test/api-security.test.ts) for all 28 matrix scenario IDs and [repository unit tests](../test/repository.test.ts). Latest local run: **34 passing, 0 failing, 0 skipped** under Node 26 LTS. Cloud-only JWT variants of C03 remain pending.
- Verified a clean `npm ci`, strict type check, build and full `npm audit`; the final lockfile reported **0 npm advisories**. OpenAPI 0.1.1 lint passed with one documentation warning because the repository has no declared license.
- Completed a bounded [independent localhost assessment](../security/assessments/TASK-005-report.md) with 42 black-box probes and source review. The [reproducible collection](../security/assessments/local-api.collection.mjs) passed its assertions. No security vulnerability was confirmed in this scope. Filed [F-2026-001](../security/findings/F-2026-001-uppercase-uuid-lookup.md) as an informational functional defect: uppercase UUID lookup returns 404 for an owned document. No remediation was made.

## Pending

1. Review TASK-005 evidence and the functional defect. Reconcile the user's manual assessment results when supplied; they were absent from the task text and repository at assessment time. After review, resolve the uppercase UUID behavior with a regression test.
2. Design and statically review Terraform. Secure CI/CD and GitHub OIDC remain P0 portfolio objectives, with deployment approval-gated.
3. Review pricing, budget, IAM and teardown before requesting cloud approval.
4. With approval, gather bounded cloud, DAST and monitoring evidence; then assess residual risks and tear down.

## Open decisions

- Delete order, retry/idempotency, and orphan cleanup when metadata and bytes live in different cloud stores.
- Rate and total-document limits for the future public endpoint; the 100,000-byte per-document limit does not bound total spend.
- API Gateway variant, DynamoDB capacity mode, Terraform state location, and deployment region, based on current cost and security review.
- GitHub repository features available for CodeQL and other CI integrations.
- Whether Mocha's patched transitive overrides can be removed after a future upstream release.
- Repository license is undeclared; the OpenAPI lint warning remains until a license decision is made.

See [ADRs](security-decisions.md) for context and trade-offs. These proposed choices are not implemented controls.

## Risks and blockers

- **Schedule:** 48 hours is insufficient to treat every named security tool and AWS feature as mandatory. Prioritize authorization assessment, fix/regression evidence, least-privilege review, basic CI gates, and teardown.
- **Cost:** $0–5/month cannot be guaranteed. Free-tier eligibility, traffic, logs, storage, and delayed billing require review before deployment.
- **Security:** The local adapter validates only server-configured opaque test tokens. It does not verify JWT signature, issuer, audience, or expiry. The 404 body is uniform but timing may differ. No rate or total-document quota exists; in-memory data disappears on restart. Cloud deletion consistency remains open.
- **Assessment boundary:** 42 local probes and code review did not measure high-volume DoS, 404 timing leakage, or cloud controls. Default Express HEAD/OPTIONS behavior and route case/trailing-slash acceptance need a deliberate contract decision before deployment.
- **Cloud gate:** No AWS provisioning until the user reviews a concrete plan and explicitly approves it.

## Next recommended task: review and remediate confirmed functional defect

Review the [TASK-005 report](../security/assessments/TASK-005-report.md) and any user manual evidence before changing code. Then timebox a small fix. Acceptance criteria:

1. Decide whether valid uppercase UUIDs should resolve to the same document; align contract and parser/repository behavior. If accepted, document the reason explicitly.
2. If fixing, normalize IDs and add positive owner and negative cross-user regression tests for uppercase IDs. Verify the original-case paths and identical unauthorized/missing 404 bodies still pass.
3. Re-run the full API security suite and localhost assessment collection; record actual results and update F-2026-001 only with verified remediation evidence.
4. Decide whether to restrict or document HEAD/OPTIONS and route variants before a public deployment; keep cloud-only JWT, S3, IAM, rate and cost controls pending.
