import unittest

from src.aasha.orchestrator.g106_cohort_remediation_closure import (
    evaluate_cohort_remediation_closure,
    verify_cohort_remediation_closure,
)


class TestG106CohortRemediationClosure(unittest.TestCase):
    def test_cohort_closed_mastered_and_followup(self) -> None:
        closed = evaluate_cohort_remediation_closure(
            export_id="REM-CTR-03-CH07",
            center_id="CTR-03",
            completions=[
                {"student_id": "S1", "mastery_cleared": True},
                {"student_id": "S2", "mastery_cleared": True},
                {"student_id": "S3", "mastery_cleared": True},
                {"student_id": "S4", "mastery_cleared": False},
            ],
            min_clearance_pct=75.0,
        )
        self.assertTrue(closed["ok"])
        self.assertEqual(closed["clearance_rate_pct"], 75.0)
        self.assertEqual(closed["closure_status"], "COHORT_CLOSED_MASTERED")
        self.assertTrue(closed["offline_only"])
        self.assertTrue(closed["zero_external_urls"])
        self.assertTrue(verify_cohort_remediation_closure(closed))

        followup = evaluate_cohort_remediation_closure(
            export_id="REM-CTR-03-CH07",
            center_id="CTR-03",
            completions=[{"student_id": "S1", "mastery_cleared": False}],
        )
        self.assertEqual(followup["closure_status"], "FOLLOWUP_REQUIRED")

    def test_rejects_missing_or_tamper(self) -> None:
        self.assertEqual(
            evaluate_cohort_remediation_closure("", "CTR-03", [{"mastery_cleared": True}])["error"],
            "EXPORT_AND_CENTER_REQUIRED",
        )
        r = evaluate_cohort_remediation_closure("E1", "C1", [{"mastery_cleared": True}])
        tampered = dict(r, cleared_count=99)
        self.assertFalse(verify_cohort_remediation_closure(tampered))


if __name__ == "__main__":
    unittest.main()
