#!/usr/bin/env node
/**
 * AASHA AIOS — Comprehensive AI Agent Orchestration & Gamified Assessment Ecosystem Test Suite
 * File: test_orchestration_ecosystem.js
 * Run ID: RUN-20261030-03
 *
 * Verifies end-to-end stability, efficiency, and correctness across:
 * 1. LLM Router & Anti-Bleed Guard (openrouter_client.ts)
 * 2. 3-Layer LLE Translation Cascade & Math Insulator (lle_cascade.ts & math_insulator.ts)
 * 3. Memory Engine, SQLite Ontology Graph & Context Bus (context_bus.ts, memo0_dual_provider.ts, sqlite_graph_provider.ts)
 * 4. Multi-Agent Orchestrator: String/Object Normalization, DeepFreeze Fork-Join Concurrency,
 *    2-Tier Self-Repair Loop, Quarantine Isolation, and Deterministic Agents (agent_orchestrator.ts)
 * 5. Canonical TEAS 60/40 Mastery Engine & V6 Gamified Assessment Compiler + L-Truth 100/100 Audit
 *    (v6_runtime_bus.ts, canonical_ir_schema.ts, v6_compiler.ts)
 */

const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');

const CANDIDATE_DIRS = [
  process.cwd(),
  path.join(__dirname, 'Aasha-AI'),
  path.resolve(__dirname, '../../../../orchestration_build'),
  path.resolve(__dirname, '../../../orchestration_build'),
  __dirname,
];

try {
  require('tsx/cjs');
} catch (e) {
  try {
    const aashaTsx = path.join(__dirname, 'Aasha-AI/node_modules/tsx/dist/cjs/index.cjs');
    if (fs.existsSync(aashaTsx)) require(aashaTsx);
  } catch (err) {}
}

const WORK_DIR = CANDIDATE_DIRS.find(d =>
  fs.existsSync(path.join(d, 'packages/llm-router/openrouter_client.js')) ||
  fs.existsSync(path.join(d, 'packages/llm-router/openrouter_client.ts'))
) || process.cwd();

function resolveMod(subpath) {
  const full = path.join(WORK_DIR, subpath);
  if (fs.existsSync(full)) return full;
  const tsPath = full.replace(/\.js$/, '.ts');
  if (fs.existsSync(tsPath)) return tsPath;
  return full;
}

const {
  assertGeminiAuthorized,
  normalizeCompletionResponse,
  getOpenRouterKeys,
} = require(resolveMod('packages/llm-router/openrouter_client.js'));

const {
  translateTerm,
  translateBatch,
  translateTextWithMathInsulation,
  isMathTerm,
} = require(resolveMod('packages/llm-router/lle_cascade.js'));

const {
  ContextBus,
} = require(resolveMod('packages/memory-engine/context_bus.js'));

const {
  runAgent,
  orchestrateChapterPipeline,
  deepFreeze,
  QuarantineError,
  getContextBus,
} = require(resolveMod('agent_orchestrator.js'));

const {
  V6RuntimeBus,
  TEAS_CANONICAL_POLICY,
} = require(resolveMod('packages/v6-engine/v6_runtime_bus.js'));

const {
  validateCanonicalIR,
} = require(resolveMod('packages/canonical-ir/canonical_ir_schema.js'));

const {
  V6Compiler,
} = require(resolveMod('packages/v6-engine/v6_compiler.js'));

let totalTests = 0;
let passedTests = 0;
const failedDetails = [];

function assert(condition, testName, detail = '') {
  totalTests++;
  if (condition) {
    passedTests++;
    console.log(`  ✅ [PASS] ${testName}`);
  } else {
    const msg = detail ? `${testName} — ${detail}` : testName;
    failedDetails.push(msg);
    console.error(`  ❌ [FAIL] ${msg}`);
  }
}

