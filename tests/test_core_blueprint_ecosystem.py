import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from aasha.orchestrator.aasha_asset_vault_packer import AashaAssetVaultPacker
from aasha.orchestrator.aasha_colab_v2_runner import run_colab_v2_cycle
from aasha.orchestrator.atomic_state_store import atomic_write_state, read_state_with_retry
from aasha.orchestrator.design_agent import build_chapter_design_spec, select_simulation_tier
from aasha.orchestrator.ncert_ingestion_pipeline import ingest_and_compile_ncert_chapter
from aasha.orchestrator.perseus_widget_engine import import_perseus_question_json, lint_all_k12_perseus_questions, lint_perseus_item, render_offline_math_html
from aasha.orchestrator.k12_batch_curriculum_compiler import DEFAULT_K12_CHAPTER_SPECS, compile_all_k12_chapters
from aasha.orchestrator.k12_curriculum_matrix import CHAPTER_QA_BANK, resolve_nep_stage
from aasha.orchestrator.ncert_curriculum_scraper_bank import NCERT_CHAPTER_BANK
from aasha.orchestrator.playable_qa_agent import DualUsePlayableQAAgent

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestCoreBlueprintEcosystem(unittest.TestCase):
    def test_atomic_state_store_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sp = Path(td) / "PC_ANTIGRAVITY_STATE.json"
            atomic_write_state(sp, {"cursor": "G157", "phase": "MVP"})
            loaded = read_state_with_retry(sp)
            self.assertEqual(loaded["cursor"], "G157")

    def test_k12_nep_stages_tier_selection_and_playable_qa_agent(self) -> None:
        self.assertEqual(resolve_nep_stage(1), "FOUNDATIONAL_K_2")
        self.assertEqual(resolve_nep_stage(4), "PREPARATORY_3_5")
        self.assertEqual(resolve_nep_stage(7), "MIDDLE_6_8")
        self.assertEqual(resolve_nep_stage(11), "SECONDARY_9_12")

        t1 = select_simulation_tier("math", 4, "Fractions")
        self.assertEqual(t1["tier"], "TIER_1_OSS_REPO")
        self.assertEqual(t1["engine"], "GCompris")

        t2 = select_simulation_tier("physics", 10, "Circuit Construction Lab")
        self.assertEqual(t2["tier"], "TIER_2_PHET_HTML5")

        t3 = select_simulation_tier("biology", 9, "Human Heart 3D Anatomy")
        self.assertEqual(t3["tier"], "TIER_3_THREEJS_DRACO")

        spec = build_chapter_design_spec("NCERT-G01-MATH-COUNT", "math", 1, "Counting")
        self.assertEqual(spec["nep_stage"], "FOUNDATIONAL_K_2")
        self.assertGreaterEqual(len(spec["bilingual_qa"]), 2)
        self.assertEqual(len(spec["bilingual_qa"][0]["hints_en"]), 4)

        agent = DualUsePlayableQAAgent()
        act = agent.step({"info": {"description": "Move player", "controls": "ArrowRight Space", "width": 640, "height": 360}})
        self.assertEqual(act.tool, "sequence")
        self.assertLessEqual(len(act.params["steps"]), 200)

    def test_asset_vault_assembler_and_verify_gate_and_downsampling(self) -> None:
        packer = AashaAssetVaultPacker()
        packer.add_bytes("test.glb", "model/gltf-binary", b"glTF\x02\x00\x00\x00")
        js = packer.emit_runtime_hydrator_js()
        self.assertIn("URL.createObjectURL", js)
        self.assertIn("geometry.dispose()", js)
        self.assertIn("material.dispose()", js)
        self.assertIn("ImageBitmap.close()", js)

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            try:
                (td_path / "scripts").symlink_to(REPO_ROOT / "scripts")
            except OSError:
                shutil.copytree(REPO_ROOT / "scripts", td_path / "scripts")
            state_path = td_path / "PC_ANTIGRAVITY_STATE.json"
            atomic_write_state(state_path, {"active_chunk_id": "K12-BUILD"})

            oversize = b"X" * 16_000_000  # base64 ~21.3 MB -> fails 20 MiB gate on high
            res = run_colab_v2_cycle(
                repo_root=td_path,
                state_path=state_path,
                chapter_id="NCERT-G09-BIO-HEART-3D",
                subject="biology",
                grade=9,
                topic="Human Heart 3D Anatomy",
                extra_binary_assets={"oversize_raw.bin": oversize},
            )
            self.assertTrue(res["ok"])
            self.assertEqual(res["tier"], "TIER_3_THREEJS_DRACO")
            self.assertEqual(res["quality"], "medium")
            self.assertTrue(res["gate_report"]["checks"]["k12PlatformUiOk"])
            self.assertTrue(res["gate_report"]["checks"]["noTemplateLeakage"])
            self.assertTrue(res["gate_report"]["checks"]["touchTargetsMin44Px"])
            self.assertTrue(res["gate_report"]["checks"]["hasMultiScreenQuest"])
            self.assertTrue(res["gate_report"]["checks"]["hasLleWordPanel"])
            self.assertTrue(res["gate_report"]["checks"]["hasTeasEventBus"])
            self.assertTrue(res["gate_report"]["checks"]["hasWebAudioSfx"])
            self.assertTrue(res["gate_report"]["checks"]["playableQaSmokeOk"])
            self.assertTrue(Path(res["hitl_bundle"]).exists())

            bad_html = td_path / "bad.html"
            bad_html.write_text('<script src="https://files.pixijs.download/transcoders/ktx/libktx.js"></script>', encoding="utf-8")
            proc = subprocess.run(["node", str(REPO_ROOT / "scripts" / "verify-gate.mjs"), str(bad_html)], capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)
            rep = json.loads(proc.stdout)
            self.assertFalse(rep["checks"]["zeroExternalUrls"])


    def test_k12_batch_curriculum_compiler_all_12_grades(self) -> None:
        self.assertEqual(len(DEFAULT_K12_CHAPTER_SPECS), 28)
        for cid, _, _, _ in DEFAULT_K12_CHAPTER_SPECS:
            self.assertIn(cid, CHAPTER_QA_BANK)
            self.assertEqual(len(CHAPTER_QA_BANK[cid][0]["hints_en"]), 4)
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            shutil.copytree(REPO_ROOT / "scripts", td_path / "scripts")
            sp = td_path / "PC_ANTIGRAVITY_STATE.json"
            atomic_write_state(sp, {"active_chunk_id": "K12-BATCH"})
            summary = compile_all_k12_chapters(
                td_path, sp, chapter_specs=DEFAULT_K12_CHAPTER_SPECS[:2]
            )
            self.assertTrue(summary["all_passed"])
            self.assertEqual(summary["total_chapters"], 2)
            self.assertTrue((td_path / "HITL_REVIEW_QUEUE" / "K12_CURRICULUM_INDEX.json").exists())

    def test_ncert_ingestion_pipeline_normalizes_and_gates(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            shutil.copytree(REPO_ROOT / "scripts", td_path / "scripts")
            res = ingest_and_compile_ncert_chapter(
                payload={
                    "chapter_id": "NCERT-G09-MATH-POLYNOMIALS-TEST",
                    "subject": "math",
                    "grade": 9,
                    "topic": "Polynomials",
                    "bilingual_qa": [
                        {
                            "en": "What is the degree of 3x^2 + 2x + 1?",
                            "hi": "3x^2 + 2x + 1 की घात क्या है?",
                            "options_en": ["2", "3", "1"],
                            "options_hi": ["2", "3", "1"],
                            "correct_index": 0,
                            "hints_en": ["H1: Look at the highest exponent of x."],
                        }
                    ],
                },
                repo_root=td_path,
            )
            self.assertTrue(res["ok"])
            self.assertTrue(res["gate_report"]["checks"]["hasProgressiveHints"])
            self.assertTrue(res["gate_report"]["checks"]["hasMultiScreenQuest"])

    def test_perseus_widget_engine_importer_linter_and_math(self) -> None:
        math_html = render_offline_math_html(r"\frac{3}{4} + x^2")
        self.assertIn("aasha-frac", math_html)
        self.assertIn("<sup>2</sup>", math_html)
        sample_perseus = {
            "question": {
                "content": "Compute $3/4 + 1/4$: [[☃ numeric-input 1]]",
                "widgets": {
                    "numeric-input 1": {
                        "type": "numeric-input",
                        "options": {"answers": [{"status": "correct", "value": 1.0, "maxError": 0.01}]},
                    }
                },
            },
            "hints": [{"content": "Both denominators are 4."}],
        }
        self.assertEqual(lint_perseus_item(sample_perseus), [])
        converted = import_perseus_question_json(sample_perseus, "TEST-FRAC")
        self.assertTrue(converted["numeric_widget"]["enabled"])
        self.assertEqual(converted["numeric_widget"]["target"], 1.0)


    def test_grade_11_12_stem_expansion_lle_perseus_and_sim_params(self) -> None:
        new_chapters = [
            "NCERT-G11-PHY-KINEMATICS",
            "NCERT-G11-MATH-TRIGONOMETRY",
            "NCERT-G12-MATH-CALCULUS",
            "NCERT-G12-CS-ALGORITHMS",
        ]
        spec_ids = {cid for cid, _, _, _ in DEFAULT_K12_CHAPTER_SPECS}
        for cid in new_chapters:
            self.assertIn(cid, spec_ids)
            self.assertIn(cid, NCERT_CHAPTER_BANK)
            mat = NCERT_CHAPTER_BANK[cid]
            self.assertGreaterEqual(len(mat.get("lle_vocab", {})), 8)
            for word, entry in mat["lle_vocab"].items():
                self.assertEqual(len(entry), 3)
                self.assertTrue(any("\u0900" <= ch <= "\u097f" for ch in entry[0]))
                self.assertTrue(any("\u0900" <= ch <= "\u097f" for ch in entry[1]))
            self.assertIn("sim_params", mat)
            self.assertIn("min", mat["sim_params"])
            self.assertIn("max", mat["sim_params"])

            self.assertIn(cid, CHAPTER_QA_BANK)
            qa_items = CHAPTER_QA_BANK[cid]
            self.assertGreaterEqual(len(qa_items), 2)
            for q in qa_items:
                self.assertEqual(len(q["hints_en"]), 4)
                self.assertEqual(len(q["hints_hi"]), 4)
                self.assertEqual(q["m_en"][q["correct_index"]], "")
                self.assertEqual(q["m_hi"][q["correct_index"]], "")
                self.assertTrue(q["numeric_widget"]["enabled"])
                self.assertIsInstance(q["numeric_widget"]["target"], (int, float))

    def test_grade_8_to_10_middle_secondary_expansion_lle_perseus_and_sim_params(self) -> None:
        new_chapters = [
            "NCERT-G08-GEO-RESOURCES",
            "NCERT-G09-ECON-PALAMPUR",
            "NCERT-G10-CHEM-ACIDS-BASES",
            "NCERT-G10-BIO-HEREDITY",
        ]
        spec_ids = {cid for cid, _, _, _ in DEFAULT_K12_CHAPTER_SPECS}
        for cid in new_chapters:
            self.assertIn(cid, spec_ids)
            self.assertIn(cid, NCERT_CHAPTER_BANK)
            mat = NCERT_CHAPTER_BANK[cid]
            self.assertGreaterEqual(len(mat.get("lle_vocab", {})), 8)
            for word, entry in mat["lle_vocab"].items():
                self.assertEqual(len(entry), 3)
                self.assertTrue(any("\u0900" <= ch <= "\u097f" for ch in entry[0]))
                self.assertTrue(any("\u0900" <= ch <= "\u097f" for ch in entry[1]))
            self.assertIn("sim_params", mat)
            self.assertIn("min", mat["sim_params"])
            self.assertIn("max", mat["sim_params"])

            self.assertIn(cid, CHAPTER_QA_BANK)
            qa_items = CHAPTER_QA_BANK[cid]
            self.assertGreaterEqual(len(qa_items), 2)
            for q in qa_items:
                self.assertEqual(len(q["hints_en"]), 4)
                self.assertEqual(len(q["hints_hi"]), 4)
                self.assertEqual(q["m_en"][q["correct_index"]], "")
                self.assertEqual(q["m_hi"][q["correct_index"]], "")
                self.assertTrue(q["numeric_widget"]["enabled"])

    def test_grade_1_to_5_fln_expansion_lle_perseus_and_sim_params(self) -> None:
        new_chapters = [
            "NCERT-G01-HIN-VARNAMALA",
            "NCERT-G03-EVS-WATER",
            "NCERT-G04-MATH-MULTIPLICATION",
            "NCERT-G05-EVS-PLANTS",
        ]
        spec_ids = {cid for cid, _, _, _ in DEFAULT_K12_CHAPTER_SPECS}
        for cid in new_chapters:
            self.assertIn(cid, spec_ids)
            self.assertIn(cid, NCERT_CHAPTER_BANK)
            mat = NCERT_CHAPTER_BANK[cid]
            self.assertGreaterEqual(len(mat.get("lle_vocab", {})), 8)
            for word, entry in mat["lle_vocab"].items():
                self.assertEqual(len(entry), 3)
                self.assertTrue(any("\u0900" <= ch <= "\u097f" for ch in entry[0]))
                self.assertTrue(any("\u0900" <= ch <= "\u097f" for ch in entry[1]))
            self.assertIn("sim_params", mat)
            self.assertIn("min", mat["sim_params"])
            self.assertIn("max", mat["sim_params"])

            self.assertIn(cid, CHAPTER_QA_BANK)
            qa_items = CHAPTER_QA_BANK[cid]
            self.assertGreaterEqual(len(qa_items), 2)
            for q in qa_items:
                self.assertEqual(len(q["hints_en"]), 4)
                self.assertEqual(len(q["hints_hi"]), 4)
                self.assertEqual(q["m_en"][q["correct_index"]], "")
                self.assertEqual(q["m_hi"][q["correct_index"]], "")
                self.assertTrue(q["numeric_widget"]["enabled"])
                self.assertIsInstance(q["numeric_widget"]["target"], (int, float))

    def test_perseus_linter_passes_all_28_chapters(self) -> None:
        saved_test_entry = CHAPTER_QA_BANK.pop("NCERT-G09-MATH-POLYNOMIALS-TEST", None)
        try:
            report = lint_all_k12_perseus_questions()
        finally:
            if saved_test_entry is not None:
                CHAPTER_QA_BANK["NCERT-G09-MATH-POLYNOMIALS-TEST"] = saved_test_entry
        self.assertTrue(report["ok"], msg=f"Linter errors: {report['errors']}")
        self.assertEqual(report["chapters_checked"], 28)
        self.assertGreaterEqual(report["questions_checked"], 56)
        self.assertEqual(report["errors"], [])

        broken = lint_all_k12_perseus_questions(
            {
                "BROKEN-CH": [
                    {
                        "id": "Q-BAD",
                        "en": "Test?",
                        "hi": "परीक्षण?",
                        "options_en": ["A", "B"],
                        "options_hi": ["A", "B"],
                        "correct_index": 0,
                        "hints_en": ["H1: one", "H2: two", "H3: three"],
                        "hints_hi": ["H1: एक", "H2: दो", "H3: तीन", "H4: चार"],
                        "m_en": ["", ""],
                        "m_hi": ["", "गलत"],
                        "numeric_widget": {"enabled": True, "target": "nan", "tolerance": -1},
                    }
                ]
            }
        )
        self.assertFalse(broken["ok"])
        self.assertEqual(broken["chapters_checked"], 1)
        self.assertEqual(broken["questions_checked"], 1)
        self.assertTrue(any("INVALID_HINTS_EN_COUNT" in e for e in broken["errors"]))
        self.assertTrue(any("EMPTY_M_EN_FOR_WRONG_OPTION" in e for e in broken["errors"]))
        self.assertTrue(any("INVALID_NUMERIC_TARGET" in e for e in broken["errors"]))
        self.assertTrue(any("INVALID_NUMERIC_TOLERANCE" in e for e in broken["errors"]))

if __name__ == "__main__":
    unittest.main()
