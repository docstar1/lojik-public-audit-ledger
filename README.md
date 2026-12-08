# LojikVantage Public Audit Ledger

Masked, salt-committed prediction cohorts published by LojikVantage (LojikX).

Every `OPEN` row is masked as `[LOCKED UNTIL WIN - ID ...]` until a verified real-world post-prediction win event is confirmed. Real entity names, scores, ranks and dollar amounts never appear in this public tree.

## Cohorts

| Cohort | Prediction date | Picks | Status |
|---|---|---|---|
| `2026-10` | 2026-10-22 | 75 | Open - tracking |
| `2026-11` | 2026-11-22 | 75 | Open - tracking |
| `2026-12` | 2026-12-02 | 75 | Open - tracking |

## Files

- `predictions/manifest.json` - per-month SHA-256 and byte counts.
- `predictions/*_LOJIK_AUDIT_LEDGER.csv` - masked public ledger per cohort.
- `predictions/*_predictions.csv` - byte-identical alias of each ledger.
- `scorecard/monthly_scorecard_summary.csv` - aggregate monthly evaluation.
- `scorecard/verified_sample_wins.csv` - verified win sample (released identities only).

## Privacy

This ledger is **one-way masked** (Option B). The published salted commitment token cannot be reversed into an entity name, score, rank or sector. Only cohorts whose outcome has been realised are unmasked, and only then if they pass the public mask gate (`assert_public_safe`).

This is a proof ledger only; it is not investment advice.
