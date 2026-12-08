"""Task-driven engineering loop: perform declared file edits and validation commands.

This runner does not infer implementation from plans and never writes Git or roadmap
state. Its execution record is evidence about executed operations, not a substitute for
code changes.
"""
from __future__ import annotations

import hashlib
import json
import os
import shlex
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class FileOperation:
    path: str
    content: str
    mode: str = "write"  # write | append | replace
    old_text: str | None = None


@dataclass
class CommandCheck:
    name: str
    command: list[str]
    cwd: str = "."
    timeout_seconds: int = 300
    kind: str = "test"  # reconcile | audit | prioritize | research | architecture | integration | debug | test | security | performance | independent | governance | next
    env: dict[str, str] = field(default_factory=dict)


@dataclass
class EngineeringTask:
    objective_id: str
    title: str
    files: list[FileOperation] = field(default_factory=list)
    checks: list[CommandCheck] = field(default_factory=list)
    requires_changes: bool = True
    required_check_kinds: list[str] = field(default_factory=lambda: ["test", "independent"])
    operation_mode: str = "apply"  # apply | verify


class TaskDrivenEngineeringLoop:
    """Apply explicit artifact writes and execute real, bounded validation checks."""

    MAX_FILE_BYTES = 2_000_000
    MAX_COMMAND_TIMEOUT_SECONDS = 1800

    def __init__(self, repo_root: str | Path = ".") -> None:
        self.repo_root = Path(repo_root).resolve()

    def _safe_path(self, relative_path: str) -> Path:
        candidate = (self.repo_root / relative_path).resolve()
        if candidate != self.repo_root and self.repo_root not in candidate.parents:
            raise ValueError(f"Path escapes repository: {relative_path}")
        return candidate

    def _apply_file_operation(self, operation: FileOperation) -> dict[str, Any]:
        if operation.mode not in {"write", "append", "replace"}:
            raise ValueError(f"Unsupported file operation mode: {operation.mode}")
        if operation.mode == "replace" and not operation.old_text:
            raise ValueError("Replace operations require non-empty old_text")
        data = operation.content.encode("utf-8")
        if len(data) > self.MAX_FILE_BYTES:
            raise ValueError(f"File operation exceeds size limit: {operation.path}")
        target = self._safe_path(operation.path)
        target.parent.mkdir(parents=True, exist_ok=True)
        before_exists = target.exists()
        before_hash = hashlib.sha256(target.read_bytes()).hexdigest() if before_exists else None
        if operation.mode == "append":
            with target.open("a", encoding="utf-8", newline="") as stream:
                stream.write(operation.content)
        elif operation.mode == "replace":
            if not before_exists:
                raise ValueError(f"Cannot replace text in missing file: {operation.path}")
            current = target.read_text(encoding="utf-8")
            occurrences = current.count(operation.old_text or "")
            if occurrences != 1:
                raise ValueError(f"Expected exactly one replacement match in {operation.path}, found {occurrences}")
            target.write_text(current.replace(operation.old_text or "", operation.content, 1), encoding="utf-8", newline="")
        else:
            target.write_text(operation.content, encoding="utf-8", newline="")
        after_hash = hashlib.sha256(target.read_bytes()).hexdigest()
        return {
            "path": operation.path,
            "operation": operation.mode,
            "created": not before_exists,
            "changed": before_hash != after_hash,
            "sha256_before": before_hash,
            "sha256_after": after_hash,
            "bytes_after": target.stat().st_size,
        }

    def _run_check(self, check: CommandCheck) -> dict[str, Any]:
        """Run a bounded validation command.

        Expands ``{{ROOT}}`` placeholders in ``check.command`` to ``str(self.repo_root)``
        at runtime and injects ``repo_root`` and ``repo_root/src`` into ``PYTHONPATH``.
        """
        if not check.command or any(not isinstance(part, str) for part in check.command):
            raise ValueError(f"Command must be a non-empty argument list: {check.name}")
        # {{ROOT}} keeps task specs portable: it resolves to this repository at run time.
        command = [part.replace("{{ROOT}}", str(self.repo_root)) for part in check.command]
        if check.timeout_seconds < 1 or check.timeout_seconds > self.MAX_COMMAND_TIMEOUT_SECONDS:
            raise ValueError(f"Command timeout outside permitted range: {check.name}")
        cwd = self._safe_path(check.cwd)
        if not cwd.is_dir():
            raise ValueError(f"Check working directory does not exist: {check.cwd}")
        started = time.monotonic()
        try:
            result = subprocess.run(
                command,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=check.timeout_seconds,
                check=False,
                env={**os.environ, "PYTHONPATH": os.pathsep.join([str(self.repo_root), str(self.repo_root / "src")]), **(check.env or {})},
            )
            return {
                "name": check.name,
                "kind": check.kind,
                "command": check.command,
                "cwd": check.cwd,
                "exit_code": result.returncode,
                "passed": result.returncode == 0,
                "stdout": result.stdout[-12000:],
                "stderr": result.stderr[-12000:],
                "duration_seconds": round(time.monotonic() - started, 3),
            }
        except subprocess.TimeoutExpired as exc:
            return {
                "name": check.name,
                "kind": check.kind,
                "command": check.command,
                "cwd": check.cwd,
                "exit_code": None,
                "passed": False,
                "stdout": (exc.stdout or "")[-12000:] if isinstance(exc.stdout, str) else "",
                "stderr": f"Timed out after {check.timeout_seconds}s",
                "duration_seconds": round(time.monotonic() - started, 3),
            }

    def execute(self, task: EngineeringTask) -> dict[str, Any]:
        started_at = datetime.now(timezone.utc).isoformat()
        started = time.monotonic()
        writes: list[dict[str, Any]] = []
        checks: list[dict[str, Any]] = []
        errors: list[str] = []

        if task.operation_mode not in {"apply", "verify"}:
            errors.append(f"unsupported task operation mode: {task.operation_mode}")
        if not errors and task.operation_mode == "apply":
            for operation in task.files:
                try:
                    writes.append(self._apply_file_operation(operation))
                except (OSError, ValueError) as exc:
                    errors.append(f"file operation {operation.path}: {exc}")
                    break
        if not errors and task.operation_mode == "verify" and task.files:
            for operation in task.files:
                try:
                    target = self._safe_path(operation.path)
                    if not target.is_file():
                        raise ValueError(f"Expected implementation file is missing: {operation.path}")
                    content = target.read_text(encoding="utf-8")
                    if operation.content not in content:
                        raise ValueError(f"Expected implementation evidence is absent: {operation.path}")
                    writes.append({"path": operation.path, "operation": "verify", "created": False, "changed": False, "sha256_before": hashlib.sha256(target.read_bytes()).hexdigest(), "sha256_after": hashlib.sha256(target.read_bytes()).hexdigest(), "bytes_after": target.stat().st_size})
                except (OSError, ValueError) as exc:
                    errors.append(f"implementation verification {operation.path}: {exc}")
                    break
        if not errors:
            for check in task.checks:
                result = self._run_check(check)
                checks.append(result)
                if not result["passed"]:
                    errors.append(f"check failed: {check.name} (exit={result['exit_code']})")

        checks_passed = bool(checks) and all(check["passed"] for check in checks)
        has_changes = task.operation_mode == "apply" and any(write["changed"] for write in writes)
        completed_kinds = {check["kind"] for check in checks if check["passed"]}
        missing_check_kinds = sorted(set(task.required_check_kinds) - completed_kinds)
        if missing_check_kinds:
            errors.append(f"required evidence missing: {', '.join(missing_check_kinds)}")
        stage_statuses = {
            f"STAGE_{index:02d}_{name}": {"status": "NOT_RUN", "evidence": []}
            for index, name in enumerate((
                "OBSERVE", "RECONCILE", "AUDIT", "PRIORITIZE",
                "RESEARCH_AND_RESOURCE_DISCOVERY", "ARCHITECTURE_AND_DETAILED_PLANNING",
                "BUILD_AND_CODE", "INTEGRATE_AND_COMPLETE", "DEBUG_AND_DEFECT_REMEDIATION",
                "COMPREHENSIVE_TESTING", "SECURITY_AND_PRIVACY_HARDENING",
                "QUALITY_AND_PERFORMANCE_OPTIMIZATION", "INDEPENDENT_VERIFICATION_AND_CERTIFICATION",
                "RECORD_AND_LEARN", "GIT_AND_ARTIFACT_GOVERNANCE", "REPEAT_AND_CONTINUOUS_IMPROVEMENT"
            ), start=1)
        }
        if self.repo_root.is_dir():
            stage_statuses["STAGE_01_OBSERVE"] = {"status": "PASS", "evidence": [str(self.repo_root)]}
        if writes:
            build_status = "PASS" if (has_changes or task.operation_mode == "verify") else "BLOCK"
            stage_statuses["STAGE_07_BUILD_AND_CODE"] = {
                "status": build_status,
                "evidence": [write["path"] for write in writes],
                "mode": task.operation_mode
            }
        for kind, stage_id in {
            "reconcile": "STAGE_02_RECONCILE",
            "audit": "STAGE_03_AUDIT",
            "prioritize": "STAGE_04_PRIORITIZE",
            "research": "STAGE_05_RESEARCH_AND_RESOURCE_DISCOVERY",
            "architecture": "STAGE_06_ARCHITECTURE_AND_DETAILED_PLANNING",
            "integration": "STAGE_08_INTEGRATE_AND_COMPLETE",
            "debug": "STAGE_09_DEBUG_AND_DEFECT_REMEDIATION",
            "test": "STAGE_10_COMPREHENSIVE_TESTING",
            "security": "STAGE_11_SECURITY_AND_PRIVACY_HARDENING",
            "performance": "STAGE_12_QUALITY_AND_PERFORMANCE_OPTIMIZATION",
            "independent": "STAGE_13_INDEPENDENT_VERIFICATION_AND_CERTIFICATION",
            "governance": "STAGE_15_GIT_AND_ARTIFACT_GOVERNANCE",
            "next": "STAGE_16_REPEAT_AND_CONTINUOUS_IMPROVEMENT"
        }.items():
            matching = [check for check in checks if check["kind"] == kind]
            if matching:
                stage_statuses[stage_id] = {
                    "status": "PASS" if all(check["passed"] for check in matching) else "BLOCK",
                    "evidence": [check["name"] for check in matching]
                }
        change_gate = (has_changes if task.operation_mode == "apply" and task.requires_changes else True)
        complete = not errors and checks_passed and change_gate
        end_state = "COMPLETE" if complete else "BLOCKED"
        modified = [write["path"] for write in writes if write["changed"] and not write["created"]]
        created = [write["path"] for write in writes if write["changed"] and write["created"]]
        report = {
            "execution_id": f"LOOP-{hashlib.sha256((task.objective_id + started_at).encode()).hexdigest()[:12].upper()}",
            "objective": {"id": task.objective_id, "title": task.title},
            "state": end_state,
            "stage_statuses": stage_statuses,
            "started_at_utc": started_at,
            "duration_seconds": round(time.monotonic() - started, 3),
            "file_operations": writes,
            "created_files": created,
            "modified_files": modified,
            "checks": checks,
            "checks_passed": checks_passed,
            "errors": errors,
            "missing_check_kinds": missing_check_kinds,
            "git_mutated": False,
            "status_artifacts_mutated": False,
        }
        return report


def task_from_json(path: str | Path) -> EngineeringTask:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("objective"), dict):
        raise ValueError("Task file must contain an objective object")
    objective = payload["objective"]
    operations = [FileOperation(**entry) for entry in payload.get("files", [])]
    checks = [CommandCheck(**entry) for entry in payload.get("checks", [])]
    return EngineeringTask(
        objective_id=str(objective["id"]),
        title=str(objective["title"]),
        files=operations,
        checks=checks,
        requires_changes=bool(payload.get("requires_changes", True)),
        required_check_kinds=list(payload.get("required_check_kinds", ["test", "independent"])),
        operation_mode=str(payload.get("operation_mode", "apply")),
    )


def render_handoff(report: dict[str, Any]) -> str:
    """Render concise execution outcome from observed operations, never authored PASS claims."""
    return json.dumps(report, ensure_ascii=False, indent=2)
