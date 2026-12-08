from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from src.aasha.orchestrator.task_driven_engineering_loop import (
    CommandCheck,
    EngineeringTask,
    FileOperation,
    TaskDrivenEngineeringLoop,
    task_from_json,
)


class TestTaskDrivenEngineeringLoop(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.runner = TaskDrivenEngineeringLoop(self.root)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_writes_real_file_and_passes_real_command(self) -> None:
        task = EngineeringTask(
            objective_id="WRITE-AND-TEST",
            title="Write a source artifact and execute a verifier",
            files=[FileOperation("src/answer.py", "value = 42\n")],
            checks=[
                CommandCheck(name="unit-test", kind="test", command=[sys.executable, "-c", "assert 6 * 7 == 42"]),
                CommandCheck(name="independent-review", kind="independent", command=[sys.executable, "-c", "from pathlib import Path; assert '42' in Path('src/answer.py').read_text()"]),
            ],
        )
        report = self.runner.execute(task)
        self.assertEqual(report["state"], "COMPLETE")
        self.assertEqual(report["created_files"], ["src/answer.py"])
        self.assertEqual(len(report["checks"]), 2)
        self.assertTrue(all(check["passed"] for check in report["checks"]))
        self.assertEqual((self.root / "src/answer.py").read_text(), "value = 42\n")
        self.assertFalse(report["git_mutated"])

    def test_failure_blocks_completion_and_skips_later_checks(self) -> None:
        task = EngineeringTask(
            objective_id="FAIL-CLOSED",
            title="Stop after a failed command",
            files=[FileOperation("artifact.txt", "written")],
            checks=[
                CommandCheck(name="fail", command=[sys.executable, "-c", "raise SystemExit(7)"]),
                CommandCheck(name="must-not-run", command=[sys.executable, "-c", "print('bad')"]),
            ],
        )
        report = self.runner.execute(task)
        self.assertEqual(report["state"], "BLOCKED")
        self.assertEqual(report["checks"][0]["exit_code"], 7)
        self.assertEqual(len(report["checks"]), 2)

    def test_rejects_parent_traversal_without_writing(self) -> None:
        task = EngineeringTask(
            objective_id="PATH-TRAVERSAL",
            title="Reject an unsafe write",
            files=[FileOperation("../outside.txt", "must not write")],
            checks=[CommandCheck(name="not-run", command=[sys.executable, "-c", "pass"])],
        )
        report = self.runner.execute(task)
        self.assertEqual(report["state"], "BLOCKED")
        self.assertFalse((self.root.parent / "outside.txt").exists())
        self.assertEqual(report["checks"], [])

    def test_failed_check_does_not_claim_complete_even_after_file_write(self) -> None:
        report = self.runner.execute(EngineeringTask(
            objective_id="REAL-GATE",
            title="A failed gate stays failed",
            files=[FileOperation("changed.js", "not valid javascript")],
            checks=[CommandCheck(name="explicit-failure", command=[sys.executable, "-c", "assert False"])],
        ))
        self.assertEqual(report["state"], "BLOCKED")
        self.assertTrue(report["file_operations"][0]["changed"])
        self.assertFalse(report["checks"][0]["passed"])

    def test_missing_independent_verifier_evidence_blocks_completion(self) -> None:
        task = EngineeringTask(
            objective_id="MISSING-VERIFIER",
            title="Cannot self-certify from tests alone",
            files=[FileOperation("feature.py", "ready = True\n")],
            checks=[CommandCheck(name="unit-tests", kind="test", command=[sys.executable, "-c", "pass"])],
        )
        report = self.runner.execute(task)
        self.assertEqual(report["state"], "BLOCKED")
        self.assertIn("independent", report["missing_check_kinds"])
        self.assertEqual(report["stage_statuses"]["STAGE_13_INDEPENDENT_VERIFICATION_AND_CERTIFICATION"]["status"], "NOT_RUN")

    def test_task_json_drives_file_writes_and_test_commands(self) -> None:
        task_path = self.root / "task.json"
        task_path.write_text(json.dumps({
            "objective": {"id": "JSON-TASK", "title": "Execute JSON task"},
            "files": [{"path": "generated.js", "content": "export const ready = true;"}],
            "checks": [
                {"name": "syntax", "kind": "test", "command": ["node", "--check", "generated.js"]},
                {"name": "independent-content-check", "kind": "independent", "command": [sys.executable, "-c", "from pathlib import Path; assert 'ready' in Path('generated.js').read_text()"]}
            ]
        }), encoding="utf-8")
        task = task_from_json(task_path)
        report = self.runner.execute(task)
        self.assertEqual(report["state"], "COMPLETE")
        self.assertEqual(len(report["checks"]), 2)
        self.assertTrue(all(check["passed"] for check in report["checks"]))

    def test_exact_replace_changes_one_declared_region(self) -> None:
        (self.root / "app.js").write_text("const marker = 1;\\n", encoding="utf-8")
        report = self.runner.execute(EngineeringTask(
            objective_id="TARGETED-REPLACE",
            title="Update one exact source region",
            files=[FileOperation("app.js", "const marker = 2;\\n", "replace", "const marker = 1;\\n")],
            checks=[
                CommandCheck("replace-test", [sys.executable, "-c", "assert 'marker = 2' in open('app.js').read()"], kind="test"),
                CommandCheck("replace-review", [sys.executable, "-c", "assert open('app.js').read().count('marker') == 1"], kind="independent"),
            ],
        ))
        self.assertEqual(report["state"], "COMPLETE")

    def test_verify_mode_never_applies_declared_edits(self) -> None:
        target = self.root / "app.js"
        target.write_text("existing source", encoding="utf-8")
        report = self.runner.execute(EngineeringTask(
            objective_id="VERIFY-IS-READONLY",
            title="Verify evidence without writing",
            files=[FileOperation("app.js", "existing source", "write")],
            checks=[
                CommandCheck("verify-test", [sys.executable, "-c", "assert True"], kind="test"),
                CommandCheck("verify-independent", [sys.executable, "-c", "assert True"], kind="independent"),
            ],
            requires_changes=False,
            operation_mode="verify",
        ))
        self.assertEqual(report["state"], "COMPLETE")
        self.assertEqual(target.read_text(encoding="utf-8"), "existing source")
        self.assertTrue(all(operation["operation"] == "verify" for operation in report["file_operations"]))

    def test_exact_replace_rejects_ambiguous_text(self) -> None:
        (self.root / "app.js").write_text("marker marker", encoding="utf-8")
        report = self.runner.execute(EngineeringTask(
            objective_id="AMBIGUOUS-REPLACE",
            title="Refuse a multi-match edit",
            files=[FileOperation("app.js", "updated", "replace", "marker")],
            checks=[CommandCheck("should-not-run", [sys.executable, "-c", "pass"], kind="test")],
        ))
        self.assertEqual(report["state"], "BLOCKED")
        self.assertIn("found 2", report["errors"][0])
        self.assertEqual((self.root / "app.js").read_text(), "marker marker")

    def test_append_operation_preserves_existing_content(self) -> None:
        (self.root / "ledger.jsonl").write_text('{"event":1}\n', encoding="utf-8")
        report = self.runner.execute(EngineeringTask(
            objective_id="APPEND-EVIDENCE",
            title="Append an audit event",
            files=[FileOperation("ledger.jsonl", '{"event":2}\n', "append")],
            checks=[
                CommandCheck(name="ledger-test", kind="test", command=[sys.executable, "-c", "assert True"]),
                CommandCheck(name="independent-ledger-count", kind="independent", command=[
                    sys.executable, "-c", "from pathlib import Path; assert len(Path('ledger.jsonl').read_text().splitlines()) == 2"
                ]),
            ],
        ))
        self.assertEqual(report["state"], "COMPLETE")
        self.assertEqual(len((self.root / "ledger.jsonl").read_text().splitlines()), 2)

    def test_root_placeholder_expands_to_repo_root(self) -> None:
        (self.root / "marker.txt").write_text("ok", encoding="utf-8")
        report = self.runner.execute(EngineeringTask(
            objective_id="ROOT-EXPANSION",
            title="Expand {{ROOT}} placeholder in check commands",
            files=[],
            checks=[
                CommandCheck(
                    name="root-test",
                    kind="test",
                    command=[sys.executable, "-c", "import sys; from pathlib import Path; assert Path(sys.argv[1]).read_text() == 'ok'", "{{ROOT}}/marker.txt"],
                ),
                CommandCheck(
                    name="root-independent",
                    kind="independent",
                    command=[sys.executable, "-c", "import sys; from pathlib import Path; assert Path(sys.argv[1]).resolve() == Path('.').resolve()", "{{ROOT}}"],
                ),
            ],
            requires_changes=False,
            operation_mode="verify",
        ))
        self.assertEqual(report["state"], "COMPLETE")
        self.assertTrue(all(check["passed"] for check in report["checks"]))


if __name__ == "__main__":
    unittest.main()
