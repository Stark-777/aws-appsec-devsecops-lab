# Prioritized engineering backlog

**Current phase:** TASK-006 UUID normalization implemented on `fix/uuid-normalization`; see [PROGRESS](PROGRESS.md), the [assessment report](../security/assessments/TASK-005-report.md), and [F-2026-001](../security/findings/F-2026-001-uppercase-uuid-lookup.md). Pick one well-defined task at a time. P0 marks core portfolio objectives, even when a later dependency prevents immediate implementation.

## Completed tasks

- Define the five-route [OpenAPI contract](api-contract.yaml), 100,000-byte UTF-8 limit, owner-only model, and two-user [authorization matrix](authorization-matrix.md).
- Expand [STRIDE threats](../security/threat-model/README.md) into route-specific risk, control, residual-risk and planned-test entries.
- Implement the five local Express routes, injected synthetic identity provider, owner-scoped in-memory repository, bounded raw JSON validation, and [Mocha/Chai security tests](../test/api-security.test.ts). No AWS calls.
- Review the local security boundaries and run a [42-probe localhost collection](../security/assessments/local-api.collection.mjs). Record one informational functional defect, [F-2026-001](../security/findings/F-2026-001-uppercase-uuid-lookup.md); no security vulnerability confirmed in the tested scope.
- Normalize accepted uppercase/mixed-case UUIDs before lookup and add owner/cross-user regressions. Preserve owner-scoped repository operations; verify 36 tests and the 42-probe collection locally. OpenAPI 0.1.2 and ADR-010 record the accepted behavior.

## Pending engineering tasks

| Priority | Task | Dependency | Done when |
| --- | --- | --- | --- |
| P0 | Reconcile user manual assessment results | User supplies actual observations | Record the four reported scenario outcomes as observed, with statuses/body evidence only if supplied; compare with independent results. |
| P0 | Review route surface and public resource budgets | Local assessment | Decide HEAD/OPTIONS and path variants; define rate, total-count/bytes and pagination requirements before deployment. |
| P0 | Record and remediate any later confirmed security findings | Reproduced assessment evidence | Reproduction, cause, fix and regression linked; no issue is invented from a hypothesis. |
| P0 | Add Terraform state/plan secret exclusions before IaC files | Before Terraform | State and plan artifacts cannot be staged accidentally. |
| P0 | Design least-privilege Terraform, private S3 and data stores | Stable contract | Plan and IAM review; Checkov findings triaged; no apply. |
| P0 | Prepare cost estimate, inventory, teardown and approval packet | Terraform plan | Current pricing and alerts verified for review. |
| P0 | Add secure CI/CD with reproducible tests, secrets and dependency checks, one SAST engine, and IaC scanning | API and IaC | Selected checks run with documented gates and triage; minimal workflow permissions and no static AWS keys. |
| P0 | Implement constrained GitHub OIDC deployment role | Approved Terraform and cloud gate | Trust and permission policies reviewed; no static key; deployment only after explicit approval. |
| P1 | Run approved cloud integration and authenticated ZAP tests | Approved target | Authorization evidence, scoped report and cost check. |
| P1 | Add security logging and incident exercise | Approved deployment | Correlated redacted events and runbook. |
| P1 | Final assessment, interview story and teardown | Prior stages | Claims link to evidence; residual risks and charges documented. |
| Stretch | Add CodeQL, extra Semgrep rules, Trivy container scanning if Docker is used, and CycloneDX SBOM | Core CI stable | Each added tool answers a distinct question and has a maintained gate or documented report. |
| Stretch | Add sharing/admin routes, CloudTrail data events, or cloud-hosted DAST | Core evidence and cost review | Authorization and cost impact documented before implementation. |

**Next recommended task:** Terraform safety prework, beginning with state/plan secret exclusions and an offline workflow. The measurable acceptance criteria are in [PROGRESS](PROGRESS.md). No AWS provisioning is part of that task.