async function runAllTests() {
  const suiteStartMs = Date.now();
  console.log('================================================================================');
  console.log('AASHA AIOS — ORCHESTRATION & GAMIFIED ASSESSMENT ECOSYSTEM VERIFICATION SUITE');
  console.log('================================================================================\n');

  // ───────────────────────────────────────────────────────────────────────────
  // SUITE 1: LLM Router & Anti-Bleed Guard (openrouter_client.ts)
  // ───────────────────────────────────────────────────────────────────────────
  console.log('--- Suite 1: LLM Router & Anti-Bleed Guard (openrouter_client.ts) ---');
  {
    let blockedRoutine = false;
    try {
      delete process.env.ALLOW_PAID_GEMINI_FALLBACK;
      assertGeminiAuthorized('analysis');
    } catch (e) {
      blockedRoutine = e.message.includes('ANTI-BLEED GUARD');
    }
    assert(blockedRoutine, '1.1 Tier 3 Anti-Bleed Guard strictly blocks unauthorized "analysis" task');

    let allowedWithFlag = false;
    try {
      process.env.ALLOW_PAID_GEMINI_FALLBACK = 'true';
      assertGeminiAuthorized('pdf_ingestion');
      allowedWithFlag = true;
    } finally {
      delete process.env.ALLOW_PAID_GEMINI_FALLBACK;
    }
    assert(allowedWithFlag, '1.2 Tier 3 Guard permits authorized task when ALLOW_PAID_GEMINI_FALLBACK=true');

    // Test normalizeCompletionResponse on primitive string vs object
    const normFromString = normalizeCompletionResponse('{"nodes":[{"id":"n1"}]}');
    assert(
      typeof normFromString === 'object' && normFromString.content === '{"nodes":[{"id":"n1"}]}',
      '1.3 normalizeCompletionResponse wraps primitive string into mutable LLMResponse without double-stringifying'
    );
    normFromString.iec_experience = { experienceId: 'exp:test' };
    assert(
      normFromString.iec_experience.experienceId === 'exp:test',
      '1.4 Normalized response supports attaching .iec_experience without strict-mode TypeError'
    );

    const normFromObj = normalizeCompletionResponse({ content: '{"ok":true}', model: 'test/m', tier: 2, retries: 1 });
    assert(
      normFromObj.content === '{"ok":true}' && normFromObj.tier === 2 && normFromObj.retries === 1,
      '1.5 normalizeCompletionResponse preserves existing object metadata'
    );
  }

  // ───────────────────────────────────────────────────────────────────────────
  // SUITE 2: 3-Layer LLE Cascade & Math Insulator (lle_cascade.ts)
  // ───────────────────────────────────────────────────────────────────────────
  console.log('\n--- Suite 2: 3-Layer LLE Cascade & Math Insulator (lle_cascade.ts) ---');
  {
    process.env.AASHA_OFFLINE_ONLY = 'true';
    const rVar = await translateTerm('x', 'hi');
    const rNum = await translateTerm('42', 'hi');
    const rLatex = await translateTerm('\\frac{a}{b}', 'hi');
    const rExpr = await translateTerm('2x + 4 = 10', 'hi');

    assert(
      rVar.source === 'MATH_INSULATED' && rVar.translation === null &&
      rNum.source === 'MATH_INSULATED' &&
      rLatex.source === 'MATH_INSULATED' &&
      rExpr.source === 'MATH_INSULATED',
      '2.1 Math Insulator blocks variables ("x"), numbers ("42"), LaTeX ("\\frac{a}{b}"), and equations ("2x + 4 = 10") from translation'
    );

    const t0 = Date.now();
    const rFrac = await translateTerm('fraction', 'hi');
    const rEq = await translateTerm('equation', 'hi');
    const rThm = await translateTerm('theorem', 'hi');
    const dictElapsedMs = Date.now() - t0;

    assert(
      rFrac.source === 'WM_DICTIONARY' && rFrac.translation === 'भिन्न (फ्रैक्शन)' &&
      rEq.source === 'WM_DICTIONARY' && rEq.translation === 'समीकरण (इक्वेशन)' &&
      rThm.source === 'WM_DICTIONARY' && rThm.translation === 'प्रमेय (थ्योरम)',
      '2.2 Layer 1 WM Dictionary accurately resolves Hindi curriculum terms in Devanagari format'
    );
    assert(
      dictElapsedMs < 25,
      `2.3 In-memory _dictCache resolves 3 dictionary lookups in ${dictElapsedMs}ms (<25ms threshold)`
    );

    const sentenceTest = await translateTextWithMathInsulation(
      'Solve the linear equation \\( 2x + 5 = 15 \\) to find the variable and fraction.',
      'hi'
    );
    assert(
      sentenceTest.insulatedText.includes('\\( 2x + 5 = 15 \\)') &&
      sentenceTest.preservedTokens.includes('\\( 2x + 5 = 15 \\)') &&
      sentenceTest.wordMap.equation === 'समीकरण (इक्वेशन)' &&
      sentenceTest.wordMap.fraction === 'भिन्न (फ्रैक्शन)',
      '2.4 translateTextWithMathInsulation preserves inline LaTeX blocks while mapping surrounding English curriculum terms'
    );
  }

  // ───────────────────────────────────────────────────────────────────────────
  // SUITE 3: ContextBus, Memo0DualProvider & SQLiteGraphProvider
  // ───────────────────────────────────────────────────────────────────────────
  console.log('\n--- Suite 3: ContextBus, Memo0DualProvider & SQLiteGraphProvider ---');
  {
    const bus = getContextBus();
    const graph = bus.getGraph();
    const mem = bus.getMemory();

    await graph.addNode({
      id: 'cpt:math:c8:squares',
      label: 'Squares and Square Roots',
      properties: { grade: 8, subject: 'Mathematics' },
    });
    await graph.addNode({
      id: 'cpt:math:c7:exponents',
      label: 'Exponents and Powers',
      properties: { grade: 7, subject: 'Mathematics' },
    });
    await graph.addNode({
      id: 'misc:math:double_instead_of_square',
      label: 'Doubling Base Instead of Squaring',
      properties: { misconception: 'Multiplying base by 2 instead of multiplying base by itself' },
    });

    await graph.addEdge({
      source: 'cpt:math:c8:squares',
      target: 'cpt:math:c7:exponents',
      relation: 'REQUIRES_PREREQUISITE',
    });
    await graph.addEdge({
      source: 'cpt:math:c8:squares',
      target: 'misc:math:double_instead_of_square',
      relation: 'EXPOSES_MISCONCEPTION',
    });

    const prereqs = await graph.getPrerequisites('cpt:math:c8:squares');
    const miscs = await graph.getMisconceptions('cpt:math:c8:squares');
    const rules = await graph.getRulesForAgent('AssessmentAgent');

    assert(
      prereqs.length >= 1 && prereqs[0].id === 'cpt:math:c7:exponents',
      '3.1 SQLiteGraphProvider stores and retrieves REQUIRES_PREREQUISITE edges'
    );
    assert(
      miscs.length >= 1 && miscs[0].id === 'misc:math:double_instead_of_square',
      '3.2 SQLiteGraphProvider stores and retrieves EXPOSES_MISCONCEPTION edges'
    );
    assert(
      rules.length >= 5,
      `3.3 SQLiteGraphProvider returns governing AASHA ontological rules for AssessmentAgent (${rules.length} rules)`
    );

    // Cold vs Warm ContextBus build latency
    bus.invalidateCache();
    const tCold = Date.now();
    const ctxCold = await bus.buildAgentContext('AssessmentAgent', 'cpt:math:c8:squares', 'square root misconception quiz');
    const coldMs = Date.now() - tCold;

    const tWarm = Date.now();
    const ctxWarm = await bus.buildAgentContext('AssessmentAgent', 'cpt:math:c8:squares', 'square root misconception quiz');
    const warmMs = Date.now() - tWarm;

    assert(
      ctxCold.systemContextInjection.includes('Exponents and Powers') &&
      ctxCold.systemContextInjection.includes('Multiplying base by 2 instead of multiplying base by itself'),
      '3.4 ContextBus.buildAgentContext injects graph prerequisites, misconceptions, and AASHA rules into system prompt'
    );
    assert(
      ctxWarm.cached === true && warmMs <= 5,
      `3.5 ContextBus TTL cache serves warm context in ${warmMs}ms (cold: ${coldMs}ms)`
    );
  }

  // ───────────────────────────────────────────────────────────────────────────
  // SUITE 4: Multi-Agent Orchestrator, 2-Tier Repair & Quarantine Isolation
  // ───────────────────────────────────────────────────────────────────────────
  console.log('\n--- Suite 4: Multi-Agent Orchestrator, 2-Tier Self-Repair & Quarantine ---');
  {
    // Test 4A: Full Pipeline with String-Returning Completer (matching getLLMCompletion) + Fork-Join DeepFreeze
    const stringCompleter = async (req) => {
      if (req.taskType === 'analysis') {
        return JSON.stringify({
          confidence: 0.96,
          concept_nodes: [
            { id: 'cpt:math:c8:squares', title: 'Square Numbers', competency: 'Identify perfect squares' },
          ],
        });
      }
      if (req.taskType === 'design') {
        return JSON.stringify({
          confidence: 0.95,
          flow: ['intro', 'text', 'interactive_sim', 'worked', 'quiz'],
        });
      }
      if (req.taskType === 'assessment') {
        return JSON.stringify({
          confidence: 0.97,
          questions: [
            {
              q: 'What is the square of 9?',
              opts: [
                { t: '81', c: true },
                { t: '18', c: false, m: 'You multiplied the base 9 by 2; squaring requires multiplying the base 9 by itself.' },
                { t: '3', c: false, m: 'You found the square root of 9; squaring requires multiplying 9 by 9.' },
              ],
            },
          ],
        });
      }
      if (req.taskType === 'lle') {
        return JSON.stringify({
          confidence: 0.98,
          word_map: { square: 'वर्ग (स्क्वेयर)', root: 'मूल (रूट)' },
        });
      }
      return JSON.stringify({ status: 'ok' });
    };

    const res4A = await orchestrateChapterPipeline(
      {
        subject: 'Mathematics',
        grade: 8,
        topic: 'Squares_And_Square_Roots',
        rawSourceText: '# Chapter 6: Squares and Square Roots\n\nA natural number n is a perfect square if \\( n = m^2 \\).',
      },
      {
        concurrency: true,
        useIEC: false,
        llmCompleter: stringCompleter,
      }
    );

    assert(
      res4A.status === 'SUCCESS' && res4A.concurrencyMode === 'PARALLEL_FORK_JOIN',
      '4.1 orchestrateChapterPipeline succeeds in PARALLEL_FORK_JOIN mode with string-returning completer'
    );
    assert(
      typeof res4A.analysis === 'object' &&
      Array.isArray(res4A.analysis.concept_nodes) &&
      Object.isFrozen(res4A.analysis) &&
      Object.isFrozen(res4A.analysis.concept_nodes) &&
      Object.isFrozen(res4A.analysis.concept_nodes[0]),
      '4.2 Upstream analysis result is parsed from JSON string and recursively deep-frozen before Fork-Join'
    );
    assert(
      res4A.ingest?.data?.detectedFormulasCount >= 1 && res4A.qa?.data?.passed === true,
      '4.3 Deterministic IngestAgent extracts formula segments and QAAgent verifies final output'
    );

    // Test 4B: Bounded 2-Tier Self-Repair Recovery on Spoiler Violation
    let assessCallCount = 0;
    const repairCompleter = async (req) => {
      if (req.taskType === 'assessment') {
        assessCallCount++;
        if (assessCallCount === 1) {
          // Attempt 1: Deliberate Rule #1 Anti-Spoiler violation ("The correct answer is 81")
          return JSON.stringify({
            questions: [
              {
                q: 'What is the square of 9?',
                opts: [
                  { t: '81', c: true },
                  { t: '18', c: false, m: 'Incorrect! The correct answer is 81 because 9 * 9 = 81.' },
                  { t: '3', c: false, m: 'Wrong, the answer should be 81.' },
                ],
              },
            ],
          });
        }
        // Repair Attempt 1: Clean Socratic zero-spoiler misconception diagnostic
        return JSON.stringify({
          questions: [
            {
              q: 'What is the square of 9?',
              opts: [
                { t: '81', c: true },
                { t: '18', c: false, m: 'You doubled the base 9 by multiplying by 2; squaring means multiplying the base 9 by itself.' },
                { t: '3', c: false, m: 'You took the square root of 9; squaring means raising 9 to the second power.' },
              ],
            },
          ],
        });
      }
      return stringCompleter(req);
    };

    const res4B = await runAgent('AssessmentAgent', 'Author 1 question on 9^2', {
      conceptId: 'cpt:math:c8:squares_repair_test',
      llmCompleter: repairCompleter,
      maxRepairAttempts: 2,
    });

    assert(
      assessCallCount === 2 && res4B.repairAttempts === 1,
      '4.4 Bounded 2-Tier Repair catches Rule #1 spoiler violation on Attempt 1 and recovers on Repair Attempt 1'
    );

    // Test 4C: Quarantine Activation & Downstream Blocking on Unrepairable Output + Zero Memory Pollution
    const memBefore = (await getContextBus().getMemory().exportSnapshot()).totalMemories;
    const uniquePoisonToken = `POISON_MARKER_${Date.now()}`;
    const unrepairableCompleter = async (req) => {
      if (req.taskType === 'assessment') {
        // Always violates Section 11/12/13
        return JSON.stringify({
          questions: [
            {
              q: `Fun adventure 🚀 [${uniquePoisonToken}]: What is 5^2?`,
              opts: [
                { t: '25', c: true },
                { t: '10', c: false, m: '❌ Incorrect! The correct answer is 25.' },
              ],
            },
          ],
        });
      }
      return stringCompleter(req);
    };

    const res4C = await orchestrateChapterPipeline(
      {
        subject: 'Mathematics',
        grade: 8,
        topic: 'Quarantine_Test_Topic',
      },
      {
        concurrency: true,
        useIEC: false,
        llmCompleter: unrepairableCompleter,
        maxRepairAttempts: 2,
      }
    );
    const memAfterQuarantine = await getContextBus().getMemory().searchMemory(uniquePoisonToken, {
      agentRole: 'AssessmentAgent',
    });

    assert(
      res4C.status === 'QUARANTINED' &&
      res4C.quarantinePacket?.role === 'AssessmentAgent' &&
      res4C.quarantinePacket?.repairAttempts === 2 &&
      res4C.quarantinePacket?.actionRequired === 'SUPER_ADMIN_INTERVENTION' &&
      Array.isArray(res4C.blockedStages) &&
      res4C.blockedStages.includes('QAAgent') &&
      res4C.blockedStages.includes('BrowserTesterAgent'),
      '4.5 Exhausting 2 repair attempts triggers QUARANTINED status and blocks downstream QAAgent & BrowserTesterAgent'
    );
    assert(
      memAfterQuarantine.length === 0,
      `4.6 Quarantined output is strictly excluded from Experience Memory Bank (0 poisoned records found, baseline=${memBefore})`
    );

    // Test 4D: Upstream AnalysisAgent Failure Blocks All 5 Downstream Stages
    const brokenAnalysisCompleter = async () => 'Mismatched LaTeX delimiter \\( x^2 + 1 = 0 without closing paren';
    const res4D = await orchestrateChapterPipeline(
      { subject: 'Mathematics', grade: 8, topic: 'Broken_Analysis' },
      { concurrency: true, useIEC: false, llmCompleter: brokenAnalysisCompleter, maxRepairAttempts: 1 }
    );
    assert(
      res4D.status === 'QUARANTINED' &&
      res4D.quarantinePacket?.role === 'AnalysisAgent' &&
      res4D.blockedStages?.length === 5,
      '4.7 Upstream AnalysisAgent quarantine blocks all 5 downstream stages (Design, Assessment, LLE, QA, BrowserTester)'
    );
  }

  // ───────────────────────────────────────────────────────────────────────────
  // SUITE 5: Canonical TEAS 60/40 Mastery Engine & V6 Gamified Compiler
  // ───────────────────────────────────────────────────────────────────────────
  console.log('\n--- Suite 5: Canonical TEAS 60/40 Mastery Engine & V6 Gamified Compiler ---');
  {
    const v6Bus = new V6RuntimeBus('ch_teas_test', 'learner_test_01');
    const cId = 'cpt:math:c8:roots';

    // Submit 2 correct attempts -> compositeMastery = 1.0, but eligibleToProgress must be false (minimumAttempts = 3)
    v6Bus.emit({
      eventType: 'response_evaluated',
      pseudonymousLearnerId: 'learner_test_01',
      chapterId: 'ch_teas_test',
      conceptId: cId,
      payload: { itemId: 'q1', isCorrect: true },
    });
    v6Bus.emit({
      eventType: 'response_evaluated',
      pseudonymousLearnerId: 'learner_test_01',
      chapterId: 'ch_teas_test',
      conceptId: cId,
      payload: { itemId: 'q2', isCorrect: true },
    });

    const mAfter2 = v6Bus.getMastery(cId);
    assert(
      mAfter2.totalAttempts === 2 &&
      mAfter2.compositeMastery === 1.0 &&
      mAfter2.eligibleToProgress === false,
      '5.1 TEAS Canonical Policy enforces minimumAttempts >= 3 before progression unlock (2/2 = 100% still locked)'
    );

    // Duplicate submission of itemId 'q2' must be ignored by BUG-002 idempotency guard
    v6Bus.emit({
      eventType: 'response_evaluated',
      pseudonymousLearnerId: 'learner_test_01',
      chapterId: 'ch_teas_test',
      conceptId: cId,
      payload: { itemId: 'q2', isCorrect: false },
    });
    assert(
      v6Bus.getMastery(cId).totalAttempts === 2 && v6Bus.getMastery(cId).compositeMastery === 1.0,
      '5.2 BUG-002 Idempotency Guard blocks duplicate itemId evaluation from corrupting mastery history'
    );

    // Submit 5 more attempts: [false, false, true, true, true] -> total 7 attempts: [T, T, F, F, T, T, T] (5/7 correct)
    // Last 5 window: [F, F, T, T, T] (3/5 = 0.60 recent)
    // Historical: 5/7 = 0.7142857
    // Composite: 0.6 * (5/7) + 0.4 * (3/5) = 0.4285714 + 0.24 = 0.6686 (< 0.75 -> not eligible)
    const seq = [
      { id: 'q3', ok: false },
      { id: 'q4', ok: false },
      { id: 'q5', ok: true },
      { id: 'q6', ok: true },
      { id: 'q7', ok: true },
    ];
    for (const s of seq) {
      v6Bus.emit({
        eventType: 'response_evaluated',
        pseudonymousLearnerId: 'learner_test_01',
        chapterId: 'ch_teas_test',
        conceptId: cId,
        payload: { itemId: s.id, isCorrect: s.ok },
      });
    }
    const mAfter7 = v6Bus.getMastery(cId);
    const expected7 = parseFloat((0.6 * (5 / 7) + 0.4 * (3 / 5)).toFixed(4));
    assert(
      mAfter7.totalAttempts === 7 &&
      mAfter7.compositeMastery === expected7 &&
      mAfter7.eligibleToProgress === false,
      `5.3 TEAS 60/40 Sliding Window (all=5/7, last5=3/5) computes exact compositeMastery=${mAfter7.compositeMastery} (<0.75)`
    );

    // Submit 2 more correct attempts (q8, q9) -> total 9 attempts: 7/9 correct (0.7778), last 5: [T, T, T, T, T] (5/5 = 1.0)
    // Composite: 0.6 * (7/9) + 0.4 * 1.0 = 0.466667 + 0.4 = 0.8667 (>= 0.75 -> eligibleToProgress = true!)
    v6Bus.emit({
      eventType: 'response_evaluated',
      pseudonymousLearnerId: 'learner_test_01',
      chapterId: 'ch_teas_test',
      conceptId: cId,
      payload: { itemId: 'q8', isCorrect: true },
    });
    v6Bus.emit({
      eventType: 'response_evaluated',
      pseudonymousLearnerId: 'learner_test_01',
      chapterId: 'ch_teas_test',
      conceptId: cId,
      payload: { itemId: 'q9', isCorrect: true },
    });
    const mAfter9 = v6Bus.getMastery(cId);
    const expected9 = parseFloat((0.6 * (7 / 9) + 0.4 * 1.0).toFixed(4));
    assert(
      mAfter9.totalAttempts === 9 &&
      mAfter9.compositeMastery === expected9 &&
      mAfter9.eligibleToProgress === true,
      `5.4 TEAS progression unlocks at compositeMastery=${mAfter9.compositeMastery} (>=0.75 and attempts>=3)`
    );

    // Verify simulation events give 0 mastery bonus
    v6Bus.emit({
      eventType: 'interaction_completed',
      pseudonymousLearnerId: 'learner_test_01',
      chapterId: 'ch_teas_test',
      conceptId: cId,
      payload: { trigger: 'MANIPULATIVE_COMPLETED' },
    });
    assert(
      v6Bus.getMastery(cId).compositeMastery === expected9 && TEAS_CANONICAL_POLICY.simulationBonus === 0,
      '5.5 Simulation completion emits telemetry with 0 mastery inflation (simulationBonus = 0)'
    );

    // Test 5B: Canonical IR Validation (verifying the fix for the 'is' word false-positive bug) & V6Compiler + L-Truth 100/100
    const sampleIR = {
      schema_version: '1.1.0',
      chapter_metadata: {
        chapter_id: 'c8_math_square_roots_v6',
        title: 'Square Roots & Area Lab',
        grade: 8,
        subject: 'Mathematics',
        board: 'NCERT',
        source_pdf_hash: 'sha256:8f9d2a1b4c',
      },
      learning_objectives: [
        {
          id: 'obj:math:c8:sq:01',
          description: 'Relate side length of a square to its area using inverse operations',
          bloom_level: 'apply',
          success_criteria: ['Finds side length from square area'],
          evidence_contracts: ['evd:math:c8:sq:01'],
        },
      ],
      concept_graph: [
        {
          id: 'cpt:math:c8:sq_root',
          name: 'Inverse Operation of Squaring',
          definition_raw: 'Finding a square root is the inverse operation of squaring a number.',
          definition_math_insulated: 'Finding a square root is the inverse operation of squaring a number.',
          prerequisite_ids: [],
          child_concept_ids: [],
        },
      ],
      misconceptions: [
        {
          id: 'misc:math:halving_instead_of_root',
          concept_id: 'cpt:math:c8:sq_root',
          name: 'Dividing by 2 Instead of Root',
          description: 'Dividing the area by 2 rather than finding the factor that multiplies by itself.',
          observable_signals: ['selects_half_of_number'],
          confidence_weight: 0.9,
          remediation_strategy: 'Count unit squares along both dimensions of the square grid.',
        },
        {
          id: 'misc:math:squaring_instead_of_root',
          concept_id: 'cpt:math:c8:sq_root',
          name: 'Squaring the Area Instead of Taking Root',
          description: 'Multiplying the area by itself instead of finding the side length.',
          observable_signals: ['selects_squared_area'],
          confidence_weight: 0.8,
          remediation_strategy: 'Compare side length s with total grid squares s^2.',
        },
      ],
      content_blocks: [
        {
          id: 'cnt:def:sq_root',
          type: 'concept_def',
          concept_id: 'cpt:math:c8:sq_root',
          text_english: 'The square root of a number is that factor which when multiplied by itself produces the original number.',
          text_math_insulated: 'The square root of a number is that factor which when multiplied by itself produces the original number.',
          hindi_translation: {
            phonetics: 'वर्गमूल वह गुणनखंड है जिसे स्वयं से गुणा करने पर मूल संख्या प्राप्त होती है।',
            word_map: {
              square: 'वर्ग (स्क्वेयर)',
              root: 'मूल (रूट)',
              number: 'संख्या (नम्बर)',
              factor: 'गुणनखंड (फैक्टर)',
            },
          },
          provenance_source: 'NCERT_Class8_Ch6',
          fidelity_score: 0.99,
        },
      ],
      experience_graph: {
        initial_state_id: 'state:intro',
        states: [
          { id: 'state:intro', name: 'Concept Intro', type: 'concept_card', content_ids: ['cnt:def:sq_root'] },
          { id: 'state:sim', name: 'Square Grid Lab', type: 'interactive_sim', capability_id: 'cap:sim:square_grid:v1', content_ids: [] },
          { id: 'state:assess', name: 'TEAS Mastery Gate', type: 'teas_assessment', content_ids: [] },
        ],
        transitions: [
          { from_state_id: 'state:intro', to_state_id: 'state:sim', trigger_event: 'NEXT_CARD' },
          { from_state_id: 'state:sim', to_state_id: 'state:assess', trigger_event: 'MANIPULATIVE_COMPLETED' },
        ],
      },
      visual_grammar: {
        spatial_model: 'card_stack',
        density_tier: 'compact_mobile',
        primary_color_theme: '#0F172A',
        touch_target_min_px: 44,
      },
      assessment_items: [
        {
          id: 'ast:sq:q1',
          objective_id: 'obj:math:c8:sq:01',
          concept_id: 'cpt:math:c8:sq_root',
          question_type: 'mcq',
          prompt: 'A square garden has an area of 36 square meters. What is the length of one side?',
          prompt_math_insulated: 'A square garden has an area of 36 square meters. What is the length of one side?',
          options: [
            {
              id: 'opt_1',
              text: '6 meters',
              text_math_insulated: '6 meters',
              is_correct: true,
              distractor_explanation: '',
            },
            {
              id: 'opt_2',
              text: '18 meters',
              text_math_insulated: '18 meters',
              is_correct: false,
              misconception_id: 'misc:math:halving_instead_of_root',
              distractor_explanation: 'Halving the total area divides 36 by 2; for a square, look for a side length that multiplied by itself covers the area.',
            },
            {
              id: 'opt_3',
              text: '9 meters',
              text_math_insulated: '9 meters',
              is_correct: false,
              misconception_id: 'misc:math:halving_instead_of_root',
              distractor_explanation: 'Dividing 36 by 4 finds the side from a perimeter, whereas 36 represents the two-dimensional area (side times side).',
            },
          ],
          hints: {
            H1_hook: 'Think about how the area of a square relates to its side length.',
            H2_concept: 'Area of a square equals side multiplied by side.',
            H3_formula: 'Find s such that s × s = 36.',
            H4_step: 'Test whole numbers whose product with themselves is 36.',
          },
        },
        {
          id: 'ast:sq:q2',
          objective_id: 'obj:math:c8:sq:01',
          concept_id: 'cpt:math:c8:sq_root',
          question_type: 'mcq',
          prompt: 'Which number multiplied by itself produces 49?',
          prompt_math_insulated: 'Which number multiplied by itself produces 49?',
          options: [
            {
              id: 'opt_2a',
              text: '7',
              text_math_insulated: '7',
              is_correct: true,
              distractor_explanation: '',
            },
            {
              id: 'opt_2b',
              text: '24.5',
              text_math_insulated: '24.5',
              is_correct: false,
              misconception_id: 'misc:math:halving_instead_of_root',
              distractor_explanation: 'Dividing 49 by 2 splits the number in half rather than finding the equal factor that multiplies by itself.',
            },
            {
              id: 'opt_2c',
              text: '14',
              text_math_insulated: '14',
              is_correct: false,
              misconception_id: 'misc:math:squaring_instead_of_root',
              distractor_explanation: 'Doubling a single factor adds two sides together; square root requires multiplying the factor by itself.',
            },
          ],
          hints: {
            H1_hook: 'Recall your multiplication tables for equal factors.',
            H2_concept: 'A perfect square is formed by n × n.',
            H3_formula: 'Solve n^2 = 49.',
            H4_step: 'Check odd factors between 5 and 9.',
          },
        },
        {
          id: 'ast:sq:q3',
          objective_id: 'obj:math:c8:sq:01',
          concept_id: 'cpt:math:c8:sq_root',
          question_type: 'mcq',
          prompt: 'If a square tile grid contains 64 unit tiles, how many tiles form each row?',
          prompt_math_insulated: 'If a square tile grid contains 64 unit tiles, how many tiles form each row?',
          options: [
            {
              id: 'opt_3a',
              text: '8 tiles',
              text_math_insulated: '8 tiles',
              is_correct: true,
              distractor_explanation: '',
            },
            {
              id: 'opt_3b',
              text: '32 tiles',
              text_math_insulated: '32 tiles',
              is_correct: false,
              misconception_id: 'misc:math:halving_instead_of_root',
              distractor_explanation: 'Dividing 64 by 2 gives half the tiles, whereas a square grid has an equal number of rows and columns.',
            },
            {
              id: 'opt_3c',
              text: '16 tiles',
              text_math_insulated: '16 tiles',
              is_correct: false,
              misconception_id: 'misc:math:halving_instead_of_root',
              distractor_explanation: 'Dividing 64 by 4 treats 64 as a perimeter rather than the total number of unit squares inside the grid.',
            },
          ],
          hints: {
            H1_hook: 'Every row and column in a square grid has the exact same number of tiles.',
            H2_concept: 'Total tiles = rows × columns = r × r.',
            H3_formula: 'Find r where r^2 = 64.',
            H4_step: 'Count which number times itself equals 64.',
          },
        },
      ],
      capability_requirements: [
        {
          id: 'cap:sim:square_grid:v1',
          purpose: 'Interactive square area manipulative',
          interaction_type: 'slider',
          license_constraint: 'MIT_NATIVE',
          sandbox_required: false,
        },
      ],
      adaptive_policy: {
        max_retries: 2,
        dda_difficulty_step: 1,
        remediation_threshold: 0.6,
        teas_historical_weight: 0.6,
        teas_recent_weight: 0.4,
      },
      learner_agency: {
        self_pacing_allowed: true,
        can_skip_simulation: true,
        hint_request_allowed: true,
        max_hints_per_item: 4,
        preferred_modality: 'multimodal',
      },
      motivation_intent: {
        narrative_frame: 'Architect of Square Gardens',
        xp_reward_warmup: 10,
        xp_reward_deep_dive: 20,
        xp_reward_boss: 30,
        badge_id: '🏆',
        streak_contribution: true,
        celebration_intensity: 'standard',
      },
      accessibility_envelope: {
        min_viewport_width_px: 360,
        min_viewport_height_px: 640,
        target_aspect_ratios: ['16:9', '19.5:9', '20:9'],
        touch_target_min_px: 44,
        primary_language: 'en',
        bilingual_pair: 'hi',
        reading_grade_level: 8,
        screen_reader_compatible: true,
        high_contrast_mode_supported: true,
        reduced_motion_supported: true,
        max_bundle_size_mb: 20,
        offline_first: true,
        cdn_dependencies_allowed: false,
      },
      experience_acceptance_contract: {
        min_objectives_covered: 100,
        min_assessment_items: 3,
        all_misconceptions_linked: true,
        zero_external_requests: true,
        zero_spoilers_in_distractors: true,
        zero_math_lle_collisions: true,
        scroll_height_lte_viewport: true,
        full_event_trace_verifiable: true,
        mastery_threshold_measurable: true,
      },
      compilation_manifest: {
        compiled_at: new Date().toISOString(),
        compiler_version: 'v6.2.0-hardened',
        source_artifacts: ['NCERT_Class8_Ch6'],
        ir_hash: 'sha256:ir_v6_test_hash',
      },
    };

    const irValidation = validateCanonicalIR(sampleIR);
    assert(
      irValidation.valid === true && irValidation.errors.length === 0,
      '5.6 validateCanonicalIR passes valid Canonical IR v1.1.0 without false-positive "is" spoiler errors'
    );

    const compiled = V6Compiler.compile(sampleIR);
    assert(
      compiled.errors.length === 0 && compiled.html.includes('<!DOCTYPE html>') && compiled.html.includes('Skip this activity'),
      '5.7 V6Compiler.compile() generates standalone offline V6 HTML5 bundle with canonical TEAS Bus & Skip activity control'
    );

    // Run BrowserTesterAgent on compiled HTML
    const browserAudit = await runAgent('BrowserTesterAgent', 'Validate compiled V6 HTML', {
      conceptId: 'c8_math_square_roots_v6',
      artifactPayload: compiled.html,
    });
    assert(
      browserAudit.data?.passed === true && browserAudit.data?.offlineVerified === true,
      '5.8 BrowserTesterAgent deterministically verifies offline compliance, >=44px touch targets, and zero blocking alerts'
    );

    // Run qa_ltruth_benchmark_patched.js on compiled V6 HTML file
    const tempHtmlPath = path.join(WORK_DIR, 'compiled_v6_ecosystem_test.html');
    fs.writeFileSync(tempHtmlPath, compiled.html, 'utf8');
    const benchmarkScript = path.resolve(WORK_DIR, '../downloads/qa_ltruth_benchmark_patched.js');
    if (fs.existsSync(benchmarkScript)) {
      const ltruthRes = spawnSync('node', [benchmarkScript, tempHtmlPath], {
        encoding: 'utf8',
      });
      const ltruthPassed =
        ltruthRes.status === 0 &&
        ltruthRes.stdout.includes('[PASSED]') &&
        ltruthRes.stdout.includes('Benchmark Score: 100/100');
      assert(
        ltruthPassed,
        '5.9 V6Compiler output achieves 100/100 [PASSED] on qa_ltruth_benchmark.js (12/12 checks, 0 spoilers, 0 rule violations)'
      );
    }
  }

  const totalElapsedMs = Date.now() - suiteStartMs;
  console.log('\n================================================================================');
  console.log(`VERIFICATION SUMMARY: ${passedTests}/${totalTests} TESTS PASSED in ${totalElapsedMs}ms`);
  console.log('================================================================================');

  if (failedDetails.length > 0) {
    console.error('Failed tests:', failedDetails);
    process.exit(1);
  }
}

runAllTests().catch(err => {
  console.error('Unhandled error in verification suite:', err);
  process.exit(1);
});
