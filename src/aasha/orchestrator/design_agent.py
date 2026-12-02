"""
Reuse-First Design Agent (Nursery-Class 12)
Maps textbook chapter concepts, NCERT/NEP 2020 full-chapter study material,
and bilingual (Hindi/English) competency Q&A to the 3-Tier Simulation & 3D Architecture.
"""
from __future__ import annotations

from typing import Any, Dict, List

from aasha.orchestrator.k12_curriculum_matrix import (
    NEP_STAGE_PROFILES,
    generate_k12_bilingual_qa,
    resolve_nep_stage,
)
from aasha.orchestrator.ncert_curriculum_scraper_bank import get_ncert_chapter_material

TIER_ENGINE_CATALOG: Dict[str, Dict[str, Any]] = {
    "TIER_1_OSS_REPO": {
        "engines": ["GCompris", "Sugarizer", "JSXGraph", "CircuitJS", "Matter.js"],
        "best_use_case": "Early-grade games, geometry plots, DC/AC circuits, 2D rigid-body physics",
        "integration_method": "Adapt raw repo JS/HTML directly into learn_arena_assembler.py templates",
    },
    "TIER_2_PHET_HTML5": {
        "engines": ["PhET-Circuit-Construction-Kit", "PhET-States-of-Matter", "PhET-Fractions"],
        "best_use_case": "Heavy physics, chemistry, and math labs",
        "integration_method": "Wrap standalone bilingual HTML5 PhET sim packages with AASHA assessment hooks",
    },
    "TIER_3_THREEJS_DRACO": {
        "engines": ["Three.js", "Draco-GLB", "WebAudio", "Draco-WASM-Blob"],
        "best_use_case": "Biology anatomy, molecular geometry, spatial astronomy, custom 3D interactive scenes",
        "integration_method": "Pack self-hosted Draco WASM decoders + compressed .glb via Blob URLs <= 20 MiB",
    },
}


def select_simulation_tier(subject: str, grade: int, topic: str) -> Dict[str, Any]:
    subj = str(subject or "").strip().lower()
    top = str(topic or "").strip().lower()
    g = int(grade)
    nep_stage = resolve_nep_stage(g)

    if any(k in top for k in ("anatomy", "cell", "molecule", "molecular", "solar system", "astronomy", "3d", "heart", "bonding", "electrostatic", "gauss")):
        tier = "TIER_3_THREEJS_DRACO"
        engine = "Three.js + Draco-GLB + WebAudio"
    elif g >= 6 and any(k in top for k in ("states of matter", "phet", "ohms", "circuit construction", "wave", "atom")):
        tier = "TIER_2_PHET_HTML5"
        engine = "PhET-HTML5-Wrapped"
    elif any(k in top for k in ("circuit", "logic", "resistor")):
        tier = "TIER_1_OSS_REPO"
        engine = "CircuitJS"
    elif any(k in top for k in ("force", "motion", "gravity", "physics", "friction", "pendulum")):
        tier = "TIER_1_OSS_REPO"
        engine = "Matter.js"
    elif subj in ("math", "mathematics") or any(k in top for k in ("fraction", "geometry", "polynomial", "graph", "counting", "comparing")):
        tier = "TIER_1_OSS_REPO"
        engine = "GCompris" if g <= 5 else "JSXGraph"
    else:
        stage_profile = NEP_STAGE_PROFILES[nep_stage]
        tier = stage_profile["preferred_tier"]
        engine = stage_profile["default_engine"]

    return {
        "tier": tier,
        "engine": engine,
        "nep_stage": nep_stage,
        "stage_profile": NEP_STAGE_PROFILES[nep_stage],
        "tier_meta": TIER_ENGINE_CATALOG[tier],
        "subject": subj,
        "grade": g,
        "topic": topic,
    }


def build_chapter_design_spec(
    chapter_id: str,
    subject: str,
    grade: int,
    topic: str,
    bilingual_qa: List[Dict[str, Any]] | None = None,
) -> Dict[str, Any]:
    selection = select_simulation_tier(subject, grade, topic)
    qa_items = bilingual_qa or generate_k12_bilingual_qa(
        subject, grade, topic, chapter_id=chapter_id
    )
    ncert_material = get_ncert_chapter_material(chapter_id, subject, grade, topic)
    return {
        "schema_version": "aasha.chapter.design.v3",
        "chapter_id": str(chapter_id).strip().upper(),
        "subject": selection["subject"],
        "grade": selection["grade"],
        "nep_stage": selection["nep_stage"],
        "stage_pedagogy": selection["stage_profile"]["pedagogy"],
        "topic": str(topic).strip(),
        "tier": selection["tier"],
        "engine": selection["engine"],
        "ncert_material": ncert_material,
        "bilingual_qa": qa_items,
        "scratchpad_enabled": True,
        "bilingual_toggle": ["en", "hi"],
        "offline_only": True,
        "zero_external_urls": True,
        "max_bundle_bytes": 20_971_520,
    }
