import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from aasha.orchestrator.book_to_html_compiler import compile_book_to_html_modules
from aasha.orchestrator.g77_pdf_job_worker_runner import execute_pdf_job_through_7agent_pipeline


class TestBookToHtmlCompiler(unittest.TestCase):
    def test_compile_raw_textbook_chapter_to_preembedded_html(self) -> None:
        book_text = (
            "Chapter 1: Water and Evaporation\n"
            "Water evaporates faster when surface area increases and temperature rises. "
            "If 120 ml of water evaporates at 20 ml per hour, it takes 6 hours.\n"
            "Condensation turns water vapor back into liquid droplets on a cool surface.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            res = compile_book_to_html_modules(
                book_text=book_text,
                title="Water and Evaporation",
                subject="science",
                grade=4,
                board="NCERT",
                output_dir=Path(tmp) / "out_txt",
                repo_root=REPO_ROOT,
            )
            self.assertTrue(res["ok"], f"Expected ok=True, got {res}")
            self.assertTrue(res["under_20mib"])
            self.assertTrue(res["zero_external_urls"])
            self.assertTrue(res["qa_passed"])
            self.assertGreaterEqual(len(res["modules"]), 2)

            arena_html = Path(res["arena_html"]).read_text(encoding="utf-8")
            self.assertLessEqual(len(arena_html.encode("utf-8")), 20_971_520)
            self.assertIn("aasha-word-panel", arena_html)
            self.assertIn("aasha-chapter-sim-canvas", arena_html)
            self.assertIn("AASHA_TLN", arena_html)
            self.assertNotIn("Maths · Class 8 · Ch 11", arena_html)

    def test_compile_pdf_via_g77_pipeline_without_optional_pdf_generators(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            pdf_path = tmp_path / "Class4_Fractions_And_Water.pdf"
            # The compiler falls back to printable PDF text without optional parsers.
            pdf_path.write_bytes(
                b"%PDF-1.1\n"
                b"% Chapter 1: Fractions in the Kitchen\n"
                b"% A fraction represents equal parts of a whole roti or pizza.\n"
                b"% If a roti is cut into 4 equal pieces and you eat 1 piece, you ate 1/4.\n"
                b"% Chapter 2: Water Conservation\n"
                b"% Rainwater harvesting collects 150 liters of clean water per roof.\n"
                b"%%EOF\n"
            )

            res = execute_pdf_job_through_7agent_pipeline(
                repo_root=REPO_ROOT,
                job_id="JOB_TEST_PDF_BOOK",
                pdf_path=pdf_path,
                subject="math",
                grade=4,
                output_dir=tmp_path / "out_pdf",
            )
            self.assertTrue(res["ok"], f"Expected ok=True, got {res}")
            self.assertEqual(res["status"], "COMPILED_READY")
            self.assertTrue(res["within_20mib_child_cap"])
            self.assertTrue(res["qa_passed"])
            self.assertTrue(Path(res["arena_html_path"]).exists())
            self.assertTrue(Path(res["learn_html_path"]).exists())


if __name__ == "__main__":
    unittest.main()
