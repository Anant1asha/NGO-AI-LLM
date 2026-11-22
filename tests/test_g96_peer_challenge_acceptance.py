import unittest

from src.aasha.orchestrator.g96_peer_challenge_acceptance import (
    accept_and_merge_peer_challenge,
    reconcile_offline_peer_queue,
)


class TestG96PeerChallengeAcceptance(unittest.TestCase):
    def test_responder_win_elo_and_sha256(self) -> None:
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
        self.assertGreater(res["responder_new_elo"], 1200.0)
        self.assertLess(res["challenger_new_elo"], 1200.0)
        self.assertTrue(res["offline_only"])
        self.assertTrue(res["zero_external_urls"])
        self.assertEqual(len(res["acceptance_sha256"]), 64)

    def test_rejects_self_challenge_missing_or_out_of_bounds(self) -> None:
        self.assertEqual(
            accept_and_merge_peer_challenge("ARENA-01", "STU-01", 85, "STU-01", 90, "CH01")["error"],
            "SELF_CHALLENGE_NOT_ALLOWED",
        )
        self.assertEqual(
            accept_and_merge_peer_challenge("", "STU-01", 85, "STU-02", 90, "CH01")["error"],
            "INVITE_CHALLENGER_RESPONDER_AND_CHAPTER_REQUIRED",
        )
        self.assertEqual(
            accept_and_merge_peer_challenge("ARENA-01", "STU-01", 105, "STU-02", 90, "CH01")["error"],
            "SCORE_OUT_OF_BOUNDS",
        )

    def test_reconcile_offline_peer_queue_deduplicates_and_updates_elo(self) -> None:
        batch = reconcile_offline_peer_queue([
            {
                "invite_code": "ARENA-01",
                "challenger_id": "STU-01",
                "challenger_score_pct": 80,
                "responder_id": "STU-02",
                "responder_score_pct": 92,
                "chapter_id": "SCI_CH08",
            },
            {
                "invite_code": "ARENA-01",
                "challenger_id": "STU-01",
                "challenger_score_pct": 80,
                "responder_id": "STU-02",
                "responder_score_pct": 95,
                "chapter_id": "SCI_CH08",
            },
        ])
        self.assertTrue(batch["ok"])
        self.assertEqual(batch["accepted_count"], 1)
        self.assertEqual(batch["rejected_count"], 1)
        self.assertEqual(batch["rejected"][0]["error"], "DUPLICATE_CHALLENGE_ACCEPTANCE")
        self.assertGreater(batch["elo_ratings"]["STU-02"], batch["elo_ratings"]["STU-01"])


if __name__ == "__main__":
    unittest.main()
