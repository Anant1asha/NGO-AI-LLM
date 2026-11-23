import unittest

from src.aasha.orchestrator.g101_solar_centre_weekly_rollup import (
    build_solar_centre_weekly_rollup,
    verify_solar_rollup_pack,
)


class TestG101SolarCentreWeeklyRollup(unittest.TestCase):
    def test_optimal_and_low_battery_rollup_tiers(self) -> None:
        opt = build_solar_centre_weekly_rollup("CTR-GN-01", "2026-W47", 88.0, 2450.5, 42, 130, 86.4)
        self.assertTrue(opt["ok"])
        self.assertEqual(opt["power_health_tier"], "OPTIMAL_SOLAR")
        self.assertEqual(opt["sync_priority"], "IMMEDIATE_SYNC")
        self.assertTrue(opt["offline_only"])
        self.assertTrue(opt["zero_external_urls"])
        self.assertTrue(verify_solar_rollup_pack(opt))

        low = build_solar_centre_weekly_rollup("CTR-GN-01", "2026-W47", 18.0, 410.0, 20, 45, 79.0)
        self.assertEqual(low["power_health_tier"], "LOW_BATTERY_ALERT")
        self.assertEqual(low["sync_priority"], "DEFER_TO_SOLAR_PEAK")

    def test_rejects_out_of_bounds_or_tamper(self) -> None:
        self.assertEqual(
            build_solar_centre_weekly_rollup("CTR-01", "2026-W47", 105.0, 1000.0, 10, 20, 80.0)["error"],
            "PERCENTAGE_OUT_OF_BOUNDS",
        )
        p = build_solar_centre_weekly_rollup("CTR-01", "2026-W47", 75.0, 1000.0, 10, 20, 80.0)
        tampered = dict(p, battery_pct=99.0)
        self.assertFalse(verify_solar_rollup_pack(tampered))


if __name__ == "__main__":
    unittest.main()
