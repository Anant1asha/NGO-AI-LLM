"""Unit tests for empirical HTML5 prototype benchmark rubric and scorer."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from aasha.benchmark.html_benchmark_rubric import (
    DEFAULT_RUBRIC_PATH,
    build_rubric_from_files,
    compare_directory,
    compare_html_against_rubric,
    extract_html_metrics,
    load_rubric,
    score_html_metrics,
)

GOLD_SAMPLE = """<!doctype html>
<html lang="en">
<head>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Gold Sample</title>
<style>
:root{--bg:#111;--fg:#fff;--acc:#0f0;--c1:#1;--c2:#2;--c3:#3;--c4:#4;--c5:#5;--c6:#6;}
@keyframes pulse{0%{opacity:.5}100%{opacity:1}}
@media(max-width:600px){body{padding:8px}}
</style>
</head>
<body>
<canvas id="sim"></canvas><canvas id="hud"></canvas><svg></svg>
<button onclick="go()">1</button><button onclick="go()">2</button>
<button onclick="go()">3</button><button onclick="go()">4</button>
<button onclick="go()">5</button><input type="range"/>
<p>""" + ("अध्ययन " * 900) + """</p>
<script>
const ctx = new AudioContext();
function toggleLang(){}
// quiz assessment score streak mastery hint feedback misconception level round
localStorage.setItem('k','v');
document.addEventListener('click', ()=>{});
document.addEventListener('input', ()=>{});
document.addEventListener('keydown', ()=>{});
""" + ("document.addEventListener('x',()=>{});\n" * 16) + """
</script>
</body>
</html>
"""

BAD_EXT_SAMPLE = """<!doctype html>
<html><head><title>Bad</title></head>
<body><script src="https://cdn.example.com/evil.js"></script><p>Plain</p></body></html>
"""


class TestHtmlBenchmarkRubric(unittest.TestCase):
    def test_default_rubric_exists_and_has_at_least_10_benchmarks(self) -> None:
        self.assertTrue(DEFAULT_RUBRIC_PATH.exists())
        rubric = load_rubric()
        self.assertGreaterEqual(rubric["benchmark_count"], 10)
        self.assertEqual(rubric["minimum_bar"]["ext_asset_refs_max"], 0)

    def test_gold_sample_passes_and_scores_high(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "gold.html"
            p.write_text(GOLD_SAMPLE, encoding="utf-8")
            result = compare_html_against_rubric(p)
            self.assertTrue(result["hard_gate_pass"])
            self.assertGreaterEqual(result["score"], 85)
            self.assertEqual(result["verdict"], "ABOVE_BENCHMARK")

    def test_external_url_and_missing_viewport_fail_hard_gate(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.html"
            p.write_text(BAD_EXT_SAMPLE, encoding="utf-8")
            result = compare_html_against_rubric(p)
            self.assertFalse(result["hard_gate_pass"])
            self.assertEqual(result["verdict"], "FAIL_HARD_GATE")
            self.assertIn("remove_external_asset_refs", result["gaps"])
            self.assertIn("add_mobile_viewport_meta", result["gaps"])

    def test_build_rubric_and_compare_directory(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p1 = Path(td) / "a.html"
            p2 = Path(td) / "b.html"
            p1.write_text(GOLD_SAMPLE, encoding="utf-8")
            p2.write_text(BAD_EXT_SAMPLE, encoding="utf-8")
            rubric = build_rubric_from_files([p1, p2], source_label="unit_test")
            self.assertEqual(rubric["benchmark_count"], 2)
            rpath = Path(td) / "rubric.json"
            rpath.write_text(json.dumps(rubric), encoding="utf-8")
            report = compare_directory(td, rubric_path=rpath)
            self.assertEqual(report["files_evaluated"], 2)
            self.assertEqual(report["verdict_counts"]["FAIL_HARD_GATE"], 1)



    def test_competitor_benchmarks_and_deep_evaluator(self) -> None:
        from aasha.benchmark.html_benchmark_rubric import (
            COMPETITOR_BENCHMARK_PROFILES,
            evaluate_deep_competitor_dimensions,
        )

        self.assertGreaterEqual(len(COMPETITOR_BENCHMARK_PROFILES), 5)
        for key in ("khan_academy", "phet_simulations", "physics_wallah", "diksha_epathshala", "youtube_visual_stem"):
            self.assertIn(key, COMPETITOR_BENCHMARK_PROFILES)

        rubric = load_rubric()
        self.assertIn("competitor_benchmarks", rubric)

        with tempfile.TemporaryDirectory() as td:
            p_gold = Path(td) / "gold_deep.html"
            p_gold.write_text(GOLD_SAMPLE, encoding="utf-8")
            deep = evaluate_deep_competitor_dimensions(p_gold)
            self.assertTrue(deep["under_20mib"])
            self.assertEqual(deep["ext_urls"], 0)
            self.assertIn("khan_academy", deep["vs_competitors"])
            self.assertNotIn("NO_TEXTBOOK_FIGURES", deep["defects"])
            self.assertNotIn("NO_CONCEPT_VISUALS", deep["defects"])
            self.assertGreaterEqual(deep["features"]["concept_visual_units"], 3)

if __name__ == "__main__":
    unittest.main()
