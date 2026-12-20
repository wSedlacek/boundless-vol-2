// Run after bun run build with bun scripts/test-live-tracker.ts.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { withPage, withPreviewBrowser } from './lib/preview-browser.ts';

interface MetaFile {
  readonly data: {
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

type LiveMessage =
  | { readonly type: 'hello' }
  | { readonly type: 'zone_changed'; readonly zoneId: number }
  | {
      readonly type: 'battle_start';
      readonly kind: 'trainer';
      readonly trainers: readonly number[];
      readonly zoneId?: number;
      readonly opponents: ReadonlyArray<{ readonly species: number; readonly level: number }>;
    }
  | {
      readonly type: 'battle_end';
      readonly kind: 'trainer';
      readonly trainers: readonly number[];
      readonly result: 'win' | 'loss';
    }
  | { readonly type: 'flag_changed'; readonly flagId: number; readonly value: boolean };

const readJson = <T>(rel: string): T => JSON.parse(readFileSync(new URL(rel, import.meta.url), 'utf8')) as T;
const meta = readJson<MetaFile>('../src/generated/meta.json');
const core = readJson<CoreFile>(`../public/${meta.data.core}`);
const trMons = readJson<Readonly<Record<string, TrainerMonSlot>>>(`../public/${meta.data.trMons}`);
const dexIdx = readJson<ReadonlyArray<DexIdxEntry>>(`../public/${meta.data.dexIdx}`);
const dexByInternal = new Map(dexIdx.map((p) => [p.i, p]));

const TRAINER_ID = 165;
const trainer = core.trainers[String(TRAINER_ID)];
assert.ok(trainer, `Missing trainer ${TRAINER_ID} in core data`);
const trainerZone = trainer.z;
const trainerParty = trainer.k.map((key) => {
  const mon = trMons[key];
  assert.ok(mon, `Missing trainer slot ${key} in tr_mons`);
  const dexEntry = dexByInternal.get(mon.i);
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
        await page.goto(`${baseURL}#zone-${trainerZone}`);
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
          console.log('Live opponent buttons and shortcuts passed');
        }
        await send({ type: 'battle_end', kind: 'trainer', trainers: [TRAINER_ID], result: 'loss' });
        assert.equal(await page.locator('.ls-opponent').count(), 0);
        assert.equal(await box.isChecked(), false);
        await send(message);
        assert.equal(
          await page.evaluate(
            (id: number) => Boolean((window as Window & { TRK?: Record<string, boolean> }).TRK?.[`tr:${id}`]),
            TRAINER_ID,
          ),
          true,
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
