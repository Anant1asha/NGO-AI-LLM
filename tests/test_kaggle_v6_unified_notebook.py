import ast
import json
import unittest
from pathlib import Path

KAGGLE_DIR = Path(__file__).resolve().parents[1] / "automation" / "kaggle"
NB_PATH = KAGGLE_DIR / "kaggle_v6_unified_automation.ipynb"
META_PATH = KAGGLE_DIR / "kernel-metadata.json"


class TestKaggleV6UnifiedNotebook(unittest.TestCase):
    def test_kaggle_metadata_and_notebook_invariants(self):
        self.assertTrue(META_PATH.exists(), f"Missing metadata: {META_PATH}")
        meta = json.loads(META_PATH.read_text(encoding="utf-8"))
        self.assertEqual(meta.get("id"), "pavanshrivastav/aasha-aios-v6-unified-gpu-factory")
        self.assertEqual(meta.get("code_file"), "kaggle_v6_unified_automation.ipynb")
        self.assertTrue(meta.get("enable_gpu"))
        self.assertTrue(meta.get("enable_internet"))
        self.assertIn("pavanshrivastav/safe-learning", meta.get("dataset_sources", []))

        self.assertTrue(NB_PATH.exists(), f"Missing notebook: {NB_PATH}")
        nb = json.loads(NB_PATH.read_text(encoding="utf-8"))
        self.assertEqual(nb.get("nbformat"), 4)
        self.assertEqual(nb.get("metadata", {}).get("accelerator"), "GPU")
        cells = nb.get("cells", [])
        self.assertGreaterEqual(len(cells), 5)

        all_code = []
        for idx, cell in enumerate(cells):
            if cell.get("cell_type") == "code":
                src = "".join(cell.get("source", []))
                ast.parse(src, filename=f"kaggle_cell_{idx}.py")
                all_code.append(src)

        joined = "\n".join(all_code)
        self.assertIn("kaggle_secrets", joined)
        self.assertIn("v6_cloud_factory_init.py", joined)
        self.assertIn("fetch_board_pdfs", joined)
        self.assertIn("aasha_lean_5stage_compiler.mjs", joined)
        self.assertIn("book_to_html_compiler.py", joined)
        self.assertIn("verify-gate.mjs", joined)
        self.assertIn("ALLOW_CLOUD_API_FALLBACK", joined)
        self.assertIn("PENDING_REVIEW", joined)
        self.assertIn(".delta.jsonl", joined)
        self.assertNotIn("ghp_", joined)
        self.assertNotIn("aasha_local.db", joined)
        self.assertNotIn("aasha_operational.db", joined)
        self.assertGreaterEqual(joined.count("seen_keys = set()"), 2, "Cell 4 and Cell 4b must deduplicate delta JSONL by idempotency_key")
        self.assertNotIn("existing + '\\n'.join(wave1_deltas)", joined, "Cell 4b must not blindly append duplicate deltas")


if __name__ == "__main__":
    unittest.main()
