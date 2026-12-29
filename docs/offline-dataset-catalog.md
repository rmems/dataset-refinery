# Offline dataset catalog v1

A catalog describes artifacts without fetching or opening their payloads. Each
entry identifies a source, dataset, immutable 40-character revision SHA, config,
split, and relative artifact path. It records a SHA-256, producer, source schema,
modality, row count with measurement provenance, and declared rights. The
committed fixture describes two invented toy splits and stores metadata only.
Its revision is a fixture identifier, not a commit to fetch.

Unknown and research-only rights are recorded explicitly. Use `null` for an
unknown license. The only admission value in v1 is `metadata_only`, even if the
source declares a license. The validator grants no training or release rights.

With the package installed, validate the fixture from standard input:

```bash
python -m spikenaut_etl.catalog < tests/fixtures/dataset_catalog/catalog.json
```

For replay, supply a JSON array with two catalogs in order: the observed
catalog, then the trusted snapshot. Use UTF-8 files without a byte order mark.
This example wraps the original documents without parsing them, so the CLI
can still detect duplicate keys and compare numeric values exactly:

```bash
(
  printf '[\n' && cat -- observed.json && printf ',\n' &&
    cat -- trusted.json && printf '\n]\n'
) | python -m spikenaut_etl.catalog --replay
```

The CLI reads catalog contents only from standard input. Replay ignores entry
order and rejects added or removed identities and changed metadata, including
a changed digest under the same pin. It compares metadata claims and does not
verify payload bytes or row counts.
