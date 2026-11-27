import unittest

from src.aasha.orchestrator.g126_weekly_sw_manifest_signer import (
    sign_weekly_sw_precache_manifest,
    verify_weekly_sw_precache_manifest,
)


class TestG126WeeklySwManifestSigner(unittest.TestCase):
    def test_signs_and_verifies_weekly_manifest(self) -> None:
        m = sign_weekly_sw_precache_manifest(
            center_id="CTR-03",
            week_id="2026-W48",
            assets=[
                {"path": "/packs/NCERT-G06-MATH-CH07_Learning.html", "size_bytes": 1420779},
                {"path": "/packs/NCERT-G06-MATH-CH07_Arena.html", "size_bytes": 1390000},
            ],
        )
        self.assertTrue(m["ok"])
        self.assertEqual(m["asset_count"], 2)
        self.assertTrue(m["within_20_mib_per_asset"])
        self.assertTrue(verify_weekly_sw_precache_manifest(m))

        tampered = dict(m, asset_count=99)
        self.assertFalse(verify_weekly_sw_precache_manifest(tampered))

    def test_rejects_external_url_or_oversize_asset(self) -> None:
        self.assertEqual(
            sign_weekly_sw_precache_manifest(
                "CTR-03",
                "2026-W48",
                [{"path": "https://cdn.example.com/app.html", "size_bytes": 1000}],
            )["error"],
            "EXTERNAL_URL_OR_EMPTY_PATH_FORBIDDEN",
        )
        self.assertEqual(
            sign_weekly_sw_precache_manifest(
                "CTR-03",
                "2026-W48",
                [{"path": "/packs/huge.html", "size_bytes": 25_000_000}],
            )["error"],
            "ASSET_EXCEEDS_20_MIB_CAP",
        )


if __name__ == "__main__":
    unittest.main()
