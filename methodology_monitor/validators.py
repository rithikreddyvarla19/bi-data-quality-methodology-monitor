from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class CheckResult:
    dataset: str
    check_name: str
    status: str
    severity: str
    failure_count: int
    message: str
    sample_values: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def parse_date(value: str) -> datetime | None:
    value = value.strip()
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%d")


def severity_for(criticality: str) -> str:
    return {"high": "critical", "medium": "warning", "low": "info"}.get(criticality, "warning")


def result(dataset: str, check_name: str, failures: int, message: str, severity: str, sample_values: list[str] | None = None) -> CheckResult:
    return CheckResult(
        dataset=dataset,
        check_name=check_name,
        status="pass" if failures == 0 else "fail",
        severity=severity,
        failure_count=failures,
        message=message,
        sample_values=sample_values or [],
    )


def evaluate_dataset(dataset_rule: dict[str, Any], data_dir: Path, as_of: datetime) -> tuple[list[dict[str, str]], list[CheckResult]]:
    dataset_name = dataset_rule["name"]
    severity = severity_for(dataset_rule.get("criticality", "medium"))
    path = data_dir / dataset_rule["file"]
    rows = load_csv(path)
    checks: list[CheckResult] = []
    columns = set(rows[0].keys()) if rows else set()

    required_columns = set(dataset_rule.get("required_columns", []))
    missing_columns = sorted(required_columns - columns)
    checks.append(
        result(
            dataset_name,
            "required_columns",
            len(missing_columns),
            "Required columns are present." if not missing_columns else "Missing expected columns.",
            severity,
            missing_columns,
        )
    )

    min_rows = int(dataset_rule.get("min_rows", 0))
    row_failures = 0 if len(rows) >= min_rows else 1
    checks.append(
        result(
            dataset_name,
            "minimum_row_count",
            row_failures,
            f"Observed {len(rows)} rows; expected at least {min_rows}.",
            severity,
        )
    )

    for column in dataset_rule.get("non_null", []):
        if column not in columns:
            continue
        failures = sum(not row.get(column, "").strip() for row in rows)
        checks.append(
            result(
                dataset_name,
                f"non_null::{column}",
                failures,
                f"{column} should not be blank.",
                severity,
                [str(index + 1) for index, row in enumerate(rows) if not row.get(column, "").strip()][:5],
            )
        )

    primary_key = dataset_rule.get("primary_key", [])
    if primary_key and all(column in columns for column in primary_key):
        seen: set[tuple[str, ...]] = set()
        duplicates: list[str] = []
        for row in rows:
            key = tuple(row[column] for column in primary_key)
            if key in seen:
                duplicates.append("|".join(key))
            seen.add(key)
        checks.append(
            result(
                dataset_name,
                "duplicate_primary_key",
                len(duplicates),
                f"Primary key grain should be unique: {', '.join(primary_key)}.",
                severity,
                duplicates[:5],
            )
        )

    for column, accepted in dataset_rule.get("accepted_values", {}).items():
        if column not in columns:
            continue
        accepted_set = set(accepted)
        bad_values = sorted({row[column] for row in rows if row[column] not in accepted_set})
        failures = sum(row[column] not in accepted_set for row in rows)
        checks.append(
            result(
                dataset_name,
                f"accepted_values::{column}",
                failures,
                f"{column} should use the approved value set.",
                severity,
                bad_values[:5],
            )
        )

    for column, bounds in dataset_rule.get("numeric_ranges", {}).items():
        if column not in columns:
            continue
        minimum = float(bounds.get("min", "-inf"))
        maximum = float(bounds.get("max", "inf"))
        bad_rows: list[str] = []
        for index, row in enumerate(rows, start=1):
            try:
                value = float(row[column])
            except ValueError:
                bad_rows.append(f"row {index}: {row[column]}")
                continue
            if value < minimum or value > maximum:
                bad_rows.append(f"row {index}: {value:g}")
        checks.append(
            result(
                dataset_name,
                f"numeric_range::{column}",
                len(bad_rows),
                f"{column} should be between {minimum:g} and {maximum:g}.",
                severity,
                bad_rows[:5],
            )
        )

    freshness = dataset_rule.get("freshness")
    if freshness and freshness["date_column"] in columns:
        date_column = freshness["date_column"]
        max_age_days = int(freshness["max_age_days"])
        parsed_dates = [parse_date(row[date_column]) for row in rows if row.get(date_column, "").strip()]
        latest_date = max([value for value in parsed_dates if value], default=None)
        age_days = (as_of - latest_date).days if latest_date else 9999
        checks.append(
            result(
                dataset_name,
                "freshness",
                0 if age_days <= max_age_days else 1,
                f"Latest {date_column} is {latest_date.date() if latest_date else 'missing'}; max age is {max_age_days} days.",
                severity,
            )
        )

    return rows, checks


def evaluate_reconciliation(
    rule: dict[str, Any],
    datasets: dict[str, list[dict[str, str]]],
) -> CheckResult:
    left_rows = datasets[rule["left_dataset"]]
    right_rows = datasets[rule["right_dataset"]]
    right_values = {row[rule["right_key"]] for row in right_rows}
    missing = sorted({row[rule["left_key"]] for row in left_rows if row[rule["left_key"]] not in right_values})
    failures = max(0, len(missing) - int(rule.get("max_missing", 0)))
    return result(
        "reconciliation",
        rule["name"],
        failures,
        f"{rule['left_dataset']}.{rule['left_key']} should reconcile to {rule['right_dataset']}.{rule['right_key']}.",
        "critical" if failures else "info",
        missing[:5],
    )
