import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g137_district_dignity_rollup import (
    build_district_dignity_equity_rollup,
    verify_district_dignity_rollup,
)


class TestG137DistrictDignityRollup(unittest.TestCase):
    def test_valid_multi_centre_rollup_and_sha256(self):
        doc = build_district_dignity_equity_rollup(
            "dist-gbn-01",
            [
                {"center_id": "CTR-01", "record_count": 10, "total_seva_xp": 1050, "avg_streak_days": 8.0},
                {"center_id": "CTR-02", "record_count": 12, "total_seva_xp": 960, "avg_streak_days": 6.0},
            ],
        )
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["rollup_id"], "DDRP-DIST-GBN-01-2C")
        self.assertEqual(doc["centre_count"], 2)
        self.assertEqual(doc["total_learners"], 22)
        self.assertEqual(doc["total_seva_xp"], 2010)
        self.assertEqual(doc["mean_streak_days"], 7.0)
        self.assertEqual(doc["equity_parity_score"], 0.75)
        self.assertTrue(verify_district_dignity_rollup(doc))

        tampered = dict(doc)
        tampered["equity_parity_score"] = 1.0
        self.assertFalse(verify_district_dignity_rollup(tampered))

    def test_rejects_empty_district_or_briefs(self):
        bad = build_district_dignity_equity_rollup("", [])
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_DISTRICT_ROLLUP_INPUT")


if __name__ == "__main__":
    unittest.main()
