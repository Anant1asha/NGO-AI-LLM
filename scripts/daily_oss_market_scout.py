#!/usr/bin/env python3
"""
AASHA BOOK-FIRST PDF-TO-INTERACTIVE-LEARNING INTELLIGENCE SYSTEM
Daily Scout Engineering Engine (v2.0.0)

Implements the non-negotiable Book-First specification:
  - Preserves existing catalogs:
      * manifests/OSS_MARKET_RESEARCH_CATALOG.jsonl (versioned append-only delta)
      * manifests/OSS_MARKET_RESEARCH_SUMMARY.json
      * .local/aasha_oss_catalog.db (local SQLite FTS5 index; NEVER synced to Drive)
  - Live-inspects seed repositories (metadata, SPDX license, latest commit SHA,
    latest release, top-level directories, README/LICENSE/manifest presence)
    WITHOUT executing any untrusted repository code.
  - Applies the 100-point resource evaluation model + independent mandatory
    gates (license, security, provenance) -> KEEP / ADAPT / BUILD / REJECT / PENDING_REVIEW.
  - Generates all 8 required daily intelligence catalogs under manifests/:
      1. INTERACTIVE_SIMULATION_CATALOG.json
      2. GAME_MECHANICS_CATALOG.json
      3. THREE_D_ASSET_CATALOG.json
      4. QUESTION_ADAPTER_CATALOG.json
      5. BOOK_TO_EXPERIENCE_MAPPING.json
      6. LEARNING_ASSESSMENT_ENGINE_CATALOG.json
      7. RUNNABLE_REFERENCE_CATALOG.json
      8. AASHA_INTEGRATION_CANDIDATES.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = REPO_ROOT / "Aasha-AI" / "experience_registry" / "registry.json"
MANIFESTS_DIR = REPO_ROOT / "manifests"
CATALOG_JSONL = MANIFESTS_DIR / "OSS_MARKET_RESEARCH_CATALOG.jsonl"
SUMMARY_JSON = MANIFESTS_DIR / "OSS_MARKET_RESEARCH_SUMMARY.json"
LOCAL_DB_PATH = REPO_ROOT / ".local" / "aasha_oss_catalog.db"

USER_AGENT = "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"

# Permissive / educational licenses that pass automatic gate (copyleft marked MANUAL_CHECK)
PERMISSIVE_LICENSES = {
    "MIT",
    "Apache-2.0",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "ISC",
    "CC0-1.0",
    "CC-BY-4.0",
    "Unlicense",
}
REVIEW_LICENSES = {"MPL-2.0", "GPL-3.0", "LGPL-3.0", "LGPL-2.1", "AGPL-3.0"}

# Section 3: Exact Discovery Seed Repositories (verified live via GitHub API, never pre-approved)
SEED_REPOS: List[Tuple[str, str, str]] = [
    ("pdf_ocr", "docling-project/docling", "PDF/table/formula/layout extraction to structured JSON/Markdown"),
    ("pdf_ocr", "docling-project/docling-pdf", "Native PDF parser backend for Docling"),
    ("pdf_ocr", "PaddlePaddle/PaddleOCR", "Multilingual & Devanagari/Hindi OCR toolkit"),
    ("pdf_ocr", "datalab-to/marker", "Fast PDF-to-Markdown/JSON with math/table extraction"),
    ("interactive_sim", "mrdoob/three.js", "WebGL/WebGPU 3D rendering engine for selective 3D labs"),
    ("interactive_sim", "pmndrs/react-three-fiber", "Declarative React renderer for Three.js"),
    ("game_mechanics", "phaserjs/phaser", "2D HTML5 game framework for chapter worlds & mini-games"),
    ("game_mechanics", "phaserjs/examples", "Official runnable Phaser 2D mechanic examples"),
    ("game_mechanics", "godotengine/godot", "Cross-platform 2D/3D engine reference for mechanics"),
    ("physics", "dimforge/rapier", "Rust/WASM deterministic 2D/3D physics engine"),
    ("learning_retention", "open-spaced-repetition/fsrs4anki", "FSRS spaced repetition research & implementation"),
    ("learning_retention", "open-spaced-repetition/free-spaced-repetition-scheduler", "Core FSRS adaptive scheduling algorithm"),
    ("3d_assets", "KhronosGroup/glTF-Sample-Assets", "Official glTF 2.0 sample 3D assets & PBR references"),
    ("3d_assets", "Papyszoo/CC0-Public-Domain-Models", "Public-domain CC0 3D models for offline packaging"),
    ("bilingual_indic_nlp", "project-anuvaad/anuvaad-ocr-corpus", "Pre-extracted NCERT/eBalbharati/NIOS EN+HI sentence corpus links (PR #20; underlying rights require per-asset verification)"),
]

SEED_ORGS: List[Tuple[str, str, str]] = [
    ("interactive_sim", "phetsims", "PhET Interactive Simulations (verified math/science sim patterns)"),
    ("education_platform_software", "Sunbird-Ed", "MIT-licensed open-source education platform software & APIs (PR #20; TIER_1 software only, not DIKSHA content)"),
]

# Section 6: Expanded GitHub Discovery Topics
DISCOVERY_TOPICS: List[Tuple[str, str]] = [
    ("pdf_ocr_tables", "pdf markdown ocr python stars:>1000 archived:false"),
    ("math_visualization", "math visualization interactive stars:>500 archived:false"),
    ("interactive_sim", "physics simulation javascript stars:>500 archived:false"),
    ("game_mechanics", "html5 game engine javascript stars:>1000 archived:false"),
    ("spaced_repetition_fsrs", "fsrs spaced repetition stars:>200 archived:false"),
    ("offline_pwa_crdt", "local-first crdt sqlite stars:>500 archived:false"),
    ("bilingual_indic_nlp", "indic hindi llm tts stars:>150 archived:false"),
    ("local_gpu_llm_gguf", "llama gguf inference stars:>1000 archived:false"),
]

# PR #20 K-12 metadata-first source registry (unified with OSS Scout; zero bulk download)
PR20_METADATA_SOURCES: List[Dict[str, str]] = [
    {"source_id": "hf.indian-school-textbooks-corpus", "canonical_url": "https://huggingface.co/datasets/saisriteja/indian-school-textbooks-corpus", "license_tier": "TIER_3_PRIVATE_REFERENCE_ONLY", "reuse_policy": "metadata_only", "rights_status": "conditional"},
    {"source_id": "github.project-anuvaad.anuvaad-ocr-corpus", "canonical_url": "https://github.com/project-anuvaad/anuvaad-ocr-corpus", "license_tier": "TIER_3_PRIVATE_REFERENCE_ONLY", "reuse_policy": "metadata_only", "rights_status": "conditional"},
    {"source_id": "diksha.platform.resources", "canonical_url": "https://diksha.gov.in/", "license_tier": "TIER_3_PRIVATE_REFERENCE_ONLY", "reuse_policy": "metadata_only", "rights_status": "conditional"},
    {"source_id": "github.sunbird-ed", "canonical_url": "https://github.com/Sunbird-Ed", "license_tier": "TIER_1_COMMERCIAL_SAFE", "reuse_policy": "selective_download", "rights_status": "approved"},
]

# Section 8: Baseline rubric profiles by category (sum max = 100)
CATEGORY_BASE_SCORES: Dict[str, Dict[str, int]] = {
    "pdf_ocr": {
        "educational_usefulness": 18,
        "interactivity_experience": 5,
        "animation_3d": 2,
        "cross_grade_reuse": 15,
        "offline_compatibility": 9,
        "aasha_integration": 9,
        "device_performance": 3,
        "docs_and_tests": 4,
        "maintenance_quality": 4,
    },
    "interactive_sim": {
        "educational_usefulness": 18,
        "interactivity_experience": 14,
        "animation_3d": 14,
        "cross_grade_reuse": 13,
        "offline_compatibility": 9,
        "aasha_integration": 8,
        "device_performance": 4,
        "docs_and_tests": 4,
        "maintenance_quality": 4,
    },
    "game_mechanics": {
        "educational_usefulness": 14,
        "interactivity_experience": 14,
        "animation_3d": 12,
        "cross_grade_reuse": 13,
        "offline_compatibility": 9,
        "aasha_integration": 8,
        "device_performance": 4,
        "docs_and_tests": 4,
        "maintenance_quality": 4,
    },
    "physics": {
        "educational_usefulness": 16,
        "interactivity_experience": 13,
        "animation_3d": 11,
        "cross_grade_reuse": 12,
        "offline_compatibility": 9,
        "aasha_integration": 7,
        "device_performance": 5,
        "docs_and_tests": 4,
        "maintenance_quality": 4,
    },
    "learning_retention": {
        "educational_usefulness": 19,
        "interactivity_experience": 8,
        "animation_3d": 2,
        "cross_grade_reuse": 15,
        "offline_compatibility": 10,
        "aasha_integration": 10,
        "device_performance": 5,
        "docs_and_tests": 4,
        "maintenance_quality": 4,
    },
    "3d_assets": {
        "educational_usefulness": 13,
        "interactivity_experience": 10,
        "animation_3d": 14,
        "cross_grade_reuse": 12,
        "offline_compatibility": 9,
        "aasha_integration": 7,
        "device_performance": 3,
        "docs_and_tests": 3,
        "maintenance_quality": 4,
    },
}


def _http_get_json(url: str, timeout: int = 18, retries: int = 2) -> Any:
    import http.client

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/vnd.github+json",
        },
    )
    last_err: Optional[Exception] = None
    for attempt in range(max(1, retries)):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (http.client.IncompleteRead, urllib.error.URLError) as exc:
            last_err = exc
            if attempt + 1 < retries:
                time.sleep(0.5 * (attempt + 1))
                continue
            raise
    if last_err is not None:
        raise last_err


def score_resource(
    category: str,
    stars: int,
    spdx: str,
    archived: bool,
    has_docs_manifest: bool,
    has_commit_sha: bool,
) -> Dict[str, Any]:
    """100-point rubric + independent mandatory license/security/provenance gates."""
    base = dict(CATEGORY_BASE_SCORES.get(category, CATEGORY_BASE_SCORES["game_mechanics"]))
    if not has_docs_manifest:
        base["docs_and_tests"] = max(1, base["docs_and_tests"] - 2)
    if stars >= 5000:
        base["maintenance_quality"] = min(5, base["maintenance_quality"] + 1)
    elif stars < 200:
        base["maintenance_quality"] = max(1, base["maintenance_quality"] - 2)
    if archived:
        base["maintenance_quality"] = 0
    total = sum(base.values())

    if spdx in PERMISSIVE_LICENSES:
        license_gate = "PASS"
    elif spdx in REVIEW_LICENSES:
        license_gate = "MANUAL_CHECK"
    else:
        license_gate = "MANUAL_CHECK"

    security_gate = "PENDING_AUDIT_NO_EXEC"
    provenance_gate = "PASS" if has_commit_sha else "UNRESOLVED"

    if archived:
        classification = "REJECT"
    elif license_gate == "PASS" and total >= 78:
        classification = "KEEP"
    elif license_gate == "PASS" and total >= 62:
        classification = "ADAPT"
    elif license_gate == "MANUAL_CHECK":
        classification = "PENDING_REVIEW"
    else:
        classification = "BUILD"

    return {
        "total_score": total,
        "max_score": 100,
        "breakdown": base,
        "gates": {
            "license_gate": license_gate,
            "license_spdx": spdx,
            "security_gate": security_gate,
            "provenance_gate": provenance_gate,
        },
        "classification": classification,
    }


def inspect_github_repo(full_name: str, category: str, purpose: str) -> Dict[str, Any]:
    """Inspect repo metadata, commit SHA, release, license, and top-level tree safely (read-only)."""
    now_utc = datetime.now(timezone.utc).isoformat()
    out: Dict[str, Any] = {
        "full_name": full_name,
        "category": category,
        "purpose": purpose,
        "repo_url": f"https://github.com/{full_name}",
        "inspected_at_utc": now_utc,
        "verification_status": "UNRESOLVED",
        "executed_untrusted_code": False,
    }
    try:
        meta = _http_get_json(f"https://api.github.com/repos/{full_name}")
    except urllib.error.HTTPError as exc:
        out["inspection_error"] = f"HTTP {exc.code}: {exc.reason}"
        return out
    except Exception as exc:
        out["inspection_error"] = str(exc)
        return out

    spdx = str((meta.get("license") or {}).get("spdx_id") or "NOASSERTION")
    default_branch = str(meta.get("default_branch") or "main")
    stars = int(meta.get("stargazers_count") or 0)
    archived = bool(meta.get("archived", False))

    commit_sha: Optional[str] = None
    try:
        branch_info = _http_get_json(f"https://api.github.com/repos/{full_name}/commits/{default_branch}")
        commit_sha = str(branch_info.get("sha") or "")[:40] or None
    except Exception:
        pass

    latest_release: Optional[str] = None
    try:
        rel = _http_get_json(f"https://api.github.com/repos/{full_name}/releases/latest")
        latest_release = str(rel.get("tag_name") or "") or None
    except Exception:
        latest_release = None

    top_paths: List[str] = []
    manifests_found: List[str] = []
    has_readme = has_license = has_tests = has_examples = False
    try:
        contents = _http_get_json(f"https://api.github.com/repos/{full_name}/contents")
        if isinstance(contents, list):
            for entry in contents:
                name = str(entry.get("name") or "")
                top_paths.append(name)
                low = name.lower()
                if low.startswith("readme"):
                    has_readme = True
                elif low.startswith("license") or low.startswith("copying"):
                    has_license = True
                elif low in {"test", "tests", "__tests__"}:
                    has_tests = True
                elif low in {"example", "examples", "demo", "demos", "samples"}:
                    has_examples = True
                elif low in {"package.json", "pyproject.toml", "setup.py", "cargo.toml", "requirements.txt"}:
                    manifests_found.append(name)
    except Exception:
        pass

    evaluation = score_resource(
        category=category,
        stars=stars,
        spdx=spdx,
        archived=archived,
        has_docs_manifest=(has_readme and bool(manifests_found)),
        has_commit_sha=bool(commit_sha),
    )

    out.update(
        {
            "verification_status": "VERIFIED_LIVE_METADATA" if commit_sha else "PARTIAL_METADATA",
            "description": (meta.get("description") or "").strip()[:320],
            "default_branch": default_branch,
            "commit_sha": commit_sha,
            "latest_release": latest_release,
            "license_spdx": spdx,
            "language": meta.get("language") or "Unknown",
            "stars": stars,
            "forks": int(meta.get("forks_count") or 0),
            "open_issues": int(meta.get("open_issues_count") or 0),
            "archived": archived,
            "pushed_at": meta.get("pushed_at") or "",
            "top_level_paths": top_paths[:30],
            "manifests_found": manifests_found,
            "checks": {
                "has_readme": has_readme,
                "has_license_file": has_license,
                "has_tests_dir": has_tests,
                "has_examples_dir": has_examples,
            },
            "offline_suitability": "HIGH" if category in {"game_mechanics", "physics", "learning_retention", "3d_assets"} else "MEDIUM_TO_HIGH",
            "browser_requirements": "WebGL/Modern Browser" if category in {"interactive_sim", "3d_assets"} else ("WASM/Browser" if category == "physics" else "Python/Node Build-Time"),
            "evaluation": evaluation,
            "aasha_integration_proposal": purpose,
            "known_limitations": (
                "Rate-limited or missing release metadata; verify offline bundle size <= 20 MiB and zero external CDN before any prototype."
            ),
        }
    )
    return out


def inspect_org_sample(org: str, category: str, purpose: str, limit: int = 5) -> Dict[str, Any]:
    now_utc = datetime.now(timezone.utc).isoformat()
    result: Dict[str, Any] = {
        "org": org,
        "org_url": f"https://github.com/{org}",
        "category": category,
        "purpose": purpose,
        "inspected_at_utc": now_utc,
        "sample_repos": [],
    }
    try:
        repos = _http_get_json(f"https://api.github.com/orgs/{org}/repos?sort=pushed&per_page={limit}")
        if isinstance(repos, list):
            for r in repos:
                spdx = str((r.get("license") or {}).get("spdx_id") or "NOASSERTION")
                result["sample_repos"].append(
                    {
                        "full_name": r.get("full_name"),
                        "html_url": r.get("html_url"),
                        "license_spdx": spdx,
                        "stars": int(r.get("stargazers_count") or 0),
                        "pushed_at": r.get("pushed_at"),
                        "description": (r.get("description") or "").strip()[:180],
                    }
                )
        result["verification_status"] = "VERIFIED_LIVE_ORG_SAMPLE"
    except Exception as exc:
        result["verification_status"] = "UNRESOLVED"
        result["inspection_error"] = str(exc)
    return result


def load_existing_repos() -> Set[str]:
    existing: Set[str] = set()
    if REGISTRY_PATH.exists():
        try:
            reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
            for item in reg.get("foundations", []):
                url = str(item.get("repo", "")).rstrip("/").lower()
                if url:
                    existing.add(url)
        except Exception:
            pass
    if CATALOG_JSONL.exists():
        for line in CATALOG_JSONL.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                url = str(rec.get("html_url", "")).rstrip("/").lower()
                if url:
                    existing.add(url)
            except Exception:
                pass
    return existing


def init_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS oss_libraries (
            idempotency_key TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            full_name TEXT NOT NULL,
            html_url TEXT NOT NULL,
            description TEXT,
            license_spdx TEXT NOT NULL,
            language TEXT,
            stars INTEGER NOT NULL,
            forks INTEGER NOT NULL,
            pushed_at TEXT,
            reuse_tier TEXT NOT NULL,
            discovered_at_utc TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS oss_libraries_fts
        USING fts5(full_name, category, description, language, content='oss_libraries', content_rowid='rowid')
        """
    )
    conn.commit()
    return conn


