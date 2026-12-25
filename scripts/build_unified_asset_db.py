#!/usr/bin/env python3
"""AASHA AIOS v6 — Unified Asset & Curriculum Database Builder (Phase A).

Unifies into one searchable, versioned local SQLite FTS5 database
(`.local/aasha_unified_assets.db`):
  1. All 8 Daily OSS Scout catalogs (`manifests/*.json`)
  2. All local offline interactive widgets (`vendor_cache/AVR-*.html`)
  3. Verified OSS library entries (`.local/aasha_oss_catalog.db`, if present)
  4. Extracted NCERT chapters (`Aasha-AI/server/aasha_local.db`, if present)
  5. Bilingual LLE vocabulary & reusable mechanics (`aasha_operational.db`, if present)
  6. Optional external CSV datasets (`gurukul_dataset.csv`, `math_simulation_dataset.csv`)

Writes a lightweight shareable receipt (`manifests/UNIFIED_ASSET_DB_RECEIPT.json`).
Never syncs raw `.db` files to Google Drive. Never stores secrets.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = REPO_ROOT / ".local" / "aasha_unified_assets.db"
DEFAULT_RECEIPT_PATH = REPO_ROOT / "manifests" / "UNIFIED_ASSET_DB_RECEIPT.json"

SCHEMA_VERSION = "aasha.unified_asset_db.v1"

OSS_CATALOG_FILES = [
    "INTERACTIVE_SIMULATION_CATALOG.json",
    "GAME_MECHANICS_CATALOG.json",
    "THREE_D_ASSET_CATALOG.json",
    "QUESTION_ADAPTER_CATALOG.json",
    "BOOK_TO_EXPERIENCE_MAPPING.json",
    "LEARNING_ASSESSMENT_ENGINE_CATALOG.json",
    "RUNNABLE_REFERENCE_CATALOG.json",
    "AASHA_INTEGRATION_CANDIDATES.json",
]


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()


def _init_schema(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS unified_assets (
            asset_id TEXT PRIMARY KEY,
            asset_type TEXT NOT NULL,
            category TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            keywords TEXT DEFAULT '',
            source_ref TEXT NOT NULL,
            local_path TEXT DEFAULT '',
            repo_url TEXT DEFAULT '',
            license_spdx TEXT DEFAULT '',
            decision TEXT DEFAULT '',
            score REAL DEFAULT 0,
            offline_suitability TEXT DEFAULT '',
            commit_sha TEXT DEFAULT '',
            latest_release TEXT DEFAULT '',
            metadata_json TEXT DEFAULT '{}',
            content_sha256 TEXT NOT NULL,
            updated_at_utc TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS unified_assets_fts USING fts5(
            asset_id UNINDEXED,
            asset_type,
            category,
            title,
            description,
            keywords,
            content='unified_assets',
            content_rowid='rowid'
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS db_builds (
            build_id TEXT PRIMARY KEY,
            schema_version TEXT NOT NULL,
            built_at_utc TEXT NOT NULL,
            total_assets INTEGER NOT NULL,
            counts_json TEXT NOT NULL
        )
        """
    )
    conn.commit()


def _upsert_assets(conn: sqlite3.Connection, rows: List[Dict[str, Any]], now: str) -> int:
    count = 0
    for r in rows:
        asset_id = str(r["asset_id"]).strip()
        if not asset_id:
            continue
        meta_json = json.dumps(r.get("metadata") or {}, ensure_ascii=False, sort_keys=True)
        digest = _sha256(
            f"{asset_id}|{r.get('asset_type','')}|{r.get('category','')}|"
            f"{r.get('title','')}|{r.get('description','')}|{meta_json}"
        )
        conn.execute(
            """
            INSERT INTO unified_assets (
                asset_id, asset_type, category, title, description, keywords,
                source_ref, local_path, repo_url, license_spdx, decision, score,
                offline_suitability, commit_sha, latest_release, metadata_json,
                content_sha256, updated_at_utc
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(asset_id) DO UPDATE SET
                asset_type=excluded.asset_type,
                category=excluded.category,
                title=excluded.title,
                description=excluded.description,
                keywords=excluded.keywords,
                source_ref=excluded.source_ref,
                local_path=excluded.local_path,
                repo_url=excluded.repo_url,
                license_spdx=excluded.license_spdx,
                decision=excluded.decision,
                score=excluded.score,
                offline_suitability=excluded.offline_suitability,
                commit_sha=excluded.commit_sha,
                latest_release=excluded.latest_release,
                metadata_json=excluded.metadata_json,
                content_sha256=excluded.content_sha256,
                updated_at_utc=excluded.updated_at_utc
            """,
            (
                asset_id,
                str(r.get("asset_type") or "asset"),
                str(r.get("category") or "general"),
                str(r.get("title") or asset_id)[:240],
                str(r.get("description") or "")[:2000],
                str(r.get("keywords") or "")[:1000],
                str(r.get("source_ref") or ""),
                str(r.get("local_path") or ""),
                str(r.get("repo_url") or ""),
                str(r.get("license_spdx") or ""),
                str(r.get("decision") or ""),
                float(r.get("score") or 0.0),
                str(r.get("offline_suitability") or ""),
                str(r.get("commit_sha") or ""),
                str(r.get("latest_release") or ""),
                meta_json[:4000],
                digest,
                now,
            ),
        )
        count += 1
    return count


