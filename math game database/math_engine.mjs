/**
 * Reusable Cleanroom Math Engine (ESM) - All 16 Sub-Modes
 * Pure, zero-dependency problem generator & 0-spoiler validator for AI agents.
 */

export function randInt(min, max) {
  return Math.floor(Math.random() * (max - min + 1)) + min;
}

export function gcd(a, b) {
  return b === 0 ? Math.abs(a) : gcd(b, a % b);
}

export function generateProblem(submodeId, customParams = {}) {
  switch (submodeId) {
    // Module 1: Early Math & Arithmetic
    case 'ten_frame': {
      const target = customParams.target ?? 10;
      const [minF, maxF] = customParams.fixed_range ?? [1, 8];
      const fixed = randInt(minF, maxF);
      return { submodeId, prompt: `${fixed} + ? = ${target}`, fixed, target, answer: target - fixed };
    }
    case 'number_bonds': {
      const [minW, maxW] = customParams.whole_range ?? [6, 20];
      const whole = randInt(minW, maxW);
      const partA = randInt(1, whole - 1);
      return { submodeId, prompt: `${whole} = ${partA} + ?`, whole, partA, answer: whole - partA };
    }
    case 'place_value': {
      const [minT, maxT] = customParams.tens_range ?? [1, 5];
      const [minO, maxO] = customParams.ones_range ?? [1, 9];
      const tens = randInt(minT, maxT), ones = randInt(minO, maxO);
      return { submodeId, prompt: `${tens} tens + ${ones} ones = ?`, tens, ones, answer: tens * 10 + ones };
    }
    case 'timed_drill': {
      const [minOp, maxOp] = customParams.operand_range ?? [1, 12];
      const a = randInt(minOp, maxOp), b = randInt(minOp, maxOp);
      return { submodeId, prompt: `${a} + ${b} = ?`, a, b, answer: a + b };
    }

    // Module 2: Fractions, Decimals & Percentages
    case 'fraction_circle': {
      const [minD, maxD] = customParams.denominator_range ?? [2, 10];
      const den = randInt(minD, maxD), num = randInt(1, den - 1);
      return { submodeId, prompt: `Shade ${num}/${den}`, num, den, answer: num };
    }
    case 'simplify_fraction': {
      const coprimes = [[1,2],[1,3],[2,3],[1,4],[3,4],[2,5],[3,5],[4,5],[5,6],[3,8],[5,8]];
      const [p, q] = coprimes[randInt(0, coprimes.length - 1)];
      const [minK, maxK] = customParams.factor_range ?? [2, 6];
      const k = randInt(minK, maxK);
      return { submodeId, prompt: `Simplify ${p * k}/${q * k}`, num: p * k, den: q * k, answer: { num: p, den: q } };
    }
    case 'decimal_ops': {
      const isAdd = Math.random() > 0.4;
      let a = randInt(...(customParams.a_range ?? [100, 900]));
      let b = randInt(...(customParams.b_range ?? [50, 450]));
      if (!isAdd && b > a) [a, b] = [b, a];
      const ansCents = isAdd ? a + b : a - b;
      return { submodeId, prompt: `${(a/100).toFixed(2)} ${isAdd ? '+' : '-'} ${(b/100).toFixed(2)}`, answer: Number((ansCents / 100).toFixed(2)) };
    }
    case 'frac_dec_pct': {
      const bank = [
        { f:'1/2', d:0.5, p:50 }, { f:'1/4', d:0.25, p:25 }, { f:'3/4', d:0.75, p:75 },
        { f:'1/5', d:0.2, p:20 }, { f:'2/5', d:0.4, p:40 }, { f:'3/5', d:0.6, p:60 },
        { f:'1/10', d:0.1, p:10 }, { f:'7/10', d:0.7, p:70 }, { f:'1/8', d:0.125, p:12.5 }
      ];
      const item = bank[randInt(0, bank.length - 1)];
      return { submodeId, prompt: `Convert ${item.f}`, fraction: item.f, answer: { decimal: item.d, percent: item.p } };
    }

    // Module 3: Geometry, Time & Data/Graphs
    case 'area_perimeter': {
      const w = randInt(...(customParams.w_range ?? [3, 11]));
      const h = randInt(...(customParams.h_range ?? [2, 8]));
      const isArea = Math.random() > 0.45;
      return { submodeId, prompt: `${isArea ? 'Area' : 'Perimeter'} of ${w}x${h} rectangle`, w, h, isArea, answer: isArea ? w * h : 2 * (w + h) };
    }
    case 'pythagoras': {
      const triples = customParams.triples ?? [[3,4,5],[5,12,13],[6,8,10],[8,15,17],[9,12,15]];
      const [a, b, c] = triples[randInt(0, triples.length - 1)];
      const hideC = Math.random() > 0.35;
      return { submodeId, prompt: hideC ? `a=${a}, b=${b}, c=?` : `a=${a}, b=?, c=${c}`, a, b: hideC ? b : null, c: hideC ? null : c, answer: hideC ? c : b };
    }
    case 'analog_clock': {
      const steps = customParams.minute_steps ?? [0, 15, 30, 45];
      const hour = randInt(1, 12), minute = steps[randInt(0, steps.length - 1)];
      return { submodeId, prompt: `Set clock to ${hour}:${String(minute).padStart(2, '0')}`, answer: { hour, minute } };
    }
    case 'line_graph': {
      const cats = customParams.categories ?? ['Mon', 'Tue', 'Wed', 'Thu'];
      const step = customParams.step ?? 5;
      const values = cats.map(() => randInt(2, 9) * step);
      const idx = randInt(0, cats.length - 1);
      return { submodeId, prompt: `Value on ${cats[idx]}?`, categories: cats, values, targetCategory: cats[idx], answer: values[idx] };
    }

    // Module 4: Algebra, Exponents & Functions
    case 'exponents_roots': {
      const isRoot = Math.random() > 0.55;
      if (isRoot) {
        const r = randInt(2, customParams.max_root ?? 15);
        return { submodeId, prompt: `sqrt(${r * r}) = ?`, answer: r };
      }
      const bases = customParams.bases ?? [2, 3, 4, 5, 10];
      const base = bases[randInt(0, bases.length - 1)];
      const exp = randInt(0, customParams.max_exp ?? 4);
      return { submodeId, prompt: `${base}^${exp} = ?`, base, exp, answer: Math.pow(base, exp) };
    }
    case 'linear_eq': {
      const a = randInt(...(customParams.a_range ?? [2, 7]));
      const x = randInt(...(customParams.x_range ?? [-6, 9]));
      const b = randInt(...(customParams.b_range ?? [-9, 9]));
      const c = a * x + b;
      const bStr = b >= 0 ? `+ ${b}` : `- ${Math.abs(b)}`;
      return { submodeId, prompt: `${a}x ${bStr} = ${c}`, a, b, c, answer: x };
    }
    case 'systems_eq': {
      const x = randInt(...(customParams.x_range ?? [1, 12]));
      const y = randInt(...(customParams.y_range ?? [1, 12]));
      return { submodeId, prompt: `x + y = ${x + y}, x - y = ${x - y}`, answer: { x, y } };
    }
    case 'function_eval': {
      const m = randInt(...(customParams.m_range ?? [2, 6]));
      const b = randInt(...(customParams.b_range ?? [-5, 8]));
      const k = randInt(...(customParams.k_range ?? [-3, 6]));
      const bStr = b >= 0 ? `+ ${b}` : `- ${Math.abs(b)}`;
      return { submodeId, prompt: `f(x) = ${m}x ${bStr}; find f(${k})`, answer: m * k + b };
    }

    // Module 5 & Extended Modes (8 additional submodes -> 24 total)
    case 'factor_tree': {
      const composites = [12, 18, 20, 24, 28, 30, 36, 42, 45, 48, 60];
      const n = composites[randInt(0, composites.length - 1)];
      const factors = [];
      let rem = n, d = 2;
      while (rem > 1) { while (rem % d === 0) { factors.push(d); rem /= d; } d++; }
      return { submodeId, prompt: `Prime factorization of ${n}`, n, answer: factors };
    }
    case 'factor_trinomials': {
      const r1 = randInt(1, 6), r2 = randInt(1, 6);
      return { submodeId, prompt: `Factor x^2 + ${r1 + r2}x + ${r1 * r2}`, b: r1 + r2, c: r1 * r2, answer: [r1, r2].sort((a,b)=>a-b) };
    }
    case 'polynomial_eval': {
      const a = randInt(1, 4), b = randInt(-5, 5), c = randInt(-6, 6), x = randInt(-3, 4);
      return { submodeId, prompt: `Evaluate ${a}x^2 + (${b})x + (${c}) at x=${x}`, answer: a*x*x + b*x + c };
    }
    case 'pie_chart': {
      const slices = [25, 35, 15, 25];
      const labels = ['A', 'B', 'C', 'D'];
      const idx = randInt(0, 3);
      return { submodeId, prompt: `What percentage is slice ${labels[idx]}?`, labels, slices, answer: slices[idx] };
    }
    case 'percentage_of': {
      const pcts = [10, 20, 25, 50, 75];
      const p = pcts[randInt(0, pcts.length - 1)];
      const base = randInt(2, 12) * 20;
      return { submodeId, prompt: `${p}% of ${base} = ?`, p, base, answer: (p * base) / 100 };
    }
    case 'find_sign': {
      const ops = ['+','-','*','/'];
      const op = ops[randInt(0, ops.length - 1)];
      const b = randInt(2, 9);
      let a, c;
      if (op === '+') { a = randInt(3, 15); c = a + b; }
      else if (op === '-') { a = b + randInt(3, 15); c = a - b; }
      else if (op === '*') { a = randInt(3, 11); c = a * b; }
      else { const q = randInt(2, 10); a = b * q; c = q; }
      return { submodeId, prompt: `${a} [?] ${b} = ${c}`, a, b, c, answer: op };
    }
    case 'guess_digit': {
      const target = String(randInt(100, 999));
      return { submodeId, prompt: 'Deduce the 3-digit number', answer: target };
    }
    case 'memory_match': {
      const pairs = [['3*4','12'],['1/2','50%'],['2^3','8'],['sqrt(49)','7'],['25%','0.25'],['10-3','7']];
      return { submodeId, prompt: 'Match equivalent pairs', pairs, answer: pairs.length };
    }
    default:
      throw new Error(`Unsupported submodeId: ${submodeId}`);
  }
}

