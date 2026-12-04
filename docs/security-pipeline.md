# SecureDocs CI and security gates

## Scope and current enforcement

Two GitHub Actions workflows run on pull requests targeting `main`, pushes to `main`, and manual dispatch. [CI](../.github/workflows/ci.yml) has one job, `CI / API tests`; [Security](../.github/workflows/security.yml) has three independent jobs: `Security / SAST`, `Security / dependency audit`, and `Security / secrets`. No path filters, paid service, AWS keys, deployment role, or `pull_request_target` trigger is used. The jobs are intended as required merge checks; **GitHub branch protection is not currently configured**, so they are not yet enforced at merge time.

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

## Manual main-branch settings — approval required

Current read-only GitHub inspection found a public repository with default branch `main`, **no rulesets**, and `main` branch protection returned HTTP 404. The owner must configure protection after the first PR runs create these check names. This task does not change repository settings.

In **Settings → Rules → Rulesets → New branch ruleset**, target `main`, set enforcement to **Active**, and configure:

1. **Require a pull request before merging.** For this single-maintainer repository, do not require an unavailable second approval; set required approvals to zero if the UI exposes that field. Continue reviewing PRs manually.
2. **Require status checks to pass before merging** and select the exact four job contexts: `CI / API tests`, `Security / SAST`, `Security / dependency audit`, and `Security / secrets`. Require branches to be up to date before merging if available. Select GitHub Actions as the expected source when offered.
3. Enable **Block force pushes** and **Restrict deletions** for `main`.
4. Keep the bypass list empty or as narrow as the platform permits. Do not grant routine administrator bypass. Do not enable path-based exclusions that skip these checks.

Save only after the owner approves the settings. Then verify on a test PR that a failing required check prevents merge and a passing set permits it. GitHub settings and plan capabilities may change; confirm the labels in the live UI before applying. Rulesets affect `main`; merged historical PRs remain in history.

## Remaining limitations

No Terraform exists yet, so Checkov/IaC scanning is deferred to the Terraform task. No cloud OIDC, AWS deployment, real JWT validation, DAST, or production rate control is established by these workflows. Secrets and SAST scans are pattern-based and require human review. GitHub-hosted runner usage is expected to fit the user's $0 target for this public repository, but current billing/limits must be verified in the account before claiming actual $0 spend.
