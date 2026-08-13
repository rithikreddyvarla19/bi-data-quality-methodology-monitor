from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from methodology_monitor.validators import (
    CheckResult,
    evaluate_dataset,
    evaluate_reconciliation,
)

PENALTIES = {"critical": 18, "warning": 10, "info": 4}


def load_config(path: Path) -> dict[str, Any]:
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"configuration file does not exist: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"configuration is not valid JSON: {path}: {exc.msg}") from exc
    if not isinstance(config.get("datasets"), list) or "as_of_date" not in config:
        raise ValueError("configuration requires as_of_date and a datasets list")
    return config


def score_dataset(results: list[CheckResult]) -> int:
    score = 100
    for check in results:
        if check.status == "fail":
            score -= PENALTIES.get(check.severity, 8) * max(check.failure_count, 1)
    return max(score, 0)


def status_from_score(score: int) -> str:
    if score >= 90:
        return "safe"
    if score >= 70:
        return "review"
    return "hold"


def build_report(config_path: Path, data_dir: Path) -> dict[str, Any]:
    config = load_config(config_path)
    as_of = datetime.strptime(config["as_of_date"], "%Y-%m-%d").replace(
        tzinfo=timezone.utc
    )
    datasets: dict[str, list[dict[str, str]]] = {}
    all_checks: list[CheckResult] = []
    checks_by_dataset: dict[str, list[CheckResult]] = defaultdict(list)

    for dataset_rule in config["datasets"]:
        rows, checks = evaluate_dataset(dataset_rule, data_dir, as_of)
        datasets[dataset_rule["name"]] = rows
        all_checks.extend(checks)
        checks_by_dataset[dataset_rule["name"]].extend(checks)

    reconciliation_checks = [
        evaluate_reconciliation(rule, datasets)
        for rule in config.get("reconciliation_checks", [])
    ]
    all_checks.extend(reconciliation_checks)

    dataset_scores = []
    for dataset_rule in config["datasets"]:
        name = dataset_rule["name"]
        score = score_dataset(checks_by_dataset[name])
        dataset_scores.append(
            {
                "dataset": name,
                "criticality": dataset_rule.get("criticality", "medium"),
                "score": score,
                "status": status_from_score(score),
                "failed_checks": sum(
                    check.status == "fail" for check in checks_by_dataset[name]
                ),
            }
        )

    failed_checks = [check for check in all_checks if check.status == "fail"]
    overall_status = "safe"
    if any(item["status"] == "hold" for item in dataset_scores) or any(
        check.severity == "critical" for check in failed_checks
    ):
        overall_status = "hold"
    elif failed_checks:
        overall_status = "review"

    return {
        "as_of_date": config["as_of_date"],
        "overall_status": overall_status,
        "dataset_scores": dataset_scores,
        "checks": [check.to_dict() for check in all_checks],
    }


def write_json_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")


def write_markdown_summary(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    failed_checks = [check for check in report["checks"] if check["status"] == "fail"]
    status_label = {
        "safe": "Safe for refresh",
        "review": "Safe with analyst review",
        "hold": "Hold refresh",
    }[report["overall_status"]]

    lines = [
        "# Stakeholder QA Summary",
        "",
        f"**As of:** {report['as_of_date']}",
        f"**Refresh recommendation:** {status_label}",
        "",
        "## Dataset Scores",
        "",
        "| Dataset | Criticality | Score | Status | Failed Checks |",
        "| --- | --- | ---: | --- | ---: |",
    ]
    for item in report["dataset_scores"]:
        lines.append(
            f"| {item['dataset']} | {item['criticality']} | {item['score']} | {item['status']} | {item['failed_checks']} |"
        )

    lines.extend(["", "## Failed Checks", ""])
    if not failed_checks:
        lines.append("No failed checks were found.")
    else:
        for check in failed_checks:
            samples = (
                f" Sample: {', '.join(check['sample_values'])}."
                if check["sample_values"]
                else ""
            )
            lines.append(
                f"- **{check['dataset']} / {check['check_name']}**: {check['message']} Failures: {check['failure_count']}.{samples}"
            )

    lines.extend(
        [
            "",
            "## Analyst Note",
            "",
            analyst_note(report),
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def analyst_note(report: dict[str, Any]) -> str:
    failed_checks = [check for check in report["checks"] if check["status"] == "fail"]
    if not failed_checks:
        return "The monitored datasets passed the configured quality checks. The dashboard refresh is safe for leadership review."

    impacted = sorted(
        {
            check["dataset"]
            for check in failed_checks
            if check["dataset"] != "reconciliation"
        }
    )
    reconciliation_failures = [
        check for check in failed_checks if check["dataset"] == "reconciliation"
    ]
    if report["overall_status"] == "hold":
        recommendation = "Hold the refresh until the failed checks are reviewed."
    else:
        recommendation = (
            "Refresh can proceed after the analyst documents the known exceptions."
        )

    detail = (
        f"Impacted datasets: {', '.join(impacted)}."
        if impacted
        else "Only reconciliation checks failed."
    )
    if reconciliation_failures:
        detail += " Reconciliation differences indicate that at least one downstream queue references a protocol not present in the activation extract."
    return f"{recommendation} {detail} The failures are operationally meaningful because stale records, missing keys, or unapproved metric definitions can change the story shown to leadership."
