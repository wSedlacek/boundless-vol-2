<script lang="ts">
  import ChoiceGroup from '$lib/components/guide/ChoiceGroup.svelte';
  import { getLang, t } from '$lib/i18n';
  import { appState, setGuideEdition } from '$lib/state.svelte';
  const lang = $derived(getLang());
  const editions = ['vol2', 'vol3'] as const;
  const specs = ['Campaign', 'Platform', 'Save'] as const;
  const options = $derived(
    editions.map((value) => ({
      value,
      icon: value === 'vol2' ? 'icon-[lucide--compass]' : 'icon-[lucide--layers]',
      title: t(`edition.${value}Title`, lang),
      tag: t(`edition.${value}Tag`, lang),
      pitch: t(`edition.${value}Pitch`, lang),
      specs: specs.map((key) => [t(`edition.spec${key}`, lang), t(`edition.${value}${key}`, lang)] as const),
      who: t(`edition.${value}Who`, lang),
      idle: t(value === 'vol2' ? 'edition.selectVol2' : 'edition.selectVol3', lang),
    })),
  );
</script>

<ChoiceGroup
  kind="edition"
  heading={t('edition.heading', lang)}
  eyebrow={t('edition.eyebrow', lang)}
  sub={t('edition.sub', lang)}
  sync={t('edition.syncNote', lang)}
  activeLabel={t('edition.activeLabel', lang)}
  bestFor={t('edition.bestFor', lang)}
  {options}
  value={appState.edition}
  onSelect={setGuideEdition}
/>
