import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts import colab_kaggle_dispatch as ckd
from scripts import reconcile_windows_mirror as rwm


class TestReconcileWindowsMirrorAndKaggleFlow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_verify_offline_bundle_blocks_css_url_and_oversize_but_allows_svg_xmlns(self):
        good = self.root / "good.html"
        good.write_text(
            '<!doctype html><html><body><svg xmlns="http://www.w3.org/2000/svg"></svg></body></html>',
            encoding="utf-8",
        )
        ok, reason = rwm.verify_offline_bundle(good)
        self.assertTrue(ok, reason)

        bad_css = self.root / "bad_css.html"
        bad_css.write_text(
            "<style>body{background:url(https://evil.example/bg.png)}</style>",
            encoding="utf-8",
        )
        ok_css, reason_css = rwm.verify_offline_bundle(bad_css)
        self.assertFalse(ok_css)
        self.assertIn("UNSUPERVISED_EXTERNAL_URL_DETECTED", reason_css)

        big = self.root / "big.html"
        big.write_bytes(b"A" * (rwm.MAX_BUNDLE_BYTES + 10))
        ok_big, reason_big = rwm.verify_offline_bundle(big)
        self.assertFalse(ok_big)
        self.assertIn("BUNDLE_SIZE_EXCEEDED", reason_big)

    def test_reconcile_workspace_promotes_valid_cleans_ini_and_updates_sqlite(self):
        approved = self.root / "APPROVED_RELEASES"
        approved.mkdir(parents=True)
        (approved / "desktop.ini").write_text("[.ShellClassInfo]", encoding="utf-8")
        (approved / "valid_c8_friction.html").write_text(
            "<!doctype html><html><body>Offline Friction</body></html>", encoding="utf-8"
        )
        (approved / "blocked_c8.html").write_text(
            "<script>window.open('http://bad.example')</script>", encoding="utf-8"
        )

        summary = rwm.reconcile_workspace(self.root)
        self.assertEqual(summary["promoted_count"], 1)
        self.assertEqual(summary["blocked_count"], 1)
        self.assertFalse((approved / "desktop.ini").exists())
        self.assertTrue((self.root / "dist" / "verified_offline_modules" / "valid_c8_friction.html").exists())
        self.assertFalse((self.root / "dist" / "verified_offline_modules" / "blocked_c8.html").exists())

        conn = sqlite3.connect(self.root / "aasha_operational.db")
        rows = conn.execute("SELECT bundle_name, source_worker FROM offline_module_releases").fetchall()
        conn.close()
        self.assertEqual(rows, [("valid_c8_friction.html", "kaggle-t4x2-drive-mirror")])

    def test_colab_kaggle_dispatch_uses_space_in_other_computers_and_excludes_bloat(self):
        self.assertEqual(ckd.DEFAULT_DRIVE_WORKSPACE, "/content/drive/Other computers/My Laptop/NGO AI LLM")
        ws = self.root / "ws"
        (ws / "scripts").mkdir(parents=True)
        (ws / "scripts" / "keep.py").write_text("print(1)", encoding="utf-8")
        (ws / "APPROVED_RELEASES").mkdir(parents=True)
        (ws / "APPROVED_RELEASES" / "huge.html").write_text("ignore me", encoding="utf-8")
        (ws / "adapted_assets").mkdir(parents=True)
        (ws / "kaggle_queue").mkdir(parents=True)

        ds_stage = ckd.stage_lean_kaggle_dataset(ws, self.root / "ds_stage")
        self.assertTrue((ds_stage / "aasha_repo.zip").exists())
        self.assertTrue((ds_stage / "dataset-metadata.json").exists())
        (ws / "kaggle_queue" / "job_1.json").write_text("{}", encoding="utf-8")
        summary = ckd.reconcile_3plane_loop_state(ws)
        self.assertEqual(summary["pending_kaggle_jobs"], 1)
        self.assertTrue(summary["git_sync_pending_local_pc"])

    def test_n8n_laptop_mirror_workflow_hardening(self):
        wf = json.loads(Path("automation/n8n/aasha_laptop_mirror_kaggle_hitl.json").read_text(encoding="utf-8"))
        names = {n["name"] for n in wf["nodes"]}
        for req in ("Is Valid /gpubuild?", "Send Usage Help", "Filter HTML Bundles", "Answer Callback Query"):
            self.assertIn(req, names)


if __name__ == "__main__":
    unittest.main()
