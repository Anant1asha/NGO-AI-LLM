#!/usr/bin/env python3
"""
AASHA AIOS — Colab-to-Kaggle Dual T4 Dispatcher (Hardened)

Runs in Google Colab (1XPLBrKkB_nzrEWNUq3Z2plxnnq1VUJk2) against the mounted
Laptop Mirror (/content/drive/Other computers/My Laptop/NGO AI LLM),
stages lean Kaggle dataset archives (excluding .git, kolibri_home, bin, and bundles),
triggers the Dual T4 worker, and preserves aios/v2-bootstrap trunk safety.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DRIVE_WORKSPACE = "/content/drive/Other computers/My Laptop/NGO AI LLM"


def get_colab_workspace() -> Path:
    return Path(os.environ.get("AASHA_DRIVE_WORKSPACE", DEFAULT_DRIVE_WORKSPACE))


def ensure_mirror_dirs(workspace: Path | None = None) -> dict[str, Path]:
    ws = workspace or get_colab_workspace()
    ws.mkdir(parents=True, exist_ok=True)
    dirs = {
        "bin": ws / "bin",
        "kolibri_home": ws / "kolibri_home",
        "colab_queue": ws / "colab_queue",
        "kaggle_queue": ws / "kaggle_queue",
        "adapted_assets": ws / "adapted_assets",
        "hitl": ws / "HITL_REVIEW_QUEUE",
        "approved": ws / "APPROVED_RELEASES",
        "rejected": ws / "REJECTED_BUILDS",
        "scripts": ws / "scripts",
        "n8n": ws / "n8n",
    }
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    return dirs


def stage_lean_kaggle_dataset(workspace: Path, ds_stage: Path, ds_slug: str = "pavanshrivastav/aasha-kolibri-parts-bin") -> Path:
    if ds_stage.exists():
        shutil.rmtree(ds_stage)
    ds_stage.mkdir(parents=True, exist_ok=True)
    (ds_stage / "dataset-metadata.json").write_text(
        json.dumps({"title": "AASHA Kolibri Parts Bin", "id": ds_slug, "licenses": [{"name": "CC0-1.0"}]}, indent=2),
        encoding="utf-8",
    )

    repo_stage = ds_stage.parent / "aasha_repo_stage"
    if repo_stage.exists():
        shutil.rmtree(repo_stage)

    shutil.copytree(
        workspace,
        repo_stage,
        ignore=shutil.ignore_patterns(
            ".git",
            "kolibri_home",
            "bin",
            "node_modules",
            "HITL_REVIEW_QUEUE",
            "APPROVED_RELEASES",
            "REJECTED_BUILDS",
            "__pycache__",
            "*.pyc",
            "*.bundle",
            "*.zip",
            "*.db",
            "*.sqlite",
            "*.sqlite3",
            "*.db-wal",
            "*.db-shm",
            "desktop.ini",
        ),
    )
    shutil.make_archive(str(ds_stage / "aasha_repo"), "zip", root_dir=str(repo_stage))

    for sub in ("adapted_assets", "kaggle_queue"):
        sub_dir = workspace / sub
        if sub_dir.exists():
            shutil.make_archive(str(ds_stage / sub), "zip", root_dir=str(sub_dir))

    db_dir = workspace / "kolibri_home" / "content" / "databases"
    if db_dir.exists():
        for db_f in db_dir.glob("*.sqlite3"):
            shutil.copy2(db_f, ds_stage / db_f.name)

    return ds_stage


def reconcile_3plane_loop_state(
    workspace: Path | None = None,
    kernel_slug: str = "pavanshrivastav/aasha-gpu-worker",
    ds_slug: str = "pavanshrivastav/aasha-kolibri-parts-bin",
) -> dict:
    """Reconciles Colab, Kaggle Dual T4, and Windows PC queue/state counters atomically."""
    dirs = ensure_mirror_dirs(workspace)
    ws = workspace or get_colab_workspace()
    state_path = ws / "PC_ANTIGRAVITY_STATE.json"
    state = json.loads(state_path.read_text(encoding="utf-8-sig")) if state_path.exists() else {}

    pending_colab = len(list(dirs["colab_queue"].glob("job_*.json")))
    pending_kaggle = len(list(dirs["kaggle_queue"].glob("job_*.json")))
    hitl_pending = len(list(dirs["hitl"].glob("*.html")))
    approved_count = len(list(dirs["approved"].glob("*.html")))

    summary = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "kernel_slug": kernel_slug,
        "dataset_slug": ds_slug,
        "pending_colab_jobs": pending_colab,
        "pending_kaggle_jobs": pending_kaggle,
        "hitl_review_pending": hitl_pending,
        "approved_releases_count": approved_count,
        "git_sync_pending_local_pc": True,
    }
    state["lastCloudGpuBatch"] = summary
    tmp = state_path.with_name(f".{state_path.name}.tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(state_path)
    return summary


WORKLOAD_ALLOCATION_MATRIX = {
    "embedding_bench": "kaggle",
    "ocr_extract": "kaggle",
    "pdf_batch": "kaggle",
    "full_codebase_ci": "kaggle",
    "model_eval": "kaggle",
    "sqlite_delta": "local",
    "dispatch_verify": "colab",
    "git_bundle_sync": "colab",
    "human_approval": "local",
}

DEFAULT_KERNEL_SLUG = "pavanshrivastav/aasha-aios-v6-gpu-factory"


def select_worker_plane(workload_type: str) -> str:
    return WORKLOAD_ALLOCATION_MATRIX.get(str(workload_type or "").strip().lower(), "local")


def enqueue_cloud_job(
    workspace: Path,
    job_spec: dict,
    target: str | None = None,
) -> dict:
    """Atomically enqueue a generic cloud engineering job into kaggle_queue/ or colab_queue/."""
    if not isinstance(job_spec, dict):
        raise ValueError("job_spec must be a dict")
    job_id = str(job_spec.get("job_id") or "").strip()
    if not job_id:
        raise ValueError("job_spec.job_id is required")
    workload_type = str(job_spec.get("workload_type") or "chapter_compile").strip().lower()
    plane = (target or select_worker_plane(workload_type)).strip().lower()
    if plane not in ("kaggle", "colab"):
        plane = "kaggle"

    dirs = ensure_mirror_dirs(workspace)
    q_dir = dirs["kaggle_queue"] if plane == "kaggle" else dirs["colab_queue"]
    record = {
        **job_spec,
        "job_id": job_id,
        "workload_type": workload_type,
        "target_plane": plane,
        "status": "QUEUED",
        "created_utc": job_spec.get("created_utc") or datetime.now(timezone.utc).isoformat(),
    }
    safe_id = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in job_id)
    job_path = q_dir / f"job_{safe_id}.json"
    tmp_path = job_path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp_path.replace(job_path)
    return {"plane": plane, "job_id": job_id, "job_path": str(job_path), "workload_type": workload_type}


def configure_kaggle_credentials(kaggle_dir: Path | None = None) -> dict:
    """Configure Kaggle CLI auth from KAGGLE_USERNAME+KAGGLE_KEY or KAGGLE_API_TOKEN."""
    kdir = kaggle_dir or (Path.home() / ".kaggle")
    username = os.environ.get("KAGGLE_USERNAME", "").strip()
    key = os.environ.get("KAGGLE_KEY", "").strip()
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if username and key:
        kdir.mkdir(parents=True, exist_ok=True)
        kfile = kdir / "kaggle.json"
        kfile.write_text(json.dumps({"username": username, "key": key}), encoding="utf-8")
        kfile.chmod(0o600)
        return {"configured": True, "mode": "kaggle_json", "path": str(kfile)}
    if token:
        kdir.mkdir(parents=True, exist_ok=True)
        tfile = kdir / "access_token"
        tfile.write_text(token, encoding="utf-8")
        tfile.chmod(0o600)
        return {"configured": True, "mode": "access_token", "path": str(tfile)}
    if (kdir / "kaggle.json").exists():
        return {"configured": True, "mode": "existing_kaggle_json", "path": str(kdir / "kaggle.json")}
    return {"configured": False, "mode": "missing", "path": ""}


def audit_cloud_integration(workspace: Path | None = None) -> dict:
    """Emit factual, zero-mock readiness audit for Kaggle + Colab + Local coordination planes."""
    ws = Path(workspace) if workspace else Path(__file__).resolve().parents[1]
    gpu_probe = shutil.which("nvidia-smi") is not None
    kernel_meta = ws / "automation" / "kaggle" / "kernel-metadata.json"
    colab_nb = ws / "automation" / "colab" / "colab_v6_unified_automation.ipynb"
    kaggle_nb = ws / "automation" / "kaggle" / "kaggle_v6_unified_automation.ipynb"
    secrets = {
        k: bool(os.environ.get(k, "").strip())
        for k in ("KAGGLE_USERNAME", "KAGGLE_KEY", "KAGGLE_API_TOKEN", "N8N_API_KEY", "N8N_WEBHOOK_URL", "TELEGRAM_BOT_TOKEN", "GH_PAT")
    }
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "workspace": str(ws),
        "gpu_present": gpu_probe,
        "kaggle_cli": shutil.which("kaggle") is not None,
        "kaggle_json_exists": (Path.home() / ".kaggle" / "kaggle.json").exists(),
        "secrets_present": secrets,
        "colab_queue_exists": (ws / "colab_queue").exists(),
        "kaggle_queue_exists": (ws / "kaggle_queue").exists(),
        "colab_notebook_exists": colab_nb.exists(),
        "kaggle_notebook_exists": kaggle_nb.exists(),
        "kaggle_kernel_metadata_exists": kernel_meta.exists(),
        "pending_colab_jobs": len(list((ws / "colab_queue").glob("job_*.json"))) if (ws / "colab_queue").exists() else 0,
        "pending_kaggle_jobs": len(list((ws / "kaggle_queue").glob("job_*.json"))) if (ws / "kaggle_queue").exists() else 0,
        "workload_allocation_matrix": WORKLOAD_ALLOCATION_MATRIX,
    }


def dispatch_from_colab(
    ds_slug: str = "pavanshrivastav/aasha-kolibri-parts-bin",
    kernel_slug: str = "pavanshrivastav/aasha-gpu-worker",
) -> None:
    from google.colab import drive, userdata  # type: ignore

    drive.mount("/content/drive")
    ws = get_colab_workspace()
    dirs = ensure_mirror_dirs(ws)

    test_job = {
        "job_id": "test_ncert_c8_friction_001",
        "workspace_root": str(ws),
        "board": "NCERT_CBSE",
        "grade": "Class 8",
        "subject": "Science",
        "chapter_number": 9,
        "keyword": "Friction",
        "hindi_title": "घर्षण (Friction)",
        "kolibri_channels": ["a9b25ac9814742c883ce1b0579448337"],
        "reuse_first_assets": {
            "perseus_exercises": True,
            "phet_simulations": ["friction", "forces-and-motion-basics"],
            "visual_engines": ["Three.js", "Matter.js", "KaTeX"],
        },
        "bilingual_scaffolding": {
            "primary": "en",
            "support": "hi",
            "word_level_phonics": True,
            "webaudio_tts": True,
        },
        "constraints": {
            "offline_zero_external_urls": True,
            "max_bundle_bytes": 20971520,
            "target_device_ram_gb": 4,
        },
        "created_utc": datetime.now(timezone.utc).isoformat(),
    }
    job_path = dirs["kaggle_queue"] / "job_test_ncert_c8_friction_001.json"
    tmp_job = job_path.with_suffix(".tmp")
    tmp_job.write_text(json.dumps(test_job, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp_job.replace(job_path)

    kaggle_token = userdata.get("Kaggle").strip()
    kaggle_dir = Path.home() / ".kaggle"
    kaggle_dir.mkdir(parents=True, exist_ok=True)
    token_file = kaggle_dir / "access_token"
    token_file.write_text(kaggle_token, encoding="utf-8")
    token_file.chmod(0o600)
    os.environ["KAGGLE_API_TOKEN"] = kaggle_token

    subprocess.run(["pip", "install", "-q", "--upgrade", "kaggle"], check=True)
    ds_stage = stage_lean_kaggle_dataset(ws, Path("/content/aasha_ds_stage"), ds_slug=ds_slug)

    st_ds = subprocess.run(["kaggle", "datasets", "status", ds_slug], capture_output=True, text=True)
    if st_ds.returncode != 0:
        subprocess.run(["kaggle", "datasets", "create", "-p", str(ds_stage), "-r", "zip"], check=True)
    else:
        subprocess.run(
            ["kaggle", "datasets", "version", "-p", str(ds_stage), "-m", "Trigger NCERT Class 8 Friction test job", "-r", "zip"],
            check=True,
        )

    state_3p = reconcile_3plane_loop_state(ws, kernel_slug=kernel_slug, ds_slug=ds_slug)
    try:
        from scripts.telegram_loop_notifier import notify_build_cycle
        notify_build_cycle(
            plane="COLAB_KAGGLE_3PLANE",
            objective_id="KAGGLE_GPU_DISPATCH",
            status="DISPATCHED",
            summary=f"Kernel={kernel_slug} | Queue={state_3p.get('pending_kaggle_jobs', 0)}",
        )
    except Exception:
        pass
    k_dir = Path("/content/aasha_kaggle_kernel")
    if (k_dir / "kernel-metadata.json").exists():
        subprocess.run(["kaggle", "kernels", "push", "-p", str(k_dir), "-t", "7200"], check=True)
        subprocess.run(["kaggle", "kernels", "status", kernel_slug], check=False)




def import_logical_deltas_jsonl(db_path: Path, jsonl_path: Path) -> dict:
    """Idempotently imports logical-delta JSONL records into SQLite without overwriting live .db files."""
    import hashlib
    import sqlite3

    db_path = Path(db_path)
    jsonl_path = Path(jsonl_path)
    if not jsonl_path.exists():
        raise FileNotFoundError(f"Logical delta JSONL not found: {jsonl_path}")

    applied = 0
    skipped = 0
    rejected = 0
    now_iso = datetime.now(timezone.utc).isoformat()

    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS applied_logical_deltas (
                delta_id TEXT PRIMARY KEY,
                entity_type TEXT NOT NULL,
                entity_id TEXT NOT NULL,
                payload_sha256 TEXT NOT NULL,
                applied_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS studio_compiled_chapters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT NOT NULL,
                chapter_id TEXT NOT NULL,
                chapter_number INTEGER NOT NULL DEFAULT 1,
                title TEXT NOT NULL,
                subject TEXT NOT NULL,
                grade INTEGER NOT NULL DEFAULT 8,
                board TEXT NOT NULL DEFAULT 'NCERT',
                arena_html TEXT,
                learn_html TEXT,
                tln_json TEXT,
                qa_passed INTEGER NOT NULL DEFAULT 0,
                under_20mib INTEGER NOT NULL DEFAULT 0,
                zero_external_urls INTEGER NOT NULL DEFAULT 0,
                artifact_sha256 TEXT,
                created_at TEXT NOT NULL,
                UNIQUE(job_id, chapter_id)
            )
            """
        )

        with conn:
            for raw_line in jsonl_path.read_text(encoding="utf-8-sig").splitlines():
                line = raw_line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                delta_id = str(rec.get("delta_id") or rec.get("event_id") or "").strip()
                entity_type = str(rec.get("entity_type") or "").strip()
                entity_id = str(rec.get("entity_id") or "").strip()
                payload = rec.get("payload")

                if not delta_id or not entity_type or not entity_id or not isinstance(payload, dict):
                    rejected += 1
                    continue
                if entity_type == "raw_db_overwrite":
                    rejected += 1
                    continue

                exists = conn.execute(
                    "SELECT 1 FROM applied_logical_deltas WHERE delta_id = ?",
                    (delta_id,),
                ).fetchone()
                if exists:
                    skipped += 1
                    continue

                payload_sha = hashlib.sha256(
                    json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
                ).hexdigest()

                if entity_type == "chapter_compile":
                    job_id = str(payload.get("job_id") or f"KAGGLE-{delta_id}")
                    conn.execute(
                        """
                        INSERT INTO studio_compiled_chapters (
                            job_id, chapter_id, chapter_number, title, subject, grade, board,
                            arena_html, learn_html, tln_json, qa_passed, under_20mib,
                            zero_external_urls, artifact_sha256, created_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(job_id, chapter_id) DO UPDATE SET
                            title = excluded.title,
                            arena_html = excluded.arena_html,
                            learn_html = excluded.learn_html,
                            tln_json = excluded.tln_json,
                            qa_passed = excluded.qa_passed,
                            under_20mib = excluded.under_20mib,
                            zero_external_urls = excluded.zero_external_urls,
                            artifact_sha256 = excluded.artifact_sha256
                        """,
                        (
                            job_id,
                            entity_id.upper(),
                            int(payload.get("chapter_number", 1)),
                            str(payload.get("title", entity_id)),
                            str(payload.get("subject", "science")),
                            int(payload.get("grade", 8)),
                            str(payload.get("board", "NCERT")),
                            payload.get("arena_html"),
                            payload.get("learn_html"),
                            json.dumps(payload.get("tln", {}), ensure_ascii=False),
                            1 if payload.get("qa_passed") else 0,
                            1 if payload.get("under_20mib") else 0,
                            1 if payload.get("zero_external_urls") else 0,
                            str(payload.get("artifact_sha256") or payload_sha),
                            now_iso,
                        ),
                    )
                elif entity_type in ("kpack_compile", "benchmark_run", "ci_verify"):
                    pass
                else:
                    rejected += 1
                    continue

                conn.execute(
                    """
                    INSERT INTO applied_logical_deltas (delta_id, entity_type, entity_id, payload_sha256, applied_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (delta_id, entity_type, entity_id.upper(), payload_sha, now_iso),
                )
                applied += 1
    finally:
        conn.close()

    return {"applied": applied, "skipped": skipped, "rejected": rejected}


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="AASHA AIOS v6 Generic Colab/Kaggle Dispatcher & Audit")
    parser.add_argument("--workspace", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--reconcile", action="store_true")
    parser.add_argument("--enqueue", help="Path to JSON job spec to enqueue")
    parser.add_argument("--target", choices=["kaggle", "colab"], default=None)
    parser.add_argument("--import-deltas", help="Path to logical-delta JSONL file")
    parser.add_argument("--db", help="Target SQLite DB path for --import-deltas")
    args = parser.parse_args(argv)
    ws = Path(args.workspace)
    if args.audit:
        print(json.dumps(audit_cloud_integration(ws), indent=2))
        return 0
    if args.enqueue:
        spec = json.loads(Path(args.enqueue).read_text(encoding="utf-8-sig"))
        print(json.dumps(enqueue_cloud_job(ws, spec, target=args.target), indent=2))
        return 0
    if args.reconcile:
        print(json.dumps(reconcile_3plane_loop_state(ws, kernel_slug=DEFAULT_KERNEL_SLUG), indent=2))
        return 0
    if args.import_deltas and args.db:
        print(json.dumps(import_logical_deltas_jsonl(Path(args.db), Path(args.import_deltas)), indent=2))
        return 0
    dispatch_from_colab(kernel_slug=DEFAULT_KERNEL_SLUG)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
