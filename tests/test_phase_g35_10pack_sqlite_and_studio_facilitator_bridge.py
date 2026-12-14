"""Unit tests for Phase G35: 10-Pack Dual-Output SQLite Catalogue & Facilitator Bridge."""

import shutil
import tempfile
import unittest
from pathlib import Path

from src.aasha.orchestrator.phase_g35_10pack_sqlite_and_studio_facilitator_bridge import (
    run_phase_g35_cycle,
)


def _copy_if_exists(src_root: Path, dst_root: Path, rel: str) -> None:
    src = src_root / rel
    dst = dst_root / rel
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)
    elif src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


class TestPhaseG35TenPackSQLiteAndFacilitatorBridge(unittest.TestCase):
    def setUp(self) -> None:
        self.repo_root = Path(__file__).resolve().parents[1]

    def test_g35_01_10pack_sqlite_export_and_facilitator_bridge_certified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            for rel in (
                "Aasha-AI/aasha-pipeline-with-master-json/src/aasha/assemble/sqlite_exporter.py",
                "Aasha-AI/aasha-pipeline-with-master-json/config/defaults_expanded_v2.json",
                "Aasha-AI/aasha-pipeline-with-master-json/output/g3_10chapter_pack",
                "Aasha-AI/aasha-pipeline-with-master-json/qa/run_qa.js",
                "Aasha-AI/aasha-student-pwa/src",
                "vendor_cache/AVR-P320.js",
                "AASHA_Visual_Mass_Harvest_Phase3",
                "aasha_operational.db",
            ):
                _copy_if_exists(self.repo_root, tmp_root, rel)
            (tmp_root / "manifests").mkdir(parents=True, exist_ok=True)

            manifest = run_phase_g35_cycle(tmp_root)

        sq = manifest["sqlite_10pack_catalogue"]
        self.assertEqual(sq["chapters_exported"], 10)
        self.assertEqual(sq["tln_nodes_exported"], 30)
        self.assertGreaterEqual(sq["wm_vocabulary_exported"], 1129)
        self.assertTrue(sq["under_20mib_ceiling"])

        br = manifest["facilitator_bridge"]
        self.assertEqual(br["hotspotClusters"], 2)
        self.assertTrue(br["dashboardValid"])
        self.assertTrue(br["flashcardValid"])
        self.assertTrue(br["signedPackValid"])

        hub = manifest["html5_hub"]
        self.assertEqual(hub["swarm_state"], "CERTIFIED_CHECKPOINT")
        self.assertEqual(hub["qa_passed"], hub["qa_total"])
        self.assertGreaterEqual(hub["qa_total"], 28)
        self.assertTrue(hub["under_20mib"])


if __name__ == "__main__":
    unittest.main()
