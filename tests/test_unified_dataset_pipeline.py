import json
from pathlib import Path

import pytest

from aasha.unified_dataset.pipeline import build_unified_dataset, reconcile_runtime_inventory


def write_json(path: Path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


def test_runtime_inventory_requires_all_eight_datasets_and_three_models(tmp_path):
    catalog = {
        "kaggle_datasets": [{"kaggle_id": f"owner/d{i}"} for i in range(8)],
        "attached_models": [{"model_id": f"owner/m{i}"} for i in range(3)],
    }
    runtime = {
        "datasets": [f"owner/d{i}" for i in range(8)],
        "models": [f"owner/m{i}" for i in range(3)],
    }
    cp, rp = tmp_path / "catalog.json", tmp_path / "runtime.json"
    write_json(cp, catalog)
    write_json(rp, runtime)
    result = reconcile_runtime_inventory(cp, rp)
    assert result["complete"] is True
    assert result["observed_dataset_count"] == 8
    assert result["observed_model_count"] == 3


def test_runtime_inventory_reports_missing_and_unexpected_sources(tmp_path):
    catalog = {
        "kaggle_datasets": [{"kaggle_id": "owner/expected"}],
        "attached_models": [{"model_id": "owner/model"}],
    }
    runtime = {"datasets": ["owner/other"], "models": []}
    cp, rp = tmp_path / "catalog.json", tmp_path / "runtime.json"
    write_json(cp, catalog)
    write_json(rp, runtime)
    result = reconcile_runtime_inventory(cp, rp)
    assert result["complete"] is False
    assert result["missing_datasets"] == ["owner/expected"]
    assert result["unexpected_datasets"] == ["owner/other"]
    assert result["missing_models"] == ["owner/model"]


def test_builder_requires_explicit_mapping_and_approved_rights(tmp_path):
    root = tmp_path / "input"
    root.mkdir()
    (root / "examples.csv").write_text(
        "prompt,target,topic\nWhat is 2+2?,4,addition\n", encoding="utf-8"
    )
    adapters = {
        "adapters": [{
            "enabled": True, "source_id": "owned.test", "path": "examples.csv",
            "format": "csv", "rights_status": "approved", "training_eligible": True, "license_id": "internal-owned",
            "fields": {"question": "prompt", "answer": "target", "subject": "topic"},
        }]
    }
    policy = {
        "canonical_record_schema": "test.v1",
        "split_policy": {
            "seed": "test",
            "ratios": {"train": 0.8, "validation": 0.1, "test": 0.1},
        },
    }
    ap, pp = tmp_path / "adapters.json", tmp_path / "policy.json"
    write_json(ap, adapters)
    write_json(pp, policy)
    result = build_unified_dataset(root, ap, pp, tmp_path / "out")
    assert result["accepted_records"] == 1
    assert sum(result["split_counts"].values()) == 1
    assert (tmp_path / "out" / "train.jsonl").exists()
    assert (tmp_path / "out" / "validation.jsonl").exists()
    assert (tmp_path / "out" / "test.jsonl").exists()


def test_builder_skips_unapproved_rights(tmp_path):
    root = tmp_path / "input"
    root.mkdir()
    (root / "examples.csv").write_text("q,a\nQ,A\n", encoding="utf-8")
    adapters = {"adapters": [{
        "enabled": True, "source_id": "conditional", "path": "examples.csv",
        "rights_status": "conditional", "fields": {"question": "q", "answer": "a"}
    }]}
    policy = {"canonical_record_schema": "test.v1", "split_policy": {
        "seed": "test", "ratios": {"train": 0.8, "validation": 0.1, "test": 0.1}
    }}
    ap, pp = tmp_path / "adapters.json", tmp_path / "policy.json"
    write_json(ap, adapters)
    write_json(pp, policy)
    result = build_unified_dataset(root, ap, pp, tmp_path / "out")
    assert result["accepted_records"] == 0
    assert result["skipped_reasons"]["rights_not_approved"] == 1


def test_builder_prevents_path_traversal(tmp_path):
    root = tmp_path / "input"
    root.mkdir()
    outside = tmp_path / "outside.csv"
    outside.write_text("q,a\nQ,A\n", encoding="utf-8")
    adapters = {"adapters": [{
        "enabled": True, "source_id": "test", "path": "../outside.csv",
        "rights_status": "approved", "training_eligible": True, "fields": {"question": "q", "answer": "a"}
    }]}
    policy = {"canonical_record_schema": "test.v1", "split_policy": {
        "seed": "test", "ratios": {"train": 0.8, "validation": 0.1, "test": 0.1}
    }}
    ap, pp = tmp_path / "adapters.json", tmp_path / "policy.json"
    write_json(ap, adapters)
    write_json(pp, policy)
    with pytest.raises(ValueError):
        build_unified_dataset(root, ap, pp, tmp_path / "out")


def test_same_question_group_never_crosses_splits(tmp_path):
    root = tmp_path / "input"
    root.mkdir()
    (root / "examples.jsonl").write_text(
        json.dumps({"q": "What is 2+2?", "a": "4", "id": "1"}) + "\n" +
        json.dumps({"q": " What   is 2+2? ", "a": "four", "id": "2"}) + "\n",
        encoding="utf-8"
    )
    adapters = {"adapters": [{
        "enabled": True, "source_id": "owned.test", "path": "examples.jsonl",
        "format": "jsonl", "rights_status": "approved", "training_eligible": True,
        "fields": {"question": "q", "answer": "a", "source_record_id": "id"}
    }]}
    policy = {"canonical_record_schema": "test.v1", "split_policy": {
        "seed": "test", "ratios": {"train": 0.8, "validation": 0.1, "test": 0.1}
    }}
    ap, pp = tmp_path / "adapters.json", tmp_path / "policy.json"
    write_json(ap, adapters)
    write_json(pp, policy)
    result = build_unified_dataset(root, ap, pp, tmp_path / "out")
    assert result["accepted_records"] == 2
    rows = [json.loads(line) for line in (tmp_path / "out" / "unified_dataset.jsonl").read_text().splitlines()]
    assert len({row["split"] for row in rows}) == 1
    assert len({row["group_id"] for row in rows}) == 1


def test_native_test_split_is_preserved_and_evaluation_only_never_enters_train(tmp_path):
    root = tmp_path / "input"
    root.mkdir()
    (root / "eval.jsonl").write_text(
        json.dumps({"q": "Visual maths?", "a": "42", "split": "test", "id": "x"}) + "\n",
        encoding="utf-8"
    )
    adapters = {"adapters": [{
        "enabled": True, "source_id": "benchmark", "path": "eval.jsonl",
        "format": "jsonl", "rights_status": "approved", "evaluation_only": True,
        "fields": {"question": "q", "answer": "a", "native_split": "split", "source_record_id": "id"}
    }]}
    policy = {"canonical_record_schema": "test.v1", "split_policy": {
        "seed": "test", "ratios": {"train": 0.8, "validation": 0.1, "test": 0.1}
    }}
    ap, pp = tmp_path / "adapters.json", tmp_path / "policy.json"
    write_json(ap, adapters)
    write_json(pp, policy)
    result = build_unified_dataset(root, ap, pp, tmp_path / "out")
    assert result["accepted_records"] == 1
    assert result["split_counts"] == {"test": 1}


def test_native_split_conflict_for_same_group_fails_closed(tmp_path):
    root = tmp_path / "input"
    root.mkdir()
    (root / "data.jsonl").write_text(
        json.dumps({"q": "Same question", "a": "A", "split": "train", "id": "1"}) + "\n" +
        json.dumps({"q": "Same question", "a": "A different", "split": "test", "id": "2"}) + "\n",
        encoding="utf-8"
    )
    adapters = {"adapters": [{
        "enabled": True, "source_id": "source", "path": "data.jsonl",
        "format": "jsonl", "rights_status": "approved", "training_eligible": True,
        "fields": {"question": "q", "answer": "a", "native_split": "split", "source_record_id": "id"}
    }]}
    policy = {"canonical_record_schema": "test.v1", "split_policy": {
        "seed": "test", "ratios": {"train": 0.8, "validation": 0.1, "test": 0.1}
    }}
    ap, pp = tmp_path / "adapters.json", tmp_path / "policy.json"
    write_json(ap, adapters)
    write_json(pp, policy)
    with pytest.raises(ValueError, match="Native source split conflict"):
        build_unified_dataset(root, ap, pp, tmp_path / "out")


def test_exact_duplicate_examples_are_removed_across_adapters(tmp_path):
    root = tmp_path / "input"
    root.mkdir()
    (root / "a.csv").write_text("q,a\nWhat is 2+2?,4\n", encoding="utf-8")
    (root / "b.csv").write_text("q,a\nWhat is 2+2?,4\n", encoding="utf-8")
    adapters = {"adapters": [
        {"enabled": True, "source_id": "a", "path": "a.csv", "rights_status": "approved",
         "training_eligible": True, "fields": {"question": "q", "answer": "a"}},
        {"enabled": True, "source_id": "b", "path": "b.csv", "rights_status": "approved",
         "training_eligible": True, "fields": {"question": "q", "answer": "a"}}
    ]}
    policy = {"canonical_record_schema": "test.v1", "split_policy": {
        "seed": "test", "ratios": {"train": 0.8, "validation": 0.1, "test": 0.1}
    }}
    ap, pp = tmp_path / "adapters.json", tmp_path / "policy.json"
    write_json(ap, adapters)
    write_json(pp, policy)
    result = build_unified_dataset(root, ap, pp, tmp_path / "out")
    assert result["accepted_records"] == 1
    assert result["skipped_reasons"]["exact_duplicate_example"] == 1


def test_duplicate_record_in_conflicting_native_splits_is_not_silently_deduplicated(tmp_path):
    root = tmp_path / "input"
    root.mkdir()
    (root / "data.jsonl").write_text(
        json.dumps({"q": "Same question", "a": "A", "split": "train", "id": "1"}) + "\n" +
        json.dumps({"q": "Same question", "a": "A", "split": "test", "id": "2"}) + "\n",
        encoding="utf-8"
    )
    adapters = {"adapters": [{
        "enabled": True, "source_id": "source", "path": "data.jsonl",
        "format": "jsonl", "rights_status": "approved", "training_eligible": True,
        "fields": {"question": "q", "answer": "a", "native_split": "split", "source_record_id": "id"}
    }]}
    policy = {"canonical_record_schema": "test.v1", "split_policy": {
        "seed": "test", "ratios": {"train": 0.8, "validation": 0.1, "test": 0.1}
    }}
    ap, pp = tmp_path / "adapters.json", tmp_path / "policy.json"
    write_json(ap, adapters)
    write_json(pp, policy)
    with pytest.raises(ValueError, match="Native source split conflict"):
        build_unified_dataset(root, ap, pp, tmp_path / "out")


def test_runtime_inventory_accepts_full_kaggle_mount_paths_for_known_ids(tmp_path):
    catalog = {
        "kaggle_datasets": [{"kaggle_id": "owner/safe-learning"}],
        "attached_models": [{"model_id": "google/gemma-4"}],
    }
    runtime = {
        "datasets": [{"path": "datasets/owner/safe-learning/gurukul/data.csv"}],
        "models": [{"path": "models/google/gemma-4/gguf/model.gguf"}],
    }
    cp, rp = tmp_path / "catalog.json", tmp_path / "runtime.json"
    write_json(cp, catalog)
    write_json(rp, runtime)
    result = reconcile_runtime_inventory(cp, rp)
    assert result["complete"] is True
    assert result["observed_datasets"] == ["owner/safe-learning"]
    assert result["observed_models"] == ["google/gemma-4"]


def test_inventory_reconciles_alias_only_mount_when_owner_is_unknown(tmp_path):
    catalog = {
        "kaggle_datasets": [{"kaggle_id": None, "mount_alias": "tctm-stock-performance"}],
        "attached_models": []
    }
    runtime = {"datasets": ["tctm-stock-performance/TCTM_stock_data.csv"], "models": []}
    cp, rp = tmp_path / "catalog.json", tmp_path / "runtime.json"
    write_json(cp, catalog)
    write_json(rp, runtime)
    result = reconcile_runtime_inventory(cp, rp)
    assert result["complete"] is True
    assert result["observed_datasets"] == ["tctm-stock-performance"]


def test_reconcile_legacy_v8_inventory_path_arrays_without_opening_payloads(tmp_path):
    catalog = {
        "kaggle_datasets": [
            {"kaggle_id": "pavanshrivastav/aasha-aios-v6-bundle"},
            {"kaggle_id": "pavanshrivastav/safe-learning"},
            {"kaggle_id": "pavanshrivastav/anant-asha-plan"},
            {"kaggle_id": "pavanshrivastav/kids-pdf-books"},
            {"kaggle_id": "pavanshrivastav/math-simulation-learning-dataset"},
            {"kaggle_id": "pavanshrivastav/aasha-v6-assets"},
            {"kaggle_id": "pavanshrivastav/3d-visual-scene-and-simulated-environment-dataset"},
            {"kaggle_id": None, "mount_alias": "tctm-stock-performance"}
        ],
        "attached_models": [
            {"model_id": "google/gemma-4"},
            {"model_id": "andy2709/kimi-k3-int3-t4"},
            {"model_id": "qwen-lm/qwen-3"}
        ]
    }
    runtime = {
        "datasets": [
            "pavanshrivastav/aasha-aios-v6-bundle",
            "pavanshrivastav/math-simulation-learning-dataset",
            "pavanshrivastav/safe-learning"
        ],
        "bundles": [
            {"path": "datasets/pavanshrivastav/anant-asha-plan/aasha.bundle"},
            {"path": "datasets/pavanshrivastav/aasha-v6-assets/assets.bundle"}
        ],
        "pdf_files": [{"path": "datasets/pavanshrivastav/kids-pdf-books/book-reference.pdf"}],
        "files": [{"path": "datasets/pavanshrivastav/3d-visual-scene-and-simulated-environment-dataset/BEACH.blend"}],
        "csv_files": [{"path": "tctm-stock-performance/TCTM_stock_data.csv"}],
        "models": ["google/gemma-4", "andy2709/kimi-k3-int3-t4", "qwen-lm/qwen-3"]
    }
    cp, rp = tmp_path / "catalog.json", tmp_path / "runtime.json"
    write_json(cp, catalog)
    write_json(rp, runtime)
    result = reconcile_runtime_inventory(cp, rp)
    assert result["complete"] is True
    assert result["observed_dataset_count"] == 8
    assert result["observed_model_count"] == 3


def test_builder_materializes_local_image_asset_and_keeps_reference_only_in_record(tmp_path):
    root = tmp_path / "input"
    root.mkdir()
    (root / "diagram.png").write_bytes(b"fake-png-bytes")
    (root / "examples.jsonl").write_text(
        json.dumps({"q": "Identify the cell.", "a": "Nucleus", "image_path": "diagram.png", "id": "q1"}) + "\\n",
        encoding="utf-8"
    )
    adapters = {"adapters": [{
        "enabled": True, "source_id": "owned.visual", "path": "examples.jsonl",
        "format": "jsonl", "rights_status": "approved", "training_eligible": True,
        "license_id": "internal-owned",
        "fields": {"question": "q", "answer": "a", "source_record_id": "id"},
        "asset_fields": [{"source_field": "image_path", "required": True}]
    }]}
    policy = {"canonical_record_schema": "test.v1", "split_policy": {
        "seed": "test", "ratios": {"train": 0.8, "validation": 0.1, "test": 0.1}
    }}
    ap, pp = tmp_path / "adapters.json", tmp_path / "policy.json"
    write_json(ap, adapters)
    write_json(pp, policy)
    output = tmp_path / "out"
    result = build_unified_dataset(root, ap, pp, output)
    record = json.loads((output / "unified_dataset.jsonl").read_text().splitlines()[0])
    asset = json.loads((output / "assets.jsonl").read_text().splitlines()[0])
    assert result["asset_count"] == 1
    assert record["modality"] == "multimodal"
    assert record["asset_refs"][0]["asset_id"] == asset["asset_id"]
    assert (output / asset["relative_path"]).read_bytes() == b"fake-png-bytes"


def test_asset_path_traversal_is_rejected(tmp_path):
    root = tmp_path / "input"
    root.mkdir()
    outside = tmp_path / "outside.png"
    outside.write_bytes(b"not-allowed")
    (root / "examples.jsonl").write_text(
        json.dumps({"q": "Question", "a": "Answer", "image_path": "../outside.png"}) + "\\n",
        encoding="utf-8"
    )
    adapters = {"adapters": [{
        "enabled": True, "source_id": "owned.visual", "path": "examples.jsonl",
        "format": "jsonl", "rights_status": "approved", "training_eligible": True,
        "fields": {"question": "q", "answer": "a"},
        "asset_fields": [{"source_field": "image_path", "required": True}]
    }]}
    policy = {"canonical_record_schema": "test.v1", "split_policy": {
        "seed": "test", "ratios": {"train": 0.8, "validation": 0.1, "test": 0.1}
    }}
    ap, pp = tmp_path / "adapters.json", tmp_path / "policy.json"
    write_json(ap, adapters)
    write_json(pp, policy)
    result = build_unified_dataset(root, ap, pp, tmp_path / "out")
    assert result["accepted_records"] == 0
    assert result["skipped_reasons"]["asset_materialization_failed"] == 1


def test_parquet_support_is_optional_and_explicit(tmp_path):
    import pytest
    pa = pytest.importorskip("pyarrow")
    import pyarrow.parquet as pq
    root = tmp_path / "input"
    root.mkdir()
    table = pa.table({"q": ["What is 1+1?"], "a": ["2"]})
    pq.write_table(table, root / "examples.parquet")
    adapters = {"adapters": [{
        "enabled": True, "source_id": "owned.parquet", "path": "examples.parquet",
        "format": "parquet", "rights_status": "approved", "training_eligible": True,
        "fields": {"question": "q", "answer": "a"}
    }]}
    policy = {"canonical_record_schema": "test.v1", "split_policy": {
        "seed": "test", "ratios": {"train": 0.8, "validation": 0.1, "test": 0.1}
    }}
    ap, pp = tmp_path / "adapters.json", tmp_path / "policy.json"
    write_json(ap, adapters)
    write_json(pp, policy)
    result = build_unified_dataset(root, ap, pp, tmp_path / "out")
    assert result["accepted_records"] == 1
