import { describe, expect, test } from 'bun:test';
import fs from 'node:fs';
import {
  readHallOfFameCount,
  evaluateUnovaRematch,
  advanceShadowTracker,
  readCustomBoxNames,
  evaluateSpecialRules,
  evaluateNextStoryObjective,
  STORY_MILESTONES,
  RED_DEFEATED_FLAG,
  hasDefeatedRed,
} from '../src/lib/save-flags';
import type { ShadowSnapshot } from '../src/lib/save-flags';
import { crc16Ccitt } from '../src/lib/living-dex';

describe('Hall of Fame & Unova Elite Four Rematch Disambiguation', () => {
  test('reads CRC-validated Hall of Fame count from 0x74000 / 0x75800', () => {
    const buf = new Uint8Array(0x8_00_00);
    const dv = new DataView(buf.buffer);
    // Write count=2 at 0x74000 and count=4 at 0x75800 with newer save counter
    dv.setUint32(0x7_40_00 + 0x15_58, 2, true);
    dv.setUint16(0x7_40_00 + 0x15_5c, 10, true);
    dv.setUint16(0x7_40_00 + 0x15_5e, crc16Ccitt(buf, 0x7_40_00, 0x15_5c), true);

    dv.setUint32(0x7_58_00 + 0x15_58, 4, true);
    dv.setUint16(0x7_58_00 + 0x15_5c, 11, true);
    dv.setUint16(0x7_58_00 + 0x15_5e, crc16Ccitt(buf, 0x7_58_00, 0x15_5c), true);

    expect(readHallOfFameCount(buf)).toBe(4);
  });

  test('distinguishes first clear, Johto clear, and Unova Rematch cleanly', () => {
    // Before Johto clear: hallCount >= 2 proves Unova Rematch
    const preJohto = evaluateUnovaRematch({
      firstLeague: true,
      johtoLeague: false,
      hasRegionalBlock: true,
      hallCount: 2,
      zoneId: 427,
      activeFlags: new Set(),
    });

    expect(preJohto.rematchComplete).toBe(true);
    expect(preJohto.iris).toBe(true);

    // After Johto clear: hallCount=2 is ambiguous (1 Unova + 1 Johto) -> NOT rematch yet!
    const postJohtoAmbiguous = evaluateUnovaRematch({
      firstLeague: true,
      johtoLeague: true,
      hasRegionalBlock: true,
      hallCount: 2,
      zoneId: 427,
      activeFlags: new Set(),
    });

    expect(postJohtoAmbiguous.rematchComplete).toBe(false);

    // After Johto clear: hallCount=3 + all 4 E4 room flags + outside league -> Rematch confirmed!
    const postJohtoConfirmed = evaluateUnovaRematch({
      firstLeague: true,
      johtoLeague: true,
      hasRegionalBlock: true,
      hallCount: 3,
      zoneId: 427,
      activeFlags: new Set([0x9_67, 0x9_68, 0x9_69, 0x9_6a]),
    });

    expect(postJohtoConfirmed.rematchComplete).toBe(true);
  });
});

describe('Icirrus Shadow Triad 3-Fight Tracker', () => {
  test('advances 1 -> 2 -> 3 across consecutive saves and validates 3/3 on PP Up flag 0x052B', () => {
    const id = '["Hilbert",12345,54321,0]';

    const baseSnap: ShadowSnapshot = {
      map: 113,
      x: 218,
      z: 195,
      work: 0,
      flag196: false,
      records: [10, 10, 60, 60, 10],
    };

    const s0 = advanceShadowTracker(
      { identity: id, snapshot: baseSnap, sequence: 1, playSeconds: 1000, ppUpCollected: false },
      null,
    );

    expect(s0.candidates).toBe(0);

    // After winning 1st Shadow Triad fight (records delta = [1, 1, 6, 6, 1], work=4, flag196=true)
    const win1Snap: ShadowSnapshot = {
      map: 113,
      x: 218,
      z: 195,
      work: 4,
      flag196: true,
      records: [11, 11, 66, 66, 11],
    };

    const s1 = advanceShadowTracker(
      { identity: id, snapshot: win1Snap, sequence: 2, playSeconds: 1100, ppUpCollected: false },
      s0,
    );

    expect(s1.candidates).toBe(1);
    expect(s1.chain).toBe(1);

    // Single-save PP Up proxy (flag 0x052B) immediately validates all 3/3
    const sProxy = advanceShadowTracker(
      { identity: id, snapshot: baseSnap, sequence: 3, playSeconds: 1200, ppUpCollected: true },
      null,
    );

    expect(sProxy.candidates).toBe(3);
  });
});

