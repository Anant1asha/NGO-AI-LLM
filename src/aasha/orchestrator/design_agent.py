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


def _merge_custom_material(
    base_material: Dict[str, Any],
    custom_material: Dict[str, Any],
) -> Dict[str, Any]:
    merged = dict(base_material)

    study_sections = custom_material.get("study_sections")
    if isinstance(study_sections, list) and study_sections:
        concepts: List[Dict[str, str]] = []
        for idx, sec in enumerate(study_sections, start=1):
            if isinstance(sec, dict):
                t_en = str(sec.get("title_en") or sec.get("title") or f"Section {idx}")
                t_hi = str(sec.get("title_hi") or t_en)
                b_en = str(sec.get("body_en") or sec.get("body") or sec.get("text") or "")
                b_hi = str(sec.get("body_hi") or b_en)
            else:
                t_en = f"Section {idx}"
                t_hi = f"अनुभाग {idx}"
                b_en = str(sec)
                b_hi = b_en
            concepts.append({
                "title_en": t_en,
                "title_hi": t_hi,
                "body_en": b_en,
                "body_hi": b_hi,
            })
        merged["concepts"] = concepts
        merged["study_sections"] = study_sections

    key_terms = custom_material.get("key_terms")
    if isinstance(key_terms, list) and key_terms:
        glossary: List[Dict[str, str]] = []
        for term in key_terms:
            if isinstance(term, dict):
                en_val = str(term.get("en") or term.get("term") or "").strip()
                hi_val = str(term.get("hi") or term.get("definition") or en_val).strip()
                if en_val:
                    glossary.append({"en": en_val, "hi": hi_val})
            else:
                val = str(term).strip()
                if val:
                    glossary.append({"en": val, "hi": val})
        if glossary:
            merged["glossary"] = glossary
        merged["key_terms"] = key_terms

    worked_examples = custom_material.get("worked_examples")
    if isinstance(worked_examples, list) and worked_examples:
        normalized_ex: List[Dict[str, str]] = []
        for ex in worked_examples:
            if isinstance(ex, dict):
                q_val = str(ex.get("q") or ex.get("question") or "").strip()
                sol_val = str(ex.get("sol") or ex.get("solution") or ex.get("answer") or "").strip()
                if q_val:
                    normalized_ex.append({"q": q_val, "sol": sol_val})
            else:
                normalized_ex.append({"q": str(ex), "sol": ""})
        if normalized_ex:
            merged["worked_examples"] = normalized_ex

    summary_en = custom_material.get("summary_en")
    if summary_en:
        merged["summary_en"] = str(summary_en)
        merged["inquiry_hook_en"] = str(summary_en)

    summary_hi = custom_material.get("summary_hi")
    if summary_hi:
        merged["summary_hi"] = str(summary_hi)
        merged["inquiry_hook_hi"] = str(summary_hi)

    for optional_key in ("chapter_ref", "learning_outcomes", "iks_note", "svg_diagram"):
        if custom_material.get(optional_key):
            merged[optional_key] = custom_material[optional_key]

    return merged


def build_chapter_design_spec(
    chapter_id: str,
    subject: str,
    grade: int,
    topic: str,
    bilingual_qa: List[Dict[str, Any]] | None = None,
    custom_material: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    selection = select_simulation_tier(subject, grade, topic)
    qa_items = bilingual_qa or generate_k12_bilingual_qa(
        subject, grade, topic, chapter_id=chapter_id
    )
    ncert_material = get_ncert_chapter_material(chapter_id, subject, grade, topic)
    if custom_material is not None:
        ncert_material = _merge_custom_material(ncert_material, custom_material)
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
