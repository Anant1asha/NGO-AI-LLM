"""Metadata-only acquisition adapters for approved K-12 catalogue sources.

Fetches small source metadata documents only. Never downloads textbook PDFs,
corpus payloads, OCR text, model weights, or learning-content bytes.
"""
from __future__ import annotations
import argparse, base64, hashlib, json, re, sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.parse import quote
from .registry import SCHEMA_VERSION, ingest_manifest

USER_AGENT = "AASHA-K12-Metadata-Auditor/1.0"
MAX_RESPONSE_BYTES = 5 * 1024 * 1024
DEFAULT_TIMEOUT_SECONDS = 20
ALLOWED_HOSTS = {"huggingface.co", "api.github.com"}
SOURCE_CONFIG = Path("config/k12_resource_sources.json")
DEFAULT_DB = Path("data/k12_resource_registry.sqlite3")
SNAPSHOT_SCHEMA = """
CREATE TABLE IF NOT EXISTS manifest_snapshots (
 snapshot_id TEXT PRIMARY KEY, source_id TEXT NOT NULL, retrieved_at TEXT NOT NULL,
 source_revision TEXT NOT NULL, response_sha256 TEXT NOT NULL,
 manifest_sha256 TEXT NOT NULL, asset_count INTEGER NOT NULL, metadata_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_manifest_snapshots_source ON manifest_snapshots(source_id,retrieved_at);
"""

class AcquisitionError(RuntimeError):
    pass


