import unittest

from src.aasha.orchestrator.g130_weekly_sw_e2e_audit import (
    run_weekly_sw_cache_e2e_audit,
    verify_weekly_sw_cache_e2e_audit,
)


class TestG130WeeklySwE2EAudit(unittest.TestCase):
    def test_chains_g126_to_g129_and_verifies_seal(self) -> None:
        audit = run_weekly_sw_cache_e2e_audit(
            center_id="CTR-03",
            week_id="2026-W48",
            student_id="STU-G130-01",
            assets=[
                {"path": "/packs/ch7_learn.html", "size_bytes": 1420779},
                {"path": "/packs/ch7_arena.html", "size_bytes": 1390000},
            ],
            initial_cached_count=1,
        )
        self.assertTrue(audit["ok"])
        self.assertEqual(audit["stages_verified"], ["G126", "G127", "G128", "G129"])
        self.assertEqual(audit["repair_status"], "CACHE_REPAIRED_VERIFIED")
        self.assertTrue(verify_weekly_sw_cache_e2e_audit(audit))

        tampered = dict(audit, repair_status="TAMPERED")
        self.assertFalse(verify_weekly_sw_cache_e2e_audit(tampered))

    def test_rejects_missing_inputs(self) -> None:
        res = run_weekly_sw_cache_e2e_audit("", "2026-W48", "STU-1", [])
        self.assertFalse(res["ok"])
        self.assertEqual(res["error"], "CENTER_WEEK_STUDENT_AND_ASSETS_REQUIRED")


if __name__ == "__main__":
    unittest.main()
