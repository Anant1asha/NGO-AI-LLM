#!/usr/bin/env python3
"""
AASHA AIOS v6 Cloud Factory Initializer (Kaggle 2xT4 & Colab 1xT4)

Unpacks dataset zips safely, locates or auto-generates policy_master.xlsx,
clones/fetches the lean git bundle onto aios/v2-bootstrap, and writes resolved_paths.json.
"""
from __future__ import annotations

import json
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Iterable, List, Optional


def safe_extract_zip(zip_path: Path, dest_dir: Path) -> None:
    dest_resolved = dest_dir.resolve()
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            target = (dest_dir / member.filename).resolve()
            if target != dest_resolved and not str(target).startswith(str(dest_resolved) + "/"):
                raise ValueError(f"Unsafe zip entry path traversal blocked: {member.filename}")
        zf.extractall(dest_dir)


def ensure_starter_policy_xlsx(policy_path: Path) -> Path:
    import openpyxl

    policy_path.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "GuardrailPolicies"
    ws.append([
        "Grade", "Subject", "Chapter_ID", "Syllabus_Board",
        "Learning_Objectives", "Allowed_Subtopics",
        "Blocked_Keywords", "Default_Language_Mode", "Admin_Helpline_SMS",
    ])
    ws.append([
        8, "Mathematics", "NCERT-G08-MATH-CH01-RATIONAL-NUMBERS", "NCERT",
        "Properties of rational numbers, closure, commutativity, associativity, and number line representation",
        "Rational numbers, Closure, Commutativity, Associativity, Number line, Equivalent fractions",
        "Exam leak, Gaming, Movies, Politics, Social media",
        "HINGLISH", "+919999999999",
    ])
    wb.save(policy_path)
    return policy_path


def find_first(pattern: str, roots: Iterable[Path]) -> Optional[Path]:
    for root in roots:
        if root.exists():
            hits = sorted(root.rglob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
            if hits:
                return hits[0]
    return None


def init_cloud_factory(
    *,
    base_dir: Optional[Path] = None,
    search_roots: Optional[List[Path]] = None,
    hitl_queue: Optional[Path] = None,
    install_deps: bool = True,
) -> dict:
    is_kaggle = Path("/kaggle/working").exists()
    is_colab = "google.colab" in sys.modules or (Path("/content").exists() and not is_kaggle)
    platform = "KAGGLE" if is_kaggle else ("COLAB" if is_colab else "LOCAL")

    if base_dir is None:
        base_dir = Path("/kaggle/working/aasha_v6") if is_kaggle else Path("/content/aasha_v6")
    sync_dir = base_dir / "AASHA_AIOS_SYNC"
    assets_dir = base_dir / "assets"
    for d in (base_dir, sync_dir, assets_dir):
        d.mkdir(parents=True, exist_ok=True)

    if install_deps:
        node_ver = subprocess.run(["node", "-v"], capture_output=True, text=True)
        if node_ver.returncode != 0 or not node_ver.stdout.strip().startswith(("v20", "v22")):
            subprocess.run(
                "curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && apt-get install -y -qq nodejs",
                shell=True,
                check=True,
            )
        import importlib.util
        pkg_checks = [
            ("vllm", "vllm>=0.8.1"),
            ("fitz", "pymupdf"),
            ("openpyxl", "openpyxl"),
            ("pydantic", "pydantic"),
            ("sentence_transformers", "sentence-transformers"),
            ("sqlite_vec", "sqlite-vec"),
            ("PIL", "pillow>=8.0,<13.0"),
            ("zstandard", "zstandard"),
        ]
        missing_pkgs = [spec for mod, spec in pkg_checks if importlib.util.find_spec(mod) is None]
        if missing_pkgs:
            subprocess.run(
                [
                    sys.executable, "-m", "pip", "install", "-q", "--no-warn-conflicts",
                    "huggingface-hub>=0.34.0,<2.0", "pillow>=8.0,<13.0",
                    *missing_pkgs,
                ],
                check=True,
            )

    if search_roots is None:
        if is_colab:
            from google.colab import drive  # type: ignore
            drive.mount("/content/drive", force_remount=False)
            drive_sync = Path("/content/drive/MyDrive/AASHA_AIOS_SYNC")
            if hitl_queue is None:
                hitl_queue = drive_sync / "HITL_REVIEW_QUEUE"
            search_roots = [drive_sync, Path("/content/drive/MyDrive"), Path("/content")]
        else:
            if hitl_queue is None:
                hitl_queue = base_dir / "HITL_REVIEW_QUEUE"
            search_roots = [Path("/kaggle/input"), Path("/kaggle/working")]

    if hitl_queue is None:
        hitl_queue = base_dir / "HITL_REVIEW_QUEUE"
    hitl_queue.mkdir(parents=True, exist_ok=True)

    for root in search_roots:
        if not root.exists():
            continue
        for zpath in root.rglob("*.zip"):
            if "aasha_hitl_release_pack" in zpath.name or "node_modules" in str(zpath):
                continue
            safe_extract_zip(zpath, assets_dir)

    ordered_roots = [assets_dir, *search_roots]
    policy_file = find_first("policy_master.xlsx", ordered_roots)
    if not policy_file:
        policy_file = ensure_starter_policy_xlsx(assets_dir / "policy_master.xlsx")

    bundle_file = (
        find_first("aasha_aios_v2_bootstrap_v6_lean.bundle", ordered_roots)
        or find_first("aasha_aios_v2_bootstrap_full.bundle", ordered_roots)
        or find_first("*.bundle", ordered_roots)
    )
    if not bundle_file:
        raise FileNotFoundError(
            "Could not find aasha_aios_v2_bootstrap_v6_lean.bundle! "
            "On Kaggle: upload it to your attached dataset. On Colab: ensure G:\\My Drive\\AASHA_AIOS_SYNC finished syncing."
        )

    gurukul_file = find_first("gurukul_dataset.csv", ordered_roots)
    adapter_cfg = find_first("adapter_config.json", ordered_roots)
    pdf_files: List[str] = []
    for root in ordered_roots:
        if root.exists():
            pdf_files.extend(str(p) for p in root.rglob("*.pdf") if "node_modules" not in str(p))

    if not (sync_dir / ".git").exists():
        subprocess.run(["git", "clone", str(bundle_file), str(sync_dir)], check=True)
    subprocess.run(
        ["git", "-C", str(sync_dir), "fetch", str(bundle_file), "aios/v2-bootstrap:aios/v2-bootstrap"],
        check=False,
    )
    subprocess.run(["git", "-C", str(sync_dir), "checkout", "aios/v2-bootstrap"], check=True)

    resolved = {
        "platform": platform,
        "base_dir": str(base_dir),
        "sync_dir": str(sync_dir),
        "hitl_queue": str(hitl_queue),
        "bundle_file": str(bundle_file),
        "policy_xlsx": str(policy_file),
        "gurukul_csv": str(gurukul_file) if gurukul_file else "",
        "lora_dir": str(adapter_cfg.parent) if adapter_cfg else "",
        "pdfs": sorted(set(pdf_files)),
    }
    (base_dir / "resolved_paths.json").write_text(json.dumps(resolved, indent=2), encoding="utf-8")
    return resolved


if __name__ == "__main__":
    out = init_cloud_factory(install_deps=True)
    print("Resolved Workspace Paths:\n", json.dumps(out, indent=2))
