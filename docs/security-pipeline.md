# SecureDocs CI and security gates

## Scope and current enforcement

Two GitHub Actions workflows run on pull requests targeting `main`, pushes to `main`, and manual dispatch. [CI](../.github/workflows/ci.yml) has one job, `CI / API tests`; [Security](../.github/workflows/security.yml) has four independent jobs: `Security / SAST`, `Security / dependency audit`, `Security / secrets` and `Security / IaC`. No path filters, paid service, AWS keys, deployment role, or `pull_request_target` trigger is used. The original four jobs are required. IaC awaits owner review.

| Job | Blocking command | Gate | Scope |
| --- | --- | --- | --- |
| CI / API tests | `npm ci`; `npm run typecheck`; `npm run build`; `npm test`; `node security/assessments/local-api.collection.mjs` | Any nonzero exit fails the job. | Locked dependencies, TypeScript, 36 unit/API tests, 42 localhost probes. |
| Security / SAST | `semgrep scan --config security/semgrep-rules.yml --error --strict --metrics=off src test security/assessments` | Findings, invalid rules, and scanner errors fail. | Reviewed local JavaScript/TypeScript rules. |
| Security / dependency audit | `npm audit --audit-level=high` | High and critical advisory findings fail; lower levels remain visible in output. Audit execution errors also fail. | Committed root `package-lock.json`, production and development dependencies. |
| Security / secrets | `gitleaks git --redact --no-banner --log-opts='--all' .` | Findings or scanner failures fail. | Full fetched Git history, including the PR merge ref and its changes. |

Each job also runs an isolated negative gate probe. Those probes generate temporary synthetic fixtures, require the corresponding blocking command to exit 1 with an expected finding/test signal, and remove the fixtures. A successful probe wrapper means the bad fixture was rejected; it does not mean the bad fixture passed the gate. The main CI commands still run against the real repository without `continue-on-error`.

## Tool and rule choices

- Node `26.13.1` comes from `.nvmrc`; `actions/setup-node` reads that file and the workflow compares the installed version to it. `npm ci` uses the committed lockfile. The runner is `ubuntu-24.04`; the first PR logs confirmed Node 26.13.1 set up and executed there.
- `actions/checkout` v7.0.1 is pinned to commit `3d3c42e5aac5ba805825da76410c181273ba90b1`; `actions/setup-node` v7.1.0 is pinned to `949feb2413d6458794dcd2491c4babbbce0c15c1`. These full commit IDs were resolved from their official release refs on 2026-12-04. Dependency caching is disabled to avoid an unnecessary cache write capability for untrusted PR runs.
- Semgrep Community Edition is pinned to Python package `1.187.0` in an isolated runner virtual environment. The [three checked-in rules](../security/semgrep-rules.yml) block direct `eval`/`Function` dynamic execution, selected shell-exec forms, and direct reads of `X-User-Id` as identity. The repository commit pins rule content. This curated set is deliberately small; it does not prove absence of BOLA, taint flows, indirect shell calls, or other vulnerabilities. PyPI's transport/package provenance is used, but transitive Python dependencies are not hash locked; this remains a supply-chain limitation.
- `npm audit` is built into the pinned Node/npm toolchain and evaluates the committed lockfile. It does not modify dependencies. No exceptions are configured. Advisory data and registry availability can change; the command's exit status and output must be inspected.
- Gitleaks open-source `8.30.1` is downloaded from its official release and its Linux x64 archive is checked against the release's SHA-256 digest `551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb` before extraction. `--redact` prevents matched values from appearing in scanner output. The default rule set is versioned with the scanner. Pattern-based detection can miss secrets; history scanning does not replace manual staged review.

## Threats and hardening

Untrusted PR code can execute inside GitHub-hosted jobs. Both workflows grant only `contents: read`, disable persisted checkout credentials, use no project secrets, and give no AWS or OIDC deployment permissions. Full action SHAs reduce action-tag substitution risk. Workflow concurrency cancels stale runs for the same PR/ref; each job has a timeout. Separate jobs keep a failing scanner visible instead of letting another check mask it. GitHub-hosted `ubuntu-24.04` is an ephemeral runner; no self-hosted runner or private network is exposed.

These controls do not make a malicious workflow edit safe. A PR author can propose changes to the workflow or local rules. Review those changes carefully before merging. The single-maintainer repository cannot use an unavailable second reviewer as a control. Required checks are effective only after branch protection is configured and only for the workflows that actually run. Do not treat a green badge as proof of application security.

## Reproduce and interpret results

