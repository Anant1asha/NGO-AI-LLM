import unittest

from src.aasha.orchestrator.g113_teacher_voice_fluency_report import (
    build_teacher_voice_fluency_report,
    verify_teacher_voice_fluency_report,
)


class TestG113TeacherVoiceFluencyReport(unittest.TestCase):
    def test_fluency_mastered_and_practice_tiers(self) -> None:
        rep = build_teacher_voice_fluency_report(
            center_id="CTR-03",
            quiz_id="VQZ-CH07-N4",
            attempts=[
                {"pronunciation_score_pct": 90.0, "mastery_cleared": True},
                {"pronunciation_score_pct": 85.0, "mastery_cleared": True},
            ],
        )
        self.assertTrue(rep["ok"])
        self.assertEqual(rep["avg_pronunciation_score_pct"], 87.5)
        self.assertEqual(rep["fluency_tier"], "FLUENCY_MASTERED")
        self.assertTrue(rep["offline_only"])
        self.assertTrue(rep["zero_external_urls"])
        self.assertTrue(verify_teacher_voice_fluency_report(rep))

        tampered = dict(rep, avg_pronunciation_score_pct=99.9)
        self.assertFalse(verify_teacher_voice_fluency_report(tampered))

    def test_rejects_empty_attempts_or_missing_ids(self) -> None:
        self.assertEqual(
            build_teacher_voice_fluency_report("CTR-03", "Q1", [])["error"],
            "ATTEMPTS_REQUIRED",
        )
        self.assertEqual(
            build_teacher_voice_fluency_report("", "Q1", [{"pronunciation_score_pct": 80}])["error"],
            "CENTER_AND_QUIZ_REQUIRED",
        )


if __name__ == "__main__":
    unittest.main()
