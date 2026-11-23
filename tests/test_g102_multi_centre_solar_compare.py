import unittest

from src.aasha.orchestrator.g101_solar_centre_weekly_rollup import build_solar_centre_weekly_rollup
from src.aasha.orchestrator.g102_multi_centre_solar_compare import compare_multi_centre_solar_rollups


class TestG102MultiCentreSolarCompare(unittest.TestCase):
    def test_compare_and_rank_centres_with_at_risk_flag(self) -> None:
        c1 = build_solar_centre_weekly_rollup("CTR-GN-01", "2026-W47", 90.0, 2500.0, 45, 140, 89.0)
        c2 = build_solar_centre_weekly_rollup("CTR-NOIDA-02", "2026-W47", 22.0, 600.0, 25, 60, 78.0)
        res = compare_multi_centre_solar_rollups([c1, c2])
        self.assertTrue(res["ok"])
        self.assertEqual(res["top_centre_id"], "CTR-GN-01")
        self.assertEqual(res["at_risk_centres"], ["CTR-NOIDA-02"])
        self.assertTrue(res["offline_only"])
        self.assertTrue(res["zero_external_urls"])
        self.assertEqual(len(res["federation_compare_sha256"]), 64)

    def test_rejects_fewer_than_two_unique_centres(self) -> None:
        c1 = build_solar_centre_weekly_rollup("CTR-GN-01", "2026-W47", 90.0, 2500.0, 45, 140, 89.0)
        self.assertEqual(compare_multi_centre_solar_rollups([c1])["error"], "MIN_TWO_CENTRES_REQUIRED")
        self.assertEqual(compare_multi_centre_solar_rollups([c1, c1])["error"], "MIN_TWO_UNIQUE_CENTRES_REQUIRED")


if __name__ == "__main__":
    unittest.main()
