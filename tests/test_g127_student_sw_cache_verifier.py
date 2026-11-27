import unittest

from src.aasha.orchestrator.g126_weekly_sw_manifest_signer import (
    sign_weekly_sw_precache_manifest,
)
from src.aasha.orchestrator.g127_student_sw_cache_verifier import (
    verify_student_sw_cache_readiness,
    verify_sw_cache_ready_receipt,
)


class TestG127StudentSwCacheVerifier(unittest.TestCase):
    def test_verifies_cache_ready_receipt_from_g126_manifest(self) -> None:
        manifest = sign_weekly_sw_precache_manifest(
            "CTR-03",
            "2026-W48",
            [
                {"path": "/packs/ch7_learn.html", "size_bytes": 1420779},
                {"path": "/packs/ch7_arena.html", "size_bytes": 1390000},
            ],
        )
        receipt = verify_student_sw_cache_readiness("STU-G127-01", manifest, 2)
        self.assertTrue(receipt["ok"])
        self.assertTrue(receipt["cache_ready"])
        self.assertEqual(receipt["cache_status"], "CACHE_READY_OFFLINE")
        self.assertTrue(verify_sw_cache_ready_receipt(receipt))

        tampered = dict(receipt, cached_asset_count=99)
        self.assertFalse(verify_sw_cache_ready_receipt(tampered))

    def test_rejects_tampered_manifest_or_bad_count(self) -> None:
        manifest = sign_weekly_sw_precache_manifest(
            "CTR-03",
            "2026-W48",
            [{"path": "/packs/ch7_learn.html", "size_bytes": 1420779}],
        )
        bad_manifest = dict(manifest, asset_count=99)
        self.assertEqual(
            verify_student_sw_cache_readiness("STU-G127-01", bad_manifest, 1)["error"],
            "INVALID_OR_TAMPERED_SW_MANIFEST",
        )
        self.assertEqual(
            verify_student_sw_cache_readiness("", manifest, 1)["error"],
            "INVALID_STUDENT_OR_CACHED_COUNT",
        )


if __name__ == "__main__":
    unittest.main()
