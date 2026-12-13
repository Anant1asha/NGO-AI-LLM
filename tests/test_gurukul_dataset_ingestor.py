"""Unit tests for src/aasha/orchestrator/gurukul_dataset_ingestor.py."""
from __future__ import annotations

import csv
import io
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path

from src.aasha.orchestrator.gurukul_dataset_ingestor import (
    MAX_BUNDLE_BYTES,
    ingest_gurukul_dataset,
)


class GurukulDatasetIngestorTests(unittest.TestCase):
    def test_ingest_zip_compiles_clean_offline_html_and_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            zip_path = root / "gurukul_2_v1.zip"
            buf = io.StringIO()
            writer = csv.DictWriter(
                buf,
                fieldnames=["subject", "grade", "chapter", "question", "answer", "question_hi"],
            )
            writer.writeheader()
            writer.writerow(
                {
                    "subject": "Science",
                    "grade": "8",
                    "chapter": "Friction",
                    "question": "Why does oil reduce friction? See https://example.com/bad",
                    "answer": "Oil forms a thin lubricating layer.",
                    "question_hi": "तेल घर्षण को कम क्यों करता है?",
                }
            )
            writer.writerow(
                {
                    "subject": "Maths",
                    "grade": "8",
                    "chapter": "Linear Equations",
                    "question": "Solve 2x + 3 = 11",
                    "answer": "4",
                    "question_hi": "2x + 3 = 11 हल करें",
                }
            )
            with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("gurukul_dataset.csv", buf.getvalue().encode("utf-8"))

            db_path = root / "aasha_operational.db"
            out_dir = root / "HITL_REVIEW_QUEUE"

            res1 = ingest_gurukul_dataset(zip_path, db_path, out_dir)
            self.assertEqual(res1["rows_ingested"], 2)
            self.assertEqual(res1["modules_compiled"], 2)

            # Re-ingest must be idempotent (no duplicate SQLite rows)
            res2 = ingest_gurukul_dataset(zip_path, db_path, out_dir)
            self.assertEqual(res2["rows_ingested"], 2)

            conn = sqlite3.connect(str(db_path))
            count = conn.execute("SELECT COUNT(*) FROM gurukul_curriculum_items").fetchone()[0]
            conn.close()
            self.assertEqual(count, 2)

            for mod in res1["generated_files"]:
                html_path = out_dir / mod["filename"]
                self.assertTrue(html_path.exists())
                raw = html_path.read_text(encoding="utf-8")
                self.assertLessEqual(mod["size_bytes"], MAX_BUNDLE_BYTES)
                self.assertNotIn("http://", raw.lower())
                self.assertNotIn("https://", raw.lower())
                self.assertIn("__AASHA_QA_HARNESS__", raw)
                if "Science_Friction" in mod["filename"]:
                    self.assertIn("offline://example.com/bad", raw)


if __name__ == "__main__":
    unittest.main()
