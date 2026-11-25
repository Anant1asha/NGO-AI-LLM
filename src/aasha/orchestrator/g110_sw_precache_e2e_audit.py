"""
G110: Offline 500-Unit-Test Milestone & E2E Service Worker Remediation Audit
Chains G108 (HTML5 Compiler) -> G109 (SW Precache) -> G105 (Student Completion)
-> G106 (Cohort Closure) -> G107 (Parent Digest QR) with SHA-256 verification,
<= 20 MiB enforcement, and zero external URLs.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List

from src.aasha.orchestrator.g105_student_remediation_completion import (
    record_student_remediation_completion,
    verify_remediation_completion,
)
from src.aasha.orchestrator.g106_cohort_remediation_closure import (
    evaluate_cohort_remediation_closure,
    verify_cohort_remediation_closure,
)
from src.aasha.orchestrator.g107_parent_remediation_digest_qr import (
    build_parent_remediation_digest_qr,
    verify_parent_remediation_digest_qr,
)
from src.aasha.orchestrator.g108_pipeline_remediation_compiler import (
    compile_remediation_html5_module,
)
from src.aasha.orchestrator.g109_pwa_remediation_precache import (
    build_pwa_remediation_precache_manifest,
    verify_pwa_remediation_precache_manifest,
)


def run_g110_remediation_and_sw_e2e_audit(
    center_id: str,
    student_id: str,
    chapter_id: str,
    hotspot_nodes: List[str],
    output_dir: Path | str,
    post_score_pct: float = 92.0,
) -> Dict[str, Any]:
    cid = str(center_id or "").strip()
    sid = str(student_id or "").strip()
    chid = str(chapter_id or "").strip()
    if not cid or not sid or not chid:
        return {"ok": False, "error": "CENTER_STUDENT_AND_CHAPTER_REQUIRED"}

    compiled = compile_remediation_html5_module(
        export_id=f"REM-{cid}-{chid}",
        center_id=cid,
        chapter_id=chid,
        hotspot_nodes=hotspot_nodes,
        output_dir=output_dir,
    )
    if not compiled.get("ok"):
        return {"ok": False, "error": compiled.get("error")}

    precache = build_pwa_remediation_precache_manifest(cid, sid, [compiled])
    if not precache.get("ok") or not verify_pwa_remediation_precache_manifest(precache):
        return {"ok": False, "error": "PRECACHE_VERIFY_FAILED"}

    completion = record_student_remediation_completion(
        student_id=sid,
        export_id=compiled["export_id"],
        node_id=hotspot_nodes[0],
        post_score_pct=post_score_pct,
    )
    if not completion.get("ok") or not verify_remediation_completion(completion):
        return {"ok": False, "error": "COMPLETION_VERIFY_FAILED"}

    closure = evaluate_cohort_remediation_closure(
        export_id=compiled["export_id"],
        center_id=cid,
        completions=[completion],
    )
    if not closure.get("ok") or not verify_cohort_remediation_closure(closure):
        return {"ok": False, "error": "CLOSURE_VERIFY_FAILED"}

    digest = build_parent_remediation_digest_qr(
        student_id=sid,
        center_id=cid,
        closure_id=closure["closure_id"],
        chapter_id=chid,
        clearance_rate_pct=closure["clearance_rate_pct"],
        closure_status=closure["closure_status"],
    )
    if not digest.get("ok") or not verify_parent_remediation_digest_qr(digest):
        return {"ok": False, "error": "DIGEST_VERIFY_FAILED"}

    audit: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.sw.remediation.g110.audit.v1",
        "center_id": cid,
        "student_id": sid,
        "chapter_id": chid,
        "html_bytes": compiled["html_bytes"],
        "under_20mib": compiled["under_20mib"],
        "zero_external_urls": compiled["zero_external_urls"],
        "precache_sha256": precache["precache_sha256"],
        "completion_sha256": completion["completion_sha256"],
        "closure_sha256": closure["closure_sha256"],
        "digest_sha256": digest["digest_sha256"],
        "all_chains_verified": True,
        "offline_only": True,
    }
    audit["g110_audit_sha256"] = hashlib.sha256(
        json.dumps(audit, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return audit
