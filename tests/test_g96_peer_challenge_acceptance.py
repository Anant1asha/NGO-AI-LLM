import unittest

from src.aasha.orchestrator.g96_peer_challenge_acceptance import accept_and_merge_peer_challenge


class TestG96PeerChallengeAcceptance(unittest.TestCase):
    def test_responder_win_and_sha256(self) -> None:
        res = accept_and_merge_peer_challenge(
            invite_code="ARENA-SCI_CH08-60FPS",
            challenger_id="STU-01",
            challenger_score_pct=82.0,
            responder_id="STU-02",
            responder_score_pct=94.0,
            chapter_id="NCERT-G08-SCI-CH08",
        )
        self.assertTrue(res["ok"])
        self.assertEqual(res["winner_id"], "STU-02")
        self.assertEqual(res["outcome"], "RESPONDER_WIN")
        self.assertEqual(res["xp_responder"], 40)
        self.assertTrue(res["offline_only"])
        self.assertTrue(res["zero_external_urls"])
        self.assertEqual(len(res["acceptance_sha256"]), 64)

    def test_rejects_self_challenge_or_missing_fields(self) -> None:
        self.assertFalse(
            accept_and_merge_peer_challenge(
                invite_code="ARENA-01",
                challenger_id="STU-01",
                challenger_score_pct=85,
                responder_id="STU-01",
                responder_score_pct=90,
                chapter_id="CH01",
            )["ok"]
        )
        self.assertFalse(
            accept_and_merge_peer_challenge(
                invite_code="",
                challenger_id="STU-01",
                challenger_score_pct=85,
                responder_id="STU-02",
                responder_score_pct=90,
                chapter_id="CH01",
            )["ok"]
        )


if __name__ == "__main__":
    unittest.main()
