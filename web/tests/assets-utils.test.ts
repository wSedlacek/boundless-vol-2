import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, test } from 'bun:test';
import { BASE, esc, getSpriteNetworkUrl, ITEM_ICONS, replaceUiEmojis } from '../src/lib/assets';
import pickups from '../src/lib/profile/johto-pickups.json';
import { loadProfileData } from './fixtures';
import { normalizeKey } from '../src/lib/text-utils';

describe('normalizeKey', () => {
  test('strips diacritics, spaces, and punctuation into lowercase ASCII keys', () => {
    expect(normalizeKey('Poké Ball')).toBe('pokeball');
    expect(normalizeKey('Flabébé')).toBe('flabebe');
    expect(normalizeKey('Pokémon')).toBe('pokemon');
    expect(normalizeKey("Farfetch'd")).toBe('farfetchd');
    expect(normalizeKey('Mr. Mime')).toBe('mrmime');
    expect(normalizeKey('Porygon-Z')).toBe('porygonz');
    expect(normalizeKey('Type: Null')).toBe('typenull');
    expect(normalizeKey('Nidoran♀')).toBe('nidoran');
    expect(normalizeKey('TM 01 - Hone Claws!')).toBe('tm01honeclaws');
  });

  test('normalizes precomposed and decomposed unicode accents identically', () => {
    expect(normalizeKey('Poke\u0301 Ball')).toBe(normalizeKey('Poké Ball'));
    expect(normalizeKey('Flabe\u0301be\u0301')).toBe('flabebe');
  });

  test('returns empty string for empty, punctuation-only, and nullish inputs', () => {
    expect(normalizeKey('')).toBe('');
    expect(normalizeKey('   --- !@#  ')).toBe('');
    expect(normalizeKey(null)).toBe('');
    expect(normalizeKey(undefined)).toBe('');
  });
});

describe('esc', () => {
  test('escapes all five HTML special characters including single quotes', () => {
    expect(esc('&')).toBe('&amp;');
    expect(esc('<')).toBe('&lt;');
    expect(esc('>')).toBe('&gt;');
    expect(esc('"')).toBe('&quot;');
    expect(esc("'")).toBe('&#39;');
    expect(esc(`<a href="x?a=1&b='2'">`)).toBe('&lt;a href=&quot;x?a=1&amp;b=&#39;2&#39;&quot;&gt;');
  });

  test('returns safe plain strings unchanged and stringifies primitives and nullish values', () => {
    expect(esc('Aspertia City Route 19')).toBe('Aspertia City Route 19');
    expect(esc('Poké Ball · Lv. 50')).toBe('Poké Ball · Lv. 50');
    expect(esc(42)).toBe('42');
    expect(esc(true)).toBe('true');
    expect(esc(false)).toBe('false');
    expect(esc(null)).toBe('');
    expect(esc(undefined)).toBe('');
  });
});

describe('replaceUiEmojis', () => {
  test('replaces UI emojis in plain text and preserves variation selectors in data-ui-glyph', () => {
    const out = replaceUiEmojis('⚔ Battle ⚡ Volt');

    expect(out).toContain(
      '<svg data-ui-glyph="⚔" class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords"/></svg>',
    );
    expect(out).toContain(
      '<svg data-ui-glyph="⚡" class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bolt"/></svg>',
    );
    expect(out).toContain(' Battle ');
    expect(out).toContain(' Volt');

    const withVs = replaceUiEmojis('⚔\uFE0F');
    expect(withVs).toBe(
      '<svg data-ui-glyph="⚔\uFE0F" class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords"/></svg>',
    );

    const uncolored = replaceUiEmojis('🔒');
    expect(uncolored).toBe('<svg data-ui-glyph="🔒" class="ui-ic" aria-hidden="true"><use href="#ic-lock"/></svg>');
  });

  test('replaces emojis in text nodes without corrupting double-quoted attributes containing >', () => {
    const html = '<div title="Atk > Def ⚔">⚔</div>';
    const out = replaceUiEmojis(html);

    expect(out.startsWith('<div title="Atk > Def ⚔">')).toBe(true);
    expect(out).toBe(
      '<div title="Atk > Def ⚔"><svg data-ui-glyph="⚔" class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords"/></svg></div>',
    );
  });

  test('preserves single-quoted attributes containing > and emojis while replacing outside tags', () => {
    const html = `<span data-tip='SpA > Atk ⚡' title='HP > 50% ⚔'>⚡</span>🔥`;
    const out = replaceUiEmojis(html);

    expect(out).toContain(`<span data-tip='SpA > Atk ⚡' title='HP > 50% ⚔'>`);
    expect(out).toContain('<use href="#ic-bolt"/>');
    expect(out).toContain(
      '</span><svg data-ui-glyph="🔥" class="ui-ic ui-ic-amber" aria-hidden="true"><use href="#ic-flame"/></svg>',
    );
  });

  test('returns empty strings and HTML without UI emojis untouched', () => {
    expect(replaceUiEmojis('')).toBe('');
    const plain = '<div data-cmp="a > b">Normal text 123</div>';
    expect(replaceUiEmojis(plain)).toBe(plain);
  });
});

