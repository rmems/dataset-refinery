# Toy telemetry SQL exercises

Load `tests/fixtures/sql_analytics/telemetry.csv` into a local SQL engine using
your preferred import method. Treat `session_id` as text and `sample_id` and
`power_w` as integers. An empty `power_w` means NULL. Zero is an observed value
within this invented fixture. The rows contain no timestamps or real telemetry.

Write your own queries and export the four integer results as one JSON object:

- `row_count` counts input rows, including repeats.
- `missing_power_count` counts NULL power values.
- `zero_power_count` counts reported zero power values.
- `duplicate_row_count` counts rows beyond the first occurrence of each
  `(session_id, sample_id)` pair. This is the number of surplus rows, rather
  than the number of repeated keys. Count missingness and zeros before deduplication.

Compare your JSON result locally without requiring a database for the check:

```bash
python tools/check_sql_analytics.py < results.json
```

In PowerShell, use
`Get-Content -Raw results.json | python tools/check_sql_analytics.py`.
The checker reads the hand-counted fixture expectations independently of your
queries and exits nonzero on a mismatch.
