import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g136_dignity_impact_brief import (
    build_dignity_impact_board_brief,
    verify_dignity_impact_board_brief,
)


class TestG136DignityImpactBrief(unittest.TestCase):
    def test_valid_bilingual_brief_and_sha256_verification(self):
        brief = build_dignity_impact_board_brief(
            center_id="ctr-06",
            record_count=12,
            total_seva_xp=1260,
            avg_streak_days=7.5,
            export_sha256="a" * 64,
        )
        self.assertTrue(brief["ok"])
        self.assertEqual(brief["brief_id"], "DBRF-CTR-06-12R")
        self.assertIn("गरिमा के साथ सीखना", brief["story_hi"])
        self.assertIn("not charity", brief["story_en"])
        self.assertTrue(verify_dignity_impact_board_brief(brief))

        tampered = dict(brief)
        tampered["total_seva_xp"] = 9999
        self.assertFalse(verify_dignity_impact_board_brief(tampered))

    def test_rejects_invalid_inputs(self):
        bad = build_dignity_impact_board_brief(
            center_id="",
            record_count=0,
            total_seva_xp=-1,
            avg_streak_days=0,
            export_sha256="bad",
        )
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_DIGNITY_BRIEF_INPUT")


if __name__ == "__main__":
    unittest.main()
