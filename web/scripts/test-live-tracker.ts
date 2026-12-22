// Run after bun run build with bun scripts/test-live-tracker.ts.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { withPage, withPreviewBrowser } from './lib/preview-browser.ts';

interface MetaFile {
  readonly data: {
    readonly idMap: string;
    readonly core: string;
    readonly trMons: string;
    readonly dexIdx: string;
  };
}

interface CoreTrainer {
  readonly z: number;
  readonly n: string;
  readonly k: ReadonlyArray<string>;
}

interface CoreFile {
  readonly trainers: Readonly<Record<string, CoreTrainer>>;
}

interface TrainerMonSlot {
  readonly i: number;
  readonly lv: number;
  readonly ab: string;
}

interface DexIdxEntry {
  readonly i: number;
  readonly d: number;
  readonly n: string;
}

interface CompactBattleMon {
  readonly i: number;
  readonly p?: number;
  readonly sp?: number;
  readonly lv?: number;
  readonly g?: number;
  readonly sh?: number;
  readonly h?: readonly [number, number];
  readonly st?: number;
  readonly ab?: number;
  readonly nt?: number;
  readonly mv?: readonly number[];
  readonly pp?: readonly number[];
  readonly mp?: readonly number[];
  readonly iv?: readonly number[];
}

type LiveMessage =
  | { readonly type: 'hello' }
  | { readonly type: 'zone_changed'; readonly zoneId: number }
  | {
      readonly type: 'battle_start';
      readonly kind: 'trainer' | 'wild';
      readonly style?: string;
      readonly turn?: number;
      readonly trainers?: readonly number[];
      readonly zoneId?: number;
      readonly opponents?: ReadonlyArray<{ readonly species: number; readonly level: number }>;
      readonly ally?: ReadonlyArray<CompactBattleMon>;
      readonly foe?: ReadonlyArray<CompactBattleMon>;
    }
  | {
      readonly type: 'battle_update';
      readonly turn?: number;
      readonly a?: ReadonlyArray<CompactBattleMon>;
      readonly f?: ReadonlyArray<CompactBattleMon>;
    }
  | {
      readonly type: 'battle_end';
      readonly kind: 'trainer' | 'wild';
      readonly trainers?: readonly number[];
      readonly result: 'win' | 'loss' | 'flee';
    }
  | { readonly type: 'flag_changed'; readonly flagId: number; readonly value: boolean }
  | {
      readonly type: 'item_obtained' | 'item_used';
      readonly itemId: number;
      readonly delta: number;
      readonly total?: number;
      readonly zoneId?: number;
    };

const readJson = <T>(rel: string): T => JSON.parse(readFileSync(new URL(rel, import.meta.url), 'utf8')) as T;
const meta = readJson<MetaFile>('../src/generated/meta.json');
const core = readJson<CoreFile>(`../public/${meta.data.core}`);
const trMons = readJson<Readonly<Record<string, TrainerMonSlot>>>(`../public/${meta.data.trMons}`);
const dexIdx = readJson<ReadonlyArray<DexIdxEntry>>(`../public/${meta.data.dexIdx}`);
const dexByPersonalIndex = new Map(dexIdx.map((p) => [p.i, p]));

const TRAINER_ID = 165;
const trainer = core.trainers[String(TRAINER_ID)];
assert.ok(trainer, `Missing trainer ${TRAINER_ID} in core data`);
const trainerZone = trainer.z;
const locations = readJson<Record<string, string>>(`../public/${meta.data.idMap}`);
const chapter = locations['zone-' + trainerZone]?.split(':')[0];
assert.ok(chapter, 'Missing trainer chapter');
const trainerParty = trainer.k.map((key) => {
  const mon = trMons[key];
  assert.ok(mon, `Missing trainer slot ${key} in tr_mons`);
  const dexEntry = dexByPersonalIndex.get(mon.i);
  assert.ok(dexEntry, `Missing dex entry ${mon.i} for trainer slot ${key}`);
  return {
    species: dexEntry.d,
    name: dexEntry.n,
    level: mon.lv,
    ability: mon.ab,
  };
});
assert.ok(trainerParty.length >= 2, `Expected at least 2 slots for trainer ${TRAINER_ID}`);

const [firstMon, secondMon] = trainerParty;
assert.ok(firstMon && secondMon);

const messages: ReadonlyArray<LiveMessage> = [
  { type: 'battle_end', kind: 'trainer', trainers: [TRAINER_ID], result: 'win' },
  { type: 'flag_changed', flagId: 1520 + TRAINER_ID, value: true },
];

