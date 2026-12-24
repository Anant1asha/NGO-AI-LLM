export interface KhanKidsOutcome {
  starsEarned: number;
  stickerUnlocked: boolean;
  encouragement: string;
  encouragementHi: string;
}

/**
 * Khan Academy Kids mode resolver.
 * Zero timers, zero HP loss, low-stress star & pet sticker rewards.
 */
export function resolveKhanKidsTurn(params: {
  correct: boolean;
  starsPerQuestion: 1 | 2 | 3;
  totalStars: number;
}): KhanKidsOutcome {
  if (!params.correct) {
    return {
      starsEarned: 0,
      stickerUnlocked: false,
      encouragement: 'Good try! Let us look at a helpful clue together.',
      encouragementHi: 'अच्छा प्रयास! आइए साथ में एक संकेत देखें।'
    };
  }

  const newTotal = params.totalStars + params.starsPerQuestion;
  const stickerUnlocked = newTotal % 5 === 0;

  return {
    starsEarned: params.starsPerQuestion,
    stickerUnlocked,
    encouragement: stickerUnlocked ? 'Amazing! You unlocked a new Pet Sticker!' : 'Awesome job! You earned stars!',
    encouragementHi: stickerUnlocked ? 'बहुत बढ़िया! आपको एक नया पेट स्टिकर मिला!' : 'शाबाश! आपको सितारे मिले!'
  };
}
