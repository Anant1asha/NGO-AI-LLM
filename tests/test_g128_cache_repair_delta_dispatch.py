import unittest

from src.aasha.orchestrator.g128_cache_repair_delta_dispatch import (
    build_cache_repair_delta_dispatch,
    verify_cache_repair_delta_dispatch,
)


class TestG128CacheRepairDeltaDispatch(unittest.TestCase):
    def test_dispatches_delta_on_missing_assets_and_verifies(self) -> None:
        d = build_cache_repair_delta_dispatch(
            center_id="CTR-03",
            student_id="STU-G128-01",
            manifest_id="SWMF-CTR-03-2026-W48",
            expected_asset_count=5,
            cached_asset_count=3,
        )
        self.assertTrue(d["ok"])
        self.assertEqual(d["missing_asset_count"], 2)
        self.assertEqual(d["repair_mode"], "OTA_DELTA_REPAIR_DISPATCHED")
        self.assertTrue(verify_cache_repair_delta_dispatch(d))

        tampered = dict(d, missing_asset_count=0)
        self.assertFalse(verify_cache_repair_delta_dispatch(tampered))

    def test_rejects_invalid_inputs(self) -> None:
        self.assertEqual(
            build_cache_repair_delta_dispatch("", "STU-1", "M1", 5, 3)["error"],
            "INVALID_CACHE_REPAIR_DELTA_INPUT",
        )
        self.assertEqual(
            build_cache_repair_delta_dispatch("CTR-03", "STU-1", "M1", 5, -1)["error"],
            "INVALID_CACHE_REPAIR_DELTA_INPUT",
        )


if __name__ == "__main__":
    unittest.main()
