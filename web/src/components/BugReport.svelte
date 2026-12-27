<script lang="ts">
  import { Effect } from 'effect';
  import { Button } from '$lib/components/ui/button';
  import UiIcon from '$lib/components/layout/UiIcon.svelte';
  import * as Card from '$lib/components/ui/card';
  import * as Collapsible from '$lib/components/ui/collapsible';
  import * as Field from '$lib/components/ui/field';
  import * as InputGroup from '$lib/components/ui/input-group';
  import * as RadioGroup from '$lib/components/ui/radio-group';
  import { Spinner } from '$lib/components/ui/spinner';
  import FilePicker from '$lib/components/ui-extras/file-picker/FilePicker.svelte';
  import { t } from '$lib/i18n';
  import { RELAY_URL } from '$lib/relay';
  import { reportBody } from '$lib/report-attachments';
  import { request } from '$lib/requests';

  let area = $state('web');
  let details = $state('');
  const uid = $props.id();
  const areas = $derived([
    { value: 'web', label: t('bug.web'), icon: 'icon-[lucide--globe]' },
    { value: 'patcher', label: t('bug.patcher'), icon: 'icon-[lucide--wrench]' },
    { value: 'nds', label: 'Nintendo DS', icon: 'icon-[lucide--gamepad-2]' },
    { value: '3ds', label: t('bug.3ds'), icon: 'icon-[lucide--gamepad-2]' },
  ]);
  let screenshot = $state<File>();
  let log = $state<File>();
  let status = $state<'idle' | 'sending' | 'failed' | 'limited' | 'invalid' | number>('idle');

  const sending = $derived(status === 'sending');

  function editing() {
    if (!sending) {
      status = 'idle';
    }
  }

  async function submit(event: SubmitEvent) {
    event.preventDefault();
    if (status === 'sending' || !details.trim()) {
      return;
    }
    status = 'sending';
    const body = await reportBody(area, details, screenshot, log).catch(() => null);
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
        screenshot = undefined;
        log = undefined;
      }
    } catch {
      status = 'failed';
    }
  }
</script>

<Card.Root class="gap-0 border border-border py-0">
  <Collapsible.Root>
    <Collapsible.Trigger
      class="group/report bg-transparent flex w-full cursor-pointer items-center gap-3 rounded-xl px-4 py-3 text-left transition-colors hover:bg-muted/50"
    >
      <span class="grid size-9 shrink-0 place-items-center rounded-lg bg-primary/15 text-amber-800 dark:text-amber-300">
        <UiIcon icon="icon-[lucide--bug]" class="size-5" />
      </span>
      <span class="text-sm font-bold">{t('bug.title')}</span>
      <span
        aria-hidden="true"
        class="icon-[lucide--chevron-down] ml-auto size-4 text-muted-foreground transition-transform group-aria-expanded/report:rotate-180 motion-reduce:transition-none"
      ></span>
    </Collapsible.Trigger>
    <Collapsible.Content class="animate-none!">
      <form onsubmit={submit} class="border-t border-border">
        <Card.Content class="grid gap-5 py-5 lg:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)] lg:gap-8">
          <div class="grid min-w-0 content-start gap-4">
            <Field.Set class="min-w-0 border-0 p-0 m-0">
              <Field.Legend variant="label" id={uid + '-area'}>{t('bug.area')}</Field.Legend>
              <RadioGroup.Root
                aria-labelledby={uid + '-area'}
                bind:value={area}
                disabled={sending}
                onValueChange={editing}
                class="grid-cols-2 gap-1 rounded-lg bg-muted p-1 sm:grid-cols-4"
              >
                {#each areas as option (option.value)}
                  <RadioGroup.Item
                    value={option.value}
                    class="flex min-h-10 items-center justify-center gap-1.5 rounded-md border border-transparent px-1 py-1.5 text-xs font-semibold leading-tight text-muted-foreground transition-colors hover:text-foreground bg-transparent aria-checked:border-primary aria-checked:bg-primary/20 aria-checked:text-foreground aria-checked:shadow-sm"
                  >
                    <UiIcon icon={option.icon} class="size-4 shrink-0" />
                    {option.label}
                  </RadioGroup.Item>
                {/each}
              </RadioGroup.Root>
            </Field.Set>
            <Field.Field>
              <Field.Label for={uid + '-details'}>{t('bug.details')}</Field.Label>
              <InputGroup.Root>
                <InputGroup.Textarea
                  id={uid + '-details'}
                  rows={4}
                  required
                  maxlength={3000}
                  bind:value={details}
                  oninput={editing}
                  disabled={sending}
                  aria-describedby={uid + '-hint'}
                />
              </InputGroup.Root>
              <Field.Description id={uid + '-hint'} class="m-0! text-xs">{t('bug.hint')}</Field.Description>
            </Field.Field>
          </div>
          <div class="grid min-w-0 content-start gap-4">
            <Field.Field>
              <FilePicker
                label={t('bug.image')}
                clearLabel={t('bug.clear')}
                icon="icon-[lucide--image]"
                accept="image/png,image/jpeg,image/webp,image/bmp,.bmp"
                bind:file={screenshot}
                disabled={sending}
                onchange={editing}
              />
              <Field.Description class="m-0! text-xs">{t('bug.resize')}</Field.Description>
            </Field.Field>
            <Field.Field>
              <FilePicker
                label={t('bug.log')}
                clearLabel={t('bug.clear')}
                icon="icon-[lucide--file-text]"
                accept=".otel.bin,.txt,.log,.jsonl"
                bind:file={log}
                disabled={sending}
                onchange={editing}
              />
              <Collapsible.Root class="text-xs leading-relaxed [overflow-wrap:anywhere]">
                <Collapsible.Trigger
                  class="group/help bg-transparent flex cursor-pointer items-center gap-1.5 rounded-md py-1 text-left font-semibold text-muted-foreground hover:text-foreground"
                >
                  <span
                    aria-hidden="true"
                    class="icon-[lucide--chevron-right] size-3.5 shrink-0 transition-transform group-aria-expanded/help:rotate-90 motion-reduce:transition-none"
                  ></span>
                  {t('bug.where')}
                </Collapsible.Trigger>
                <Collapsible.Content class="mt-1 grid gap-2 rounded-lg bg-muted/60 p-3">
                  <p class="m-0!">{t('bug.location')}</p>
                  <code class="whitespace-normal">3ds/pokebw-3ds/boundless-b2/telemetry.otel.bin</code>
                  <p class="m-0!">{t('bug.variant')}</p>
                  <p class="m-0!">{t('bug.previous')}</p>
                </Collapsible.Content>
              </Collapsible.Root>
            </Field.Field>
          </div>
        </Card.Content>
        <Card.Footer class="flex-wrap justify-end gap-3">
          <span
            role="status"
            class={[
              'mr-auto text-sm font-medium empty:hidden',
              { 'text-destructive': status === 'failed' || status === 'invalid' || status === 'limited' },
            ]}
          >
            {#if typeof status === 'number'}{t('bug.sent')} #{status}
            {:else if status === 'failed'}{t('bug.failed')}
            {:else if status === 'invalid'}{t('bug.invalid')}
            {:else if status === 'limited'}{t('bug.limited')}{/if}
          </span>
          <Button type="submit" size="lg" class="w-full sm:w-auto" disabled={!details.trim() || sending}>
            {#if sending}<Spinner />{t('bug.sending')}{:else}<UiIcon icon="icon-[lucide--send]" />{t('bug.send')}{/if}
          </Button>
        </Card.Footer>
      </form>
    </Collapsible.Content>
  </Collapsible.Root>
</Card.Root>
