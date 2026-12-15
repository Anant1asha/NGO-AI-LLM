import json
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.v6_cloud_factory_init import (
    ensure_starter_policy_xlsx,
    init_cloud_factory,
    safe_extract_zip,
)


class TestV6CloudFactoryInit(unittest.TestCase):
    def test_zipslip_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            zpath = Path(tmp) / "evil.zip"
            dest = Path(tmp) / "dest"
            dest.mkdir()
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("../escape.txt", "bad")
            with self.assertRaises(ValueError):
                safe_extract_zip(zpath, dest)

    def test_cloud_factory_init_and_5stage_compiler_with_policy_xlsx(self):
        repo_root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            input_dir = tmp_path / "kaggle_input"
            input_dir.mkdir()
            base_dir = tmp_path / "aasha_v6"
            hitl_dir = tmp_path / "HITL_REVIEW_QUEUE"

            # Create a real git bundle of current repo HEAD on aios/v2-bootstrap
            bundle_path = input_dir / "aasha_aios_v2_bootstrap_v6_lean.bundle"
            subprocess.run(
                ["git", "bundle", "create", str(bundle_path), "aios/v2-bootstrap"],
                cwd=repo_root,
                check=True,
                capture_output=True,
            )
            (input_dir / "sample_ch1.pdf").write_bytes(b"%PDF-1.4\n%Sample\n")

            resolved = init_cloud_factory(
                base_dir=base_dir,
                search_roots=[input_dir],
                hitl_queue=hitl_dir,
                install_deps=False,
            )
            self.assertTrue((base_dir / "resolved_paths.json").exists())
            self.assertTrue(Path(resolved["policy_xlsx"]).exists())
            self.assertEqual(len(resolved["pdfs"]), 1)

            # Run 5-stage compiler CLI consuming the generated policy_master.xlsx
            out_dir = tmp_path / "kpacks"
            proc = subprocess.run(
                [
                    "node",
                    str(repo_root / "scripts" / "aasha_lean_5stage_compiler.mjs"),
                    "--chapter-id", "NCERT-G08-MATH-CH01-RATIONAL-NUMBERS",
                    "--title", "Rational Numbers",
                    "--subject", "mathematics",
                    "--grade", "8",
                    "--board", "NCERT",
                    "--text", "Rational numbers are closed under addition, subtraction, and multiplication. Commutativity holds for addition $a + b = b + a$.",
                    "--policy-xlsx", resolved["policy_xlsx"],
                    "--out-dir", str(out_dir),
                    "--hitl-dir", str(hitl_dir),
                ],
                cwd=repo_root,
                check=True,
                capture_output=True,
                text=True,
            )
            compiled = json.loads(proc.stdout)
            self.assertTrue(compiled["ok"])
            self.assertEqual(compiled["release_status"], "PENDING_REVIEW")
            kpack_data = json.loads(Path(compiled["staged_kpack_path"]).read_text(encoding="utf-8"))
            self.assertEqual(kpack_data["policy"]["Admin_Helpline_SMS"], "+919999999999")
            self.assertIn("Rational numbers", kpack_data["policy"]["Allowed_Subtopics"])


if __name__ == "__main__":
    unittest.main()
