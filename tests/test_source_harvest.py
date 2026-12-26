import base64
import json
from pathlib import Path

import pytest

from aasha.unified_dataset.source_harvest import HarvestError, harvest_approved_sources


def write_json(path: Path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


def test_no_sources_are_harvested_without_explicit_human_approval(tmp_path):
    catalog = {"engineering_sources": [{"source_id": "repo", "kind": "github_repository",
                "canonical_url": "https://github.com/owner/repo"}]}
    approvals = {"approved_sources": []}
    cp, ap = tmp_path / "catalog.json", tmp_path / "approvals.json"
    write_json(cp, catalog)
    write_json(ap, approvals)
    result = harvest_approved_sources(cp, ap, tmp_path / "out.jsonl",
                                      fetch_json=lambda url: (_ for _ in ()).throw(AssertionError("network called")))
    assert result["harvested_source_files"] == 0
    assert result["source_execution_performed"] is False


def test_harvester_requires_pinned_commit_and_licence_approval(tmp_path):
    catalog = {"engineering_sources": [{"source_id": "repo", "kind": "github_repository",
                "canonical_url": "https://github.com/owner/repo"}]}
    approvals = {"approved_sources": [{
        "source_id": "repo", "repo_full_name": "owner/repo",
        "commit_sha": "main", "license_approved": True, "license_id": "MIT",
        "approved_by": "human", "approved_at": "2026-12-27"
    }]}
    cp, ap = tmp_path / "catalog.json", tmp_path / "approvals.json"
    write_json(cp, catalog)
    write_json(ap, approvals)
    with pytest.raises(HarvestError, match="Pinned 40-character commit SHA"):
        harvest_approved_sources(cp, ap, tmp_path / "out.jsonl")


def test_harvester_extracts_only_approved_text_source_files(tmp_path):
    catalog = {"engineering_sources": [{"source_id": "repo", "kind": "github_repository",
                "canonical_url": "https://github.com/owner/repo"}]}
    approvals = {"approved_sources": [{
        "source_id": "repo", "repo_full_name": "owner/repo", "commit_sha": "a" * 40,
        "license_approved": True, "license_id": "MIT", "approved_by": "reviewer",
        "approved_at": "2026-12-27"
    }]}
    cp, ap = tmp_path / "catalog.json", tmp_path / "approvals.json"
    write_json(cp, catalog)
    write_json(ap, approvals)
    code = b"export const answer = 42;"
    tree = {"tree": [
        {"path": "src/index.js", "type": "blob", "sha": "blob1", "size": len(code)},
        {"path": "node_modules/lib/index.js", "type": "blob", "sha": "blob2", "size": 100},
        {"path": "dist/bundle.min.js", "type": "blob", "sha": "blob3", "size": 100},
        {"path": "LICENSE", "type": "blob", "sha": "blob4", "size": 20}
    ]}
    blob = {"encoding": "base64", "content": base64.b64encode(code).decode("ascii")}
    def fake_fetch(url):
        if "/git/trees/" in url:
            return tree, json.dumps(tree).encode()
        if "/git/blobs/blob1" in url or "/git/blobs/blob4" in url:
            return blob, json.dumps(blob).encode()
        raise AssertionError(f"Unexpected URL: {url}")
    output = tmp_path / "source.jsonl"
    result = harvest_approved_sources(cp, ap, output, fetch_json=fake_fetch)
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert result["harvested_source_files"] == 2
    assert {row["path"] for row in rows} == {"src/index.js", "LICENSE"}
    assert all(row["execution_status"] == "not_executed" for row in rows)
    assert all(row["license_id"] == "MIT" for row in rows)


def test_harvester_rejects_repository_not_in_catalogue(tmp_path):
    cp, ap = tmp_path / "catalog.json", tmp_path / "approvals.json"
    write_json(cp, {"engineering_sources": []})
    write_json(ap, {"approved_sources": [{
        "source_id": "unknown", "repo_full_name": "owner/repo", "commit_sha": "a" * 40,
        "license_approved": True, "license_id": "MIT", "approved_by": "reviewer",
        "approved_at": "2026-12-27"
    }]})
    with pytest.raises(HarvestError, match="not in the engineering catalogue"):
        harvest_approved_sources(cp, ap, tmp_path / "out.jsonl")


def test_harvester_skips_secret_suspected_files(tmp_path):
    catalog = {"engineering_sources": [{"source_id": "repo", "kind": "github_repository",
                "canonical_url": "https://github.com/owner/repo"}]}
    approvals = {"approved_sources": [{
        "source_id": "repo", "repo_full_name": "owner/repo", "commit_sha": "a" * 40,
        "license_approved": True, "license_id": "MIT", "approved_by": "reviewer",
        "approved_at": "2026-12-27"
    }]}
    cp, ap = tmp_path / "catalog.json", tmp_path / "approvals.json"
    write_json(cp, catalog)
    write_json(ap, approvals)
    code = b'const api_key = "THIS_IS_A_LONG_TEST_SECRET";'
    tree = {"tree": [{"path": "src/secret.js", "type": "blob", "sha": "blob1", "size": len(code)}]}
    blob = {"encoding": "base64", "content": base64.b64encode(code).decode("ascii")}
    def fake_fetch(url):
        if "/git/trees/" in url:
            return tree, json.dumps(tree).encode()
        return blob, json.dumps(blob).encode()
    result = harvest_approved_sources(cp, ap, tmp_path / "out.jsonl", fetch_json=fake_fetch)
    assert result["harvested_source_files"] == 0
    assert result["skipped"]["oversize_or_secret_suspected"] == 1
