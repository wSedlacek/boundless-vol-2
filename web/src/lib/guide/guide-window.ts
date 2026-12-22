import type { ProfileEngineDeps } from '../profile/dom-helpers';
import type { GuideMap } from './act-map';
import type {
  AtlasController,
  GuideWindow,
  JourneyController,
  ModalCatalogController,
  ModalDexController,
  ModalShellController,
  PreferencesController,
  TrackerController,
} from './engine-context';

type EngineActions = AtlasController &
  JourneyController &
  ModalCatalogController &
  ModalDexController &
  ModalShellController &
  PreferencesController &
  TrackerController;

interface ViewActions {
  openWorldMapModal?: (region?: GuideMap) => void;
  openUniversalSearch?: (query?: string) => void;
  toggleUniversalSearch?: () => void;
  closeAllTopMenus?: () => void;
  syncTrkKey?: (key: string) => void;
  centerAtlasOnLivePlayer?: () => void;
  __bb2SyncTrkRoot?: TrackerController['syncTrkRoot'];
  __bb2EnsureMethodology?: () => Promise<void>;
  __bb2EnsureCredits?: () => Promise<void>;
  __bb2GetProfileDeps?: () => ProfileEngineDeps;
}

/** Actions the engine, profile and lazy views publish for generated markup. Absent until each one loads. */
export function guideWindow() {
  return window as Omit<GuideWindow, keyof ViewActions> & Partial<EngineActions> & ViewActions;
}
