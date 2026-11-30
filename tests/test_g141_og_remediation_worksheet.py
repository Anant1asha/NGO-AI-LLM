import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g141_og_remediation_worksheet import (
    build_og_remediation_worksheet,
    verify_og_remediation_worksheet,
)


class TestG141OgRemediationWorksheet(unittest.TestCase):
    def test_valid_worksheet_and_sha256(self):
        ws = build_og_remediation_worksheet(
            student_id="stu-g141-01",
            graph_id="og-fractions-10",
            next_node="N3_ADD",
            mastery_pct=50.0,
        )
        self.assertTrue(ws["ok"])
        self.assertEqual(ws["worksheet_id"], "OGWS-OG-FRACTIONS-10-STU-G141-01-N3_ADD")
        self.assertEqual(len(ws["items"]), 3)
        self.assertIn("अभ्यास पत्रक", ws["prompt_hi"])
        self.assertTrue(verify_og_remediation_worksheet(ws))

        tampered = dict(ws)
        tampered["target_node"] = "N4_WORD"
        self.assertFalse(verify_og_remediation_worksheet(tampered))

    def test_rejects_invalid_inputs(self):
        bad = build_og_remediation_worksheet("", "OG-1", "", -1.0)
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_OG_WORKSHEET_INPUT")


if __name__ == "__main__":
    unittest.main()
