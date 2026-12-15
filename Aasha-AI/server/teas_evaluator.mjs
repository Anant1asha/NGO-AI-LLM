export const TEAS_EVALUATION_VERSION = 'teas-eval-v1.0.0';

export function validateQuestionContract(question = {}) {
  if (!question || typeof question !== 'object') {
    return { valid: false, error: 'INVALID_QUESTION_OBJECT', expectedResponse: null };
  }
  const opts = Array.isArray(question.options)
    ? question.options
    : Array.isArray(question.opts)
      ? question.opts
      : null;

  if (!opts || opts.length < 2) {
    return { valid: false, error: 'INSUFFICIENT_OPTIONS', expectedResponse: null };
  }

  const explicitCorrect = question.correct_answer !== undefined && question.correct_answer !== null
    ? String(question.correct_answer).trim()
    : null;

  const flaggedCorrect = opts.filter((o) => o && o.c === true);
  if (flaggedCorrect.length > 1) {
    return { valid: false, error: 'AMBIGUOUS_CORRECT_ANSWER', expectedResponse: null };
  }

  if (flaggedCorrect.length === 1) {
    const ansText = String(flaggedCorrect[0].t ?? flaggedCorrect[0].id ?? flaggedCorrect[0].value ?? '').trim();
    if (!ansText) {
      return { valid: false, error: 'EMPTY_CORRECT_ANSWER', expectedResponse: null };
    }
    if (explicitCorrect && explicitCorrect !== ansText) {
      return { valid: false, error: 'CORRECT_ANSWER_MISMATCH', expectedResponse: null };
    }
    return { valid: true, error: null, expectedResponse: ansText };
  }

  if (explicitCorrect) {
    const matched = opts.find((o) => {
      if (typeof o === 'string') return o.trim() === explicitCorrect;
      const val = String(o?.t ?? o?.id ?? o?.value ?? '').trim();
      return val === explicitCorrect;
    });
    if (!matched) {
      return { valid: false, error: 'CORRECT_ANSWER_NOT_IN_OPTIONS', expectedResponse: null };
    }
    return { valid: true, error: null, expectedResponse: explicitCorrect };
  }

  return { valid: false, error: 'MISSING_CORRECT_ANSWER', expectedResponse: null };
}

export function evaluateAttemptWithAnswerKey({ question, selectedResponse = '' }) {
  const validation = validateQuestionContract(question);
  if (!validation.valid) {
    return {
      valid: false,
      error: validation.error,
      isCorrect: false,
      scorePct: 0,
      expectedResponse: null,
      misconceptionId: null,
      evaluationResult: 'INVALID_QUESTION',
    };
  }

  const selected = String(selectedResponse ?? '').trim();
  const expected = validation.expectedResponse;
  const isCorrect = selected.length > 0 && selected === expected;

  let misconceptionId = null;
  if (!isCorrect && selected.length > 0) {
    const opts = Array.isArray(question.options) ? question.options : question.opts || [];
    const chosenOpt = opts.find((o) => {
      if (typeof o === 'string') return o.trim() === selected;
      return String(o?.t ?? o?.id ?? o?.value ?? '').trim() === selected;
    });
    if (chosenOpt && typeof chosenOpt === 'object') {
      misconceptionId = chosenOpt.misconception_id || chosenOpt.misconceptionId || (chosenOpt.m ? 'MISCONCEPTION_DISTRACTOR' : null);
    }
  }

  return {
    valid: true,
    error: null,
    isCorrect,
    scorePct: isCorrect ? 100 : 0,
    expectedResponse: expected,
    misconceptionId,
    evaluationResult: isCorrect ? 'CORRECT' : 'INCORRECT',
  };
}

export function computeTeasMastery(scoresAsc = [], recentWindow = 3) {
  if (!Array.isArray(scoresAsc) || scoresAsc.length === 0) {
    return { H: 0, R: 0, M: 0, passed: false, count: 0 };
  }
  const clean = scoresAsc.map((s) => Math.max(0, Math.min(100, Number(s) || 0)));
  const win = Math.max(1, Number(recentWindow) || 3);
  const splitIdx = Math.max(0, clean.length - win);
  const recentSlice = clean.slice(splitIdx);
  const histSlice = clean.slice(0, splitIdx);

  const avg = (arr) => arr.reduce((sum, v) => sum + v, 0) / arr.length;
  const R = avg(recentSlice);
  const H = histSlice.length > 0 ? avg(histSlice) : R;
  const M = Math.round((0.6 * H + 0.4 * R) * 10) / 10;

  return {
    H: Math.round(H * 10) / 10,
    R: Math.round(R * 10) / 10,
    M,
    passed: M >= 60,
    count: clean.length,
  };
}

