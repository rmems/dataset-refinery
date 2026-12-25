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

With the package installed, validate and replay the fixture offline:

```bash
python -m spikenaut_etl.catalog tests/fixtures/dataset_catalog/catalog.json \
  --against tests/fixtures/dataset_catalog/catalog.json
```

Omit `--against` for standalone schema, duplicate-identity, and duplicate JSON key
validation. Artifact paths are compared exactly, including spaces. To
check an independently captured catalog, pass the trusted snapshot as
`--against`. Replay is independent of entry order. It rejects added or removed
identities and changed metadata, including a changed digest under the same pin.
It compares metadata claims and does not verify payload bytes or row counts.
