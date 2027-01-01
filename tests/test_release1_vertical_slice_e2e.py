"""Release 1 Vertical Slice E2E: Real PDF (Text + Scanned OCR) -> Assessment Contract -> Standalone HTML5."""
from __future__ import annotations

import json
import re
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

REPO_ROOT = Path(__file__).resolve().parents[1]
PIPELINE_ROOT = REPO_ROOT / "Aasha-AI" / "aasha-pipeline-with-master-json"
SRC_DIR = PIPELINE_ROOT / "src"
ROOT_SRC = REPO_ROOT / "src"
for sp in (SRC_DIR, ROOT_SRC):
    if str(sp) not in sys.path:
        sys.path.insert(0, str(sp))

from aasha.agents.assessment_agent import AssessmentAgent  # noqa: E402
from aasha.agents.ingest_agent import IngestAgent  # noqa: E402
from aasha.assemble.learn_arena_assembler import LearnArenaAssembler  # noqa: E402
from aasha.orchestrator.design_agent import build_chapter_design_spec  # noqa: E402
from aasha.orchestrator.learn_arena_assembler import assemble_learn_arena_html  # noqa: E402


class _NoopLLM:
    def complete(self, system_prompt: str, user_prompt: str):
        return {"assessments": []}


class TestRelease1VerticalSliceE2E(unittest.TestCase):
    def test_pdf_ocr_to_validated_assessment_and_standalone_html5(self) -> None:
        with tempfile.TemporaryDirectory(prefix="aasha-rel1-slice-") as tmp:
            work_dir = Path(tmp)
            pdf_path = work_dir / "NCERT_Class6_Fractions_Slice.pdf"
            scan_img = work_dir / "scanned_ex.png"

            img = Image.new("RGB", (1000, 320), color=(255, 255, 255))
            draw = ImageDraw.Draw(img)
            draw.text((40, 60), "Exercise 2", fill=(0, 0, 0))
            draw.text((40, 120), "Q1. Identify the fraction 3/4 from 4 equal parts.", fill=(0, 0, 0))
            img.save(scan_img)

            c = canvas.Canvas(str(pdf_path), pagesize=letter)
            c.setFont("Helvetica-Bold", 16)
            c.drawString(72, 720, "Chapter 7: Fractions")
            c.setFont("Helvetica", 12)
            c.drawString(72, 680, "A fraction represents equal parts of a whole.")
            c.drawString(72, 650, "1. Shade 3 out of 4 equal parts of a rectangle.")
            c.showPage()
            c.drawImage(str(scan_img), 40, 360, width=520, height=170)
            c.showPage()
            c.save()

            # Stage 1-2: Deterministic PDF + OCR Ingestion
            ingest_res = IngestAgent().run(work_dir, {"pdf_path": str(pdf_path)})
            self.assertEqual(ingest_res["page_count"], 2)
            raw_extract = json.loads((work_dir / "raw_extract.json").read_text(encoding="utf-8"))
            self.assertEqual(len(raw_extract["source_sha256"]), 64)
            self.assertIn(raw_extract["pages"][0]["extraction_method"], ("pymupdf", "pypdf"))
            self.assertEqual(raw_extract["pages"][1]["extraction_method"], "ocr_pytesseract")
            self.assertEqual(raw_extract["source_exercise_count"], 2)

            # Stage 3-4: Grounded Chapter Spec matching SOURCE_EXERCISE_COUNT == CONTRACT_EXERCISE_COUNT
            spec = {
                "chapter": {
                    "chapter_id": "NCERT-G06-MATH-CH07",
                    "title": "Fractions",
                    "title_hi": "भिन्न",
                    "subject": "math",
                    "grade": 6,
                    "source_sha256": raw_extract["source_sha256"],
                },
                "WE": {},
                "NODES": [
                    {
                        "title": "Equal Parts & Fractions",
                        "emoji": "📐",
                        "steps": [
                            {"t": "text", "title": "Concept", "body": raw_extract["pages"][0]["text"]},
                            {
                                "t": "quiz",
                                "q": {
                                    "q": "Shade 3 out of 4 equal parts. Which fraction is shaded?",
                                    "opts": [
                                        {"t": "3/4", "c": True, "m": ""},
                                        {"t": "4/3", "c": False, "m": "Swapped numerator and denominator; total parts go in the denominator."},
                                        {"t": "1/4", "c": False, "m": "Counted the unshaded part instead of the 3 shaded parts."},
                                    ],
                                },
                            },
                            {
                                "t": "quiz",
                                "q": {
                                    "q": "In 3/4, what does the denominator 4 represent?",
                                    "opts": [
                                        {"t": "Total equal parts in one whole", "c": True, "m": ""},
                                        {"t": "Only the shaded parts", "c": False, "m": "The numerator shows the shaded parts, while the denominator shows total equal parts."},
                                    ],
                                },
                            },
                        ],
                    }
                ],
            }
            contract_exercise_count = sum(
                1 for n in spec["NODES"] for s in n["steps"] if s.get("t") == "quiz"
            )
            self.assertEqual(raw_extract["source_exercise_count"], contract_exercise_count)

            # Strict Assessment Contract Gate
            errors = AssessmentAgent(llm=_NoopLLM()).validate_assessment_contracts(spec)
            self.assertEqual(errors, [])

            # Stage 5-6: Compile Standalone Offline HTML5 (Learn + Arena)
            assembler = LearnArenaAssembler(
                learn_template_path=PIPELINE_ROOT / "template" / "v5-engine-template.html",
                arena_template_path=PIPELINE_ROOT / "template" / "aasha-arena-template.html",
                master_pack_path=PIPELINE_ROOT / "config" / "lle_master_pack.json",
                defaults_path=PIPELINE_ROOT / "config" / "defaults_expanded_v2.json",
            )
            learn_html_str, _ = assembler.assemble(spec, {"wm": {}, "conn": {}})
            out_dir = work_dir / "dist"
            out_dir.mkdir(parents=True, exist_ok=True)
            learn_html = out_dir / "NCERT-G06-MATH-CH07_Learning.html"
            arena_html = out_dir / "NCERT-G06-MATH-CH07_Arena.html"
            learn_html.write_text(learn_html_str, encoding="utf-8")

            # Compile gate-verified Arena HTML5 via canonical orchestrator assembler
            arena_spec = build_chapter_design_spec(
                chapter_id="NCERT-G06-MATH-CH07",
                subject="math",
                grade=6,
                topic="Fractions",
            )
            assemble_learn_arena_html(arena_spec, arena_html, asset_quality="high")

            for artifact in (learn_html, arena_html):
                size_bytes = artifact.stat().st_size
                self.assertLessEqual(size_bytes, 20 * 1024 * 1024, f"{artifact.name} exceeds 20 MiB")
                html_txt = artifact.read_text(encoding="utf-8")
                if artifact == learn_html:
                    self.assertEqual(re.findall(r"\{\{[A-Z_]+_JSON\}\}", html_txt), [])
                self.assertEqual(re.findall(r'<(?:script|link|img)[^>]+(?:src|href)=["\']https?://', html_txt, re.I), [])
                if artifact == arena_html:
                    gate_proc = subprocess.run(
                        ["node", str(REPO_ROOT / "scripts" / "verify-gate.mjs"), str(artifact)],
                        capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(gate_proc.returncode, 0, f"verify-gate failed on {artifact.name}: {gate_proc.stdout} {gate_proc.stderr}")


if __name__ == "__main__":
    unittest.main()
