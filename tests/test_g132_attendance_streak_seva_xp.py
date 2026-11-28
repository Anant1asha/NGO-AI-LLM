import unittest

from src.aasha.orchestrator.g132_attendance_streak_seva_xp import (
    award_attendance_streak_seva_xp,
    verify_attendance_streak_seva_xp,
)


class TestG132AttendanceStreakSevaXp(unittest.TestCase):
    def test_awards_gold_streak_and_verifies_seal(self) -> None:
        a = award_attendance_streak_seva_xp("CTR-03", "STU-G132-01", 7)
        self.assertTrue(a["ok"])
        self.assertEqual(a["seva_xp_awarded"], 105)
        self.assertEqual(a["streak_tier"], "ATTENDANCE_STREAK_GOLD")
        self.assertTrue(verify_attendance_streak_seva_xp(a))

        tampered = dict(a, seva_xp_awarded=999)
        self.assertFalse(verify_attendance_streak_seva_xp(tampered))

    def test_rejects_bad_streak_or_missing_ids(self) -> None:
        self.assertEqual(
            award_attendance_streak_seva_xp("", "STU-1", 5)["error"],
            "INVALID_ATTENDANCE_STREAK_INPUT",
        )
        self.assertEqual(
            award_attendance_streak_seva_xp("CTR-03", "STU-1", 0)["error"],
            "INVALID_ATTENDANCE_STREAK_INPUT",
        )


if __name__ == "__main__":
    unittest.main()