describe('getSpriteNetworkUrl', () => {
  test('returns canonical non-blob URLs for mon, shiny, tr, and items groups', () => {
    const mon = getSpriteNetworkUrl('mon', '495');
    const shiny = getSpriteNetworkUrl('shiny', '495');
    const tr = getSpriteNetworkUrl('tr', 'cheren');
    const item = getSpriteNetworkUrl('items', 'leftovers');

    expect(mon).toBe(`${BASE}mon/495.webp`);
    expect(shiny).toBe(`${BASE}shiny/495.webp`);
    expect(tr).toBe(`${BASE}tr/cheren.webp`);
    expect(item).toBe(`${BASE}items/leftovers.webp`);

    expect(mon.startsWith('blob:')).toBe(false);
    expect(shiny.startsWith('blob:')).toBe(false);
    expect(tr.startsWith('blob:')).toBe(false);
    expect(item.startsWith('blob:')).toBe(false);
  });

  test('returns empty string when key is empty', () => {
    expect(getSpriteNetworkUrl('mon', '')).toBe('');
    expect(getSpriteNetworkUrl('shiny', '')).toBe('');
    expect(getSpriteNetworkUrl('tr', '')).toBe('');
    expect(getSpriteNetworkUrl('items', '')).toBe('');
  });
});

describe('ITEM_ICONS', () => {
  test('resolves linkingcord to a bundled asset rather than a missing public/items path', () => {
    const iconUrl = ITEM_ICONS['linkingcord'] ?? '';
    expect(iconUrl).toBeTruthy();
    expect(iconUrl.startsWith(`${BASE}items/`)).toBe(false);
    expect(getSpriteNetworkUrl('items', 'linkingcord')).toBe(iconUrl);
  });

  test('all mapped and supplemental pickup IDs have a registered icon', () => {
    const data = loadProfileData();
    const ids = new Set(Object.keys(data.sync?.zoneItemToTrk ?? {}).map((key) => key.split(':')[1]));
    for (const [, id] of Object.values(pickups)) {
      ids.add(String(id));
    }
    const missing = [...ids].filter((id) => !id || !ITEM_ICONS[data.itemsById?.[id]?.[1] ?? '']);
    expect(missing).toEqual([]);
  });

  test('every exposed ITEM_ICONS key maps to an existing public sprite or bundled asset', () => {
    const webRoot = fileURLToPath(new URL('..', import.meta.url));
    const publicItemsDir = resolve(webRoot, 'public/items');
    const missing: Array<string> = [];

    for (const key of Object.keys(ITEM_ICONS)) {
      const url = ITEM_ICONS[key];
      if (!url) {
        missing.push(key);
        continue;
      }

      const publicPrefix = `${BASE}items/`;
      if (url.startsWith(publicPrefix)) {
        const filename = url.slice(publicPrefix.length).split('?')[0] ?? '';
        if (!existsSync(resolve(publicItemsDir, filename))) {
          missing.push(`${key} -> ${url}`);
        }
      } else if (
        !url.startsWith('data:') &&
        !url.startsWith('blob:') &&
        !existsSync(url) &&
        !existsSync(resolve(webRoot, url.replace(/^\//, '').split('?')[0] ?? ''))
      ) {
        missing.push(`${key} -> ${url}`);
      }
    }

    expect(missing).toEqual([]);
  });
});
