<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { t } from '$lib/i18n';
  import { clearCachedShellAndReload } from '$lib/lazy-recovery';

  let {
    stale = false,
    onRetry,
  }: {
    stale?: boolean;
    onRetry?: () => void;
  } = $props();
</script>

<div
  role="alert"
  class="view-load-error flex flex-col items-start gap-3 rounded-[8px] border border-border bg-card p-5 text-left"
>
  <div class="flex items-start gap-3">
    <span aria-hidden="true" class="ui-ic icon-[lucide--triangle-alert] mt-0.5 size-4 shrink-0 text-amber-500"></span>
    <div class="flex flex-col gap-1">
      <p class="m-0 text-sm font-semibold text-foreground">
        {t('view.loadFailed', 'This page could not load.')}
      </p>
      <p class="m-0 text-xs leading-relaxed text-muted-foreground">
        {#if stale}
          {t('view.updatedSub', 'A newer version of the guide is available. Reload to open this page.')}
        {:else}
          {t('view.loadFailedSub', 'Check your connection and try again, or reload to fetch the latest version.')}
        {/if}
      </p>
    </div>
  </div>
  <div class="flex flex-wrap items-center gap-2 pl-7">
    {#if stale}
      <Button size="sm" variant="default" onclick={clearCachedShellAndReload}>
        <span aria-hidden="true" class="ui-ic icon-[lucide--refresh-cw] size-3.5"></span>
        <span>{t('view.reload', 'Reload page')}</span>
      </Button>
      {#if onRetry}
        <Button size="sm" variant="outline" onclick={onRetry}>
          <span>{t('view.retry', 'Try again')}</span>
        </Button>
      {/if}
    {:else}
      {#if onRetry}
        <Button size="sm" variant="default" onclick={onRetry}>
          <span aria-hidden="true" class="ui-ic icon-[lucide--rotate-cw] size-3.5"></span>
          <span>{t('view.retry', 'Try again')}</span>
        </Button>
      {/if}
      <Button size="sm" variant="outline" onclick={clearCachedShellAndReload}>
        <span aria-hidden="true" class="ui-ic icon-[lucide--refresh-cw] size-3.5"></span>
        <span>{t('view.reload', 'Reload page')}</span>
      </Button>
    {/if}
  </div>
</div>
