# Project progress

- **As of:** 2026-12-04
- **Milestone:** TASK-007 secure CI/CD and security gates
- **Status:** TASK-006 was merged as PR [#5](https://github.com/Stark-777/aws-appsec-devsecops-lab/pull/5). TASK-007 workflows are in [PR #6](https://github.com/Stark-777/aws-appsec-devsecops-lab/pull/6), with first CI and Security runs successful. GitHub `main` currently has no branch protection or ruleset; required-check enforcement awaits owner approval. No cloud deployment, JWT/Cognito integration, or AWS resources exist.

## Completed

- Inspected the starter repository and preserved its existing `.gitignore`.
- Drafted the eight-week roadmap, architecture/trust boundaries, ASVS-aligned requirements, cost plan, ADRs, STRIDE worksheet, findings template, backlog, and project README.
- Reviewed scope against the 48-hour budget and separated minimum evidence from stretch tools and features.
- Defined the five-route [OpenAPI 3.1 contract](api-contract.yaml) and Alice/Bob [authorization matrix](authorization-matrix.md). Recorded the approved MVP choices in ADR-006 and updated route-specific STRIDE risks. These are design artifacts, not runtime evidence.
- Implemented the five local Express routes with separate identity, validation, service and owner-scoped in-memory repository layers. The local server binds to `127.0.0.1` and requires two distinct environment-supplied synthetic tokens.
- Added strict UTF-8 and duplicate-key rejection, a 100,000-byte decoded content cap, a separate 1,000,000-byte raw body cap, authentication-first processing, uniform document 404 responses, and response security headers.
- Added [API security tests](../test/api-security.test.ts) for all 28 matrix scenario IDs and [repository unit tests](../test/repository.test.ts). Latest local run: **34 passing, 0 failing, 0 skipped** under Node 26 LTS. Cloud-only JWT variants of C03 remain pending.
- Verified a clean `npm ci`, strict type check, build and full `npm audit`; the final lockfile reported **0 npm advisories**. OpenAPI 0.1.1 lint passed with one documentation warning because the repository has no declared license.
- Completed a bounded [independent localhost assessment](../security/assessments/TASK-005-report.md) with 42 black-box probes and source review. The [reproducible collection](../security/assessments/local-api.collection.mjs) passed its assertions. No security vulnerability was confirmed in this scope. Filed [F-2026-001](../security/findings/F-2026-001-uppercase-uuid-lookup.md) as an informational functional defect: uppercase UUID lookup returned 404 for an owned document before TASK-006.
- Remediated F-2026-001 locally by normalizing valid uppercase and mixed-case UUIDs before the unchanged owner-scoped lookup; documented ADR-010 and OpenAPI 0.1.2. New UUID-01/UUID-02 regressions cover owner access, cross-user metadata/content/deletion denial, unchanged owner data, and identical denied/missing 404 bodies. **36 tests passed, 0 failed, 0 skipped**; the **42-probe collection passed** with A29 now 200. The finding remains classified as a functional defect.
- TASK-006 local verification: `npm run typecheck`, `npm run build`, and `npm test` exited 0; `npm audit` reported 0 vulnerabilities. OpenAPI lint exited 0 with the existing one-warning missing-license condition. These results do not verify cloud behavior.
- Pre-commit review: `git diff --cached --check` passed; `gitleaks git --staged --redact --no-banner .` scanned the exact staged TASK-006 diff and found no leaks. A pattern scan does not prove that all sensitive information is absent.
- TASK-007 introduces a [CI pipeline](security-pipeline.md) with pinned checkout/setup-node actions, Node 26.13.1, four distinct jobs, Semgrep CE 1.187.0 with checked-in rules, npm audit High/Critical gate, and checksum-verified Gitleaks 8.30.1. PR #6's first [CI run](https://github.com/Stark-777/aws-appsec-devsecops-lab/actions/runs/47395416562) and [Security run](https://github.com/Stark-777/aws-appsec-devsecops-lab/actions/runs/47395416567) both succeeded. Branch protection is still absent, so these jobs do not yet block merging.
- Isolated local negative probes: a deliberate Mocha failure caused `npm test` exit 1; a fake access-key-shaped fixture caused Gitleaks exit 1; a lockfile-only lodash fixture caused `npm audit --audit-level=high` exit 1. Each wrapper verified its expected signal and removed temporary files. Local Semgrep 1.187.0 could not run on this macOS x86_64 / Python 3.9 environment. The Linux SAST job ran three rules on nine files (zero findings) and its synthetic unsafe-code probe exited 1 as expected.
- TASK-007 local positive verification: `npm ci`, typecheck, build, 36 Mocha tests, and 42 localhost probes exited 0; `npm audit --audit-level=high` found zero vulnerabilities. Actionlint 1.7.12 passed both workflow files after its archive hash was checked; `bash -n` passed the gate script. `gitleaks git --redact --no-banner --log-opts=--all .` scanned 11 existing commits and found no leaks. GitHub job results remain pending.

## Pending

1. Capture the owner's actual observed HTTP statuses and response details for the four manually executed TASK-005 scenarios. Only scenario execution was reported; results were not supplied, so [the report](../security/assessments/TASK-005-report.md) records them as not provided.
2. After PR #6 review and approval, configure the four required branch checks and PR protection; this repository currently has none. Recheck the latest PR runs before merge.
3. Design and statically review Terraform. GitHub OIDC remains P0, with deployment approval-gated.
4. Review pricing, budget, IAM and teardown before requesting cloud approval.
5. With approval, gather bounded cloud, DAST and monitoring evidence; then assess residual risks and tear down.

## Open decisions

- Delete order, retry/idempotency, and orphan cleanup when metadata and bytes live in different cloud stores.
- Rate and total-document limits for the future public endpoint; the 100,000-byte per-document limit does not bound total spend.
- API Gateway variant, DynamoDB capacity mode, Terraform state location, and deployment region, based on current cost and security review.
- GitHub repository features available for CodeQL and other CI integrations.
- Whether Mocha's patched transitive overrides can be removed after a future upstream release.
- Repository license is undeclared; the OpenAPI lint warning remains until a license decision is made.
- Main-branch protection and required-check settings need owner approval; no automated merge prevention is claimed yet.

See [ADRs](security-decisions.md) for context and trade-offs. These proposed choices are not implemented controls.

## Risks and blockers

- **Schedule:** 48 hours is insufficient to treat every named security tool and AWS feature as mandatory. Prioritize authorization assessment, fix/regression evidence, least-privilege review, basic CI gates, and teardown.
- **Cost:** $0–5/month cannot be guaranteed. Free-tier eligibility, traffic, logs, storage, and delayed billing require review before deployment.
- **Security:** The local adapter validates only server-configured opaque test tokens. It does not verify JWT signature, issuer, audience, or expiry. The 404 body is uniform but timing may differ. No rate or total-document quota exists; in-memory data disappears on restart. Cloud deletion consistency remains open.
- **Assessment boundary:** 42 local probes and code review did not measure high-volume DoS, 404 timing leakage, or cloud controls. Default Express HEAD/OPTIONS behavior and route case/trailing-slash acceptance need a deliberate contract decision before deployment.
- **Cloud gate:** No AWS provisioning until the user reviews a concrete plan and explicitly approves it.

## Next recommended task: enforce reviewed CI gates, then Terraform safety prework

After inspecting the TASK-007 PR jobs, ask the owner to apply the [documented main-branch settings](security-pipeline.md). Then start the next P0 infrastructure milestone with offline safety controls. Acceptance criteria:

1. Require the exact CI, SAST, dependency-audit and secrets job contexts on `main`; require PRs, block force pushes/deletion, and minimize bypass. Verify a failing check blocks merge.
2. Exclude Terraform state, plan, variable secrets and local provider files from commits; verify exclusions with synthetic fixtures.
3. Define the intended state backend and apply/no-apply workflow, IAM boundaries, region and current cost assumptions before any provisioning request.
4. Run only offline formatting, validation and scanning; do not apply or deploy AWS resources. GitHub OIDC remains P0.
