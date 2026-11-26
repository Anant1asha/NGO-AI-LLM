import unittest

from src.aasha.orchestrator.g119_district_intervention_closure import (
    evaluate_district_intervention_closure,
    verify_district_intervention_closure,
)


class TestG119DistrictInterventionClosure(unittest.TestCase):
    def test_verifies_recovery_closure_and_tamper_detection(self) -> None:
        c = evaluate_district_intervention_closure(
            district_id="UP-GBN-01",
            dispatch_id="INTV-UP-GBN-01-G6_CH07_N4_LIKE_UNLIKE_ADD",
            pre_avg_score_pct=72.5,
            post_avg_score_pct=86.5,
        )
        self.assertTrue(c["ok"])
        self.assertEqual(c["delta_pct"], 14.0)
        self.assertEqual(c["closure_status"], "CLOSURE_VERIFIED_RECOVERY")
        self.assertTrue(verify_district_intervention_closure(c))

        tampered = dict(c, post_avg_score_pct=99.0)
        self.assertFalse(verify_district_intervention_closure(tampered))

    def test_rejects_missing_ids_or_out_of_bounds_scores(self) -> None:
        self.assertEqual(
            evaluate_district_intervention_closure("", "INTV-1", 70, 85)["error"],
            "DISTRICT_AND_DISPATCH_REQUIRED",
        )
        self.assertEqual(
            evaluate_district_intervention_closure("UP-01", "INTV-1", 70, 105)["error"],
            "SCORE_OUT_OF_BOUNDS",
        )


if __name__ == "__main__":
    unittest.main()
