import unittest

from src.aasha.orchestrator.g123_parent_voice_qr_badge import (
    issue_parent_voice_qr_badge,
    verify_parent_voice_qr_badge,
)


class TestG123ParentVoiceQrBadge(unittest.TestCase):
    def test_issues_and_verifies_qr_celebration_badge(self) -> None:
        b = issue_parent_voice_qr_badge(
            student_id="STU-G121-A",
            center_id="CTR-03",
            week_id="2026-W48",
            elo_score=1232,
            rank=1,
        )
        self.assertTrue(b["ok"])
        self.assertTrue(b["qr_payload"].startswith("AASHA-VQR|"))
        self.assertIn("बधाई हो", b["message_hi"])
        self.assertTrue(verify_parent_voice_qr_badge(b))

        tampered = dict(b, elo_score=1500)
        self.assertFalse(verify_parent_voice_qr_badge(tampered))

    def test_rejects_invalid_elo_or_missing_ids(self) -> None:
        self.assertEqual(
            issue_parent_voice_qr_badge("", "CTR-03", "2026-W48", 1200)["error"],
            "INVALID_VOICE_QR_BADGE_INPUT",
        )
        self.assertEqual(
            issue_parent_voice_qr_badge("STU-1", "CTR-03", "2026-W48", 9999)["error"],
            "INVALID_VOICE_QR_BADGE_INPUT",
        )


if __name__ == "__main__":
    unittest.main()
