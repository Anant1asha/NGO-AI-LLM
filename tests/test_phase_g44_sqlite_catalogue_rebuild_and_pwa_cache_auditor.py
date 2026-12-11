"""Unit tests for Phase G44: SQLite Gzip Catalogue Rebuild & Offline PWA Cache Auditor."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from src.aasha.orchestrator.phase_g44_sqlite_catalogue_rebuild_and_pwa_cache_auditor import (
    run_phase_g44_cycle,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _copy_if_exists(src_root: Path, dst_root: Path, rel: str) -> None:
    src = src_root / rel
    dst = dst_root / rel
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)
    elif src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


class TestPhaseG44SqliteAndPwaCache(unittest.TestCase):
    def test_g44_rebuilds_sqlite_gzip_and_certifies_pwa_cache_and_hub(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            for rel in (
                "Aasha-AI/aasha-pipeline-with-master-json/config/defaults_expanded_v2.json",
                "Aasha-AI/aasha-pipeline-with-master-json/output/g3_10chapter_pack",
                "Aasha-AI/aasha-pipeline-with-master-json/output/g36_ncvet_psscive_pack",
                "Aasha-AI/aasha-pipeline-with-master-json/qa/run_qa.js",
                "vendor_cache/AVR-P310.js",
                "Aasha-AI/aasha-student-pwa/index.html",
                "Aasha-AI/aasha-student-pwa/sw.js",
                "Aasha-AI/aasha-student-pwa/src/app.js",
                "Aasha-AI/aasha-student-pwa/src/rewards.js",
                "Aasha-AI/aasha-student-pwa/src/sync.js",
                "Aasha-AI/aasha-student-pwa/public",
                "AASHA_Visual_Mass_Harvest_Phase3",
            ):
                _copy_if_exists(REPO_ROOT, tmp_root, rel)
            (tmp_root / "manifests").mkdir(parents=True, exist_ok=True)

            manifest = run_phase_g44_cycle(tmp_root)
            cat = manifest["sqlite_gzip_catalogue"]
            self.assertGreaterEqual(cat["chapters_count"], 13)
            self.assertGreaterEqual(cat["tln_nodes_count"], 39)
            self.assertGreaterEqual(cat["wm_entries_count"], 1129)
            self.assertEqual(cat["conn_entries_count"], 85)
            self.assertGreaterEqual(cat["vocabulary_rows_count"], 1190)
            self.assertTrue(cat["under_20mib"])

            hub = manifest["html5_hub_and_pwa_cache"]
            self.assertEqual(hub["swarm_state"], "CERTIFIED_CHECKPOINT")
            self.assertEqual(hub["qa_passed"], hub["qa_total"])
            self.assertGreaterEqual(hub["qa_passed"], 28)
            self.assertTrue(hub["under_20mib"])

            sw = hub["sw_cache_manifest"]
            self.assertEqual(sw["certified_html5_modules_count"], 21)
            self.assertGreaterEqual(sw["total_assets"], 26)
            self.assertTrue(sw["under_20mib_ceiling"])
            self.assertTrue((tmp_root / "manifests/PHASE_G44_SQLITE_CATALOGUE_AND_PWA_CACHE_MANIFEST.json").exists())


if __name__ == "__main__":
    unittest.main()