def _collect_oss_catalogs(repo_root: Path) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    rows: List[Dict[str, Any]] = []
    counts: Dict[str, int] = {}
    manifests_dir = repo_root / "manifests"

    for fname in OSS_CATALOG_FILES:
        fpath = manifests_dir / fname
        if not fpath.exists():
            continue
        data = json.loads(fpath.read_text(encoding="utf-8"))
        n = 0

        for list_key in (
            "seed_repositories",
            "seed_engines",
            "seed_sources",
            "seed_organizations",
            "retention_seed_engines",
            "repositories",
        ):
            items = data.get(list_key)
            if not isinstance(items, list):
                continue
            for idx, item in enumerate(items):
                if isinstance(item, dict):
                    name = str(item.get("full_name") or item.get("name") or item.get("title") or f"{fname}:{list_key}:{idx}")
                    cat = str(item.get("category") or list_key)
                    desc = str(item.get("purpose") or item.get("description") or "")
                    rows.append({
                        "asset_id": f"oss:{name}",
                        "asset_type": "oss_repo",
                        "category": cat,
                        "title": name,
                        "description": desc,
                        "keywords": f"{cat} {item.get('language','')} {item.get('offline_suitability','')}".strip(),
                        "source_ref": f"manifests/{fname}#{list_key}",
                        "repo_url": str(item.get("repo_url") or item.get("url") or ""),
                        "license_spdx": str(item.get("license_spdx") or item.get("license") or ""),
                        "decision": str(item.get("decision") or item.get("gate_decision") or item.get("verification_status") or ""),
                        "score": float(item.get("score") or item.get("total_score") or 0),
                        "offline_suitability": str(item.get("offline_suitability") or ""),
                        "commit_sha": str(item.get("commit_sha") or ""),
                        "latest_release": str(item.get("latest_release") or ""),
                        "metadata": {"source_catalog": fname, "list_key": list_key},
                    })
                    n += 1
                elif isinstance(item, str) and item.strip():
                    rows.append({
                        "asset_id": f"oss_org:{item.strip()}",
                        "asset_type": "oss_org",
                        "category": list_key,
                        "title": item.strip(),
                        "description": f"Seed organization from {fname}",
                        "keywords": list_key,
                        "source_ref": f"manifests/{fname}#{list_key}",
                        "metadata": {"source_catalog": fname},
                    })
                    n += 1

        for extra_key, atype in (
            ("reusable_mechanics", "game_mechanic"),
            ("supported_formats", "sim_format"),
            ("certified_pilot_books", "pilot_book"),
            ("daily_experiments", "integration_experiment"),
        ):
            items = data.get(extra_key)
            if not isinstance(items, list):
                continue
            for idx, item in enumerate(items):
                if isinstance(item, dict):
                    label = str(item.get("id") or item.get("name") or item.get("title") or item.get("book") or f"{extra_key}_{idx}")
                    desc = json.dumps(item, ensure_ascii=False)[:1000]
                else:
                    label = str(item)
                    desc = label
                rows.append({
                    "asset_id": f"{atype}:{_sha256(f'{fname}|{label}')[:12]}",
                    "asset_type": atype,
                    "category": extra_key,
                    "title": label[:200],
                    "description": desc,
                    "keywords": f"{atype} {extra_key}",
                    "source_ref": f"manifests/{fname}#{extra_key}",
                    "metadata": item if isinstance(item, dict) else {"value": label},
                })
                n += 1

        counts[f"catalog:{fname}"] = n
    return rows, counts


