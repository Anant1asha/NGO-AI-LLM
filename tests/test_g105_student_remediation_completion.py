import unittest

from src.aasha.orchestrator.g105_student_remediation_completion import (
    record_student_remediation_completion,
    verify_remediation_completion,
)


class TestG105StudentRemediationCompletion(unittest.TestCase):
    def test_cleared_mastery_and_tamper_check(self) -> None:
        r = record_student_remediation_completion(
            student_id="STU-G105-01",
            export_id="REM-CTR-03-NCERT-G06-MATH-CH07",
            node_id="G6_CH07_N4_LIKE_UNLIKE_ADD",
            post_score_pct=88.0,
            attempts=1,
        )
        self.assertTrue(r["ok"])
        self.assertTrue(r["mastery_cleared"])
        self.assertEqual(r["xp_earned"], 35)
        self.assertTrue(r["offline_only"])
        self.assertTrue(r["zero_external_urls"])
        self.assertTrue(verify_remediation_completion(r))

        tampered = dict(r, xp_earned=999)
        self.assertFalse(verify_remediation_completion(tampered))

    def test_rejects_out_of_bounds_score_or_missing_ids(self) -> None:
        self.assertEqual(
            record_student_remediation_completion("S1", "E1", "N1", 105.0)["error"],
            "INVALID_SCORE_OR_ATTEMPTS",
        )
        self.assertEqual(
            record_student_remediation_completion("", "E1", "N1", 80.0)["error"],
            "STUDENT_EXPORT_AND_NODE_REQUIRED",
        )


if __name__ == "__main__":
    unittest.main()
