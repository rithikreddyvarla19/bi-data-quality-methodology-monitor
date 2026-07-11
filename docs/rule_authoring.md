# Rule Authoring Guide

Rules live in `config/checks.json`. Each dataset entry can define a small set of checks without requiring code changes.

## Dataset Rule Fields

| Field | Required | Notes |
| --- | --- | --- |
| `name` | Yes | Stable dataset name used in reports. |
| `file` | Yes | CSV file relative to the configured data directory. |
| `criticality` | Yes | `high`, `medium`, or `low`; affects scoring. |
| `primary_key` | No | One or more columns that define row grain. |
| `required_columns` | Yes | Expected schema for the dataset. |
| `min_rows` | No | Minimum acceptable row count. |
| `non_null` | No | Columns where blanks should fail validation. |
| `accepted_values` | No | Allowed category values by column. |
| `numeric_ranges` | No | Minimum and maximum values for numeric columns. |
| `freshness` | No | Date column and maximum acceptable age in days. |

## Reconciliation Rules

Reconciliation checks compare keys across two datasets after individual dataset checks run. They are useful for ensuring facts have related dimensions or operational queues still reference active protocols.

Example:

```json
{
  "name": "billing_protocols_exist_in_activation",
  "left_dataset": "billing_review_queue",
  "left_key": "protocol_id",
  "right_dataset": "site_activation",
  "right_key": "protocol_id",
  "max_missing": 1
}
```
