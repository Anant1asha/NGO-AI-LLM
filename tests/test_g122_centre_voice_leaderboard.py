import unittest

from src.aasha.orchestrator.g122_centre_voice_leaderboard import (
    build_centre_voice_elo_leaderboard,
    verify_centre_voice_leaderboard,
)


class TestG122CentreVoiceLeaderboard(unittest.TestCase):
    def test_ranks_and_verifies_bilingual_leaderboard(self) -> None:
        lb = build_centre_voice_elo_leaderboard(
            center_id="CTR-03",
            week_id="2026-W48",
            player_elos=[
                {"student_id": "STU-B", "elo": 1184},
                {"student_id": "STU-A", "elo": 1232},
                {"student_id": "STU-C", "elo": 1210},
            ],
        )
        self.assertTrue(lb["ok"])
        self.assertEqual(lb["top_student_id"], "STU-A")
        self.assertEqual(lb["top_elo"], 1232)
        self.assertIn("लीडरबोर्ड", lb["celebration_hi"])
        self.assertTrue(verify_centre_voice_leaderboard(lb))

        tampered = dict(lb, top_elo=1999)
        self.assertFalse(verify_centre_voice_leaderboard(tampered))

    def test_rejects_missing_center_or_bad_elo(self) -> None:
        self.assertEqual(
            build_centre_voice_elo_leaderboard("", "2026-W48", [{"student_id": "S1", "elo": 1200}])["error"],
            "CENTER_AND_WEEK_REQUIRED",
        )
        self.assertEqual(
            build_centre_voice_elo_leaderboard("CTR-03", "2026-W48", [{"student_id": "S1", "elo": 9999}])["error"],
            "INVALID_PLAYER_ELO_ROW",
        )


if __name__ == "__main__":
    unittest.main()
