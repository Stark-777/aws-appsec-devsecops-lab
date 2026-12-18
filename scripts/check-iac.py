"""Checkov gate. Only sanitized counts and rule/resource pairs leave the process."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

VERSION = "3.4.15"
RULE = "CKV_AWS_53"
EXCEPTIONS = {
    "aws_s3_bucket.documents": {"CKV_AWS_18", "CKV2_AWS_62", "CKV_AWS_144", "CKV_AWS_145", "CKV_AWS_21"},
    "aws_dynamodb_table.metadata": {"CKV_AWS_28", "CKV_AWS_119"},
    "aws_cloudwatch_log_group.api": {"CKV_AWS_338", "CKV_AWS_158"},
}


def scan(directory, extra=()):
    return subprocess.run(["checkov", "-d", str(directory), "--framework", "terraform",
                           "--skip-download", "--output", "json", *extra], capture_output=True)


def parse(process):
    data = json.loads(process.stdout)
    stats = data["summary"]
    if stats["checkov_version"] != VERSION or stats["parsing_errors"] or not stats["resource_count"]:
        raise ValueError("Incomplete scan")
    counts = {}
    for key in ("passed", "skipped", "failed"):
        rows = data["results"][key + "_checks"]
        if len(rows) != stats[key]:
            raise ValueError("Inconsistent report")
        counts[key] = len(rows)
    if process.returncode != int(counts["failed"] > 0):
        raise ValueError("Unexpected exit")
    return counts, data["results"]


def negative():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "probe.tf").write_text(
            'resource "aws_s3_bucket_public_access_block" "probe" {\n'
            '  bucket = "synthetic-probe"\n  block_public_acls = false\n}\n')
        probe = scan(folder, ["--check", RULE])
    _, results = parse(probe)
    ids = [item["check_id"] for item in results["failed_checks"]]
    return dict(rule=RULE, exit=probe.returncode, cleaned=not folder.exists(),
                detected=ids == [RULE] and probe.returncode == 1)


def main():
    out = Path(os.environ["RUNNER_TEMP"]) / "reports-iac"
    out.mkdir()
    report = {"version": VERSION, "decision": "SCANNER ERROR"}
    code = 0
    try:
        process = scan("infrastructure/terraform")
        code = process.returncode
        report["exit"] = code
        counts, results = parse(process)
        if not counts["passed"] or RULE not in {r["check_id"] for r in results["passed_checks"] + results["failed_checks"]}:
            raise ValueError("Missing baseline")
        report["counts"] = counts
        for kind in ("skipped", "failed"):
            report[kind] = sorted((item["check_id"], item["resource"])
                                  for item in results[kind + "_checks"])
        expected = sorted((rule, resource) for resource, rules in EXCEPTIONS.items() for rule in rules)
        proof = report["synthetic"] = negative()
        if not proof["detected"] or not proof["cleaned"]:
            raise ValueError("Negative check failed")
        if code or report["skipped"] != expected:
            report["decision"] = "FAILED"
        else:
            report["decision"] = "PASSED WITH WARNINGS" if counts["skipped"] else "PASSED"
    except Exception as exc:
        report["error"] = type(exc).__name__
    failed = report["decision"] in ("FAILED", "SCANNER ERROR")
    if failed:
        print("::error::Checkov gate failed. Inspect reports-iac and compare skips with ADR-014.")
    (out / "checkov.json").write_text(json.dumps(report, indent=2))
    summary = (f"## Checkov CE {VERSION} — {report['decision']}\n\n"
               f"Static infrastructure/terraform scan · {report.get('counts', 'counts unavailable')}\n\n"
               f"Blocking failures and unapproved skips · ADR-014 exceptions require review\n\n"
               f"Synthetic S3 check · {report.get('synthetic', 'unverified')}\n\n"
               "Artifact reports-iac · No AWS behavior verified.")
    print(summary)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as stream:
            print(summary, file=stream)
    return code or int(failed)


if __name__ == "__main__":
    sys.exit(main())
