import unittest

from src.aasha.orchestrator.g115_voice_fluency_e2e_audit import (
    run_voice_fluency_e2e_audit,
    verify_voice_fluency_e2e_audit,
)


class TestG115VoiceFluencyE2EAudit(unittest.TestCase):
    def test_e2e_chain_g111_to_g114_seals_and_verifies(self) -> None:
        audit = run_voice_fluency_e2e_audit(
            center_id="CTR-03",
            student_id="STU-G115-01",
            target_node_id="G6_CH07_N4_LIKE_UNLIKE_ADD",
            spoken_phonemes=["bhinn", "ansh", "har"],
        )
        self.assertTrue(audit["ok"])
        self.assertEqual(audit["stages_verified"], ["G111", "G112", "G113", "G114"])
        self.assertEqual(audit["avg_score_pct"], 100.0)
        self.assertTrue(audit["offline_only"])
        self.assertTrue(audit["zero_external_urls"])
        self.assertTrue(verify_voice_fluency_e2e_audit(audit))

        tampered = dict(audit, avg_score_pct=42.0)
        self.assertFalse(verify_voice_fluency_e2e_audit(tampered))

    def test_rejects_missing_identifiers(self) -> None:
        res = run_voice_fluency_e2e_audit(center_id="", student_id="STU-1")
        self.assertFalse(res["ok"])
        self.assertEqual(res["error"], "CENTER_STUDENT_AND_NODE_REQUIRED")


if __name__ == "__main__":
    unittest.main()
