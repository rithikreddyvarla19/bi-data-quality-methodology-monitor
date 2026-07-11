# Stakeholder QA Summary

**As of:** 2026-03-31
**Refresh recommendation:** Hold refresh

## Dataset Scores

| Dataset | Criticality | Score | Status | Failed Checks |
| --- | --- | ---: | --- | ---: |
| site_activation | high | 100 | safe | 0 |
| enrollment_snapshot | high | 100 | safe | 0 |
| billing_review_queue | medium | 100 | safe | 0 |
| methodology_registry | medium | 100 | safe | 0 |

## Failed Checks

- **reconciliation / billing_protocols_exist_in_activation**: billing_review_queue.protocol_id should reconcile to site_activation.protocol_id. Failures: 1. Sample: CR-1018.

## Analyst Note

Hold the refresh until the failed checks are reviewed. Only reconciliation checks failed. Reconciliation differences indicate that at least one downstream queue references a protocol not present in the activation extract. The failures are operationally meaningful because stale records, missing keys, or unapproved metric definitions can change the story shown to leadership.
