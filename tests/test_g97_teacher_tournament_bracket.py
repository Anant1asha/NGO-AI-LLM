import unittest

from src.aasha.orchestrator.g97_teacher_tournament_bracket import (
    build_offline_tournament_bracket,
    record_tournament_match_result,
)


class TestG97TeacherTournamentBracket(unittest.TestCase):
    def test_bracket_creation_advance_and_awards(self) -> None:
        b = build_offline_tournament_bracket(
            center_id="CTR-GN-01",
            chapter_id="NCERT-G08-SCI-CH08",
            participants=["STU-01", "STU-02", "STU-03", "STU-01"],
        )
        self.assertTrue(b["ok"])
        self.assertEqual(len(b["participants"]), 3)
        self.assertEqual(len(b["matches"]), 2)
        self.assertEqual(b["matches"][1]["player_b"], "BYE")
        self.assertTrue(b["offline_only"])
        self.assertTrue(b["zero_external_urls"])

        updated = record_tournament_match_result(b, "M1", "STU-02", 93.5)
        self.assertTrue(updated["ok"])
        self.assertEqual(updated["champion_id"], "STU-02")
        self.assertEqual(updated["awards"]["STU-02"], "GOLD_SEVA_CHAMPION")
        self.assertEqual(updated["awards"]["STU-01"], "SILVER_ARENA_FINALIST")
        self.assertEqual(len(updated["tournament_sha256"]), 64)

    def test_rejects_fewer_than_two_unique_participants_and_bad_winner(self) -> None:
        self.assertEqual(
            build_offline_tournament_bracket("CTR-01", "CH01", ["STU-01", "STU-01"])["error"],
            "MIN_TWO_UNIQUE_PARTICIPANTS_REQUIRED",
        )
        b = build_offline_tournament_bracket("CTR-01", "CH01", ["STU-01", "STU-02"])
        self.assertEqual(
            record_tournament_match_result(b, "M1", "STU-99", 90)["error"],
            "INVALID_MATCH_OR_WINNER",
        )


if __name__ == "__main__":
    unittest.main()
