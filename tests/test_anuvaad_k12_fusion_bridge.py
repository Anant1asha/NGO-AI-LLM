import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from aasha.orchestrator.anuvaad_k12_fusion_bridge import (
    build_k12_fusion_plan_and_prototype,
    fuse_multi_widget_plan,
    load_anuvaad_k12_index,
)


class TestAnuvaadK12FusionBridge(unittest.TestCase):
    def test_anuvaad_index_covers_all_grades_1_to_12(self) -> None:
        idx = load_anuvaad_k12_index(REPO_ROOT / "data" / "k12_resource_registry.sqlite3")
        self.assertEqual(idx["grades_covered"], list(range(1, 13)))
        self.assertEqual(idx["bilingual_en_hi_grades"], list(range(1, 13)))
        self.assertEqual(idx["total_assets"], 107)

    def test_multi_widget_fusion_selects_multiple_avr_and_mech(self) -> None:
        plan = fuse_multi_widget_plan(
            topic="Electric Circuit, Heat Particles and Spring Force",
            subject="science",
            text="A circuit has voltage, current, switch, bulb, heat particles, and a spring.",
            repo_root=REPO_ROOT,
            max_avr=3,
            max_mech=2,
        )
        self.assertGreaterEqual(len(plan["avr_ids"]), 2)
        self.assertIn("AVR-P314", plan["avr_ids"])
        self.assertGreaterEqual(len(plan["mechanic_ids"]), 1)

    def test_build_k12_fusion_plan_and_offline_prototype(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "fusion_out"
            manifest = build_k12_fusion_plan_and_prototype(
                repo_root=REPO_ROOT,
                output_dir=out_dir,
            )
            proto = manifest["prototype"]
            self.assertTrue(proto["ok"], f"Expected ok=True, got {proto}")
            self.assertTrue(proto["under_20mib"])
            self.assertTrue(proto["zero_external_urls"])
            self.assertEqual(manifest["release_gate"], "PENDING_REVIEW")
            self.assertEqual(len(manifest["grade_fusion_matrix"]), 12)
            fused_html = Path(proto["fused_arena_html"]).read_text(encoding="utf-8")
            self.assertIn("window.AASHA_MULTI_WIDGET_FUSION", fused_html)
            self.assertIn("aasha-multi-widget-dock", fused_html)
            self.assertTrue(Path(manifest["manifest_path"]).is_file())


if __name__ == "__main__":
    unittest.main()