AVR_CURRICULUM_KEYWORDS: Dict[str, str] = {
    "AVR-P301": "number line integer negative counting addition subtraction linear algebra arithmetic equation",
    "AVR-P302": "fraction ratio decimal percent proportion denominator numerator half quarter",
    "AVR-P303": "shape geometry triangle triangles similarity bpt circle polygon area perimeter angle symmetry mensuration",
    "AVR-P304": "history timeline dynasty century independence war civics social constitution",
    "AVR-P305": "evaporation condensation water cycle photosynthesis digestion respiration process branch reaction conservation",
    "AVR-P306": "anatomy cell organ plant flower solar system map geography diagram structure hotspot",
    "AVR-P307": "layer earth crust mantle atmosphere soil heat conduction convection radiation thermometer ecosystem",
    "AVR-P308": "network graph node connector food web circuit flow relationship",
    "AVR-P309": "coordinate geometry graph grid axis point cartesian plot",
    "AVR-P310": "distance ruler measurement length scale metric centimeter meter",
    "AVR-P311": "particle temperature heat thermal kinetic energy matter gas liquid solid",
    "AVR-P312": "particle diffusion concentration osmosis gas liquid matter",
    "AVR-P313": "atom proton neutron electron element chemistry atomic number nucleus",
    "AVR-P314": "switch circuit electricity current voltage resistance ohm battery bulb",
    "AVR-P315": "logic gate boolean and or not computer science binary",
    "AVR-P316": "system flow feedback loop cycle economics ecosystem",
    "AVR-P317": "spring force friction elasticity hooke mechanics tension motion mass",
    "AVR-P318": "population growth exponential biology ecology carrying capacity",
    "AVR-P319": "projectile motion gravity velocity trajectory angle kinematics physics force",
    "AVR-P320": "bar chart data statistics frequency graph probability mean median mode",
    "AVR-P321": "cause effect reasoning civics science economics history",
}


def _collect_resource_library_targets(repo_root: Path) -> Tuple[List[Dict[str, Any]], int]:
    """Ingest curated OSS simulation, game, 3D asset, and eval dataset targets."""
    fpath = repo_root / "manifests" / "RESOURCE_LIBRARY_TARGETS.json"
    if not fpath.exists():
        return [], 0
    data = json.loads(fpath.read_text(encoding="utf-8"))
    items = data.get("resources")
    if not isinstance(items, list):
        return [], 0

    rows: List[Dict[str, Any]] = []
    priority_score = {1: 90.0, 2: 80.0, 3: 70.0}
    for item in items:
        if not isinstance(item, dict):
            continue
        rid = str(item.get("resource_id") or "").strip()
        if not rid:
            continue
        name = str(item.get("name") or rid).strip()
        rtype = str(item.get("resource_type") or "resource_target").strip()
        subject = str(item.get("subject") or "general").strip()
        repo_url = str(item.get("source_repository") or "").strip()
        repo_tail = repo_url.rstrip("/").split("/")[-1] if repo_url else ""
        concepts = " ".join(str(c) for c in (item.get("concepts") or []))
        license_spdx = str(item.get("license") or "").strip()
        license_class = str(item.get("license_class") or "").strip()
        decision = str(item.get("verification_status") or "PENDING").strip()
        offline_capable = bool(item.get("offline_capable", False))
        prio = int(item.get("priority") or 3)
        score = priority_score.get(prio, 65.0)
        if decision.startswith("BLOCKED"):
            score = min(score, 40.0)
        elif decision.startswith("DEFERRED"):
            score = min(score, 55.0)

        tln = item.get("tln_mapping") or []
        assess = item.get("assessment_mapping") or []
        desc = (
            f"{rtype} | Subject={subject} | Classes={item.get('class_range')} | "
            f"Interaction={item.get('interaction_type')} | License={license_spdx} "
            f"({license_class}) | Status={decision}"
        )
        keywords = " ".join(
            [
                rid.lower(),
                name.lower(),
                repo_tail.lower(),
                subject.lower(),
                rtype.replace("_", " ").lower(),
                concepts.lower(),
                str(item.get("interaction_type") or "").replace("_", " ").lower(),
                str(item.get("runtime") or "").replace("_", " ").lower(),
                license_spdx.lower(),
                license_class.lower(),
                " ".join(str(x).lower() for x in assess),
            ]
        ).strip()

        rows.append({
            "asset_id": f"target:{rid}",
            "asset_type": rtype,
            "category": subject.lower().replace(" & ", "_").replace(" ", "_"),
            "title": f"{rid}: {name}",
            "description": desc,
            "keywords": keywords,
            "source_ref": "manifests/RESOURCE_LIBRARY_TARGETS.json#resources",
            "repo_url": repo_url,
            "license_spdx": license_spdx,
            "decision": decision,
            "score": score,
            "offline_suitability": "HIGH" if offline_capable else "LOW",
            "latest_release": str(item.get("source_version") or ""),
            "metadata": {
                "resource_id": rid,
                "resource_type": rtype,
                "priority": prio,
                "license_spdx": license_spdx,
                "license_class": license_class,
                "license_verified": bool(item.get("license_verified", False)),
                "source_attribution_required": bool(item.get("source_attribution_required", True)),
                "class_range": item.get("class_range") or [],
                "interaction_type": item.get("interaction_type") or "",
                "runtime": item.get("runtime") or "",
                "offline_capable": offline_capable,
                "tln_mapping": tln,
                "assessment_mapping": assess,
                "artifact_size_bytes": item.get("artifact_size_bytes"),
                "verification_status": decision,
            },
        })
    return rows, len(rows)


