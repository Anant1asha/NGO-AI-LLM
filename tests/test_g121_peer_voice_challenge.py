import unittest

from src.aasha.orchestrator.g121_peer_voice_challenge import (
    resolve_peer_voice_challenge,
    verify_peer_voice_challenge,
)


class TestG121PeerVoiceChallenge(unittest.TestCase):
    def test_resolves_elo_and_verifies_seal(self) -> None:
        b = resolve_peer_voice_challenge(
            challenger_id="STU-G121-A",
            defender_id="STU-G121-B",
            quiz_id="VQZ-CH07-N4",
            challenger_score_pct=92.0,
            defender_score_pct=81.0,
        )
        self.assertTrue(b["ok"])
        self.assertEqual(b["winner_id"], "STU-G121-A")
        self.assertEqual(b["elo_delta"], 16)
        self.assertEqual(b["challenger_elo_after"], 1216)
        self.assertTrue(verify_peer_voice_challenge(b))

        tampered = dict(b, challenger_elo_after=1500)
        self.assertFalse(verify_peer_voice_challenge(tampered))

    def test_rejects_same_student_or_bad_scores(self) -> None:
        self.assertEqual(
            resolve_peer_voice_challenge("STU-1", "STU-1", "Q1", 90, 80)["error"],
            "DISTINCT_CHALLENGER_DEFENDER_AND_QUIZ_REQUIRED",
        )
        self.assertEqual(
            resolve_peer_voice_challenge("STU-1", "STU-2", "Q1", 105, 80)["error"],
            "SCORE_OUT_OF_BOUNDS",
        )


if __name__ == "__main__":
    unittest.main()
