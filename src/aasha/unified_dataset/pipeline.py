from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import base64
import io
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any, Iterable


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def normalize_text(value: Any) -> str:
    text = unicodedata.normalize("NFKC", str(value or "")).casefold()
    return re.sub(r"\s+", " ", text).strip()


def _ids(items: Any, keys: tuple[str, ...], expected: set[str]) -> set[str]:
    raw_values: list[str] = []
    found: set[str] = set()
    if not isinstance(items, list):
        return found
    for item in items:
        if isinstance(item, str):
            raw_values.append(item.strip())
        elif isinstance(item, dict):
            raw_values.extend(str(item[k]).strip() for k in keys if item.get(k))
    for expected_id in expected:
        if any(expected_id.casefold() in value.casefold() for value in raw_values):
            found.add(expected_id)
    for value in raw_values:
        candidate = value.rstrip("/")
        if "/" in candidate and not candidate.startswith("datasets/") and not candidate.startswith("models/"):
            if any(expected_id.casefold() in candidate.casefold() for expected_id in expected):
                continue
            found.add(candidate)
    return found


def reconcile_runtime_inventory(catalog_path: Path, runtime_inventory_path: Path) -> dict[str, Any]:
    catalog = load_json(catalog_path)
    runtime = load_json(runtime_inventory_path)
    expected_datasets = {x.get("kaggle_id") or x.get("mount_alias") for x in catalog.get("kaggle_datasets", []) if x.get("kaggle_id") or x.get("mount_alias")}
    expected_models = {x["model_id"] for x in catalog.get("attached_models", [])}
    dataset_evidence: list[Any] = []
    for key in ("datasets", "dataset_ids", "bundles", "csv_files", "pdf_files", "files"):
        value = runtime.get(key, [])
        if isinstance(value, list):
            dataset_evidence.extend(value)
    model_evidence: list[Any] = []
    for key in ("models", "model_ids", "gguf_models", "safetensors_or_bin", "lora_adapters"):
        value = runtime.get(key, [])
        if isinstance(value, list):
            model_evidence.extend(value)
    observed_datasets = _ids(dataset_evidence,
                             ("kaggle_id", "dataset_id", "id", "slug", "ref", "path"),
                             expected_datasets)
    observed_models = _ids(model_evidence,
                           ("model_id", "id", "slug", "ref", "path"),
                           expected_models)
    missing_datasets = sorted(expected_datasets - observed_datasets)
    missing_models = sorted(expected_models - observed_models)
    unexpected_datasets = sorted(observed_datasets - expected_datasets)
    unexpected_models = sorted(observed_models - expected_models)
    return {
        "schema_version": "1.0.0",
        "catalogue_dataset_count": len(expected_datasets),
        "catalogue_model_count": len(expected_models),
        "observed_dataset_count": len(observed_datasets),
        "observed_model_count": len(observed_models),
        "observed_datasets": sorted(observed_datasets),
        "observed_models": sorted(observed_models),
        "missing_datasets": missing_datasets,
        "missing_models": missing_models,
        "unexpected_datasets": unexpected_datasets,
        "unexpected_models": unexpected_models,
        "complete": not missing_datasets and not missing_models,
        "evidence_source": str(runtime_inventory_path),
        "note": "A repository snapshot is not a substitute for the runtime-generated Kaggle inventory."
    }


