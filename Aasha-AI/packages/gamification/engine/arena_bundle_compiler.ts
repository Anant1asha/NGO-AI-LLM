import { packChapterAssetVault, DEFAULT_ATLAS_BUDGET_BYTES } from '../harvest/asset_atlas_packer.mjs';
import { buildBossEncounter, type CurriculumQuestion } from '../harvest/rpg_curriculum_mapper.ts';
import { buildArenaHtml, type ArenaLearnCard } from './aasha_arena_core.ts';

export interface CompileArenaBundleInput {
  chapterId: string;
  title: string;
  subject: string;
  grade: number;
  bossName?: string;
  questions: CurriculumQuestion[];
  cards: ArenaLearnCard[];
  assets?: Array<{
    id: string;
    kind: 'sprite' | 'vfx' | 'sfx';
    mime: string;
    base64: string;
    frames?: number;
    credit?: { id: string; name: string; license: string; author: string };
  }>;
  dictionary?: Record<string, [string, string]>;
}

/**
 * Compiles a complete, offline-safe, asset-packed HTML5 Arena bundle
 * with automatic license credits and <= 2.5 MiB asset vault ceiling.
 */
export function compileArenaBundle(input: CompileArenaBundleInput) {
  const encounter = buildBossEncounter({
    chapterId: input.chapterId,
    subject: input.subject,
    grade: input.grade,
    bossName: input.bossName,
    questions: input.questions
  });

  const vault = packChapterAssetVault({
    chapterId: input.chapterId,
    assets: input.assets || [],
    budgetBytes: DEFAULT_ATLAS_BUDGET_BYTES
  });

  const html = buildArenaHtml({
    title: input.title,
    subject: input.subject,
    grade: input.grade,
    bossName: encounter.name,
    mode: encounter.defaultMode,
    questions: encounter.questions.map((q) => ({
      id: q.id,
      q: q.prompt,
      o: q.options.map((opt) => opt.text),
      a: Math.max(0, q.options.findIndex((opt) => opt.isCorrect)),
      w: q.options.find((opt) => !opt.isCorrect)?.m || q.hints[0],
      difficulty: q.difficulty
    })),
    cards: input.cards,
    dictionary: input.dictionary
  });

  return {
    chapterId: input.chapterId,
    encounter,
    vault,
    html,
    byteLength: Buffer.byteLength(html, 'utf8'),
    zero_external_urls: !/https?:\/\//i.test(html) && vault.zero_external_urls
  };
}