From the repository root with Node 26.13.1:

```sh
npm ci
npm run typecheck
npm run build
npm test
node security/assessments/local-api.collection.mjs
npm audit --audit-level=high
bash scripts/validate-negative-gate.sh test
bash scripts/validate-negative-gate.sh sca
bash scripts/validate-negative-gate.sh secrets
```

The localhost collection creates random synthetic credentials in memory and starts a server bound to `127.0.0.1`. It terminates that process after the run, escalating to `SIGKILL` if needed. The negative test runner creates a temporary failing Mocha test and removes both source and compiled output. The audit probe uses `npm install --package-lock-only --ignore-scripts` in a disposable directory, so it neither installs nor executes the known-vulnerable package. The Gitleaks probe constructs a fake access-key-shaped string at runtime, redacts findings, and deletes the fixture. None of these fixtures belong in application source or Git history.

On a Linux runner with Semgrep CE 1.187.0 installed:

```sh
semgrep scan --config security/semgrep-rules.yml --error --strict --metrics=off src test security/assessments
bash scripts/validate-negative-gate.sh sast
```

On macOS x86_64 in this workspace, Python is 3.9 and Semgrep 1.187.0 requires Python 3.10 or newer; that local SAST command was not executed. The PR's Linux job is the authoritative SAST run.

### Verification evidence

