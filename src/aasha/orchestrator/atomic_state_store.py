"""
Atomic State Integrity Handler for PC_ANTIGRAVITY_STATE.json
Enforces retry-wrapped reads and atomic write-fsync-rename operations so the
Argon V3 loop cursor never corrupts during cloud/PC handoffs.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict


def read_state_with_retry(
    state_path: Path | str,
    max_retries: int = 4,
    backoff_sec: float = 0.05,
) -> Dict[str, Any]:
    path = Path(state_path)
    last_err: Exception | None = None
    for attempt in range(max_retries):
        try:
            raw = path.read_text(encoding="utf-8")
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError("State JSON root must be a dict")
            return data
        except Exception as exc:
            last_err = exc
            if attempt < max_retries - 1:
                time.sleep(backoff_sec * (2 ** attempt))
    raise RuntimeError(f"Failed to read state {path} after {max_retries} attempts: {last_err}")


def atomic_write_state(
    state_path: Path | str,
    payload: Dict[str, Any],
) -> Path:
    path = Path(state_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    serialized = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    with open(tmp_path, "w", encoding="utf-8") as fh:
        fh.write(serialized)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp_path, path)
    return path
