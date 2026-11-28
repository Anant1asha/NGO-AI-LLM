import unittest

from src.aasha.orchestrator.g133_parent_attendance_digest import (
    build_parent_attendance_streak_digest,
    verify_parent_attendance_digest,
)


class TestG133ParentAttendanceDigest(unittest.TestCase):
    def test_builds_and_verifies_bilingual_digest(self) -> None:
        d = build_parent_attendance_streak_digest("STU-G133-01", "CTR-03", 7, 105)
        self.assertTrue(d["ok"])
        self.assertIn("शाबाश", d["message_hi"])
        self.assertTrue(verify_parent_attendance_digest(d))

        tampered = dict(d, seva_xp_awarded=500)
        self.assertFalse(verify_parent_attendance_digest(tampered))

    def test_rejects_invalid_inputs(self) -> None:
        self.assertEqual(
            build_parent_attendance_streak_digest("", "CTR-03", 7, 105)["error"],
            "INVALID_PARENT_ATTENDANCE_DIGEST_INPUT",
        )
        self.assertEqual(
            build_parent_attendance_streak_digest("STU-1", "CTR-03", 0, 105)["error"],
            "INVALID_PARENT_ATTENDANCE_DIGEST_INPUT",
        )


if __name__ == "__main__":
    unittest.main()