export function buildCanonicalTeasEvent(ev = {}, studentId = '', evaluated = null, nowIso = new Date().toISOString()) {
  const scorePct = evaluated ? evaluated.scorePct : Math.max(0, Math.min(100, Number(ev.score ?? 0)));
  return {
    student_id: String(studentId || ev.student_id || 'unknown'),
    session_id: String(ev.session_id || ev.sessionId || `sess_${studentId || 'local'}`),
    chapter_id: String(ev.chapter_id || ev.chapterId || 'unknown'),
    tln_id: String(ev.tln_id || ev.tlnId || `${ev.chapterId || 'unknown'}:v1`),
    atomic_node_id: String(ev.atomic_node_id || ev.nodeId || 'final_mastery'),
    question_id: ev.question_id || ev.questionId || null,
    assessment_id: ev.assessment_id || ev.assessmentId || null,
    attempt_id: ev.attempt_id || ev.attemptId || ev.id || null,
    selected_response: ev.selected_response ?? ev.selectedResponse ?? null,
    expected_response: evaluated?.expectedResponse ?? ev.expected_response ?? ev.expectedResponse ?? null,
    evaluation_result: evaluated?.evaluationResult ?? ev.evaluation_result ?? (scorePct >= 60 ? 'PASS' : 'FAIL'),
    misconception_id: evaluated?.misconceptionId ?? ev.misconception_id ?? ev.misconceptionId ?? null,
    hint_used: ev.hint_used ? 1 : 0,
    time_spent: Number(ev.time_spent ?? ev.timeSpent ?? 0) || 0,
    evidence_timestamp: String(ev.evidence_timestamp || ev.timestamp || nowIso),
    teas_evaluation_version: TEAS_EVALUATION_VERSION,
    score: scorePct,
  };
}

export function computeFourDimensionProfile(events = [], minEvidenceForMastery = 2) {
  const list = Array.isArray(events) ? events : [];
  const totalTime = list.reduce((s, e) => s + (Number(e?.time_spent ?? e?.timeSpent ?? 0) || 0), 0);
  const hintsUsed = list.filter((e) => Boolean(e?.hint_used ?? e?.hintUsed)).length;
  const engagement = {
    attempts_count: list.length,
    total_time_spent_sec: Math.round(totalTime * 10) / 10,
    hints_used_count: hintsUsed,
    participated: list.length > 0,
  };

  const scores = list.map((e) => Math.max(0, Math.min(100, Number(e?.score ?? 0))));
  const correctCount = list.filter((e) => {
    const res = String(e?.evaluation_result || '').toUpperCase();
    return res === 'CORRECT' || res === 'PASS' || Number(e?.score ?? 0) >= 60;
  }).length;
  const performance = {
    scored_count: scores.length,
    correct_count: correctCount,
    avg_score_pct: scores.length ? Math.round((scores.reduce((a, b) => a + b, 0) / scores.length) * 10) / 10 : 0,
  };

  const independentCorrect = list.filter((e) => {
    const noHint = !Boolean(e?.hint_used ?? e?.hintUsed);
    const res = String(e?.evaluation_result || '').toUpperCase();
    const ok = res === 'CORRECT' || res === 'PASS' || Number(e?.score ?? 0) >= 60;
    return noHint && ok;
  }).length;
  const understanding = {
    independent_correct_count: independentCorrect,
    understanding_pct: list.length ? Math.round((independentCorrect / list.length) * 1000) / 10 : 0,
  };

  const mRes = computeTeasMastery(scores);
  const sufficientEvidence = list.length >= minEvidenceForMastery;
  const mastery = {
    ...mRes,
    sufficient_evidence: sufficientEvidence,
    certified: Boolean(mRes.passed && sufficientEvidence),
  };

  return { engagement, performance, understanding, mastery };
}