| Check | Actual result at authoring time |
| --- | --- |
| `npm ci`, typecheck, build, `npm test`, and 42-probe collection | Exit 0; 36 Mocha tests passing and 42 local probes passing. |
| `npm audit --audit-level=high` | Exit 0; zero vulnerabilities reported. The first sandboxed attempt could not reach npm DNS; the successful network-enabled rerun is the reported audit result. |
| Local deliberately failing test | `npm test` exited 1 with `CI_NEGATIVE_TEST_SIGNAL`; wrapper passed; fixture removed. |
| Local fake credential | Gitleaks `dir --redact` exited 1 with `aws-access-token`; wrapper passed; fixture removed. |
| Local vulnerable lockfile | `npm audit --audit-level=high --package-lock-only` exited 1 with a lodash advisory; wrapper passed; no package installed. |
| GitHub workflow syntax | Actionlint 1.7.12 verified both YAML files, exit 0; its archive SHA-256 matched the official release digest. `bash -n` also passed for the negative-gate script. |
| GitHub CI run for commit `8344678` | [Run 47395416562](https://github.com/Stark-777/aws-appsec-devsecops-lab/actions/runs/47395416562) succeeded on `ubuntu-24.04` with Node 26.13.1, 36 tests passing, 42 probes passing, and the synthetic failing test rejected with exit 1. |
| GitHub Security run for commit `8344678` | [Run 47395416567](https://github.com/Stark-777/aws-appsec-devsecops-lab/actions/runs/47395416567) succeeded: Semgrep CE 1.187.0 ran 3 local rules on 9 files with 0 findings; npm audit reported 0 vulnerabilities; Gitleaks 8.30.1 scanned 7 fetched commits with no leaks. All three security negative probes produced exit 1 with expected signals. |
| Local Semgrep positive and negative scan | Not run on this Mac; Linux PR SAST job above is the evidence. |

## Findings, failures, and exceptions

A failed gate blocks merge once the four checks are required. First distinguish a real finding, a scanner/configuration failure, and a transient registry/download failure. Fix or document the root cause and rerun; do not use `continue-on-error` or raise thresholds merely to turn a check green. For a false positive, record the rule, location, reason, reviewer, expiration, and a narrowly scoped suppression in a finding or decision record. Do not broadly disable a scanner or its job. For a genuine high/critical dependency advisory, update or replace the package and retest; any temporary exception needs a concrete risk owner, compensating control, and expiry. Exposed real secrets must be revoked/rotated and removed from future use; rewriting public Git history requires separate review.

## Merge enforcement

Read-only inspection of active ruleset 29450682 found the default branch main targeted without exclusions, PRs required with zero approvals, strict up-to-date checks for the four jobs above from GitHub Actions (15368), force pushes and deletion blocked, no bypass actors and current-user bypass set to never. No settings changed during validation.

[Disposable PR #7](https://github.com/Stark-777/aws-appsec-devsecops-lab/pull/7) was open and non-draft for both samples. GitHub reported MERGEABLE for conflict detection throughout.

| Head | CI | Security | GitHub merge state |
| --- | --- | --- | --- |
| bfc0cc5 | [One deliberate Mocha failure](https://github.com/Stark-777/aws-appsec-devsecops-lab/actions/runs/49453683880) | [All three passed](https://github.com/Stark-777/aws-appsec-devsecops-lab/actions/runs/49453683782) | BLOCKED with CI the only failed requirement |
| bd9ff97 | [Failing test removed, success](https://github.com/Stark-777/aws-appsec-devsecops-lab/actions/runs/49453893702) | [All three passed](https://github.com/Stark-777/aws-appsec-devsecops-lab/actions/runs/49453893680) | CLEAN |

The PR was closed unmerged. This measures GitHub policy state without attempting a merge or testing each scanner failure separately.

## Seven-day reports

Open Actions → workflow run → Artifacts. Read the job summaries and annotations for decisions. Each ZIP includes negative.json with synthetic gate name, wrapper exit and verified blocking exit when confirmed.

| Artifact | Additional contents |
| --- | --- |
| reports-test | junit.xml (Mocha xUnit), assessment.json (42 loopback probe IDs, methods, statuses and byte counts after success) |
| reports-sast | semgrep.sarif with rule IDs and coordinates |
| reports-sca | audit.json with npm counts and package severities |
| reports-secrets | gitleaks.json with only rule, file, line and commit |

[The wrapper](../scripts/report.py) writes selected fields to runner temporary storage. Upload runs even on failure and cannot undo a failed step. Setup failures, cancellation or invalid output can leave reports unavailable. A failed Mocha run skips the collection. Treat filenames, package names and test titles as public. Keep real data out of the repository.

PASSED means no blocking result or warning. PASSED WITH WARNINGS surfaces skipped tests or lower severity advisories. Low and Moderate emit warnings even alongside High or Critical. Either blocking severity yields FAILED and an error annotation. Invalid output, inconsistent exits or unverified gate operation produce SCANNER ERROR and an error annotation. Investigate errors before interpreting counts.

Run `python3 -B scripts/report_test.py` for isolated synthetic npm cases. Local observed exits were 0 for clean, Low and Moderate, 1 for High, Critical, mixed and malformed JSON, and 2 for simulated scanner failure. Assertions check annotations, summaries and exit propagation. These fixtures make no claims about the project lockfile. To reproduce a real job after its setup, export RUNNER_TEMP to a fresh temporary directory and GITHUB_STEP_SUMMARY to a file within it, then run `python3 scripts/report.py sca` or substitute test, sast or secrets.

### Failure publication evidence

On [PR #8](https://github.com/Stark-777/aws-appsec-devsecops-lab/pull/8) at 44a9919, [CI](https://github.com/Stark-777/aws-appsec-devsecops-lab/actions/runs/49454627518) failed and GitHub reported BLOCKED while [Security](https://github.com/Stark-777/aws-appsec-devsecops-lab/actions/runs/49454627541) passed. The downloaded reports-test artifact 16839787743 contained 37 cases, one deliberate failure with trace removed and zero skips. The separate synthetic test probe also saw the extra failure and could not verify its exact one-failure signal. Its wrapper exit was 1 and verifiedBlockingExit was null. The temporary test was then removed.

## Remaining limitations

No cloud OIDC, AWS deployment, real JWT validation, DAST, or production rate control is established by these workflows. Secrets and SAST scans are pattern-based and require human review. GitHub-hosted runner usage is expected to fit the user's $0 target for this public repository, but current billing/limits must be verified in the account before claiming actual $0 spend.

## Terraform security

The fifth job runs [offline instructions](../infrastructure/terraform/README.md) with pinned Linux Terraform and Checkov CE 3.4.15. No cloud credentials. The Checkov summary covers the static scan only. A subsequent validation or mocked test failure still fails the job. Download reports-iac/checkov.json within seven days. Only rule/resource pairs, counts, version, decision, exit and synthetic evidence are retained. Installation failures can prevent report creation.

The first local static scan exited 1 with 30 passes and nine failures. After [ADR-014](security-decisions.md#adr-014--synthetic-storage-exceptions) review the scan exited 0 with 30 passes, nine scoped skips, zero failures and zero parse errors. The wrapper rejects different skips, malformed output, missing baseline checks and scanner errors. Checkov transitive dependencies are not locked. Review scanner, fixture, skip and workflow changes manually.

The wrapper created an isolated S3 public access block with block_public_acls false. Expected CKV_AWS_53 and exit 1. Observed that rule and exit 1, and confirmed the temporary directory no longer existed. No AWS call or fixture retention. Repeat with python3 scripts/check-iac.py using the documented environment.
