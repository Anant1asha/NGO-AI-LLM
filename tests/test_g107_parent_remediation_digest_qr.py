import unittest

from src.aasha.orchestrator.g107_parent_remediation_digest_qr import (
    build_parent_remediation_digest_qr,
    verify_parent_remediation_digest_qr,
)


class TestG107ParentRemediationDigestQr(unittest.TestCase):
    def test_build_and_verify_bilingual_digest(self) -> None:
        d = build_parent_remediation_digest_qr(
            student_id="STU-G107-01",
            center_id="CTR-03",
            closure_id="CLOSE-CTR-03-REM-CH07",
            chapter_id="NCERT-G06-MATH-CH07",
            clearance_rate_pct=92.5,
        )
        self.assertTrue(d["ok"])
        self.assertTrue(d["offline_only"])
        self.assertTrue(d["zero_external_urls"])
        self.assertIn("अध्याय", d["bilingual_summary_hi"])
        self.assertTrue(verify_parent_remediation_digest_qr(d))

        tampered = dict(d, clearance_rate_pct=100.0)
        self.assertFalse(verify_parent_remediation_digest_qr(tampered))

    def test_rejects_invalid_bounds_or_missing_ids(self) -> None:
        self.assertEqual(
            build_parent_remediation_digest_qr("S1", "C1", "CL1", "CH1", 120.0)["error"],
            "CLEARANCE_RATE_OUT_OF_BOUNDS",
        )
        self.assertEqual(
            build_parent_remediation_digest_qr("", "C1", "CL1", "CH1", 80.0)["error"],
            "STUDENT_CENTER_CLOSURE_AND_CHAPTER_REQUIRED",
        )


if __name__ == "__main__":
    unittest.main()