def _collect_avr_widgets(repo_root: Path) -> Tuple[List[Dict[str, Any]], int]:
    rows: List[Dict[str, Any]] = []
    vendor_dir = repo_root / "vendor_cache"
    if not vendor_dir.exists():
        return rows, 0

    for html_path in sorted(vendor_dir.glob("AVR-*.html")):
        stem = html_path.stem
        m = re.match(r"^(AVR-P\d+)-(.+)$", stem, re.IGNORECASE)
        widget_id = m.group(1).upper() if m else stem.upper()
        slug = (m.group(2) if m else stem).replace("-", " ")
        title = slug.title()
        raw = html_path.read_text(encoding="utf-8", errors="ignore")
        h_match = re.search(r"<h[1-3][^>]*>(.*?)</h[1-3]>", raw, re.IGNORECASE | re.DOTALL)
        heading = re.sub(r"<[^>]+>", "", h_match.group(1)).strip() if h_match else title
        rel = str(html_path.relative_to(repo_root))
        extra_kw = AVR_CURRICULUM_KEYWORDS.get(widget_id, "")
        rows.append({
            "asset_id": f"avr:{widget_id}",
            "asset_type": "offline_widget",
            "category": "interactive_sim",
            "title": f"{widget_id}: {heading or title}",
            "description": f"Offline standalone interactive HTML5 widget ({slug}).",
            "keywords": f"{widget_id.lower()} {slug} {extra_kw} interactive widget simulation html5 offline".strip(),
            "source_ref": rel,
            "local_path": rel,
            "license_spdx": "AASHA-INTERNAL",
            "decision": "KEEP",
            "score": 95.0,
            "offline_suitability": "HIGH",
            "metadata": {"widget_id": widget_id, "bytes": html_path.stat().st_size},
        })
    return rows, len(rows)


def _collect_local_oss_db(repo_root: Path) -> Tuple[List[Dict[str, Any]], int]:
    db_path = repo_root / ".local" / "aasha_oss_catalog.db"
    if not db_path.exists():
        return [], 0
    rows: List[Dict[str, Any]] = []
    c = sqlite3.connect(str(db_path))
    try:
        cols = [r[1] for r in c.execute("PRAGMA table_info(oss_libraries)")]
        for rec in c.execute("SELECT * FROM oss_libraries"):
            d = dict(zip(cols, rec))
            name = str(d.get("full_name") or d.get("name") or d.get("repo_url") or "")
            if not name:
                continue
            rows.append({
                "asset_id": f"oss:{name}",
                "asset_type": "oss_repo",
                "category": str(d.get("category") or "oss_library"),
                "title": name,
                "description": str(d.get("description") or d.get("purpose") or ""),
                "keywords": f"{d.get('category','')} {d.get('license_spdx','')} {d.get('decision','')}",
                "source_ref": ".local/aasha_oss_catalog.db#oss_libraries",
                "repo_url": str(d.get("repo_url") or ""),
                "license_spdx": str(d.get("license_spdx") or ""),
                "decision": str(d.get("decision") or ""),
                "score": float(d.get("score") or d.get("total_score") or 0),
                "offline_suitability": str(d.get("offline_suitability") or ""),
                "commit_sha": str(d.get("commit_sha") or ""),
                "latest_release": str(d.get("latest_release") or ""),
                "metadata": {"origin": "aasha_oss_catalog.db"},
            })
    except sqlite3.Error:
        return [], 0
    finally:
        c.close()
    return rows, len(rows)


