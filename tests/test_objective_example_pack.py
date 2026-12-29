"""Fixture contract only. Production adapters do not depend on these types."""

import json
from collections import Counter
from pathlib import Path
from typing import Annotated, Literal

import pytest
from pydantic import Field, StrictStr, ValidationError

from spikenaut_etl.schemas import StrictRecord

PACK = Path(__file__).parent / "fixtures" / "objective_examples" / "pack.v1.json"


class SourceExample(StrictRecord):
    source: StrictStr
    release: StrictStr
    source_schema: StrictStr
    source_record_id: StrictStr
    lineage_id: StrictStr
    original_partition: StrictStr


class Document(StrictRecord):
    document_id: StrictStr
    text: StrictStr
    derivation: StrictStr


class Completion(StrictRecord):
    prompt: StrictStr
    completion: StrictStr
    target_role: Literal["assistant"]
    loss_scope: Literal["completion_only"]


class Pair(StrictRecord):
    pair_id: StrictStr
    prompt: StrictStr
    chosen: StrictStr
    rejected: StrictStr
    label_source: StrictStr


class Verdict(StrictRecord):
    task_id: StrictStr
    output: StrictStr
    verdict: Literal["pass", "fail"]
    scale: Literal["pass_fail"]
    verifier_revision: StrictStr
    evidence: StrictStr


class CptExample(SourceExample):
    objective: Literal["cpt"]
    payload: Document


class SftExample(SourceExample):
    objective: Literal["sft"]
    payload: Completion


class PreferenceExample(SourceExample):
    objective: Literal["preference"]
    payload: Pair


class RewardExample(SourceExample):
    objective: Literal["reward"]
    payload: Verdict


Example = Annotated[
    CptExample | SftExample | PreferenceExample | RewardExample,
    Field(discriminator="objective"),
]


class ExamplePack(StrictRecord):
    fixture_version: Literal["objective-examples/v1"]
    records: tuple[Example, ...]


def test_example_pack_round_trip_preserves_source_metadata_and_payloads():
    original = PACK.read_bytes()
    pack = ExamplePack.model_validate_json(original)
    encoded = pack.model_dump_json()
    assert json.loads(encoded) == json.loads(original)
    assert ExamplePack.model_validate_json(encoded).model_dump_json() == encoded


def test_counts_have_objective_specific_units():
    pack = ExamplePack.model_validate_json(PACK.read_bytes())
    units = {
        "cpt": "documents",
        "sft": "prompt/completion examples",
        "preference": "pairs",
        "reward": "verdicts",
    }
    counts = Counter(
        (record.objective, units[record.objective]) for record in pack.records
    )
    assert counts == {
        ("cpt", "documents"): 1,
        ("sft", "prompt/completion examples"): 1,
        ("preference", "pairs"): 1,
        ("reward", "verdicts"): 1,
    }


@pytest.mark.parametrize("reverse", [False, True])
def test_cpt_payload_cannot_be_relabeled_as_sft(reverse):
    toy_pack = json.loads(PACK.read_bytes())
    records = toy_pack["records"]
    if reverse:
        records.reverse()
    cpt_index = next(
        index for index, record in enumerate(records) if record["objective"] == "cpt"
    )
    records[cpt_index]["objective"] = "sft"
    with pytest.raises(ValidationError, match=rf"records\.{cpt_index}\.sft\.payload"):
        ExamplePack.model_validate(toy_pack)
