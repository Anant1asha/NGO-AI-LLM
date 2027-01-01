import json
import os
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts import kolibri_colab_harvester as kch


class TestKolibriColabHarvester(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.prev_env = {
            k: os.environ.get(k)
            for k in ("AASHA_SYNC_ROOT", "AASHA_KOLIBRI_CACHE_DIR", "KOLIBRI_HOME", "AASHA_KOLIBRI_PEX")
        }
        os.environ["AASHA_SYNC_ROOT"] = str(self.root / "sync")
        os.environ["AASHA_KOLIBRI_CACHE_DIR"] = str(self.root / "cache")
        os.environ["KOLIBRI_HOME"] = str(self.root / "cache" / "kolibri_home")
        os.environ["AASHA_KOLIBRI_PEX"] = str(self.root / "cache" / "bin" / "kolibri-0.19.5.pex")
        self.paths = kch.ensure_workspace_dirs()

    def tearDown(self):
        for k, v in self.prev_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def _create_channel_db_and_exercise(self, channel_id: str, csum: str, content_text: str):
        db_dir = self.paths["kolibri_content"] / "databases"
        db_dir.mkdir(parents=True, exist_ok=True)
        db_path = db_dir / f"{channel_id}.sqlite3"
        conn = sqlite3.connect(db_path)
        conn.execute(
            "CREATE TABLE content_contentnode (id TEXT PRIMARY KEY, title TEXT, description TEXT, kind TEXT)"
        )
        conn.execute(
            "CREATE TABLE content_file (checksum TEXT, extension TEXT, contentnode_id TEXT, supplementary INTEGER)"
        )
        conn.execute(
            "INSERT INTO content_contentnode VALUES (?, ?, ?, ?)",
            ("node_friction_1", "Force & Friction Lab", "Class 8 friction practice", "exercise"),
        )
        conn.execute(
            "INSERT INTO content_file VALUES (?, ?, ?, ?)",
            (csum, "zip", "node_friction_1", 0),
        )
        conn.commit()
        conn.close()

        storage_dir = self.paths["kolibri_content"] / "storage" / csum[0] / csum[1]
        storage_dir.mkdir(parents=True, exist_ok=True)
        zip_path = storage_dir / f"{csum}.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr("exercise.json", json.dumps({"all_assessment_items": ["q1"]}))
            zf.writestr("q1.json", json.dumps({"question": {"content": content_text}}))
        return zip_path

    def test_process_pending_jobs_end_to_end_and_script_escape(self):
        csum = "ab1234567890"
        zip_path = self._create_channel_db_and_exercise(
            "chan001", csum, "What is friction? </script><img src=x onerror=alert(1)> 'quoted'"
        )
        job_path = self.paths["queue_dir"] / "job_tg_001.json"
        kch.atomic_write_json(
            job_path,
            {
                "job_id": "tg_001",
                "channel_id": "chan001",
                "keyword": "Friction",
                "grade": "Class 8",
                "subject": "Science",
                "limit": 3,
            },
        )

        count = kch.process_pending_jobs(self.paths)
        self.assertEqual(count, 1)
        self.assertFalse(job_path.exists())
        self.assertFalse(zip_path.exists(), "Raw Kolibri storage file should be pruned after packing")
        self.assertTrue((self.paths["done_dir"] / "job_tg_001.json").exists())

        out_html = self.paths["hitl_dir"] / "class8_friction_tg_001.html"
        self.assertTrue(out_html.exists())
        html_text = out_html.read_text(encoding="utf-8")
        self.assertIn("<\\/script>", html_text)
        self.assertNotIn("http://", html_text)
        self.assertNotIn("https://", html_text)
        self.assertIn("window.AASHA_TLN", html_text)
        self.assertIn("min-height: 44px", html_text)
        self.assertLessEqual(out_html.stat().st_size, kch.MAX_BUNDLE_BYTES)

        manifest = json.loads(self.paths["manifest_path"].read_text(encoding="utf-8"))
        self.assertIn(csum, manifest["harvested_assets"])

        state = json.loads(self.paths["state_path"].read_text(encoding="utf-8"))
        self.assertEqual(state["lastKolibriColabBuild"]["job_id"], "tg_001")
        self.assertEqual(state["lastKolibriColabBuild"]["gate_status"], "PASS_OFFLINE_UNDER_20MIB")

    def test_rejects_oversized_bundle_into_failed_queue(self):
        out_html = self.paths["hitl_dir"] / "oversized.html"
        with self.assertRaises(ValueError):
            kch.build_offline_bilingual_bundle(
                title="Too Big",
                grade="Class 8",
                subject="Science",
                perseus_items=[{"question": {"content": "A" * (kch.MAX_BUNDLE_BYTES + 1024)}}],
                html5_zip_b64=None,
                out_html_path=out_html,
                sync_root=self.paths["sync_root"],
            )
        self.assertFalse(out_html.exists())

    def test_n8n_workflow_json_hardening(self):
        wf_path = Path("automation/n8n/kolibri_colab_harvester_hitl.json")
        wf = json.loads(wf_path.read_text(encoding="utf-8"))
        node_names = {n["name"] for n in wf["nodes"]}
        for required in (
            "Is Valid /harvest?",
            "Send Usage Help",
            "Filter HTML Bundles",
            "Answer Callback Query",
        ):
            self.assertIn(required, node_names)
        self.assertIn("Is Valid /harvest?", wf["connections"])
        self.assertIn("Filter HTML Bundles", wf["connections"])


    def test_optional_kolibri_api_token_env_hook_never_leaks(self):
        from unittest import mock

        os.environ["KOLIBRI_API_TOKEN"] = "test_dummy_token_do_not_leak"
        try:
            self.assertEqual(kch.get_kolibri_api_token(), "test_dummy_token_do_not_leak")
            captured = {}

            class _FakeResp:
                def __enter__(self):
                    return self

                def __exit__(self, *args):
                    return False

                def read(self):
                    return json.dumps({"id": "chan001", "name": "NCERT Science", "version": 4, "language": "en"}).encode("utf-8")

            def _fake_urlopen(req, timeout=10):
                captured["auth"] = req.get_header("Authorization")
                captured["url"] = req.full_url
                return _FakeResp()

            with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen):
                meta = kch.fetch_studio_channel_metadata("chan001")

            self.assertEqual(captured["auth"], "Token test_dummy_token_do_not_leak")
            self.assertTrue(captured["url"].endswith("/api/public/v1/channels/chan001"))
            self.assertEqual(meta["name"], "NCERT Science")
        finally:
            os.environ.pop("KOLIBRI_API_TOKEN", None)


    def test_verify_gate_bridge_and_protected_branch_guard(self):
        sample = self.root / "sample.html"
        sample.write_text("<!doctype html><html><body>Hello</body></html>", encoding="utf-8")
        res = kch.run_verify_gate(sample, Path("scripts/verify-gate.mjs"))
        self.assertTrue(res["executed"])
        self.assertIn("checks", res["report"])

        generated = self.paths["hitl_dir"] / "strict_gate.html"
        kch.build_offline_bilingual_bundle(
            title="Friction (Class 8)",
            grade="Class 8",
            subject="Science",
            perseus_items=[{"question": {"content": "Force opposes motion"}}],
            html5_zip_b64=None,
            out_html_path=generated,
            sync_root=self.paths["sync_root"],
        )
        strict_res = kch.run_verify_gate(generated, Path("scripts/verify-gate.mjs"))
        self.assertTrue(strict_res["ok"], f"verify-gate failed: {strict_res}")

        for bad_branch in ("main", "master", "HEAD"):
            with self.assertRaises(ValueError):
                kch.push_approved_to_branch(Path("."), branch=bad_branch)



    def test_pwa_job_grounds_in_gurukul_sqlite_without_channel_id(self) -> None:
        paths = kch.ensure_workspace_dirs()
        sync_root = paths["sync_root"]
        op_db = sync_root / "aasha_operational.db"
        if True:
            conn = sqlite3.connect(str(op_db))
            conn.execute(
                """
                CREATE TABLE gurukul_curriculum_items (
                    item_id TEXT PRIMARY KEY, subject TEXT, grade TEXT, chapter TEXT,
                    question_en TEXT, question_hi TEXT, answer_en TEXT, answer_hi TEXT,
                    difficulty TEXT, raw_json TEXT, ingested_at TEXT
                )
                """
            )
            conn.execute(
                "INSERT INTO gurukul_curriculum_items VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    "g_1", "Science", "8", "Friction",
                    "Why do ball bearings reduce friction?",
                    "बॉल बेयरिंग घर्षण क्यों कम करते हैं?",
                    "Rolling friction is smaller than sliding friction.",
                    "लोटनिक घर्षण सर्पी घर्षण से कम होता है।",
                    "core", "{}", "2026-12-14T00:00:00Z",
                ),
            )
            conn.commit()
            conn.close()

            job_path = paths["queue_dir"] / "job_pwa_friction.json"
            job_path.write_text(
                json.dumps({"job_id": "job_pwa_friction", "topic": "Friction", "grade": 8, "source": "pwa_3plane_hub"}),
                encoding="utf-8",
            )
            res = kch.process_job(job_path, paths=paths)
            self.assertEqual(res["status"], "COMPLETED")
            bundle_rel = Path(res["result"]["bundle_path"])
            out_html = bundle_rel if bundle_rel.is_absolute() else (sync_root / bundle_rel)
            self.assertTrue(out_html.exists())
            self.assertIn("Why do ball bearings reduce friction?", out_html.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
