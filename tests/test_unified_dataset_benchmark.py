import json
from pathlib import Path

from aasha.unified_dataset.benchmark import score_predictions


def test_benchmark_scores_models_and_subject_breakdowns(tmp_path):
    predictions = [
        {"model_id": "model-a", "record_id": "1", "expected_answer": "4", "predicted_answer": "4", "subject": "Math"},
        {"model_id": "model-a", "record_id": "2", "expected_answer": "Paris", "predicted_answer": "London", "subject": "Geography"},
        {"model_id": "model-b", "record_id": "1", "expected_answer": "4", "predicted_answer": "4.0", "subject": "Math"},
    ]
    path = tmp_path / "predictions.jsonl"
    path.write_text("".join(json.dumps(row) + "\n" for row in predictions), encoding="utf-8")
    result = score_predictions(path)
    assert result["prediction_rows"] == 3
    assert result["models"]["model-a"]["exact_match"] == 0.5
    assert result["models"]["model-b"]["exact_match"] == 0.0
    assert result["models"]["model-a"]["by_subject"]["Math"]["examples"] == 1


def test_benchmark_requires_prediction_contract(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text(json.dumps({"model_id": "m"}) + "\n", encoding="utf-8")
    try:
        score_predictions(path)
    except ValueError as exc:
        assert "missing fields" in str(exc)
    else:
        raise AssertionError("Expected missing prediction fields to fail")
