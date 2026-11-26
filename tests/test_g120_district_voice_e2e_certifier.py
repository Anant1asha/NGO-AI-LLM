import unittest

from src.aasha.orchestrator.g120_district_voice_e2e_certifier import (
    run_district_voice_e2e_certification,
    verify_district_voice_e2e_certification,
)


class TestG120DistrictVoiceE2ECertifier(unittest.TestCase):
    def test_chains_g116_to_g119_and_verifies_seal(self) -> None:
        cert = run_district_voice_e2e_certification(
            district_id="UP-GBN-01",
            target_node_id="G6_CH07_N4_LIKE_UNLIKE_ADD",
            centre_rollups=[
                {"center_id": "CTR-03", "learner_count": 40, "avg_score_pct": 70.0},
                {"center_id": "CTR-04", "learner_count": 60, "avg_score_pct": 75.0},
            ],
            post_avg_score_pct=87.0,
        )
        self.assertTrue(cert["ok"])
        self.assertEqual(cert["stages_verified"], ["G116", "G117", "G118", "G119"])
        self.assertEqual(cert["closure_status"], "CLOSURE_VERIFIED_RECOVERY")
        self.assertEqual(cert["delta_pct"], 14.0)
        self.assertTrue(verify_district_voice_e2e_certification(cert))

        tampered = dict(cert, delta_pct=99.0)
        self.assertFalse(verify_district_voice_e2e_certification(tampered))

    def test_rejects_missing_inputs(self) -> None:
        res = run_district_voice_e2e_certification("", "N4", [], 85.0)
        self.assertFalse(res["ok"])
        self.assertEqual(res["error"], "DISTRICT_NODE_AND_ROLLUPS_REQUIRED")


if __name__ == "__main__":
    unittest.main()
