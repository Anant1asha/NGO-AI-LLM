import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from aasha.orchestrator.book_structure_extractor import (
    _create_llm_adapter_for_mode,
    extract_book_structure_ir,
    sanitize_bilingual_misconceptions,
)
from aasha.orchestrator.book_to_html_compiler import (
    MAX_CHILD_HTML_BYTES,
    _build_bilingual_qa_from_text,
    _enrich_with_llm_if_online,
    _match_avr_widget,
    compile_book_to_html_modules,
    extract_text_from_input,
)
from aasha.orchestrator.g77_pdf_job_worker_runner import (
    execute_pdf_job_through_7agent_pipeline,
)


class TestBookToHtmlCompiler(unittest.TestCase):
    def test_compile_raw_multi_chapter_to_unified_book_html(self) -> None:
        book_text = (
            "Chapter 1: Water and Evaporation\n"
            "Water evaporates faster when surface area increases and temperature rises. "
            "If 120 ml of water evaporates at 20 ml per hour, it takes 6 hours.\n"
            "Condensation turns water vapor back into liquid droplets on a cool surface.\n\n"
            "Exercise 1:\n"
            "Q1. How many hours does 120 ml of water take to evaporate at 20 ml per hour?\n\n"
            "Chapter 2: Fractions in the Kitchen\n"
            "A fraction represents equal parts of a whole roti or pizza. "
            "If a roti is cut into 4 equal pieces and you eat 1 piece, you ate 1/4.\n\n"
            "Answer Key:\n"
            "1. 6 hours\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            res = compile_book_to_html_modules(
                book_text=book_text,
                title="Water and Fractions",
                subject="science",
                grade=4,
                board="NCERT",
                output_dir=Path(tmp) / "out_txt",
                repo_root=REPO_ROOT,
            )
            self.assertTrue(res["ok"], f"Expected ok=True, got {res}")
            self.assertTrue(res["under_20mib"])
            self.assertTrue(res["zero_external_urls"])
            self.assertTrue(res["verify_gate_passed"])
            self.assertTrue(res["qa_passed"])
            self.assertGreaterEqual(res["chapter_count"], 2)
            self.assertGreaterEqual(len(res["modules"]), 2)

            unified_path = Path(res["arena_html"])
            self.assertTrue(unified_path.exists())

            html_text = unified_path.read_text(encoding="utf-8")
            self.assertLessEqual(len(html_text.encode("utf-8")), MAX_CHILD_HTML_BYTES)
            self.assertIn("aasha-word-panel", html_text)
            self.assertIn("aasha-chapter-sim-canvas", html_text)
            self.assertIn("AASHA_TLN", html_text)
            self.assertNotIn("Maths · Class 8 · Ch 11", html_text)

    def test_fail_closed_on_missing_corrupt_and_unreadable_pdfs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # 1. Missing PDF -> INPUT_MISSING, never COMPILED_READY
            missing_res = execute_pdf_job_through_7agent_pipeline(
                repo_root=REPO_ROOT,
                job_id="JOB_MISSING",
                pdf_path=tmp_path / "does_not_exist.pdf",
                output_dir=tmp_path / "out_missing",
            )
            self.assertFalse(missing_res["ok"])
            self.assertEqual(missing_res["status"], "INPUT_MISSING")
            self.assertNotEqual(missing_res["status"], "COMPILED_READY")

            # 2. Empty 0-byte PDF -> EXTRACTION_FAILED
            empty_pdf = tmp_path / "empty.pdf"
            empty_pdf.write_bytes(b"")
            empty_res = execute_pdf_job_through_7agent_pipeline(
                repo_root=REPO_ROOT,
                job_id="JOB_EMPTY",
                pdf_path=empty_pdf,
                output_dir=tmp_path / "out_empty",
            )
            self.assertFalse(empty_res["ok"])
            self.assertEqual(empty_res["status"], "EXTRACTION_FAILED")

            # 3. Corrupt PDF bytes -> EXTRACTION_FAILED or OCR_REQUIRED (never COMPILED_READY)
            corrupt_pdf = tmp_path / "corrupt.pdf"
            corrupt_pdf.write_bytes(b"%PDF-1.4\nCORRUPT_BINARY_STREAM_NO_OBJECTS\n%%EOF\n")
            corrupt_res = execute_pdf_job_through_7agent_pipeline(
                repo_root=REPO_ROOT,
                job_id="JOB_CORRUPT",
                pdf_path=corrupt_pdf,
                output_dir=tmp_path / "out_corrupt",
            )
            self.assertFalse(corrupt_res["ok"])
            self.assertIn(corrupt_res["status"], ("EXTRACTION_FAILED", "OCR_REQUIRED"))

            # 4. Unreadable scanned PDF -> OCR_REQUIRED propagated cleanly
            scanned_pdf = tmp_path / "scanned_unreadable.pdf"
            scanned_pdf.write_bytes(b"%PDF-1.4\n%%EOF\n")
            with patch(
                "aasha.orchestrator.book_to_html_compiler.extract_text_from_input",
                return_value="",
            ):
                ocr_res = execute_pdf_job_through_7agent_pipeline(
                    repo_root=REPO_ROOT,
                    job_id="JOB_OCR_REQ",
                    pdf_path=scanned_pdf,
                    output_dir=tmp_path / "out_ocr",
                )
            self.assertFalse(ocr_res["ok"])
            self.assertEqual(ocr_res["status"], "OCR_REQUIRED")

    def test_bilingual_lle_zero_spoiler_and_teacher_review_queue(self) -> None:
        leaky_qa = [
            {
                "id": "Q-LEAK-1",
                "en": "What is 120 / 20?",
                "hi": "120 / 20 क्या है?",
                "options_en": ["6 hours", "12 hours", "2 hours"],
                "options_hi": ["6 घंटे", "12 घंटे", "2 घंटे"],
                "correct_index": 0,
                "m_en": ["", "Wrong, the answer is 6 hours.", "No, = 6 hours."],
                "m_hi": ["", "गलत, सही उत्तर 6 घंटे है।", "नहीं, यह 6 घंटे है।"],
            }
        ]
        _, leaks_repaired = sanitize_bilingual_misconceptions(leaky_qa)

        # Missing answer key should flag needs_teacher_review in IR
        pages = [
            {
                "page_num": 1,
                "text": (
                    "Chapter 1: Solar System\n"
                    "The Sun is at the center of our solar system and eight planets orbit around it.\n"
                    "Exercises\n"
                    "1. Which planet is closest to the Sun?\n"
                ),
                "ocr_used": False,
                "confidence": 1.0,
                "figures": [],
            }
        ]
        ir = extract_book_structure_ir(
            pages,
            book_title="Solar System",
            subject="science",
            grade=5,
            board="NCERT",
            mode="offline",
        )
        self.assertGreaterEqual(leaks_repaired, 1, "L-Truth sanitizer must repair answer leaks")
        self.assertGreaterEqual(len(ir["teacher_review_queue"]), 1)
        self.assertTrue(any(q.get("type") == "ANSWER_KEY_MISSING" for q in ir["teacher_review_queue"]))

    def test_compile_real_generated_pdf_via_g77_pipeline_multichapter(self) -> None:
        from reportlab.pdfgen import canvas

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            pdf_path = tmp_path / "Class4_Fractions_And_Water.pdf"
            c = canvas.Canvas(str(pdf_path))
            c.drawString(72, 740, "Chapter 1: Fractions in the Kitchen")
            c.drawString(72, 715, "A fraction represents equal parts of a whole roti or pizza.")
            c.drawString(72, 690, "If a roti is cut into 4 equal pieces and you eat 1 piece, you ate 1/4.")
            c.showPage()
            c.drawString(72, 740, "Chapter 2: Water Conservation")
            c.drawString(72, 715, "Rainwater harvesting collects 150 liters of clean water per roof.")
            c.save()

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
            # Multi-chapter output verification
            self.assertEqual(len(res["modules"]), 4)
            book_idx = json.loads((tmp_path / "out_pdf" / "book_index.json").read_text(encoding="utf-8"))
            self.assertEqual(book_idx["chapter_count"], 2)
            self.assertEqual(len(book_idx["chapters"]), 2)
            self.assertEqual(book_idx["chapters"][0]["avr_widget"]["id"], "AVR-P302")

    def test_scanned_pdf_ocr_and_embedded_figure_extraction(self) -> None:
        from PIL import Image, ImageDraw, ImageFont
        from reportlab.pdfgen import canvas

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            img_path = tmp_path / "scanned_page.png"
            img = Image.new("RGB", (900, 300), "white")
            draw = ImageDraw.Draw(img)
            font = ImageFont.load_default()
            draw.text((40, 80), "Chapter 1: Solar Energy Basics", fill="black", font=font)
            draw.text((40, 140), "A solar panel converts 200 watts of sunlight into electricity.", fill="black", font=font)
            img.save(img_path)

            pdf_path = tmp_path / "scanned_book.pdf"
            c = canvas.Canvas(str(pdf_path))
            # Draw only the image (0 text layer -> triggers < 80 char OCR fallback + figure extraction)
            c.drawImage(str(img_path), 40, 450, width=500, height=170)
            c.save()

            ocr_text = extract_text_from_input(input_path=pdf_path, fallback_title="Solar Energy")
            self.assertTrue(len(ocr_text) >= 20)

            res = compile_book_to_html_modules(
                input_path=pdf_path,
                title="Solar Energy Basics",
                subject="science",
                grade=6,
                output_dir=tmp_path / "out_scanned",
                repo_root=REPO_ROOT,
            )
            self.assertTrue(res["ok"], f"Expected ok=True, got {res}")
            self.assertGreaterEqual(res["figures_count"], 1)
            arena_html = Path(res["arena_html"]).read_text(encoding="utf-8")
            self.assertIn("data:image/png;base64,", arena_html)
            self.assertIn("<figure", arena_html)

    def test_deterministic_perseus_numeric_and_online_llm_enrichment(self) -> None:
        text = "A cyclist travels 45 km in 3 hours at a constant speed of 15 km per hour."
        qa = _build_bilingual_qa_from_text(text, "CH_SPEED", "Speed and Motion", "science", 7)
        num_qas = [q for q in qa if (q.get("numeric_widget") or {}).get("enabled")]
        self.assertGreaterEqual(len(num_qas), 1)
        self.assertEqual(num_qas[0]["numeric_widget"]["target"], 15.0)

        # Mock online LLM endpoint and verify strict JSON parsing + URL sanitization
        class _FakeResp:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return json.dumps({
                    "choices": [{
                        "message": {
                            "content": json.dumps({
                                "summary_en": "Speed equals distance divided by time.",
                                "summary_hi": "चाल बराबर दूरी बटा समय।",
                                "study_sections": [{"title_en": "Speed", "title_hi": "चाल", "body_en": "Distance per unit time.", "body_hi": "प्रति इकाई समय दूरी।"}],
                                "key_terms": [{"en": "Speed", "hi": "चाल", "definition": "Distance / Time"}],
                                "worked_examples": [{"q": "45 km in 3 h?", "sol": "15 km/h"}],
                                "qa_items": [{
                                    "en": "What is 45 / 3?",
                                    "hi": "45 / 3 क्या है?",
                                    "options_en": ["15", "12", "18"],
                                    "options_hi": ["15", "12", "18"],
                                    "correct_index": 0,
                                    "hints_en": ["H1", "H2", "H3", "H4"],
                                    "hints_hi": ["H1", "H2", "H3", "H4"],
                                    "m_en": ["", "Divide total distance by time.", "Check division."],
                                    "m_hi": ["", "कुल दूरी को समय से भाग दें।", "भाग जाँचें।"],
                                }],
                            })
                        }
                    }]
                }).encode("utf-8")

        with patch.dict(os.environ, {"AASHA_9ROUTER_URL": "http://localhost:9999"}):
            with patch("urllib.request.urlopen", return_value=_FakeResp()):
                enriched = _enrich_with_llm_if_online(text, "Speed", "science", 7, "NCERT", "CH_SPEED")
                self.assertIsNotNone(enriched)
                self.assertEqual(enriched["summary_en"], "Speed equals distance divided by time.")
                self.assertEqual(len(enriched["qa_items"]), 1)

        avr = _match_avr_widget("Geometry Triangles", "math", "Angles of a triangle sum to 180", REPO_ROOT)
        self.assertIsNotNone(avr)
        self.assertEqual(avr["id"], "AVR-P303")


    def test_custom_pdf_telemetry_embedded_and_zero_external_urls(self) -> None:
        book_text = (
            "Chapter 1: Photosynthesis Basics\n"
            "Plants use sunlight, water, and carbon dioxide to produce glucose and oxygen.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            res = compile_book_to_html_modules(
                book_text=book_text,
                title="Photosynthesis Basics",
                subject="science",
                grade=7,
                board="NCERT",
                chapter_id="CH_PHOTO_01",
                job_id="JOB_TELEMETRY_42",
                output_dir=Path(tmp) / "out_telemetry",
                repo_root=REPO_ROOT,
            )
            self.assertTrue(res["ok"], f"Expected ok=True, got {res}")
            self.assertTrue(res["zero_external_urls"])
            self.assertTrue(res["qa_passed"])

            arena_html = Path(res["arena_html"]).read_text(encoding="utf-8")
            learn_html = Path(res["learn_html"]).read_text(encoding="utf-8")
            for html_doc in (arena_html, learn_html):
                self.assertIn("window.AASHA_CUSTOM_PDF_TELEMETRY", html_doc)
                self.assertIn("JOB_TELEMETRY_42", html_doc)
                self.assertIn("CH_PHOTO_01", html_doc)
                self.assertIn("AASHA_CUSTOM_PDF_OUTBOX", html_doc)
                self.assertIn("aasha:custom_pdf_mastery", html_doc)
                self.assertIn("/api/student/custom-pdf-mastery", html_doc)
                self.assertIn("aasha:wm_tap", html_doc)
                self.assertIn("aasha:teas", html_doc)
                self.assertIn("quest_complete", html_doc)
                self.assertIn("reportCompletion", html_doc)

    def test_offline_mode_never_invokes_llm_enrichment(self) -> None:
        book_text = (
            "Chapter 1: States of Matter\n"
            "Solids have fixed shape and volume. Liquids flow and take the shape of their container.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(
                os.environ,
                {"AASHA_9ROUTER_URL": "http://127.0.0.1:20128", "NINEROUTER_BASE_URL": "http://127.0.0.1:20128/v1"},
                clear=False,
            ):
                with patch("urllib.request.urlopen", side_effect=AssertionError("Network call leaked in offline mode")):
                    res = compile_book_to_html_modules(
                        book_text=book_text,
                        title="States of Matter",
                        subject="science",
                        grade=6,
                        board="NCERT",
                        chapter_id="CH_OFFLINE_01",
                        output_dir=Path(tmp) / "out_offline",
                        repo_root=REPO_ROOT,
                        mode="offline",
                    )
            self.assertTrue(res["ok"], f"Expected ok=True, got {res}")
            self.assertTrue(res["qa_passed"])


if __name__ == "__main__":
    unittest.main()
