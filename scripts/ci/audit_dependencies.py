from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
ALLOWLIST_PATH = ROOT / "security" / "dependency-advisories.json"


def parse_allowlist(data: Any) -> dict[str, set[str]]:
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("dependency advisory allow-list must use schema_version 1")

    allowlist: dict[str, set[str]] = {"python": set(), "npm": set()}
    for ecosystem in allowlist:
        entries = data.get(ecosystem)
        if not isinstance(entries, list):
            raise ValueError(f"{ecosystem} allow-list must be a list")
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError(f"{ecosystem} allow-list entries must be objects")
            advisory_id = entry.get("id")
            reason = entry.get("reason")
            reviewed_on = entry.get("reviewed_on")
            if not isinstance(advisory_id, str) or not advisory_id.strip():
                raise ValueError(f"{ecosystem} allow-list entry is missing an id")
            if not isinstance(reason, str) or not reason.strip():
                raise ValueError(f"{ecosystem} allow-list entry {advisory_id} is missing a reason")
            if not isinstance(reviewed_on, str):
                raise ValueError(
                    f"{ecosystem} allow-list entry {advisory_id} is missing reviewed_on"
                )
            try:
                date.fromisoformat(reviewed_on)
            except ValueError as exc:
                raise ValueError(
                    f"{ecosystem} allow-list entry {advisory_id} has an invalid reviewed_on date"
                ) from exc
            if advisory_id in allowlist[ecosystem]:
                raise ValueError(f"duplicate {ecosystem} advisory id: {advisory_id}")
            allowlist[ecosystem].add(advisory_id)
    return allowlist


def npm_advisory_ids(
    vulnerabilities: dict[str, Any], package_name: str, seen: set[str] | None = None
) -> tuple[set[str], bool]:
    visited = set() if seen is None else set(seen)
    if package_name in visited:
        return set(), False
    visited.add(package_name)

    vulnerability = vulnerabilities.get(package_name)
    if not isinstance(vulnerability, dict):
        return set(), False

    advisory_ids: set[str] = set()
    resolved = True
    via = vulnerability.get("via", [])
    if not isinstance(via, list):
        return set(), False
    for source in via:
        if isinstance(source, dict):
            advisory_id = source.get("source")
            if advisory_id is None:
                resolved = False
            else:
                advisory_ids.add(str(advisory_id))
        elif isinstance(source, str):
            nested_ids, nested_resolved = npm_advisory_ids(vulnerabilities, source, visited)
            advisory_ids.update(nested_ids)
            resolved = resolved and nested_resolved
        else:
            resolved = False
    return advisory_ids, resolved


def unapproved_npm_findings(report: dict[str, Any], allowlisted: set[str]) -> list[str]:
    vulnerabilities = report.get("vulnerabilities")
    metadata = report.get("metadata")
    if not isinstance(vulnerabilities, dict) or not isinstance(metadata, dict):
        raise ValueError("npm audit returned an incomplete report")
    counts = metadata.get("vulnerabilities")
    if not isinstance(counts, dict):
        raise ValueError("npm audit report is missing vulnerability counts")

    findings: list[str] = []
    high_count = counts.get("high", 0)
    critical_count = counts.get("critical", 0)
    if (
        not isinstance(high_count, int)
        or isinstance(high_count, bool)
        or not isinstance(critical_count, int)
        or isinstance(critical_count, bool)
    ):
        raise ValueError("npm audit report has invalid high/critical vulnerability counts")
    high_count += critical_count
    reported_high = 0
    for package_name, vulnerability in vulnerabilities.items():
        if not isinstance(vulnerability, dict):
            raise ValueError(f"npm audit report has an invalid entry for {package_name}")
        if vulnerability.get("severity") not in {"high", "critical"}:
            continue
        reported_high += 1
        advisory_ids, resolved = npm_advisory_ids(vulnerabilities, package_name)
        if not resolved or not advisory_ids:
            findings.append(f"{package_name}: could not resolve advisory IDs")
            continue
        unapproved = sorted(advisory_ids - allowlisted)
        if unapproved:
            findings.append(f"{package_name}: unapproved advisories {', '.join(unapproved)}")

    if high_count and not reported_high:
        findings.append("npm audit reported high/critical issues without package details")
    return findings


def run_python_audit(allowlisted: set[str]) -> None:
    export = subprocess.run(
        [
            "uv",
            "export",
            "--frozen",
            "--all-packages",
            "--format",
            "requirements-txt",
            "--no-emit-workspace",
        ],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if export.stderr:
        print(export.stderr, end="", file=sys.stderr)
    if export.returncode:
        raise RuntimeError(f"uv export failed with exit code {export.returncode}")

    command = [
        "uv",
        "tool",
        "run",
        "--from",
        "pip-audit",
        "pip-audit",
        "--strict",
        "--no-deps",
        "--disable-pip",
    ]
    for advisory_id in sorted(allowlisted):
        command.extend(["--ignore-vuln", advisory_id])

    with tempfile.TemporaryDirectory(prefix="bondfoundry-audit-") as temp_dir:
        requirements_file = Path(temp_dir) / "requirements.txt"
        requirements_file.write_text(export.stdout, encoding="utf-8")
        audit = subprocess.run(
            [*command, "--requirement", str(requirements_file)],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
    if audit.stdout:
        print(audit.stdout, end="")
    if audit.stderr:
        print(audit.stderr, end="", file=sys.stderr)
    if audit.returncode:
        raise RuntimeError(f"pip-audit failed with exit code {audit.returncode}")


def run_npm_audit(allowlisted: set[str]) -> None:
    result = subprocess.run(
        ["npm", "audit", "--omit=dev", "--audit-level=high", "--json"],
        cwd=ROOT / "web",
        text=True,
        capture_output=True,
        check=False,
    )
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    if result.returncode not in {0, 1}:
        raise RuntimeError(f"npm audit failed with exit code {result.returncode}")
    try:
        report = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("npm audit did not return valid JSON") from exc
    if not isinstance(report, dict) or report.get("error"):
        raise RuntimeError("npm audit returned an error report")

    findings = unapproved_npm_findings(report, allowlisted)
    if findings:
        raise RuntimeError("Unapproved high/critical npm advisories:\n- " + "\n- ".join(findings))
    print("npm audit found no unapproved high/critical production advisories.")


def main() -> int:
    try:
        data = json.loads(ALLOWLIST_PATH.read_text(encoding="utf-8"))
        allowlist = parse_allowlist(data)
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"Could not load dependency advisory allow-list: {exc}", file=sys.stderr)
        return 1

    failed = False
    for label, audit, advisory_ids in (
        ("Python", run_python_audit, allowlist["python"]),
        ("npm", run_npm_audit, allowlist["npm"]),
    ):
        try:
            audit(advisory_ids)
        except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
            print(f"{label} dependency audit failed: {exc}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
