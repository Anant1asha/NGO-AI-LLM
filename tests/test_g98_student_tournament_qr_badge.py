import unittest

from src.aasha.orchestrator.g98_student_tournament_qr_badge import (
    sync_offline_tournament_qr_and_mint_badge,
    verify_minted_badge_receipt,
)


class TestG98StudentTournamentQrBadge(unittest.TestCase):
    def test_mint_and_verify_gold_badge(self) -> None:
        r = sync_offline_tournament_qr_and_mint_badge(
            student_id="STU-G98-01",
            tournament_id="TOURN-CTR01-CH08-4",
            chapter_id="NCERT-G08-SCI-CH08",
            rank_position=1,
            score_pct=96.5,
        )
        self.assertTrue(r["ok"])
        self.assertEqual(r["badge_tier"], "GOLD_SEVA_CHAMPION")
        self.assertEqual(r["xp_awarded"], 60)
        self.assertTrue(r["offline_only"])
        self.assertTrue(r["zero_external_urls"])
        self.assertTrue(verify_minted_badge_receipt(r))

        tampered = dict(r, xp_awarded=999)
        self.assertFalse(verify_minted_badge_receipt(tampered))

    def test_rejects_invalid_rank_or_score(self) -> None:
        self.assertEqual(
            sync_offline_tournament_qr_and_mint_badge("S1", "T1", "C1", 0, 90)["error"],
            "RANK_MUST_BE_POSITIVE",
        )
        self.assertEqual(
            sync_offline_tournament_qr_and_mint_badge("S1", "T1", "C1", 1, 105)["error"],
            "SCORE_OUT_OF_BOUNDS",
        )


if __name__ == "__main__":
    unittest.main()