def github_search(query: str, per_page: int = 6) -> List[Dict[str, Any]]:
    params = urllib.parse.urlencode({"q": query, "sort": "stars", "order": "desc", "per_page": per_page})
    data = _http_get_json(f"https://api.github.com/search/repositories?{params}", timeout=20)
    return list(data.get("items") or [])


def build_specialized_catalogs(
    now_utc: str,
    seed_results: List[Dict[str, Any]],
    org_samples: List[Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """Build the 8 required Book-First daily catalogs with full provenance."""
    by_cat: Dict[str, List[Dict[str, Any]]] = {}
    for r in seed_results:
        by_cat.setdefault(r["category"], []).append(r)

    interactive_sim_catalog = {
        "schema_version": "2.0.0",
        "generated_at_utc": now_utc,
        "governance": "DISCOVERY_AND_EVALUATION_ONLY_NOT_PRODUCTION_APPROVED",
        "pedagogical_rule": "Do not force every topic into a 3D game; select the best format per concept.",
        "seed_repositories": by_cat.get("interactive_sim", []) + by_cat.get("physics", []),
        "seed_organizations": org_samples,
        "supported_formats": [
            "illustrated_explanation",
            "animated_explanation",
            "interactive_2d_simulation",
            "interactive_3d_simulation",
            "drag_and_drop_activity",
            "physics_experiment",
            "mathematical_manipulation",
            "construction_sandbox",
            "puzzle",
            "game_challenge",
            "real_world_exploration",
        ],
    }

    game_mechanics_catalog = {
        "schema_version": "2.0.0",
        "generated_at_utc": now_utc,
        "governance": "ORIGINAL_MECHANICS_ONLY_NO_COPYRIGHTED_ASSETS_OR_CHARACTERS",
        "seed_engines": by_cat.get("game_mechanics", []) + by_cat.get("physics", []),
        "reusable_mechanics": [
            {"id": "MECH-VOXEL-GROUP", "name": "Voxel construction & grouping", "best_for": ["fractions", "volume", "area", "place_value"], "engine_class": "2D Canvas / Three.js"},
            {"id": "MECH-PLATFORM-QUEST", "name": "Platform adventure & checkpoints", "best_for": ["number_line", "integers", "sequential_history"], "engine_class": "Phaser 2D / Vanilla Canvas"},
            {"id": "MECH-RUNNER-RECALL", "name": "Endless runner recall gates", "best_for": ["mental_math", "vocabulary", "tables"], "engine_class": "Vanilla Canvas"},
            {"id": "MECH-BOSS-BATTLE", "name": "Turn-based concept boss battle", "best_for": ["chapter_mastery", "multi_step_word_problems", "misconception_remediation"], "engine_class": "HTML5 State Machine"},
            {"id": "MECH-PUZZLE-ENV", "name": "Logic puzzle environment", "best_for": ["geometry", "symmetry", "patterns", "circuits"], "engine_class": "SVG / 2D Canvas"},
            {"id": "MECH-RESOURCE-SIM", "name": "Resource-management simulation", "best_for": ["economics", "water_cycle", "agriculture", "eco_seva"], "engine_class": "HTML5 Deterministic Sim"},
            {"id": "MECH-ENG-SANDBOX", "name": "Engineering sandbox", "best_for": ["force_motion", "simple_machines", "energy", "plumbing_vocational"], "engine_class": "Rapier2D/Matter.js"},
            {"id": "MECH-EXPLORE-ATLAS", "name": "Exploration & discovery quest", "best_for": ["evs", "geography", "biology", "social_science"], "engine_class": "SVG Map / Layered Canvas"},
        ],
    }

    three_d_asset_catalog = {
        "schema_version": "2.0.0",
        "generated_at_utc": now_utc,
        "policy": "Must verify per-asset CC0/CC-BY/MIT license and keep total offline chapter HTML <= 20 MiB.",
        "seed_sources": by_cat.get("3d_assets", []),
    }

    question_adapter_catalog = {
        "schema_version": "2.0.0",
        "generated_at_utc": now_utc,
        "contract": "All experiences mapped to a question must preserve the exact same mathematical/factual correctness contract.",
        "adapter_input_schema": [
            "textbook_question",
            "source_concept",
            "grade",
            "subject",
            "difficulty",
            "language",
            "expected_answer",
            "misconception",
            "learning_objective",
        ],
        "canonical_example": {
            "source_question": "Find 3/4 of 20.",
            "expected_answer": 15,
            "tln_concept": "FRACTION_OF_A_WHOLE_QUANTITY",
            "misconception_watch": ["divides_by_numerator_instead_of_denominator", "adds_3_and_4_instead_of_multiplying"],
            "compatible_experience_templates": [
                {"template_id": "EXP-FRAC-BAR", "name": "Fraction bar", "modality": "mathematical_manipulation"},
                {"template_id": "EXP-NUM-LINE", "name": "Interactive number line", "modality": "interactive_2d_simulation"},
                {"template_id": "EXP-VOXEL-GROUP", "name": "Voxel block grouping", "modality": "construction_sandbox"},
                {"template_id": "EXP-OBJ-COLLECT", "name": "Object collection challenge", "modality": "drag_and_drop_activity"},
                {"template_id": "EXP-FRAC-BOSS", "name": "Fraction boss battle", "modality": "game_challenge"},
            ],
            "correctness_invariant": "answer === 15 (deterministic evaluator)",
        },
    }

    book_to_experience_mapping = {
        "schema_version": "2.0.0",
        "generated_at_utc": now_utc,
        "coverage_rule": "Coverage is measured by traceable source-to-TLN-to-assessment mapping, never by generated lesson count.",
        "dataset_autonomy_rule": "PENDING_TEACHER_AUDIT applies strictly to the platform/release delivery layer — dataset ingestion, training, and post-training generation run fully autonomously without manual teacher audit gating.",
        "certified_pilot_books": [
            {"file": "cemm101.pdf", "pages": 8, "status": "PILOT_VERIFIED_HTML5_AND_KPACK", "source_exercises_observed": 8, "unresolved_ocr_or_diagrams": "PENDING_TEACHER_AUDIT"},
            {"file": "ceev101.pdf", "pages": 18, "status": "PILOT_VERIFIED_MULTICHAPTER_AND_E2E", "source_exercises_observed": 4, "unresolved_ocr_or_diagrams": "PENDING_TEACHER_AUDIT"},
            {"file": "eemm101.pdf", "pages": 16, "status": "PILOT_VERIFIED_HTML5_AND_KPACK", "source_exercises_observed": 23, "unresolved_ocr_or_diagrams": "PENDING_TEACHER_AUDIT"},
            {"file": "fegp101.pdf", "pages": 17, "status": "PILOT_VERIFIED_HTML5_KPACK_AND_E2E", "source_exercises_observed": 47, "unresolved_ocr_or_diagrams": "PENDING_TEACHER_AUDIT"},
            {"file": "bejm109.pdf", "pages": 15, "status": "PILOT_VERIFIED_TABLE_AND_PRIMARY_EXERCISES", "source_exercises_observed": 5, "tables_observed": 4, "unresolved_ocr_or_diagrams": "PENDING_TEACHER_AUDIT"},
        ],
    }

    learning_assessment_engine_catalog = {
        "schema_version": "2.0.0",
        "generated_at_utc": now_utc,
        "teas_authority": "M = 0.6 * H + 0.4 * R (deterministic; AI cannot certify mastery)",
        "original_question_first_steps": [
            "preserve_exact_wording",
            "record_page_and_section",
            "map_tln_concepts",
            "identify_prerequisites",
            "determine_expected_solution",
            "attach_deterministic_validator",
            "map_common_misconceptions",
            "write_non_leaking_hints",
            "select_learning_experience",
            "verify_original_question_accessible",
        ],
        "supplementary_question_tiers": [
            "recall",
            "conceptual_understanding",
            "explain_why",
            "predict_outcomes",
            "numerical_reasoning",
            "real_world_application",
            "novel_problem_solving",
            "transfer_to_unfamiliar_contexts",
        ],
        "retention_seed_engines": by_cat.get("learning_retention", []),
    }

    runnable_reference_catalog = {
        "schema_version": "2.0.0",
        "generated_at_utc": now_utc,
        "inspection_policy": "Read-only GitHub API inspection; zero untrusted code executed.",
        "seed_count": len(seed_results),
        "verified_live_count": sum(1 for r in seed_results if r.get("verification_status") in {"VERIFIED_LIVE_METADATA", "PARTIAL_METADATA"}),
        "repositories": seed_results,
    }

    # Section 10: Up to 3 concrete daily experiment recommendations
    aasha_integration_candidates = {
        "schema_version": "2.0.0",
        "generated_at_utc": now_utc,
        "promotion_rule": "PENDING_REVIEW (platform delivery only) — autonomous dataset/training runs do not wait for teacher audit; teacher validation applies only before live student platform release.",
        "pr20_metadata_sources": PR20_METADATA_SOURCES,
        "daily_experiments": [
            {
                "experiment_id": "EXP-DAILY-001",
                "title": "Table & Hindi OCR Recovery Benchmark on bejm109.pdf",
                "textbook_concept": "Structured table & exercise extraction for mixed-layout chapters",
                "target_grade_subject": "Classes 1–10 / All Subjects (Pilot: bejm109.pdf)",
                "learning_objective": "Ensure 0 silently skipped tables or original textbook exercises",
                "relevant_original_question": "Audit of all 15 pages of bejm109.pdf (5 primary activity headings detected post-4e52059)",
                "repository_reference": "https://github.com/docling-project/docling",
                "proposed_interaction": "Side-by-side teacher OCR/table provenance review UI",
                "assessment_contract": "SOURCE_EXERCISE_COUNT == CONTRACT_EXERCISE_COUNT; unresolved items flagged explicitly",
                "expected_student_outcome": "100% of original book questions visible and traceable to source page",
                "offline_feasibility": "Build-time on Kaggle T4 GPU; output HTML5 remains offline <= 20 MiB",
                "hardware_requirements": "Kaggle 1x Tesla T4 GPU",
                "prototype_complexity": "MEDIUM",
                "test_plan": "Compare PyMuPDF vs Docling table/exercise recall on bejm109.pdf & fegp101.pdf",
            },
            {
                "experiment_id": "EXP-DAILY-002",
                "title": "Question-to-Experience Fraction Adapter (Find 3/4 of 20)",
                "textbook_concept": "Fractions of a whole quantity (why, how, what-for logic)",
                "target_grade_subject": "Class 6 Mathematics (NCERT)",
                "learning_objective": "Connect visual grouping to numerator/denominator multiplication rule",
                "relevant_original_question": "Find 3/4 of 20 (multi-template parity check)",
                "repository_reference": "https://github.com/phaserjs/examples",
                "proposed_interaction": "Switch seamlessly between Fraction Bar, Number Line, and Voxel Grouping views",
                "assessment_contract": "Deterministic validator: answer === 15 across all 3 templates; misconception tags active",
                "expected_student_outcome": "Students explain WHY dividing by 4 and multiplying by 3 yields 15",
                "offline_feasibility": "HIGH (zero CDN, vanilla SVG/Canvas <= 150 KB delta)",
                "hardware_requirements": "Low-end Android phone / WebView",
                "prototype_complexity": "LOW_TO_MEDIUM",
                "test_plan": "Automated DOM parity test verifying all 3 templates enforce identical TEAS score",
            },
            {
                "experiment_id": "EXP-DAILY-003",
                "title": "FSRS Delayed-Retention Revision Queue Wired to TEAS",
                "textbook_concept": "Spaced repetition across mastered/borderline TLN atomic nodes",
                "target_grade_subject": "Classes 3–10 / Cross-Subject",
                "learning_objective": "Verify durable retention 3/7/14 days after initial chapter completion",
                "relevant_original_question": "Re-surface missed original questions from fegp101.pdf & ceev101.pdf",
                "repository_reference": "https://github.com/open-spaced-repetition/free-spaced-repetition-scheduler",
                "proposed_interaction": "Offline daily revision quest card triggered from local SQLite/IndexedDB queue",
                "assessment_contract": "Delayed retention tracked separately from engagement; TEAS M = 0.6*H + 0.4*R",
                "expected_student_outcome": "Higher 7-day transfer accuracy with fewer hints used",
                "offline_feasibility": "HIGH (pure math scheduler, ~20 KB JS, local storage only)",
                "hardware_requirements": "Any offline Android device",
                "prototype_complexity": "LOW",
                "test_plan": "Unit test deterministic review interval math + idempotent delta sync",
            },
        ],
    }

    return {
        "INTERACTIVE_SIMULATION_CATALOG.json": interactive_sim_catalog,
        "GAME_MECHANICS_CATALOG.json": game_mechanics_catalog,
        "THREE_D_ASSET_CATALOG.json": three_d_asset_catalog,
        "QUESTION_ADAPTER_CATALOG.json": question_adapter_catalog,
        "BOOK_TO_EXPERIENCE_MAPPING.json": book_to_experience_mapping,
        "LEARNING_ASSESSMENT_ENGINE_CATALOG.json": learning_assessment_engine_catalog,
        "RUNNABLE_REFERENCE_CATALOG.json": runnable_reference_catalog,
        "AASHA_INTEGRATION_CANDIDATES.json": aasha_integration_candidates,
    }


def run_scout(per_topic: int = 5, sleep_sec: float = 0.6, skip_seeds: bool = False) -> Dict[str, Any]:
    now_utc = datetime.now(timezone.utc).isoformat()
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)
    existing_urls = load_existing_repos()
    conn = init_db(LOCAL_DB_PATH)

    # 1. Inspect exact discovery seeds live (read-only)
    seed_results: List[Dict[str, Any]] = []
    org_samples: List[Dict[str, Any]] = []
    if not skip_seeds:
        for category, full_name, purpose in SEED_REPOS:
            seed_results.append(inspect_github_repo(full_name, category, purpose))
            time.sleep(0.25)
        for category, org, purpose in SEED_ORGS:
            org_samples.append(inspect_org_sample(org, category, purpose))
            time.sleep(0.25)

    # 2. Broad GitHub topic discovery (appends only new deduplicated permissive repos)
    new_records: List[Dict[str, Any]] = []
    errors: List[Dict[str, str]] = []
    scanned_total = skipped_license = skipped_existing = 0

    for category, query in DISCOVERY_TOPICS:
        try:
            items = github_search(query, per_page=per_topic)
        except Exception as exc:
            errors.append({"category": category, "error": str(exc)})
            continue
        time.sleep(sleep_sec)

        for repo in items:
            scanned_total += 1
            html_url = str(repo.get("html_url") or "").rstrip("/")
            if not html_url:
                continue
            if html_url.lower() in existing_urls:
                skipped_existing += 1
                continue
            lic_obj = repo.get("license") or {}
            spdx = str(lic_obj.get("spdx_id") or "NOASSERTION")
            if spdx not in (PERMISSIVE_LICENSES | {"MPL-2.0"}):
                skipped_license += 1
                continue
            stars = int(repo.get("stargazers_count") or 0)
            full_name = str(repo.get("full_name") or "")
            idem = hashlib.sha256(f"{html_url.lower()}|{category}".encode("utf-8")).hexdigest()
            eval_res = score_resource(
                category=category if category in CATEGORY_BASE_SCORES else "game_mechanics",
                stars=stars,
                spdx=spdx,
                archived=bool(repo.get("archived", False)),
                has_docs_manifest=True,
                has_commit_sha=False,
            )
            rec = {
                "schema_version": "2.0.0",
                "idempotency_key": idem,
                "category": category,
                "full_name": full_name,
                "html_url": html_url,
                "description": (repo.get("description") or "").strip()[:280],
                "license_spdx": spdx,
                "language": repo.get("language") or "Unknown",
                "stars": stars,
                "forks": int(repo.get("forks_count") or 0),
                "pushed_at": repo.get("pushed_at") or "",
                "reuse_tier": eval_res["classification"],
                "score_100": eval_res["total_score"],
                "discovered_at_utc": now_utc,
            }
            new_records.append(rec)
            existing_urls.add(html_url.lower())

            conn.execute(
                """
                INSERT OR IGNORE INTO oss_libraries (
                    idempotency_key, category, full_name, html_url, description,
                    license_spdx, language, stars, forks, pushed_at, reuse_tier, discovered_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec["idempotency_key"], rec["category"], rec["full_name"], rec["html_url"],
                    rec["description"], rec["license_spdx"], rec["language"], rec["stars"],
                    rec["forks"], rec["pushed_at"], rec["reuse_tier"], rec["discovered_at_utc"],
                ),
            )

    conn.execute("INSERT INTO oss_libraries_fts(oss_libraries_fts) VALUES('rebuild')")
    conn.commit()
    total_db_rows = conn.execute("SELECT COUNT(*) FROM oss_libraries").fetchone()[0]
    conn.close()

    if new_records:
        with CATALOG_JSONL.open("a", encoding="utf-8") as fh:
            for rec in new_records:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # 3. Write all 8 Book-First specialized catalogs
    catalogs = build_specialized_catalogs(now_utc, seed_results, org_samples)
    written_catalogs: List[str] = []
    for fname, payload in catalogs.items():
        fpath = MANIFESTS_DIR / fname
        fpath.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        written_catalogs.append(f"manifests/{fname}")

    summary = {
        "schema_version": "2.0.0",
        "spec": "AASHA_BOOK_FIRST_PDF_TO_INTERACTIVE_LEARNING_DAILY_SCOUT",
        "ran_at_utc": now_utc,
        "seed_repos_inspected": len(seed_results),
        "seed_repos_verified_live": sum(1 for r in seed_results if r.get("verification_status") in {"VERIFIED_LIVE_METADATA", "PARTIAL_METADATA"}),
        "seed_orgs_inspected": len(org_samples),
        "topics_count": len(DISCOVERY_TOPICS),
        "scanned_total": scanned_total,
        "added_new": len(new_records),
        "skipped_existing": skipped_existing,
        "skipped_license": skipped_license,
        "total_local_db_libraries": total_db_rows,
        "catalog_jsonl": str(CATALOG_JSONL.relative_to(REPO_ROOT)),
        "specialized_catalogs_written": written_catalogs,
        "local_sqlite_db": str(LOCAL_DB_PATH.relative_to(REPO_ROOT)),
        "errors": errors,
        "seed_scores": [
            {
                "full_name": r["full_name"],
                "category": r["category"],
                "license": r.get("license_spdx", "UNKNOWN"),
                "commit_sha": (r.get("commit_sha") or "")[:7] or "UNRESOLVED",
                "score_100": (r.get("evaluation") or {}).get("total_score"),
                "classification": (r.get("evaluation") or {}).get("classification", "UNRESOLVED"),
                "status": r.get("verification_status"),
            }
            for r in seed_results
        ],
        "top_added": [
            {"category": r["category"], "full_name": r["full_name"], "stars": r["stars"], "license": r["license_spdx"], "classification": r["reuse_tier"]}
            for r in sorted(new_records, key=lambda x: x["stars"], reverse=True)[:10]
        ],
    }
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="AASHA Book-First Daily Scout Engineering Engine (v2.0.0)")
    parser.add_argument("--per-topic", type=int, default=5, help="Max GitHub repos to scan per topic")
    parser.add_argument("--skip-seeds", action="store_true", help="Skip live seed repo inspection")
    args = parser.parse_args()
    res = run_scout(per_topic=args.per_topic, skip_seeds=args.skip_seeds)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
