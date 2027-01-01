import ast
import json
import unittest
from pathlib import Path

NB_PATH = Path(__file__).resolve().parents[1] / "automation" / "colab" / "colab_v6_unified_automation.ipynb"


class TestColabV6UnifiedNotebook(unittest.TestCase):
    def test_notebook_structure_syntax_and_security_invariants(self):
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
                ast.parse(src, filename=f"colab_cell_{idx}.py")
                all_code.append(src)

        joined = "\n".join(all_code)
        self.assertIn("v6_cloud_factory_init.py", joined)
        self.assertIn("aasha_lean_5stage_compiler.mjs", joined)
        self.assertIn("book_to_html_compiler.py", joined)
        self.assertIn("verify-gate.mjs", joined)
        self.assertIn("ALLOW_CLOUD_API_FALLBACK", joined)
        self.assertIn("PENDING_REVIEW", joined)
        self.assertIn(".delta.jsonl", joined)
        self.assertNotIn("ghp_", joined)
        self.assertNotIn("aasha_local.db", joined)
        self.assertNotIn("aasha_operational.db", joined)


if __name__ == "__main__":
    unittest.main()
