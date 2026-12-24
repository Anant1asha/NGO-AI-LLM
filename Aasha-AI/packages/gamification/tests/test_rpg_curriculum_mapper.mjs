import test from 'node:test';
import assert from 'node:assert/strict';
import {
  buildBossEncounter,
  selectDefaultModeForGrade,
  resolveElementalWeakness
} from '../harvest/rpg_curriculum_mapper.ts';
import { packChapterAssetVault, DEFAULT_ATLAS_BUDGET_BYTES } from '../harvest/asset_atlas_packer.mjs';
import { resolveStreetFighterTurn } from '../engine/modes/street_fighter_mode.ts';
import { resolveDndProdigyTurn } from '../engine/modes/dnd_prodigy_mode.ts';
import { resolveKhanKidsTurn } from '../engine/modes/khan_kids_mode.ts';
import { computeTeasMastery } from '../engine/aasha_game_arena.ts';

test('selectDefaultModeForGrade maps grades 1-3, 4-7, 8-12 accurately', () => {
  assert.equal(selectDefaultModeForGrade(2), 'khan_kids');
  assert.equal(selectDefaultModeForGrade(5), 'dnd_prodigy');
  assert.equal(selectDefaultModeForGrade(10), 'street_fighter');
});

test('buildBossEncounter maps difficulty tiers to 1d6/2d8/4d10 and preserves 0-spoiler options', () => {
  const encounter = buildBossEncounter({
    chapterId: 'ch08-fractions',
    subject: 'Mathematics',
    grade: 6,
    questions: [
      {
        id: 'q1',
        prompt: 'What is 1/2 + 1/4?',
        difficulty: 'easy',
        options: [
          { id: 'a', text: '3/4', isCorrect: true, m: '' },
          { id: 'b', text: '2/6', isCorrect: false, m: 'Remember to find a common denominator before adding.' }
        ],
        hints: ['H1', 'H2', 'H3', 'H4']
      },
      {
        id: 'q2',
        prompt: 'Solve 3x = 15',
        difficulty: 'hard',
        options: [
          { id: 'a', text: '5', isCorrect: true, m: '' },
          { id: 'b', text: '45', isCorrect: false, m: 'Check whether you need to divide or multiply.' }
        ],
        hints: ['H1', 'H2', 'H3', 'H4']
      }
    ]
  });

  assert.equal(encounter.defaultMode, 'dnd_prodigy');
  assert.equal(encounter.elementalWeakness, 'arcane');
  assert.equal(encounter.questions[0].rpg.dice, '1d6');
  assert.equal(encounter.questions[1].rpg.dice, '4d10');
  assert.equal(encounter.questions[0].options[1].m.includes('3/4'), false);
});

test('packChapterAssetVault enforces <= 2.5 MiB budget, zero external URLs, and automatic credits', () => {
  const sampleBase64 = Buffer.from('aasha-sprite-bytes').toString('base64');
  const vault = packChapterAssetVault({
    chapterId: 'ch08',
    assets: [
      {
        id: 'hero_idle',
        kind: 'sprite',
        mime: 'image/png',
        base64: sampleBase64,
        frames: 4,
        credit: { id: 'som', name: 'Spell of Mastery', license: 'CC-BY-4.0', author: 'Community' }
      }
    ]
  });

  assert.equal(vault.zero_external_urls, true);
  assert.ok(vault.totalBytes <= DEFAULT_ATLAS_BUDGET_BYTES);
  assert.equal(vault.credits.length, 1);
  assert.equal(vault.credits[0].license, 'CC-BY-4.0');

  assert.throws(() => {
    packChapterAssetVault({
      chapterId: 'ch08',
      assets: [{ id: 'bad', kind: 'sprite', mime: 'image/png', base64: 'https://evil.example/a.png' }]
    });
  }, /External URL prohibited/);
});

test('All 3 game modes and TEAS mastery M = 0.6*H + 0.4*R compute cleanly', () => {
  const sf = resolveStreetFighterTurn({ correct: true, streak: 3, responseTimeMs: 2500, baseWeight: 1.5 });
  assert.ok(sf.damage > 0);
  assert.equal(sf.comboMultiplier, 2.25);

  const dnd = resolveDndProdigyTurn({ correct: true, dice: '2d8', streak: 3, rng: () => 0.5 });
  assert.ok(dnd.rollTotal > 0);
  assert.equal(dnd.critical, true);

  const kk = resolveKhanKidsTurn({ correct: true, starsPerQuestion: 3, totalStars: 2 });
  assert.equal(kk.starsEarned, 3);
  assert.equal(kk.stickerUnlocked, true);

  const m = computeTeasMastery(8, 10, 2, 4);
  assert.ok(m > 0 && m <= 1);
  assert.equal(resolveElementalWeakness('Physics'), 'force');
});
