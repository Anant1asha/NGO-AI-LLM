import unittest

from src.aasha.orchestrator.g125_peer_voice_e2e_audit import (
    run_peer_voice_e2e_audit,
    verify_peer_voice_e2e_audit,
)


class TestG125PeerVoiceE2EAudit(unittest.TestCase):
    def test_chains_g121_to_g124_and_verifies_seal(self) -> None:
        audit = run_peer_voice_e2e_audit(
            center_id="CTR-03",
            week_id="2026-W48",
            challenger_id="STU-G121-A",
            defender_id="STU-G121-B",
            quiz_id="VQZ-CH07-N4",
            challenger_score_pct=94.0,
            defender_score_pct=82.0,
        )
        self.assertTrue(audit["ok"])
        self.assertEqual(audit["stages_verified"], ["G121", "G122", "G123", "G124"])
        self.assertEqual(audit["top_student_id"], "STU-G121-A")
        self.assertTrue(audit["family_verified"])
        self.assertTrue(verify_peer_voice_e2e_audit(audit))

        tampered = dict(audit, top_elo=1999)
        self.assertFalse(verify_peer_voice_e2e_audit(tampered))

    def test_rejects_missing_center_or_same_student(self) -> None:
        self.assertEqual(
            run_peer_voice_e2e_audit("", "2026-W48", "S1", "S2", "Q1")["error"],
            "CENTER_AND_WEEK_REQUIRED",
        )
        self.assertEqual(
            run_peer_voice_e2e_audit("CTR-03", "2026-W48", "S1", "S1", "Q1")["error"],
            "DISTINCT_CHALLENGER_DEFENDER_AND_QUIZ_REQUIRED",
        )


if __name__ == "__main__":
    unittest.main()
