#!/usr/bin/env python3
"""Zero-dependency pytest runner & offline compatibility shim for AASHA AIOS.

- When real `pytest` is installed (and `--offline-stdlib` is not set), runs
  `python3 -m pytest -o pythonpath=src` with `src/` stripped from PYTHONPATH so
  `src/pytest.py` never shadows the real pytest CLI.
- When `pytest` is unavailable (airgapped/offline environments) or when
  `--offline-stdlib` is passed, executes `test_*` functions directly using a
  minimal stdlib shim supporting `pytest.raises`, `pytest.approx`, `tmp_path`,
  and `monkeypatch`.
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import importlib.util
import inspect
import math
import os
import re
import subprocess
import sys
import tempfile
import traceback
import types
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
TESTS_DIR = REPO_ROOT / "tests"


def discover_pytest_only_files(tests_dir: Path = TESTS_DIR) -> list[Path]:
    found: list[Path] = []
    for p in sorted(tests_dir.glob("test_*.py")):
        src = p.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(src, filename=str(p))
        imports_pytest = False
        has_unittest = False
        has_top_test = any(
            isinstance(n, ast.FunctionDef) and n.name.startswith("test_")
            for n in tree.body
        )
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "pytest":
                        imports_pytest = True
                    elif alias.name == "unittest":
                        has_unittest = True
            elif isinstance(node, ast.ImportFrom):
                if node.module == "pytest":
                    imports_pytest = True
                elif node.module == "unittest":
                    has_unittest = True
        if imports_pytest or (has_top_test and not has_unittest):
            found.append(p)
    return found


def _real_pytest_available() -> bool:
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    proc = subprocess.run(
        [sys.executable, "-c", "import pytest; assert hasattr(pytest, 'main')"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0


class _Approx:
    def __init__(self, expected: float, rel: float = 1e-6, abs: float = 1e-12):
        self.expected = expected
        self.rel = rel
        self.abs = abs

    def __eq__(self, other: object) -> bool:
        try:
            return math.isclose(float(other), float(self.expected), rel_tol=self.rel, abs_tol=self.abs)
        except (TypeError, ValueError):
            return False

    def __repr__(self) -> str:
        return f"approx({self.expected!r})"


class _ExcInfo:
    def __init__(self) -> None:
        self.value: BaseException | None = None
        self.type: type[BaseException] | None = None


class _MonkeyPatch:
    def __init__(self) -> None:
        self._undo: list[Any] = []

    def setattr(self, target: Any, name: str, value: Any) -> None:
        sentinel = object()
        old = getattr(target, name, sentinel)
        setattr(target, name, value)
        self._undo.append(lambda: delattr(target, name) if old is sentinel else setattr(target, name, old))

    def setenv(self, name: str, value: str) -> None:
        old = os.environ.get(name)
        os.environ[name] = value
        self._undo.append(lambda: os.environ.pop(name, None) if old is None else os.environ.__setitem__(name, old))

    def delenv(self, name: str, raising: bool = True) -> None:
        if name not in os.environ:
            if raising:
                raise KeyError(name)
            return
        old = os.environ.pop(name)
        self._undo.append(lambda: os.environ.__setitem__(name, old))

    def chdir(self, path: str | Path) -> None:
        old = os.getcwd()
        os.chdir(path)
        self._undo.append(lambda: os.chdir(old))

    def undo(self) -> None:
        while self._undo:
            self._undo.pop()()


def _install_stdlib_pytest_shim() -> None:
    mod = types.ModuleType("pytest")

    @contextlib.contextmanager
    def raises(exc_type: type[BaseException] | tuple[type[BaseException], ...], match: str | None = None):
        info = _ExcInfo()
        try:
            yield info
        except exc_type as exc:
            info.value = exc
            info.type = type(exc)
            if match is not None and not re.search(match, str(exc)):
                raise AssertionError(f"Regex {match!r} did not match {str(exc)!r}") from exc
            return
        raise AssertionError(f"Expected {exc_type} to be raised, but no matching exception occurred.")

    mod.raises = raises  # type: ignore[attr-defined]
    mod.approx = _Approx  # type: ignore[attr-defined]
    sys.modules["pytest"] = mod


def run_offline_stdlib(targets: list[Path], verbose: bool = False) -> int:
    if str(SRC_DIR) not in sys.path:
        sys.path.insert(0, str(SRC_DIR))
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    _install_stdlib_pytest_shim()

    passed = 0
    failed = 0
    for idx, path in enumerate(targets):
        spec = importlib.util.spec_from_file_location(f"_aasha_pytest_compat_{idx}_{path.stem}", path)
        if spec is None or spec.loader is None:
            print(f"ERROR loading {path}", file=sys.stderr)
            failed += 1
            continue
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        funcs = [
            (name, obj)
            for name, obj in inspect.getmembers(module, inspect.isfunction)
            if name.startswith("test_") and obj.__module__ == module.__name__
        ]
        for fname, fn in funcs:
            params = list(inspect.signature(fn).parameters.keys())
            mp = _MonkeyPatch()
            with tempfile.TemporaryDirectory(prefix="aasha_pytest_") as td:
                kwargs: dict[str, Any] = {}
                for p in params:
                    if p == "tmp_path":
                        kwargs[p] = Path(td)
                    elif p == "monkeypatch":
                        kwargs[p] = mp
                    else:
                        raise RuntimeError(f"Unsupported fixture {p!r} in {path.name}::{fname}")
                try:
                    fn(**kwargs)
                    passed += 1
                    if verbose:
                        print(f"PASS {path.name}::{fname}")
                except Exception:
                    failed += 1
                    print(f"FAIL {path.name}::{fname}", file=sys.stderr)
                    traceback.print_exc()
                finally:
                    mp.undo()

    print(f"[offline-stdlib] {passed} passed, {failed} failed across {len(targets)} files")
    return 0 if failed == 0 else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run AASHA pytest-only suites with offline stdlib fallback.")
    parser.add_argument("files", nargs="*", help="Test files to run (default: all discovered pytest-only suites)")
    parser.add_argument("--list-pytest-only", action="store_true", help="Print discovered pytest-only suites and exit")
    parser.add_argument("--offline-stdlib", action="store_true", help="Force zero-dependency stdlib runner")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    args = parser.parse_args(argv)

    targets = [Path(f).resolve() for f in args.files] if args.files else discover_pytest_only_files()
    if args.list_pytest_only:
        for p in targets:
            print(p.relative_to(REPO_ROOT))
        return 0

    if not args.offline_stdlib and _real_pytest_available():
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        cmd = [sys.executable, "-m", "pytest", "-o", "pythonpath=src", "-v" if args.verbose else "-q"] + [
            str(p) for p in targets
        ]
        return subprocess.run(cmd, cwd=str(REPO_ROOT), env=env).returncode

    return run_offline_stdlib(targets, verbose=args.verbose)


if __name__ == "__main__":
    raise SystemExit(main())
