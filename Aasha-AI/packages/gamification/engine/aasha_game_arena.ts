import type { BossEncounter, GameMode } from '../harvest/rpg_curriculum_mapper.ts';
import { resolveStreetFighterTurn } from './modes/street_fighter_mode.ts';
import { resolveDndProdigyTurn } from './modes/dnd_prodigy_mode.ts';
import { resolveKhanKidsTurn } from './modes/khan_kids_mode.ts';

export interface ArenaTelemetry {
  masteryScore: number; // M = 0.6 * H + 0.4 * R
  hintsUsed: number;
  correctCount: number;
  totalAttempts: number;
  streak: number;
  stars: number;
  petXp: number;
}

/**
 * Computes TEAS mastery M = 0.6 * H + 0.4 * R
 * where H = accuracy/hint-free ratio and R = retention/streak stability.
 */
export function computeTeasMastery(correct: number, total: number, hintsUsed: number, maxStreak: number): number {
  if (total <= 0) return 0;
  const rawAcc = correct / total;
  const hintPenalty = Math.min(0.4, hintsUsed * 0.05);
  const H = Math.max(0, rawAcc - hintPenalty);
  const R = Math.min(1, maxStreak / Math.max(1, total));
  return Number((0.6 * H + 0.4 * R).toFixed(3));
}

/**
 * Generates the self-contained HTML/CSS/JS snippet for <aasha-game-arena>
 * to be embedded in offline HTML5 chapter books (<= 44x44px touch targets, 60 FPS Canvas 2D).
 */
export function getArenaWebComponentScript(encounter?: BossEncounter): string {
  const initialMode: GameMode = encounter?.defaultMode || 'dnd_prodigy';
  return `
(function() {
  if (typeof HTMLElement === 'undefined' || typeof customElements === 'undefined') return;
  if (customElements.get('aasha-game-arena')) return;

  class AashaGameArena extends HTMLElement {
    constructor() {
      super();
      this.mode = this.getAttribute('data-mode') || '${initialMode}';
      this.streak = 0;
      this.stars = 0;
      this.petXp = 0;
      this.bossHp = 100;
      this.maxBossHp = 100;
      this.rafId = 0;
      this.shakeFrames = 0;
      this.particles = [];
    }

    connectedCallback() {
      this.innerHTML = \`
        <div class="aasha-arena-shell" style="font-family:system-ui,sans-serif;background:#0f172a;color:#f8fafc;border-radius:16px;padding:12px;border:1px solid #334155;">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px;">
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
              <button type="button" data-arena-mode="khan_kids" style="min-height:44px;min-width:44px;padding:8px 12px;border-radius:10px;border:1px solid #475569;background:#1e293b;color:#fff;cursor:pointer;">Khan Kids</button>
              <button type="button" data-arena-mode="dnd_prodigy" style="min-height:44px;min-width:44px;padding:8px 12px;border-radius:10px;border:1px solid #475569;background:#1e293b;color:#fff;cursor:pointer;">D&D / Prodigy</button>
              <button type="button" data-arena-mode="street_fighter" style="min-height:44px;min-width:44px;padding:8px 12px;border-radius:10px;border:1px solid #475569;background:#1e293b;color:#fff;cursor:pointer;">Street Fighter</button>
            </div>
            <button type="button" data-arena-credits style="min-height:44px;min-width:44px;padding:8px 12px;border-radius:10px;border:1px solid #475569;background:#0f172a;color:#94a3b8;cursor:pointer;">Credits</button>
          </div>
          <canvas width="640" height="220" style="width:100%;height:auto;border-radius:12px;background:#020617;display:block;"></canvas>
          <div data-arena-hud style="margin-top:8px;font-size:14px;color:#cbd5e1;display:flex;justify-content:space-between;">
            <span>Mode: <strong data-arena-mode-label>\${this.mode}</strong></span>
            <span>Streak: <strong data-arena-streak>0</strong> | Stars: <strong data-arena-stars>0</strong></span>
          </div>
        </div>
      \`;

      this.canvas = this.querySelector('canvas');
      this.ctx = this.canvas ? this.canvas.getContext('2d') : null;

      this.querySelectorAll('[data-arena-mode]').forEach((btn) => {
        btn.addEventListener('click', () => {
          this.mode = btn.getAttribute('data-arena-mode') || 'dnd_prodigy';
          const lbl = this.querySelector('[data-arena-mode-label]');
          if (lbl) lbl.textContent = this.mode;
        });
      });

      const creditsBtn = this.querySelector('[data-arena-credits]');
      if (creditsBtn) {
        creditsBtn.addEventListener('click', () => {
          this.dispatchEvent(new CustomEvent('aasha:show-credits', { bubbles: true }));
        });
      }

      this.startLoop();
    }

    disconnectedCallback() {
      if (this.rafId) cancelAnimationFrame(this.rafId);
    }

    triggerHit(damage, color) {
      this.bossHp = Math.max(0, this.bossHp - damage);
      this.shakeFrames = 10;
      for (let i = 0; i < 14; i++) {
        this.particles.push({
          x: 470, y: 110,
          vx: (Math.random() - 0.5) * 6,
          vy: (Math.random() - 0.5) * 6,
          life: 24,
          color: color || '#38bdf8'
        });
      }
    }

    startLoop() {
      const tick = () => {
        if (this.ctx && this.canvas) {
          const ctx = this.ctx;
          const w = this.canvas.width;
          const h = this.canvas.height;
          ctx.clearRect(0, 0, w, h);

          ctx.save();
          if (this.shakeFrames > 0) {
            ctx.translate((Math.random() - 0.5) * 8, (Math.random() - 0.5) * 8);
            this.shakeFrames--;
          }

          // Hero & Boss placeholders (replaced by packed sprite atlas when loaded)
          ctx.fillStyle = '#38bdf8';
          ctx.fillRect(110, 80, 56, 76);
          ctx.fillStyle = '#f43f5e';
          ctx.fillRect(450, 68, 72, 88);

          // Boss HP bar
          ctx.fillStyle = '#1e293b';
          ctx.fillRect(410, 32, 160, 14);
          ctx.fillStyle = '#22c55e';
          ctx.fillRect(410, 32, 160 * (this.bossHp / this.maxBossHp), 14);

          // Particles
          for (let i = this.particles.length - 1; i >= 0; i--) {
            const p = this.particles[i];
            p.x += p.vx;
            p.y += p.vy;
            p.life--;
            ctx.fillStyle = p.color;
            ctx.fillRect(p.x, p.y, 6, 6);
            if (p.life <= 0) this.particles.splice(i, 1);
          }

          ctx.restore();
        }
        this.rafId = requestAnimationFrame(tick);
      };
      this.rafId = requestAnimationFrame(tick);
    }
  }

  customElements.define('aasha-game-arena', AashaGameArena);
})();
`;
}

export { resolveStreetFighterTurn, resolveDndProdigyTurn, resolveKhanKidsTurn };
