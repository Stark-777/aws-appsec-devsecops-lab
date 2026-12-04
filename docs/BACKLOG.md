# Prioritized engineering backlog

**Current phase:** TASK-007 secure CI/CD on `feature/secure-ci-pipeline`; see [PROGRESS](PROGRESS.md) and the [pipeline design](security-pipeline.md). Secure CI/CD takes priority over Terraform preparation at the owner's direction. P0 marks core portfolio objectives, even when a later dependency prevents immediate implementation.

## Completed tasks

- Define the five-route [OpenAPI contract](api-contract.yaml), 100,000-byte UTF-8 limit, owner-only model, and two-user [authorization matrix](authorization-matrix.md).
- Expand [STRIDE threats](../security/threat-model/README.md) into route-specific risk, control, residual-risk and planned-test entries.
- Implement the five local Express routes, injected synthetic identity provider, owner-scoped in-memory repository, bounded raw JSON validation, and [Mocha/Chai security tests](../test/api-security.test.ts). No AWS calls.
- Review the local security boundaries and run a [42-probe localhost collection](../security/assessments/local-api.collection.mjs). Record one informational functional defect, [F-2026-001](../security/findings/F-2026-001-uppercase-uuid-lookup.md); no security vulnerability confirmed in the tested scope.
- Normalize accepted uppercase/mixed-case UUIDs before lookup and add owner/cross-user regressions. Preserve owner-scoped repository operations; verify 36 tests and the 42-probe collection locally. OpenAPI 0.1.2 and ADR-010 record the accepted behavior.
- Implement CI, SAST, SCA, and secrets jobs with pinned actions/tools, documented gates, and isolated negative probes. Enforcement still depends on owner-approved branch protection settings.

## Pending engineering tasks

| Priority | Task | Dependency | Done when |
| --- | --- | --- | --- |
| P0 | Reconcile user manual assessment results | User supplies actual observations | Record the four reported scenario outcomes as observed, with statuses/body evidence only if supplied; compare with independent results. |
| P0 | Review route surface and public resource budgets | Local assessment | Decide HEAD/OPTIONS and path variants; define rate, total-count/bytes and pagination requirements before deployment. |
| P0 | Record and remediate any later confirmed security findings | Reproduced assessment evidence | Reproduction, cause, fix and regression linked; no issue is invented from a hypothesis. |
| P0 | Apply main-branch required checks and PR protection | Owner approval after verified PR runs | Four named jobs required, force push/deletion blocked, no unavailable second reviewer; test enforcement. No settings change in TASK-007. |
| P0 | Add Terraform state/plan secret exclusions before IaC files | Before Terraform | State and plan artifacts cannot be staged accidentally. |
| P0 | Design least-privilege Terraform, private S3 and data stores | Stable contract | Plan and IAM review; Checkov findings triaged; no apply. |
| P0 | Prepare cost estimate, inventory, teardown and approval packet | Terraform plan | Current pricing and alerts verified for review. |
| P0 | Add IaC scanning to security workflow | Terraform files exist | Checkov rules and gate reviewed; findings triaged without weakening existing four checks. |
| P0 | Implement constrained GitHub OIDC deployment role | Approved Terraform and cloud gate | Trust and permission policies reviewed; no static key; deployment only after explicit approval. |
| P1 | Run approved cloud integration and authenticated ZAP tests | Approved target | Authorization evidence, scoped report and cost check. |
| P1 | Add security logging and incident exercise | Approved deployment | Correlated redacted events and runbook. |
| P1 | Final assessment, interview story and teardown | Prior stages | Claims link to evidence; residual risks and charges documented. |
| Stretch | Add CodeQL, extra Semgrep rules, Trivy container scanning if Docker is used, and CycloneDX SBOM | Core CI stable | Each added tool answers a distinct question and has a maintained gate or documented report. |
| Stretch | Add sharing/admin routes, CloudTrail data events, or cloud-hosted DAST | Core evidence and cost review | Authorization and cost impact documented before implementation. |

**Next recommended task after TASK-007 review:** approve and apply the documented four required checks, then begin Terraform state/plan exclusions and offline design. No AWS provisioning is part of either step.
