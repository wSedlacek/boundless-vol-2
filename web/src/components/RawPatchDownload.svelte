<script lang="ts">
  import { onDestroy } from 'svelte';
  import { Button } from '$lib/components/ui/button';
  import UiIcon from '$lib/components/layout/UiIcon.svelte';
  import { downloadBlob } from '$lib/download';
  import { formatBytes, resolveReleaseParts } from '$lib/patcher-client';
  import type { PatchManifest, PatchReleaseEntry } from '$lib/patcher-types';
  import { createMultiPartStream } from '$lib/patch-stream';
  import { maybeGunzipStream } from '$lib/vcdiff';

  let {
    release,
    manifest,
    disabled,
  }: { release: PatchReleaseEntry | null; manifest: PatchManifest | null; disabled: boolean } = $props();
  let progress = $state<number | null>(null);
  let failed = $state(false);
  let controller: AbortController | undefined;
  onDestroy(() => controller?.abort());

  async function download() {
    if (!release || !manifest) {
      return;
    }
    if (controller) {
      controller.abort();
      return;
    }
    controller = new AbortController();
    const { signal } = controller;
    failed = false;
    progress = 0;
    try {
      const parts = resolveReleaseParts(release, manifest);
      const compressed = createMultiPartStream(parts, signal, (bytes, total) => {
        progress = Math.floor((100 * bytes) / total);
      });
      const { stream } = await maybeGunzipStream(compressed);
      const patch = await new Response(stream).blob();
      if (!signal.aborted) {
        if (!patch.size || (release.patchUncompressedSize && patch.size !== release.patchUncompressedSize)) {
          failed = true;
          return;
        }
        downloadBlob(patch, release.outputFilename + '.xdelta');
      }
    } catch {
      failed = !signal.aborted;
    } finally {
      controller = undefined;
      progress = null;
    }
  }
</script>

<div class="flex items-center justify-between gap-1 font-mono text-xs">
  <span class="truncate">{release ? release.outputFilename + '.xdelta' : '—'}</span>
  {#if release?.patchUncompressedSize}
    <span class="shrink-0">{formatBytes(release.patchUncompressedSize)}</span>
  {/if}
</div>
<Button
  variant="outline"
  size="sm"
  data-patch-control="raw"
  onclick={download}
  disabled={!release || !manifest || (disabled && progress === null)}
>
  {#if progress === null}
    <UiIcon icon="icon-[lucide--download]" />
    <span>Download raw patch</span>
  {:else}
    <span>Cancel</span>
    <span>{progress}%</span>
  {/if}
</Button>
<p class="text-xs text-muted-foreground">Apply this patch to Boundless Black 2 v1.1.0.</p>
{#if failed}
  <p role="alert" class="text-xs text-destructive">Patch download failed. Try again.</p>
{/if}
