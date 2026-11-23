import unittest

from src.aasha.orchestrator.g99_parent_seva_qr_verifier import (
    issue_parent_seva_certificate_qr,
    verify_parent_seva_certificate_qr,
)


class TestG99ParentSevaQrVerifier(unittest.TestCase):
    def test_issue_and_verify_certificate_qr(self) -> None:
        cert = issue_parent_seva_certificate_qr(
            student_id="STU-G99-01",
            badge_id="BADGE-TOURN-01-STU-G99-01",
            chapter_id="NCERT-G08-SCI-CH08",
            badge_tier="GOLD_SEVA_CHAMPION",
            xp_awarded=60,
        )
        self.assertTrue(cert["ok"])
        self.assertTrue(cert["offline_only"])
        self.assertTrue(cert["zero_external_urls"])
        ver = verify_parent_seva_certificate_qr(cert)
        self.assertTrue(ver["verified"])

    def test_detects_tamper_and_invalid_inputs(self) -> None:
        cert = issue_parent_seva_certificate_qr("STU-01", "BADGE-01", "CH01")
        tampered = dict(cert, xp_awarded=999)
        ver = verify_parent_seva_certificate_qr(tampered)
        self.assertFalse(ver["verified"])
        self.assertEqual(ver["error"], "CERTIFICATE_SHA256_MISMATCH")
        self.assertEqual(
            issue_parent_seva_certificate_qr("STU-01", "BADGE-01", "CH01", xp_awarded=-5)["error"],
            "XP_CANNOT_BE_NEGATIVE",
        )


if __name__ == "__main__":
    unittest.main()
