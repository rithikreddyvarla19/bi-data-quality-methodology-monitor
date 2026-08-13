# BI Data Quality & Methodology Monitor

Validates CSV extracts before a dashboard refresh. Rules cover schema, row counts, nulls, key uniqueness, accepted values, numeric ranges, freshness, and cross-file reconciliation.

The repository includes sample clinical operations datasets, a rules configuration file, a command-line runner, generated JSON results, and a stakeholder-friendly markdown summary. It is intentionally small enough to review quickly but structured like something that could be scheduled in Airflow, GitHub Actions, or a BI refresh pipeline.

## What It Checks

- Required columns and schema changes
- Minimum row counts
- Null values in critical fields
- Duplicate primary keys
- Accepted status and category values
- Numeric ranges
- Freshness based on expected refresh cadence
- Cross-dataset reconciliation rules
- Methodology registry consistency

## Repository Layout

```text
config/                    Dataset rules and reconciliation config
data/sample/               Synthetic datasets and 25+ dataset inventory
docs/                      Architecture and operating notes
methodology_monitor/       Validation, scoring, reporting, and CLI code
outputs/                   Generated JSON and stakeholder QA summary
prompts/                   Documentation prompt used for analyst notes
sql/                       Warehouse-side validation checks
tests/                     Unit tests
```

## Quick Start

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m methodology_monitor.cli --config config/checks.json --data-dir data/sample --out-json outputs/sample_validation_report.json --out-md outputs/stakeholder_summary.md
python -m pytest -q
```

## Example Output

The monitor writes:

- `outputs/sample_validation_report.json`: machine-readable results for each dataset and check
- `outputs/stakeholder_summary.md`: concise QA note explaining what passed, what failed, and whether the refresh is safe for leadership review

## Design choices and constraints

- The implementation uses the Python standard library so it can run beside existing BI export jobs without a service or framework dependency.
- Files are loaded fully into memory. Use warehouse-side SQL checks for extracts that do not fit comfortably in process memory.
- Invalid dates, non-finite numbers, missing files, malformed configuration, and absent reconciliation keys fail explicitly.
- Scores are deterministic rule penalties, not statistical confidence measures. Critical checks can hold a refresh regardless of aggregate score.
- Generated reports under `outputs/` are examples; production schedulers should publish immutable, timestamped artifacts.