def _safe_relative(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    resolved_root = root.resolve()
    if candidate != resolved_root and resolved_root not in candidate.parents:
        raise ValueError(f"Path escapes dataset root: {relative}")
    return candidate


def _parse_value(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    stripped = value.strip()
    if stripped.startswith("[") or stripped.startswith("{"):
        try:
            return json.loads(stripped)
        except json.JSONDecodeError:
            return value
    return value


def _read_rows(path: Path, file_format: str) -> Iterable[dict[str, Any]]:
    fmt = file_format.lower()
    if fmt == "csv":
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            yield from csv.DictReader(handle)
        return
    if fmt in {"jsonl", "ndjson"}:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    row = json.loads(line)
                    if isinstance(row, dict):
                        yield row
        return
    if fmt == "json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, list):
            for row in payload:
                if isinstance(row, dict):
                    yield row
        elif isinstance(payload, dict):
            rows = payload.get("data", payload.get("records", payload.get("items")))
            if isinstance(rows, list):
                for row in rows:
                    if isinstance(row, dict):
                        yield row
        return
    if fmt == "parquet":
        try:
            import pyarrow.parquet as pq
        except ImportError as exc:
            raise RuntimeError("Parquet input requires optional pyarrow; install it in the Kaggle/Colab runtime.") from exc
        parquet_file = pq.ParquetFile(path)
        for batch in parquet_file.iter_batches(batch_size=256):
            for row in batch.to_pylist():
                if isinstance(row, dict):
                    yield row
        return
    raise ValueError(f"Unsupported format {file_format!r}; parquet requires a separately reviewed adapter.")


def _split_for(group_key: str, seed: str, ratios: dict[str, float]) -> str:
    digest = hashlib.sha256(f"{seed}:{group_key}".encode("utf-8")).hexdigest()
    point = int(digest[:16], 16) / float(16**16)
    train_end = float(ratios["train"])
    validation_end = train_end + float(ratios["validation"])
    if point < train_end:
        return "train"
    if point < validation_end:
        return "validation"
    return "test"



def _materialize_asset(
    value: Any,
    dataset_root: Path,
    output_dir: Path,
    source_id: str,
    source_field: str,
    license_id: str,
    max_asset_bytes: int = 50 * 1024 * 1024,
    requested_asset_type: str = "",
) -> dict[str, Any]:
    data: bytes | None = None
    extension = ".bin"
    source_path: str | None = None
    if isinstance(value, (bytes, bytearray)):
        data = bytes(value)
    elif isinstance(value, str):
        path = _safe_relative(dataset_root, value)
        if path.is_file():
            data = path.read_bytes()
            extension = path.suffix.lower() or ".bin"
            source_path = str(path.relative_to(dataset_root)).replace("\\", "/")
    elif isinstance(value, dict):
        raw = value.get("bytes")
        path_hint = value.get("path")
        if isinstance(raw, (bytes, bytearray)):
            data = bytes(raw)
        elif isinstance(raw, str) and value.get("encoding") == "base64":
            data = base64.b64decode(raw, validate=True)
        elif path_hint:
            path = _safe_relative(dataset_root, str(path_hint))
            if path.is_file():
                data = path.read_bytes()
                extension = path.suffix.lower() or ".bin"
                source_path = str(path.relative_to(dataset_root)).replace("\\", "/")
        if value.get("format"):
            fmt = str(value["format"]).lower().lstrip(".")
            extension = "." + fmt
        elif path_hint and Path(str(path_hint)).suffix:
            extension = Path(str(path_hint)).suffix.lower()
    elif hasattr(value, "save"):
        buffer = io.BytesIO()
        value.save(buffer, format="PNG")
        data = buffer.getvalue()
        extension = ".png"
    if data is None:
        raise ValueError("Asset value must be bytes, a dataset-relative path, a bytes/path object, or a PIL-like image")
    if not data or len(data) > max_asset_bytes:
        raise ValueError("Asset is empty or exceeds the configured size limit")
    if extension == ".bin":
        if data.startswith(b"\\x89PNG\\r\\n\\x1a\\n"):
            extension = ".png"
        elif data.startswith(b"\\xff\\xd8\\xff"):
            extension = ".jpg"
        elif data.startswith((b"GIF87a", b"GIF89a")):
            extension = ".gif"
        elif len(data) > 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            extension = ".webp"
    digest = hashlib.sha256(data).hexdigest()
    asset_id = sha256_text(f"{source_id}:{source_field}:{digest}")[:24]
    safe_ext = extension if re.fullmatch(r"\.[a-z0-9]{1,8}", extension) else ".bin"
    relative_path = Path("assets") / f"{digest}{safe_ext}"
    target = output_dir / relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        target.write_bytes(data)
    return {
        "asset_id": asset_id,
        "asset_type": requested_asset_type or ("image" if safe_ext in {".png", ".jpg", ".jpeg", ".webp", ".gif"} else "binary_asset"),
        "relative_path": str(relative_path).replace("\\", "/"),
        "sha256": digest,
        "bytes": len(data),
        "source_id": source_id,
        "source_field": source_field,
        "source_path": source_path,
        "license_id": license_id,
        "rights_status": "approved"
    }


def build_unified_dataset(
    dataset_root: Path,
    adapters_path: Path,
    policy_path: Path,
    output_dir: Path,
) -> dict[str, Any]:
    adapters_doc = load_json(adapters_path)
    policy = load_json(policy_path)
    split_policy = policy["split_policy"]
    ratios = split_policy["ratios"]
    if abs(sum(float(v) for v in ratios.values()) - 1.0) > 1e-9:
        raise ValueError("Split ratios must sum to 1.0")
    if set(ratios) != {"train", "validation", "test"}:
        raise ValueError("Split ratios must define train, validation, and test")

    accepted: list[dict[str, Any]] = []
    asset_records: dict[str, dict[str, Any]] = {}
    skipped: Counter[str] = Counter()
    seen_examples: set[str] = set()
    group_assignments: dict[str, str] = {}
    for adapter in adapters_doc.get("adapters", []):
        if not adapter.get("enabled", False):
            skipped["adapter_disabled"] += 1
            continue
        if adapter.get("rights_status") != "approved":
            skipped["rights_not_approved"] += 1
            continue
        if not adapter.get("training_eligible", False) and not adapter.get("evaluation_only", False):
            skipped["use_not_authorized"] += 1
            continue
        fields = adapter.get("fields", {})
        if not fields.get("question") or not fields.get("answer"):
            skipped["required_field_mapping_missing"] += 1
            continue
        path = _safe_relative(dataset_root, str(adapter["path"]))
        if not path.is_file():
            skipped["source_file_missing"] += 1
            continue
        file_format = adapter.get("format") or path.suffix.lstrip(".")
        for row_number, source_row in enumerate(_read_rows(path, file_format), start=1):
            mapped = {key: _parse_value(source_row.get(source_field))
                      for key, source_field in fields.items() if source_field}
            question = str(mapped.get("question") or "").strip()
            answer = mapped.get("answer")
            if not question or answer is None or str(answer).strip() == "":
                skipped["empty_required_value"] += 1
                continue
            fixed = adapter.get("fixed", {})
            source_record_id = mapped.get("source_record_id") or row_number
            explanation = mapped.get("explanation")
            asset_refs: list[dict[str, Any]] = []
            required_asset_failed = False
            for asset_field in adapter.get("asset_fields", []):
                source_field = asset_field.get("source_field")
                if not source_field or source_field not in source_row or source_row.get(source_field) in (None, ""):
                    if asset_field.get("required", False):
                        skipped["required_asset_missing"] += 1
                        required_asset_failed = True
                        break
                    continue
                try:
                    asset_ref = _materialize_asset(
                        source_row[source_field], dataset_root, output_dir,
                        adapter["source_id"], source_field,
                        adapter.get("license_id", "unknown"),
                        int(asset_field.get("max_asset_bytes", 50 * 1024 * 1024)),
                        str(asset_field.get("asset_type", ""))
                    )
                except (ValueError, OSError, base64.binascii.Error):
                    skipped["asset_materialization_failed"] += 1
                    if asset_field.get("required", False):
                        required_asset_failed = True
                        break
                    continue
                asset_refs.append(asset_ref)
                asset_records[asset_ref["asset_id"]] = asset_ref
            if required_asset_failed:
                continue
            duplicate_key = sha256_text(
                normalize_text(question) + "||" + normalize_text(answer) + "||" +
                normalize_text(explanation) + "||" + "|".join(sorted(x["sha256"] for x in asset_refs))
            )
            group_value = mapped.get("group_id") or normalize_text(question)
            if not group_value:
                skipped["empty_group_key"] += 1
                continue
            native_split = mapped.get("native_split") or fixed.get("native_split")
            if native_split:
                native_split = str(native_split).strip().lower()
                native_split = {"val": "validation", "valid": "validation"}.get(native_split, native_split)
                if native_split not in {"train", "validation", "test"}:
                    skipped["invalid_native_split"] += 1
                    continue
            if adapter.get("evaluation_only", False) and native_split != "test":
                skipped["evaluation_only_non_test"] += 1
                continue
            group_id = sha256_text(normalize_text(group_value))
            if native_split:
                assigned = group_assignments.get(group_id)
                if assigned and assigned != native_split:
                    raise ValueError("Native source split conflict for a shared question group")
                group_assignments[group_id] = native_split
                split = native_split
            else:
                split = group_assignments.get(group_id) or _split_for(
                    group_id, str(split_policy["seed"]), ratios
                )
                group_assignments[group_id] = split
            if duplicate_key in seen_examples:
                skipped["exact_duplicate_example"] += 1
                continue
            seen_examples.add(duplicate_key)
            record_id = sha256_text(f"{adapter['source_id']}:{adapter['path']}:{source_record_id}")[:24]
            record = {
                "schema": policy["canonical_record_schema"],
                "record_id": record_id,
                "source_id": adapter["source_id"],
                "source_record_id": str(source_record_id),
                "source_revision": adapter.get("source_revision", "unknown"),
                "license_id": adapter.get("license_id", "unknown"),
                "rights_status": "approved",
                "question": question,
                "answer": answer,
                "choices": mapped.get("choices"),
                "explanation": explanation,
                "reasoning": mapped.get("reasoning"),
                "language": mapped.get("language") or fixed.get("language", "unknown"),
                "board": mapped.get("board") or fixed.get("board"),
                "grade": mapped.get("grade") or fixed.get("grade"),
                "subject": mapped.get("subject") or fixed.get("subject"),
                "chapter": mapped.get("chapter") or fixed.get("chapter"),
                "concept_id": mapped.get("concept_id") or fixed.get("concept_id"),
                "task_type": mapped.get("task_type") or fixed.get("task_type", "question_answering"),
                "modality": mapped.get("modality") or fixed.get("modality", "multimodal" if asset_refs else "text"),
                "asset_refs": asset_refs or mapped.get("asset_refs"),
                "group_id": group_id,
            }
            record["split"] = split
            accepted.append(record)

    ids = [row["record_id"] for row in accepted]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate canonical record_id detected; provide stable unique source_record_id mappings.")
    group_splits: dict[str, set[str]] = {}
    for row in accepted:
        group_splits.setdefault(row["group_id"], set()).add(row["split"])
    leaking_groups = [key for key, values in group_splits.items() if len(values) != 1]
    if leaking_groups:
        raise ValueError(f"Split leakage detected for {len(leaking_groups)} groups")

    output_dir.mkdir(parents=True, exist_ok=True)
    referenced_asset_ids = {
        asset_ref.get("asset_id")
        for record in accepted
        for asset_ref in (record.get("asset_refs") or [])
        if isinstance(asset_ref, dict) and asset_ref.get("asset_id")
    }
    asset_records = {key: value for key, value in asset_records.items() if key in referenced_asset_ids}
    with (output_dir / "assets.jsonl").open("w", encoding="utf-8") as asset_handle:
        for asset in asset_records.values():
            asset_handle.write(json.dumps(asset, ensure_ascii=False) + "\\n")
    split_counts: Counter[str] = Counter()
    with (output_dir / "unified_dataset.jsonl").open("w", encoding="utf-8") as all_handle:
        handles = {
            name: (output_dir / f"{name}.jsonl").open("w", encoding="utf-8")
            for name in ("train", "validation", "test")
        }
        try:
            for row in accepted:
                line = json.dumps(row, ensure_ascii=False) + "\n"
                all_handle.write(line)
                handles[row["split"]].write(line)
                split_counts[row["split"]] += 1
        finally:
            for handle in handles.values():
                handle.close()

    report = {
        "schema_version": "1.0.0",
        "dataset_schema": policy["canonical_record_schema"],
        "accepted_records": len(accepted),
        "unique_groups": len(group_splits),
        "asset_count": len(asset_records),
        "split_counts": dict(split_counts),
        "skipped_reasons": dict(skipped),
        "leakage_groups": len(leaking_groups),
        "source_ids": sorted({row["source_id"] for row in accepted}),
        "training_rights_policy": "only records explicitly marked approved by an enabled adapter are included",
        "output_files": ["unified_dataset.jsonl", "train.jsonl", "validation.jsonl", "test.jsonl", "assets.jsonl", "assets/"],
    }
    write_json(output_dir / "build_report.json", report)
    return report



def scan_mounts(root: Path, catalog_path: Path, max_files: int = 20000) -> dict[str, Any]:
    """Inventory mounted file metadata and bounded structured schemas; never opens PDF/document payloads or model weights."""
    catalog = load_json(catalog_path)
    if not root.is_dir():
        raise FileNotFoundError(f"Mount root does not exist: {root}")
    extension_counts: Counter[str] = Counter()
    file_records: list[dict[str, Any]] = []
    pdf_not_opened = 0
    structured_schemas: list[dict[str, Any]] = []
    model_weight_files = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            pdf_not_opened += 1
            continue
        relative = str(path.relative_to(root)).replace("\\", "/")
        size = path.stat().st_size
        extension_counts[suffix or "[no_extension]"] += 1
        is_weight = suffix in {".gguf", ".safetensors", ".bin", ".pt", ".pth", ".model"}
        if is_weight:
            model_weight_files += 1
        item = {"path": relative, "bytes": size, "extension": suffix or None,
                "classification": "model_weight_metadata_only" if is_weight else "file_metadata"}
        if suffix == ".csv" and size <= 32 * 1024 * 1024:
            try:
                with path.open("r", encoding="utf-8-sig", newline="") as handle:
                    reader = csv.reader(handle)
                    header = next(reader, [])
                    sample_rows = [next(reader, []) for _ in range(2)]
                item["columns"] = header
                item["sample_row_widths"] = [len(row) for row in sample_rows if row]
                structured_schemas.append({"path": relative, "format": "csv", "columns": header})
            except (UnicodeDecodeError, csv.Error, OSError) as exc:
                item["schema_status"] = f"unreadable:{type(exc).__name__}"
        elif suffix in {".jsonl", ".ndjson"} and size <= 32 * 1024 * 1024:
            try:
                with path.open("r", encoding="utf-8") as handle:
                    first = next((line for line in handle if line.strip()), "")
                sample = json.loads(first) if first else None
                keys = sorted(sample.keys()) if isinstance(sample, dict) else []
                item["sample_keys"] = keys
                structured_schemas.append({"path": relative, "format": "jsonl", "sample_keys": keys})
            except (UnicodeDecodeError, json.JSONDecodeError, OSError) as exc:
                item["schema_status"] = f"unreadable:{type(exc).__name__}"
        elif suffix == ".parquet":
            try:
                import pyarrow.parquet as pq
                parquet_file = pq.ParquetFile(path)
                columns = parquet_file.schema.names
                row_count = parquet_file.metadata.num_rows
                item["columns"] = columns
                item["row_count"] = row_count
                structured_schemas.append({"path": relative, "format": "parquet",
                                           "columns": columns, "row_count": row_count})
            except ImportError:
                item["schema_status"] = "pyarrow_not_installed"
            except (OSError, ValueError) as exc:
                item["schema_status"] = f"unreadable:{type(exc).__name__}"
        elif suffix == ".json" and size <= 32 * 1024 * 1024:
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                sample = payload[0] if isinstance(payload, list) and payload else payload
                keys = sorted(sample.keys()) if isinstance(sample, dict) else []
                item["sample_keys"] = keys
                structured_schemas.append({"path": relative, "format": "json", "sample_keys": keys})
            except (UnicodeDecodeError, json.JSONDecodeError, OSError) as exc:
                item["schema_status"] = f"unreadable:{type(exc).__name__}"
        file_records.append(item)
        if len(file_records) >= max_files:
            break
    mount_dirs = sorted(p.name for p in root.iterdir() if p.is_dir())
    return {
        "schema_version": "1.0.0",
        "mount_root": str(root),
        "expected_dataset_ids": [x["kaggle_id"] for x in catalog.get("kaggle_datasets", [])],
        "expected_model_ids": [x["model_id"] for x in catalog.get("attached_models", [])],
        "mount_directories": mount_dirs,
        "file_count_indexed": len(file_records),
        "file_index_truncated": len(file_records) >= max_files,
        "files_by_extension": dict(sorted(extension_counts.items())),
        "model_weight_files_metadata_only": model_weight_files,
        "pdf_files_not_opened": pdf_not_opened,
        "structured_schema_samples": structured_schemas,
        "files": file_records,
        "limitations": [
            "Mount folder names cannot prove Kaggle owner/dataset identity where names collide.",
            "Exact dataset/model identity must come from the runtime inventory manifest.",
            "PDF/document payloads were not opened; no OCR or document processing was performed.",
            "Model weight bytes were not opened or loaded."
        ]
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AASHA unified dataset inventory and build")
    sub = parser.add_subparsers(dest="command", required=True)
    inventory = sub.add_parser("reconcile-inventory")
    inventory.add_argument("--catalog", type=Path, required=True)
    inventory.add_argument("--runtime-inventory", type=Path, required=True)
    inventory.add_argument("--output", type=Path, required=True)
    scan = sub.add_parser("scan-mounts")
    scan.add_argument("--root", type=Path, required=True)
    scan.add_argument("--catalog", type=Path, required=True)
    scan.add_argument("--output", type=Path, required=True)
    build = sub.add_parser("build")
    build.add_argument("--root", type=Path, required=True)
    build.add_argument("--adapters", type=Path, required=True)
    build.add_argument("--policy", type=Path, required=True)
    build.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "reconcile-inventory":
        result = reconcile_runtime_inventory(args.catalog, args.runtime_inventory)
        write_json(args.output, result)
        print(json.dumps(result, indent=2))
        return 0 if result["complete"] else 2
    if args.command == "scan-mounts":
        result = scan_mounts(args.root, args.catalog)
        write_json(args.output, result)
        print(json.dumps({k: v for k, v in result.items() if k != "files"}, indent=2))
        return 0
    result = build_unified_dataset(args.root, args.adapters, args.policy, args.output_dir)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
