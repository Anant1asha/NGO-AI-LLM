import test from 'node:test';
import assert from 'node:assert/strict';
import { buildArenaHtml } from '../engine/aasha_arena_core.ts';
import { compileArenaBundle } from '../engine/arena_bundle_compiler.ts';

test('Phase 1 buildArenaHtml generates 100dvh articulated Canvas 2D engine with zero external URLs', () => {
  const html = buildArenaHtml({
    title: 'Mensuration Arena',
    subject: 'Mathematics',
    grade: 8,
    bossName: 'Area Boss',
    questions: [
      { id: 'q1', q: 'Area of rectangle?', o: ['l x b', '2(l+b)'], a: 0, w: 'Length times breadth.' }
    ],
    cards: [{ c: 'Plane', q: 'Area of square?', a: 's^2' }]
  });

  assert.ok(html.includes('100dvh'));
  assert.ok(html.includes('drawFighter'));
  assert.ok(html.includes('qpanel'));
  assert.ok(html.includes('Learn Cards'));
  assert.equal(/https?:\/\//i.test(html), false);
});

test('Phase 3/4 compileArenaBundle fuses encounter, asset vault, credits, and HTML5 output', () => {
  const res = compileArenaBundle({
    chapterId: 'ch10-trig',
    title: 'Trigonometry Arena',
    subject: 'Mathematics',
    grade: 10,
    questions: [
      {
        id: 'q1',
        prompt: 'sin 30 deg = ?',
        difficulty: 'easy',
        options: [
          { id: 'a', text: '1/2', isCorrect: true, m: '' },
          { id: 'b', text: '1', isCorrect: false, m: 'Check the 0, 1, 2, 3, 4 square-root table.' }
        ],
        hints: ['H1', 'H2', 'H3', 'H4']
      }
    ],
    cards: [{ c: 'Trig', q: 'sin^2 + cos^2 = ?', a: '1' }],
    assets: [
      {
        id: 'slash_vfx',
        kind: 'vfx',
        mime: 'image/png',
        base64: Buffer.from('vfx-bytes').toString('base64'),
        credit: { id: 'open-rpgfxs', name: 'OPEN-RPGFXS', license: 'CC0', author: 'vetyj2' }
      }
    ]
  });

  assert.equal(res.encounter.defaultMode, 'street_fighter');
  assert.equal(res.zero_external_urls, true);
  assert.equal(res.vault.credits[0].license, 'CC0');
  assert.ok(res.byteLength > 0 && res.byteLength <= 15_728_640);
});
