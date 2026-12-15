from __future__ import annotations

import json
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any


def read_json(path: str, label: str, errors: list[str]) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        errors.append(f"The {label} audit did not produce readable JSON.")
        return None


def python_vulnerability_count(report: Any, errors: list[str]) -> int:
    dependencies = report.get("dependencies") if isinstance(report, dict) else None
    if not isinstance(dependencies, list):
        errors.append("The Python audit report had an unexpected format.")
        return 0
    return sum(
        len(dependency.get("vulns", []))
        for dependency in dependencies
        if isinstance(dependency, dict) and isinstance(dependency.get("vulns", []), list)
    )


def javascript_vulnerability_count(report: Any, errors: list[str]) -> int:
    if not isinstance(report, dict):
        errors.append("The JavaScript audit report had an unexpected format.")
        return 0

    metadata = report.get("metadata", {})
    vulnerabilities = metadata.get("vulnerabilities") if isinstance(metadata, dict) else None
    if isinstance(vulnerabilities, dict):
        return sum(
            vulnerabilities.get(severity, 0)
            for severity in ("info", "low", "moderate", "high", "critical")
            if isinstance(vulnerabilities.get(severity, 0), int)
            and not isinstance(vulnerabilities.get(severity, 0), bool)
        )

    advisories = report.get("advisories")
    if isinstance(advisories, dict):
        return len(advisories)

    detailed = report.get("vulnerabilities")
    if isinstance(detailed, dict):
        return len(detailed)

    errors.append("The JavaScript audit report had an unexpected format.")
    return 0


def recent_failed_workflows(report: Any, errors: list[str]) -> int:
    if not isinstance(report, list):
        errors.append("Recent workflow failures could not be read.")
        return 0

    cutoff = datetime.now(UTC) - timedelta(days=7)
    recent = 0
    for run in report:
        if not isinstance(run, dict) or not isinstance(run.get("createdAt"), str):
            continue
        try:
            created = datetime.fromisoformat(run["createdAt"].replace("Z", "+00:00"))
        except ValueError:
            continue
        if created >= cutoff:
            recent += 1
    return recent


def main() -> int:
    if len(sys.argv) != 4:
        print(
            "usage: summarize_maintenance.py PYTHON_JSON JAVASCRIPT_JSON FAILED_RUNS_JSON",
            file=sys.stderr,
        )
        return 2

    errors: list[str] = []
    python_report = read_json(sys.argv[1], "Python", errors)
    javascript_report = read_json(sys.argv[2], "JavaScript", errors)
    runs_report = read_json(sys.argv[3], "recent workflow", errors)

    python_count = python_vulnerability_count(python_report, errors)
    javascript_count = javascript_vulnerability_count(javascript_report, errors)
    failed_count = recent_failed_workflows(runs_report, errors)

    if os.environ.get("PYTHON_AUDIT_OUTCOME") == "failure" and not python_count:
        errors.append(
            "The Python dependency audit command failed without reporting a vulnerability."
        )
    if os.environ.get("JAVASCRIPT_AUDIT_OUTCOME") == "failure" and not javascript_count:
        errors.append(
            "The JavaScript dependency audit command failed without reporting a vulnerability."
        )
    if os.environ.get("WORKFLOW_AUDIT_OUTCOME") == "failure":
        errors.append("The recent workflow status query failed.")

    needs_attention = bool(python_count or javascript_count or failed_count or errors)
    output = Path(os.environ["GITHUB_OUTPUT"])
    with output.open("a", encoding="utf-8") as handle:
        handle.write(f"needs_attention={'true' if needs_attention else 'false'}\n")

    report_lines = [
        "## Weekly NetWatch maintenance review",
        "",
        f"- Python dependency advisories: **{python_count}**",
        f"- JavaScript dependency advisories: **{javascript_count}**",
        f"- Failed workflows on `main` in the last seven days: **{failed_count}**",
    ]
    if errors:
        report_lines.extend(
            ["", "Audit or status-check problems:", *[f"- {error}" for error in errors]]
        )
    run_url = (
        f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}"
        f"/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    )
    report_lines.extend(
        [
            "",
            f"Review the [workflow run]({run_url}) for details.",
            "Audit output is not copied into this issue.",
            "",
            "Please review the findings and close this issue when no follow-up remains.",
        ]
    )
    body = "\n".join(report_lines) + "\n"
    issue_path = os.environ.get("MAINTENANCE_ISSUE_PATH")
    if issue_path:
        Path(issue_path).write_text(body, encoding="utf-8")
    else:
        Path(os.environ.get("RUNNER_TEMP", "."), "maintenance-issue.md").write_text(
            body, encoding="utf-8"
        )

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with Path(summary).open("a", encoding="utf-8") as handle:
            handle.write(body)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
