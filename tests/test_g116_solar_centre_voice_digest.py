import unittest

from src.aasha.orchestrator.g116_solar_centre_voice_digest import (
    build_solar_centre_voice_digest,
    verify_solar_centre_voice_digest,
)


class TestG116SolarCentreVoiceDigest(unittest.TestCase):
    def test_compresses_multi_centre_voice_metrics_under_160_bytes(self) -> None:
        digest = build_solar_centre_voice_digest(
            district_id="UP-GBN-01",
            centre_rollups=[
                {"center_id": "CTR-03", "learner_count": 40, "avg_score_pct": 88.0},
                {"center_id": "CTR-04", "learner_count": 60, "avg_score_pct": 82.0},
            ],
        )
        self.assertTrue(digest["ok"])
        self.assertEqual(digest["total_learners"], 100)
        self.assertEqual(digest["district_avg_score_pct"], 84.4)
        self.assertTrue(digest["within_sms_160b"])
        self.assertTrue(digest["offline_only"])
        self.assertTrue(digest["zero_external_urls"])
        self.assertTrue(verify_solar_centre_voice_digest(digest))

        tampered = dict(digest, district_avg_score_pct=99.9)
        self.assertFalse(verify_solar_centre_voice_digest(tampered))

    def test_rejects_missing_district_or_bad_bounds(self) -> None:
        self.assertEqual(
            build_solar_centre_voice_digest("", [{"center_id": "C1", "learner_count": 10, "avg_score_pct": 80}])["error"],
            "DISTRICT_ID_REQUIRED",
        )
        self.assertEqual(
            build_solar_centre_voice_digest("UP-01", [{"center_id": "C1", "learner_count": 10, "avg_score_pct": 120}])["error"],
            "INVALID_CENTRE_ROLLUP_ROW",
        )


if __name__ == "__main__":
    unittest.main()
