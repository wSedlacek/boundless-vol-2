import { esc } from '../../../text-utils';
type Action =
  | 'jumpToGuideAnchor'
  | 'pfAddBoxMonToPlanner'
  | 'pfCopyObsOverlayUrl'
  | 'pfDeleteBackup'
  | 'pfDownloadBackup'
  | 'pfDownloadEnhancedCardPng'
  | 'pfExportVault'
  | 'pfLivingDexDownloadBackup'
  | 'pfLivingDexExport'
  | 'pfLoadBackup'
  | 'pfOpenStoredMonModal'
  | 'pfPinBackup'
  | 'pfResetBoxFilters'
  | 'pfSendBoxMonToCalc'
  | 'pfSetBoxPage'
  | 'pfSetTeamMode'
  | 'pfShareClearFavs'
  | 'setGuideView'
  | 'shClearBind'
  | 'shDeleteHistory'
  | 'shDropPaused'
  | 'shResumePaused'
  | 'shStartBind'
  | 'ucDeleteCloudSave'
  | 'ucDownloadCloudSaveFile'
  | 'ucLoadCloudSaveIntoGuide';
const icons = {
  'chevron-right': 'icon-[lucide--chevron-right] size-3.5 shrink-0',
  download: 'ui-ic icon-[lucide--download]',
  zap: 'ui-ic icon-[lucide--zap]',
  'trash-2': 'ui-ic icon-[lucide--trash-2]',
  swords: 'ui-ic icon-[lucide--swords]',
  shield: 'ui-ic ui-ic-sky icon-[lucide--shield]',
  clipboard: 'ui-ic icon-[lucide--clipboard]',
};
interface Options {
  tone?: 'primary' | 'danger' | 'default';
  title?: string;
  ariaLabel?: string;
  icon?: keyof typeof icons;
  disabled?: boolean;
  pressed?: boolean;
  className?: string;
}
export function profileButton(
  action: Action,
  label: string,
  args: readonly (string | number)[] = [],
  options: Options = {},
) {
  const { tone, icon, disabled, pressed, title, ariaLabel, className } = options;
  const classes = ['pf-btn', 'pf-btn-sm', tone && tone !== 'default' ? 'pf-' + tone : '', className]
    .filter(Boolean)
    .join(' ');
  const symbol = icon ? `<span class="${icons[icon]}" aria-hidden="true"></span>` : '';
  const contents = (icon === 'chevron-right' ? [esc(label), symbol] : [symbol, esc(label)]).filter(Boolean).join(' ');
  const handler = action + '(' + args.map((value) => JSON.stringify(value)).join(',') + ')';
  return `<button type="button" class="${esc(classes)}"${disabled ? ' disabled' : ''} onclick="${esc(handler)}"${title ? ' title="' + esc(title) + '"' : ''}${ariaLabel ? ' aria-label="' + esc(ariaLabel) + '"' : ''}${pressed === undefined ? '' : ' aria-pressed="' + pressed + '"'}>${contents}</button>`;
}
