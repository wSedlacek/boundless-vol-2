import { Data } from 'effect';
import { scrollBehavior } from '../guide-motion';
import type { createSheets } from './engine-sheets';
import type { GuideEngineContext, ModalCatalogController, ModalDexController } from './engine-context';

type Sheets = ReturnType<typeof createSheets>;

class SheetsNotLoaded extends Data.TaggedError('SheetsNotLoaded') {}

export function createLazySheets(ctx: GuideEngineContext): {
  modalDex: ModalDexController;
  modalCatalog: ModalCatalogController;
} {
  let sheets: Sheets | undefined;
  let pending: Promise<void> | undefined;

  async function load(): Promise<void> {
    try {
      const module = await import('./engine-sheets');
      sheets = module.createSheets(ctx);
    } catch (error) {
      pending = undefined;
      throw error;
    }
  }

  function ready(): Promise<void> {
    pending ??= load();
    return pending;
  }

  // Once loaded, an opener runs in the click itself, as the view transition needs.
  const opener =
    <Args extends unknown[]>(open: (loaded: Sheets, ...args: Args) => void) =>
    (...args: Args): void => {
      if (sheets) {
        open(sheets, ...args);
        return;
      }
      ctx.modalShell.prepareModal(
        () => {
          if (sheets) {
            open(sheets, ...args);
          }
        },
        { sheets: true },
      );
    };

  return {
    modalDex: {
      ready,
      renderDexSheet(...args) {
        if (!sheets) {
          throw new SheetsNotLoaded();
        }
        return sheets.dex.renderDexSheet(...args);
      },
      // Controls inside an open sheet.
      switchDexMvTab: (...args) => sheets?.dex.switchDexMvTab(...args),
      balanceDexSheetCols: () => sheets?.dex.balanceDexSheetCols(),
      stopDexRomAnim: () => sheets?.dex.stopDexRomAnim(),
      toggleDexModalShiny: (...args) => sheets?.dex.toggleDexModalShiny(...args),
      toggleDexEditorialArt: (...args) => sheets?.dex.toggleDexEditorialArt(...args),
      openStaticEncounterModal: opener<Parameters<ModalDexController['openStaticEncounterModal']>>((s, ...args) => {
        s.dex.openStaticEncounterModal(...args);
      }),
      openStaticFromAtlasPin: opener<Parameters<ModalDexController['openStaticFromAtlasPin']>>((s, ...args) => {
        s.dex.openStaticFromAtlasPin(...args);
      }),
      openStaticFromLegCard: opener<Parameters<ModalDexController['openStaticFromLegCard']>>((s, ...args) => {
        s.dex.openStaticFromLegCard(...args);
      }),
      openTradeMonFromEl: opener<Parameters<ModalDexController['openTradeMonFromEl']>>((s, ...args) => {
        s.dex.openTradeMonFromEl(...args);
      }),
      openDexModal: opener<Parameters<ModalDexController['openDexModal']>>((s, ...args) => {
        s.dex.openDexModal(...args);
      }),
    },
    modalCatalog: {
      jumpToTrainerInGuide(anchorId, isZone) {
        ctx.modalShell.closeGuideModal({ animate: false });
        if (anchorId) {
          ctx.scroll.scrollToAnchor(anchorId, {
            behavior: scrollBehavior(),
            centerIfSmall: !isZone,
            flashClass: isZone ? 'warp-jump-hi' : 'tr-jump-hi',
            updateHash: true,
          });
        }
      },
      switchTrainerModalDiff: (...args) => sheets?.catalog.switchTrainerModalDiff(...args),
      gmFilterList: (...args) => sheets?.catalog.gmFilterList(...args),
      gmSwitchCompTab: (...args) => sheets?.catalog.gmSwitchCompTab(...args),
      openTrainerModal: opener<Parameters<ModalCatalogController['openTrainerModal']>>((s, ...args) => {
        s.catalog.openTrainerModal(...args);
      }),
      openItemModal: opener<Parameters<ModalCatalogController['openItemModal']>>((s, ...args) => {
        s.catalog.openItemModal(...args);
      }),
      openMoveModal: opener<Parameters<ModalCatalogController['openMoveModal']>>((s, ...args) => {
        s.catalog.openMoveModal(...args);
      }),
      openAbilityModal: opener<Parameters<ModalCatalogController['openAbilityModal']>>((s, ...args) => {
        s.catalog.openAbilityModal(...args);
      }),
    },
  };
}
