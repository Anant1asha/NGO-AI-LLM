import unittest

from src.aasha.orchestrator.g114_parent_voice_progress_card import (
    build_parent_voice_progress_audio_card,
    verify_parent_voice_progress_card,
)


class TestG114ParentVoiceProgressCard(unittest.TestCase):
    def test_build_and_verify_bilingual_voice_card(self) -> None:
        c = build_parent_voice_progress_audio_card(
            student_id="STU-G114-01",
            center_id="CTR-03",
            quiz_id="VQZ-CH07-N4",
            avg_score_pct=91.5,
        )
        self.assertTrue(c["ok"])
        self.assertIn("उच्चारण अभ्यास", c["audio_script_hi"])
        self.assertTrue(c["offline_only"])
        self.assertTrue(c["zero_external_urls"])
        self.assertTrue(verify_parent_voice_progress_card(c))

        tampered = dict(c, avg_score_pct=100.0)
        self.assertFalse(verify_parent_voice_progress_card(tampered))

    def test_rejects_out_of_bounds_or_missing_ids(self) -> None:
        self.assertEqual(
            build_parent_voice_progress_audio_card("S1", "C1", "Q1", 110.0)["error"],
            "SCORE_OUT_OF_BOUNDS",
        )
        self.assertEqual(
            build_parent_voice_progress_audio_card("", "C1", "Q1", 90.0)["error"],
            "STUDENT_CENTER_AND_QUIZ_REQUIRED",
        )


if __name__ == "__main__":
    unittest.main()
