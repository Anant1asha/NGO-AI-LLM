import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import aasha_v6_real_loop_cycle as cyc  # noqa: E402


class TestAashaV6RealLoopCycle(unittest.TestCase):
    def test_compare_cycle_metrics_baseline_improved_parity_regressed(self):
        base = {
            "cycle_id": "cyc-1",
            "chapter_id": "CH1",
            "metrics": {
                "all_gates_ok": True,
                "figures_count": 4,
                "source_exercise_count": 8,
                "contract_exercise_count": 8,
                "kpack_question_count": 8,
                "tln_nodes": 3,
                "arena_bytes": 1000,
                "learn_bytes": 500,
                "kpack_bytes": 200,
            },
        }
        self.assertEqual(cyc.compare_cycle_metrics(base, None)["status"], "BASELINE")

        same = json.loads(json.dumps(base))
        same["cycle_id"] = "cyc-2"
        self.assertEqual(cyc.compare_cycle_metrics(same, base)["status"], "PARITY")

        better = json.loads(json.dumps(base))
        better["cycle_id"] = "cyc-3"
        better["metrics"]["figures_count"] = 8
        better["metrics"]["tln_nodes"] = 4
        cmp_better = cyc.compare_cycle_metrics(better, base)
        self.assertEqual(cmp_better["status"], "IMPROVED")
        self.assertEqual(cmp_better["deltas"]["figures_count"], 4)

        worse = json.loads(json.dumps(base))
        worse["cycle_id"] = "cyc-4"
        worse["metrics"]["contract_exercise_count"] = 4
        self.assertEqual(cyc.compare_cycle_metrics(worse, base)["status"], "REGRESSED")

    def test_n8n_notification_does_not_fake_success_when_unconfigured(self):
        res = cyc.notify_n8n_webhook("", {"cycle_id": "cyc-1"})
        self.assertFalse(res["sent"])
        self.assertEqual(res["reason"], "N8N_WEBHOOK_URL_NOT_CONFIGURED")

    def test_load_previous_cycle_reads_latest_matching_chapter(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "cycle_ledger.jsonl"
            ledger.write_text(
                "\n".join([
                    json.dumps({"cycle_id": "c1", "chapter_id": "A", "metrics": {"figures_count": 2}}),
                    json.dumps({"cycle_id": "c2", "chapter_id": "B", "metrics": {"figures_count": 5}}),
                    json.dumps({"cycle_id": "c3", "chapter_id": "A", "metrics": {"figures_count": 8}}),
                ]) + "\n",
                encoding="utf-8",
            )
            prev = cyc.load_previous_cycle(ledger, "A")
            self.assertIsNotNone(prev)
            self.assertEqual(prev["cycle_id"], "c3")
            self.assertIsNone(cyc.load_previous_cycle(ledger, "MISSING"))


if __name__ == "__main__":
    unittest.main()
