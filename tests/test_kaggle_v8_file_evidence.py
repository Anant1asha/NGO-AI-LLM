import json
from pathlib import Path


def test_kaggle_v8_file_evidence_covers_three_models_and_seed_data():
    evidence = json.loads(Path("config/aasha_kaggle_v8_file_evidence.json").read_text(encoding="utf-8"))
    assert {item["model_id"] for item in evidence["model_files"]} == {
        "google/gemma-4", "andy2709/kimi-k3-int3-t4", "qwen-lm/qwen-3"
    }
    assert len(evidence["structured_dataset_files"]) == 3
    assert evidence["visual_scene_dataset"]["blender_scene_files"] == 2
    assert any("92-of-00094" in item["path"] for item in evidence["model_files"])
    assert any("93-of-00094" in item["path"] for item in evidence["model_files"])
    assert any("base-model identity" in note for note in evidence["readiness_notes"])