def _collect_curriculum_dbs(repo_root: Path) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    rows: List[Dict[str, Any]] = []
    counts: Dict[str, int] = {}

    local_db = repo_root / "Aasha-AI" / "server" / "aasha_local.db"
    if local_db.exists():
        c = sqlite3.connect(str(local_db))
        try:
            seen = set()
            for cid, title, subj, grade, board in c.execute(
                "SELECT chapter_id, title, subject, grade, board "
                "FROM studio_compiled_chapters ORDER BY id DESC"
            ):
                if cid in seen:
                    continue
                seen.add(cid)
                rows.append({
                    "asset_id": f"chapter:{cid}",
                    "asset_type": "curriculum_chapter",
                    "category": str(subj or "general").lower(),
                    "title": f"{cid} — {title}",
                    "description": f"Board={board}, Grade={grade}, Subject={subj}",
                    "keywords": f"{board} grade {grade} {subj} {title} chapter".lower(),
                    "source_ref": "Aasha-AI/server/aasha_local.db#studio_compiled_chapters",
                    "decision": "KEEP",
                    "offline_suitability": "HIGH",
                    "metadata": {"board": board, "grade": grade, "subject": subj, "chapter_id": cid},
                })
            counts["curriculum_chapters"] = len(seen)
        except sqlite3.Error:
            counts["curriculum_chapters_error"] = 1
        finally:
            c.close()

    op_db = repo_root / "aasha_operational.db"
    if op_db.exists():
        c = sqlite3.connect(str(op_db))
        try:
            mech_n = 0
            for rec in c.execute("SELECT mechanic_id, name, category, description FROM reusable_mechanics"):
                mid, mname, mcat, mdesc = rec
                rows.append({
                    "asset_id": f"op_mech:{mid}",
                    "asset_type": "game_mechanic",
                    "category": str(mcat or "reusable_mechanics"),
                    "title": str(mname or mid),
                    "description": str(mdesc or ""),
                    "keywords": f"mechanic {mcat} {mname}".lower(),
                    "source_ref": "aasha_operational.db#reusable_mechanics",
                    "decision": "KEEP",
                    "offline_suitability": "HIGH",
                })
                mech_n += 1
            counts["operational_mechanics"] = mech_n
        except sqlite3.Error:
            pass
        try:
            vocab_n = 0
            for term_en, term_hi, subj in c.execute(
                "SELECT term_en, term_hi, subject FROM lle_vocabulary LIMIT 2000"
            ):
                if not term_en:
                    continue
                rows.append({
                    "asset_id": f"lle:{_sha256(f'{term_en}|{subj}')[:12]}",
                    "asset_type": "bilingual_term",
                    "category": str(subj or "vocabulary").lower(),
                    "title": f"{term_en} / {term_hi or ''}".strip(" /"),
                    "description": f"Bilingual LLE term ({subj or 'general'})",
                    "keywords": f"{term_en} {term_hi or ''} {subj or ''}".lower(),
                    "source_ref": "aasha_operational.db#lle_vocabulary",
                    "decision": "KEEP",
                    "offline_suitability": "HIGH",
                })
                vocab_n += 1
            counts["lle_vocabulary"] = vocab_n
        except sqlite3.Error:
            pass
        finally:
            c.close()

    return rows, counts


