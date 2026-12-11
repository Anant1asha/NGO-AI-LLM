"""
K-12 Batch Curriculum Compiler (Class 1 to Class 12)
Builds and gate-verifies all 28 NCERT/NEP 2020 offline HTML5 bundles across Class 1 to Class 12
into HITL_REVIEW_QUEUE/ and writes K12_CURRICULUM_INDEX.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

_SRC_DIR = Path(__file__).resolve().parents[2]
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from aasha.orchestrator.aasha_colab_v2_runner import run_colab_v2_cycle

DEFAULT_K12_CHAPTER_SPECS: List[Tuple[str, str, int, str]] = [
    ("NCERT-G01-MATH-COUNT", "math", 1, "Counting and Numbers"),
    ("NCERT-G02-MATH-PATTERNS", "math", 2, "Patterns and Skip Counting"),
    ("NCERT-G03-MATH-FAIR-SHARE", "math", 3, "Fair Share Halves and Quarters"),
    ("NCERT-G04-MATH-FRACTIONS", "math", 4, "Fractions"),
    ("NCERT-G05-MATH-AREA-BOUNDARY", "math", 5, "Area and Its Boundary"),
    ("NCERT-G06-MATH-FRACTIONS", "math", 6, "Fractions and Equivalence"),
    ("NCERT-G07-SCI-ELECTRIC", "science", 7, "Electric Current and Its Effects"),
    ("NCERT-G08-MATH-COMPARING-QUANTITIES", "math", 8, "Comparing Quantities and Compound Interest"),
    ("NCERT-G09-BIO-HEART-3D", "biology", 9, "Human Heart 3D Anatomy"),
    ("NCERT-G10-SCI-ELECTRICITY", "science", 10, "Electricity and Ohm's Law"),
    ("NCERT-G11-CHEM-BONDING", "chemistry", 11, "Chemical Bonding and Molecular Structure"),
    ("NCERT-G12-PHY-ELECTROSTATICS", "physics", 12, "Electrostatics and Gauss Law"),
    ("NCERT-G06-SCI-MAGNETS", "science", 6, "Fun with Magnets"),
    ("NCERT-G08-SCI-FORCE-PRESSURE", "science", 8, "Force and Pressure"),
    ("NCERT-G09-MATH-LINEAR-EQ", "math", 9, "Linear Equations in Two Variables"),
    ("NCERT-G10-MATH-QUADRATICS", "math", 10, "Quadratic Equations"),
    ("NCERT-G11-PHY-KINEMATICS", "physics", 11, "Motion in a Straight Line and Projectile Kinematics"),
    ("NCERT-G11-MATH-TRIGONOMETRY", "math", 11, "Trigonometric Functions and Unit Circle"),
    ("NCERT-G12-MATH-CALCULUS", "math", 12, "Derivatives and Integrals"),
    ("NCERT-G12-CS-ALGORITHMS", "computer_science", 12, "Searching, Sorting and Complexity"),
    ("NCERT-G08-GEO-RESOURCES", "geography", 8, "Resources and Sustainable Conservation"),
    ("NCERT-G09-ECON-PALAMPUR", "economics", 9, "The Story of Village Palampur and Factors of Production"),
    ("NCERT-G10-CHEM-ACIDS-BASES", "chemistry", 10, "Acids, Bases, Salts and the pH Scale"),
    ("NCERT-G10-BIO-HEREDITY", "biology", 10, "Heredity and Mendelian Genetics"),
    ("NCERT-G01-HIN-VARNAMALA", "hindi", 1, "Swar and Vyanjan Phonics (Sarangi)"),
    ("NCERT-G03-EVS-WATER", "evs", 3, "Water O' Water and Conservation"),
    ("NCERT-G04-MATH-MULTIPLICATION", "math", 4, "Multiplication and Equal Groups"),
    ("NCERT-G05-EVS-PLANTS", "evs", 5, "Seeds, Germination and Dispersal"),
]


def compile_all_k12_chapters(
    repo_root: Path,
    state_path: Path,
    chapter_specs: List[Tuple[str, str, int, str]] | None = None,
) -> Dict[str, Any]:
    specs = chapter_specs or DEFAULT_K12_CHAPTER_SPECS
    results: List[Dict[str, Any]] = []
    for cid, subj, grade, topic in specs:
        res = run_colab_v2_cycle(
            repo_root=repo_root,
            state_path=state_path,
            chapter_id=cid,
            subject=subj,
            grade=grade,
            topic=topic,
        )
        gate = res.get("gate_report") or {}
        results.append(
            {
                "chapter_id": cid,
                "subject": subj,
                "grade": grade,
                "topic": topic,
                "tier": res.get("tier"),
                "engine": res.get("engine"),
                "bytes": gate.get("bytes", 0),
                "ok": bool(res.get("ok")),
                "hitl_bundle": Path(str(res.get("hitl_bundle", ""))).name,
            }
        )

    index_path = repo_root / "HITL_REVIEW_QUEUE" / "K12_CURRICULUM_INDEX.json"
    index_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "aasha.k12.curriculum.index.v1",
        "total_chapters": len(results),
        "all_passed": all(r["ok"] for r in results),
        "grades_covered": sorted({r["grade"] for r in results}),
        "chapters": results,
    }
    index_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    _repo_root = Path(__file__).resolve().parents[3]
    _state_path = _repo_root / "docs" / "archive" / "state" / "PC_ANTIGRAVITY_STATE.json"
    _summary = compile_all_k12_chapters(_repo_root, _state_path)
    print(json.dumps(_summary, indent=2))
