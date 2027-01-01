import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "Aasha-AI" / "aasha-pipeline-with-master-json" / "src"))

from aasha.agents.ingest_agent import IngestAgent  # noqa: E402


def _write_table_pdf(dest: Path) -> None:
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=400, height=300)
    # Draw a deterministic 2x3 bordered table
    x_lines = [40, 160, 280, 360]
    y_lines = [60, 100, 140, 180]
    shape = page.new_shape()
    for x in x_lines:
        shape.draw_line((x, y_lines[0]), (x, y_lines[-1]))
    for y in y_lines:
        shape.draw_line((x_lines[0], y), (x_lines[-1], y))
    shape.finish(color=(0, 0, 0), width=1.0)
    shape.commit()

    rows = [
        ["Season", "Months", "Weather"],
        ["Summer", "Apr-Jun", "Hot"],
        ["Monsoon", "Jul-Sep", "Rainy"],
    ]
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            page.insert_text((x_lines[c_idx] + 8, y_lines[r_idx] + 24), val, fontsize=10)
    page.insert_text((40, 220), "Exercise 1: Name the rainy season months.", fontsize=10)
    doc.save(str(dest))
    doc.close()


class TestIngestTableExtraction(unittest.TestCase):
    def test_extracts_bordered_table_and_exercise_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "table_sample.pdf"
            _write_table_pdf(pdf)
            res = IngestAgent()._extract_pdf_fallback(pdf)
            self.assertEqual(res["page_count"], 1)
            self.assertGreaterEqual(res["table_count"], 1)
            self.assertEqual(res["source_exercise_count"], 1)
            self.assertTrue(len(res["source_sha256"]) == 64)
            self.assertTrue(len(res["pages"][0]["tables"]) >= 1)


if __name__ == "__main__":
    unittest.main()
