import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "Aasha-AI" / "aasha-pipeline-with-master-json" / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from aasha.agents.ingest_agent import IngestAgent  # noqa: E402


class TestPdfIngestToHtml5VerticalSlice(unittest.TestCase):
    def test_text_and_scanned_pdf_ingestion_with_provenance_and_exercise_count(self):
        with tempfile.TemporaryDirectory(prefix="aasha-pdf-slice-") as tmp:
            tmp_dir = Path(tmp)
            pdf_path = tmp_dir / "NCERT_Class6_Fractions_Sample.pdf"
            scan_img = tmp_dir / "scanned_page.png"

            # Create a real raster image for page 2 (no embedded PDF text layer -> triggers OCR)
            img = Image.new("RGB", (1000, 400), color=(255, 255, 255))
            draw = ImageDraw.Draw(img)
            draw.text((40, 60), "Exercise 2", fill=(0, 0, 0))
            draw.text((40, 120), "Q1. Write 3/4 as a fraction of 4 equal parts.", fill=(0, 0, 0))
            draw.text((40, 180), "Q2. Compare 1/2 and 2/3 using a fraction bar.", fill=(0, 0, 0))
            img.save(scan_img)

            c = canvas.Canvas(str(pdf_path), pagesize=letter)
            # Page 1: native PDF text + exercises
            c.setFont("Helvetica-Bold", 16)
            c.drawString(72, 720, "Chapter 7: Fractions")
            c.setFont("Helvetica", 12)
            c.drawString(72, 680, "A fraction represents a part of a whole divided into equal parts.")
            c.drawString(72, 650, "1. Shade 3 out of 4 equal parts of the rectangle.")
            c.drawString(72, 620, "2. Identify the numerator and denominator of 5/8.")
            c.showPage()
            # Page 2: image-only scanned page
            c.drawImage(str(scan_img), 40, 320, width=520, height=210)
            c.showPage()
            c.save()

            agent = IngestAgent()
            res = agent.run(tmp_dir, {"pdf_path": str(pdf_path)})
            self.assertEqual(res["page_count"], 2)
            raw_extract = json.loads((tmp_dir / "raw_extract.json").read_text(encoding="utf-8"))

            self.assertEqual(len(raw_extract["source_sha256"]), 64)
            self.assertIn(raw_extract["pages"][0]["extraction_method"], ("pypdf", "pymupdf"))
            self.assertEqual(raw_extract["pages"][1]["extraction_method"], "ocr_pytesseract")
            self.assertGreaterEqual(raw_extract["source_exercise_count"], 2)
            self.assertIn("Fractions", raw_extract["pages"][0]["text"])
            self.assertIn("fraction", raw_extract["pages"][1]["text"].lower())


if __name__ == "__main__":
    unittest.main()
