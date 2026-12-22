import { createModalCatalogController } from './engine-modal-catalog';
import { createModalDexController } from './engine-modal-dex';
import type { GuideEngineContext } from './engine-context';

/** The Pokémon, trainer, item, move and ability sheets. Loaded after startup, or by the first tap that needs one. */
export const createSheets = (ctx: GuideEngineContext) => ({
  dex: createModalDexController(ctx),
  catalog: createModalCatalogController(ctx),
});
