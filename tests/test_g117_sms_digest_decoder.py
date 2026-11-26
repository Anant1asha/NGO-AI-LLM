import unittest

from src.aasha.orchestrator.g116_solar_centre_voice_digest import (
    build_solar_centre_voice_digest,
)
from src.aasha.orchestrator.g117_sms_digest_decoder import (
    decode_and_verify_solar_voice_sms,
    verify_decoded_sms_digest,
)


class TestG117SmsDigestDecoder(unittest.TestCase):
    def test_roundtrip_decode_from_g116_sms_payload(self) -> None:
        digest = build_solar_centre_voice_digest(
            district_id="UP-GBN-01",
            centre_rollups=[
                {"center_id": "CTR-03", "learner_count": 40, "avg_score_pct": 88.0},
                {"center_id": "CTR-04", "learner_count": 60, "avg_score_pct": 82.0},
            ],
        )
        decoded = decode_and_verify_solar_voice_sms(digest["sms_payload"])
        self.assertTrue(decoded["ok"])
        self.assertEqual(decoded["district_id"], "UP-GBN-01")
        self.assertEqual(decoded["centre_count"], 2)
        self.assertEqual(decoded["total_learners"], 100)
        self.assertEqual(decoded["district_avg_score_pct"], 84.4)
        self.assertTrue(decoded["tier_consistent"])
        self.assertTrue(verify_decoded_sms_digest(decoded))

        tampered = dict(decoded, total_learners=999)
        self.assertFalse(verify_decoded_sms_digest(tampered))

    def test_rejects_malformed_or_oversized_sms(self) -> None:
        self.assertEqual(
            decode_and_verify_solar_voice_sms("BAD|PAYLOAD")["error"],
            "MALFORMED_SOLAR_VOICE_SMS",
        )
        self.assertEqual(
            decode_and_verify_solar_voice_sms("A" * 165)["error"],
            "SMS_PAYLOAD_MISSING_OR_OVERSIZED",
        )


if __name__ == "__main__":
    unittest.main()
