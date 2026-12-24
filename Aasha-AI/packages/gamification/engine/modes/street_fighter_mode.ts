export interface StreetFighterOutcome {
  damage: number;
  comboMultiplier: number;
  vfx: 'slash_light' | 'fireball_med' | 'ultimate_nova';
  hitStopMs: number;
  banner?: string;
}

/**
 * Street Fighter / Arcade mode resolver.
 * Speed + streak determine combo multipliers and elemental VFX.
 */
export function resolveStreetFighterTurn(params: {
  correct: boolean;
  streak: number;
  responseTimeMs: number;
  baseWeight: number;
}): StreetFighterOutcome {
  if (!params.correct) {
    return {
      damage: 0,
      comboMultiplier: 1.0,
      vfx: 'slash_light',
      hitStopMs: 0,
      banner: 'GUARD!'
    };
  }

  const speedBonus = params.responseTimeMs <= 4000 ? 0.5 : 0;
  const comboMultiplier = Math.min(3.0, 1.0 + params.streak * 0.25 + speedBonus);
  const damage = Math.round(18 * params.baseWeight * comboMultiplier);
  const vfx =
    comboMultiplier >= 2.5 ? 'ultimate_nova' : comboMultiplier >= 1.5 ? 'fireball_med' : 'slash_light';

  return {
    damage,
    comboMultiplier,
    vfx,
    hitStopMs: comboMultiplier >= 2.0 ? 90 : 45,
    banner: params.streak >= 3 ? `${params.streak}x COMBO!` : undefined
  };
}