def _collect_csv_datasets(csv_dir: Path | None, max_rows: int = 1000) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    rows: List[Dict[str, Any]] = []
    counts: Dict[str, int] = {}
    if not csv_dir or not csv_dir.exists():
        return rows, counts

    for csv_name, asset_type, category in (
        ("gurukul_dataset.csv", "dataset_row", "curriculum_dataset"),
        ("math_simulation_dataset.csv", "dataset_row", "math_simulation"),
    ):
        hits = list(csv_dir.rglob(csv_name))
        if not hits:
            continue
        n = 0
        with hits[0].open("r", encoding="utf-8", errors="ignore", newline="") as f:
            for i, row in enumerate(csv.DictReader(f)):
                if i >= max_rows:
                    break
                title = str(row.get("title") or row.get("topic") or row.get("concept") or f"{csv_name}#{i}")[:180]
                desc = " | ".join(f"{k}={str(v)[:200]}" for k, v in row.items() if v)
                rows.append({
                    "asset_id": f"csv:{csv_name}:{i}",
                    "asset_type": asset_type,
                    "category": category,
                    "title": title,
                    "description": desc,
                    "keywords": f"{csv_name} {category} {row.get('board','')} {row.get('subject','')} {title}".lower(),
                    "source_ref": f"{csv_name}#{i}",
                    "offline_suitability": "HIGH",
                    "metadata": {"csv": csv_name, "row": i},
                })
                n += 1
        counts[f"csv:{csv_name}"] = n
    return rows, counts


def build_unified_asset_db(
    *,
    repo_root: Path = REPO_ROOT,
    db_path: Path = DEFAULT_DB_PATH,
    receipt_path: Path = DEFAULT_RECEIPT_PATH,
    csv_dir: Path | None = None,
    max_csv_rows: int = 1000,
) -> Dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)

    all_rows: List[Dict[str, Any]] = []
    counts: Dict[str, int] = {}

    cat_rows, cat_counts = _collect_oss_catalogs(repo_root)
    all_rows.extend(cat_rows)
    counts.update(cat_counts)

    avr_rows, avr_n = _collect_avr_widgets(repo_root)
    all_rows.extend(avr_rows)
    counts["avr_offline_widgets"] = avr_n

    res_rows, res_n = _collect_resource_library_targets(repo_root)
    all_rows.extend(res_rows)
    counts["resource_library_targets"] = res_n


    oss_rows, oss_n = _collect_local_oss_db(repo_root)
    all_rows.extend(oss_rows)
    counts["local_oss_catalog_db"] = oss_n

    curr_rows, curr_counts = _collect_curriculum_dbs(repo_root)
    all_rows.extend(curr_rows)
    counts.update(curr_counts)

    csv_rows, csv_counts = _collect_csv_datasets(csv_dir, max_rows=max_csv_rows)
    all_rows.extend(csv_rows)
    counts.update(csv_counts)

    conn = sqlite3.connect(str(db_path))
    try:
        _init_schema(conn)
        _upsert_assets(conn, all_rows, now)
        conn.execute("INSERT INTO unified_assets_fts(unified_assets_fts) VALUES('rebuild')")
        total = int(conn.execute("SELECT COUNT(*) FROM unified_assets").fetchone()[0])
        by_type = {
            r[0]: int(r[1])
            for r in conn.execute("SELECT asset_type, COUNT(*) FROM unified_assets GROUP BY asset_type ORDER BY asset_type")
        }
        build_id = f"build_{now[:19].replace(':', '').replace('-', '')}"
        conn.execute(
            "INSERT OR REPLACE INTO db_builds (build_id, schema_version, built_at_utc, total_assets, counts_json) VALUES (?,?,?,?,?)",
            (build_id, SCHEMA_VERSION, now, total, json.dumps(counts, sort_keys=True)),
        )
        conn.commit()
    finally:
        conn.close()

    receipt = {
        "schema_version": SCHEMA_VERSION,
        "build_id": build_id,
        "built_at_utc": now,
        "db_bytes": db_path.stat().st_size,
        "total_unique_assets": total,
        "by_asset_type": by_type,
        "source_counts": counts,
        "live_db_synced_to_drive": False,
    }
    receipt_path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description="Build AASHA unified SQLite FTS5 Asset & Curriculum DB.")
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--receipt-path", type=Path, default=DEFAULT_RECEIPT_PATH)
    parser.add_argument("--csv-dir", type=Path, default=None, help="Optional dir containing gurukul_dataset.csv / math_simulation_dataset.csv")
    parser.add_argument("--max-csv-rows", type=int, default=1000)
    args = parser.parse_args()

    receipt = build_unified_asset_db(
        repo_root=args.repo_root,
        db_path=args.db_path,
        receipt_path=args.receipt_path,
        csv_dir=args.csv_dir,
        max_csv_rows=args.max_csv_rows,
    )
    print(json.dumps(receipt, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
