import unittest

from src.aasha.orchestrator.g118_teacher_intervention_dispatch import (
    build_teacher_intervention_dispatch,
    verify_teacher_intervention_dispatch,
)


class TestG118TeacherInterventionDispatch(unittest.TestCase):
    def test_dispatches_remediation_on_watch_tier_and_verifies(self) -> None:
        d = build_teacher_intervention_dispatch(
            district_id="UP-GBN-01",
            target_node_id="G6_CH07_N4_LIKE_UNLIKE_ADD",
            district_avg_score_pct=72.5,
            fluency_tier="DISTRICT_FLUENCY_WATCH",
        )
        self.assertTrue(d["ok"])
        self.assertEqual(d["action_mode"], "ACTION_REQUIRED_REMEDIATION_WORKSHEET")
        self.assertTrue(d["offline_only"])
        self.assertTrue(d["zero_external_urls"])
        self.assertTrue(verify_teacher_intervention_dispatch(d))

        tampered = dict(d, district_avg_score_pct=95.0)
        self.assertFalse(verify_teacher_intervention_dispatch(tampered))

    def test_rejects_invalid_tier_or_bounds(self) -> None:
        self.assertEqual(
            build_teacher_intervention_dispatch("UP-01", "N4", 75.0, "BAD_TIER")["error"],
            "INVALID_INTERVENTION_DISPATCH_INPUT",
        )
        self.assertEqual(
            build_teacher_intervention_dispatch("UP-01", "N4", 120.0, "DISTRICT_FLUENCY_GREEN")["error"],
            "SCORE_OUT_OF_BOUNDS",
        )


if __name__ == "__main__":
    unittest.main()
