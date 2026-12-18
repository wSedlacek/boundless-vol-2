// The calculator, box filters and LiveSync can also update these controls programmatically.
export const profileChecks = $state({
  'ls-autofollow-cb': true,
  'uc-gts-open': true,
  'sh-autols-cb': true,
  'pf-box-shiny': false,
  'pf-box-item': false,
  'pf-box-hideeggs': false,
  'calc-crit': false,
  'calc-reflect': false,
  'calc-lightscreen': false,
  'calc-doubles': false,
  'calc-helpinghand': false,
  'calc-gravity': false,
  'calc-tr': false,
  'calc-sr': false,
  'calc-twa': false,
  'calc-twb': false,
  'sh-charm-cb': false,
  'zrec-hide-done': false,
  'trdex-hide-done': false,
});

export const profileTabs = $state({
  trainers: 'all',
  connect: 'lb',
  gifts: 'all',
  journal: 'all',
  party: 'synced',
  zones: 'missing',
});

interface Confirmation {
  title: string;
  message: string;
  action: string;
  accept: () => void;
}

export const confirmation = $state<{ current: Confirmation | null }>({ current: null });

// Actions exposed by the lazy guide and profile engines.
export interface ProfileActions {
  calcClearFightLog(): void;
  calcCopySummary(): void;
  calcResetField(): void;
  calcRun(): void;
  calcSwapSides(): void;
  calcToggleAiDrawer(): void;
  calcToggleRolls(): void;
  lsCloseQrScanner(): void;
  lsDownload3dsSave(): void;
  lsFetchBoxes(): void;
  lsHandleQrFile(input: HTMLInputElement): void;
  lsOpenQrScanner(): void;
  lsQrSwitchCamera(): void;
  lsRequestSnapshot(): void;
  lsSetAutoFollow(checked: boolean): void;
  lsToggleConnect(): void;
  openTrackerModal(): void;
  pfBackupCurrentSave(): void;
  pfClearJournal(): void;
  pfClearSyncedData(): void;
  pfCloseShareModal(): void;
  pfCopySyncedToPlanner(): void;
  pfDownloadMemoryLinkCopy(): void;
  pfHandleSaveInput(input: HTMLInputElement): void;
  pfInspectMemoryLink(input: HTMLInputElement): void;
  pfOnBoxSelectChange(): void;
  pfOpenObsOverlay(): void;
  pfRenderBoxes(force: boolean): void;
  pfRenderTrainerDex(): void;
  pfRenderZoneRecs(): void;
  pfResetBoxFilters(): void;
  pfSelectCovType(value: number): void;
  pfSendCompareToCalc(): void;
  pfSetJournalFilter(value: string): void;
  pfSetTeamMode(value: string): void;
  pfSetZoneMode(value: string): void;
  pfStepBox(value: number): void;
  pfToggleBoxMap(): void;
  pfToggleFileAutoSync(): void;
  pfUnlockMemoryLinkDirect(): void;
  setGuideView(view: 'profile', tab: 'profile' | 'team' | 'boxes'): void;
  shMarkCaught(): void;
  shOpenFloating(): void;
  shPromptEditCount(): void;
  shReset(): void;
  shStep(value: number): void;
  shToggleTimer(): void;
  shUpdateOdds(): void;
  ucApplySyncKey(): void;
  ucCloseProfileModal(): void;
  ucCloseSettings(): void;
  ucCopySyncKey(): void;
  ucLoadGts(): void;
  ucLoadLeaderboard(): void;
  ucPublishProfile(): void;
  ucRefreshActive(): void;
  ucRenderGifts(): void;
  ucRenderGts(): void;
  ucSaveUrl(): void;
  ucSetGiftFilter(value: string): void;
  ucSetSubTab(value: string): void;
  ucToggleSettings(): void;
  ucUploadCurrentSave(): void;
  ucUploadSaveFile(input: HTMLInputElement): void;
}
