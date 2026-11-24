import tempfile
import unittest

from src.aasha.orchestrator.g108_pipeline_remediation_compiler import compile_remediation_html5_module
from src.aasha.orchestrator.g109_pwa_remediation_precache import (
    build_pwa_remediation_precache_manifest,
    verify_pwa_remediation_precache_manifest,
)


class TestG109PwaRemediationPrecache(unittest.TestCase):
    def test_precache_manifest_from_compiled_g108_pack(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pack = compile_remediation_html5_module(
                export_id="REM-CTR-03-CH07",
                center_id="CTR-03",
                chapter_id="NCERT-G06-MATH-CH07",
                hotspot_nodes=["G6_CH07_N4_LIKE_UNLIKE_ADD"],
                output_dir=td,
            )
            m = build_pwa_remediation_precache_manifest("CTR-03", "STU-G109-01", [pack])
            self.assertTrue(m["ok"])
            self.assertEqual(m["pack_count"], 1)
            self.assertTrue(m["offline_only"])
            self.assertTrue(m["zero_external_urls"])
            self.assertTrue(verify_pwa_remediation_precache_manifest(m))

            tampered = dict(m, total_bytes=999999)
            self.assertFalse(verify_pwa_remediation_precache_manifest(tampered))

    def test_rejects_empty_packs_or_bad_invariant(self) -> None:
        self.assertEqual(
            build_pwa_remediation_precache_manifest("CTR-03", "STU-01", [])["error"],
            "NO_COMPILED_PACKS_FOUND",
        )
        self.assertEqual(
            build_pwa_remediation_precache_manifest(
                "CTR-03",
                "STU-01",
                [{"html_filename": "x.html", "html_bytes": 100, "zero_external_urls": False}],
            )["error"],
            "INVALID_COMPILED_PACK_INVARIANT",
        )


if __name__ == "__main__":
    unittest.main()
