import tempfile
import unittest
from pathlib import Path

from src.aasha.orchestrator.g108_pipeline_remediation_compiler import (
    MAX_CHILD_HTML_BYTES,
    compile_remediation_html5_module,
)


class TestG108PipelineRemediationCompiler(unittest.TestCase):
    def test_compiles_offline_html5_under_20mib_with_zero_urls(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            res = compile_remediation_html5_module(
                export_id="REM-CTR-03-CH07",
                center_id="CTR-03",
                chapter_id="NCERT-G06-MATH-CH07",
                hotspot_nodes=["G6_CH07_N4_LIKE_UNLIKE_ADD", "G6_CH07_N5_EQUIV_FRAC"],
                output_dir=td,
            )
            self.assertTrue(res["ok"])
            self.assertTrue(res["under_20mib"])
            self.assertTrue(res["zero_external_urls"])
            self.assertLessEqual(res["html_bytes"], MAX_CHILD_HTML_BYTES)
            self.assertTrue(Path(res["html_path"]).is_file())
            self.assertEqual(len(res["compiled_sha256"]), 64)

    def test_rejects_empty_hotspots(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            res = compile_remediation_html5_module("E1", "C1", "CH01", [], td)
            self.assertFalse(res["ok"])
            self.assertEqual(res["error"], "HOTSPOT_NODES_REQUIRED")


if __name__ == "__main__":
    unittest.main()
