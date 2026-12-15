import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.colab_kaggle_dispatch import (
    ensure_mirror_dirs,
    import_logical_deltas_jsonl,
    reconcile_3plane_loop_state,
    stage_lean_kaggle_dataset,
)


class TestColabKaggleLogicalDelta(unittest.TestCase):
    def test_lean_stage_excludes_live_databases(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            ensure_mirror_dirs(ws)
            (ws / "README.md").write_text("hello", encoding="utf-8")
            (ws / "aasha_local.db").write_text("do-not-package", encoding="utf-8")
            (ws / "aasha_local.db-wal").write_text("wal", encoding="utf-8")
            (ws / "extra.sqlite3").write_text("sqlite", encoding="utf-8")

            stage_dir = Path(tmp) / "stage"
            stage_lean_kaggle_dataset(ws, stage_dir)

            repo_zip = stage_dir / "aasha_repo.zip"
            self.assertTrue(repo_zip.exists())
            with zipfile.ZipFile(repo_zip, "r") as zf:
                names = zf.namelist()
            self.assertIn("README.md", names)
            self.assertFalse(any(n.endswith((".db", ".sqlite", ".sqlite3", ".db-wal", ".db-shm")) for n in names))

    def test_reconcile_3plane_loop_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            dirs = ensure_mirror_dirs(ws)
            (dirs["kaggle_queue"] / "job_001.json").write_text("{}", encoding="utf-8")
            (dirs["hitl"] / "CH1_Arena.html").write_text("<html></html>", encoding="utf-8")

            summary = reconcile_3plane_loop_state(ws)
            self.assertEqual(summary["pending_kaggle_jobs"], 1)
            self.assertEqual(summary["hitl_review_pending"], 1)
            state = json.loads((ws / "PC_ANTIGRAVITY_STATE.json").read_text(encoding="utf-8"))
            self.assertEqual(state["lastCloudGpuBatch"]["pending_kaggle_jobs"], 1)

    def test_idempotent_logical_delta_jsonl_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test.db"
            jsonl_path = Path(tmp) / "deltas.jsonl"
            records = [
                {
                    "delta_id": "delta_001",
                    "entity_type": "chapter_compile",
                    "entity_id": "ncert_c8_sci_ch9",
                    "payload": {
                        "job_id": "KAGGLE-JOB-1",
                        "chapter_number": 9,
                        "title": "Friction",
                        "subject": "science",
                        "grade": 8,
                        "board": "NCERT",
                        "arena_html": "NCERT_C8_SCI_CH9_Arena.html",
                        "tln": {"nodes": ["N1", "N2"]},
                        "qa_passed": True,
                        "under_20mib": True,
                        "zero_external_urls": True,
                    },
                },
                {
                    "delta_id": "delta_bad_overwrite",
                    "entity_type": "raw_db_overwrite",
                    "entity_id": "aasha_local.db",
                    "payload": {"replace": True},
                },
            ]
            jsonl_path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")

            first = import_logical_deltas_jsonl(db_path, jsonl_path)
            self.assertEqual(first, {"applied": 1, "skipped": 0, "rejected": 1})

            second = import_logical_deltas_jsonl(db_path, jsonl_path)
            self.assertEqual(second, {"applied": 0, "skipped": 1, "rejected": 1})

            conn = sqlite3.connect(str(db_path))
            try:
                rows = conn.execute("SELECT chapter_id, title, qa_passed FROM studio_compiled_chapters").fetchall()
                self.assertEqual(rows, [("NCERT_C8_SCI_CH9", "Friction", 1)])
            finally:
                conn.close()


if __name__ == "__main__":
    unittest.main()
