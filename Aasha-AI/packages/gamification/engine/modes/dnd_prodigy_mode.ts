export interface DndProdigyOutcome {
  diceRolled: string;
  rollTotal: number;
  petXpGained: number;
  critical: boolean;
  banner: string;
}

/**
 * Rolls NdM dice deterministically or via Math.random.
 */
export function rollDice(dice: '1d6' | '2d8' | '4d10', rng: () => number = Math.random): number {
  const [countStr, sidesStr] = dice.split('d');
  const count = Number(countStr);
  const sides = Number(sidesStr);
  let total = 0;
  for (let i = 0; i < count; i++) {
    total += Math.floor(rng() * sides) + 1;
  }
  return total;
}

/**
 * D&D / Prodigy Math turn-based RPG resolver.
 */
export function resolveDndProdigyTurn(params: {
  correct: boolean;
  dice: '1d6' | '2d8' | '4d10';
  streak: number;
  rng?: () => number;
}): DndProdigyOutcome {
  if (!params.correct) {
    return {
      diceRolled: params.dice,
      rollTotal: 0,
      petXpGained: 2, // Effort XP, never punish exploration
      critical: false,
      banner: 'SPELL FIZZLED — TRY HINT!'
    };
  }

  const baseRoll = rollDice(params.dice, params.rng);
  const critical = params.streak >= 3;
  const rollTotal = critical ? Math.round(baseRoll * 1.5) : baseRoll;

  return {
    diceRolled: params.dice,
    rollTotal,
    petXpGained: 10 + params.streak * 5,
    critical,
    banner: critical ? `CRITICAL ${params.dice}: ${rollTotal}!` : `CAST ${params.dice}: ${rollTotal}`
  };
}
