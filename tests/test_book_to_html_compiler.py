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

from aasha.orchestrator.book_to_html_compiler import (
    _build_bilingual_qa_from_text,
    _enrich_with_llm_if_online,
    _match_avr_widget,
    compile_book_to_html_modules,
    extract_text_from_input,
)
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
            self.assertEqual(res["chapter_count"], 1)
            self.assertTrue(Path(res["book_index_path"]).is_file())
            self.assertIsNotNone(res.get("avr_widget"))
            self.assertEqual(res["avr_widget"]["id"], "AVR-P305")

            arena_html = Path(res["arena_html"]).read_text(encoding="utf-8")
            self.assertLessEqual(len(arena_html.encode("utf-8")), 20_971_520)
            self.assertIn("aasha-word-panel", arena_html)
            self.assertIn("aasha-chapter-sim-canvas", arena_html)
            self.assertIn("AASHA_TLN", arena_html)
            self.assertIn("window.AASHA_BOOK_FIGURES", arena_html)
            self.assertIn("window.AASHA_AVR_WIDGET", arena_html)
            self.assertNotIn("Maths · Class 8 · Ch 11", arena_html)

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

    def test_incomplete_llm_qa_items_fall_back_to_deterministic(self) -> None:
        book_text = (
            "Chapter 1: Force and Pressure\n"
            "Force is a push or pull acting on an object.\n"
            "Exercise 1: Define force.\n"
            "Exercise 2: Give two examples of pressure.\n"
        )
        incomplete_llm = {
            "summary_en": "Force changes motion.",
            "summary_hi": "बल गति बदलता है।",
            "study_sections": [{"title_en": "Force", "title_hi": "बल", "body_en": "Push or pull.", "body_hi": "धक्का या खिंचाव।"}],
            "qa_items": [{"id": "Q-BAD-1", "en": "Incomplete?", "options_en": ["OnlyOne"], "correct_index": 0}],
        }
        with tempfile.TemporaryDirectory() as tmp:
            with patch(
                "aasha.orchestrator.book_to_html_compiler._enrich_with_llm_if_online",
                return_value=incomplete_llm,
            ):
                res = compile_book_to_html_modules(
                    book_text=book_text,
                    title="Force and Pressure",
                    subject="science",
                    grade=8,
                    board="NCERT",
                    chapter_id="CH_FALLBACK_01",
                    output_dir=Path(tmp) / "out_fallback",
                    repo_root=REPO_ROOT,
                )
            self.assertTrue(res["ok"], f"Expected ok=True after fallback, got {res}")
            self.assertTrue(res["llm_enriched"])
            self.assertTrue(res["assessment_contract_passed"])
            self.assertEqual(res["qa_sources"], ["deterministic_fallback"])
            self.assertGreaterEqual(len(res["llm_qa_fallback_errors"]), 1)


    def test_compact_valid_llm_qa_merges_with_deterministic_exercises(self) -> None:
        book_text = (
            "Chapter 1: Friction\n"
            "Friction opposes relative motion between two surfaces in contact.\n"
            "Exercise 1: What is friction?\n"
            "Exercise 2: Why do shoes have grooves?\n"
            "Exercise 3: Give one example of sliding friction.\n"
            "Exercise 4: How does oil reduce friction?\n"
        )
        compact_llm = {
            "summary_en": "Friction opposes relative motion between contacting surfaces.",
            "summary_hi": "घर्षण संपर्क में रहने वाली सतहों के बीच सापेक्ष गति का विरोध करता है।",
            "study_sections": [{"title_en": "Friction", "title_hi": "घर्षण", "body_en": "Opposes motion.", "body_hi": "गति का विरोध करता है।"}],
            "qa_items": [{
                "id": "Q-LLM-COMPACT-1",
                "en": "What does friction do to moving objects?",
                "hi": "घर्षण गतिमान वस्तुओं के साथ क्या करता है?",
                "options_en": ["Opposes motion", "Removes gravity", "Creates light"],
                "options_hi": ["गति का विरोध करता है", "गुरुत्व हटाता है", "प्रकाश बनाता है"],
                "correct_index": 0,
                "hints_en": ["Think about brakes.", "Surfaces rub.", "Force direction.", "Motion slows."],
                "hints_hi": ["ब्रेक के बारे में सोचें।", "सतहें रगड़ती हैं।", "बल की दिशा।", "गति धीमी होती है।"],
                "m_en": ["", "Gravity acts vertically.", "Light requires energy source."],
                "m_hi": ["", "गुरुत्व नीचे लगता है।", "प्रकाश को ऊर्जा स्रोत चाहिए।"],
            }],
        }
        with tempfile.TemporaryDirectory() as tmp:
            with patch(
                "aasha.orchestrator.book_to_html_compiler._enrich_with_llm_if_online",
                return_value=compact_llm,
            ):
                res = compile_book_to_html_modules(
                    book_text=book_text,
                    title="Friction",
                    subject="science",
                    grade=8,
                    board="NCERT",
                    chapter_id="CH_MERGE_01",
                    output_dir=Path(tmp) / "out_merge",
                    repo_root=REPO_ROOT,
                )
            self.assertTrue(res["ok"], f"Expected ok=True after merge, got {res}")
            self.assertTrue(res["llm_enriched"])
            self.assertTrue(res["assessment_contract_passed"])
            self.assertEqual(res["qa_sources"], ["llm_plus_deterministic"])
            self.assertGreaterEqual(res["contract_exercise_count"], res["source_exercise_count"])
            self.assertEqual(res["llm_qa_fallback_errors"], [])

    def test_local_llm_sends_max_tokens_and_longer_timeout(self) -> None:
        import io
        import json as _json
        import os as _os
        from aasha.orchestrator.book_to_html_compiler import _enrich_with_llm_if_online

        captured = {}

        class _FakeResp(io.BytesIO):
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        def _fake_urlopen(req, timeout=None):
            captured["timeout"] = timeout
            captured["body"] = _json.loads(req.data.decode("utf-8"))
            reply = _json.dumps({
                "choices": [{
                    "message": {
                        "content": _json.dumps({
                            "summary_en": "Short summary.",
                            "study_sections": [{"title_en": "T", "title_hi": "ट", "body_en": "B", "body_hi": "ब"}],
                            "qa_items": [],
                        })
                    }
                }]
            }).encode("utf-8")
            return _FakeResp(reply)

        env_patch = {
            "AASHA_LOCAL_LLM_URL": "http://127.0.0.1:11434/v1",
            "AASHA_9ROUTER_URL": "",
            "ALLOW_CLOUD_API_FALLBACK": "false",
        }
        with patch.dict(_os.environ, env_patch, clear=False), patch(
            "urllib.request.urlopen", side_effect=_fake_urlopen
        ):
            out = _enrich_with_llm_if_online("Force is a push.", "Force", "science", 8, "NCERT", "CH_T1")
        self.assertIsNotNone(out)
        self.assertEqual(captured["timeout"], 180.0)
        self.assertEqual(captured["body"]["max_tokens"], 1536)
        self.assertIn("Keep output compact for local inference", captured["body"]["messages"][0]["content"])


    def test_local_llm_extracts_prose_wrapped_json_and_logs_invalid(self) -> None:
        import contextlib
        import io
        import json as _json
        import os as _os
        from aasha.orchestrator.book_to_html_compiler import _enrich_with_llm_if_online

        class _FakeResp(io.BytesIO):
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        wrapped = (
            "Here is the lesson JSON:\n"
            + _json.dumps({
                "summary_en": "Wrapped ok.",
                "study_sections": [{"title_en": "T", "title_hi": "ट", "body_en": "B", "body_hi": "ब"}],
                "qa_items": [],
            })
            + "\nHope that helps!"
        )
        env_patch = {
            "AASHA_LOCAL_LLM_URL": "http://127.0.0.1:11434/v1",
            "AASHA_9ROUTER_URL": "",
            "ALLOW_CLOUD_API_FALLBACK": "false",
        }
        with patch.dict(_os.environ, env_patch, clear=False), patch(
            "urllib.request.urlopen",
            return_value=_FakeResp(_json.dumps({"choices": [{"message": {"content": wrapped}}]}).encode("utf-8")),
        ):
            out = _enrich_with_llm_if_online("Text", "Topic", "science", 8, "NCERT", "CH_WRAP")
        self.assertIsNotNone(out)
        self.assertEqual(out["summary_en"], "Wrapped ok.")

        stderr_buf = io.StringIO()
        with patch.dict(_os.environ, env_patch, clear=False), patch(
            "urllib.request.urlopen",
            return_value=_FakeResp(_json.dumps({"choices": [{"message": {"content": "not json {broken}"}}]}).encode("utf-8")),
        ), contextlib.redirect_stderr(stderr_buf):
            bad_out = _enrich_with_llm_if_online("Text", "Topic", "science", 8, "NCERT", "CH_BAD")
        self.assertIsNone(bad_out)
        self.assertIn("LLM JSON parse failed for CH_BAD", stderr_buf.getvalue())



    def test_fill_missing_distractor_misconceptions_preserves_fail_closed_checks(self) -> None:
        from aasha.orchestrator.book_to_html_compiler import (
            _fill_missing_distractor_misconceptions,
            validate_bilingual_qa_contracts,
        )

        # Valid item missing distractor m_en -> filled and passes per-item check
        valid_item = {
            "id": "Q1",
            "en": "Which number is even?",
            "hi": "कौन सी संख्या सम है?",
            "options_en": ["2", "3", "5", "7"],
            "correct_index": 0,
            "m_en": ["", "Odd number", "", ""],
            "hint_en": "Look for a multiple of two.",
        }
        filled_count = _fill_missing_distractor_misconceptions([valid_item], title="Numbers")
        self.assertEqual(filled_count, 2)
        self.assertTrue(valid_item.get("misconception_filled_deterministically"))
        self.assertEqual(valid_item["m_en"][1], "Odd number")
        self.assertTrue(validate_bilingual_qa_contracts([valid_item], source_exercise_count=0)["passed"])

        # Invalid correct_index -> NOT repaired, still fails closed
        bad_idx = {
            "id": "Q2",
            "en": "Bad key?",
            "options_en": ["A", "B", "C"],
            "correct_index": None,
            "m_en": [],
        }
        self.assertEqual(_fill_missing_distractor_misconceptions([bad_idx], title="Numbers"), 0)
        self.assertFalse(validate_bilingual_qa_contracts([bad_idx], source_exercise_count=0)["passed"])



    def test_learn_html_dynamic_title_and_fade_in_animation(self) -> None:
        book_text = (
            "Chapter 1: Patterns in Mathematics\n"
            "Numbers can form triangular, square, and hexagonal patterns.\n"
            "Exercise 1: Draw the next two square numbers after 1, 4, 9.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            res = compile_book_to_html_modules(
                book_text=book_text,
                title="Patterns in Mathematics",
                subject="maths",
                grade=6,
                board="NCERT",
                chapter_id="CH_PATTERNS_01",
                output_dir=Path(tmp) / "out_title",
                repo_root=REPO_ROOT,
            )
            self.assertTrue(res["ok"], f"Expected ok=True, got {res}")
            learn_html = Path(res["learn_html"]).read_text(encoding="utf-8")
            self.assertNotIn("Direct and Inverse Proportion", learn_html.split("</title>")[0])
            self.assertIn("<title>CH_PATTERNS_01 — Patterns in Mathematics</title>", learn_html)
            self.assertIn("@keyframes aashaFadeIn", learn_html)

if __name__ == "__main__":
    unittest.main()
