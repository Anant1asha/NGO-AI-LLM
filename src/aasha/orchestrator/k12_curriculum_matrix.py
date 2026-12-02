"""
K-12 NEP 2020 Curriculum Matrix & Competency Scaffolding (Nursery–Class 12)
Defines stage-appropriate pedagogy, simulation tiers, bilingual Hindi/English Q&A,
low-literacy audio hooks, and finger-scratchpad settings across all 4 NEP stages:
  - FOUNDATIONAL_K_2 (Nursery–Class 2)
  - PREPARATORY_3_5 (Class 3–5)
  - MIDDLE_6_8 (Class 6–8)
  - SECONDARY_9_12 (Class 9–12)
"""
from __future__ import annotations

from typing import Any, Dict, List


NEP_STAGE_PROFILES: Dict[str, Dict[str, Any]] = {
    "FOUNDATIONAL_K_2": {
        "grades": (-2, 2),
        "pedagogy": "Tactile, audio-first play, visual counting & phonics",
        "preferred_tier": "TIER_1_OSS_REPO",
        "default_engine": "GCompris",
        "audio_first": True,
        "scratchpad_enabled": True,
    },
    "PREPARATORY_3_5": {
        "grades": (3, 5),
        "pedagogy": "Guided discovery, visual manipulatives & everyday science",
        "preferred_tier": "TIER_1_OSS_REPO",
        "default_engine": "Sugarizer",
        "audio_first": True,
        "scratchpad_enabled": True,
    },
    "MIDDLE_6_8": {
        "grades": (6, 8),
        "pedagogy": "Interactive STEM inquiry, algebra plots & PhET virtual labs",
        "preferred_tier": "TIER_2_PHET_HTML5",
        "default_engine": "PhET-HTML5-Wrapped",
        "audio_first": False,
        "scratchpad_enabled": True,
    },
    "SECONDARY_9_12": {
        "grades": (9, 12),
        "pedagogy": "3D spatial/molecular labs, circuit analysis & board-exam mastery",
        "preferred_tier": "TIER_3_THREEJS_DRACO",
        "default_engine": "Three.js + Draco-GLB + WebAudio",
        "audio_first": False,
        "scratchpad_enabled": True,
    },
}


def resolve_nep_stage(grade: int) -> str:
    g = int(grade)
    if g <= 2:
        return "FOUNDATIONAL_K_2"
    if g <= 5:
        return "PREPARATORY_3_5"
    if g <= 8:
        return "MIDDLE_6_8"
    return "SECONDARY_9_12"


def generate_k12_bilingual_qa(subject: str, grade: int, topic: str) -> List[Dict[str, Any]]:
    stage = resolve_nep_stage(grade)
    return [
        {
            "id": f"Q1-{stage}",
            "en": f"[Concept] In {topic} (Class {grade}), what happens when you increase the primary simulation parameter?",
            "hi": f"[अवधारणा] {topic} (कक्षा {grade}) में, जब आप मुख्य सिमुलेशन मान बढ़ाते हैं तो क्या होता है?",
            "options_en": ["System response scales predictably", "No physical or mathematical change", "External network required"],
            "options_hi": ["सिस्टम का परिणाम नियम के अनुसार बदलता है", "कोई परिवर्तन नहीं होता", "बाहरी इंटरनेट आवश्यक है"],
            "correct_index": 0,
            "hint_en": "Adjust the simulation slider and watch the live readout.",
            "hint_hi": "सिमुलेशन स्लाइडर बदलें और लाइव रीडआउट देखें।",
        },
        {
            "id": f"Q2-{stage}",
            "en": f"[Application] Which offline tool lets you verify {topic} calculations step-by-step without internet?",
            "hi": f"[अनुप्रयोग] कौन-सा ऑफ़लाइन टूल आपको बिना इंटरनेट {topic} की गणना चरण-दर-चरण जाँचने देता है?",
            "options_en": ["Built-in Scratchpad & Simulation Lab", "Cloud-only API", "Disabled offline mode"],
            "options_hi": ["इन-बिल्ट स्क्रैचपैड और सिमुलेशन लैब", "केवल क्लाउड एपीआई", "ऑफ़लाइन मोड बंद"],
            "correct_index": 0,
            "hint_en": "Use the Canvas2D finger scratchpad right below the lab.",
            "hint_hi": "लैब के ठीक नीचे Canvas2D फ़िंगर स्क्रैचपैड का उपयोग करें।",
        },
    ]
