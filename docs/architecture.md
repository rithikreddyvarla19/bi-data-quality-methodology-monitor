# Architecture

```mermaid
flowchart LR
    A["CSV extracts, SQL outputs, or BI staging tables"] --> B["Rule configuration"]
    B --> C["Validation engine"]
    C --> D["JSON result set"]
    C --> E["Stakeholder QA summary"]
    D --> F["Scheduler / dashboard refresh gate"]
    E --> G["Analyst review notes"]
```

## Rule Types

| Rule | Purpose |
| --- | --- |
| Required columns | Catches schema drift before a model refresh fails. |
| Minimum row count | Flags suspiciously small extracts. |
| Non-null columns | Protects core dimensions and metrics. |
| Duplicate keys | Confirms dataset grain is still valid. |
| Accepted values | Finds new statuses or changed source mappings. |
| Numeric ranges | Catches negative counts, impossible days, and outlier amounts. |
| Freshness | Makes stale extracts visible before leadership reporting. |
| Reconciliation | Confirms important keys exist across related datasets. |

## Scoring

Each dataset starts at 100. High-criticality failures carry a larger penalty than medium or low-criticality failures. The score is not meant to replace judgment; it gives analysts a quick way to decide whether a dataset is safe, needs review, or should block a refresh.

## Operating Pattern

1. Update or generate source extracts.
2. Run the monitor before the BI semantic model refresh.
3. Review `sample_validation_report.json` for machine-readable results.
4. Attach `stakeholder_summary.md` to the refresh ticket or send it to the report owner.
5. Fix failed checks or document why a known exception is acceptable.
