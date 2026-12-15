#!/usr/bin/env bash
set -euo pipefail

# Isolated gate probes. They deliberately fail the same blocking commands used
# by CI, then verify the expected signal. No fixture is committed or retained.
mode="${1:?use test, sast, sca, or secrets}"
scratch="$(mktemp -d)"
fixture_test='test/ci-gate-negative.test.ts'
created=false
cleanup() {
  if [[ "$created" == true ]]; then
    rm -f -- "$fixture_test" 'dist/test/ci-gate-negative.test.js'
  fi
  rm -rf -- "$scratch"
}
trap cleanup EXIT

case "$mode" in
  test)
    test ! -e "$fixture_test"
    test ! -e dist/test/ci-gate-negative.test.js
    created=true
    cat > "$fixture_test" <<'TEST'
import { strict as assert } from 'node:assert';
describe('CI negative gate fixture', () => {
  it('must fail', () => assert.fail('CI_NEGATIVE_TEST_SIGNAL'));
});
TEST
    if npm test > "$scratch/output" 2>&1; then
      echo 'ERROR: npm test accepted a deliberately failing test' >&2
      exit 1
    else
      result=$?
    fi
    test "$result" -eq 1
    grep -q 'CI_NEGATIVE_TEST_SIGNAL' "$scratch/output"
    grep -q '1 failing' "$scratch/output"
    ;;
  sast)
    mkdir "$scratch/fixture"
    printf '%s\n' "eval('2+2');" > "$scratch/fixture/unsafe.ts"
    if semgrep scan --config security/semgrep-rules.yml --error --strict --metrics=off "$scratch/fixture/unsafe.ts" > "$scratch/output" 2>&1; then
      echo 'ERROR: Semgrep accepted the unsafe-code fixture' >&2
      exit 1
    else
      result=$?
    fi
    test "$result" -eq 1
    grep -q 'securedocs.no-eval' "$scratch/output"
    ;;
  sca)
    mkdir "$scratch/fixture"
    printf '{"name":"synthetic-audit-fixture","version":"1.0.0","private":true}\n' > "$scratch/fixture/package.json"
    npm install --package-lock-only --ignore-scripts --no-audit --prefix "$scratch/fixture" 'lodash@4.17.20' > "$scratch/install-output" 2>&1
    test ! -d "$scratch/fixture/node_modules"
    if npm audit --audit-level=high --package-lock-only --prefix "$scratch/fixture" > "$scratch/output" 2>&1; then
      echo 'ERROR: npm audit accepted a known high-advisory lockfile' >&2
      exit 1
    else
      result=$?
    fi
    test "$result" -eq 1
    grep -q 'lodash' "$scratch/output"
    ;;
  secrets)
    mkdir "$scratch/fixture"
    printf '%s%s\n' 'AWS_ACCESS_KEY_ID=AKIA' 'Z3XY7QWERTYUIOP2' > "$scratch/fixture/fake.env"
    if gitleaks dir --redact --no-banner --verbose "$scratch/fixture" > "$scratch/output" 2>&1; then
      echo 'ERROR: Gitleaks accepted the fake-credential fixture' >&2
      exit 1
    else
      result=$?
    fi
    test "$result" -eq 1
    grep -q 'aws-access-token' "$scratch/output"
    ;;
  *)
    echo 'Use test, sast, sca, or secrets' >&2
    exit 2
    ;;
esac
echo "Validated $mode negative gate: blocking command exited $result with the expected signal"
