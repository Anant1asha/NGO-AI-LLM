from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

from .source_scout import ScoutError, _fetch_json

ALLOWED_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".html", ".css", ".json", ".md",
    ".glsl", ".vert", ".frag", ".wgsl", ".yml", ".yaml"
}
EXCLUDED_PARTS = {
    ".git", "node_modules", "vendor", "dist", "build", "coverage",
    ".next", ".venv", "venv", "__pycache__", "target"
}
SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"(?i)(api[_-]?key|access[_-]?token|client[_-]?secret)\s*[:=]\s*['\"][^'\"]{12,}['\"]")
]
MAX_FILE_BYTES = 256 * 1024
MAX_TOTAL_BYTES = 10 * 1024 * 1024
MAX_FILES = 500


class HarvestError(RuntimeError):
    pass


def _valid_sha(value: str) -> bool:
    return bool(re.fullmatch(r"[0-9a-fA-F]{40}", value or ""))


def _language(path: str) -> str:
    suffix = Path(path).suffix.lower()
    return {
        ".py": "python", ".js": "javascript", ".jsx": "javascript-react",
        ".ts": "typescript", ".tsx": "typescript-react", ".html": "html",
        ".css": "css", ".json": "json", ".md": "markdown", ".glsl": "glsl",
        ".vert": "glsl", ".frag": "glsl", ".wgsl": "wgsl",
        ".yml": "yaml", ".yaml": "yaml"
    }.get(suffix, "text")


def _is_candidate(path: str) -> bool:
    parts = Path(path).parts
    if any(part in EXCLUDED_PARTS for part in parts):
        return False
    name = parts[-1].lower() if parts else ""
    if name.endswith((".min.js", ".map", ".lock")):
        return False
    if name in {"license", "license.md", "copying", "copying.md", "notice", "notice.txt"}:
        return True
    return Path(path).suffix.lower() in ALLOWED_EXTENSIONS


def _has_secret(content: str) -> bool:
    return any(pattern.search(content) for pattern in SECRET_PATTERNS)


def harvest_approved_sources(
    catalog_path: Path,
    approvals_path: Path,
    output_path: Path,
    fetch_json=_fetch_json
) -> dict[str, Any]:
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    approvals = json.loads(approvals_path.read_text(encoding="utf-8"))
    known = {
        item["source_id"]: item
        for item in catalog.get("engineering_sources", [])
        if item.get("kind") == "github_repository"
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    harvested = 0
    skipped: dict[str, int] = {}
    total_bytes = 0
    with output_path.open("w", encoding="utf-8") as out:
        for approval in approvals.get("approved_sources", []):
            source_id = approval.get("source_id")
            repo = approval.get("repo_full_name")
            commit_sha = approval.get("commit_sha", "")
            if source_id not in known:
                raise HarvestError(f"Source is not in the engineering catalogue: {source_id}")
            if not approval.get("license_approved") or not approval.get("license_id"):
                raise HarvestError(f"Explicit licence approval and license_id required: {source_id}")
            if not approval.get("approved_by") or not approval.get("approved_at"):
                raise HarvestError(f"Human approval provenance required: {source_id}")
            if not _valid_sha(commit_sha):
                raise HarvestError(f"Pinned 40-character commit SHA required: {source_id}")
            canonical = known[source_id]["canonical_url"].rstrip("/")
            if canonical != f"https://github.com/{repo}":
                raise HarvestError(f"Repository does not match catalogue identity: {source_id}")
            repo_q = quote(repo, safe="/")
            tree_url = f"https://api.github.com/repos/{repo_q}/git/trees/{commit_sha}?recursive=1"
            tree_payload, _ = fetch_json(tree_url)
            tree_entries = tree_payload.get("tree")
            if not isinstance(tree_entries, list):
                raise HarvestError(f"Git tree response missing tree array: {source_id}")
            file_limit = min(int(approval.get("max_files", MAX_FILES)), MAX_FILES)
            byte_limit = min(int(approval.get("max_total_bytes", MAX_TOTAL_BYTES)), MAX_TOTAL_BYTES)
            source_bytes = 0
            source_files = 0
            for entry in tree_entries:
                path = entry.get("path", "")
                blob_sha = entry.get("sha")
                size = int(entry.get("size") or 0)
                if entry.get("type") != "blob" or not _is_candidate(path):
                    continue
                if size <= 0 or size > MAX_FILE_BYTES or not blob_sha:
                    skipped["file_size_or_blob_invalid"] = skipped.get("file_size_or_blob_invalid", 0) + 1
                    continue
                if source_files >= file_limit or source_bytes + size > byte_limit:
                    skipped["source_budget_reached"] = skipped.get("source_budget_reached", 0) + 1
                    break
                blob_url = f"https://api.github.com/repos/{repo_q}/git/blobs/{blob_sha}"
                blob_payload, _ = fetch_json(blob_url)
                if blob_payload.get("encoding") != "base64":
                    skipped["unsupported_blob_encoding"] = skipped.get("unsupported_blob_encoding", 0) + 1
                    continue
                try:
                    raw = base64.b64decode(blob_payload.get("content", ""), validate=False)
                    text_content = raw.decode("utf-8")
                except (ValueError, UnicodeDecodeError):
                    skipped["binary_or_invalid_utf8"] = skipped.get("binary_or_invalid_utf8", 0) + 1
                    continue
                if len(raw) > MAX_FILE_BYTES or _has_secret(text_content):
                    skipped["oversize_or_secret_suspected"] = skipped.get("oversize_or_secret_suspected", 0) + 1
                    continue
                record = {
                    "schema": "aasha.engineering-source-file.v1",
                    "source_id": source_id,
                    "repo_full_name": repo,
                    "commit_sha": commit_sha,
                    "path": path,
                    "source_url": f"https://github.com/{repo}/blob/{commit_sha}/{path}",
                    "license_id": approval["license_id"],
                    "license_approved_by": approval["approved_by"],
                    "license_approved_at": approval["approved_at"],
                    "language": _language(path),
                    "file_sha256": hashlib.sha256(raw).hexdigest(),
                    "content": text_content,
                    "execution_status": "not_executed"
                }
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
                harvested += 1
                source_files += 1
                source_bytes += len(raw)
                total_bytes += len(raw)
    return {
        "schema_version": "1.0.0",
        "harvested_source_files": harvested,
        "total_source_bytes": total_bytes,
        "skipped": skipped,
        "source_execution_performed": False,
        "repository_clone_performed": False,
        "model_weights_loaded": False,
        "safety_note": "Only pinned, human-approved GitHub sources are harvested. No code is installed, executed or imported."
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AASHA approval-gated GitHub source-code harvester")
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--approvals", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    result = harvest_approved_sources(args.catalog, args.approvals, args.output)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
