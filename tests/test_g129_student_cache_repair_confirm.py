import unittest

from src.aasha.orchestrator.g129_student_cache_repair_confirm import (
    confirm_student_cache_repair,
    verify_student_cache_repair_confirmation,
)


class TestG129StudentCacheRepairConfirm(unittest.TestCase):
    def test_confirms_repaired_cache_and_verifies_seal(self) -> None:
        c = confirm_student_cache_repair(
            student_id="STU-G129-01",
            dispatch_id="CRDL-CTR-03-STU-G129-01-SWMF-CTR-03-2026-W48",
            expected_asset_count=5,
            repaired_asset_count=5,
        )
        self.assertTrue(c["ok"])
        self.assertTrue(c["repair_verified"])
        self.assertEqual(c["repair_status"], "CACHE_REPAIRED_VERIFIED")
        self.assertTrue(verify_student_cache_repair_confirmation(c))

        tampered = dict(c, repaired_asset_count=1)
        self.assertFalse(verify_student_cache_repair_confirmation(tampered))

    def test_rejects_invalid_inputs(self) -> None:
        self.assertEqual(
            confirm_student_cache_repair("", "CRDL-1", 5, 5)["error"],
            "INVALID_CACHE_REPAIR_CONFIRM_INPUT",
        )
        self.assertEqual(
            confirm_student_cache_repair("STU-1", "CRDL-1", 5, -1)["error"],
            "INVALID_CACHE_REPAIR_CONFIRM_INPUT",
        )


if __name__ == "__main__":
    unittest.main()
