"""Unit tests for Phase G32: Local Open-Source & Reusable Codebase Cache."""

import shutil
import tempfile
import unittest
from pathlib import Path

from src.aasha.orchestrator.phase_g32_local_codebase_cache import (
    LocalCodebaseCacheManager,
)


class TestPhaseG32LocalCodebaseCache(unittest.TestCase):
    def setUp(self) -> None:
        self.repo_root = Path(__file__).resolve().parents[1]

    def test_g32_01_local_codebase_cache_indexes_and_archives_assets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            for rel in (
                "AASHA_Visual_Mass_Harvest_Phase3/resources",
                "AASHA_Visual_Mass_Harvest_Phase3/tests",
                "Aasha-AI/aasha-pipeline-with-master-json/template/v5-engine-template.html",
                "Aasha-AI/aasha-pipeline-with-master-json/config/defaults_expanded_v2.json",
                "Aasha-AI/aasha-pipeline-with-master-json/src/aasha/synthesis/code_synthesizer.py",
                "Aasha-AI/aasha-pipeline-with-master-json/src/aasha/plugins/bundler.py",
                "Aasha-AI/aasha-student-pwa/src/sync.js",
                "Aasha-AI/server/server.js",
            ):
                src = self.repo_root / rel
                dst = tmp_root / rel
                if src.is_dir():
                    shutil.copytree(src, dst, dirs_exist_ok=True)
                elif src.is_file():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)

            mgr = LocalCodebaseCacheManager(tmp_root)
            res = mgr.build_and_export_local_cache()

            state_dir = tmp_root / "docs" / "archive" / "state"
            self.assertGreaterEqual(res["total_cached_assets"], 48)  # 21 AVR HTML + 21 AVR JS + 6 core assets
            self.assertTrue((state_dir / "aasha_codebase_cache_pack.tar.gz").is_file())
            self.assertTrue((state_dir / "CODEBASE_CACHE_INDEX.json").is_file())

            avr_hits = mgr.query_by_tag("avr")
            self.assertGreaterEqual(len(avr_hits), 42)
            lle_hits = mgr.query_by_tag("dictionary")
            self.assertGreaterEqual(len(lle_hits), 1)


if __name__ == "__main__":
    unittest.main()
