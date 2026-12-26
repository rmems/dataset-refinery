# Offline run-ledger exercise

Read the [v1 toy scenario](../tests/fixtures/run_ledger/scenario.v1.json).
Its two required sources contain three invented integer readings. A JSON null
is a rejected missing reading. Zero is accepted. Each attempt uses the same
input bytes and the same selection of required sources.

Implement your own incremental logic and ledger queries. Process the attempts
in fixture order. Staging declarations are observations supplied by the
exercise, so no actual artifacts need to be written. Compare input identity
and transformation version when assessing a replay. In this exercise, a
changed version requires an independent run even when the counts agree.

Produce a JSON object keyed by attempt ID. Record:

- `outcome` as `committed`, `reused`, or `incomplete`.
- `counts` with `input`, `accepted`, and `rejected` integers. These describe
  classification before staging, so they can reconcile even for an incomplete
  batch. Use null for a replay that does no work.
- `active_batch` as the ID of the last complete batch.
- `committed_batch_count` as the cumulative count of complete batches.

Compare the result with the
[hand-written expectations](../tests/fixtures/run_ledger/expected.v1.json):

```bash
python tools/check_run_ledger_exercise.py < results.json
```

In PowerShell, use
`Get-Content -Raw results.json | python tools/check_run_ledger_exercise.py`.
The checker compares results without running a ledger or a publisher. The
exercise covers only the offline rehearsal portion of #40.
