"""Unit tests for Phase A Unified Asset & Curriculum DB and compiler registry hook."""
from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

from aasha.orchestrator.unified_asset_registry import query_matching_assets
from build_unified_asset_db import build_unified_asset_db


class TestUnifiedAssetDb(unittest.TestCase):
    def test_builds_unified_db_and_matches_widgets_oss_and_csv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            db_path = tmp_path / "unified.db"
            receipt_path = tmp_path / "receipt.json"
            csv_dir = tmp_path / "csvs"
            csv_dir.mkdir()
            with (csv_dir / "math_simulation_dataset.csv").open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=["topic", "board", "subject", "description"])
                w.writeheader()
                w.writerow({
                    "topic": "Fraction Strip Equivalence",
                    "board": "NCERT",
                    "subject": "math",
                    "description": "Visual bar simulation for comparing fractions",
                })

            receipt = build_unified_asset_db(
                repo_root=REPO_ROOT,
                db_path=db_path,
                receipt_path=receipt_path,
                csv_dir=csv_dir,
            )
            self.assertTrue(db_path.exists())
            self.assertTrue(receipt_path.exists())
            self.assertFalse(receipt["live_db_synced_to_drive"])
            self.assertGreaterEqual(receipt["source_counts"].get("avr_offline_widgets", 0), 21)
            self.assertGreaterEqual(receipt["source_counts"].get("csv:math_simulation_dataset.csv", 0), 1)
            self.assertGreaterEqual(receipt["total_unique_assets"], 22)

            # Query offline AVR widget
            hits = query_matching_assets(
                "fraction bar equivalence",
                asset_types=["offline_widget", "dataset_row"],
                limit=5,
                db_path=db_path,
            )
            self.assertTrue(hits)
            # Returned metadata contains no raw external URLs
            serialized = json.dumps(hits)
            self.assertNotIn("http://", serialized)
            self.assertNotIn("https://", serialized)

            # Query OSS game mechanics / sims if present
            if receipt["by_asset_type"].get("oss_repo", 0) > 0:
                oss_hits = query_matching_assets(
                    "phaser simulation three",
                    asset_types=["oss_repo"],
                    limit=5,
                    db_path=db_path,
                )
                self.assertTrue(oss_hits)

    def test_missing_db_returns_empty_list(self) -> None:
        self.assertEqual(
            query_matching_assets("force", db_path=Path("/tmp/does_not_exist_aasha.db")),
            [],
        )


if __name__ == "__main__":
    unittest.main()
