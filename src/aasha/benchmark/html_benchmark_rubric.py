"""Empirical HTML5 Prototype Benchmark Rubric & Auto-Comparison Scorer.

Extracts structural, offline-safety, bilingual (EN+HI), visual simulation,
interactivity, pedagogy/assessment, and audio/game-loop signals from the
gold-standard Drive prototype cohort (`HTML prototype learning`), saves a
versioned rubric JSON, and scores compiled HTML5 chapters against it.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import statistics
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MAX_OFFLINE_HTML_BYTES = 20 * 1024 * 1024  # 20 MiB hard cap

_EXT_ASSET_RE = re.compile(
    r"""(?:src|href|fetch\()\s*[=('"]+\s*https?://[^\s'">)]+""",
    re.IGNORECASE,
)
_SCRIPT_RE = re.compile(r"<script\b", re.IGNORECASE)
_STYLE_RE = re.compile(r"<style\b", re.IGNORECASE)
_CSS_VAR_RE = re.compile(r"--[a-z0-9_-]+\s*:", re.IGNORECASE)
_KEYFRAMES_RE = re.compile(r"@keyframes\b", re.IGNORECASE)
_MEDIA_QUERY_RE = re.compile(r"@media\b", re.IGNORECASE)
_CANVAS_RE = re.compile(r"<canvas\b", re.IGNORECASE)
_SVG_RE = re.compile(r"<svg\b", re.IGNORECASE)
_AUDIO_TTS_RE = re.compile(
    r"audiocontext|webkitaudiocontext|speechsynthesis|createoscillator",
    re.IGNORECASE,
)
_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_BUTTON_RE = re.compile(r"<button\b", re.IGNORECASE)
_INPUT_RE = re.compile(r"<(?:input|select|textarea)\b", re.IGNORECASE)
_EVENT_RE = re.compile(
    r"addeventlistener|onclick=|oninput=|onchange=|onkeydown=|ontouchstart=",
    re.IGNORECASE,
)
_QUIZ_ASSESS_RE = re.compile(
    r"quiz|assessment|score|correct|wrong|streak|mastery|xp|coin",
    re.IGNORECASE,
)
_HINT_FEEDBACK_RE = re.compile(
    r"hint|feedback|explanation|misconception|remediat",
    re.IGNORECASE,
)
_BILINGUAL_UX_RE = re.compile(
    r"toggle.*lang|data-hi|hindi|bilingual|lle|tap.*word|glossary|devanagari",
    re.IGNORECASE,
)
_GAME_LOOP_RE = re.compile(
    r"requestanimationframe|setinterval|gameloop|level|round|combo|hp|lives|wicket|runner|arena|tycoon",
    re.IGNORECASE,
)
_STATE_PERSIST_RE = re.compile(r"localstorage|sessionstorage", re.IGNORECASE)
_VIEWPORT_RE = re.compile(r"""name\s*=\s*["']viewport["']""", re.IGNORECASE)
_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)

DEFAULT_RUBRIC_PATH = (
    Path(__file__).resolve().parents[3] / "data" / "html_benchmark_rubric_v1.json"
)


def extract_html_metrics(path: str | Path) -> dict[str, Any]:
    """Extract objective metrics from a single HTML5 prototype file."""
    file_path = Path(path)
    raw = file_path.read_text(encoding="utf-8", errors="replace")
    size_bytes = file_path.stat().st_size
    title_match = _TITLE_RE.search(raw)
    title = re.sub(r"\s+", " ", title_match.group(1)).strip()[:80] if title_match else ""
    return {
        "file": file_path.name,
        "title": title,
        "size_bytes": size_bytes,
        "size_kb": round(size_bytes / 1024.0, 1),
        "lines": raw.count("\n") + 1,
        "ext_asset_refs": len(_EXT_ASSET_RE.findall(raw)),
        "scripts": len(_SCRIPT_RE.findall(raw)),
        "styles": len(_STYLE_RE.findall(raw)),
        "css_vars": len(_CSS_VAR_RE.findall(raw)),
        "keyframes": len(_KEYFRAMES_RE.findall(raw)),
        "media_queries": len(_MEDIA_QUERY_RE.findall(raw)),
        "canvas": len(_CANVAS_RE.findall(raw)),
        "svgs": len(_SVG_RE.findall(raw)),
        "audio_tts": len(_AUDIO_TTS_RE.findall(raw)),
        "deva_chars": len(_DEVANAGARI_RE.findall(raw)),
        "buttons": len(_BUTTON_RE.findall(raw)),
        "inputs": len(_INPUT_RE.findall(raw)),
        "events": len(_EVENT_RE.findall(raw)),
        "quiz_assess": bool(_QUIZ_ASSESS_RE.search(raw)),
        "hint_feedback": bool(_HINT_FEEDBACK_RE.search(raw)),
        "bilingual_ux": bool(_BILINGUAL_UX_RE.search(raw)),
        "game_loop": bool(_GAME_LOOP_RE.search(raw)),
        "state_persist": bool(_STATE_PERSIST_RE.search(raw)),
        "viewport": bool(_VIEWPORT_RE.search(raw)),
    }


def score_html_metrics(metrics: dict[str, Any]) -> dict[str, Any]:
    """Score extracted metrics on a 0-100 scale with hard offline-safety gates."""
    hard_failures: list[str] = []
    gaps: list[str] = []

    # 1. Offline Safety & Size Cap (15 pts + hard gates)
    offline_pts = 0
    if metrics["ext_asset_refs"] == 0:
        offline_pts += 8
    else:
        hard_failures.append(f"external_asset_refs={metrics['ext_asset_refs']}")
        gaps.append("remove_external_asset_refs")

    if metrics["size_bytes"] <= MAX_OFFLINE_HTML_BYTES:
        offline_pts += 4
    else:
        hard_failures.append(f"exceeds_20mib_cap={metrics['size_kb']}KB")
        gaps.append("reduce_html_below_20mib")

    if metrics["viewport"]:
        offline_pts += 3
    else:
        hard_failures.append("missing_mobile_viewport")
        gaps.append("add_mobile_viewport_meta")

    # 2. Bilingual EN+HI Depth (20 pts)
    deva = metrics["deva_chars"]
    if deva >= 5000:
        bilingual_pts = 14
    elif deva >= 1500:
        bilingual_pts = 11
    elif deva >= 300:
        bilingual_pts = 6
        gaps.append("increase_devanagari_depth")
    elif deva > 0:
        bilingual_pts = 3
        gaps.append("increase_devanagari_depth")
    else:
        bilingual_pts = 0
        gaps.append("missing_devanagari_content")

    if metrics["bilingual_ux"]:
        bilingual_pts += 6
    else:
        gaps.append("add_bilingual_toggle_or_glossary")

    # 3. Interactive Visuals & Simulations (15 pts)
    visual_units = metrics["canvas"] * 2 + metrics["svgs"]
    if visual_units >= 4:
        visual_pts = 15
    elif visual_units >= 2:
        visual_pts = 12
    elif visual_units == 1:
        visual_pts = 8
        gaps.append("add_more_canvas_or_svg_sims")
    else:
        visual_pts = 0
        gaps.append("no_canvas_or_svg_sim")

    # 4. Theme & Visual Polish (10 pts)
    theme_pts = 0
    if metrics["css_vars"] >= 8:
        theme_pts += 5
    elif metrics["css_vars"] >= 3:
        theme_pts += 3
        gaps.append("expand_css_theme_tokens")
    else:
        gaps.append("missing_css_theme_tokens")
    if metrics["keyframes"] >= 1:
        theme_pts += 3
    else:
        gaps.append("add_keyframe_micro_animations")
    if metrics["media_queries"] >= 1 or metrics["viewport"]:
        theme_pts += 2

    # 5. Interactivity Density (15 pts)
    ctrl_score = 0
    if metrics["events"] >= 20:
        ctrl_score += 8
    elif metrics["events"] >= 10:
        ctrl_score += 5
    elif metrics["events"] >= 3:
        ctrl_score += 3
        gaps.append("low_event_handler_density")
    else:
        gaps.append("very_low_interactivity")

    if metrics["buttons"] >= 5:
        ctrl_score += 4
    elif metrics["buttons"] >= 2:
        ctrl_score += 2
        gaps.append("add_more_interactive_controls")
    else:
        gaps.append("missing_buttons")

    if metrics["inputs"] >= 1:
        ctrl_score += 3
    elif metrics["buttons"] >= 6:
        ctrl_score += 1  # arcade/arena style relies on buttons/keys

    # 6. Pedagogy, Assessment & Fail-Closed Feedback (15 pts)
    pedagogy_pts = 0
    if metrics["quiz_assess"]:
        pedagogy_pts += 8
    else:
        gaps.append("missing_quiz_or_assessment_hooks")
    if metrics["hint_feedback"]:
        pedagogy_pts += 7
    else:
        gaps.append("missing_hint_or_feedback_hooks")

    # 7. Audio / TTS & Game-Loop Engagement (10 pts)
    engage_pts = 0
    if metrics["audio_tts"] >= 4:
        engage_pts += 5
    elif metrics["audio_tts"] >= 1:
        engage_pts += 3
    else:
        gaps.append("missing_audio_tts")

    if metrics["game_loop"]:
        engage_pts += 3
    else:
        gaps.append("missing_game_loop_or_progression")

    if metrics["state_persist"]:
        engage_pts += 2
    else:
        gaps.append("add_localstorage_progress_persist")

    total = (
        offline_pts
        + bilingual_pts
        + visual_pts
        + theme_pts
        + ctrl_score
        + pedagogy_pts
        + engage_pts
    )
    return {
        "file": metrics["file"],
        "title": metrics["title"],
        "score": total,
        "max_score": 100,
        "breakdown": {
            "offline_safety": offline_pts,
            "bilingual_depth": bilingual_pts,
            "interactive_visuals": visual_pts,
            "theme_polish": theme_pts,
            "interactivity_density": ctrl_score,
            "pedagogy_assessment": pedagogy_pts,
            "audio_game_engagement": engage_pts,
        },
        "hard_gate_pass": len(hard_failures) == 0,
        "hard_failures": hard_failures,
        "gaps": gaps,
        "metrics": metrics,
    }


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    idx = (len(sorted_vals) - 1) * pct
    lo = int(idx)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = idx - lo
    return round(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac, 2)


def build_rubric_from_files(paths: list[str | Path], source_label: str = "drive_html_prototype_learning") -> dict[str, Any]:
    """Extract and summarize a benchmark rubric JSON from >= 1 HTML files."""
    if not paths:
        raise ValueError("build_rubric_from_files requires at least one HTML file")
    scored = [score_html_metrics(extract_html_metrics(p)) for p in sorted(paths, key=lambda x: str(x))]
    scores = sorted(float(s["score"]) for s in scored)
    deva_vals = sorted(float(s["metrics"]["deva_chars"]) for s in scored)
    event_vals = sorted(float(s["metrics"]["events"]) for s in scored)
    size_vals = sorted(float(s["metrics"]["size_kb"]) for s in scored)

    return {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_label": source_label,
        "benchmark_count": len(scored),
        "minimum_bar": {
            "min_composite_score": 70,
            "stretch_score_p75": max(80.0, _percentile(scores, 0.75)),
            "ext_asset_refs_max": 0,
            "max_html_bytes": MAX_OFFLINE_HTML_BYTES,
            "require_mobile_viewport": True,
            "require_quiz_or_assessment": True,
            "require_hint_or_feedback": True,
            "recommended_min_devanagari_chars": 1500,
        },
        "cohort_stats": {
            "score_min": scores[0],
            "score_p25": _percentile(scores, 0.25),
            "score_median": round(statistics.median(scores), 2),
            "score_p75": _percentile(scores, 0.75),
            "score_max": scores[-1],
            "deva_chars_median": round(statistics.median(deva_vals), 1),
            "events_median": round(statistics.median(event_vals), 1),
            "size_kb_median": round(statistics.median(size_vals), 1),
            "offline_zero_ext_rate": round(
                sum(1 for s in scored if s["metrics"]["ext_asset_refs"] == 0) / len(scored),
                3,
            ),
            "audio_tts_rate": round(
                sum(1 for s in scored if s["metrics"]["audio_tts"] > 0) / len(scored),
                3,
            ),
            "canvas_or_svg_rate": round(
                sum(1 for s in scored if (s["metrics"]["canvas"] + s["metrics"]["svgs"]) > 0) / len(scored),
                3,
            ),
        },
        "benchmarks": [
            {
                "file": s["file"],
                "title": s["title"],
                "score": s["score"],
                "hard_gate_pass": s["hard_gate_pass"],
                "size_kb": s["metrics"]["size_kb"],
                "deva_chars": s["metrics"]["deva_chars"],
                "canvas": s["metrics"]["canvas"],
                "svgs": s["metrics"]["svgs"],
                "events": s["metrics"]["events"],
                "audio_tts": s["metrics"]["audio_tts"],
                "breakdown": s["breakdown"],
            }
            for s in scored
        ],
    }


def load_rubric(rubric_path: str | Path | None = None) -> dict[str, Any]:
    path = Path(rubric_path) if rubric_path else DEFAULT_RUBRIC_PATH
    return json.loads(path.read_text(encoding="utf-8"))


def compare_html_against_rubric(
    html_path: str | Path,
    rubric: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Score a candidate HTML5 file and assign a verdict vs. the Drive benchmark cohort."""
    active_rubric = rubric or load_rubric()
    result = score_html_metrics(extract_html_metrics(html_path))
    min_score = float(active_rubric["minimum_bar"]["min_composite_score"])
    p75_score = float(active_rubric["cohort_stats"]["score_p75"])
    median_score = float(active_rubric["cohort_stats"]["score_median"])

    if not result["hard_gate_pass"]:
        verdict = "FAIL_HARD_GATE"
    elif result["score"] >= max(85.0, p75_score):
        verdict = "ABOVE_BENCHMARK"
    elif result["score"] >= min_score:
        verdict = "MEETS_MINIMUM_BAR"
    else:
        verdict = "BELOW_MINIMUM_BAR"

    result["verdict"] = verdict
    result["delta_vs_median"] = round(result["score"] - median_score, 2)
    result["delta_vs_min_bar"] = round(result["score"] - min_score, 2)
    result["rubric_benchmark_count"] = active_rubric.get("benchmark_count", 0)
    return result


def compare_directory(
    target_dir: str | Path,
    rubric_path: str | Path | None = None,
    pattern: str = "*.html",
) -> dict[str, Any]:
    """Compare all HTML files under target_dir (recursive) against the rubric."""
    rubric = load_rubric(rubric_path)
    root = Path(target_dir)
    html_files = sorted(p for p in root.rglob(pattern) if p.is_file())
    results = [compare_html_against_rubric(p, rubric) for p in html_files]
    verdict_counts: dict[str, int] = {}
    for r in results:
        verdict_counts[r["verdict"]] = verdict_counts.get(r["verdict"], 0) + 1
    avg_score = round(
        sum(r["score"] for r in results) / len(results), 2
    ) if results else 0.0
    return {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "target_dir": str(root),
        "rubric_source": rubric.get("source_label", "unknown"),
        "rubric_benchmark_count": rubric.get("benchmark_count", 0),
        "rubric_median_score": rubric["cohort_stats"]["score_median"],
        "files_evaluated": len(results),
        "average_score": avg_score,
        "verdict_counts": verdict_counts,
        "results": results,
    }



COMPETITOR_BENCHMARK_PROFILES: dict[str, dict[str, Any]] = {
    "khan_academy": {
        "name": "Khan Academy",
        "category": "adaptive_mastery_platform",
        "scores": {
            "offline_self_contained": 20,
            "bilingual_lle": 45,
            "interactive_sims": 65,
            "visual_motion_polish": 75,
            "gamified_assessment": 92,
            "accessibility_mobile": 90,
        },
        "composite": 64.5,
        "strengths": ["adaptive_practice_bank", "mastery_graph", "progressive_hints"],
        "gaps_vs_aasha": ["requires_internet", "no_word_level_lle_tap_reveal"],
    },
    "phet_simulations": {
        "name": "PhET Interactive Simulations",
        "category": "stem_simulation_lab",
        "scores": {
            "offline_self_contained": 85,
            "bilingual_lle": 40,
            "interactive_sims": 96,
            "visual_motion_polish": 88,
            "gamified_assessment": 20,
            "accessibility_mobile": 85,
        },
        "composite": 69.0,
        "strengths": ["deep_physics_math_sims", "offline_html5_export"],
        "gaps_vs_aasha": ["no_teas_assessment", "no_textbook_tln_alignment", "no_lle_tap_layer"],
    },
    "physics_wallah": {
        "name": "Physics Wallah (PW)",
        "category": "indian_k12_video_testprep",
        "scores": {
            "offline_self_contained": 25,
            "bilingual_lle": 65,
            "interactive_sims": 40,
            "visual_motion_polish": 85,
            "gamified_assessment": 75,
            "accessibility_mobile": 85,
        },
        "composite": 62.5,
        "strengths": ["hinglish_teacher_energy", "board_exam_focus"],
        "gaps_vs_aasha": ["video_bandwidth_heavy", "no_offline_single_html", "no_interactive_sims"],
    },
    "diksha_epathshala": {
        "name": "DIKSHA / ePathshala",
        "category": "official_ncert_portal",
        "scores": {
            "offline_self_contained": 55,
            "bilingual_lle": 35,
            "interactive_sims": 30,
            "visual_motion_polish": 45,
            "gamified_assessment": 45,
            "accessibility_mobile": 70,
        },
        "composite": 46.7,
        "strengths": ["official_ncert_pdf_diagrams", "broad_state_board_catalog"],
        "gaps_vs_aasha": ["static_pdfs", "no_lle_tap_reveal", "no_gamified_teas"],
    },
    "youtube_visual_stem": {
        "name": "Visually-Rich YouTube (3Blue1Brown / Kurzgesagt)",
        "category": "visual_storytelling_video",
        "scores": {
            "offline_self_contained": 10,
            "bilingual_lle": 30,
            "interactive_sims": 15,
            "visual_motion_polish": 98,
            "gamified_assessment": 10,
            "accessibility_mobile": 80,
        },
        "composite": 40.5,
        "strengths": ["high_motion_storytelling", "conceptual_visual_clarity"],
        "gaps_vs_aasha": ["passive_video_only", "zero_interactivity", "zero_assessment", "online_only"],
    },
}


def evaluate_deep_competitor_dimensions(html_path: str | Path) -> dict[str, Any]:
    """Measure deep AASHA special features & compare against 5 competitor benchmark profiles."""
    path = Path(html_path)
    raw = path.read_bytes()
    size_bytes = len(raw)
    text = raw.decode("utf-8", errors="ignore")

    ext_urls = len(re.findall(r'(?:src|href)\s*=\s*["\']https?://', text, re.I))
    has_outbox = "AASHA_CUSTOM_PDF_OUTBOX" in text
    has_lle_tap = ("aasha-word-panel" in text) or ("showWord" in text)
    has_hi_toggle = ("aasha-learn-lle-v6" in text) or ("toggleLang" in text) or ("aasha:wm_tap" in text)
    has_tts = "speechSynthesis" in text
    hi_tokens = len(re.findall(r"[\u0900-\u097F]+", text))

    canvas_count = len(re.findall(r"<canvas\b", text, re.I))
    svg_count = len(re.findall(r"<svg\b", text, re.I))
    has_sim_canvas = "aasha-chapter-sim-canvas" in text
    has_multi_avr = "aasha-multi-widget-dock" in text
    avr_cards = len(re.findall(r'class="aasha-mw-card"', text))

    keyframes_count = len(re.findall(r"@keyframes\b", text, re.I))
    figure_count = len(re.findall(r"<figure\b", text, re.I))
    has_webaudio = ("AudioContext" in text) or ("webkitAudioContext" in text)

    has_cricket_playable = ("aasha-mw-panel-cricket" in text) and ("cricket_v2" in text)
    has_tln = "AASHA_TLN" in text
    has_teas = ("aasha:teas" in text) or ("TEAS" in text)
    has_hints = "hint" in text.lower()
    has_viewport = 'name="viewport"' in text.lower() or "name='viewport'" in text.lower()
    has_media_query = "@media" in text

    offline_score = (
        (50 if ext_urls == 0 else 0)
        + (30 if size_bytes < MAX_OFFLINE_HTML_BYTES else 0)
        + (20 if has_outbox else 0)
    )
    bilingual_score = (
        (35 if has_lle_tap else 0)
        + (25 if has_hi_toggle else 0)
        + (20 if has_tts else 0)
        + (20 if hi_tokens >= 200 else (10 if hi_tokens >= 30 else 0))
    )
    sims_score = min(
        100,
        (25 if has_sim_canvas else 0)
        + (25 if has_multi_avr else 0)
        + min(25, canvas_count * 7)
        + min(25, (svg_count + avr_cards) * 5),
    )
    concept_visual_units = canvas_count + svg_count + avr_cards + (1 if has_sim_canvas else 0)
    motion_score = min(
        100,
        (45 if keyframes_count >= 12 else min(35, keyframes_count * 6))
        + (30 if concept_visual_units >= 2 else (20 if concept_visual_units >= 1 or figure_count >= 1 else 0))
        + (25 if has_webaudio else 0),
    )
    gamified_score = (
        (30 if has_cricket_playable else 0)
        + (25 if has_tln else 0)
        + (25 if has_teas else 0)
        + (20 if has_hints else 0)
    )
    a11y_score = (55 if has_viewport else 0) + (45 if has_media_query else 0)

    dims = {
        "offline_self_contained": offline_score,
        "bilingual_lle": bilingual_score,
        "interactive_sims": sims_score,
        "visual_motion_polish": motion_score,
        "gamified_assessment": gamified_score,
        "accessibility_mobile": a11y_score,
    }
    composite = round(sum(dims.values()) / len(dims), 2)

    vs_competitors: dict[str, dict[str, Any]] = {}
    for cid, prof in COMPETITOR_BENCHMARK_PROFILES.items():
        delta = round(composite - float(prof["composite"]), 2)
        vs_competitors[cid] = {
            "competitor": prof["name"],
            "competitor_composite": prof["composite"],
            "delta": delta,
            "beats_competitor": composite >= float(prof["composite"]),
        }

    defects: list[str] = []
    if ext_urls > 0:
        defects.append(f"EXTERNAL_URLS:{ext_urls}")
    if size_bytes >= MAX_OFFLINE_HTML_BYTES:
        defects.append("EXCEEDS_20MIB")
    if not has_lle_tap:
        defects.append("MISSING_LLE_TAP_REVEAL")
    if not has_teas:
        defects.append("MISSING_TEAS_HOOK")
    if not has_tln:
        defects.append("MISSING_AASHA_TLN")
    if keyframes_count < 12:
        defects.append(f"LOW_MOTION_KEYFRAMES:{keyframes_count}")
    if concept_visual_units == 0 and figure_count == 0:
        defects.append("NO_CONCEPT_VISUALS")
    lower_name = path.name.lower()
    if "_arena" in lower_name or "fusedarena" in lower_name or lower_name.endswith("arena.html"):
        artifact_role = "arena"
    elif "_learning" in lower_name or "fusedlearning" in lower_name or lower_name.endswith("learning.html"):
        artifact_role = "learning"
    elif "_hub" in lower_name or "hub_v" in lower_name:
        artifact_role = "hub"
    else:
        artifact_role = "generic"

    has_universal_arena = has_cricket_playable or (has_sim_canvas and has_teas and has_tln)
    non_applicable_checks: list[str] = []
    advisory_flags: list[str] = []
    if not has_cricket_playable:
        if artifact_role == "arena":
            if has_universal_arena:
                advisory_flags.append("LEGACY_ARENA_WITHOUT_CRICKET_V2_DOCK")
            else:
                defects.append("NO_PLAYABLE_CRICKET_V2")
        else:
            non_applicable_checks.append("NO_PLAYABLE_CRICKET_V2")

    return {
        "file": str(path),
        "filename": path.name,
        "artifact_role": artifact_role,
        "non_applicable_checks": non_applicable_checks,
        "advisory_flags": advisory_flags,
        "size_bytes": size_bytes,
        "under_20mib": size_bytes < MAX_OFFLINE_HTML_BYTES,
        "ext_urls": ext_urls,
        "features": {
            "lle_tap_reveal": has_lle_tap,
            "hi_toggle": has_hi_toggle,
            "tts": has_tts,
            "hi_tokens": hi_tokens,
            "canvas_count": canvas_count,
            "svg_count": svg_count,
            "sim_canvas": has_sim_canvas,
            "multi_avr_dock": has_multi_avr,
            "avr_cards": avr_cards,
            "keyframes": keyframes_count,
            "concept_visual_units": concept_visual_units,
            "figure_count": figure_count,
            "webaudio": has_webaudio,
            "playable_cricket_v2": has_cricket_playable,
            "playable_universal_arena": has_universal_arena,
            "aasha_tln": has_tln,
            "teas_hook": has_teas,
            "hints": has_hints,
        },
        "dimension_scores": dims,
        "deep_composite_score": composite,
        "vs_competitors": vs_competitors,
        "beats_all_competitors": all(v["beats_competitor"] for v in vs_competitors.values()),
        "defects": defects,
    }

def _main() -> int:
    parser = argparse.ArgumentParser(
        description="AASHA HTML5 Benchmark Rubric Extractor & Auto-Comparison Scorer"
    )
    parser.add_argument("--extract-glob", help="Glob of gold-standard HTML files to build rubric JSON")
    parser.add_argument("--source-label", default="drive_html_prototype_learning")
    parser.add_argument("--rubric", default=str(DEFAULT_RUBRIC_PATH))
    parser.add_argument("--score", help="Single HTML file to score against rubric")
    parser.add_argument("--compare-dir", help="Directory of HTML files to evaluate recursively")
    parser.add_argument("--output-json", help="Optional path to write JSON report/rubric")
    args = parser.parse_args()

    if args.extract_glob:
        matched = sorted(glob.glob(args.extract_glob))
        payload = build_rubric_from_files(matched, source_label=args.source_label)
    elif args.score:
        payload = compare_html_against_rubric(args.score, load_rubric(args.rubric))
    elif args.compare_dir:
        payload = compare_directory(args.compare_dir, rubric_path=args.rubric)
    else:
        parser.error("Provide one of --extract-glob, --score, or --compare-dir")
        return 2

    out_text = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.output_json:
        out_path = Path(args.output_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(out_text + "\n", encoding="utf-8")
    else:
        print(out_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
