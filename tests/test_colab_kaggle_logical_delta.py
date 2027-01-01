import json
import os
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from scripts.colab_kaggle_dispatch import (
    audit_cloud_integration,
    configure_kaggle_credentials,
    enqueue_cloud_job,
    ensure_mirror_dirs,
    import_logical_deltas_jsonl,
    reconcile_3plane_loop_state,
    select_worker_plane,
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

    def test_select_worker_plane_and_enqueue_cloud_job(self):
        self.assertEqual(select_worker_plane("ocr_extract"), "kaggle")
        self.assertEqual(select_worker_plane("dispatch_verify"), "colab")
        self.assertEqual(select_worker_plane("human_approval"), "local")
        self.assertEqual(select_worker_plane("unknown_workload"), "local")

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            k_res = enqueue_cloud_job(ws, {"job_id": "KAG/001:ocr", "workload_type": "ocr_extract", "topic": "Force"})
            self.assertEqual(k_res["plane"], "kaggle")
            k_path = Path(k_res["job_path"])
            self.assertTrue(k_path.exists())
            self.assertEqual(k_path.parent.name, "kaggle_queue")
            self.assertEqual(k_path.name, "job_KAG_001_ocr.json")
            k_doc = json.loads(k_path.read_text(encoding="utf-8"))
            self.assertEqual(k_doc["status"], "QUEUED")
            self.assertEqual(k_doc["target_plane"], "kaggle")

            c_res = enqueue_cloud_job(ws, {"job_id": "COL-002", "workload_type": "dispatch_verify"})
            self.assertEqual(c_res["plane"], "colab")
            self.assertEqual(Path(c_res["job_path"]).parent.name, "colab_queue")

            o_res = enqueue_cloud_job(ws, {"job_id": "OVR-003", "workload_type": "ocr_extract"}, target="colab")
            self.assertEqual(o_res["plane"], "colab")

            with self.assertRaises(ValueError):
                enqueue_cloud_job(ws, "not-a-dict")  # type: ignore[arg-type]
            with self.assertRaises(ValueError):
                enqueue_cloud_job(ws, {"workload_type": "ocr_extract"})

            audit = audit_cloud_integration(ws)
            self.assertEqual(audit["pending_kaggle_jobs"], 1)
            self.assertEqual(audit["pending_colab_jobs"], 2)
            self.assertIn("workload_allocation_matrix", audit)
            self.assertTrue(all(isinstance(v, bool) for v in audit["secrets_present"].values()))

    def test_configure_kaggle_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            kdir = Path(tmp) / ".kaggle"
            with mock.patch.dict(os.environ, {}, clear=True):
                res = configure_kaggle_credentials(kdir)
                self.assertFalse(res["configured"])
                self.assertEqual(res["mode"], "missing")

            with mock.patch.dict(os.environ, {"KAGGLE_API_TOKEN": "tok_test_123"}, clear=True):
                res = configure_kaggle_credentials(kdir)
                self.assertTrue(res["configured"])
                self.assertEqual(res["mode"], "access_token")
                self.assertEqual((kdir / "access_token").read_text(encoding="utf-8"), "tok_test_123")

            with mock.patch.dict(os.environ, {"KAGGLE_USERNAME": "u", "KAGGLE_KEY": "k"}, clear=True):
                res = configure_kaggle_credentials(kdir)
                self.assertTrue(res["configured"])
                self.assertEqual(res["mode"], "kaggle_json")
                self.assertEqual(json.loads((kdir / "kaggle.json").read_text(encoding="utf-8")), {"username": "u", "key": "k"})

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
                    "event_id": "evt_kpack_002",
                    "entity_type": "kpack_compile",
                    "entity_id": "ncert-g06-math-ch01",
                    "payload": {"release_status": "PENDING_REVIEW", "bytes": 63531},
                },
                {
                    "delta_id": "delta_bench_003",
                    "entity_type": "benchmark_run",
                    "entity_id": "emb_minilm_l6",
                    "payload": {"docs_per_sec": 42.5},
                },
                {
                    "delta_id": "delta_ci_004",
                    "entity_type": "ci_verify",
                    "entity_id": "npm_verify_23",
                    "payload": {"passed": True, "suites": 23},
                },
                {
                    "delta_id": "delta_unknown_005",
                    "entity_type": "unsupported_type",
                    "entity_id": "x",
                    "payload": {},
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
            self.assertEqual(first, {"applied": 4, "skipped": 0, "rejected": 2})

            second = import_logical_deltas_jsonl(db_path, jsonl_path)
            self.assertEqual(second, {"applied": 0, "skipped": 4, "rejected": 2})

            conn = sqlite3.connect(str(db_path))
            try:
                rows = conn.execute("SELECT chapter_id, title, qa_passed FROM studio_compiled_chapters").fetchall()
                self.assertEqual(rows, [("NCERT_C8_SCI_CH9", "Friction", 1)])
                applied_types = {
                    r[0] for r in conn.execute("SELECT entity_type FROM applied_logical_deltas").fetchall()
                }
                self.assertEqual(applied_types, {"chapter_compile", "kpack_compile", "benchmark_run", "ci_verify"})
            finally:
                conn.close()


if __name__ == "__main__":
    unittest.main()
