#!/usr/bin/env python3
"""
Export the live .local/aasha_unified_assets.db and verified curriculum/training seeds
into the portable AASHA Unified Blueprint layout (00_catalog .. 07_training_pairs)
with conservative license_tier governance and strict school vs. vocational separation.

Read-only with respect to .local/aasha_unified_assets.db and canonical source PDFs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

ALLOWED_TIERS = (
    "TIER_1_COMMERCIAL_SAFE",
    "TIER_2_NGO_NONCOMMERCIAL",
    "TIER_2_COPYLEFT_ISOLATED",
    "TIER_3_PRIVATE_REFERENCE_ONLY",
)


def classify_license_tier(
    license_spdx: str,
    asset_type: str = "",
    title: str = "",
    source_ref: str = "",
) -> str:
    """Conservatively map SPDX/source metadata to the 4-tier AASHA governance enum."""
    lic = (license_spdx or "").strip().upper()
    blob = f"{asset_type} {title} {source_ref}".lower()

    # Raw NCERT/PSSCIVE textbooks and private reference assets never enter public builds
    if asset_type == "pilot_book" or (".pdf" in blob and "ncert" in blob):
        return "TIER_3_PRIVATE_REFERENCE_ONLY"

    # Unresolved, empty, NOASSERTION, or per-asset unverified rights fail closed to TIER_3
    if not lic or lic in ("NOASSERTION", "UNRESOLVED", "UNKNOWN") or "PER-ASSET" in lic or "VERIFY" in lic or "FILTER STRICTLY" in lic or "RETAIN COPYRIGHT" in lic:
        return "TIER_3_PRIVATE_REFERENCE_ONLY"

    # Copyleft isolation (e.g. GPL / LGPL)
    if "GPL" in lic or "AGPL" in lic:
        if "MIT OR LGPL" in lic:
            return "TIER_1_COMMERCIAL_SAFE"
        return "TIER_2_COPYLEFT_ISOLATED"

    # Non-commercial (e.g. PhET CC BY-NC 4.0, GeoGebra CC BY-NC-SA 4.0, OpenStax)
    if "NC" in lic or "NONCOMMERCIAL" in lic or "phet" in blob or "geogebra" in blob:
        return "TIER_2_NGO_NONCOMMERCIAL"

    # Clearly permissive licenses safe for both NGO and commercial builds
    if any(tok in lic for tok in ("MIT", "APACHE-2.0", "BSD", "ISC", "CC0-1.0", "CC-BY-4.0", "AASHA-INTERNAL")):
        return "TIER_1_COMMERCIAL_SAFE"

    return "TIER_3_PRIVATE_REFERENCE_ONLY"


def validate_concept_record(rec: Dict[str, Any]) -> List[str]:
    """Lightweight deterministic validator matching schemas/aasha_unified_blueprint_v1.schema.json."""
    errs: List[str] = []
    cid = str(rec.get("concept_id") or "")
    track = rec.get("track")
    fw = rec.get("framework")
    tier = rec.get("license_tier")
    if track not in ("school", "vocational"):
        errs.append(f"INVALID_TRACK: {track!r}")
    if tier not in ALLOWED_TIERS:
        errs.append(f"INVALID_LICENSE_TIER: {tier!r}")
    if track == "school":
        if not cid.startswith("IN.SCH."):
            errs.append(f"SCHOOL_PREFIX_VIOLATION: {cid!r}")
        if fw != "NCF-SE-2023":
            errs.append(f"SCHOOL_FRAMEWORK_VIOLATION: {fw!r}")
        for req in ("board", "stage", "grade", "subject", "learning_outcomes"):
            if rec.get(req) in (None, ""):
                errs.append(f"MISSING_SCHOOL_FIELD: {req}")
    elif track == "vocational":
        if not cid.startswith("IN.VOC.NCVET."):
            errs.append(f"VOCATIONAL_PREFIX_VIOLATION: {cid!r}")
        if fw != "NCVET-NSQF":
            errs.append(f"VOCATIONAL_FRAMEWORK_VIOLATION: {fw!r}")
        vm = rec.get("vocational_meta")
        if not isinstance(vm, dict):
            errs.append("MISSING_VOCATIONAL_META")
        else:
            for req in ("sector", "qp_code", "nos_code", "nsqf_level", "notional_hours"):
                if vm.get(req) in (None, ""):
                    errs.append(f"MISSING_VOCATIONAL_META_FIELD: {req}")
    return errs


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_seed_concepts() -> List[Dict[str, Any]]:
    return [
        {
            "concept_id": "IN.SCH.NCERT.G06.MATH.CH01.PATTERNS_IN_MATHEMATICS",
            "case_guid": "aasha-guid-g06-math-ch01",
            "track": "school",
            "framework": "NCF-SE-2023",
            "license_tier": "TIER_1_COMMERCIAL_SAFE",
            "publisher": "AASHA-ORIGINAL-ALIGNED",
            "board": "NCERT",
            "stage": "Middle",
            "grade": 6,
            "subject": "Mathematics",
            "chapter_title_en": "Patterns in Mathematics",
            "chapter_title_hi": "गणित में पैटर्न",
            "learning_outcomes": ["NCF.MID.MATH.C-1.1", "NCERT.G06.MATH.LO01"],
            "dial_qr_codes": [],
            "prerequisites": ["IN.SCH.NCERT.G05.MATH.CH01.LARGE_NUMBERS"],
            "vocational_meta": None,
            "source_reference_pdf": "fegp101.pdf",
        },
        {
            "concept_id": "IN.SCH.NCERT.G02.MATH.CH09.WHICH_SEASON_IS_IT",
            "case_guid": "aasha-guid-g02-math-ch09",
            "track": "school",
            "framework": "NCF-SE-2023",
            "license_tier": "TIER_1_COMMERCIAL_SAFE",
            "publisher": "AASHA-ORIGINAL-ALIGNED",
            "board": "NCERT",
            "stage": "Foundational",
            "grade": 2,
            "subject": "Mathematics",
            "chapter_title_en": "Which Season is it?",
            "chapter_title_hi": "कौन सा मौसम है?",
            "learning_outcomes": ["NCF.FND.MATH.CG-8", "NCERT.G02.MATH.LO09"],
            "dial_qr_codes": [],
            "prerequisites": [],
            "vocational_meta": None,
            "source_reference_pdf": "bejm109.pdf",
        },
        {
            "concept_id": "IN.VOC.NCVET.IT.L3.DIGITAL_VILLAGE_LEDGER",
            "case_guid": "aasha-guid-voc-it-l3-01",
            "track": "vocational",
            "framework": "NCVET-NSQF",
            "license_tier": "TIER_1_COMMERCIAL_SAFE",
            "publisher": "PSSCIVE-NCERT",
            "vocational_meta": {
                "sector": "IT-ITeS",
                "qp_code": "NCVET-NSQF-L3-IT-01",
                "nos_code": "SSC/N0101",
                "nsqf_level": 3.0,
                "notional_hours": 30,
                "job_role": "Domestic Data Entry Operator",
            },
        },
        {
            "concept_id": "IN.VOC.NCVET.AGR.L4.PRECISION_DRIP_JAL_SEVA",
            "case_guid": "aasha-guid-voc-agr-l4-02",
            "track": "vocational",
            "framework": "NCVET-NSQF",
            "license_tier": "TIER_1_COMMERCIAL_SAFE",
            "publisher": "PSSCIVE-NCERT",
            "vocational_meta": {
                "sector": "Agriculture",
                "qp_code": "NCVET-NSQF-L4-AGRI-02",
                "nos_code": "AGR/N0102",
                "nsqf_level": 4.0,
                "notional_hours": 30,
                "job_role": "Micro Irrigation Technician",
            },
        },
    ]


def build_seed_glossary() -> List[Dict[str, Any]]:
    return [
        {
            "term_id": "term_malleability",
            "en": "malleability",
            "hi_deva": "आघातवर्धनीयता",
            "hi_simple": "पीटकर पतली चादर बनाने का गुण",
            "domain": "education",
            "concept_ids": ["IN.SCH.NCERT.G08.SCI.CH04.METALS_NONMETALS"],
            "source": "AI4Bharat-CSTT",
            "license_tier": "TIER_1_COMMERCIAL_SAFE",
            "license": "MIT",
        },
        {
            "term_id": "term_triangular_numbers",
            "en": "triangular numbers",
            "hi_deva": "त्रिभुजाकार संख्याएँ",
            "hi_simple": "ऐसी संख्याएँ जिन्हें बिंदुओं से त्रिभुज की तरह सजाया जा सके",
            "domain": "education",
            "concept_ids": ["IN.SCH.NCERT.G06.MATH.CH01.PATTERNS_IN_MATHEMATICS"],
            "source": "AASHA-CURATED-SEED",
            "license_tier": "TIER_1_COMMERCIAL_SAFE",
            "license": "MIT",
        },
    ]


def export_blueprint(repo_root: Path, out_dir: Path) -> Dict[str, Any]:
    src_db = repo_root / ".local" / "aasha_unified_assets.db"
    if not src_db.exists():
        raise FileNotFoundError(f"Source DB not found: {src_db}")

    if out_dir.exists():
        shutil.rmtree(out_dir)
    for sub in (
        "00_catalog",
        "01_context_concepts",
        "02_language_glossaries",
        "03_simulations",
        "04_visuals",
        "05_actions_activities",
        "06_modules_templates",
        "07_training_pairs",
    ):
        (out_dir / sub).mkdir(parents=True, exist_ok=True)

    # 1. Read assets read-only from operational unified asset DB
    conn_src = sqlite3.connect(f"file:{src_db}?mode=ro", uri=True)
    conn_src.row_factory = sqlite3.Row
    rows = [dict(r) for r in conn_src.execute("SELECT * FROM unified_assets ORDER BY asset_id").fetchall()]
    conn_src.close()

    tier_counts: Counter[str] = Counter()
    asset_records: List[Dict[str, Any]] = []
    for r in rows:
        tier = classify_license_tier(
            r.get("license_spdx", ""),
            r.get("asset_type", ""),
            r.get("title", ""),
            r.get("source_ref", ""),
        )
        tier_counts[tier] += 1
        rec = {
            **r,
            "license_tier": tier,
            "track": "school",
            "offline_flags": {
                "phet_disable_telemetry": "?yotta=false" if "phet" in (r.get("title", "") + r.get("repo_url", "")).lower() else None,
                "copyleft_iframe_isolated": tier == "TIER_2_COPYLEFT_ISOLATED",
            },
        }
        asset_records.append(rec)

    # 2. Write 03_simulations/assets_manifest.jsonl
    assets_jsonl = out_dir / "03_simulations" / "assets_manifest.jsonl"
    assets_jsonl.write_text(
        "\n".join(json.dumps(rec, ensure_ascii=False) for rec in asset_records) + "\n",
        encoding="utf-8",
    )

    # 3. Write 01_context_concepts/concepts.jsonl (validated)
    concepts = build_seed_concepts()
    for c in concepts:
        errs = validate_concept_record(c)
        if errs:
            raise ValueError(f"Concept validation failed for {c.get('concept_id')}: {errs}")
    concepts_jsonl = out_dir / "01_context_concepts" / "concepts.jsonl"
    concepts_jsonl.write_text(
        "\n".join(json.dumps(c, ensure_ascii=False) for c in concepts) + "\n",
        encoding="utf-8",
    )

    # 4. Write 02_language_glossaries/en_hi_terms.jsonl
    glossary = build_seed_glossary()
    glossary_jsonl = out_dir / "02_language_glossaries" / "en_hi_terms.jsonl"
    glossary_jsonl.write_text(
        "\n".join(json.dumps(g, ensure_ascii=False) for g in glossary) + "\n",
        encoding="utf-8",
    )

    # 5. Copy validated QLoRA training seed into 07_training_pairs/
    seed_train = repo_root / "data" / "train" / "aasha_qlora_4task_seed_v1.jsonl"
    if seed_train.exists():
        shutil.copy2(seed_train, out_dir / "07_training_pairs" / seed_train.name)

    # 6. Build standalone 00_catalog/aasha_catalog.sqlite (fresh copy + license_tier + track + FTS5)
    cat_db = out_dir / "00_catalog" / "aasha_catalog.sqlite"
    conn_dst = sqlite3.connect(str(cat_db))
    conn_dst.execute(
        """
        CREATE TABLE assets (
            asset_id TEXT PRIMARY KEY,
            asset_type TEXT NOT NULL,
            category TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            keywords TEXT,
            source_ref TEXT,
            repo_url TEXT,
            license_spdx TEXT,
            license_tier TEXT NOT NULL,
            track TEXT NOT NULL,
            decision TEXT,
            score REAL,
            offline_suitability TEXT,
            commit_sha TEXT,
            content_sha256 TEXT
        )
        """
    )
    conn_dst.execute(
        "CREATE VIRTUAL TABLE assets_fts USING fts5(asset_id, title, description, keywords, category, license_tier)"
    )
    for rec in asset_records:
        conn_dst.execute(
            "INSERT INTO assets VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                rec["asset_id"],
                rec["asset_type"],
                rec["category"],
                rec["title"],
                rec.get("description", ""),
                rec.get("keywords", ""),
                rec.get("source_ref", ""),
                rec.get("repo_url", ""),
                rec.get("license_spdx", ""),
                rec["license_tier"],
                rec["track"],
                rec.get("decision", ""),
                float(rec.get("score") or 0),
                rec.get("offline_suitability", ""),
                rec.get("commit_sha", ""),
                rec.get("content_sha256", ""),
            ),
        )
        conn_dst.execute(
            "INSERT INTO assets_fts VALUES (?,?,?,?,?,?)",
            (
                rec["asset_id"],
                rec["title"],
                rec.get("description", ""),
                rec.get("keywords", ""),
                rec["category"],
                rec["license_tier"],
            ),
        )
    conn_dst.commit()
    conn_dst.close()

    # 7. Write developer plug-in adapter notes reconciling Manish's System Architecture & PRD
    adapter_md = out_dir / "06_modules_templates" / "README_ANDROID_WEBVIEW.md"
    adapter_md.write_text(
        "# Android WebView & .kpack Plug-In Adapter Checklist\n\n"
        "Reconciled directly with `System Architecture Document.md` (`1tZoNSXKn1UKmT3eepmBR5Pn0jM3AwWzS`) "
        "and `Product Requirements Document (PRD).md` (`1F_ZW61EXWHE3oG-VIY7MIOriOUCxgSYw`).\n\n"
        "- **Per-chapter `.kpack` cap:** <= 10.0 MB (target 4.5-7.5 MB; WebP <= 60 KB @ 720px, max 20 images/chapter). "
        "Reserve ~37.7 MB only for multi-chapter single-grade distribution packs.\n"
        "- **Android WebView serving:** Bind `androidx.webkit.WebViewAssetLoader` (`https://appassets.androidplatform.net/`); "
        "do NOT use `file://` or `setAllowUniversalAccessFromFileURLs(true)`.\n"
        "- **3-4 GB RAM WebGL safety:** Max 1 active WebGL context/viewport, listen for `webglcontextlost`, "
        "explicitly `.dispose()` geometries/materials/textures on chapter exit, and auto-fallback to Canvas2D/SVG.\n"
        "- **License isolation:** Exclude `TIER_3_PRIVATE_REFERENCE_ONLY` (raw NCERT/PSSCIVE PDFs) from all public bundles; "
        "append `?yotta=false` to any NGO-only PhET HTML5 pack; iframe-isolate GPL-2.0 CircuitJS1.\n"
        "- **Track separation:** Never mix `track: \"school\"` (`IN.SCH.*`, `NCF-SE-2023`) and "
        "`track: \"vocational\"` (`IN.VOC.NCVET.*`, `NCVET-NSQF`, `publisher: \"PSSCIVE-NCERT\"`).\n",
        encoding="utf-8",
    )

    receipt = {
        "schema_version": "aasha.unified_blueprint_export.v1",
        "exported_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_db_bytes": src_db.stat().st_size,
        "total_assets_exported": len(asset_records),
        "license_tier_counts": dict(sorted(tier_counts.items())),
        "seed_concepts_count": len(concepts),
        "seed_glossary_count": len(glossary),
        "private_pdfs_included": 0,
        "artifacts": {
            "00_catalog/aasha_catalog.sqlite": {"bytes": cat_db.stat().st_size, "sha256": sha256_file(cat_db)},
            "01_context_concepts/concepts.jsonl": {"bytes": concepts_jsonl.stat().st_size, "sha256": sha256_file(concepts_jsonl)},
            "02_language_glossaries/en_hi_terms.jsonl": {"bytes": glossary_jsonl.stat().st_size, "sha256": sha256_file(glossary_jsonl)},
            "03_simulations/assets_manifest.jsonl": {"bytes": assets_jsonl.stat().st_size, "sha256": sha256_file(assets_jsonl)},
        },
    }
    (out_dir / "MANIFEST_RECEIPT.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description="Export AASHA Unified Blueprint bundle")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--out-dir", default="artifacts/unified_blueprint_v1")
    args = parser.parse_args()
    receipt = export_blueprint(Path(args.repo_root).resolve(), Path(args.out_dir).resolve())
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
