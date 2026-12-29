import json
import sys
from io import BytesIO, TextIOWrapper
from pathlib import Path

import pytest
from pydantic import ValidationError

from spikenaut_etl.catalog import DatasetCatalog, load_catalog, main

FIXTURE = Path(__file__).parent / "fixtures" / "dataset_catalog" / "catalog.json"


def test_metadata_replay_is_independent_of_entry_order():
    baseline = load_catalog(FIXTURE)
    metadata = json.loads(FIXTURE.read_bytes())
    metadata["artifacts"].reverse()
    replay = DatasetCatalog.model_validate(metadata)
    replay.verify_replay(baseline)
    assert {record.upstream_rights for record in replay.artifacts} == {
        "unknown",
        "research_only",
    }
    assert all(record.admission == "metadata_only" for record in replay.artifacts)


@pytest.mark.parametrize("change_hash", [False, True])
def test_duplicate_artifact_identity_is_refused(change_hash):
    metadata = json.loads(FIXTURE.read_bytes())
    duplicate = metadata["artifacts"][0].copy()
    if change_hash:
        duplicate["sha256"] = "0" * 64
    metadata["artifacts"].append(duplicate)
    with pytest.raises(ValidationError, match="duplicate artifact identity"):
        DatasetCatalog.model_validate(metadata)


def test_replay_detects_changed_hash_for_the_same_pin():
    metadata = json.loads(FIXTURE.read_bytes())
    metadata["artifacts"][0]["sha256"] = "0" * 64
    replay = DatasetCatalog.model_validate(metadata)
    with pytest.raises(ValueError, match="SHA-256 differs"):
        replay.verify_replay(load_catalog(FIXTURE))


@pytest.mark.parametrize("index", [0, 1])
def test_declared_rights_cannot_enable_training(index):
    metadata = json.loads(FIXTURE.read_bytes())
    metadata["artifacts"][index]["admission"] = "training_allowed"
    with pytest.raises(ValidationError, match="metadata_only"):
        DatasetCatalog.model_validate(metadata)


@pytest.mark.parametrize("field", ["license", "revision", "row_count", "upstream_rights"])
def test_required_metadata_is_not_inferred(field):
    metadata = json.loads(FIXTURE.read_bytes())
    del metadata["artifacts"][0][field]
    with pytest.raises(ValidationError, match=field):
        DatasetCatalog.model_validate(metadata)


@pytest.mark.parametrize(
    ("field", "value"), [("revision", "main"), ("path", "../toy.jsonl")]
)
def test_rejects_symbolic_revision_and_parent_path(field, value):
    metadata = json.loads(FIXTURE.read_bytes())
    metadata["artifacts"][0][field] = value
    with pytest.raises(ValidationError, match=field):
        DatasetCatalog.model_validate(metadata)


def test_replay_preserves_literal_path_identity():
    baseline = load_catalog(FIXTURE)
    metadata = json.loads(FIXTURE.read_bytes())
    path = metadata["artifacts"][0]["path"] + " "
    metadata["artifacts"][0]["path"] = path
    replay = DatasetCatalog.model_validate(metadata)
    assert replay.artifacts[0].path == path
    with pytest.raises(ValueError, match="artifact identities differ"):
        replay.verify_replay(baseline)


def test_load_rejects_duplicate_digest_key(tmp_path):
    catalog = tmp_path / "catalog.json"
    text = FIXTURE.read_text(encoding="utf-8")
    extra_digest = "a" * 64
    text = text.replace('"sha256":', f'"sha256": "{extra_digest}", "sha256":', 1)
    catalog.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate catalog JSON key"):
        load_catalog(catalog)


@pytest.mark.parametrize(("field", "width"), [("revision", 40), ("sha256", 64)])
@pytest.mark.parametrize("offset", [-1, 1])
def test_hex_metadata_requires_exact_length(field, width, offset):
    metadata = json.loads(FIXTURE.read_bytes())
    metadata["artifacts"][0][field] = "a" * (width + offset)
    with pytest.raises(ValidationError, match=field):
        DatasetCatalog.model_validate(metadata)


@pytest.mark.parametrize(
    ("field", "reason"),
    [
        ("dataset_id", "artifact identities differ"),
        ("producer", "artifact metadata differs"),
    ],
)
def test_replay_preserves_literal_catalog_names(field, reason):
    baseline = load_catalog(FIXTURE)
    metadata = json.loads(FIXTURE.read_bytes())
    value = metadata["artifacts"][0][field] + " "
    metadata["artifacts"][0][field] = value
    replay = DatasetCatalog.model_validate(metadata)
    assert getattr(replay.artifacts[0], field) == value
    with pytest.raises(ValueError, match=reason):
        replay.verify_replay(baseline)
    metadata["artifacts"][0][field] = " "
    with pytest.raises(ValidationError, match=field):
        DatasetCatalog.model_validate(metadata)


@pytest.mark.parametrize("replay", [False, True])
def test_cli_validates_utf8_catalogs_from_stdin(monkeypatch, capsys, replay):
    metadata = json.loads(FIXTURE.read_bytes())
    metadata["artifacts"][0]["producer"] = "invented-équipe"
    args = ["catalog", "--replay"] if replay else ["catalog"]
    document = [metadata, metadata] if replay else metadata
    monkeypatch.setattr(sys, "argv", args)
    payload = json.dumps(document, ensure_ascii=False).encode("utf-8")
    # An ASCII text wrapper cannot decode the producer. The CLI should read bytes.
    with TextIOWrapper(BytesIO(payload), encoding="ascii") as stream:
        monkeypatch.setattr(sys, "stdin", stream)
        assert main() == 0
    assert "Validated 2 metadata record(s)" in capsys.readouterr().out


def test_cli_replay_rejects_changed_hash(monkeypatch, capsys):
    trusted = FIXTURE.read_bytes()
    observed = json.loads(trusted)
    observed["artifacts"][0]["sha256"] = "0" * 64
    document = b"[" + json.dumps(observed).encode("utf-8") + b"," + trusted + b"]"
    monkeypatch.setattr(sys, "argv", ["catalog", "--replay"])
    with TextIOWrapper(BytesIO(document), encoding="ascii") as stream:
        monkeypatch.setattr(sys, "stdin", stream)
        with pytest.raises(SystemExit) as exc:
            main()
    assert exc.value.code == 1
    assert "artifact SHA-256 differs from pinned catalog" in capsys.readouterr().err