export function validateAnswer(problem, userInput) {
  if (problem.submodeId === 'simplify_fraction') {
    const n = Number(userInput?.num), d = Number(userInput?.den);
    if (!n || !d || d <= 0) return { correct: false, hint: 'Enter both numerator and denominator.' };
    if (n * problem.answer.den !== d * problem.answer.num) return { correct: false, hint: 'Not equivalent. Divide top and bottom by the same number.' };
    if (gcd(n, d) !== 1) return { correct: false, hint: 'Equivalent, but not in lowest terms yet.' };
    return { correct: true, hint: 'Spot on! Lowest terms.' };
  }
  if (problem.submodeId === 'frac_dec_pct') {
    const dOk = Math.abs(Number(userInput?.decimal) - problem.answer.decimal) < 0.001;
    const pOk = Math.abs(Number(userInput?.percent) - problem.answer.percent) < 0.01;
    return { correct: dOk && pOk, hint: dOk && pOk ? 'Correct!' : 'Check your decimal and percentage conversion.' };
  }
  if (problem.submodeId === 'analog_clock') {
    const ok = Number(userInput?.hour) === problem.answer.hour && Number(userInput?.minute) === problem.answer.minute;
    return { correct: ok, hint: ok ? 'Exact match!' : 'Check both hour and minute hands.' };
  }
  if (problem.submodeId === 'systems_eq') {
    const ok = Number(userInput?.x) === problem.answer.x && Number(userInput?.y) === problem.answer.y;
    return { correct: ok, hint: ok ? 'Both x and y are correct!' : 'Add the two equations together to eliminate y first.' };
  }
  const correct = Math.abs(Number(userInput) - problem.answer) < 0.001;
  return { correct, hint: correct ? 'Correct!' : 'Check your steps and try again.' };
}

