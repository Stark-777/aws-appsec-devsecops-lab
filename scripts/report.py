"""Run a gate and publish only selected fields from private scanner output."""
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

TOOLS = {
    'test': ('Mocha and Node', 'API tests and loopback probes', 'Synthetic identities only'),
    'sca': ('npm audit', 'Root lockfile including development packages', 'Registry snapshot only'),
    'sast': ('Semgrep CE', 'src, test and assessment scripts', 'Three local pattern rules'),
    'secrets': ('Gitleaks', 'Fetched Git history', 'Pattern detection only'),
}


def audit(data):
    counts = data['metadata']['vulnerabilities']
    keys = ['info', 'low', 'moderate', 'high', 'critical']
    if 'error' in data or any(type(counts[k]) is not int or counts[k] < 0 for k in keys):
        raise ValueError()
    if sum(counts[k] for k in keys) != counts['total']:
        raise ValueError()
    return counts['high'] + counts['critical'], sum(counts[k] for k in keys[:3]), ', '.join(
        f'{k} {counts[k]}' for k in keys)


def decision(code, blocking, warnings):
    if code != int(bool(blocking)):
        return 'SCANNER ERROR'
    return 'FAILED' if blocking else 'PASSED WITH WARNINGS' if warnings else 'PASSED'


def save(path, data):
    path.write_text(json.dumps(data, indent=2))


def evaluate(mode, raw, out):
    if mode == 'test':
        suite = ET.parse(raw).getroot()
        cases = suite.findall('testcase')
        if not cases or len(cases) != int(suite.attrib['tests']):
            raise ValueError()
        for failure in suite.iter('failure'):
            failure.clear()
            failure.text = 'Assertion failed. Reproduce locally.'
        failed = len(suite.findall('testcase/failure'))
        suite.set('errors', '0')
        suite.set('failures', str(failed))
        ET.ElementTree(suite).write(out / 'junit.xml', encoding='utf-8')
        return failed, int(suite.attrib['skipped']), f'{len(cases)} tests, {failed} failed'
    data = json.loads(raw.read_text())
    if mode == 'sca':
        counts = audit(data)
        save(out / 'audit.json', dict(metadata=data['metadata'], packages={
            name: item['severity'] for name, item in data['vulnerabilities'].items()}))
        return counts
    if mode == 'secrets':
        if not isinstance(data, list):
            raise ValueError()
        save(out / 'gitleaks.json', [{k: item[k] for k in ('RuleID','File','StartLine','Commit')}
                                     for item in data])
        return len(data), 0, f'{len(data)} matches'
    run, = data['runs']
    results = run['results']
    if not isinstance(results, list) or any(
            not i['executionSuccessful'] for i in run.get('invocations', [])):
        raise ValueError()
    # Retain rule and source coordinates only. SARIF snippets may contain secrets.
    safe = []
    for item in results:
        loc = item['locations'][0]['physicalLocation']
        safe.append(dict(ruleId=item['ruleId'], level='error', message=dict(text=item['ruleId']),
                         locations=[dict(physicalLocation=dict(
                             artifactLocation=dict(uri=loc['artifactLocation']['uri']),
                             region=dict(startLine=loc['region']['startLine'])))]))
    save(out / 'semgrep.sarif', dict(version='2.1.0', runs=[
        dict(tool=dict(driver=dict(name='Semgrep')), results=safe)]))
    return len(results), 0, f'{len(results)} results'


def main(mode):
    tool, scope, limit = TOOLS[mode]
    out = Path(os.environ['RUNNER_TEMP']) / ('reports-' + mode)
    out.mkdir()
    version = detail = 'unavailable'
    status = 'SCANNER ERROR'
    code = None
    totals = 'Counts unavailable'
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / 'raw'
        commands = {
            'test': ['npm','test','--','--reporter','xunit','--reporter-option',f'output={raw}'],
            'sca': ['npm','audit','--audit-level=high','--json'],
            'sast': ['semgrep','scan','--config','security/semgrep-rules.yml','--error','--strict',
                     '--metrics=off','--sarif','--output',str(raw),'src','test','security/assessments'],
            'secrets': ['gitleaks','git','--redact','--no-banner','--log-opts=--all',
                        '--report-format=json','--report-path',str(raw),'.']
        }
        try:
            command = commands[mode]
            version = subprocess.check_output([command[0], 'version' if mode == 'secrets' else '--version'],
                                              text=True).strip()
            if mode == 'test':
                version = json.loads(Path('node_modules/mocha/package.json').read_text())['version'] + ' / ' + subprocess.check_output(['node','-v'], text=True).strip()
            result = subprocess.run(command, capture_output=True)
            code = result.returncode
            if mode == 'sca':
                raw.write_bytes(result.stdout)
            blocking, warnings, detail = evaluate(mode, raw, out)
            status = decision(code, blocking, warnings)
            if mode == 'test' and blocking and code == blocking:
                status = 'FAILED'
            if status == 'SCANNER ERROR':
                raise ValueError()
            totals = f'{blocking} blocking, {warnings} non-blocking'
            if warnings:
                print(f'::warning::{tool} {detail}')
            if mode == 'test' and code == 0:
                probe = subprocess.run(['node','security/assessments/local-api.collection.mjs'], capture_output=True)
                code = probe.returncode
                if code:
                    status = 'FAILED'
                    detail += ', assessment failed'
                else:
                    report = json.loads(probe.stdout)
                    if report['assertions'] != 'passed' or len(report['results']) != 42:
                        raise ValueError()
                    save(out / 'assessment.json', [{k: row[k] for k in ('id','method','status','bodyBytes')}
                                                   for row in report['results']])
                    detail += ', 42 probes passed'
        except Exception as error:
            status = 'SCANNER ERROR'
            detail = f'Incomplete result ({type(error).__name__})'
            if mode == 'sca':
                (out / 'audit.json').unlink(missing_ok=True)
            totals = 'Counts unavailable'
    negative = subprocess.run(['bash','scripts/validate-negative-gate.sh',mode]).returncode
    save(out / 'negative.json', dict(synthetic=True, gate=mode, wrapperExit=negative,
                                     verifiedBlockingExit=1 if negative == 0 else None))
    if negative and status != 'FAILED':
        status = 'SCANNER ERROR'
    if status in ('FAILED','SCANNER ERROR'):
        print(f'::error::{tool} {status} ({detail})')
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as summary:
        print(f'## {tool} {version} — {status}\n\n{scope} · {detail} · {totals}\n\n'
              f'Synthetic rejection {"unverified" if negative else "verified (exit 1)"} · '
              f'Artifact `reports-{mode}` · {limit}', file=summary)
    return code or int(status in ('FAILED','SCANNER ERROR'))


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
