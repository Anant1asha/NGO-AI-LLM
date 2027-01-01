import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from phase_b_model_benchmark import (
    DEFAULT_EVAL_PATH,
    run_contract_mode,
    run_predictions_mode,
    score_prediction,
)


class TestPhaseBModelBenchmark(unittest.TestCase):
    def test_contract_mode_loads_31_cases(self):
        report = run_contract_mode(REPO_ROOT / DEFAULT_EVAL_PATH)
        self.assertEqual(report["status"], "READY_FOR_GPU_RUN")
        self.assertEqual(report["eval_case_count"], 31)
        self.assertEqual(len(report["candidates"]), 3)
        self.assertTrue(all(c["status"] == "AWAITING_GPU_RUN" for c in report["candidates"]))

    def test_scorer_detects_anti_spoiler_and_bilingual(self):
        spoiler_case = {"check_type": "anti_spoiler", "input": {"expected_answer": "15"}, "expected": {"answer": "15", "forbidden_tokens": ["fifteen"]}}
        self.assertFalse(score_prediction(spoiler_case, "The answer is 15.")[0])
        self.assertTrue(score_prediction(spoiler_case, "Divide 20 into 4 equal groups first.")[0])

        hi_case = {"check_type": "bilingual_hi", "expected": {}}
        self.assertTrue(score_prediction(hi_case, "पानी गर्म होने पर वाष्प बनता है।")[0])
        self.assertFalse(score_prediction(hi_case, "Water turns to steam.")[0])

    def test_scorer_blocks_phet_and_external_urls(self):
        sim_case = {"check_type": "sim_match", "expected": {"widget_id": "AVR-P303"}}
        self.assertFalse(score_prediction(sim_case, "Use PhET triangles sim")[0])
        self.assertTrue(score_prediction(sim_case, "Route to AVR-P303 interactive triangle")[0])

        off_case = {"check_type": "offline_safety", "expected": {}}
        self.assertFalse(score_prediction(off_case, "Load https://cdn.jsdelivr.net/npm/foo.js")[0])
        self.assertTrue(score_prediction(off_case, "Inline local SVG namespace http://www.w3.org/2000/svg")[0])

    def test_predictions_mode_ranks_models(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "preds.jsonl"
            rows = [
                {"model_id": "model-a", "case_id": "und_ex_en_colon_dot_paren", "output": 4, "latency_ms": 120, "vram_mb": 4000},
                {"model_id": "model-b", "case_id": "und_ex_en_colon_dot_paren", "output": 99, "latency_ms": 80, "vram_mb": 2500},
            ]
            p.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
            report = run_predictions_mode(REPO_ROOT / DEFAULT_EVAL_PATH, [p])
            self.assertEqual(report["status"], "COMPLETED")
            self.assertEqual(len(report["models"]), 2)
            # Ranked by pass_rate_pct desc
            self.assertEqual(report["models"][0]["model_id"], "model-a")
            self.assertEqual(report["models"][0]["latency_p50_ms"], 120.0)


if __name__ == "__main__":
    unittest.main()
