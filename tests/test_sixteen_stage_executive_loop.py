"""Unit & Integration Tests for the 16-Stage Executive Engineering Loop & 3 Engineering Safeguards."""

from __future__ import annotations

import unittest

from src.aasha.orchestrator.sixteen_stage_executive_loop import (
    CHIEF_SPECIALIZED_SUBAGENTS,
    EXECUTIVE_ORCHESTRATION_ROSTER,
    REQUIRED_20_REPORT_FIELDS,
    Executive16StageLoopOrchestrator,
    TaskExecutionRequest,
)


class TestSixteenStageExecutiveLoop(unittest.TestCase):
    def test_full_feature_16_stages_and_20_field_report(self) -> None:
        orch = Executive16StageLoopOrchestrator(".")
        rep = orch.execute_16_stage_cycle()

        for field in REQUIRED_20_REPORT_FIELDS:
            self.assertIn(field, rep, f"Missing required report field: {field}")

        self.assertEqual(len(rep["STAGE_STATUS"]), 16)
        self.assertEqual(len(EXECUTIVE_ORCHESTRATION_ROSTER), 9)
        self.assertEqual(rep["CERTIFICATION"]["verdict"], "PASS")
        self.assertEqual(rep["CERTIFICATION"]["task_lifecycle_state"], "COMPLETE")
        self.assertTrue(rep["CERTIFICATION"]["independent_verification_enforced"])

    def test_safeguard_1_docs_only_marks_non_applicable_stages(self) -> None:
        orch = Executive16StageLoopOrchestrator(".")
        req = TaskExecutionRequest(
            objective_id="DOCS-UPDATE-01",
            title="Update README and architecture diagram",
            task_profile="DOCS_ONLY",
        )
        rep = orch.execute_16_stage_cycle(req)
        st = rep["STAGE_STATUS"]
        self.assertEqual(st["STAGE_05_RESEARCH_AND_RESOURCE_DISCOVERY"]["status"], "NOT_APPLICABLE")
        self.assertEqual(st["STAGE_08_INTEGRATE_AND_COMPLETE"]["status"], "NOT_APPLICABLE")
        self.assertEqual(st["STAGE_09_DEBUG_AND_DEFECT_REMEDIATION"]["status"], "NOT_APPLICABLE")
        self.assertEqual(st["STAGE_12_QUALITY_AND_PERFORMANCE_OPTIMIZATION"]["status"], "NOT_APPLICABLE")
        self.assertIn("Documentation-only", st["STAGE_12_QUALITY_AND_PERFORMANCE_OPTIMIZATION"]["reason"])

    def test_safeguard_2_blocks_developer_self_certification(self) -> None:
        orch = Executive16StageLoopOrchestrator(".")
        req = TaskExecutionRequest(
            objective_id="SELF-CERT-ATTEMPT",
            title="Attempt self-certification by builder",
            builder_agent_id="CHIEF_DEVELOPER",
            verifier_agent_id="CHIEF_DEVELOPER",
        )
        with self.assertRaises(PermissionError):
            orch.execute_16_stage_cycle(req)

    def test_safeguard_3_unfinished_feature_stays_in_progress_or_blocked(self) -> None:
        orch = Executive16StageLoopOrchestrator(".")
        req_incomplete = TaskExecutionRequest(
            objective_id="PARTIAL-FEATURE-01",
            title="Partially wired feature",
            coding_complete=True,
            integration_complete=False,
            defects_remediated=True,
        )
        rep_inc = orch.execute_16_stage_cycle(req_incomplete)
        self.assertEqual(rep_inc["CERTIFICATION"]["task_lifecycle_state"], "IN_PROGRESS")
        self.assertEqual(rep_inc["CERTIFICATION"]["verdict"], "CONDITIONAL")

        req_blocked = TaskExecutionRequest(
            objective_id="REPEATED-FAILURE-01",
            title="Unhealed defect after 3 repair attempts",
            repair_attempts_used=3,
        )
        rep_blk = orch.execute_16_stage_cycle(req_blocked)
        self.assertEqual(rep_blk["CERTIFICATION"]["task_lifecycle_state"], "BLOCKED")
        self.assertEqual(rep_blk["CERTIFICATION"]["verdict"], "BLOCK")

    def test_expanded_executive_plan_blueprint_and_54_subagents(self) -> None:
        orch = Executive16StageLoopOrchestrator(".")
        req = TaskExecutionRequest(objective_id="G96-PLAN-TEST", title="Verify expanded 54-subagent /plan blueprint")
        plan = orch.build_executive_execution_plan(req)
        self.assertEqual(plan["schema_version"], "aasha.executive.plan.v3")
        self.assertEqual(len(plan["parallel_execution_lanes"]), 5)
        self.assertEqual(len(plan["stage_gates"]), 16)
        self.assertEqual(len(CHIEF_SPECIALIZED_SUBAGENTS), 9)
        for chief, subs in CHIEF_SPECIALIZED_SUBAGENTS.items():
            self.assertGreaterEqual(len(subs), 5, f"{chief} has < 5 subagents")
            self.assertLessEqual(len(subs), 10, f"{chief} has > 10 subagents")
        self.assertEqual(plan["subagents_per_chief_policy"]["total"], 54)
        self.assertTrue(plan["hard_invariants"]["windows_safe_git_pathspec"])
        rep = orch.execute_16_stage_cycle(req)
        self.assertIn("anti_dummy_build_gates", rep["IMPLEMENTATION_DETAILS"])
        self.assertTrue(rep["IMPLEMENTATION_DETAILS"]["anti_dummy_build_gates"]["subagents_per_chief_range_ok"])

    def test_coding_and_build_execution_contract_and_syntax_check(self) -> None:
        orch = Executive16StageLoopOrchestrator(".")
        req = TaskExecutionRequest(
            objective_id="G96-BUILD-CONTRACT",
            title="Verify 4-subphase coding & build contract + real syntax verification",
            files_modified=["src/aasha/orchestrator/sixteen_stage_executive_loop.py"],
        )
        plan = orch.build_executive_execution_plan(req)
        contract = plan["coding_and_build_execution_contract"]
        self.assertEqual(len(contract["mandatory_subphases"]), 4)
        self.assertTrue(contract["require_real_syntax_compile_check"])
        self.assertTrue(contract["reject_static_only_ui_stubs"])
        rep = orch.execute_16_stage_cycle(req)
        bcheck = rep["IMPLEMENTATION_DETAILS"]["build_syntax_verification"]
        self.assertTrue(bcheck["build_syntax_ok"])
        self.assertEqual(bcheck["files_syntax_checked"], 1)


if __name__ == "__main__":
    unittest.main()
