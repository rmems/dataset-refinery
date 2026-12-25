# Offline objective example pack

The [v1 fixture](../tests/fixtures/objective_examples/pack.v1.json) contains
four original, invented geometry examples. Each record carries its source,
release, original record ID, lineage ID, source schema, partition, and declared
objective. The objective selects a separate payload shape.

| Objective | Example shape | Count and unit |
| --- | --- | --- |
| CPT | One bounded document with derivation | 1 document |
| SFT | Prompt/completion with a target role and loss scope | 1 prompt/completion example |
| Preference | Shared prompt with chosen and rejected responses and label provenance | 1 pair |
| Reward | Output with a verdict, scale, verifier revision, and evidence | 1 verdict |

Run the fixture checks from the repository root with the existing dev tools:

```bash
python -m pytest -q tests/test_objective_example_pack.py
```

The test-only contract checks decoded JSON equality after serialization, then
checks that another parse and serialization produces the same bytes. The
comparison covers original identifiers, objective labels, payload text, and
partition. The tests report counts in their own units and reject a CPT payload
relabeled as SFT.

This example pack is a partial fixture for #41. It makes no eligibility or
rights assertions. Source adapters, transformations, and exports are separate
work, and designated learner exercises remain learner-owned.
