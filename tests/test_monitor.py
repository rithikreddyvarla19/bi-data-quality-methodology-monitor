from datetime import datetime, timezone
from pathlib import Path

from methodology_monitor.reporter import build_report, score_dataset
from methodology_monitor.validators import (
    CheckResult,
    evaluate_dataset,
    evaluate_reconciliation,
)


def test_score_dataset_penalizes_failures():
    checks = [
        CheckResult("x", "a", "pass", "critical", 0, "ok", []),
        CheckResult("x", "b", "fail", "critical", 1, "bad", []),
        CheckResult("x", "c", "fail", "warning", 2, "bad", []),
    ]

    assert score_dataset(checks) == 62


def test_evaluate_dataset_detects_duplicate_key(tmp_path):
    data_path = tmp_path / "sample.csv"
    data_path.write_text(
        "id,status,last_updated\n1,Active,2026-03-30\n1,Active,2026-03-30\n",
        encoding="utf-8",
    )
    rule = {
        "name": "sample",
        "file": "sample.csv",
        "criticality": "high",
        "primary_key": ["id"],
        "required_columns": ["id", "status", "last_updated"],
        "min_rows": 1,
        "non_null": ["id"],
        "accepted_values": {"status": ["Active"]},
        "freshness": {"date_column": "last_updated", "max_age_days": 3},
    }

    _, checks = evaluate_dataset(
        rule, tmp_path, datetime(2026, 3, 31, tzinfo=timezone.utc)
    )
    duplicate_check = next(
        check for check in checks if check.check_name == "duplicate_primary_key"
    )

    assert duplicate_check.status == "fail"
    assert duplicate_check.failure_count == 1


def test_build_report_includes_reconciliation_failure():
    root = Path(__file__).resolve().parents[1]
    report = build_report(root / "config" / "checks.json", root / "data" / "sample")
    failed = {
        (check["dataset"], check["check_name"])
        for check in report["checks"]
        if check["status"] == "fail"
    }

    assert ("reconciliation", "billing_protocols_exist_in_activation") in failed
    assert report["overall_status"] in {"review", "hold"}


def test_non_finite_numeric_value_fails(tmp_path):
    (tmp_path / "sample.csv").write_text("id,amount\n1,inf\n", encoding="utf-8")
    rule = {
        "name": "sample",
        "file": "sample.csv",
        "numeric_ranges": {"amount": {"min": 0}},
    }
    _, checks = evaluate_dataset(
        rule, tmp_path, datetime(2026, 3, 31, tzinfo=timezone.utc)
    )
    numeric = next(
        check for check in checks if check.check_name == "numeric_range::amount"
    )
    assert numeric.status == "fail"


def test_reconciliation_reports_missing_key_column():
    rule = {
        "name": "keys",
        "left_dataset": "left",
        "right_dataset": "right",
        "left_key": "id",
        "right_key": "id",
    }
    check = evaluate_reconciliation(
        rule, {"left": [{"wrong": "1"}], "right": [{"id": "1"}]}
    )
    assert check.status == "fail"
    assert check.failure_count == 1
