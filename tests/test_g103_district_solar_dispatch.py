import unittest

from src.aasha.orchestrator.g103_district_solar_dispatch import (
    build_district_solar_dispatch_plan,
    verify_solar_dispatch_plan,
)


class TestG103DistrictSolarDispatch(unittest.TestCase):
    def test_prioritizes_critical_battery_and_pedagogy_tickets(self) -> None:
        plan = build_district_solar_dispatch_plan(
            district_id="DIST-GBN-01",
            week_label="2026-W47",
            centres=[
                {"center_id": "CTR-01", "battery_pct": 15.0, "avg_mastery_pct": 85.0},
                {"center_id": "CTR-02", "battery_pct": 26.0, "avg_mastery_pct": 80.0},
                {"center_id": "CTR-03", "battery_pct": 88.0, "avg_mastery_pct": 62.0},
            ],
        )
        self.assertTrue(plan["ok"])
        self.assertEqual(plan["tickets_count"], 3)
        self.assertEqual(plan["tickets"][0]["priority_tier"], "P1_CRITICAL")
        self.assertEqual(plan["tickets"][1]["priority_tier"], "P2_HIGH")
        self.assertEqual(plan["tickets"][2]["priority_tier"], "P3_PEDAGOGY")
        self.assertTrue(plan["offline_only"])
        self.assertTrue(plan["zero_external_urls"])
        self.assertTrue(verify_solar_dispatch_plan(plan))

    def test_rejects_invalid_bounds_and_tamper(self) -> None:
        self.assertEqual(
            build_district_solar_dispatch_plan("D1", "2026-W47", [{"center_id": "C1", "battery_pct": 120}])["error"],
            "PERCENTAGE_OUT_OF_BOUNDS",
        )
        p = build_district_solar_dispatch_plan("D1", "2026-W47", [{"center_id": "C1", "battery_pct": 18}])
        tampered = dict(p, tickets_count=99)
        self.assertFalse(verify_solar_dispatch_plan(tampered))


if __name__ == "__main__":
    unittest.main()
