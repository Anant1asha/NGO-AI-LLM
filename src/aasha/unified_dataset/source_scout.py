from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

ALLOWED_HOSTS = {"huggingface.co", "api.github.com"}
MAX_BYTES = 2 * 1024 * 1024
TIMEOUT_SECONDS = 15


class ScoutError(RuntimeError):
    pass


class _SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urlparse(newurl)
        if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
            raise ScoutError(f"Redirect to non-allowlisted host rejected: {parsed.hostname}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _fetch_json(url: str) -> tuple[dict[str, Any], bytes]:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ScoutError(f"Non-allowlisted metadata URL: {url}")
    request = Request(url, headers={
        "User-Agent": "AASHA-Unified-Source-Scout/1.0",
        "Accept": "application/json"
    })
    try:
        opener = build_opener(_SafeRedirect())
        with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
            raw = response.read(MAX_BYTES + 1)
    except (HTTPError, URLError, TimeoutError) as exc:
        raise ScoutError(f"Metadata request failed: {type(exc).__name__}") from exc
    if len(raw) > MAX_BYTES:
        raise ScoutError("Metadata response exceeded 2 MiB limit")
    payload = json.loads(raw.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ScoutError("Expected JSON object metadata")
    return payload, raw


def _compact(source: dict[str, Any], payload: dict[str, Any], raw: bytes) -> dict[str, Any]:
    if source.get("kind") == "huggingface_dataset":
        siblings = payload.get("siblings") or []
        metadata = {
            "id": payload.get("id"),
            "author": payload.get("author"),
            "downloads": payload.get("downloads"),
            "likes": payload.get("likes"),
            "last_modified": payload.get("lastModified"),
            "private": payload.get("private"),
            "gated": payload.get("gated"),
            "tags": payload.get("tags", [])[:100],
            "file_count": len(siblings),
            "file_names_sample": [x.get("rfilename") for x in siblings[:100] if isinstance(x, dict)]
        }
        revision = payload.get("sha") or payload.get("lastModified")
    else:
        license_info = payload.get("license") or {}
        metadata = {
            "full_name": payload.get("full_name"),
            "html_url": payload.get("html_url"),
            "description": payload.get("description"),
            "default_branch": payload.get("default_branch"),
            "archived": payload.get("archived"),
            "pushed_at": payload.get("pushed_at"),
            "size_kb": payload.get("size"),
            "stars": payload.get("stargazers_count"),
            "language": payload.get("language"),
            "topics": payload.get("topics", [])[:100],
            "license_spdx_id": license_info.get("spdx_id") if isinstance(license_info, dict) else None
        }
        revision = payload.get("pushed_at")
    return {
        "source_id": source["source_id"],
        "kind": source["kind"],
        "canonical_url": source["canonical_url"],
        "api_url": source.get("api_url"),
        "status": "metadata_retrieved",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "upstream_revision": revision,
        "response_sha256": hashlib.sha256(raw).hexdigest(),
        "declared_license_from_catalogue": source.get("declared_license", source.get("license_status")),
        "metadata": metadata,
        "payload_downloaded": False,
        "repository_cloned": False,
        "code_executed": False
    }


def scout_catalog(catalog_path: Path) -> dict[str, Any]:
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    sources = (
        catalog.get("candidate_datasets", [])
        + catalog.get("engineering_sources", [])
        + catalog.get("multimedia_asset_sources", [])
    )
    results = []
    for source in sources:
        api_url = source.get("api_url")
        if not api_url:
            results.append({
                "source_id": source["source_id"],
                "canonical_url": source["canonical_url"],
                "status": "manual_catalogue_review_required",
                "payload_downloaded": False,
                "code_executed": False
            })
            continue
        try:
            payload, raw = _fetch_json(api_url)
            results.append(_compact(source, payload, raw))
        except (ScoutError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            results.append({
                "source_id": source["source_id"],
                "canonical_url": source["canonical_url"],
                "api_url": api_url,
                "status": "metadata_error",
                "error": str(exc),
                "payload_downloaded": False,
                "code_executed": False
            })
    return {
        "schema_version": "1.0.0",
        "catalogue_path": str(catalog_path),
        "scouted_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_count": len(sources),
        "metadata_retrieved": sum(x["status"] == "metadata_retrieved" for x in results),
        "manual_review_required": sum(x["status"] == "manual_catalogue_review_required" for x in results),
        "metadata_errors": sum(x["status"] == "metadata_error" for x in results),
        "results": results,
        "safety": {
            "allowlisted_hosts": sorted(ALLOWED_HOSTS),
            "max_response_bytes": MAX_BYTES,
            "dataset_files_downloaded": False,
            "repositories_cloned": False,
            "source_code_executed": False,
            "model_weights_loaded": False
        }
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AASHA metadata-only dataset and code source scout")
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    result = scout_catalog(args.catalog)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "results"}, indent=2))
    return 0 if result["metadata_errors"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
