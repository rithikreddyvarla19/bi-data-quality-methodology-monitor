from __future__ import annotations

import argparse
from pathlib import Path

from methodology_monitor.reporter import (
    build_report,
    write_json_report,
    write_markdown_summary,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run BI data quality and methodology checks."
    )
    parser.add_argument("--config", type=Path, default=Path("config/checks.json"))
    parser.add_argument("--data-dir", type=Path, default=Path("data/sample"))
    parser.add_argument(
        "--out-json", type=Path, default=Path("outputs/sample_validation_report.json")
    )
    parser.add_argument(
        "--out-md", type=Path, default=Path("outputs/stakeholder_summary.md")
    )
    args = parser.parse_args()

    report = build_report(args.config, args.data_dir)
    write_json_report(report, args.out_json)
    write_markdown_summary(report, args.out_md)
    print(f"Overall status: {report['overall_status']}")
    print(f"Wrote JSON report: {args.out_json}")
    print(f"Wrote stakeholder summary: {args.out_md}")


if __name__ == "__main__":
    main()