describe('Special Trainer, Extended Item Flags & Next Story Objective', () => {
  test('evaluates v1.1.0 Iono flag 12468, reward workvars, and Ogerpon Masks', () => {
    const flags = new Set([12_468, 0x30_90, 0x34_76, 12_779, 16_373, 13_611]);
    const vars: Record<number, number> = { 20_483: 1, 20_572: 1, 20_888: 1, 20_856: 10 };
    const res = evaluateSpecialRules(flags, vars);

    expect(res.matchedIds).toContain('boss-iono');
    expect(res.matchedIds).toContain('school-complete');
    expect(res.matchedIds).toContain('boss-elder-li');
    expect(res.matchedIds).toContain('boss-lysandre');
    expect(res.matchedIds).toContain('item-keystone');
    expect(res.matchedIds).toContain('item-crabominite');
    expect(res.matchedIds).toContain('item-clearbell-silverwing');
    expect(res.matchedIds).toContain('item-tealmask');
    expect(res.matchedIds).toContain('item-zygardite');
    expect(res.trkUpdates.some(([k]) => k === 'tm:184')).toBe(true);
    expect(res.trkUpdates.some(([k]) => k === 'ki_app:tools:keystone')).toBe(true);
  });

  test('Red stays beaten after midnight and older saves still count', () => {
    for (const flag of [RED_DEFEATED_FLAG, 0x0a_fa]) {
      const flags = new Set([flag]);
      expect(evaluateSpecialRules(flags, {}).matchedIds).toContain('boss-red');
      expect(hasDefeatedRed(flags)).toBe(true);
    }
    expect(evaluateSpecialRules(new Set(), {}).matchedIds).not.toContain('boss-red');
  });

  test('every adventure milestone has localized titles and guidance in the offline packs', () => {
    for (const lang of ['es', 'fr', 'it', 'ja']) {
      const pack: Record<string, string> = JSON.parse(
        fs.readFileSync(new URL(`../public/i18n/${lang}.json`, import.meta.url), 'utf8'),
      );
      for (const { title, guidance } of STORY_MILESTONES) {
        for (const source of [title, guidance]) {
          expect(pack[source]?.trim()).toBeTruthy();
          expect(pack[source]).not.toBe(source);
        }
      }
    }
  });

  test('computes Next Story Objective cleanly across Unova and Johto arcs', () => {
    const start = evaluateNextStoryObjective({
      unovaBadgeMask: 0,
      johtoBadgeMask: 0,
      firstLeague: false,
      johtoLeague: false,
      activeFlags: new Set(),
      workVars: {},
      rematchComplete: false,
    });

    expect(start.completed).toBe(0);
    expect(start.current?.id).toBe('st-u1');

    const johtoMid = evaluateNextStoryObjective({
      unovaBadgeMask: 0xff,
      johtoBadgeMask: 0x0f, // 4 Johto badges
      firstLeague: true,
      johtoLeague: false,
      activeFlags: new Set([0x3_75]),
      workVars: { 16_660: 2 },
      rematchComplete: false,
    });

    expect(johtoMid.current?.id).toBe('st-j5');
  });

  const realSavePath = '/Users/wsedlacek/Code/pokebw-3ds/build/save-collection/boundless-castelia-gym.sav';

  if (fs.existsSync(realSavePath)) {
    test('reads all 40 custom PC box names from a real 1 MiB Boundless Black 2 save', () => {
      const bytes = new Uint8Array(fs.readFileSync(realSavePath));
      const names = readCustomBoxNames(bytes);

      expect(names).not.toBeNull();
      if (!names) {
        throw new Error('Missing box names');
      }
      expect(names.length).toBe(40);
      expect(names[0]).toBe('BOX 1');
      expect(names[24]).toBe('BOX 25');
      expect(names[39]).toBe('BOX 40');
    });
  }
});

test('CCITT checksum honors subranges and rejects incomplete reads', () => {
  const bytes = new TextEncoder().encode('_123456789_');
  expect(crc16Ccitt(bytes, 1, 9)).toBe(0x29_b1);
  expect(crc16Ccitt(bytes, 3, 0)).toBe(0xff_ff);
  expect(() => crc16Ccitt(bytes, 3, 9)).toThrow(RangeError);
});
