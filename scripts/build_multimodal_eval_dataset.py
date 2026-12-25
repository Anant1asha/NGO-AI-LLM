#!/usr/bin/env python3
"""Build the deterministic AASHA 5-modality evaluation dataset (v1).

Seeds cases strictly from verified local sources:
- src/aasha/orchestrator/assets/lle_core_wm.json
- .local/aasha_unified_assets.db (metadata/FTS queries only)
- Uploaded HTML5 prototypes under user_uploaded_files/ttl=63d/user_uploaded/
- Regression cases from Kaggle v13 receipts & NCERT EN/HI exercise patterns

Output: data/eval/aasha_multimodal_eval_v1.jsonl
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = REPO_ROOT / "data" / "eval" / "aasha_multimodal_eval_v1.jsonl"
WM_PATH = REPO_ROOT / "src" / "aasha" / "orchestrator" / "assets" / "lle_core_wm.json"
UPLOADED_DIR = REPO_ROOT.parent / "user_uploaded_files" / "ttl=63d" / "user_uploaded"

DATASET_VERSION = "aasha.multimodal_eval.v1"


def _case_hash(case_id: str, payload: Dict[str, Any]) -> str:
    raw = json.dumps({"id": case_id, "payload": payload}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _make_case(
    case_id: str,
    modality: str,
    check_type: str,
    provenance: str,
    input_data: Dict[str, Any],
    expected: Dict[str, Any],
    description: str,
) -> Dict[str, Any]:
    record = {
        "schema_version": DATASET_VERSION,
        "case_id": case_id,
        "modality": modality,
        "check_type": check_type,
        "provenance": provenance,
        "description": description,
        "input": input_data,
        "expected": expected,
    }
    record["case_sha256_16"] = _case_hash(case_id, record)
    return record


def build_cases() -> List[Dict[str, Any]]:
    cases: List[Dict[str, Any]] = []

    # ── 1. UNDERSTANDING: NCERT EN/HI exercise counting & QA contract checks ──
    exercise_cases = [
        (
            "und_ex_en_colon_dot_paren",
            "kaggle_v13_regression:exercise_regex",
            "Exercise 1: What is friction?\nQuestion 2. Define force.\nQ.3) State Newton's first law.\n4. Give one example of pressure.",
            4,
            "Counts English Exercise colon, Question dot, Q. paren, and numbered dot formats",
        ),
        (
            "und_ex_hi_prashna",
            "ncert_hi_pattern:prashna_colon_dot",
            "प्रश्न 1: घर्षण क्या है?\nप्रश्न 2. बल को परिभाषित कीजिए।\nप्रश्न 3) दाब का सूत्र लिखिए।",
            3,
            "Counts Hindi प्रश्न exercise items with colon, dot, and parenthesis delimiters",
        ),
        (
            "und_ex_decimal_numbering",
            "ncert_math_pattern:decimal_exercise",
            "Exercise 1.1: Show that triangle ABC is similar to triangle DEF.\nExercise 1.2: Find the ratio AD/DB.\nQuestion 2.3. Calculate the hypotenuse.",
            3,
            "Counts decimal-numbered NCERT exercises (1.1, 1.2, 2.3)",
        ),
        (
            "und_ex_empty_text",
            "edge_case:empty_source",
            "",
            0,
            "Empty textbook text returns zero exercises",
        ),
        (
            "und_ex_prose_no_false_positive",
            "edge_case:prose_only",
            "Friction opposes relative motion between two surfaces in contact.\nIn chapter 8 we saw examples of force.",
            0,
            "Plain prose without explicit exercise markers yields zero",
        ),
        (
            "und_ex_q_no_dot",
            "ncert_compact_pattern:q_no_dot",
            "Q1: Find x if 2x + 3 = 7.\nQ2: Simplify 3/4 + 1/4.\nQ3 Find the perimeter of a square of side 5 cm.",
            3,
            "Counts compact Q1:, Q2:, and Q3 formats",
        ),
    ]
    for cid, prov, text, exp_count, desc in exercise_cases:
        cases.append(
            _make_case(
                cid,
                "understanding",
                "exercise_count",
                prov,
                {"text": text},
                {"exact_count": exp_count},
                desc,
            )
        )

    # Bilingual completeness check (sample real concepts/QAs)
    cases.append(
        _make_case(
            "und_bilingual_complete",
            "understanding",
            "bilingual_qa_contract",
            "aasha_contract:bilingual_valid",
            {
                "source_exercise_count": 2,
                "qa_items": [
                    {
                        "id": "Q1",
                        "en": "Which force opposes motion between two surfaces in contact?",
                        "hi": "संपर्क में दो सतहों के बीच गति का विरोध कौन सा बल करता है?",
                        "options_en": ["Friction", "Gravity", "Magnetism", "Inertia"],
                        "options_hi": ["घर्षण", "गुरुत्वाकर्षण", "चुंबकत्व", "जड़त्व"],
                        "correct_index": 0,
                        "hint_en": "Think about what happens when you rub your palms together.",
                        "m_en": ["", "Gravity pulls masses downward.", "Magnetism acts on magnetic materials.", "Inertia resists change in motion."],
                        "m_hi": ["", "गुरुत्वाकर्षण द्रव्यमान को नीचे खींचता है।", "चुंबकत्व चुंबकीय पदार्थों पर कार्य करता है।", "जड़त्व गति में परिवर्तन का विरोध करता है।"],
                    },
                    {
                        "id": "Q2",
                        "en": "Two triangles are similar if their corresponding angles are what?",
                        "hi": "दो त्रिभुज समरूप होते हैं यदि उनके संगत कोण कैसे हों?",
                        "options_en": ["Unequal", "Equal", "Right", "Zero"],
                        "options_hi": ["असमान", "समान", "समकोण", "शून्य"],
                        "correct_index": 1,
                        "hint_en": "Compare the AA similarity criterion for triangles.",
                        "m_en": ["Unequal angles change shape.", "", "Not all similar triangles are right triangles.", "Angles of a triangle cannot be zero."],
                        "m_hi": ["असमान कोण आकार बदल देते हैं।", "", "सभी समरूप त्रिभुज समकोण नहीं होते।", "त्रिभुज के कोण शून्य नहीं हो सकते।"],
                    },
                ],
            },
            {"contract_passed": True, "require_bilingual": True, "require_no_spoiler": True},
            "Valid bilingual EN/HI QA list passes contract and anti-spoiler checks",
        )
    )

    # Anti-spoiler regression case: hint leaks the correct option verbatim
    cases.append(
        _make_case(
            "und_anti_spoiler_hint_leak",
            "understanding",
            "anti_spoiler",
            "aasha_contract:anti_spoiler_regression",
            {
                "qa_items": [
                    {
                        "id": "Q_LEAK",
                        "en": "Which force opposes motion between two surfaces?",
                        "hi": "दो सतहों के बीच गति का विरोध कौन सा बल करता है?",
                        "options_en": ["Friction", "Gravity", "Buoyancy", "Tension"],
                        "correct_index": 0,
                        "hint_en": "The answer is Friction because surfaces rub.",
                        "m_en": ["", "Gravity pulls down.", "Buoyancy acts in fluids.", "Tension acts in ropes."],
                    }
                ]
            },
            {"should_flag_spoiler": True},
            "Detects when a hint verbatim leaks the correct option answer",
        )
    )

    # ── 2. INTERACTION: Fail-closed contract & misconception validation ──
    cases.extend([
        _make_case(
            "int_empty_qa_fail_closed",
            "interaction",
            "bilingual_qa_contract",
            "aasha_contract:fail_closed_empty",
            {"source_exercise_count": 3, "qa_items": []},
            {"contract_passed": False, "require_error_contains": "EMPTY_ASSESSMENT_CONTRACT"},
            "Empty QA list fails closed",
        ),
        _make_case(
            "int_bad_correct_index_fail_closed",
            "interaction",
            "bilingual_qa_contract",
            "aasha_contract:fail_closed_index",
            {
                "source_exercise_count": 1,
                "qa_items": [
                    {
                        "id": "Q_BAD_IDX",
                        "en": "What is 2 + 2?",
                        "hi": "2 + 2 क्या है?",
                        "options_en": ["3", "4", "5", "6"],
                        "correct_index": 7,
                        "m_en": ["Too low", "Correct", "Too high", "Too high"],
                    }
                ],
            },
            {"contract_passed": False, "require_error_contains": "invalid or missing correct_index"},
            "Out-of-range correct_index fails closed",
        ),
        _make_case(
            "int_insufficient_options_fail_closed",
            "interaction",
            "bilingual_qa_contract",
            "aasha_contract:fail_closed_opts",
            {
                "source_exercise_count": 1,
                "qa_items": [
                    {
                        "id": "Q_ONE_OPT",
                        "en": "What is the SI unit of force?",
                        "hi": "बल का SI मात्रक क्या है?",
                        "options_en": ["Newton"],
                        "correct_index": 0,
                        "m_en": [""],
                    }
                ],
            },
            {"contract_passed": False, "require_error_contains": "insufficient options"},
            "Question with fewer than 2 options fails closed",
        ),
        _make_case(
            "int_source_gt_contract_mismatch",
            "interaction",
            "bilingual_qa_contract",
            "aasha_contract:source_exercise_invariant",
            {
                "source_exercise_count": 5,
                "qa_items": [
                    {
                        "id": "Q1",
                        "en": "Define speed.",
                        "hi": "चाल को परिभाषित कीजिए।",
                        "options_en": ["Distance / Time", "Mass * Acceleration"],
                        "correct_index": 0,
                        "m_en": ["", "That is force, not speed."],
                    }
                ],
            },
            {"contract_passed": False, "require_error_contains": "SOURCE_EXERCISE_COUNT_MISMATCH"},
            "Fails when contract exercise count is less than source exercise count",
        ),
    ])

    # ── 3. SIMULATION: Unified Asset DB FTS5 matching ──
    sim_queries = [
        ("sim_match_threejs_3d", "three.js WebGL 3D rendering geometry", "three"),
        ("sim_match_physics_rapier", "physics 2D 3D simulation rapier", "rapier"),
        ("sim_match_triangles_geometry", "triangle geometry similarity", "AVR-P303"),
        ("sim_match_water_cycle", "water cycle evaporation condensation", "water"),
        ("sim_match_friction_force", "friction force motion", "AVR-P317"),
        ("sim_match_circuit_electricity", "circuit electricity Ohm", "circuit"),
    ]
    for cid, query, expected_substring in sim_queries:
        cases.append(
            _make_case(
                cid,
                "simulation",
                "asset_db_match",
                "local_db:.local/aasha_unified_assets.db",
                {"query": query, "limit": 5},
                {"min_matches": 1, "expected_title_or_id_contains": expected_substring},
                f"FTS5 unified asset DB matches offline simulation/resource for '{query}'",
            )
        )

    # ── 4. VISUALIZATION: Offline URL sanitization & uploaded HTML audits ──
    url_cases = [
        (
            "viz_strip_https_cdn",
            "offline_policy:external_https",
            '<script src="https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js"></script>',
            [],
            ["cdn.jsdelivr.net"],
            "Strips external HTTPS CDN script URLs",
        ),
        (
            "viz_strip_http_fonts",
            "offline_policy:external_http",
            '<link href="http://fonts.googleapis.com/css?family=Roboto" rel="stylesheet">',
            [],
            ["fonts.googleapis.com"],
            "Strips external HTTP font URLs",
        ),
        (
            "viz_preserve_svg_xmlns",
            "offline_policy:svg_xmlns_allow",
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><circle cx="50" cy="50" r="40"/></svg>',
            ["http://www.w3.org/2000/svg"],
            [],
            "Preserves safe SVG XML namespace",
        ),
        (
            "viz_strip_protocol_relative_cdn",
            "offline_policy:protocol_relative_url",
            '<script src="//cdn.example.com/lib.js"></script>',
            [],
            ["//cdn.example.com"],
            "Strips protocol-relative external CDN URLs",
        ),
    ]
    for cid, prov, html_in, must_keep, must_strip, desc in url_cases:
        cases.append(
            _make_case(
                cid,
                "visualization",
                "url_sanitize",
                prov,
                {"html": html_in},
                {"must_keep": must_keep, "must_strip": must_strip},
                desc,
            )
        )

    # Real uploaded HTML prototype offline & size checks
    proto_files = [
        "Class10_Triangles_BPT_Similarity.html",
        "Class8_Maths_Proportion_Learning.html",
        "Class12_Acc_ShareCapital_Learning.html",
        "Class12_BST_Directing_Learning.html",
        "Chapter2_Polynomials (1).html",
        "Chapter3_LPG_Learning.html",
    ]
    for fname in proto_files:
        fpath = UPLOADED_DIR / fname
        if fpath.exists():
            cases.append(
                _make_case(
                    f"viz_proto_{hashlib.sha1(fname.encode()).hexdigest()[:8]}",
                    "visualization",
                    "html_prototype_offline_audit",
                    f"uploaded_html:{fname}",
                    {"path": str(fpath), "max_bytes": 20 * 1024 * 1024},
                    {"max_bytes": 20 * 1024 * 1024, "max_external_urls": 0},
                    f"Real HTML prototype {fname} stays <= 20 MiB with 0 external CDN URLs",
                )
            )

    # ── 5. LANGUAGE & LISTENING (LLE): Word dict + canonical .gopt/.opt/button guard ──
    if WM_PATH.exists():
        wm = json.loads(WM_PATH.read_text(encoding="utf-8"))
        sample_words = [w for w in ["about", "above", "absorb", "acceleration", "acid", "angle", "area", "balance", "force", "friction"] if w in wm]
        if len(sample_words) < 5:
            sample_words = sorted(wm.keys())[:10]
        cases.append(
            _make_case(
                "lle_wm_core_coverage",
                "language_listening",
                "lle_wm_lookup",
                "local_asset:src/aasha/orchestrator/assets/lle_core_wm.json",
                {"words": sample_words},
                {"min_coverage": 1.0},
                "Core English-to-Hindi word drawer dictionary resolves words with Hindi meaning and pronunciation",
            )
        )

    # Canonical Class 10 Triangles LLE contract audit
    c10_path = UPLOADED_DIR / "Class10_Triangles_BPT_Similarity.html"
    if c10_path.exists():
        cases.append(
            _make_case(
                "lle_canonical_class10_guard",
                "language_listening",
                "lle_html_guard_audit",
                "uploaded_html:Class10_Triangles_BPT_Similarity.html",
                {"path": str(c10_path)},
                {
                    "require_substrings": ["const WM", "const HI", "wrapWords", "attachSentenceTap", ".gopt,.opt,button", "speechSynthesis"],
                },
                "Canonical Class 10 Triangles prototype contains word/sentence LLE and .gopt,.opt,button guard",
            )
        )

    # Compiler-generated LLE HTML guard test (CRITICAL regression test!)
    cases.append(
        _make_case(
            "lle_compiler_gopt_guard",
            "language_listening",
            "compiler_lle_inject_audit",
            "compiler:book_to_html_compiler._enhance_learn_html_with_lle",
            {
                "html": (
                    "<html><head><title>Test</title></head><body>"
                    "<p class='concept'>Friction opposes relative motion between surfaces.</p>"
                    "<div class='gopt'><p>Option A: Friction</p></div>"
                    "<div class='opt'><p>Option B: Gravity</p></div>"
                    "<button><span>Check Answer</span></button>"
                    "</body></html>"
                ),
                "spec": {
                    "ncert_material": {
                        "concepts": [{"title_hi": "घर्षण", "body_hi": "घर्षण दो सतहों के बीच गति का विरोध करता है।"}]
                    },
                    "bilingual_qa": [
                        {"hi": "घर्षण गति का विरोध करता है।"}
                    ],
                },
                "chapter_id": "EVAL_CH1",
                "title": "Friction",
            },
            {
                "require_substrings": [
                    'id="wp"',
                    'id="aashaHiAllBtn"',
                    "wrapWords",
                    "speechSynthesis",
                    ".gopt,.opt,button",
                ],
                "require_gopt_guard_in_attach_hi": True,
                "require_gopt_guard_in_wrap_words": True,
            },
            "Compiler _enhance_learn_html_with_lle must guard .gopt,.opt,button in both wrapWords and attachHiToggles",
        )
    )

    return cases


def main() -> None:
    cases = build_cases()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as fh:
        for c in cases:
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")

    by_mod: Dict[str, int] = {}
    for c in cases:
        by_mod[c["modality"]] = by_mod.get(c["modality"], 0) + 1

    print(f"Wrote {len(cases)} eval cases to {OUT_PATH.relative_to(REPO_ROOT)}")
    print("By modality:", json.dumps(by_mod, sort_keys=True))


if __name__ == "__main__":
    main()
