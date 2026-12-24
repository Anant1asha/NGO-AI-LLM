/**
 * RPG & Curriculum Mapper
 * Fuses dnd5-srd / dnd-data / PokeAPI-style progression with MathFish / DeepMind / Omarchy
 * curriculum items while preserving 0-spoiler misconceptions and bilingual EN/HI strings.
 */

export type GameMode = 'khan_kids' | 'dnd_prodigy' | 'street_fighter';
export type DifficultyTier = 'easy' | 'medium' | 'hard';

export interface AssessmentOption {
  id: string;
  text: string;
  isCorrect: boolean;
  /** 0-spoiler misconception clue */
  m: string;
}

export interface CurriculumQuestion {
  id: string;
  prompt: string;
  promptHi?: string;
  difficulty: DifficultyTier;
  standardCode?: string;
  options: AssessmentOption[];
  hints: [string, string, string, string];
}

export interface RpgAttackSpec {
  dice: '1d6' | '2d8' | '4d10';
  spellLevel: 1 | 2 | 4;
  comboWeight: number;
  stars: 1 | 2 | 3;
  vfxId: 'slash_light' | 'fireball_med' | 'ultimate_nova';
}

export interface BossEncounter {
  bossId: string;
  name: string;
  maxHp: number;
  elementalWeakness: 'arcane' | 'force' | 'nature' | 'fire';
  defaultMode: GameMode;
  questions: Array<CurriculumQuestion & { rpg: RpgAttackSpec }>;
}

const DIFFICULTY_MAP: Record<DifficultyTier, RpgAttackSpec> = {
  easy: { dice: '1d6', spellLevel: 1, comboWeight: 1.0, stars: 1, vfxId: 'slash_light' },
  medium: { dice: '2d8', spellLevel: 2, comboWeight: 1.5, stars: 2, vfxId: 'fireball_med' },
  hard: { dice: '4d10', spellLevel: 4, comboWeight: 2.5, stars: 3, vfxId: 'ultimate_nova' }
};

/**
 * Auto-selects default game mode from grade level (with manual override supported at runtime).
 * Grade 1-3 -> khan_kids | Grade 4-7 -> dnd_prodigy | Grade 8-12 -> street_fighter
 */
export function selectDefaultModeForGrade(grade: number): GameMode {
  if (grade <= 3) return 'khan_kids';
  if (grade <= 7) return 'dnd_prodigy';
  return 'street_fighter';
}

/**
 * Maps subject/topic to a dnd5-srd elemental weakness.
 */
export function resolveElementalWeakness(subject: string): BossEncounter['elementalWeakness'] {
  const s = subject.toLowerCase();
  if (s.includes('math') || s.includes('algebra')) return 'arcane';
  if (s.includes('phys') || s.includes('geom')) return 'force';
  if (s.includes('bio') || s.includes('env') || s.includes('sci')) return 'nature';
  return 'fire';
}

/**
 * Maps a chapter's curriculum questions into a unified BossEncounter.
 */
export function buildBossEncounter(params: {
  chapterId: string;
  subject: string;
  grade: number;
  bossName?: string;
  questions: CurriculumQuestion[];
}): BossEncounter {
  const mappedQuestions = params.questions.map((q) => ({
    ...q,
    rpg: DIFFICULTY_MAP[q.difficulty] || DIFFICULTY_MAP.easy
  }));

  const baseHp = Math.max(60, mappedQuestions.length * 25);

  return {
    bossId: `boss_${params.chapterId}`,
    name: params.bossName || `${params.subject} Guardian`,
    maxHp: baseHp,
    elementalWeakness: resolveElementalWeakness(params.subject),
    defaultMode: selectDefaultModeForGrade(params.grade),
    questions: mappedQuestions
  };
}
