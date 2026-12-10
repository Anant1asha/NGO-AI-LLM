"""
Unit tests for AASHA AIOS V3 Phase G — Chunk G4:
Autonomous Cross-Grade Knowledge Graph Distillation, Adaptive Student Mastery Twins
& Offline Teacher Co-Pilot HTML5 Pack.
"""

import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from aasha.offline_synthesizer.phoneme_bundle_optimizer import OFFLINE_BUNDLE_CEILING_BYTES
from aasha.orchestrator.phase_g4_knowledge_graph_and_teacher_copilot import (
    AdaptiveStudentMasteryTwinEngine,
    CrossGradeKnowledgeGraphDistiller,
    NEXT_FOCUS_UNIT_G5,
    OfflineTeacherCoPilotPackSynthesizer,
    execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync,
)


class TestPhaseG4KnowledgeGraphAndTeacherCoPilot(unittest.TestCase):
    def setUp(self) -> None:
        self.repo_root = Path(__file__).resolve().parents[1]

    def test_g4_01_cross_grade_dag_distills_all_10_chapters_and_is_cycle_free(self) -> None:
        dag = CrossGradeKnowledgeGraphDistiller.distill_cross_grade_dag()
        self.assertEqual(dag["total_chapters_in_graph"], 10)
        self.assertEqual(dag["total_prerequisite_edges"], 6)
        self.assertTrue(dag["dag_cycle_free_verified"])
        self.assertEqual(len(dag["knowledge_graph_sha256"]), 64)

    def test_g4_02_adaptive_student_mastery_twin_traces_root_cause_prerequisite(self) -> None:
        engine = AdaptiveStudentMasteryTwinEngine()
        diag = engine.diagnose_learner_gap(
            "STUDENT-RAW-ID-001",
            "NCERT-G08-MATH-CH08-COMPARING-QUANTITIES",
            0.62,
        )
        self.assertTrue(diag.anon_learner_hash.startswith("TWIN-"))
        self.assertNotIn("STUDENT-RAW-ID-001", diag.anon_learner_hash)
        self.assertEqual(
            diag.root_cause_prerequisite_chapter_id,
            "NCERT-G06-MATH-CH07-FRACTIONS",
        )
        self.assertGreaterEqual(diag.prerequisite_transfer_weight, 0.85)

    def test_g4_03_teacher_copilot_html5_passes_node_run_qa_js_harness(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        qa_script = self.repo_root / "Aasha-AI" / "aasha-pipeline-with-master-json" / "qa" / "run_qa.js"
        proc = subprocess.run(
            ["node", str(qa_script), str(html_path)],
            cwd=str(self.repo_root),
            capture_output=True,
            text=True,
            check=False,
        )
        report = json.loads(proc.stdout.strip())
        self.assertTrue(report["passed"], f"run_qa.js failed: {report.get('failures')}")
        self.assertEqual(len(report["failures"]), 0)

    def test_g4_04_execute_chunk_g4_writes_manifest_and_advances_to_g5(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        self.assertEqual(
            summary["status"],
            "G4_CROSS_GRADE_DAG_MASTERY_TWINS_AND_TEACHER_COPILOT_VERIFIED",
        )
        self.assertEqual(
            summary["teacher_copilot_bundle"]["ten_critical_qa_rules_passed"],
            10,
        )
        self.assertTrue(summary["teacher_copilot_bundle"]["under_20mib_ceiling"])
        self.assertEqual(summary["next_focus_unit"], NEXT_FOCUS_UNIT_G5)
        self.assertTrue(summary["oracle_proof"]["passed"])
        self.assertTrue(summary["autonomous_authorization"]["authorized"])

    def test_g4_05_teacher_hitl_review_queue_covers_20_chapters_zero_external_urls_and_under_20mib(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        html_bytes = html_path.read_bytes()
        html_text = html_bytes.decode("utf-8")

        # <= 20 MiB ceiling
        self.assertGreater(len(html_bytes), 0)
        self.assertLessEqual(len(html_bytes), OFFLINE_BUNDLE_CEILING_BYTES)

        # Zero external URLs (excluding W3C SVG xmlns URI)
        cleaned = re.sub(r"http://www\.w3\.org/[0-9]{4}/[a-zA-Z0-9_-]+", "", html_text)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", cleaned), [])

        # #teacher-hitl-review-queue panel & offline/local sync controls
        self.assertIn('id="teacher-hitl-review-queue"', html_text)
        self.assertIn("Approve", html_text)
        self.assertIn("Needs Revision", html_text)
        self.assertIn("exportSignOffJson", html_text)
        self.assertIn("/api/hitl-arena/", html_text)
        self.assertIn("Perseus Ready", html_text)
        self.assertIn("Sim Ready", html_text)

        # All 20 NCERT K-12 chapters from K12_CURRICULUM_INDEX.json
        index_path = self.repo_root / "HITL_REVIEW_QUEUE" / "K12_CURRICULUM_INDEX.json"
        index_data = json.loads(index_path.read_text(encoding="utf-8"))
        chapters = index_data["chapters"]
        self.assertEqual(len(chapters), 28)
        self.assertEqual(summary["k12_hitl_review_queue"]["total_chapters"], 28)
        for ch in chapters:
            cid = ch["chapter_id"]
            self.assertIn(f'data-chapter-id="{cid}"', html_text)
            self.assertIn(f'data-grade="{ch["grade"]}"', html_text)
            self.assertIn(f'data-subject="{ch["subject"]}"', html_text)

    def test_g4_06_k12_hitl_loader_falls_back_safely_when_index_absent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            synth = OfflineTeacherCoPilotPackSynthesizer(tmp_dir)
            chapters, source_mode = synth.load_k12_hitl_chapters()
            self.assertEqual(source_mode, "fallback")
            self.assertEqual(len(chapters), 28)
            self.assertTrue(all("perseus_ready" in c and "sim_ready" in c for c in chapters))

    def test_g4_07_teacher_k12_teas_telemetry_panel_and_zero_external_urls(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        html_bytes = html_path.read_bytes()
        html_text = html_bytes.decode("utf-8")

        # <= 20 MiB ceiling
        self.assertGreater(len(html_bytes), 0)
        self.assertLessEqual(len(html_bytes), OFFLINE_BUNDLE_CEILING_BYTES)

        # Zero external URLs (excluding W3C SVG xmlns URI)
        cleaned = re.sub(r"http://www\.w3\.org/[0-9]{4}/[a-zA-Z0-9_-]+", "", html_text)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", cleaned), [])

        # #teacher-k12-teas-telemetry-panel & TEAS telemetry controls
        self.assertIn('id="teacher-k12-teas-telemetry-panel"', html_text)
        self.assertIn("aasha.k12.teas.pack.v1", html_text)
        self.assertIn("AASHA_K12_TEAS_TELEMETRY", html_text)
        self.assertIn("/api/k12-curriculum/teas-telemetry/export-pack", html_text)
        self.assertIn("Total Events", html_text)
        self.assertIn("Avg Score %", html_text)
        self.assertIn("Perseus Accuracy %", html_text)
        for band in ("G1-G5", "G6-G8", "G9-G10", "G11-G12"):
            self.assertIn(band, html_text)
        self.assertIn("28 Chapters", html_text)
        self.assertIn("exportTeasPackJson", html_text)
        self.assertIn("syncFromCentreServer", html_text)


    def test_g4_08_teacher_teas_pack_import_and_grade_band_chart(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        html_text = html_path.read_text(encoding="utf-8")

        # Zero external URLs (excluding W3C SVG xmlns URI)
        cleaned = re.sub(r"http://www\.w3\.org/[0-9]{4}/[a-zA-Z0-9_-]+", "", html_text)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", cleaned), [])

        # Required UI elements
        for elem_id in (
            "teasGradeBandChart",
            "teasDropZone",
            "teasImportPackInput",
            "teasImportPackBtn",
            "teasPushImportToServerBtn",
        ):
            self.assertIn(f'id="{elem_id}"', html_text)
        self.assertIn("/api/k12-curriculum/teas-telemetry/import-pack", html_text)

        # Extract inline script and test TeasTelemetryPanel in Node vm
        script_match = re.search(r"<script>([\s\S]*?)</script>", html_text)
        self.assertIsNotNone(script_match)
        script_code = script_match.group(1)

        node_driver = r"""
const vm = require('vm');
const fs = require('fs');
const scriptCode = fs.readFileSync(process.argv[2], 'utf8');

const storageMap = {};
const localStorage = {
  getItem: (k) => (Object.prototype.hasOwnProperty.call(storageMap, k) ? storageMap[k] : null),
  setItem: (k, v) => { storageMap[k] = String(v); },
};

const elemIds = [
  'teasTotalEvents', 'teasAvgScorePct', 'teasPerseusAccuracyPct', 'teasActiveChaptersCount',
  'teasBandG1G5', 'teasBandG6G8', 'teasBandG9G10', 'teasBandG11G12',
  'teasGradeBandChart', 'teasSnapshotPreview', 'teasSyncStatus', 'teasDropZone',
  'teasCenterIdInput', 'teasChapterFilter', 'hitlSummaryCounts', 'hitlSyncStatus'
];
const elements = {};
for (const id of elemIds) {
  elements[id] = {
    id,
    textContent: '',
    innerHTML: '',
    value: id === 'teasChapterFilter' ? 'ALL' : '',
    style: {},
    classList: { add() {}, remove() {} },
    addEventListener() {},
  };
}
const document = {
  getElementById: (id) => elements[id] || null,
  querySelector: () => null,
};

const sandbox = {
  localStorage,
  document,
  console,
  Math,
  Number,
  String,
  Array,
  Object,
  JSON,
  Promise,
  Date,
  encodeURIComponent,
};
vm.createContext(sandbox);
vm.runInContext(scriptCode, sandbox);

const panel = sandbox.TeasTelemetryPanel;
panel.init();

const badRes = panel.importTeasPackPayload({ schema_version: 'wrong.v0', events: [] });
const pack1 = {
  schema_version: 'aasha.k12.teas.pack.v1',
  events: [
    { eventId: 'ev-1', grade: 3, chapterId: 'NCERT-G03-MATH-CH01', studentId: 'S1', recordedAt: '2026-12-01T10:00:00Z', scorePct: 80, perseusCorrect: 4, perseusTotal: 5 },
    { event_id: 'ev-2', grade: 7, chapterId: 'NCERT-G07-SCI-CH01', studentId: 'S2', recordedAt: '2026-12-01T10:05:00Z', scorePct: 90, perseusCorrect: 9, perseusTotal: 10 },
    { grade: 10, chapterId: 'NCERT-G10-SCI-CH12-ELECTRICITY-OHMS-LAW', studentId: 'S3', recordedAt: '2026-12-01T10:10:00Z', scorePct: 70, perseusCorrect: 7, perseusTotal: 10 },
    { grade: 12, chapterId: 'NCERT-G12-MATH-CH01', studentId: 'S4', recordedAt: '2026-12-01T10:15:00Z', scorePct: 60, perseusCorrect: 3, perseusTotal: 5 }
  ]
};
const res1 = panel.importTeasPackPayload(pack1);

// Re-import with 2 duplicates (one by eventId, one by composite chapterId+studentId+recordedAt) and 1 new event
const pack2 = {
  schema_version: 'aasha.k12.teas.pack.v1',
  events: [
    { eventId: 'ev-1', grade: 3, chapterId: 'NCERT-G03-MATH-CH01', studentId: 'S1', recordedAt: '2026-12-01T10:00:00Z', scorePct: 80 },
    { grade: 10, chapterId: 'NCERT-G10-SCI-CH12-ELECTRICITY-OHMS-LAW', studentId: 'S3', recordedAt: '2026-12-01T10:10:00Z', scorePct: 70 },
    { eventId: 'ev-5', grade: 4, chapterId: 'NCERT-G04-MATH-CH01', studentId: 'S5', recordedAt: '2026-12-01T10:20:00Z', scorePct: 100, perseusCorrect: 5, perseusTotal: 5 }
  ]
};
const res2 = panel.importTeasPackPayload(pack2);

panel.pushImportedPackToServer();

console.log(JSON.stringify({
  badRes,
  res1,
  res2,
  storedCount: JSON.parse(storageMap['AASHA_K12_TEAS_TELEMETRY']).length,
  hasLastImportedPack: Boolean(panel.lastImportedPack),
  chartHtml: elements.teasGradeBandChart.innerHTML,
  totalEventsText: elements.teasTotalEvents.textContent,
  syncStatus: elements.teasSyncStatus.textContent
}));
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            js_file = tmp_path / "extracted.js"
            driver_file = tmp_path / "driver.js"
            js_file.write_text(script_code, encoding="utf-8")
            driver_file.write_text(node_driver, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(driver_file), str(js_file)],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            out = json.loads(proc.stdout.strip())

        self.assertEqual(out["badRes"], {"ok": False, "error": "INVALID_TEAS_PACK"})
        self.assertEqual(out["res1"], {"ok": True, "importedCount": 4, "totalCount": 4})
        self.assertEqual(out["res2"], {"ok": True, "importedCount": 1, "totalCount": 5})
        self.assertEqual(out["storedCount"], 5)
        self.assertTrue(out["hasLastImportedPack"])
        self.assertEqual(out["totalEventsText"], "5")
        self.assertIn("<svg", out["chartHtml"])
        self.assertIn("G1-G5", out["chartHtml"])
        self.assertIn("90% (2 events)", out["chartHtml"])
        self.assertIn("90% (1 events)", out["chartHtml"])
        self.assertIn("70% (1 events)", out["chartHtml"])
        self.assertIn("60% (1 events)", out["chartHtml"])
        self.assertIn("offline", out["syncStatus"].lower())

    def test_g4_09_teacher_teas_multicentre_and_remediation_drilldown(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        html_text = html_path.read_text(encoding="utf-8")

        # Zero external URLs (excluding W3C SVG xmlns URI)
        cleaned = re.sub(r"http://www\.w3\.org/[0-9]{4}/[a-zA-Z0-9_-]+", "", html_text)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", cleaned), [])

        # Required UI elements for multi-centre comparison, filters, and remediation drilldown
        for elem_id in (
            "teasBandFilter",
            "teasLowMasteryOnly",
            "teasCenterComparisonGrid",
            "teasRemediationDrilldownList",
        ):
            self.assertIn(f'id="{elem_id}"', html_text)
        for band in ("ALL", "G1-G5", "G6-G8", "G9-G10", "G11-G12"):
            self.assertIn(f'value="{band}"', html_text)
        self.assertIn("REMEDIATION_WORKSHEETS", html_text)
        self.assertIn("REM-WS-G06-FRACTIONS-01", html_text)

        # Fallback to [] when remediation_worksheets_v1.json is absent
        with tempfile.TemporaryDirectory() as tmp_dir:
            synth = OfflineTeacherCoPilotPackSynthesizer(tmp_dir)
            self.assertEqual(synth.load_remediation_worksheets(), [])

        script_match = re.search(r"<script>([\s\S]*?)</script>", html_text)
        self.assertIsNotNone(script_match)
        script_code = script_match.group(1)

        node_driver = r"""
const vm = require('vm');
const fs = require('fs');
const scriptCode = fs.readFileSync(process.argv[2], 'utf8');

const storageMap = {};
const localStorage = {
  getItem: (k) => (Object.prototype.hasOwnProperty.call(storageMap, k) ? storageMap[k] : null),
  setItem: (k, v) => { storageMap[k] = String(v); },
};

const elemIds = [
  'teasTotalEvents', 'teasAvgScorePct', 'teasPerseusAccuracyPct', 'teasActiveChaptersCount',
  'teasBandG1G5', 'teasBandG6G8', 'teasBandG9G10', 'teasBandG11G12',
  'teasGradeBandChart', 'teasSnapshotPreview', 'teasSyncStatus', 'teasDropZone',
  'teasCenterIdInput', 'teasChapterFilter', 'teasBandFilter', 'teasLowMasteryOnly',
  'teasCenterComparisonGrid', 'teasRemediationDrilldownList',
  'hitlSummaryCounts', 'hitlSyncStatus'
];
const elements = {};
for (const id of elemIds) {
  elements[id] = {
    id,
    textContent: '',
    innerHTML: '',
    value: (id === 'teasChapterFilter' || id === 'teasBandFilter') ? 'ALL' : '',
    checked: false,
    style: {},
    classList: { add() {}, remove() {} },
    addEventListener() {},
  };
}
const downloads = [];
const document = {
  getElementById: (id) => elements[id] || null,
  querySelector: () => null,
  body: { appendChild() {}, removeChild() {} },
  createElement: () => ({
    href: '',
    download: '',
    click() { downloads.push(this.download); },
  }),
};

class Blob {
  constructor(parts, opts) { this.parts = parts; this.opts = opts; }
}
const URL = {
  createObjectURL: () => 'blob:mock-local',
  revokeObjectURL: () => {},
};

const sandbox = {
  localStorage,
  document,
  Blob,
  URL,
  console,
  Math,
  Number,
  String,
  Array,
  Object,
  JSON,
  Promise,
  Date,
  encodeURIComponent,
};
vm.createContext(sandbox);
vm.runInContext(scriptCode, sandbox);

const panel = sandbox.TeasTelemetryPanel;
panel.init();

const pack = {
  schema_version: 'aasha.k12.teas.pack.v1',
  events: [
    { eventId: 'm-1', center_id: 'CENTER-UP-GN-01', grade: 6, chapterId: 'NCERT-G06-MATH-CH07-FRACTIONS', studentId: 'S1', recordedAt: '2026-12-02T10:00:00Z', scorePct: 55, perseusCorrect: 2, perseusTotal: 5 },
    { eventId: 'm-2', center_id: 'CENTER-UP-GN-01', grade: 10, chapterId: 'NCERT-G10-SCI-CH12-ELECTRICITY-OHMS-LAW', studentId: 'S2', recordedAt: '2026-12-02T10:05:00Z', scorePct: 85, perseusCorrect: 8, perseusTotal: 10 },
    { eventId: 'm-3', center_id: 'CENTER-UP-LKO-02', grade: 6, chapterId: 'NCERT-G06-MATH-CH07-FRACTIONS', studentId: 'S3', recordedAt: '2026-12-02T10:10:00Z', scorePct: 65, perseusCorrect: 3, perseusTotal: 5 },
    { eventId: 'm-4', center_id: 'CENTER-UP-LKO-02', grade: 2, chapterId: 'NCERT-G02-MATH-PATTERNS', studentId: 'S4', recordedAt: '2026-12-02T10:15:00Z', scorePct: 50, perseusCorrect: 1, perseusTotal: 4 }
  ]
};
panel.importTeasPackPayload(pack);

const centers = panel.computeCenterComparison(panel.getFilteredEvents());
const lowChapters = panel.computeLowMasteryChapters(panel.getFilteredEvents(), 70);

// Test Grade-Band Filter
elements.teasBandFilter.value = 'G1-G5';
const bandFiltered = panel.getFilteredEvents();
elements.teasBandFilter.value = 'ALL';

// Test Low-Mastery Toggle
elements.teasLowMasteryOnly.checked = true;
const lowFiltered = panel.getFilteredEvents();
elements.teasLowMasteryOnly.checked = false;

const exported = panel.exportRemediationForChapter('NCERT-G06-MATH-CH07-FRACTIONS');

console.log(JSON.stringify({
  worksheetsCount: sandbox.REMEDIATION_WORKSHEETS.length,
  centers,
  lowChapters,
  centerGridHtml: elements.teasCenterComparisonGrid.innerHTML,
  drilldownHtml: elements.teasRemediationDrilldownList.innerHTML,
  bandFilteredCount: bandFiltered.length,
  lowFilteredCount: lowFiltered.length,
  exported,
  downloads
}));
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            js_file = tmp_path / "extracted.js"
            driver_file = tmp_path / "driver.js"
            js_file.write_text(script_code, encoding="utf-8")
            driver_file.write_text(node_driver, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(driver_file), str(js_file)],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            out = json.loads(proc.stdout.strip())

        self.assertEqual(out["worksheetsCount"], 12)
        self.assertEqual(len(out["centers"]), 2)
        self.assertEqual(out["centers"][0]["center_id"], "CENTER-UP-GN-01")
        self.assertEqual(out["centers"][0]["totalEvents"], 2)
        self.assertEqual(out["centers"][0]["avgScorePct"], 70)
        self.assertEqual(out["centers"][0]["lowMasteryChapters"], ["NCERT-G06-MATH-CH07-FRACTIONS"])
        self.assertEqual(out["centers"][1]["center_id"], "CENTER-UP-LKO-02")
        self.assertEqual(out["centers"][1]["lowMasteryCount"], 2)

        self.assertEqual(len(out["lowChapters"]), 2)
        self.assertEqual(out["lowChapters"][0]["chapter_id"], "NCERT-G02-MATH-PATTERNS")
        self.assertFalse(out["lowChapters"][0]["has_worksheet"])
        self.assertEqual(out["lowChapters"][1]["chapter_id"], "NCERT-G06-MATH-CH07-FRACTIONS")
        self.assertTrue(out["lowChapters"][1]["has_worksheet"])
        self.assertEqual(out["lowChapters"][1]["worksheet"]["worksheet_id"], "REM-WS-G06-FRACTIONS-01")

        self.assertIn("CENTER-UP-GN-01", out["centerGridHtml"])
        self.assertIn("CENTER-UP-LKO-02", out["centerGridHtml"])
        self.assertIn("REM-WS-G06-FRACTIONS-01", out["drilldownHtml"])
        self.assertIn("Fallback Guidance", out["drilldownHtml"])

        self.assertEqual(out["bandFilteredCount"], 1)
        self.assertEqual(out["lowFilteredCount"], 3)

        self.assertEqual(out["exported"]["schema_version"], "aasha.k12.remediation.pack.v1")
        self.assertEqual(out["exported"]["chapter_id"], "NCERT-G06-MATH-CH07-FRACTIONS")
        self.assertEqual(out["exported"]["matched_worksheet"]["worksheet_id"], "REM-WS-G06-FRACTIONS-01")
        self.assertEqual(out["downloads"], ["aasha_remediation_NCERT-G06-MATH-CH07-FRACTIONS.json"])

    def test_g4_10_teacher_custom_book_mastery_panel(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        html_text = html_path.read_text(encoding="utf-8")

        # Zero external URLs (excluding W3C SVG xmlns URI)
        cleaned = re.sub(r"http://www\.w3\.org/[0-9]{4}/[a-zA-Z0-9_-]+", "", html_text)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", cleaned), [])

        # Required Custom School Book Mastery subsection elements
        for elem_id in (
            "teasCustomBookMasteryPanel",
            "teasCustomBookEntriesCount",
            "teasCustomBookAvgScorePct",
            "teasCustomBookWmTaps",
            "teasCustomBookCoins",
            "teasSyncCustomBookBtn",
            "teasExportCustomBookPackBtn",
        ):
            self.assertIn(f'id="{elem_id}"', html_text)
        self.assertIn("Sync Custom Book Mastery", html_text)
        self.assertIn("Export Custom Book Pack (v1)", html_text)
        self.assertIn("AASHA_CUSTOM_PDF_OUTBOX", html_text)
        self.assertIn("/api/student/custom-pdf-mastery/export-pack", html_text)
        self.assertIn("aasha.custom_pdf_mastery.pack.v1", html_text)

        script_match = re.search(r"<script>([\s\S]*?)</script>", html_text)
        self.assertIsNotNone(script_match)
        script_code = script_match.group(1)

        node_driver = r"""
const vm = require('vm');
const fs = require('fs');
const scriptCode = fs.readFileSync(process.argv[2], 'utf8');

const storageMap = {
  AASHA_CUSTOM_PDF_OUTBOX: JSON.stringify([
    {
      studentId: 'STU-01',
      jobId: 'PDFJOB-101',
      chapterId: 'NCERT_G04_WATER_CH01',
      scorePct: 80,
      wmTapHits: 4,
      recordedAt: '2026-12-08T10:00:00Z'
    },
    {
      studentId: 'STU-02',
      jobId: 'PDFJOB-102',
      chapterId: 'NCERT_G05_MATH_CH01',
      scorePct: 60,
      wmTapHits: 6,
      coinsAwarded: 5,
      recordedAt: '2026-12-08T10:05:00Z'
    }
  ])
};
const localStorage = {
  getItem: (k) => (Object.prototype.hasOwnProperty.call(storageMap, k) ? storageMap[k] : null),
  setItem: (k, v) => { storageMap[k] = String(v); },
};

const elemIds = [
  'teasTotalEvents', 'teasAvgScorePct', 'teasPerseusAccuracyPct', 'teasActiveChaptersCount',
  'teasBandG1G5', 'teasBandG6G8', 'teasBandG9G10', 'teasBandG11G12',
  'teasGradeBandChart', 'teasSnapshotPreview', 'teasSyncStatus', 'teasDropZone',
  'teasCenterIdInput', 'teasChapterFilter', 'teasBandFilter', 'teasLowMasteryOnly',
  'teasCenterComparisonGrid', 'teasRemediationDrilldownList',
  'teasCustomBookMasteryPanel', 'teasCustomBookEntriesCount', 'teasCustomBookAvgScorePct',
  'teasCustomBookWmTaps', 'teasCustomBookCoins', 'teasCustomBookEntriesList', 'teasCustomBookSyncStatus',
  'hitlSummaryCounts', 'hitlSyncStatus'
];
const elements = {};
for (const id of elemIds) {
  elements[id] = {
    id,
    textContent: '',
    innerHTML: '',
    value: (id === 'teasChapterFilter' || id === 'teasBandFilter') ? 'ALL' : '',
    checked: false,
    style: {},
    classList: { add() {}, remove() {} },
    addEventListener() {},
  };
}
const downloads = [];
const document = {
  getElementById: (id) => elements[id] || null,
  querySelector: () => null,
  body: { appendChild() {}, removeChild() {} },
  createElement: () => ({
    href: '',
    download: '',
    click() { downloads.push(this.download); },
  }),
};

class Blob {
  constructor(parts, opts) { this.parts = parts; this.opts = opts; }
}
const URL = {
  createObjectURL: () => 'blob:mock-local',
  revokeObjectURL: () => {},
};

const fetchCalls = [];
const fetch = (url, opts) => {
  fetchCalls.push({ url, opts });
  return Promise.resolve({
    ok: true,
    status: 200,
    json: () => Promise.resolve({
      schema_version: 'aasha.custom_pdf_mastery.pack.v1',
      entries: [
        { studentId: 'STU-01', jobId: 'PDFJOB-101', chapterId: 'NCERT_G04_WATER_CH01', scorePct: 90, wmTapHits: 7, coinsAwarded: 15 },
        { studentId: 'STU-02', jobId: 'PDFJOB-101', chapterId: 'NCERT_G04_WATER_CH02', scorePct: 100, wmTapHits: 3, coinsAwarded: 15 },
        { studentId: 'STU-03', jobId: 'PDFJOB-102', chapterId: 'NCERT_G05_MATH_CH01', scorePct: 80, wmTapHits: 5, coinsAwarded: 15 }
      ]
    })
  });
};

const sandbox = {
  localStorage,
  document,
  Blob,
  URL,
  fetch,
  console,
  Math,
  Number,
  String,
  Array,
  Object,
  JSON,
  Promise,
  Date,
  encodeURIComponent,
};
vm.createContext(sandbox);
vm.runInContext(scriptCode, sandbox);

const panel = sandbox.TeasTelemetryPanel;
panel.init();

const initialMetrics = panel.computeCustomBookMetrics(panel.customBookEntries);
const initialKpis = {
  entries: elements.teasCustomBookEntriesCount.textContent,
  avgScore: elements.teasCustomBookAvgScorePct.textContent,
  wmTaps: elements.teasCustomBookWmTaps.textContent,
  coins: elements.teasCustomBookCoins.textContent,
};
const exported = panel.exportCustomBookMasteryPackJson();

panel.syncCustomBookMasteryFromServer().then((syncRes) => {
  console.log(JSON.stringify({
    initialMetrics,
    initialKpis,
    exported,
    downloads,
    fetchCalls,
    syncRes,
    syncedKpis: {
      entries: elements.teasCustomBookEntriesCount.textContent,
      avgScore: elements.teasCustomBookAvgScorePct.textContent,
      wmTaps: elements.teasCustomBookWmTaps.textContent,
      coins: elements.teasCustomBookCoins.textContent,
    },
    syncedStorageCount: JSON.parse(storageMap['AASHA_CUSTOM_PDF_OUTBOX']).length,
    syncStatus: elements.teasCustomBookSyncStatus.textContent
  }));
});
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            js_file = tmp_path / "extracted.js"
            driver_file = tmp_path / "driver.js"
            js_file.write_text(script_code, encoding="utf-8")
            driver_file.write_text(node_driver, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(driver_file), str(js_file)],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            out = json.loads(proc.stdout.strip())

        self.assertEqual(out["initialMetrics"], {
            "entriesCount": 2,
            "avgScorePct": 70,
            "totalWmTaps": 10,
            "totalCoins": 20,
            "uniqueBooksCount": 2,
        })
        self.assertEqual(out["initialKpis"], {
            "entries": "2",
            "avgScore": "70%",
            "wmTaps": "10",
            "coins": "20",
        })
        self.assertEqual(out["exported"]["schema_version"], "aasha.custom_pdf_mastery.pack.v1")
        self.assertEqual(out["exported"]["entries_count"], 2)
        self.assertEqual(out["exported"]["avg_score_pct"], 70)
        self.assertEqual(out["exported"]["total_wm_taps"], 10)
        self.assertEqual(out["exported"]["total_coins"], 20)
        self.assertEqual(out["downloads"], ["aasha_custom_pdf_mastery_pack_v1.json"])

        self.assertEqual(len(out["fetchCalls"]), 1)
        self.assertIn("/api/student/custom-pdf-mastery/export-pack", out["fetchCalls"][0]["url"])
        self.assertEqual(out["syncRes"], {"ok": True, "count": 3})
        self.assertEqual(out["syncedKpis"], {
            "entries": "3",
            "avgScore": "90%",
            "wmTaps": "15",
            "coins": "45",
        })
        self.assertEqual(out["syncedStorageCount"], 3)
        self.assertIn("Synced 3", out["syncStatus"])

    def test_g4_11_teacher_custom_book_cohort_pack(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        html_text = html_path.read_text(encoding="utf-8")

        # Zero external URLs (excluding W3C SVG xmlns URI)
        cleaned = re.sub(r"http://www\.w3\.org/[0-9]{4}/[a-zA-Z0-9_-]+", "", html_text)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", cleaned), [])

        # Required cohort pack KPI pills and sync button
        for elem_id in (
            "teasCustomBookJobsCount",
            "teasCustomBookBenchmarksCount",
            "teasSyncCustomBookCohortBtn",
        ):
            self.assertIn(f'id="{elem_id}"', html_text)
        self.assertIn("Compiled Books", html_text)
        self.assertIn("Batch Benchmarks", html_text)
        self.assertIn("Sync Cohort Pack", html_text)
        self.assertIn("TeasTelemetryPanel.syncCustomBookCohortFromServer()", html_text)
        self.assertIn("/api/sync/export-custom-pdf-cohort-pack", html_text)

        script_match = re.search(r"<script>([\s\S]*?)</script>", html_text)
        self.assertIsNotNone(script_match)
        script_code = script_match.group(1)

        node_driver = r"""
const vm = require('vm');
const fs = require('fs');
const scriptCode = fs.readFileSync(process.argv[2], 'utf8');

const storageMap = {};
const localStorage = {
  getItem: (k) => (Object.prototype.hasOwnProperty.call(storageMap, k) ? storageMap[k] : null),
  setItem: (k, v) => { storageMap[k] = String(v); },
};

const elemIds = [
  'teasTotalEvents', 'teasAvgScorePct', 'teasPerseusAccuracyPct', 'teasActiveChaptersCount',
  'teasBandG1G5', 'teasBandG6G8', 'teasBandG9G10', 'teasBandG11G12',
  'teasGradeBandChart', 'teasSnapshotPreview', 'teasSyncStatus', 'teasDropZone',
  'teasCenterIdInput', 'teasChapterFilter', 'teasBandFilter', 'teasLowMasteryOnly',
  'teasCenterComparisonGrid', 'teasRemediationDrilldownList',
  'teasCustomBookMasteryPanel', 'teasCustomBookEntriesCount', 'teasCustomBookAvgScorePct',
  'teasCustomBookWmTaps', 'teasCustomBookCoins', 'teasCustomBookJobsCount',
  'teasCustomBookBenchmarksCount', 'teasCustomBookEntriesList', 'teasCustomBookSyncStatus',
  'hitlSummaryCounts', 'hitlSyncStatus'
];
const elements = {};
for (const id of elemIds) {
  elements[id] = {
    id,
    textContent: '',
    innerHTML: '',
    value: (id === 'teasChapterFilter' || id === 'teasBandFilter') ? 'ALL' : '',
    checked: false,
    style: {},
    classList: { add() {}, remove() {} },
    addEventListener() {},
  };
}
const document = {
  getElementById: (id) => elements[id] || null,
  querySelector: () => null,
  body: { appendChild() {}, removeChild() {} },
  createElement: () => ({ href: '', download: '', click() {} }),
};

const fetchCalls = [];
const fetch = (url, opts) => {
  fetchCalls.push({ url, opts });
  return Promise.resolve({
    ok: true,
    status: 200,
    json: () => Promise.resolve({
      status: 'ok',
      schemaVersion: 'aasha.custom.pdf.cohort.pack.v1',
      compiledJobs: [
        { jobId: 'PDFJOB-201', pdfName: 'ncert_g06_science.pdf', status: 'DONE' },
        { jobId: 'PDFJOB-202', pdfName: 'ncert_g07_math.pdf', status: 'DONE' },
        { jobId: 'PDFJOB-203', pdfName: 'ncert_g08_history.pdf', status: 'DONE' }
      ],
      batchBenchmarks: [
        { centerId: 'CENTER-UP-GN-01', totalPdfs: 3, passedPdfs: 3, zeroExternalUrls: 1 },
        { centerId: 'CENTER-UP-GN-02', totalPdfs: 2, passedPdfs: 2, zeroExternalUrls: 1 }
      ],
      customPdfMastery: [
        { studentId: 'STU-10', jobId: 'PDFJOB-201', chapterId: 'G06_SCI_CH01', scorePct: 90, wmTapHits: 6, coinsAwarded: 15 },
        { studentId: 'STU-11', jobId: 'PDFJOB-202', chapterId: 'G07_MATH_CH01', scorePct: 70, wmTapHits: 4, coinsAwarded: 15 }
      ]
    })
  });
};

const sandbox = {
  localStorage,
  document,
  fetch,
  console,
  Math,
  Number,
  String,
  Array,
  Object,
  JSON,
  Promise,
  Date,
  encodeURIComponent,
};
vm.createContext(sandbox);
vm.runInContext(scriptCode, sandbox);

const panel = sandbox.TeasTelemetryPanel;
panel.init();

const directPackRes = panel.loadCustomBookCohortPack({
  entries: [
    { studentId: 'STU-01', jobId: 'PDFJOB-101', chapterId: 'CH_01', scorePct: 100, wmTapHits: 2, coinsAwarded: 15 }
  ],
  compiledJobs: [{ jobId: 'PDFJOB-101' }],
  batchBenchmarks: [{ centerId: 'CENTER-UP-GN-01' }]
});
const directSnapshot = {
  directPackRes,
  jobsCount: elements.teasCustomBookJobsCount.textContent,
  benchmarksCount: elements.teasCustomBookBenchmarksCount.textContent,
  entriesCount: elements.teasCustomBookEntriesCount.textContent,
};

panel.syncCustomBookCohortFromServer().then((syncRes) => {
  console.log(JSON.stringify({
    directSnapshot,
    fetchCalls,
    syncRes,
    syncedKpis: {
      jobsCount: elements.teasCustomBookJobsCount.textContent,
      benchmarksCount: elements.teasCustomBookBenchmarksCount.textContent,
      entriesCount: elements.teasCustomBookEntriesCount.textContent,
      avgScore: elements.teasCustomBookAvgScorePct.textContent,
      wmTaps: elements.teasCustomBookWmTaps.textContent,
      coins: elements.teasCustomBookCoins.textContent,
    },
    syncedStorageCount: JSON.parse(storageMap['AASHA_CUSTOM_PDF_OUTBOX']).length,
    syncStatus: elements.teasCustomBookSyncStatus.textContent
  }));
});
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            js_file = tmp_path / "extracted.js"
            driver_file = tmp_path / "driver.js"
            js_file.write_text(script_code, encoding="utf-8")
            driver_file.write_text(node_driver, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(driver_file), str(js_file)],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            out = json.loads(proc.stdout.strip())

        self.assertEqual(out["directSnapshot"], {
            "directPackRes": {
                "ok": True,
                "entriesCount": 1,
                "compiledJobsCount": 1,
                "batchBenchmarksCount": 1,
            },
            "jobsCount": "1",
            "benchmarksCount": "1",
            "entriesCount": "1",
        })
        self.assertEqual(len(out["fetchCalls"]), 1)
        self.assertEqual(out["fetchCalls"][0]["url"], "/api/sync/export-custom-pdf-cohort-pack")
        self.assertEqual(out["syncRes"], {
            "ok": True,
            "entriesCount": 2,
            "compiledJobsCount": 3,
            "batchBenchmarksCount": 2,
        })
        self.assertEqual(out["syncedKpis"], {
            "jobsCount": "3",
            "benchmarksCount": "2",
            "entriesCount": "2",
            "avgScore": "80%",
            "wmTaps": "10",
            "coins": "30",
        })
        self.assertEqual(out["syncedStorageCount"], 2)
        self.assertIn("3 compiled book(s)", out["syncStatus"])
        self.assertIn("2 batch benchmark(s)", out["syncStatus"])

    def test_g4_12_teacher_custom_book_lan_share(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        html_text = html_path.read_text(encoding="utf-8")

        # Zero external URLs (excluding W3C SVG xmlns URI)
        cleaned = re.sub(r"http://www\.w3\.org/[0-9]{4}/[a-zA-Z0-9_-]+", "", html_text)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", cleaned), [])

        # Required LAN pack share elements and endpoints
        for elem_id in (
            "teasShareLanPackBtn",
            "teasLanSharePreview",
            "teasLanShareImg",
            "teasLanShareUrl",
        ):
            self.assertIn(f'id="{elem_id}"', html_text)
        self.assertIn("Share QR / LAN", html_text)
        self.assertIn("TeasTelemetryPanel.createLanPackShareOnServer()", html_text)
        self.assertIn("/api/studio/lan-pack-share", html_text)

        script_match = re.search(r"<script>([\s\S]*?)</script>", html_text)
        self.assertIsNotNone(script_match)
        script_code = script_match.group(1)

        node_driver = r"""
const vm = require('vm');
const fs = require('fs');
const scriptCode = fs.readFileSync(process.argv[2], 'utf8');

const storageMap = {};
const localStorage = {
  getItem: (k) => (Object.prototype.hasOwnProperty.call(storageMap, k) ? storageMap[k] : null),
  setItem: (k, v) => { storageMap[k] = String(v); },
};

const elemIds = [
  'teasTotalEvents', 'teasAvgScorePct', 'teasPerseusAccuracyPct', 'teasActiveChaptersCount',
  'teasBandG1G5', 'teasBandG6G8', 'teasBandG9G10', 'teasBandG11G12',
  'teasGradeBandChart', 'teasSnapshotPreview', 'teasSyncStatus', 'teasDropZone',
  'teasCenterIdInput', 'teasChapterFilter', 'teasBandFilter', 'teasLowMasteryOnly',
  'teasCenterComparisonGrid', 'teasRemediationDrilldownList',
  'teasCustomBookMasteryPanel', 'teasCustomBookEntriesCount', 'teasCustomBookAvgScorePct',
  'teasCustomBookWmTaps', 'teasCustomBookCoins', 'teasCustomBookJobsCount',
  'teasCustomBookBenchmarksCount', 'teasCustomBookEntriesList', 'teasCustomBookSyncStatus',
  'teasLanSharePreview', 'teasLanShareImg', 'teasLanShareUrl',
  'hitlSummaryCounts', 'hitlSyncStatus'
];
const elements = {};
for (const id of elemIds) {
  elements[id] = {
    id,
    textContent: '',
    innerHTML: '',
    src: '',
    value: (id === 'teasChapterFilter' || id === 'teasBandFilter') ? 'ALL' : '',
    checked: false,
    style: id === 'teasLanSharePreview' ? { display: 'none' } : {},
    classList: { add() {}, remove() {} },
    addEventListener() {},
  };
}
const document = {
  getElementById: (id) => elements[id] || null,
  querySelector: () => null,
  body: { appendChild() {}, removeChild() {} },
  createElement: () => ({ href: '', download: '', click() {} }),
};

const fetchCalls = [];
const fetch = (url, opts) => {
  fetchCalls.push({ url, opts });
  if (url === '/api/sync/export-custom-pdf-cohort-pack') {
    return Promise.resolve({
      ok: true,
      status: 200,
      json: () => Promise.resolve({
        pack_sha256: 'abc123sha256',
        compiledJobs: [{ jobId: 'PDFJOB-301' }, { jobId: 'PDFJOB-302' }]
      })
    });
  }
  if (url === '/api/studio/lan-pack-share') {
    return Promise.resolve({
      ok: true,
      status: 200,
      json: () => Promise.resolve({
        qrSvgDataUri: 'data:image/svg+xml;utf8,%3Csvg%3E%3C/svg%3E',
        lanUrl: 'http://192.168.1.50:8787/lan-pack/abc123sha256'
      })
    });
  }
  return Promise.resolve({ ok: false, status: 404, json: () => Promise.resolve({}) });
};

const sandbox = {
  localStorage,
  document,
  fetch,
  console,
  Math,
  Number,
  String,
  Array,
  Object,
  JSON,
  Promise,
  Date,
  encodeURIComponent,
};
vm.createContext(sandbox);
vm.runInContext(scriptCode, sandbox);

const panel = sandbox.TeasTelemetryPanel;
panel.init();

panel.createLanPackShareOnServer('192.168.1.50').then((res) => {
  console.log(JSON.stringify({
    res,
    fetchCalls,
    previewDisplay: elements.teasLanSharePreview.style.display,
    imgSrc: elements.teasLanShareImg.src,
    lanUrlText: elements.teasLanShareUrl.textContent,
    syncStatus: elements.teasCustomBookSyncStatus.textContent
  }));
});
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            js_file = tmp_path / "extracted.js"
            driver_file = tmp_path / "driver.js"
            js_file.write_text(script_code, encoding="utf-8")
            driver_file.write_text(node_driver, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(driver_file), str(js_file)],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            out = json.loads(proc.stdout.strip())

        self.assertTrue(out["res"]["ok"])
        self.assertEqual(len(out["fetchCalls"]), 2)
        self.assertEqual(out["fetchCalls"][0]["url"], "/api/sync/export-custom-pdf-cohort-pack")
        self.assertEqual(out["fetchCalls"][1]["url"], "/api/studio/lan-pack-share")
        self.assertEqual(out["fetchCalls"][1]["opts"]["method"], "POST")
        post_body = json.loads(out["fetchCalls"][1]["opts"]["body"])
        self.assertEqual(post_body, {
            "centerId": "CENTER-UP-GN-01",
            "packSha256": "abc123sha256",
            "moduleCount": 2,
            "lanHost": "192.168.1.50",
        })
        self.assertEqual(out["previewDisplay"], "block")
        self.assertEqual(out["imgSrc"], "data:image/svg+xml;utf8,%3Csvg%3E%3C/svg%3E")
        self.assertEqual(out["lanUrlText"], "http://192.168.1.50:8787/lan-pack/abc123sha256")
        self.assertIn("http://192.168.1.50:8787/lan-pack/abc123sha256", out["syncStatus"])

    def test_g4_13_teacher_batch_benchmarks(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        html_text = html_path.read_text(encoding="utf-8")

        # Zero external URLs (excluding W3C SVG xmlns URI)
        cleaned = re.sub(r"http://www\.w3\.org/[0-9]{4}/[a-zA-Z0-9_-]+", "", html_text)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", cleaned), [])

        # Required batch benchmark elements and endpoint
        self.assertIn('id="teasFetchBatchBenchmarksBtn"', html_text)
        self.assertIn('id="teasBatchBenchmarksList"', html_text)
        self.assertIn("TeasTelemetryPanel.fetchBatchBenchmarksFromServer()", html_text)
        self.assertIn("/api/studio/batch-benchmarks", html_text)

        script_match = re.search(r"<script>([\s\S]*?)</script>", html_text)
        self.assertIsNotNone(script_match)
        script_code = script_match.group(1)

        node_driver = r"""
const vm = require('vm');
const fs = require('fs');
const scriptCode = fs.readFileSync(process.argv[2], 'utf8');

const storageMap = {};
const localStorage = {
  getItem: (k) => (Object.prototype.hasOwnProperty.call(storageMap, k) ? storageMap[k] : null),
  setItem: (k, v) => { storageMap[k] = String(v); },
};

const elemIds = [
  'teasTotalEvents', 'teasAvgScorePct', 'teasPerseusAccuracyPct', 'teasActiveChaptersCount',
  'teasBandG1G5', 'teasBandG6G8', 'teasBandG9G10', 'teasBandG11G12',
  'teasGradeBandChart', 'teasSnapshotPreview', 'teasSyncStatus', 'teasDropZone',
  'teasCenterIdInput', 'teasChapterFilter', 'teasBandFilter', 'teasLowMasteryOnly',
  'teasCenterComparisonGrid', 'teasRemediationDrilldownList',
  'teasCustomBookMasteryPanel', 'teasCustomBookEntriesCount', 'teasCustomBookAvgScorePct',
  'teasCustomBookWmTaps', 'teasCustomBookCoins', 'teasCustomBookJobsCount',
  'teasCustomBookBenchmarksCount', 'teasCustomBookEntriesList', 'teasCustomBookSyncStatus',
  'teasBatchBenchmarksList', 'teasLanSharePreview', 'teasLanShareImg', 'teasLanShareUrl',
  'hitlSummaryCounts', 'hitlSyncStatus'
];
const elements = {};
for (const id of elemIds) {
  elements[id] = {
    id,
    textContent: '',
    innerHTML: '',
    src: '',
    value: (id === 'teasChapterFilter' || id === 'teasBandFilter') ? 'ALL' : '',
    checked: false,
    style: id === 'teasLanSharePreview' ? { display: 'none' } : {},
    classList: { add() {}, remove() {} },
    addEventListener() {},
  };
}
const document = {
  getElementById: (id) => elements[id] || null,
  querySelector: () => null,
  body: { appendChild() {}, removeChild() {} },
  createElement: () => ({ href: '', download: '', click() {} }),
};

const fetchCalls = [];
let shouldFailFetch = false;
const fetch = (url, opts) => {
  fetchCalls.push({ url, opts });
  if (shouldFailFetch) {
    return Promise.reject(new Error('Network offline'));
  }
  if (url === '/api/studio/batch-benchmarks') {
    return Promise.resolve({
      ok: true,
      status: 200,
      json: () => Promise.resolve({
        status: 'ok',
        count: 1,
        benchmarks: [{
          centerId: 'CENTER-UP-GN-01',
          totalPdfs: 4,
          passedPdfs: 4,
          maxChildHtmlBytes: 185000,
          avgCompileMs: 420,
          within20MiBChildCap: true,
          zeroExternalUrls: true
        }]
      })
    });
  }
  return Promise.resolve({ ok: false, status: 404, json: () => Promise.resolve({}) });
};

const sandbox = {
  localStorage,
  document,
  fetch,
  console,
  Math,
  Number,
  String,
  Array,
  Object,
  JSON,
  Promise,
  Date,
  encodeURIComponent,
};
vm.createContext(sandbox);
vm.runInContext(scriptCode, sandbox);

const panel = sandbox.TeasTelemetryPanel;
panel.init();

panel.fetchBatchBenchmarksFromServer().then(async (res) => {
  const onlineState = {
    res,
    fetchCallsCount: fetchCalls.length,
    fetchUrl: fetchCalls[0] && fetchCalls[0].url,
    fetchMethod: fetchCalls[0] && fetchCalls[0].opts && fetchCalls[0].opts.method,
    benchmarksCount: elements.teasCustomBookBenchmarksCount.textContent,
    benchmarksHtml: elements.teasBatchBenchmarksList.innerHTML,
    syncStatus: elements.teasCustomBookSyncStatus.textContent,
  };
  shouldFailFetch = true;
  const offlineRes = await panel.fetchBatchBenchmarksFromServer();
  const offlineStatus = elements.teasCustomBookSyncStatus.textContent;
  console.log(JSON.stringify({
    onlineState,
    offlineRes,
    offlineStatus,
  }));
});
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            js_file = tmp_path / "extracted.js"
            driver_file = tmp_path / "driver.js"
            js_file.write_text(script_code, encoding="utf-8")
            driver_file.write_text(node_driver, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(driver_file), str(js_file)],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            out = json.loads(proc.stdout.strip())

        online = out["onlineState"]
        self.assertTrue(online["res"]["ok"])
        self.assertEqual(online["res"]["count"], 1)
        self.assertEqual(online["fetchCallsCount"], 1)
        self.assertEqual(online["fetchUrl"], "/api/studio/batch-benchmarks")
        self.assertEqual(online["fetchMethod"], "GET")
        self.assertEqual(online["benchmarksCount"], "1")
        self.assertIn("CENTER-UP-GN-01", online["benchmarksHtml"])
        self.assertIn("4/4", online["benchmarksHtml"])
        self.assertIn("185000", online["benchmarksHtml"])
        self.assertIn("420", online["benchmarksHtml"])
        self.assertIn("within20MiBChildCap: true", online["benchmarksHtml"])
        self.assertIn("zeroExternalUrls: <strong>true</strong>", online["benchmarksHtml"])
        self.assertIn("1 batch PDF benchmark(s)", online["syncStatus"])
        self.assertFalse(out["offlineRes"]["ok"])
        self.assertTrue(out["offlineRes"]["offline"])
        self.assertIn("unreachable", out["offlineStatus"])

    def test_g4_14_teacher_batch_benchmark_export(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        html_text = html_path.read_text(encoding="utf-8")

        # Zero external URLs (excluding W3C SVG xmlns URI)
        cleaned = re.sub(r"http://www\.w3\.org/[0-9]{4}/[a-zA-Z0-9_-]+", "", html_text)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", cleaned), [])

        # Required export button and handler
        self.assertIn('id="teasExportBatchBenchmarksBtn"', html_text)
        self.assertIn("TeasTelemetryPanel.exportBatchBenchmarksJson()", html_text)

        script_match = re.search(r"<script>([\s\S]*?)</script>", html_text)
        self.assertIsNotNone(script_match)
        script_code = script_match.group(1)

        node_driver = r"""
const vm = require('vm');
const fs = require('fs');
const scriptCode = fs.readFileSync(process.argv[2], 'utf8');

const storageMap = {};
const localStorage = {
  getItem: (k) => (Object.prototype.hasOwnProperty.call(storageMap, k) ? storageMap[k] : null),
  setItem: (k, v) => { storageMap[k] = String(v); },
};

const elemIds = [
  'teasTotalEvents', 'teasAvgScorePct', 'teasPerseusAccuracyPct', 'teasActiveChaptersCount',
  'teasBandG1G5', 'teasBandG6G8', 'teasBandG9G10', 'teasBandG11G12',
  'teasGradeBandChart', 'teasSnapshotPreview', 'teasSyncStatus', 'teasDropZone',
  'teasCenterIdInput', 'teasChapterFilter', 'teasBandFilter', 'teasLowMasteryOnly',
  'teasCenterComparisonGrid', 'teasRemediationDrilldownList',
  'teasCustomBookMasteryPanel', 'teasCustomBookEntriesCount', 'teasCustomBookAvgScorePct',
  'teasCustomBookWmTaps', 'teasCustomBookCoins', 'teasCustomBookJobsCount',
  'teasCustomBookBenchmarksCount', 'teasCustomBookEntriesList', 'teasCustomBookSyncStatus',
  'teasBatchBenchmarksList', 'teasLanSharePreview', 'teasLanShareImg', 'teasLanShareUrl',
  'hitlSummaryCounts', 'hitlSyncStatus'
];
const elements = {};
for (const id of elemIds) {
  elements[id] = {
    id,
    textContent: '',
    innerHTML: '',
    src: '',
    value: (id === 'teasChapterFilter' || id === 'teasBandFilter') ? 'ALL' : '',
    checked: false,
    style: id === 'teasLanSharePreview' ? { display: 'none' } : {},
    classList: { add() {}, remove() {} },
    addEventListener() {},
  };
}
const downloads = [];
const document = {
  getElementById: (id) => elements[id] || null,
  querySelector: () => null,
  body: { appendChild() {}, removeChild() {} },
  createElement: () => ({
    href: '',
    download: '',
    click() { downloads.push(this.download); },
  }),
};

class Blob {
  constructor(parts, opts) { this.parts = parts; this.opts = opts; }
}
const URL = {
  createObjectURL: () => 'blob:mock-local',
  revokeObjectURL: () => {},
};

const sandbox = {
  localStorage,
  document,
  Blob,
  URL,
  console,
  Math,
  Number,
  String,
  Array,
  Object,
  JSON,
  Promise,
  Date,
  encodeURIComponent,
};
vm.createContext(sandbox);
vm.runInContext(scriptCode, sandbox);

const panel = sandbox.TeasTelemetryPanel;
panel.init();

panel.loadBatchBenchmarks([
  {
    centerId: 'CENTER-UP-GN-01',
    totalPdfs: 4,
    passedPdfs: 4,
    maxChildHtmlBytes: 185000,
    avgCompileMs: 420,
    within20MiBChildCap: true,
    zeroExternalUrls: true
  },
  {
    center_id: 'CENTER-UP-LKO-02',
    total_pdfs: 2,
    passed_pdfs: 2,
    max_child_html_bytes: 210000,
    avg_compile_ms: 510,
    within_20mib_child_cap: true,
    zero_external_urls: true
  }
]);
const exportedAllTrue = panel.exportBatchBenchmarksJson();
const syncStatusAfterExport = elements.teasCustomBookSyncStatus.textContent;

panel.loadBatchBenchmarks([
  {
    centerId: 'CENTER-UP-GN-01',
    within20MiBChildCap: false,
    zeroExternalUrls: false
  }
]);
const exportedWithFail = panel.exportBatchBenchmarksJson();

console.log(JSON.stringify({
  exportedAllTrue,
  syncStatusAfterExport,
  exportedWithFail,
  downloads,
}));
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            js_file = tmp_path / "extracted.js"
            driver_file = tmp_path / "driver.js"
            js_file.write_text(script_code, encoding="utf-8")
            driver_file.write_text(node_driver, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(driver_file), str(js_file)],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            out = json.loads(proc.stdout.strip())

        payload = out["exportedAllTrue"]
        self.assertEqual(payload["schema_version"], "aasha.studio.batch_benchmarks.v1")
        self.assertEqual(payload["benchmarks_count"], 2)
        self.assertTrue(payload["all_within_20mib_cap"])
        self.assertTrue(payload["all_zero_external_urls"])
        self.assertEqual(len(payload["benchmarks"]), 2)
        self.assertIn("Exported aasha.studio.batch_benchmarks.v1 (2 benchmark(s)).", out["syncStatusAfterExport"])
        self.assertEqual(out["downloads"], ["aasha_batch_benchmarks_v1.json", "aasha_batch_benchmarks_v1.json"])

        fail_payload = out["exportedWithFail"]
        self.assertEqual(fail_payload["schema_version"], "aasha.studio.batch_benchmarks.v1")
        self.assertEqual(fail_payload["benchmarks_count"], 1)
        self.assertFalse(fail_payload["all_within_20mib_cap"])
        self.assertFalse(fail_payload["all_zero_external_urls"])

    def test_g4_15_teacher_batch_benchmark_csv_export(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        html_text = html_path.read_text(encoding="utf-8")

        # Zero external URLs (excluding W3C SVG xmlns URI)
        cleaned = re.sub(r"http://www\.w3\.org/[0-9]{4}/[a-zA-Z0-9_-]+", "", html_text)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", cleaned), [])

        # Required CSV export button and handler
        self.assertIn('id="teasExportBatchBenchmarksCsvBtn"', html_text)
        self.assertIn("TeasTelemetryPanel.exportBatchBenchmarksCsv()", html_text)

        script_match = re.search(r"<script>([\s\S]*?)</script>", html_text)
        self.assertIsNotNone(script_match)
        script_code = script_match.group(1)

        node_driver = r"""
const vm = require('vm');
const fs = require('fs');
const scriptCode = fs.readFileSync(process.argv[2], 'utf8');

const storageMap = {};
const localStorage = {
  getItem: (k) => (Object.prototype.hasOwnProperty.call(storageMap, k) ? storageMap[k] : null),
  setItem: (k, v) => { storageMap[k] = String(v); },
};

const elemIds = [
  'teasTotalEvents', 'teasAvgScorePct', 'teasPerseusAccuracyPct', 'teasActiveChaptersCount',
  'teasBandG1G5', 'teasBandG6G8', 'teasBandG9G10', 'teasBandG11G12',
  'teasGradeBandChart', 'teasSnapshotPreview', 'teasSyncStatus', 'teasDropZone',
  'teasCenterIdInput', 'teasChapterFilter', 'teasBandFilter', 'teasLowMasteryOnly',
  'teasCenterComparisonGrid', 'teasRemediationDrilldownList',
  'teasCustomBookMasteryPanel', 'teasCustomBookEntriesCount', 'teasCustomBookAvgScorePct',
  'teasCustomBookWmTaps', 'teasCustomBookCoins', 'teasCustomBookJobsCount',
  'teasCustomBookBenchmarksCount', 'teasCustomBookEntriesList', 'teasCustomBookSyncStatus',
  'teasBatchBenchmarksList', 'teasLanSharePreview', 'teasLanShareImg', 'teasLanShareUrl',
  'hitlSummaryCounts', 'hitlSyncStatus'
];
const elements = {};
for (const id of elemIds) {
  elements[id] = {
    id,
    textContent: '',
    innerHTML: '',
    src: '',
    value: (id === 'teasChapterFilter' || id === 'teasBandFilter') ? 'ALL' : '',
    checked: false,
    style: id === 'teasLanSharePreview' ? { display: 'none' } : {},
    classList: { add() {}, remove() {} },
    addEventListener() {},
  };
}
const downloads = [];
const blobs = [];
const document = {
  getElementById: (id) => elements[id] || null,
  querySelector: () => null,
  body: { appendChild() {}, removeChild() {} },
  createElement: () => ({
    href: '',
    download: '',
    click() { downloads.push(this.download); },
  }),
};

class Blob {
  constructor(parts, opts) {
    this.parts = parts;
    this.opts = opts;
    blobs.push({ parts, opts });
  }
}
const URL = {
  createObjectURL: () => 'blob:mock-local',
  revokeObjectURL: () => {},
};

const sandbox = {
  localStorage,
  document,
  Blob,
  URL,
  console,
  Math,
  Number,
  String,
  Array,
  Object,
  JSON,
  Promise,
  Date,
  encodeURIComponent,
};
vm.createContext(sandbox);
vm.runInContext(scriptCode, sandbox);

const panel = sandbox.TeasTelemetryPanel;
panel.init();

panel.loadBatchBenchmarks([
  {
    centerId: 'CENTER-UP-GN-01',
    totalPdfs: 4,
    passedPdfs: 4,
    maxChildHtmlBytes: 185000,
    avgCompileMs: 420,
    within20MiBChildCap: true,
    zeroExternalUrls: true
  },
  {
    center_id: 'CENTER-UP, "LKO-02"',
    total_pdfs: 3,
    passed_pdfs: 2,
    max_child_html_bytes: 210000,
    avg_compile_ms: 510,
    within_20mib_child_cap: false,
    zero_external_urls: true
  }
]);
const exported = panel.exportBatchBenchmarksCsv();
const syncStatus = elements.teasCustomBookSyncStatus.textContent;

console.log(JSON.stringify({
  exported,
  syncStatus,
  downloads,
  blobType: blobs[0] && blobs[0].opts ? blobs[0].opts.type : null,
}));
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            js_file = tmp_path / "extracted.js"
            driver_file = tmp_path / "driver.js"
            js_file.write_text(script_code, encoding="utf-8")
            driver_file.write_text(node_driver, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(driver_file), str(js_file)],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            out = json.loads(proc.stdout.strip())

        exported = out["exported"]
        self.assertEqual(exported["rowCount"], 2)
        lines = exported["csv"].split("\r\n")
        self.assertEqual(len(lines), 3)
        self.assertEqual(
            lines[0],
            "center_id,total_pdfs,passed_pdfs,max_child_html_bytes,within_20mib_cap,avg_compile_ms,zero_external_urls",
        )
        self.assertEqual(lines[1], "CENTER-UP-GN-01,4,4,185000,true,420,true")
        self.assertEqual(lines[2], '"CENTER-UP, ""LKO-02""",3,2,210000,false,510,true')
        self.assertEqual(out["downloads"], ["aasha_batch_benchmarks_v1.csv"])
        self.assertEqual(out["blobType"], "text/csv;charset=utf-8")
        self.assertEqual(out["syncStatus"], "Exported aasha_batch_benchmarks_v1.csv (2 row(s)).")

    def test_g4_16_teacher_student_seva_certificate_lookup(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        html_text = html_path.read_text(encoding="utf-8")

        # Zero external URLs (excluding W3C SVG xmlns URI)
        cleaned = re.sub(r"http://www\.w3\.org/[0-9]{4}/[a-zA-Z0-9_-]+", "", html_text)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", cleaned), [])

        # Required Seva certificate lookup elements and handler
        self.assertIn('id="teasStudentSevaIdInput"', html_text)
        self.assertIn('id="teasFetchSevaCertBtn"', html_text)
        self.assertIn('id="teasSevaCertPreview"', html_text)
        self.assertIn("TeasTelemetryPanel.fetchStudentSevaCertificate()", html_text)

        script_match = re.search(r"<script>([\s\S]*?)</script>", html_text)
        self.assertIsNotNone(script_match)
        script_code = script_match.group(1)

        node_driver = r"""
const vm = require('vm');
const fs = require('fs');
const scriptCode = fs.readFileSync(process.argv[2], 'utf8');

const storageMap = {};
const localStorage = {
  getItem: (k) => (Object.prototype.hasOwnProperty.call(storageMap, k) ? storageMap[k] : null),
  setItem: (k, v) => { storageMap[k] = String(v); },
};

const elemIds = [
  'teasTotalEvents', 'teasAvgScorePct', 'teasPerseusAccuracyPct', 'teasActiveChaptersCount',
  'teasBandG1G5', 'teasBandG6G8', 'teasBandG9G10', 'teasBandG11G12',
  'teasGradeBandChart', 'teasSnapshotPreview', 'teasSyncStatus', 'teasDropZone',
  'teasCenterIdInput', 'teasChapterFilter', 'teasBandFilter', 'teasLowMasteryOnly',
  'teasCenterComparisonGrid', 'teasRemediationDrilldownList',
  'teasCustomBookMasteryPanel', 'teasCustomBookEntriesCount', 'teasCustomBookAvgScorePct',
  'teasCustomBookWmTaps', 'teasCustomBookCoins', 'teasCustomBookJobsCount',
  'teasCustomBookBenchmarksCount', 'teasCustomBookEntriesList', 'teasCustomBookSyncStatus',
  'teasBatchBenchmarksList', 'teasLanSharePreview', 'teasLanShareImg', 'teasLanShareUrl',
  'teasStudentSevaIdInput', 'teasSevaCertPreview',
  'hitlSummaryCounts', 'hitlSyncStatus'
];
const elements = {};
for (const id of elemIds) {
  elements[id] = {
    id,
    textContent: '',
    innerHTML: '',
    src: '',
    value: (id === 'teasChapterFilter' || id === 'teasBandFilter') ? 'ALL' : (id === 'teasStudentSevaIdInput' ? 'stu_local_01' : ''),
    checked: false,
    style: id === 'teasLanSharePreview' ? { display: 'none' } : {},
    classList: { add() {}, remove() {} },
    addEventListener() {},
  };
}
const document = {
  getElementById: (id) => elements[id] || null,
  querySelector: () => null,
  body: { appendChild() {}, removeChild() {} },
  createElement: () => ({ href: '', download: '', click() {} }),
};

const fetchedUrls = [];
let fetchMode = 'online';
const fetchMock = async (url, opts) => {
  fetchedUrls.push({ url, method: opts && opts.method });
  if (fetchMode === 'reject') {
    throw new Error('ECONNREFUSED');
  }
  return {
    ok: true,
    status: 200,
    json: async () => ({
      student_id: 'stu_local_01',
      chapters_passed: 7,
      coins_balance: 140,
      seva_mission: 'Plant 2 saplings & help peer <Aasha>',
      certificate_sha256: 'abc123def456',
      parent_sms_en: 'Great progress: 7 chapters passed!',
      parent_sms_hi: 'बढ़िया प्रगति: 7 अध्याय उत्तीर्ण!'
    }),
  };
};

const sandbox = {
  localStorage,
  document,
  fetch: fetchMock,
  console,
  Math,
  Number,
  String,
  Array,
  Object,
  JSON,
  Promise,
  Date,
  encodeURIComponent,
};
vm.createContext(sandbox);
vm.runInContext(scriptCode, sandbox);

(async () => {
  const panel = sandbox.TeasTelemetryPanel;
  panel.init();

  const onlineRes = await panel.fetchStudentSevaCertificate('stu_local_01');
  const onlinePreview = elements.teasSevaCertPreview.innerHTML;
  const onlineStatus = elements.teasCustomBookSyncStatus.textContent;

  fetchMode = 'reject';
  const rejectRes = await panel.fetchStudentSevaCertificate('stu_local_03');
  const rejectStatus = elements.teasCustomBookSyncStatus.textContent;

  delete sandbox.fetch;
  elements.teasStudentSevaIdInput.value = 'stu_local_02';
  const noFetchRes = await panel.fetchStudentSevaCertificate();
  const noFetchStatus = elements.teasCustomBookSyncStatus.textContent;

  console.log(JSON.stringify({
    fetchedUrls,
    onlineRes,
    onlinePreview,
    onlineStatus,
    rejectRes,
    rejectStatus,
    noFetchRes,
    noFetchStatus,
  }));
})();
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            js_file = tmp_path / "extracted.js"
            driver_file = tmp_path / "driver.js"
            js_file.write_text(script_code, encoding="utf-8")
            driver_file.write_text(node_driver, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(driver_file), str(js_file)],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            out = json.loads(proc.stdout.strip())

        self.assertEqual(
            out["fetchedUrls"][0],
            {"url": "/api/student/stu_local_01/seva-certificate", "method": "GET"},
        )
        self.assertTrue(out["onlineRes"]["ok"])
        self.assertEqual(out["onlineRes"]["student_id"], "stu_local_01")
        preview = out["onlinePreview"]
        self.assertIn("stu_local_01", preview)
        self.assertIn("7", preview)
        self.assertIn("140", preview)
        self.assertIn("Plant 2 saplings &amp; help peer &lt;Aasha&gt;", preview)
        self.assertIn("abc123def456", preview)
        self.assertIn("Great progress: 7 chapters passed!", preview)
        self.assertIn("बढ़िया प्रगति: 7 अध्याय उत्तीर्ण!", preview)
        self.assertIn("stu_local_01", out["onlineStatus"])

        self.assertFalse(out["rejectRes"]["ok"])
        self.assertTrue(out["rejectRes"]["offline"])
        self.assertIn("unreachable", out["rejectStatus"].lower())

        self.assertFalse(out["noFetchRes"]["ok"])
        self.assertTrue(out["noFetchRes"]["offline"])
        self.assertEqual(out["noFetchRes"]["student_id"], "stu_local_02")
        self.assertIn("offline", out["noFetchStatus"].lower())


    def test_g4_17_teacher_seva_certificate_export(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        html_text = html_path.read_text(encoding="utf-8")

        # Zero external URLs (excluding W3C SVG xmlns URI)
        cleaned = re.sub(r"http://www\.w3\.org/[0-9]{4}/[a-zA-Z0-9_-]+", "", html_text)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", cleaned), [])

        # Required export button and handler
        self.assertIn('id="teasExportSevaCertBtn"', html_text)
        self.assertIn("TeasTelemetryPanel.exportStudentSevaCertificateJson()", html_text)

        script_match = re.search(r"<script>([\s\S]*?)</script>", html_text)
        self.assertIsNotNone(script_match)
        script_code = script_match.group(1)

        node_driver = r"""
const vm = require('vm');
const fs = require('fs');
const scriptCode = fs.readFileSync(process.argv[2], 'utf8');

const storageMap = {};
const localStorage = {
  getItem: (k) => (Object.prototype.hasOwnProperty.call(storageMap, k) ? storageMap[k] : null),
  setItem: (k, v) => { storageMap[k] = String(v); },
};

const elemIds = [
  'teasTotalEvents', 'teasAvgScorePct', 'teasPerseusAccuracyPct', 'teasActiveChaptersCount',
  'teasBandG1G5', 'teasBandG6G8', 'teasBandG9G10', 'teasBandG11G12',
  'teasGradeBandChart', 'teasSnapshotPreview', 'teasSyncStatus', 'teasDropZone',
  'teasCenterIdInput', 'teasChapterFilter', 'teasBandFilter', 'teasLowMasteryOnly',
  'teasCenterComparisonGrid', 'teasRemediationDrilldownList',
  'teasCustomBookMasteryPanel', 'teasCustomBookEntriesCount', 'teasCustomBookAvgScorePct',
  'teasCustomBookWmTaps', 'teasCustomBookCoins', 'teasCustomBookJobsCount',
  'teasCustomBookBenchmarksCount', 'teasCustomBookEntriesList', 'teasCustomBookSyncStatus',
  'teasBatchBenchmarksList', 'teasLanSharePreview', 'teasLanShareImg', 'teasLanShareUrl',
  'teasStudentSevaIdInput', 'teasSevaCertPreview',
  'hitlSummaryCounts', 'hitlSyncStatus'
];
const elements = {};
for (const id of elemIds) {
  elements[id] = {
    id,
    textContent: '',
    innerHTML: '',
    src: '',
    value: (id === 'teasChapterFilter' || id === 'teasBandFilter') ? 'ALL' : (id === 'teasStudentSevaIdInput' ? 'stu_local_01' : (id === 'teasCenterIdInput' ? 'ctr_noida_01' : '')),
    checked: false,
    style: id === 'teasLanSharePreview' ? { display: 'none' } : {},
    classList: { add() {}, remove() {} },
    addEventListener() {},
  };
}

const downloads = [];
const document = {
  getElementById: (id) => elements[id] || null,
  querySelector: () => null,
  body: { appendChild() {}, removeChild() {} },
  createElement: (tag) => {
    const el = {
      tagName: tag,
      href: '',
      download: '',
      clicked: false,
      click() {
        this.clicked = true;
        downloads.push({ href: this.href, download: this.download, clicked: this.clicked });
      },
    };
    return el;
  },
};

class MockBlob {
  constructor(parts, opts) {
    this.parts = parts;
    this.type = opts && opts.type;
  }
}

let blobCounter = 0;
const createdBlobs = [];
const MockURL = {
  createObjectURL(blob) {
    blobCounter += 1;
    const u = 'blob:local/' + blobCounter;
    createdBlobs.push({ url: u, type: blob.type, text: blob.parts.join('') });
    return u;
  },
  revokeObjectURL() {},
};

const fetchMock = async () => ({
  ok: true,
  status: 200,
  json: async () => ({
    student_id: 'stu_local_01',
    chapters_passed: 7,
    coins_balance: 140,
    seva_mission: 'Plant 2 saplings',
    certificate_sha256: 'abc123def456',
    parent_sms_en: 'Great progress: 7 chapters passed!',
    parent_sms_hi: 'बढ़िया प्रगति: 7 अध्याय उत्तीर्ण!'
  }),
});

const sandbox = {
  localStorage,
  document,
  Blob: MockBlob,
  URL: MockURL,
  fetch: fetchMock,
  console,
  Math,
  Number,
  String,
  Array,
  Object,
  JSON,
  Promise,
  Date,
  encodeURIComponent,
};
vm.createContext(sandbox);
vm.runInContext(scriptCode, sandbox);

(async () => {
  const panel = sandbox.TeasTelemetryPanel;
  panel.init();

  const beforeFetchRes = panel.exportStudentSevaCertificateJson();
  const beforeFetchStatus = elements.teasCustomBookSyncStatus.textContent;

  await panel.fetchStudentSevaCertificate('stu_local_01');
  const afterFetchRes = panel.exportStudentSevaCertificateJson();
  const afterFetchStatus = elements.teasCustomBookSyncStatus.textContent;

  console.log(JSON.stringify({
    beforeFetchRes,
    beforeFetchStatus,
    afterFetchRes,
    afterFetchStatus,
    downloads,
    createdBlobs,
  }));
})();
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            js_file = tmp_path / "extracted.js"
            driver_file = tmp_path / "driver.js"
            js_file.write_text(script_code, encoding="utf-8")
            driver_file.write_text(node_driver, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(driver_file), str(js_file)],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            out = json.loads(proc.stdout.strip())

        self.assertEqual(out["beforeFetchRes"], {"ok": False, "error": "NO_SEVA_CERTIFICATE"})
        self.assertEqual(
            out["beforeFetchStatus"],
            "No student Seva certificate loaded to export. Fetch a Seva certificate first.",
        )

        self.assertTrue(out["afterFetchRes"]["ok"])
        payload = out["afterFetchRes"]["payload"]
        self.assertEqual(payload["schema_version"], "aasha.seva_certificate.v1")
        self.assertEqual(payload["center_id"], "ctr_noida_01")
        self.assertEqual(payload["certificate"]["student_id"], "stu_local_01")
        self.assertEqual(payload["certificate"]["certificate_sha256"], "abc123def456")
        self.assertIn("exported_at_utc", payload)

        self.assertEqual(len(out["downloads"]), 1)
        self.assertEqual(out["downloads"][0]["download"], "aasha_seva_certificate_v1.json")
        self.assertTrue(out["downloads"][0]["clicked"])
        self.assertEqual(len(out["createdBlobs"]), 1)
        self.assertEqual(out["createdBlobs"][0]["type"], "application/json")
        parsed_blob = json.loads(out["createdBlobs"][0]["text"])
        self.assertEqual(parsed_blob["schema_version"], "aasha.seva_certificate.v1")
        self.assertEqual(
            out["afterFetchStatus"],
            "Exported aasha_seva_certificate_v1.json for stu_local_01.",
        )

    def test_g4_18_teacher_seva_sms_copy(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        html_text = html_path.read_text(encoding="utf-8")

        # Zero external URLs (excluding W3C SVG xmlns URI)
        cleaned = re.sub(r"http://www\.w3\.org/[0-9]{4}/[a-zA-Z0-9_-]+", "", html_text)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", cleaned), [])

        # Required copy SMS button and handler
        self.assertIn('id="teasCopySevaSmsBtn"', html_text)
        self.assertIn("TeasTelemetryPanel.copyStudentSevaSms()", html_text)

        script_match = re.search(r"<script>([\s\S]*?)</script>", html_text)
        self.assertIsNotNone(script_match)
        script_code = script_match.group(1)

        node_driver = r"""
const vm = require('vm');
const fs = require('fs');
const scriptCode = fs.readFileSync(process.argv[2], 'utf8');

const storageMap = {};
const localStorage = {
  getItem: (k) => (Object.prototype.hasOwnProperty.call(storageMap, k) ? storageMap[k] : null),
  setItem: (k, v) => { storageMap[k] = String(v); },
};

const elemIds = [
  'teasTotalEvents', 'teasAvgScorePct', 'teasPerseusAccuracyPct', 'teasActiveChaptersCount',
  'teasBandG1G5', 'teasBandG6G8', 'teasBandG9G10', 'teasBandG11G12',
  'teasGradeBandChart', 'teasSnapshotPreview', 'teasSyncStatus', 'teasDropZone',
  'teasCenterIdInput', 'teasChapterFilter', 'teasBandFilter', 'teasLowMasteryOnly',
  'teasCenterComparisonGrid', 'teasRemediationDrilldownList',
  'teasCustomBookMasteryPanel', 'teasCustomBookEntriesCount', 'teasCustomBookAvgScorePct',
  'teasCustomBookWmTaps', 'teasCustomBookCoins', 'teasCustomBookJobsCount',
  'teasCustomBookBenchmarksCount', 'teasCustomBookEntriesList', 'teasCustomBookSyncStatus',
  'teasBatchBenchmarksList', 'teasLanSharePreview', 'teasLanShareImg', 'teasLanShareUrl',
  'teasStudentSevaIdInput', 'teasSevaCertPreview',
  'hitlSummaryCounts', 'hitlSyncStatus'
];
const elements = {};
for (const id of elemIds) {
  elements[id] = {
    id,
    textContent: '',
    innerHTML: '',
    src: '',
    value: (id === 'teasChapterFilter' || id === 'teasBandFilter') ? 'ALL' : (id === 'teasStudentSevaIdInput' ? 'stu_local_01' : (id === 'teasCenterIdInput' ? 'ctr_noida_01' : '')),
    checked: false,
    style: id === 'teasLanSharePreview' ? { display: 'none' } : {},
    classList: { add() {}, remove() {} },
    addEventListener() {},
  };
}

const document = {
  getElementById: (id) => elements[id] || null,
  querySelector: () => null,
  body: { appendChild() {}, removeChild() {} },
  createElement: (tag) => ({ tagName: tag, style: {} }),
};

const clipboardCalls = [];
const navigator = {
  clipboard: {
    writeText: (txt) => {
      clipboardCalls.push(String(txt));
      return Promise.resolve();
    },
  },
};

const fetchMock = async () => ({
  ok: true,
  status: 200,
  json: async () => ({
    student_id: 'stu_local_01',
    chapters_passed: 7,
    coins_balance: 140,
    seva_mission: 'Plant 2 saplings',
    certificate_sha256: 'abc123def456',
    parent_sms_en: 'Great progress: 7 chapters passed!',
    parent_sms_hi: 'बढ़िया प्रगति: 7 अध्याय उत्तीर्ण!'
  }),
});

const sandbox = {
  localStorage,
  document,
  navigator,
  fetch: fetchMock,
  console,
  Math,
  Number,
  String,
  Array,
  Object,
  JSON,
  Promise,
  Date,
  encodeURIComponent,
};
vm.createContext(sandbox);
vm.runInContext(scriptCode, sandbox);

(async () => {
  const panel = sandbox.TeasTelemetryPanel;
  panel.init();

  const beforeFetchRes = panel.copyStudentSevaSms();
  const beforeFetchStatus = elements.teasCustomBookSyncStatus.textContent;

  await panel.fetchStudentSevaCertificate('stu_local_01');
  const afterFetchRes = panel.copyStudentSevaSms();
  const afterFetchStatus = elements.teasCustomBookSyncStatus.textContent;

  console.log(JSON.stringify({
    beforeFetchRes,
    beforeFetchStatus,
    afterFetchRes,
    afterFetchStatus,
    clipboardCalls,
  }));
})();
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            js_file = tmp_path / "extracted.js"
            driver_file = tmp_path / "driver.js"
            js_file.write_text(script_code, encoding="utf-8")
            driver_file.write_text(node_driver, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(driver_file), str(js_file)],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            out = json.loads(proc.stdout.strip())

        self.assertEqual(out["beforeFetchRes"], {"ok": False, "error": "NO_SEVA_CERTIFICATE"})
        self.assertEqual(
            out["beforeFetchStatus"],
            "No student Seva certificate loaded to copy SMS. Fetch a Seva certificate first.",
        )

        self.assertTrue(out["afterFetchRes"]["ok"])
        sms_text = out["afterFetchRes"]["smsText"]
        self.assertIn("बढ़िया प्रगति: 7 अध्याय उत्तीर्ण!", sms_text)
        self.assertIn("Great progress: 7 chapters passed!", sms_text)
        self.assertEqual(
            sms_text,
            "बढ़िया प्रगति: 7 अध्याय उत्तीर्ण!\n\nGreat progress: 7 chapters passed!",
        )
        self.assertEqual(out["clipboardCalls"], [sms_text])
        self.assertEqual(
            out["afterFetchStatus"],
            "Copied bilingual Parent SMS for stu_local_01.",
        )

    def test_g4_19_teacher_seva_print_card(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        html_text = html_path.read_text(encoding="utf-8")

        # Zero external URLs (excluding W3C SVG xmlns URI)
        cleaned = re.sub(r"http://www\.w3\.org/[0-9]{4}/[a-zA-Z0-9_-]+", "", html_text)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", cleaned), [])

        # Required print Seva card button and handler
        self.assertIn('id="teasPrintSevaCertBtn"', html_text)
        self.assertIn("TeasTelemetryPanel.printStudentSevaCertificate()", html_text)

        script_match = re.search(r"<script>([\s\S]*?)</script>", html_text)
        self.assertIsNotNone(script_match)
        script_code = script_match.group(1)

        node_driver = r"""
const vm = require('vm');
const fs = require('fs');
const scriptCode = fs.readFileSync(process.argv[2], 'utf8');

const storageMap = {};
const localStorage = {
  getItem: (k) => (Object.prototype.hasOwnProperty.call(storageMap, k) ? storageMap[k] : null),
  setItem: (k, v) => { storageMap[k] = String(v); },
};

const elemIds = [
  'teasTotalEvents', 'teasAvgScorePct', 'teasPerseusAccuracyPct', 'teasActiveChaptersCount',
  'teasBandG1G5', 'teasBandG6G8', 'teasBandG9G10', 'teasBandG11G12',
  'teasGradeBandChart', 'teasSnapshotPreview', 'teasSyncStatus', 'teasDropZone',
  'teasCenterIdInput', 'teasChapterFilter', 'teasBandFilter', 'teasLowMasteryOnly',
  'teasCenterComparisonGrid', 'teasRemediationDrilldownList',
  'teasCustomBookMasteryPanel', 'teasCustomBookEntriesCount', 'teasCustomBookAvgScorePct',
  'teasCustomBookWmTaps', 'teasCustomBookCoins', 'teasCustomBookJobsCount',
  'teasCustomBookBenchmarksCount', 'teasCustomBookEntriesList', 'teasCustomBookSyncStatus',
  'teasBatchBenchmarksList', 'teasLanSharePreview', 'teasLanShareImg', 'teasLanShareUrl',
  'teasStudentSevaIdInput', 'teasSevaCertPreview',
  'hitlSummaryCounts', 'hitlSyncStatus'
];
const elements = {};
for (const id of elemIds) {
  elements[id] = {
    id,
    textContent: '',
    innerHTML: '',
    src: '',
    value: (id === 'teasChapterFilter' || id === 'teasBandFilter') ? 'ALL' : (id === 'teasStudentSevaIdInput' ? 'stu_local_01' : (id === 'teasCenterIdInput' ? 'ctr_noida_01' : '')),
    checked: false,
    style: id === 'teasLanSharePreview' ? { display: 'none' } : {},
    classList: { add() {}, remove() {} },
    addEventListener() {},
  };
}

const downloads = [];
const document = {
  getElementById: (id) => elements[id] || null,
  querySelector: () => null,
  body: { appendChild() {}, removeChild() {} },
  createElement: (tag) => {
    const el = {
      tagName: tag,
      href: '',
      download: '',
      clicked: false,
      click() {
        this.clicked = true;
        downloads.push({ href: this.href, download: this.download, clicked: this.clicked });
      },
    };
    return el;
  },
};

class MockBlob {
  constructor(parts, opts) {
    this.parts = parts;
    this.type = opts && opts.type;
  }
}

let blobCounter = 0;
const createdBlobs = [];
const MockURL = {
  createObjectURL(blob) {
    blobCounter += 1;
    const u = 'blob:local/' + blobCounter;
    createdBlobs.push({ url: u, type: blob.type, text: blob.parts.join('') });
    return u;
  },
  revokeObjectURL() {},
};

const fetchMock = async () => ({
  ok: true,
  status: 200,
  json: async () => ({
    student_id: 'stu_local_01',
    chapters_passed: 7,
    coins_balance: 140,
    seva_mission: 'Plant 2 saplings',
    certificate_sha256: 'abc123def456',
    parent_sms_en: 'Great progress: 7 chapters passed!',
    parent_sms_hi: 'बढ़िया प्रगति: 7 अध्याय उत्तीर्ण!'
  }),
});

const sandbox = {
  localStorage,
  document,
  Blob: MockBlob,
  URL: MockURL,
  fetch: fetchMock,
  console,
  Math,
  Number,
  String,
  Array,
  Object,
  JSON,
  Promise,
  Date,
  encodeURIComponent,
};
vm.createContext(sandbox);
vm.runInContext(scriptCode, sandbox);

(async () => {
  const panel = sandbox.TeasTelemetryPanel;
  panel.init();

  const beforeFetchRes = panel.printStudentSevaCertificate();
  const beforeFetchStatus = elements.teasCustomBookSyncStatus.textContent;

  await panel.fetchStudentSevaCertificate('stu_local_01');
  const afterFetchRes = panel.printStudentSevaCertificate();
  const afterFetchStatus = elements.teasCustomBookSyncStatus.textContent;

  console.log(JSON.stringify({
    beforeFetchRes,
    beforeFetchStatus,
    afterFetchRes,
    afterFetchStatus,
    downloads,
    createdBlobs,
  }));
})();
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            js_file = tmp_path / "extracted.js"
            driver_file = tmp_path / "driver.js"
            js_file.write_text(script_code, encoding="utf-8")
            driver_file.write_text(node_driver, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(driver_file), str(js_file)],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            out = json.loads(proc.stdout.strip())

        self.assertEqual(out["beforeFetchRes"], {"ok": False, "error": "NO_SEVA_CERTIFICATE"})
        self.assertEqual(
            out["beforeFetchStatus"],
            "No student Seva certificate loaded to print. Fetch a Seva certificate first.",
        )

        self.assertTrue(out["afterFetchRes"]["ok"])
        card_html = out["afterFetchRes"]["html"]
        self.assertIn("stu_local_01", card_html)
        self.assertIn("abc123def456", card_html)
        self.assertIn("Plant 2 saplings", card_html)
        self.assertIn("7", card_html)
        self.assertIn("140", card_html)
        self.assertIn("बढ़िया प्रगति: 7 अध्याय उत्तीर्ण!", card_html)
        self.assertIn("Great progress: 7 chapters passed!", card_html)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", card_html), [])

        self.assertEqual(len(out["downloads"]), 1)
        self.assertEqual(out["downloads"][0]["download"], "aasha_seva_certificate_card_v1.html")
        self.assertTrue(out["downloads"][0]["clicked"])
        self.assertEqual(len(out["createdBlobs"]), 1)
        self.assertEqual(out["createdBlobs"][0]["type"], "text/html;charset=utf-8")
        self.assertEqual(out["createdBlobs"][0]["text"], card_html)
        self.assertEqual(
            out["afterFetchStatus"],
            "Prepared printable Seva card (aasha_seva_certificate_card_v1.html) for stu_local_01.",
        )

    def test_g4_20_teacher_seva_offline_cache_fallback(self) -> None:
        summary = execute_chunk_g4_knowledge_graph_and_teacher_copilot_sync(self.repo_root)
        html_path = self.repo_root / summary["teacher_copilot_bundle"]["html_rel_path"]
        html_text = html_path.read_text(encoding="utf-8")

        # Zero external URLs (excluding W3C SVG xmlns URI)
        cleaned = re.sub(r"http://www\.w3\.org/[0-9]{4}/[a-zA-Z0-9_-]+", "", html_text)
        self.assertEqual(re.findall(r"https?://[^\s\"'<>)]+", cleaned), [])

        script_match = re.search(r"<script>([\s\S]*?)</script>", html_text)
        self.assertIsNotNone(script_match)
        script_code = script_match.group(1)

        node_driver = r"""
const vm = require('vm');
const fs = require('fs');
const scriptCode = fs.readFileSync(process.argv[2], 'utf8');

const storageMap = {};
const localStorage = {
  getItem: (k) => (Object.prototype.hasOwnProperty.call(storageMap, k) ? storageMap[k] : null),
  setItem: (k, v) => { storageMap[k] = String(v); },
};

const elemIds = [
  'teasTotalEvents', 'teasAvgScorePct', 'teasPerseusAccuracyPct', 'teasActiveChaptersCount',
  'teasBandG1G5', 'teasBandG6G8', 'teasBandG9G10', 'teasBandG11G12',
  'teasGradeBandChart', 'teasSnapshotPreview', 'teasSyncStatus', 'teasDropZone',
  'teasCenterIdInput', 'teasChapterFilter', 'teasBandFilter', 'teasLowMasteryOnly',
  'teasCenterComparisonGrid', 'teasRemediationDrilldownList',
  'teasCustomBookMasteryPanel', 'teasCustomBookEntriesCount', 'teasCustomBookAvgScorePct',
  'teasCustomBookWmTaps', 'teasCustomBookCoins', 'teasCustomBookJobsCount',
  'teasCustomBookBenchmarksCount', 'teasCustomBookEntriesList', 'teasCustomBookSyncStatus',
  'teasBatchBenchmarksList', 'teasLanSharePreview', 'teasLanShareImg', 'teasLanShareUrl',
  'teasStudentSevaIdInput', 'teasSevaCertPreview',
  'hitlSummaryCounts', 'hitlSyncStatus'
];
const elements = {};
for (const id of elemIds) {
  elements[id] = {
    id,
    textContent: '',
    innerHTML: '',
    src: '',
    value: (id === 'teasChapterFilter' || id === 'teasBandFilter') ? 'ALL' : (id === 'teasStudentSevaIdInput' ? 'stu_local_01' : (id === 'teasCenterIdInput' ? 'ctr_noida_01' : '')),
    checked: false,
    style: id === 'teasLanSharePreview' ? { display: 'none' } : {},
    classList: { add() {}, remove() {} },
    addEventListener() {},
  };
}

const document = {
  getElementById: (id) => elements[id] || null,
  querySelector: () => null,
  body: { appendChild() {}, removeChild() {} },
  createElement: (tag) => ({ tagName: tag, style: {} }),
};

let onlineMode = true;
const fetchMock = async () => {
  if (!onlineMode) {
    throw new Error('Network offline');
  }
  return {
    ok: true,
    status: 200,
    json: async () => ({
      student_id: 'stu_local_01',
      chapters_passed: 7,
      coins_balance: 140,
      seva_mission: 'Plant 2 saplings',
      certificate_sha256: 'abc123def456',
      parent_sms_en: 'Great progress: 7 chapters passed!',
      parent_sms_hi: 'बढ़िया प्रगति: 7 अध्याय उत्तीर्ण!'
    }),
  };
};

const sandbox = {
  localStorage,
  document,
  fetch: fetchMock,
  console,
  Math,
  Number,
  String,
  Array,
  Object,
  JSON,
  Promise,
  Date,
  encodeURIComponent,
};
vm.createContext(sandbox);
vm.runInContext(scriptCode, sandbox);

(async () => {
  const panel = sandbox.TeasTelemetryPanel;
  panel.init();

  const onlineRes = await panel.fetchStudentSevaCertificate('stu_local_01');
  const cachedRaw = localStorage.getItem('aasha_teas_seva_cert_stu_local_01');

  // Clear preview and status, then go offline with rejecting fetch
  elements.teasSevaCertPreview.innerHTML = '';
  elements.teasCustomBookSyncStatus.textContent = '';
  panel.lastSevaCertificate = null;
  onlineMode = false;

  const offlineRes = await panel.fetchStudentSevaCertificate('stu_local_01');
  const offlineStatus = elements.teasCustomBookSyncStatus.textContent;
  const offlinePreviewHtml = elements.teasSevaCertPreview.innerHTML;

  console.log(JSON.stringify({
    onlineRes,
    cachedRaw,
    offlineRes,
    offlineStatus,
    offlinePreviewHtml,
  }));
})();
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            js_file = tmp_path / "extracted.js"
            driver_file = tmp_path / "driver.js"
            js_file.write_text(script_code, encoding="utf-8")
            driver_file.write_text(node_driver, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(driver_file), str(js_file)],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            out = json.loads(proc.stdout.strip())

        self.assertTrue(out["onlineRes"]["ok"])
        self.assertIsNotNone(out["cachedRaw"])
        cached_obj = json.loads(out["cachedRaw"])
        self.assertEqual(cached_obj["student_id"], "stu_local_01")
        self.assertEqual(cached_obj["certificate_sha256"], "abc123def456")

        self.assertEqual(
            out["offlineRes"],
            {
                "ok": True,
                "cachedOffline": True,
                "certificate": cached_obj,
            },
        )
        self.assertEqual(
            out["offlineStatus"],
            "Loaded cached offline Seva certificate for stu_local_01.",
        )
        self.assertIn("stu_local_01", out["offlinePreviewHtml"])
        self.assertIn("abc123def456", out["offlinePreviewHtml"])
        self.assertIn("Plant 2 saplings", out["offlinePreviewHtml"])

if __name__ == "__main__":
    unittest.main()