class _AllowlistRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        from urllib.parse import urlparse
        parsed = urlparse(newurl)
        if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
            raise AcquisitionError(f"Refusing redirect to non-allowlisted host: {parsed.hostname}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def _request(url: str, accept: str = "application/json"):
    from urllib.parse import urlparse
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise AcquisitionError(f"Refusing non-allowlisted metadata host: {parsed.hostname}")
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    try:
        opener = build_opener(_AllowlistRedirectHandler())
        with opener.open(req, timeout=DEFAULT_TIMEOUT_SECONDS) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise AcquisitionError("Metadata response exceeds configured size limit")
            return raw, dict(response.headers.items())
    except (HTTPError, URLError, TimeoutError) as exc:
        raise AcquisitionError(f"Metadata request failed: {exc}") from exc

def _json_request(url: str):
    raw, headers = _request(url)
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AcquisitionError("Invalid JSON metadata response") from exc
    if not isinstance(payload, dict):
        raise AcquisitionError("Expected JSON object")
    return payload, raw, headers

def _load_config(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != SCHEMA_VERSION or not isinstance(data.get("sources"), list):
        raise AcquisitionError("Invalid source catalogue schema")
    return data

def _source(config, source_id):
    matches = [s for s in config["sources"] if s.get("source_id") == source_id]
    if len(matches) != 1:
        raise AcquisitionError(f"Expected one configured source: {source_id}")
    return matches[0]

def _commit(config, source_id, assets, db_path, response, revision, metadata=None):
    source = dict(_source(config, source_id))
    retrieved = _now()
    source["assets"] = assets
    manifest = {"schema_version": SCHEMA_VERSION, "sources": [source]}
    counts = ingest_manifest(manifest, db_path)
    canonical = json.dumps(manifest, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.executescript(SNAPSHOT_SCHEMA)
        response_sha = _sha(response)
        snapshot_id = _sha(f"{source_id}:{retrieved}:{response_sha}".encode())
        conn.execute(
            """INSERT INTO manifest_snapshots
            (snapshot_id,source_id,retrieved_at,source_revision,response_sha256,manifest_sha256,asset_count,metadata_json)
            VALUES(?,?,?,?,?,?,?,?)""",
            (snapshot_id, source_id, retrieved, revision, response_sha, _sha(canonical), len(assets),
             json.dumps(metadata or {}, ensure_ascii=False, sort_keys=True)))
    return {"source_id": source_id, "retrieved_at": retrieved, "source_revision": revision,
            "response_sha256": _sha(response), **counts, "metadata": metadata or {}}

def acquire_huggingface_dataset(repo_id="saisriteja/indian-school-textbooks-corpus",
                                config_path=SOURCE_CONFIG, db_path=DEFAULT_DB):
    config = _load_config(config_path)
    source_id = "hf.indian-school-textbooks-corpus"
    if repo_id != "saisriteja/indian-school-textbooks-corpus":
        raise AcquisitionError("Dataset id is not allowlisted")
    payload, raw, _ = _json_request(f"https://huggingface.co/api/datasets/{repo_id}")
    siblings = payload.get("siblings")
    if not isinstance(siblings, list):
        raise AcquisitionError("Hugging Face response has no siblings metadata")
    assets = []
    for item in siblings:
        if not isinstance(item, dict):
            continue
        name = str(item.get("rfilename", "")).strip()
        if name and name.lower().endswith((".pdf", ".txt", ".json", ".csv", ".md", ".parquet")):
            assets.append({"external_id": name, "title": Path(name).name,
                "source_url": f"https://huggingface.co/datasets/{repo_id}/tree/main/{name}",
                "rights_status": "conditional",
                "metadata": {"filename": name, "listing_only": True,
                             "lfs": item.get("lfs"), "blob_id": item.get("blobId")}})
    manifest_documents = []
    manifest_names = {"curriculum_map.json", "index.md", "readme.md"}
    for item in siblings:
        if not isinstance(item, dict):
            continue
        name = str(item.get("rfilename", "")).strip()
        if Path(name).name.casefold() not in manifest_names:
            continue
        encoded_name = quote(name, safe="/")
        document_url = f"https://huggingface.co/datasets/{repo_id}/raw/main/{encoded_name}"
        document_raw, _ = _request(document_url, accept="application/json,text/plain")
        document = {"filename": name, "bytes": len(document_raw), "sha256": _sha(document_raw)}
        if name.lower().endswith(".json"):
            try:
                document["parsed_metadata"] = json.loads(document_raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                document["parse_status"] = "invalid_json"
        else:
            document["text"] = document_raw.decode("utf-8", errors="replace")
        manifest_documents.append(document)
    return _commit(config, source_id, assets, db_path, raw, str(payload.get("sha", "unknown")),
                   {"repo_id": repo_id, "dataset_card": payload.get("cardData", {}),
                    "file_listing_only": True, "manifest_documents": manifest_documents})

def _parse_anuvaad_readme(readme: str):
    assets = {}
    language = ""
    for line in readme.splitlines():
        heading = re.match(r"^\s*#{1,4}\s+([^#]+?)\s*$", line)
        if heading:
            language = heading.group(1).strip().strip(chr(96))
        for label, url in re.findall(r"\[([^\]]+)\]\((https?://[^)]+)\)", line):
            if re.search(r"class[-_ ]?\d+|download|corpus", label, re.IGNORECASE):
                key = url.strip()
                assets[key] = {"external_id": key, "title": label.strip(), "source_url": key,
                    "rights_status": "conditional",
                    "metadata": {"language_heading": language, "label": label.strip(),
                                 "source": "Anuvaad OCR Corpus README"}}
    return list(assets.values())

def acquire_anuvaad_readme(config_path=SOURCE_CONFIG, db_path=DEFAULT_DB):
    config = _load_config(config_path)
    payload, raw, _ = _json_request("https://api.github.com/repos/project-anuvaad/anuvaad-ocr-corpus/readme")
    if payload.get("encoding") != "base64" or not payload.get("content"):
        raise AcquisitionError("GitHub README response is not base64 content")
    try:
        readme = base64.b64decode(payload["content"]).decode("utf-8")
    except (ValueError, UnicodeDecodeError) as exc:
        raise AcquisitionError("Could not decode Anuvaad README") from exc
    assets = _parse_anuvaad_readme(readme)
    if not assets:
        raise AcquisitionError("No explicit corpus links found in Anuvaad README")
    return _commit(config, "github.project-anuvaad.anuvaad-ocr-corpus", assets,
                   db_path, raw, str(payload.get("sha", "unknown")),
                   {"repository": "project-anuvaad/anuvaad-ocr-corpus",
                    "parsed_link_count": len(assets), "readme_only": True})

def import_diksha_export(export_path: Path, config_path=SOURCE_CONFIG, db_path=DEFAULT_DB):
    config = _load_config(config_path)
    raw = export_path.read_bytes()
    if len(raw) > MAX_RESPONSE_BYTES:
        raise AcquisitionError("DIKSHA metadata export exceeds size limit")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AcquisitionError("DIKSHA export must be JSON") from exc
    records = payload.get("items", payload.get("result", {}).get("content", []))
    if not isinstance(records, list):
        raise AcquisitionError("Expected items or result.content array")
    assets = []
    for item in records:
        if not isinstance(item, dict):
            continue
        identifier = str(item.get("identifier", item.get("id", ""))).strip()
        if not identifier:
            continue
        assets.append({"external_id": identifier,
            "title": str(item.get("name", item.get("title", ""))),
            "board": str(item.get("board", item.get("boardId", ""))),
            "grade": str(item.get("gradeLevel", item.get("grade", ""))),
            "subject": str(item.get("subject", item.get("subjectName", ""))),
            "medium": str(item.get("medium", item.get("mediumName", ""))),
            "academic_year": str(item.get("academicYear", "")),
            "source_url": str(item.get("url", item.get("artifactUrl", ""))),
            "license_id": str(item.get("license", item.get("licenseDetails", ""))),
            "rights_status": "conditional",
            "metadata": {"attributions": item.get("attributions", []),
                         "language": item.get("language", item.get("languageCode", "")),
                         "content_type": item.get("contentType", ""),
                         "edition": item.get("edition", item.get("editionName", "")),
                         "publication_year": item.get("publicationYear", item.get("year", "")),
                         "source_metadata": item}})
    if not assets:
        raise AcquisitionError("No DIKSHA records with identifiers found")
    return _commit(config, "diksha.platform.resources", assets, db_path, raw,
                   str(payload.get("snapshotId", payload.get("lastUpdatedOn", "user-export"))),
                   {"import_file": export_path.name, "imported_records": len(assets),
                    "manual_export": True})

def main():
    parser = argparse.ArgumentParser(description="AASHA metadata-only K-12 source acquisition")
    sub = parser.add_subparsers(dest="command", required=True)
    hf = sub.add_parser("huggingface")
    hf.add_argument("--repo", default="saisriteja/indian-school-textbooks-corpus")
    anuvaad = sub.add_parser("anuvaad")
    diksha = sub.add_parser("diksha-import")
    diksha.add_argument("export", type=Path)
    for command in (hf, anuvaad, diksha):
        command.add_argument("--config", type=Path, default=SOURCE_CONFIG)
        command.add_argument("--db", type=Path, default=DEFAULT_DB)
    args = parser.parse_args()
    if args.command == "huggingface":
        result = acquire_huggingface_dataset(args.repo, args.config, args.db)
    elif args.command == "anuvaad":
        result = acquire_anuvaad_readme(args.config, args.db)
    else:
        result = import_diksha_export(args.export, args.config, args.db)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
