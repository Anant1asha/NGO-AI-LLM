"""Deterministic path/metadata normalizer for acquired K-12 resource registry rows.

Populates board, grade, subject, and medium strictly from verified upstream paths
and README metadata. Never fabricates academic_year, edition, or rights_status.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any

DEFAULT_DB = Path("data/k12_resource_registry.sqlite3")
DEFAULT_REQUIREMENTS = Path("config/k12_curriculum_requirements.json")

NCERT_MEDIUM_CODE = {
    "e": "English",
    "h": "Hindi",
    "u": "Urdu",
    "s": "Sanskrit",
}

SUBJECT_MAP = {
    "mathematics": "Mathematics",
    "maths": "Mathematics",
    "math": "Mathematics",
    "ganit": "Mathematics",
    "science": "Science",
    "vigyan": "Science",
    "social_science": "Social Science",
    "social_studies": "Social Science",
    "sst": "Social Science",
    "english": "English",
    "hindi": "Hindi",
    "evs": "EVS",
    "environmental_studies": "EVS",
    "history": "History",
    "geography": "Geography",
    "political_science": "Political Science",
    "economics": "Economics",
    "physics": "Physics",
    "chemistry": "Chemistry",
    "biology": "Biology",
    "computer_science": "Computer Science",
    "accountancy": "Accountancy",
    "business_studies": "Business Studies",
    "psychology": "Psychology",
    "sociology": "Sociology",
    "sanskrit": "Sanskrit",
    "urdu": "Urdu",
    "arts": "Arts",
    "fine_art": "Fine Art",
    "home_science": "Home Science",
    "basic_computer_skills": "Basic Computer Skills",
}

NIOS_LEVEL_GRADE = {
    "secondary": "10",
    "senior_secondary": "12",
    "obe_level_c": "8",
}

CLASS_RE = re.compile(r"class[_ -]?0?(1[0-2]|[1-9])(?!\d)", re.IGNORECASE)
NCERT_BOOK_CODE_RE = re.compile(r"__([a-z])([ehus])[a-z0-9]+$", re.IGNORECASE)
NIOS_SUBJ_RE = re.compile(r"^[a-z]?\d+_(.+)$", re.IGNORECASE)
ANUVAAD_ZIP_RE = re.compile(
    r"^(NCERT|ebalbharti)_Class-(1[0-2]|[1-9])_([A-Za-z]+)\.zip$", re.IGNORECASE
)


def _norm_subject(raw: str) -> str:
    key = raw.strip().lower().replace("-", "_").replace(" ", "_")
    if key in SUBJECT_MAP:
        return SUBJECT_MAP[key]
    for token, canonical in (
        ("mathematics", "Mathematics"),
        ("maths", "Mathematics"),
        ("science", "Science"),
        ("social_science", "Social Science"),
        ("social_studies", "Social Science"),
        ("english", "English"),
        ("hindi", "Hindi"),
        ("environmental_studies", "EVS"),
        ("evs", "EVS"),
    ):
        if token in key:
            return canonical
    return raw.replace("_", " ").strip().title()


def _norm_medium(raw: str) -> str:
    clean = raw.strip().replace("_", " ")
    if not clean:
        return ""
    return clean.title()


def _extract_grade(text: str) -> str:
    match = CLASS_RE.search(text or "")
    return match.group(1) if match else ""


def parse_hf_path(external_id: str) -> dict[str, str]:
    parts = external_id.split("/")
    if len(parts) < 2:
        return {}
    top = parts[0].lower()

    if top == "ncert" and len(parts) >= 4:
        grade = _extract_grade(parts[1])
        subj_raw = parts[2]
        subject = _norm_subject(subj_raw)
        book_dir = parts[3]
        medium = ""
        m = NCERT_BOOK_CODE_RE.search(book_dir)
        if m:
            medium = NCERT_MEDIUM_CODE.get(m.group(2).lower(), "")
        if not medium:
            if subj_raw.lower() == "english":
                medium = "English"
            elif subj_raw.lower() == "hindi":
                medium = "Hindi"
            elif subj_raw.lower() == "urdu":
                medium = "Urdu"
            elif subj_raw.lower() == "sanskrit":
                medium = "Sanskrit"
        return {
            "board": "NCERT",
            "grade": grade,
            "subject": subject,
            "medium": medium,
            "extraction_note": "parsed_from_hf_ncert_path",
        }

    if top == "ncert_other_mediums" and len(parts) >= 5:
        return {
            "board": "NCERT",
            "medium": _norm_medium(parts[1]),
            "grade": _extract_grade(parts[2]),
            "subject": _norm_subject(parts[3]),
            "extraction_note": "parsed_from_hf_ncert_other_mediums_path",
        }

    if top == "states" and len(parts) >= 5:
        state_key = parts[1].lower()
        board = "UPMSP" if state_key == "uttar_pradesh" else f"STATE:{state_key.upper()}"
        return {
            "board": board,
            "medium": _norm_medium(parts[2]),
            "grade": _extract_grade(parts[3]),
            "subject": _norm_subject(parts[4]),
            "extraction_note": "parsed_from_hf_states_path",
        }

    if top == "nios" and len(parts) >= 4:
        level = parts[2].lower()
        subj_dir = parts[3]
        sm = NIOS_SUBJ_RE.match(subj_dir)
        subj_raw = sm.group(1) if sm else subj_dir
        return {
            "board": "NIOS",
            "medium": _norm_medium(parts[1]),
            "grade": NIOS_LEVEL_GRADE.get(level, ""),
            "subject": _norm_subject(subj_raw),
            "extraction_note": f"parsed_from_hf_nios_path:{level}",
        }

    return {}


def parse_anuvaad(external_id: str, metadata: dict[str, Any]) -> dict[str, str]:
    filename = external_id.rstrip("/").split("/")[-1]
    m = ANUVAAD_ZIP_RE.match(filename)
    if m:
        board_raw, grade, lang = m.groups()
        board = "NCERT" if board_raw.lower() == "ncert" else "eBalbharati"
        return {
            "board": board,
            "grade": grade,
            "subject": "",
            "medium": _norm_medium(lang),
            "extraction_note": "parsed_from_anuvaad_zip_name",
        }
    board = "NCERT" if "ncert" in filename.lower() else ("eBalbharati" if "ebalbharti" in filename.lower() else "")
    grade = _extract_grade(metadata.get("label", "") or filename)
    medium = _norm_medium(metadata.get("language_heading", ""))
    if board or grade or medium:
        return {
            "board": board,
            "grade": grade,
            "subject": "",
            "medium": medium,
            "extraction_note": "parsed_from_anuvaad_readme_metadata",
        }
    return {}


def normalize_registry(db_path: Path = DEFAULT_DB) -> dict[str, Any]:
    updated = 0
    by_source = Counter()
    by_board = Counter()
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT asset_id, source_id, external_id, board, grade, subject, medium, academic_year, metadata_json "
            "FROM resource_assets"
        ).fetchall()
        updates = []
        for r in rows:
            meta = json.loads(r["metadata_json"] or "{}")
            parsed: dict[str, str] = {}
            if r["source_id"] == "hf.indian-school-textbooks-corpus":
                parsed = parse_hf_path(r["external_id"])
            elif r["source_id"] == "github.project-anuvaad.anuvaad-ocr-corpus":
                parsed = parse_anuvaad(r["external_id"], meta)
            if not parsed:
                continue
            new_board = parsed.get("board") or r["board"]
            new_grade = parsed.get("grade") or r["grade"]
            new_subject = parsed.get("subject") if parsed.get("subject") is not None else r["subject"]
            new_medium = parsed.get("medium") or r["medium"]
            meta["normalizer_note"] = parsed["extraction_note"]
            updates.append(
                (
                    new_board,
                    new_grade,
                    new_subject,
                    new_medium,
                    json.dumps(meta, ensure_ascii=False, sort_keys=True),
                    r["asset_id"],
                )
            )
            by_source[r["source_id"]] += 1
            by_board[new_board] += 1
        conn.executemany(
            "UPDATE resource_assets SET board=?, grade=?, subject=?, medium=?, metadata_json=? WHERE asset_id=?",
            updates,
        )
        updated = len(updates)
        conn.commit()
    return {
        "updated_rows": updated,
        "by_source": dict(by_source),
        "by_board_top15": dict(by_board.most_common(15)),
    }


def year_agnostic_coverage_summary(
    db_path: Path = DEFAULT_DB,
    requirements_path: Path = DEFAULT_REQUIREMENTS,
) -> dict[str, Any]:
    req = json.loads(requirements_path.read_text(encoding="utf-8"))
    boards = req["boards"]
    subjects = req["subjects"]
    mediums = req["mediums"]
    grades = req["grades"]

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT source_id, board, grade, subject, medium, academic_year FROM resource_assets"
        ).fetchall()

    def _norm(v: Any) -> str:
        return " ".join(str(v or "").strip().casefold().replace("_", " ").split())

    index: dict[tuple[str, str, str, str], int] = Counter()
    anuvaad_board_grade_med: dict[tuple[str, str, str], int] = Counter()
    for r in rows:
        b = _norm(r["board"])
        g = str(r["grade"] or "").strip()
        s = _norm(r["subject"])
        m = _norm(r["medium"])
        if b and g and s and m:
            index[(b, g, s, m)] += 1
        elif r["source_id"] == "github.project-anuvaad.anuvaad-ocr-corpus" and b and g and m:
            anuvaad_board_grade_med[(b, g, m)] += 1

    matched = 0
    by_board = Counter()
    by_board_grade_missing = []
    for b in boards:
        b_hit = 0
        for g in grades:
            for s in subjects:
                for m in mediums:
                    cnt = index.get((_norm(b), str(g), _norm(s), _norm(m)), 0)
                    if cnt > 0:
                        matched += 1
                        b_hit += 1
                    else:
                        if b == "NCERT" and g in (1, 2, 3, 4, 5) and m in ("English", "Hindi"):
                            if anuvaad_board_grade_med.get((_norm(b), str(g), _norm(m)), 0) > 0:
                                by_board_grade_missing.append((b, g, s, m, "anuvaad_multi_subject_zip_exists"))
        by_board[b] = b_hit

    total = len(boards) * len(grades) * len(subjects) * len(mediums)
    return {
        "total_cells": total,
        "year_agnostic_exact_subject_matches": matched,
        "year_agnostic_coverage_ratio": round(matched / total, 4) if total else 0.0,
        "matched_cells_by_board": dict(by_board),
        "ncert_g1_to_g5_covered_by_anuvaad_multi_subject_zips": len(
            set((g, m) for _, g, _, m, _ in by_board_grade_missing)
        ),
        "note": "academic_year and edition left blank where upstream manifest omits them; strict PR #20 coverage.py still gates on academic_year='2026-27'.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Normalize acquired K-12 metadata rows")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--requirements", type=Path, default=DEFAULT_REQUIREMENTS)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    norm_res = normalize_registry(args.db)
    cov_res = year_agnostic_coverage_summary(args.db, args.requirements)
    payload = {"normalization": norm_res, "year_agnostic_coverage": cov_res}
    out = json.dumps(payload, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(out + "\n", encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