await withPreviewBrowser(
  async (browser, baseURL) => {
    for (const message of messages) {
      await withPage(browser, async (page) => {
        page.setDefaultTimeout(10_000);
        await page.goto(`${baseURL}guide/vol2/${chapter}#zone-${trainerZone}`);
        await page.waitForFunction(() =>
          Boolean((window as Window & { __bb2EnsureProfile?: () => Promise<void> }).__bb2EnsureProfile),
        );
        await page.evaluate(async () => {
          const w = window as Window & { __bb2EnsureProfile?: () => Promise<void> };
          await w.__bb2EnsureProfile?.();
        });
        await page.waitForFunction(() =>
          Boolean((window as Window & { BB2Profile?: { handleLiveMsg: (msg: LiveMessage) => void } }).BB2Profile),
        );
        const row = page.locator(`#zone-${trainerZone} .ak-row`).filter({ hasText: trainer.n }).first();
        const box = row.locator(`input[data-trk="tr:${TRAINER_ID}"]`);
        await box.waitFor({ state: 'attached' });
        const send = async (msg: LiveMessage) =>
          page.evaluate((m: LiveMessage) => {
            const w = window as Window & { BB2Profile?: { handleLiveMsg: (payload: LiveMessage) => void } };
            w.BB2Profile?.handleLiveMsg(m);
          }, msg);
        if (message.type === 'battle_end') {
          await send({ type: 'hello' });
          await page.evaluate(() => {
            const w = window as Window & { lsSetAutoFollow?: (enabled: boolean) => void };
            w.lsSetAutoFollow?.(false);
          });
          await send({
            type: 'battle_start',
            kind: 'trainer',
            trainers: [TRAINER_ID],
            zoneId: trainerZone,
            opponents: trainerParty.map(({ species, level }) => ({ species, level })),
          });
          const buttons = page.locator('#ls-live-bar .ls-opponent');
          assert.deepEqual(
            (await buttons.allTextContents()).map((s) => s.trim()),
            trainerParty.map((m) => m.name),
          );
          await buttons.first().click();
          const title = page.locator('#gm-title');
          await page.waitForFunction(
            (expected: string) => document.querySelector('#gm-title')?.textContent?.includes(expected) ?? false,
            firstMon.name,
          );
          assert.ok((await page.locator('#guide-modal').innerText()).includes(firstMon.ability));
          await page.keyboard.press('2');
          assert.ok(((await title.textContent()) ?? '').includes(secondMon.name));
          assert.ok((await page.locator('#guide-modal').innerText()).includes(secondMon.ability));
          await page.keyboard.press('b');
          assert.ok(((await title.textContent()) ?? '').includes(trainer.n));
          await page.evaluate(() => {
            const w = window as Window & { closeGuideModal?: () => void };
            w.closeGuideModal?.();
          });
          await page.locator('#guide-modal').waitFor({ state: 'hidden' });
          await page.keyboard.press('a');
          assert.match((await page.locator('#ls-af-btn').textContent()) ?? '', /ON/);
          await page.keyboard.press('a');
          await page.evaluate(() => {
            const input = document.createElement('input');
            document.body.append(input);
            input.focus();
          });
          await page.keyboard.press('a');
          assert.match((await page.locator('#ls-af-btn').textContent()) ?? '', /OFF/);
          await page.evaluate(() => {
            document.activeElement?.remove();
          });
          await send({ type: 'zone_changed', zoneId: trainerZone });
          await page.keyboard.press('p');
          await page.waitForFunction(() => document.documentElement.dataset['view'] === 'profile');
          await page.keyboard.press('z');
          await page.waitForFunction(() => document.documentElement.dataset['view'] === 'guide');
          const bar = page.locator('#ls-live-bar');
          const checkMobile = async (width: number) => {
            await page.setViewportSize({ width, height: 740 });
            assert.ok(
              await bar.evaluate((el: HTMLElement) => el.scrollWidth <= el.clientWidth && el.offsetHeight <= 96),
            );
            assert.ok(
              await buttons.evaluateAll((els) =>
                els.every((el) => {
                  const r = el.getBoundingClientRect();
                  return r.width >= 32 && r.height >= 36 && r.left >= 0 && r.right <= innerWidth;
                }),
              ),
            );
          };
          await checkMobile(390);
          await checkMobile(320);
          const fillerSpecies = [25, 7, 1, 4];
          const sixOpponents = [...trainerParty.map((m) => m.species), ...fillerSpecies].slice(0, 6);
          await send({
            type: 'battle_start',
            kind: 'trainer',
            trainers: [TRAINER_ID],
            opponents: sixOpponents.map((species) => ({ species, level: 5 })),
          });
          assert.equal(await buttons.count(), 6);
          await checkMobile(390);
          await checkMobile(320);
          await page.setViewportSize({ width: 1280, height: 720 });

          // Verify v2 compact battle_start + battle_update delta (ally + foe + HP/switch/faint + wild shiny)
          await send({
            type: 'battle_start',
            kind: 'trainer',
            style: 'single',
            turn: 1,
            trainers: [TRAINER_ID],
            zoneId: trainerZone,
            ally: [
              {
                i: 0,
                p: 0,
                sp: 501,
                lv: 15,
                g: 0,
                sh: 1,
                h: [42, 45],
                ab: 67,
                nt: 3,
                mv: [55, 33],
                pp: [25, 35],
                mp: [25, 35],
                iv: [31, 28, 20, 31, 15, 30],
              },
            ],
            foe: trainerParty.map((m, idx): CompactBattleMon => {
              const entry: {
                i: number;
                p?: number;
                sp: number;
                lv: number;
                g: number;
                h: readonly [number, number];
                ab: number;
                nt: number;
                mv: readonly number[];
                pp: readonly number[];
                mp: readonly number[];
                iv: readonly number[];
              } = {
                i: idx,
                sp: m.species,
                lv: m.level,
                g: idx % 2,
                h: [40, 40],
                ab: 22,
                nt: 3,
                mv: [33],
                pp: [35],
                mp: [35],
                iv: [20, 20, 20, 20, 20, 20],
              };
              if (idx === 0) {
                entry.p = 0;
              }
              return entry;
            }),
          });
          assert.equal(await page.locator('#ls-live-bar.in-battle').count(), 1);
          assert.equal(await page.locator('#ls-live-bar .ls-ally-strip .ls-ally').count(), 1);
          assert.equal(await page.locator('#ls-live-bar .ls-opponent.is-active').count(), 1);
          // All visible desktop buttons in the LiveSync bar share identical height (30px)
          const desktopHeights = await page
            .locator('#ls-live-bar .ls-live-btn')
            .evaluateAll((els) => els.map((el) => Math.round(el.getBoundingClientRect().height)).filter((h) => h > 0));
          assert.ok(desktopHeights.length >= 6, `expected >= 6 visible toolbar buttons, got ${desktopHeights.length}`);
          assert.ok(
            desktopHeights.every((h) => h === desktopHeights[0]),
            `expected uniform desktop toolbar button heights, got ${JSON.stringify(desktopHeights)}`,
          );
          await send({
            type: 'battle_update',
            turn: 2,
            f: [
              { i: 0, p: -1, h: [0, 40] },
              { i: 1, p: 0, h: [20, 40], st: 1 },
            ],
          });
          assert.equal(await page.locator('#ls-live-bar .ls-opponent.is-fainted').count(), 1);
          assert.equal(await page.locator('#ls-live-bar .ls-opponent.is-active').count(), 1);
          await checkMobile(390);
          await checkMobile(320);
          await page.setViewportSize({ width: 1280, height: 720 });

          // Wild shiny battle opens live wild details (gender, shiny, HP, IVs)
          await send({
            type: 'battle_start',
            kind: 'wild',
            style: 'single',
            zoneId: trainerZone,
            ally: [
              {
                i: 0,
                p: 0,
                sp: 501,
                lv: 15,
                g: 0,
                h: [45, 45],
                ab: 67,
                nt: 3,
                mv: [55],
                pp: [25],
                iv: [31, 31, 31, 31, 31, 31],
              },
            ],
            foe: [
              {
                i: 0,
                p: 0,
                sp: 447,
                lv: 7,
                g: 1,
                sh: 1,
                h: [18, 24],
                ab: 39,
                nt: 13,
                mv: [98, 68],
                pp: [29, 20],
                mp: [30, 20],
                iv: [31, 31, 18, 4, 22, 31],
              },
            ],
          });
          assert.equal(await page.locator('#ls-battle-btn.is-wild.is-shiny').count(), 1);
          assert.equal(await page.locator('#ls-battle-btn .ls-g-ic.is-f').count(), 1);
          assert.equal(await page.locator('#ls-live-bar .ls-ally-strip .ls-g-ic.is-m').count(), 1);
          // Using a Poké Ball in battle (and any legacy mid-battle item_obtained restore) must NOT check off ground pickups or toast "Picked up"
          const pokeBallZone = await page.evaluate(() => {
            const w = window as Window & {
              PF_DATA?: { sync?: { zoneItemToTrk?: Record<string, Array<[string, string]>> } };
            };
            const map = w.PF_DATA?.sync?.zoneItemToTrk ?? {};
            for (const [k, pairs] of Object.entries(map)) {
              if (k.endsWith(':4') && pairs.length > 0) {
                return { zoneId: Number(k.split(':')[0]), trkKey: pairs[0]?.[0] ?? '' };
              }
            }
            return null;
          });
          assert.ok(pokeBallZone && pokeBallZone.trkKey, 'expected a zone with a Poké Ball ground pin');
          await send({ type: 'item_used', itemId: 4, delta: -1, total: 9, zoneId: pokeBallZone.zoneId });
          await send({ type: 'item_obtained', itemId: 4, delta: 1, total: 10, zoneId: pokeBallZone.zoneId });
          const midBattleCheck = await page.evaluate((trkKey: string) => {
            const w = window as Window & {
              TRK?: Record<string, boolean>;
              BB2Profile?: {
                flushState?: () => void;
                getState?: () => { journal?: Array<{ text: string }> };
              };
            };
            w.BB2Profile?.flushState?.();
            const journal = w.BB2Profile?.getState?.()?.journal ?? [];
            const toastText = document.body.innerText;
            return {
              checked: Boolean(w.TRK?.[trkKey]),
              hasPickedUpToast: toastText.includes('Picked up Poké Ball'),
              hasUsedJournal: journal.some((e) => e.text === 'Used Poké Ball'),
              hasObtainedJournal: journal.some((e) => e.text === 'Obtained Poké Ball'),
            };
          }, pokeBallZone.trkKey);
          assert.equal(midBattleCheck.checked, false, 'mid-battle Poké Ball use must not check off ground pin');
          assert.equal(
            midBattleCheck.hasPickedUpToast,
            false,
            'mid-battle Poké Ball use must not show Picked up toast',
          );
          assert.equal(midBattleCheck.hasUsedJournal, true, 'item_used should log Used Poké Ball in journal');
          assert.equal(midBattleCheck.hasObtainedJournal, false, 'mid-battle item_obtained should be ignored');
          await page.locator('#ls-battle-btn').click();
          await page.waitForFunction(
            () => document.querySelector('#gm-title')?.textContent?.includes('Riolu') ?? false,
          );
          const wildGenderBadge = (await page.locator('#dex-hero-spr-btn .pf-g-badge').textContent()) ?? '';
          assert.equal(wildGenderBadge.trim(), '♀', `expected female badge on wild modal sprite: ${wildGenderBadge}`);
          const wildModalText = await page.locator('#guide-modal').innerText();
          assert.ok(wildModalText.includes('Shiny'));
          assert.ok(wildModalText.includes('18/24'));
          await page.evaluate(() => {
            const w = window as Window & { closeGuideModal?: () => void };
            w.closeGuideModal?.();
          });
          await page.locator('#guide-modal').waitFor({ state: 'hidden' });
          console.log('Live opponent buttons, v2 battle deltas, wild inspection, and shortcuts passed');
        }
        await send({ type: 'battle_end', kind: 'trainer', trainers: [TRAINER_ID], result: 'loss' });
        assert.equal(await page.locator('.ls-opponent').count(), 0);
        assert.equal(await box.isChecked(), false);
        await send(message);
        await page.waitForFunction(
          (id: number) =>
            Boolean((window as Window & { TRK?: Record<string, boolean> }).TRK?.[`tr:${id}`]) &&
            Boolean(document.querySelector<HTMLInputElement>(`input[data-trk="tr:${id}"]`)?.checked),
          TRAINER_ID,
        );
        assert.equal(await box.isChecked(), true, message.type);
        assert.equal(await row.evaluate((el) => el.classList.contains('trk-done')), true);
        const pin = (await box.getAttribute('data-mp'))?.split(':')[1];
        assert.ok(pin, 'Missing data-mp pin attribute');
        assert.ok(await page.locator(`#zone-${trainerZone} .atlas-pin.collected[data-pi="${pin}"]`).count());
        console.log(message.type, 'passed');
      });
    }
  },
  { launchOptions: { headless: true } },
);
