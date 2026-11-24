import unittest

from src.aasha.orchestrator.g104_remediation_lesson_export import (
    export_remediation_lesson_pack_from_dispatch,
    verify_remediation_lesson_pack,
)


class TestG104RemediationLessonExport(unittest.TestCase):
    def test_export_and_verify_bilingual_lesson_pack(self) -> None:
        pack = export_remediation_lesson_pack_from_dispatch(
            dispatch_id="DISP-GBN-CTR03-2026-W47",
            center_id="CTR-03",
            chapter_id="NCERT-G06-MATH-CH07",
            hotspot_nodes=["G6_CH07_N4_LIKE_UNLIKE_ADD", "G6_CH07_N5_EQUIV_FRAC"],
        )
        self.assertTrue(pack["ok"])
        self.assertEqual(len(pack["exercises"]), 2)
        self.assertTrue(pack["offline_only"])
        self.assertTrue(pack["zero_external_urls"])
        self.assertTrue(verify_remediation_lesson_pack(pack))

        tampered = dict(pack, bilingual_mode="EN_ONLY")
        self.assertFalse(verify_remediation_lesson_pack(tampered))

    def test_rejects_empty_hotspots_or_missing_ids(self) -> None:
        self.assertEqual(
            export_remediation_lesson_pack_from_dispatch("D1", "C1", "CH1", [])["error"],
            "HOTSPOT_NODES_REQUIRED",
        )
        self.assertEqual(
            export_remediation_lesson_pack_from_dispatch("", "C1", "CH1", ["N1"])["error"],
            "DISPATCH_CENTER_AND_CHAPTER_REQUIRED",
        )


if __name__ == "__main__":
    unittest.main()
