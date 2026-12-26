"""Deterministic curriculum metadata coverage audit.

This measures catalogue metadata presence only. It is not proof of syllabus
completeness, textbook availability, learning-objective coverage, or quality.
"""
from __future__ import annotations
import argparse, hashlib, json, re, sqlite3
from pathlib import Path
from typing import Any

DEFAULT_DB = Path("data/k12_resource_registry.sqlite3")
DEFAULT_REQUIREMENTS = Path("config/k12_curriculum_requirements.json")
AUDIT_SCHEMA = """
CREATE TABLE IF NOT EXISTS curriculum_coverage_audits (
 audit_id TEXT PRIMARY KEY, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 requirements_sha256 TEXT NOT NULL, result_json TEXT NOT NULL
);
"""

def _normal(value: Any) -> str:
    return " ".join(str(value or "").strip().casefold().replace("_", " ").split())

def _grade(value: Any):
    text = str(value or "").strip().casefold()
    if text in {"k", "kindergarten"}:
        return None
    match = re.search(r"(?<!\d)(1[0-2]|[1-9])(?!\d)", text)
    return int(match.group(1)) if match else None

def _has_edition(metadata_json: str) -> bool:
    try:
        metadata = json.loads(metadata_json or "{}")
    except (TypeError, json.JSONDecodeError):
        return False
    return any(str(metadata.get(key, "")).strip()
               for key in ("edition", "edition_name", "publication_year", "edition_year"))


def load_requirements(path: Path = DEFAULT_REQUIREMENTS):
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != "1.0.0":
        raise ValueError("Unsupported curriculum requirements schema")
    for key in ("boards", "subjects", "mediums", "academic_years", "grades"):
        if not isinstance(payload.get(key), list) or not payload[key]:
            raise ValueError(f"requirements.{key} must be a non-empty list")
    grades = payload["grades"]
    if any(not isinstance(g, int) or g < 1 or g > 12 for g in grades) or len(set(grades)) != len(grades):
        raise ValueError("requirements.grades must contain unique integers from 1 to 12")
    return payload

def audit_coverage(db_path: Path = DEFAULT_DB, requirements_path: Path = DEFAULT_REQUIREMENTS):
    requirements = load_requirements(requirements_path)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(
            """SELECT a.*, s.title AS source_title, s.canonical_url AS source_url,
            s.rights_status AS source_rights, s.reuse_policy
            FROM resource_assets a JOIN resource_sources s USING(source_id)""")]
    expected = [
        {"board": b, "subject": s, "medium": m, "academic_year": y, "grade": g}
        for b in requirements["boards"] for s in requirements["subjects"]
        for m in requirements["mediums"] for y in requirements["academic_years"]
        for g in requirements["grades"]
    ]
    cells = []
    for cell in expected:
        candidates = []
        for row in rows:
            if (_normal(row["board"]) == _normal(cell["board"])
                and _normal(row["subject"]) == _normal(cell["subject"])
                and _normal(row["medium"]) == _normal(cell["medium"])
                and _grade(row["grade"]) == cell["grade"]
                and _normal(row["academic_year"]) == _normal(cell["academic_year"])):
                candidates.append(row)
        if not candidates:
            status = "gap"
        elif any(not _has_edition(r.get("metadata_json", "{}")) for r in candidates):
            status = "metadata_present_edition_unverified"
        elif any(r["rights_status"] == "approved" and r["source_rights"] == "approved"
                 and r["reuse_policy"] != "metadata_only" for r in candidates):
            status = "metadata_present_rights_approved"
        else:
            status = "metadata_present_rights_unverified"
        cells.append({**cell, "status": status,
            "asset_ids": [r["asset_id"] for r in candidates],
            "source_ids": sorted({r["source_id"] for r in candidates})})
    keys = ("gap", "metadata_present_edition_unverified", "metadata_present_rights_unverified", "metadata_present_rights_approved")
    totals = {key: sum(c["status"] == key for c in cells) for key in keys}
    total = len(cells)
    result = {
        "schema_version": "1.0.0",
        "measurement": "catalogue_metadata_presence_only",
        "not_a_claim_of": ["textbook_content_completeness", "syllabus_completeness",
            "learning_objective_coverage", "assessment_coverage", "licence_legal_opinion"],
        "expected_cells": total, "totals": totals,
        "metadata_presence_count": total - totals["gap"],
        "metadata_presence_ratio": round((total - totals["gap"]) / total, 4) if total else 0.0,
        "requirements": requirements, "cells": cells
    }
    canonical = json.dumps(result, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    audit_id = hashlib.sha256(canonical.encode()).hexdigest()
    with sqlite3.connect(db_path) as conn:
        conn.executescript(AUDIT_SCHEMA)
        conn.execute("INSERT INTO curriculum_coverage_audits(audit_id,requirements_sha256,result_json) VALUES(?,?,?)",
            (audit_id, hashlib.sha256(requirements_path.read_bytes()).hexdigest(), canonical))
    result["audit_id"] = audit_id
    return result

def main():
    parser = argparse.ArgumentParser(description="Audit K-12 catalogue metadata coverage")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--requirements", type=Path, default=DEFAULT_REQUIREMENTS)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = audit_coverage(args.db, args.requirements)
    output = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
    print(output)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
