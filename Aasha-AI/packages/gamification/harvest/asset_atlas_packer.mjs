import fs from 'node:fs';
import path from 'node:path';

export const DEFAULT_ATLAS_BUDGET_BYTES = 2_621_440; // 2.5 MiB

/**
 * @typedef {Object} CreditEntry
 * @property {string} id
 * @property {string} name
 * @property {string} license
 * @property {string} author
 */

/**
 * @typedef {Object} PackedAsset
 * @property {string} id
 * @property {'sprite'|'vfx'|'sfx'} kind
 * @property {string} mime
 * @property {string} dataUri
 * @property {number} bytes
 * @property {number} [frames]
 */

/**
 * Builds an offline-safe ChapterAssetVault with automatic license credits
 * and strict <= 2.5 MiB budget enforcement.
 *
 * @param {Object} opts
 * @param {string} opts.chapterId
 * @param {Array<{id: string, kind: 'sprite'|'vfx'|'sfx', mime: string, base64: string, frames?: number, credit?: CreditEntry}>} opts.assets
 * @param {number} [opts.budgetBytes]
 * @returns {{ chapterId: string, zero_external_urls: true, totalBytes: number, assets: Record<string, PackedAsset>, credits: CreditEntry[] }}
 */
export function packChapterAssetVault({ chapterId, assets, budgetBytes = DEFAULT_ATLAS_BUDGET_BYTES }) {
  /** @type {Record<string, PackedAsset>} */
  const packed = {};
  /** @type {Map<string, CreditEntry>} */
  const creditMap = new Map();
  let totalBytes = 0;

  for (const item of assets) {
    if (!item || !item.id || !item.base64) continue;
    if (/^https?:\/\//i.test(item.base64)) {
      throw new Error(`External URL prohibited in offline vault: ${item.id}`);
    }

    const byteLen = Buffer.byteLength(item.base64, 'base64');
    if (totalBytes + byteLen > budgetBytes) {
      break;
    }

    totalBytes += byteLen;
    packed[item.id] = {
      id: item.id,
      kind: item.kind,
      mime: item.mime,
      dataUri: `data:${item.mime};base64,${item.base64}`,
      bytes: byteLen,
      ...(item.frames ? { frames: item.frames } : {})
    };

    if (item.credit && item.credit.id) {
      creditMap.set(item.credit.id, item.credit);
    }
  }

  return {
    chapterId,
    zero_external_urls: true,
    totalBytes,
    assets: packed,
    credits: Array.from(creditMap.values())
  };
}

/**
 * Loads an OPEN-RPGFXS style asset-index.json from disk if present.
 * @param {string} indexPath
 */
export function loadAssetIndex(indexPath) {
  if (!fs.existsSync(indexPath)) {
    return { sprites: [], vfx: [], sfx: [] };
  }
  const raw = fs.readFileSync(path.resolve(indexPath), 'utf8');
  return JSON.parse(raw);
}
