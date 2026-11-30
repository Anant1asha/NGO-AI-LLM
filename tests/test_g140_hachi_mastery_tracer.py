import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g140_hachi_mastery_tracer import (
    trace_hachi_og_node_mastery,
    verify_hachi_og_mastery_trace,
)


class TestG140HachiMasteryTracer(unittest.TestCase):
    def test_valid_mastery_trace_and_next_node(self):
        trace = trace_hachi_og_node_mastery(
            student_id="stu-g140-01",
            graph_id="og-fractions-01",
            mastered_nodes=["N1_PARTS", "N2_EQUIV"],
            all_nodes=["N1_PARTS", "N2_EQUIV", "N3_ADD", "N4_WORD"],
        )
        self.assertTrue(trace["ok"])
        self.assertEqual(trace["mastered_count"], 2)
        self.assertEqual(trace["total_nodes"], 4)
        self.assertEqual(trace["mastery_pct"], 50.0)
        self.assertEqual(trace["next_remediation_node"], "N3_ADD")
        self.assertTrue(verify_hachi_og_mastery_trace(trace))

        tampered = dict(trace)
        tampered["mastery_pct"] = 100.0
        self.assertFalse(verify_hachi_og_mastery_trace(tampered))

    def test_rejects_empty_inputs(self):
        bad = trace_hachi_og_node_mastery("", "OG-1", [], [])
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_HACHI_MASTERY_INPUT")


if __name__ == "__main__":
    unittest.main()
