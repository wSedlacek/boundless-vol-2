<script lang="ts">
  import { Effect } from 'effect';
  import { Button } from '$lib/components/ui/button';
  import { NativeSelect, NativeSelectOption } from '$lib/components/ui/native-select';
  import { t } from '$lib/i18n';
  import { RELAY_URL } from '$lib/relay';
  import { reportBody } from '$lib/report-attachments';
  import { request } from '$lib/requests';

  let area = $state('web');
  let details = $state('');
  let screenshots = $state<FileList>();
  let logs = $state<FileList>();
  let status = $state<'idle' | 'sending' | 'failed' | 'limited' | 'invalid' | number>('idle');

  async function submit(event: SubmitEvent) {
    event.preventDefault();
    if (status === 'sending' || !details.trim()) {
      return;
    }
    status = 'sending';
    const body = await reportBody(area, details, screenshots?.[0], logs?.[0]).catch(() => null);
    if (!body) {
      status = 'invalid';
      return;
    }
    try {
      status = await Effect.runPromise(
        request(
          `${RELAY_URL}/api/v1/bug-reports`,
          async (response) => {
            if (response.status === 429) {
              return 'limited' as const;
            }
            if (response.status === 400 || response.status === 413) {
              return 'invalid' as const;
            }
            if (response.status !== 201) {
              return 'failed' as const;
            }
            const receipt: unknown = await response.json();
            return receipt && typeof receipt === 'object' && 'id' in receipt && typeof receipt.id === 'number'
              ? receipt.id
              : ('failed' as const);
          },
          {
            timeoutMs: 60_000,
            init: {
              method: 'POST',
              body,
              referrerPolicy: 'no-referrer',
            },
          },
        ),
      );
      if (typeof status === 'number') {
        details = '';
        screenshots = new DataTransfer().files;
        logs = new DataTransfer().files;
      }
    } catch {
      status = 'failed';
    }
  }
</script>

<details class="my-4 max-w-xl rounded-lg border border-border bg-card text-sm text-foreground">
  <summary class="cursor-pointer px-4 py-3 font-semibold">{t('bug.title')}</summary>
  <form class="grid gap-3 px-4 pb-4" onsubmit={submit}>
    <label class="grid gap-1.5">
      {t('bug.area')}
      <NativeSelect bind:value={area} disabled={status === 'sending'}>
        <NativeSelectOption value="web">{t('bug.web')}</NativeSelectOption>
        <NativeSelectOption value="patcher">{t('bug.patcher')}</NativeSelectOption>
        <NativeSelectOption value="nds">Nintendo DS</NativeSelectOption>
        <NativeSelectOption value="3ds">{t('bug.3ds')}</NativeSelectOption>
      </NativeSelect>
    </label>
    <label class="grid gap-1.5">
      {t('bug.details')}
      <textarea
        class="w-full resize-y rounded-md border border-input bg-background p-3 text-base"
        rows="5"
        required
        maxlength="3000"
        bind:value={details}
        oninput={() => {
          if (typeof status === 'number') {
            status = 'idle';
          }
        }}
        disabled={status === 'sending'}
        aria-describedby="bug-hint"></textarea>
    </label>
    <p id="bug-hint" class="text-xs leading-relaxed text-muted-foreground">{t('bug.hint')}</p>
    <div class="grid min-w-0 gap-3 border-t border-border pt-3">
      <label class="grid min-w-0 gap-1.5">
        {t('bug.image')}
        <input
          class="w-full min-w-0 text-xs file:mr-2 file:rounded-md file:bg-secondary file:p-2 file:text-foreground"
          type="file"
          accept="image/png,image/jpeg,image/webp,image/bmp,.bmp"
          bind:files={screenshots}
          disabled={status === 'sending'}
        />
        <span class="text-xs text-muted-foreground">{t('bug.resize')}</span>
      </label>
      <label class="grid min-w-0 gap-1.5">
        {t('bug.log')}
        <input
          class="w-full min-w-0 text-xs file:mr-2 file:rounded-md file:bg-secondary file:p-2 file:text-foreground"
          type="file"
          accept=".otel.bin,.txt,.log,.jsonl"
          bind:files={logs}
          disabled={status === 'sending'}
        />
      </label>
      <details class="text-xs leading-relaxed [overflow-wrap:anywhere]">
        <summary class="cursor-pointer font-semibold text-foreground underline underline-offset-2">
          {t('bug.where')}
        </summary>
        <div class="mt-2 grid gap-2">
          <p>{t('bug.location')}</p>
          <code>3ds/pokebw-3ds/boundless-b2/telemetry.otel.bin</code>
          <p>{t('bug.variant')}</p>
          <p>{t('bug.previous')}</p>
        </div>
      </details>
      {#if screenshots?.length || logs?.length}
        <Button
          type="button"
          variant="outline"
          disabled={status === 'sending'}
          onclick={() => {
            screenshots = new DataTransfer().files;
            logs = new DataTransfer().files;
            status = 'idle';
          }}
        >
          {t('bug.clear')}
        </Button>
      {/if}
    </div>
    <div class="flex flex-wrap items-center gap-3">
      <Button type="submit" disabled={!details.trim() || status === 'sending'}>
        {status === 'sending' ? t('bug.sending') : t('bug.send')}
      </Button>
      <span role="status">
        {#if typeof status === 'number'}{t('bug.sent')} #{status}
        {:else if status === 'failed'}{t('bug.failed')}
        {:else if status === 'invalid'}{t('bug.invalid')}
        {:else if status === 'limited'}{t('bug.limited')}{/if}
      </span>
    </div>
  </form>
</details>
