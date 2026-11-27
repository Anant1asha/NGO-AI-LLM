import unittest

from src.aasha.orchestrator.g123_parent_voice_qr_badge import issue_parent_voice_qr_badge
from src.aasha.orchestrator.g124_parent_qr_verifier import (
    parse_and_verify_parent_vqr_payload,
    verify_family_engagement_receipt,
)


class TestG124ParentQrVerifier(unittest.TestCase):
    def test_verifies_g123_vqr_payload_and_seals_receipt(self) -> None:
        badge = issue_parent_voice_qr_badge("STU-G121-A", "CTR-03", "2026-W48", 1232, 1)
        receipt = parse_and_verify_parent_vqr_payload(
            badge["qr_payload"],
            expected_badge_sha256=badge["badge_sha256"],
        )
        self.assertTrue(receipt["ok"])
        self.assertEqual(receipt["student_id"], "STU-G121-A")
        self.assertEqual(receipt["elo_score"], 1232)
        self.assertTrue(verify_family_engagement_receipt(receipt))

        tampered = dict(receipt, elo_score=2000)
        self.assertFalse(verify_family_engagement_receipt(tampered))

    def test_rejects_malformed_or_signature_mismatch(self) -> None:
        self.assertEqual(
            parse_and_verify_parent_vqr_payload("BAD|QR")["error"],
            "MALFORMED_PARENT_VQR_PAYLOAD",
        )
        badge = issue_parent_voice_qr_badge("STU-G121-A", "CTR-03", "2026-W48", 1232, 1)
        self.assertEqual(
            parse_and_verify_parent_vqr_payload(badge["qr_payload"], expected_badge_sha256="deadbeef0000")["error"],
            "VQR_SIGNATURE_MISMATCH",
        )


if __name__ == "__main__":
    unittest.main()
