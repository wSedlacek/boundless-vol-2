<script lang="ts">
  import PatcherHeader from './PatcherHeader.svelte';
  import * as RadioGroup from '$lib/components/ui/radio-group';
  import { Label } from '$lib/components/ui/label';
  import EffectTask from './EffectTask.svelte';
  import { Effect } from 'effect';
  import { untrack } from 'svelte';
  import { MediaQuery } from 'svelte/reactivity';
  import { optional } from '$lib/tasks';
  import { isNode } from '$lib/dom-guards';
  import { Progress } from '$lib/components/ui/progress';
  import { Alert } from '$lib/components/ui/alert';
  import { Button, buttonVariants } from '$lib/components/ui/button';
  import { Input } from '$lib/components/ui/input';
  import { CopyButton } from '$lib/components/ui-extras/copy-button/index.js';

  import type {
    FileInspectResult,
    PatchCompanionSpec,
    PatchDoneResult,
    PatchManifest,
    PatchProgressEvent,
    PatchReleaseEntry,
    RomInspectResult,
  } from '../lib/patcher-types';
  import {
    applyPatchInWorker,
    cleanupStaleOpfsTempFiles,
    formatBytes,
    inspectFileInWorker,
    inspectRomInWorker,
    loadPatchManifest,
    promptSaveFileHandle,
    resolveReleaseParts,
    supportsSaveFilePicker,
    triggerResultDownload,
  } from '../lib/patcher-client';
  import type { ApplyPatchJob } from '../lib/patcher-client';
  import { appState, consumePendingPatcherDrop, showGuideToast } from '../lib/state.svelte';
  import { classifyDroppedFiles, extractDroppedFiles } from '../lib/drop-router';
  import {
    CLEAN_B2_SHA256,
    CLEAN_B2_SIZE,
    pickInitialFormState,
    resolveCompanionSpec,
    resolvePatcherRelease,
  } from '../lib/patcher-form';
  import type { OutputPlatform } from '../lib/patcher-form';

  type RomSlotKey = 'black2' | 'custom';

  interface CachedRomEntry {
    file: File;
    info: RomInspectResult;
  }

  interface PipelineStep {
    readonly id: string;
    readonly num: string;
    readonly label: string;
    readonly state: 'pending' | 'active' | 'done';
  }

  // Remember inspected ROMs per input family so platform toggles restore without re-hashing.
  let cachedRoms = $state.raw<Partial<Record<RomSlotKey, CachedRomEntry>>>({});

  let romFile = $state.raw<File | null>(null);
  let romInfo = $state.raw<RomInspectResult | null>(null);
  let romInspecting = $state(false);
  let romInspectProgress = $state.raw<PatchProgressEvent | null>(null);
  let romError = $state('');

  // Shared companion patch (e.g. boundless-black-2-v1.1.0.xdelta)
  let companionFile = $state.raw<File | null>(null);
  let companionInfo = $state.raw<FileInspectResult | null>(null);
  let companionInspecting = $state(false);
  let companionInspectProgress = $state.raw<PatchProgressEvent | null>(null);
  let companionError = $state('');

  let patching = $state(false);
  let patchProgress = $state.raw<PatchProgressEvent | null>(null);
  let patchResult = $state.raw<PatchDoneResult | null>(null);
  let patchError = $state('');
  let activeJob: ApplyPatchJob | null = null;

  let dragRomOver = $state(false);
  let dragCompanionOver = $state(false);

  const MANIFEST_TTL_MS = 5 * 60_000;
  let manifest = $state.raw<PatchManifest | null>(null);
  let manifestPending = $state(true);
  let manifestError = $state(false);
  let manifestRetrySeq = $state(0);
  let manifestFetchedAt = 0;

  const manifestLoaded = $derived(!manifestPending);

  const manifestTask = $derived.by(() => {
    const retrySeq = manifestRetrySeq;

    return Effect.suspend(() => {
      if (retrySeq === 0 && manifest && Date.now() - manifestFetchedAt < MANIFEST_TTL_MS) {
        return Effect.void;
      }

      return Effect.callback<void>((resume) => {
        const controller = new AbortController();

        void (async () => {
          manifestError = false;

          if (!manifest) {
            manifestPending = true;
          }

          for (let attempt = 0; attempt < 2; attempt++) {
            try {
              const data = await Effect.runPromise(loadPatchManifest, { signal: controller.signal });

              if (controller.signal.aborted) {
                return;
              }

              manifest = data;
              manifestFetchedAt = Date.now();
              manifestPending = false;
              manifestError = false;
              resume(Effect.void);

              return;
            } catch {
              if (controller.signal.aborted) {
                return;
              }

              if (attempt === 1) {
                manifestPending = false;
                manifestError = true;
                resume(Effect.void);
              }
            }
          }
        })();

        return Effect.sync(() => {
          controller.abort();
        });
      });
    });
  });

  function retryManifest(): void {
    manifestRetrySeq += 1;
  }

  let chosenVolume = $state<1 | 2 | null>(null);
  const initial = $derived(pickInitialFormState(manifest?.releases));
  const volume = $derived(chosenVolume ?? initial.volume);
  const volumeLabel = $derived(volume === 1 ? 'Vol. I' : 'Vol. II');

  let chosenPlatform = $state<OutputPlatform | null>(null);
  const outputPlatform = $derived(chosenPlatform ?? initial.platform);

  const selectedRelease = $derived<PatchReleaseEntry | null>(
    resolvePatcherRelease(manifest?.releases, outputPlatform, volume),
  );

  // Always required: ROM + Boundless Black 2 patch are chained with our hosted delta
  const companionSpec = $derived<PatchCompanionSpec | null>(resolveCompanionSpec(selectedRelease));

  const hasOfficialReleases = $derived<boolean>((manifest?.releases?.length ?? 0) > 0);

  const hasNdsOption = $derived<boolean>(
    !hasOfficialReleases || Boolean(resolvePatcherRelease(manifest?.releases, 'nds-rom', volume)),
  );

  const hasCiaOption = $derived<boolean>(
    !hasOfficialReleases || Boolean(resolvePatcherRelease(manifest?.releases, '3ds-cia', volume)),
  );

  function slotKeyForRelease(rel: PatchReleaseEntry | null): RomSlotKey {
    return rel ? 'black2' : 'custom';
  }

  const expectedInputTitle = $derived<string>(
    selectedRelease?.expectedInputTitle || 'Pokémon Black 2 (USA, Europe).nds',
  );

  const expectedInputGameCode = $derived<string>(selectedRelease?.expectedInputGameCode || 'IREO');
  const expectedInputSize = $derived<number>(selectedRelease?.expectedInputSize || CLEAN_B2_SIZE);
  const expectedInputSha256 = $derived<string>((selectedRelease?.expectedInputSha256 || CLEAN_B2_SHA256).toLowerCase());
  const expectedInputShortName = $derived<string>('Clean Black 2');

  const hasHostedParts = $derived<boolean>(
    selectedRelease !== null && Array.isArray(selectedRelease.parts) && selectedRelease.parts.length > 0,
  );

  const romMatchState = $derived<'none' | 'checking' | 'exact' | 'trimmed-ok' | 'mismatch'>(
    (() => {
      if (romInspecting) {
        return 'checking';
      }

      if (!romInfo) {
        return 'none';
      }

      if (romInfo.rawSha256 === expectedInputSha256) {
        return 'exact';
      }

      if (
        romInfo.isTrimmed &&
        romInfo.virtualSize === expectedInputSize &&
        romInfo.paddedSha256 === expectedInputSha256
      ) {
        return 'trimmed-ok';
      }

      return 'mismatch';
    })(),
  );

  const companionMatchState = $derived<'none' | 'checking' | 'exact' | 'mismatch'>(
    (() => {
      if (!companionSpec) {
        return 'none';
      }

      if (companionInspecting) {
        return 'checking';
      }

      if (!companionInfo) {
        return 'none';
      }

      return companionInfo.sha256 === companionSpec.sha256.toLowerCase() ? 'exact' : 'mismatch';
    })(),
  );

  const targetReady = $derived<boolean>(hasHostedParts);

  const companionReady = $derived<boolean>(
    !companionSpec ||
      (Boolean(companionFile) && Boolean(companionInfo) && !companionInspecting && companionMatchState === 'exact'),
  );

  const romReady = $derived<boolean>(
    Boolean(romFile) &&
      Boolean(romInfo) &&
      !romInspecting &&
      (romMatchState === 'exact' || romMatchState === 'trimmed-ok'),
  );

  const inputsReady = $derived<boolean>(romReady && companionReady);

  const outputExt = $derived<'.nds' | '.cia'>(outputPlatform === '3ds-cia' ? '.cia' : '.nds');
  const outputName = $derived(selectedRelease?.outputFilename || `bb2_vol${volume}${outputExt}`);

  const canStartPatch = $derived<boolean>(
    (() => {
      if (patching || romInspecting || companionInspecting || !romFile || !romInfo) {
        return false;
      }

      if (!selectedRelease || !hasHostedParts) {
        return false;
      }

      const romOk = romMatchState === 'exact' || romMatchState === 'trimmed-ok';

      return romOk && companionReady;
    })(),
  );

  const disabledReason = $derived<string>(
    (() => {
      if (patching || canStartPatch) {
        return '';
      }

      if (romInspecting) {
        return 'Verifying your .nds ROM checksum…';
      }

      if (companionInspecting) {
        return `Verifying ${companionSpec?.filename || 'companion patch'} checksum…`;
      }

      if (!romFile) {
        return `Select or drop your ${expectedInputTitle} in Step 02 first.`;
      }

      if (!romInfo) {
        return 'Resolve the ROM error in Step 02 before building.';
      }

      if (romMatchState === 'mismatch') {
        return `Your .nds SHA-256 does not match ${expectedInputTitle}. Supply a clean Pokémon Black 2 ROM.`;
      }

      if (companionSpec && !companionFile) {
        return `Select or drop ${companionSpec.filename} in Step 02 to continue.`;
      }

      if (companionSpec && companionMatchState === 'mismatch') {
        return `Your companion patch SHA-256 does not match ${companionSpec.filename}. Use the official v1.1.0 release.`;
      }

      if (!hasHostedParts) {
        return companionSpec
          ? `Hosted release patches are coming soon. Your ROM and ${companionSpec.title} are verified.`
          : 'Hosted release patches are coming soon. Your ROM is verified.';
      }

      if (!selectedRelease) {
        return `The ${volumeLabel} ${outputPlatform === '3ds-cia' ? 'New 3DS CIA' : 'DS ROM'} patch is not published yet. Your files are verified and ready.`;
      }

      return '';
    })(),
  );

  const canDirectSave = typeof window !== 'undefined' && supportsSaveFilePicker();

  function parseInlineCode(text: string): Array<{ code: boolean; text: string }> {
    const parts = String(text || '').split(/(`[^`]+`)/g);

    return parts
      .filter((p) => p.length > 0)
      .map((p) =>
        p.startsWith('`') && p.endsWith('`') ? { code: true, text: p.slice(1, -1) } : { code: false, text: p },
      );
  }

  const compactStepper = new MediaQuery('(max-width: 640px)');

  const patcherSteps = $derived<ReadonlyArray<PipelineStep>>([
    {
      id: 'configure',
      num: '01',
      label: compactStepper.current ? 'Configure' : 'Configure Build',
      state: targetReady ? 'done' : 'active',
    },
    {
      id: 'inputs',
      num: '02',
      label: compactStepper.current ? 'Files' : 'Supply Files',
      state: inputsReady ? 'done' : targetReady ? 'active' : 'pending',
    },
    {
      id: 'build',
      num: '03',
      label: compactStepper.current ? 'Build' : 'Build & Save',
      state: patchResult ? 'done' : canStartPatch || patching ? 'active' : 'pending',
    },
  ]);

  function notifyCopy(label: string, status: 'success' | 'failure'): void {
    if (status === 'success') {
      showGuideToast(`Copied ${label}`, 'ok');
    } else {
      showGuideToast('Clipboard unavailable in this browser context', 'err');
    }
  }

  const preparePatcher = optional(cleanupStaleOpfsTempFiles).pipe(Effect.asVoid);

  const dropTask = $derived.by(() => {
    void appState.patcherDropSeq;

    return Effect.sync(() => {
      const { rom, patch } = consumePendingPatcherDrop();

      if (patch) {
        if (untrack(() => companionSpec)) {
          void handleCompanionPicked(patch);
        } else {
          showGuideToast('Drop the Boundless Black 2 companion patch once a release is selected.', 'err');
        }
      }

      if (rom) {
        void handleRomPicked(rom);
      }
    });
  });

  function syncRomForForm(): void {
    patchError = '';
    patchResult = null;
    romError = '';

    const nextRel = selectedRelease;
    const nextSlot = slotKeyForRelease(nextRel);
    const cached = cachedRoms[nextSlot];

    if (cached) {
      romFile = cached.file;
      romInfo = cached.info;
    } else if (nextSlot !== 'custom' && romInfo) {
      const nextSha = (nextRel?.expectedInputSha256 || CLEAN_B2_SHA256).toLowerCase();
      const nextSize = nextRel?.expectedInputSize || CLEAN_B2_SIZE;

      const matchesNew =
        romInfo.rawSha256 === nextSha ||
        (romInfo.isTrimmed && romInfo.virtualSize === nextSize && romInfo.paddedSha256 === nextSha);

      if (!matchesNew) {
        romFile = null;
        romInfo = null;
      }
    }
  }

  function setVolume(value: string): void {
    const next = value === '1' ? 1 : 2;
    if (patching || volume === next) {
      return;
    }
    chosenVolume = next;
    syncRomForForm();
  }

  function setOutputPlatform(next: OutputPlatform): void {
    if (patching || outputPlatform === next) {
      return;
    }

    chosenPlatform = next;
    syncRomForForm();
  }

  async function handleRomPicked(file: File | null | undefined): Promise<void> {
    if (!file || patching) {
      return;
    }

    romFile = file;
    romInfo = null;
    romError = '';
    patchError = '';
    patchResult = null;
    romInspecting = true;
    romInspectProgress = null;

    try {
      const info = await inspectRomInWorker(file, {
        expectedSize: expectedInputSize,
        onProgress(p) {
          romInspectProgress = p;
        },
      });

      romInfo = info;

      if (
        info.rawSha256 === CLEAN_B2_SHA256 ||
        (info.isTrimmed && info.virtualSize === CLEAN_B2_SIZE && info.paddedSha256 === CLEAN_B2_SHA256)
      ) {
        cachedRoms = { ...cachedRoms, black2: { file, info } };
      }
    } catch (error) {
      romError = error instanceof Error ? error.message : String(error);
    } finally {
      romInspecting = false;
      romInspectProgress = null;
    }
  }

  async function handleCompanionPicked(file: File | null | undefined): Promise<void> {
    if (!file || patching) {
      return;
    }

    companionFile = file;
    companionInfo = null;
    companionError = '';
    patchError = '';
    patchResult = null;
    companionInspecting = true;
    companionInspectProgress = null;

    try {
      const info = await inspectFileInWorker(file, {
        onProgress(p) {
          companionInspectProgress = p;
        },
      });

      companionInfo = info;
    } catch (error) {
      companionError = error instanceof Error ? error.message : String(error);
    } finally {
      companionInspecting = false;
      companionInspectProgress = null;
    }
  }

  function onRomInputChange(e: Event): void {
    const input = e.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    input.value = '';

    if (file) {
      handleRomPicked(file);
    }
  }

  function onCompanionInputChange(e: Event): void {
    const input = e.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    input.value = '';

    if (file) {
      handleCompanionPicked(file);
    }
  }

  function onRomDragEnter(e: DragEvent): void {
    e.preventDefault();
    dragRomOver = true;
  }

  function onRomDragOver(e: DragEvent): void {
    e.preventDefault();

    if (e.dataTransfer) {
      e.dataTransfer.dropEffect = 'copy';
    }

    dragRomOver = true;
  }

  function onRomDragLeave(e: DragEvent): void {
    const target = e.currentTarget as HTMLElement | null;

    if (target && isNode(e.relatedTarget) && target.contains(e.relatedTarget)) {
      return;
    }

    dragRomOver = false;
  }

  function onRomDrop(e: DragEvent): void {
    e.preventDefault();
    e.stopPropagation();
    dragRomOver = false;
    const files = extractDroppedFiles(e.dataTransfer);

    if (files.length === 0) {
      return;
    }

    const { saveFile, romFile: droppedRom, patchFile, unknownFiles } = classifyDroppedFiles(files);

    if (saveFile && typeof (window as any).__bb2HandleDroppedFiles === 'function') {
      (window as any).__bb2HandleDroppedFiles([saveFile]);
    }

    if (patchFile) {
      if (companionSpec) {
        handleCompanionPicked(patchFile);
      } else {
        showGuideToast('Select an official release first, then drop the Boundless Black 2 companion patch.', 'err');
      }
    }

    if (droppedRom) {
      handleRomPicked(droppedRom);
    } else if (!patchFile && !saveFile && unknownFiles[0]) {
      handleRomPicked(unknownFiles[0]);
    }
  }

  function onCompanionDragEnter(e: DragEvent): void {
    e.preventDefault();
    dragCompanionOver = true;
  }

  function onCompanionDragOver(e: DragEvent): void {
    e.preventDefault();

    if (e.dataTransfer) {
      e.dataTransfer.dropEffect = 'copy';
    }

    dragCompanionOver = true;
  }

  function onCompanionDragLeave(e: DragEvent): void {
    const target = e.currentTarget as HTMLElement | null;

    if (target && isNode(e.relatedTarget) && target.contains(e.relatedTarget)) {
      return;
    }

    dragCompanionOver = false;
  }

  function onCompanionDrop(e: DragEvent): void {
    e.preventDefault();
    e.stopPropagation();
    dragCompanionOver = false;
    const files = extractDroppedFiles(e.dataTransfer);

    if (files.length === 0) {
      return;
    }

    const { saveFile, romFile: droppedRom, patchFile, unknownFiles } = classifyDroppedFiles(files);

    if (saveFile && typeof (window as any).__bb2HandleDroppedFiles === 'function') {
      (window as any).__bb2HandleDroppedFiles([saveFile]);
    }

    if (droppedRom) {
      handleRomPicked(droppedRom);
    }

    if (patchFile) {
      handleCompanionPicked(patchFile);
    } else if (!droppedRom && !saveFile && unknownFiles[0]) {
      handleCompanionPicked(unknownFiles[0]);
    }
  }

  async function startPatch(): Promise<void> {
    if (!canStartPatch || !romFile || !romInfo) {
      return;
    }

    patchError = '';
    patchResult = null;

    const outputFilename = outputName;

    let saveHandle: any = null;

    if (canDirectSave) {
      try {
        saveHandle = await promptSaveFileHandle(outputFilename);
      } catch (error: any) {
        if (error?.name === 'AbortError') {
          return;
        }

        saveHandle = null;
      }
    }

    let initialDetail = 'Connecting to patch stream...';

    if (companionSpec?.mode === 'chain') {
      initialDetail = `Stage 1/2: Applying ${companionSpec.stage1OutputLabel || companionSpec.filename}...`;
    } else if (companionSpec?.mode === 'composite') {
      initialDetail = 'Preparing 3-way merge stream...';
    }

    patching = true;
    patchProgress = {
      phase: companionSpec?.mode === 'chain' ? 'stage-1' : 'download-patch',
      stageIndex: 1,
      stageCount: companionSpec?.mode === 'chain' ? 2 : 1,
      fraction: 0,
      bytesDone: 0,
      bytesTotal: selectedRelease?.outputSize || 0,
      detail: initialDetail,
    };

    const virtualRomSize =
      romMatchState === 'trimmed-ok' && selectedRelease ? selectedRelease.expectedInputSize : romFile.size;

    const parts = selectedRelease ? resolveReleaseParts(selectedRelease, manifest) : undefined;

    const job = applyPatchInWorker({
      romFile,
      virtualRomSize,
      companionFile: companionSpec && companionFile ? companionFile : undefined,
      companionMode: companionSpec?.mode,
      companionStage1ExpectedSize: companionSpec?.stage1OutputSize,
      companionStage1ExpectedSha256: companionSpec?.stage1OutputSha256,
      companionStage1Label: companionSpec?.stage1OutputLabel,
      parts,
      totalPatchSize: selectedRelease?.patchSize,
      expectedOutputSize: selectedRelease?.outputSize,
      expectedOutputSha256: selectedRelease?.outputSha256,
      outputFilename,
      saveHandle,
      onProgress(p) {
        patchProgress = p;
      },
    });

    activeJob = job;

    try {
      const res = await job.promise;
      patchResult = res;

      if (res.delivery === 'fs-handle') {
        showGuideToast(`Saved ${res.outputFilename} directly to disk!`, 'ok');
      } else {
        await triggerResultDownload(res);
        showGuideToast(`Built ${res.outputFilename}; download started!`, 'ok');
      }
    } catch (error: any) {
      if (error?.name === 'AbortError') {
        patchError = 'Patching cancelled.';
      } else {
        patchError = error instanceof Error ? error.message : String(error);
      }
    } finally {
      patching = false;
      activeJob = null;
    }
  }

  function cancelPatch(): void {
    activeJob?.cancel();
  }

  async function redownloadResult(): Promise<void> {
    if (!patchResult || patchResult.delivery === 'fs-handle') {
      return;
    }

    try {
      await triggerResultDownload(patchResult);
    } catch (error) {
      patchError = error instanceof Error ? error.message : String(error);
    }
  }
</script>

<EffectTask task={preparePatcher} />
<EffectTask task={dropTask} />
{#if appState.view === 'patcher' && !patching}
  <EffectTask task={manifestTask} />
{/if}

<section id="vol-patcher" class="patch-wrap" aria-label="Client-Side ROM &amp; 3DS CIA Patcher">
  <PatcherHeader />

  <!-- Flush 3-Column Swiss Hairline Pipeline Stepper -->
  <nav class="patch-stepper" aria-label="Patching progress overview">
    <ol class="patch-stepper-list grid grid-cols-3 divide-x divide-border m-0 p-0 list-none">
      {#each patcherSteps as step (step.id)}
        <li class="patch-step-cell" data-state={step.state} aria-current={step.state === 'active' ? 'step' : undefined}>
          {#if step.state === 'done'}
            <span class="patch-step-check" aria-hidden="true">
              <span class="ui-ic icon-[lucide--check]"></span>
            </span>
          {:else}
            <span class="patch-step-num" aria-hidden="true">{step.num}</span>
          {/if}
          <span class="patch-step-lbl">{step.label}</span>
        </li>
      {/each}
    </ol>
  </nav>

  <!-- Unified Obsidian v2 Swiss Hairline Workbench Shell -->
  <div class="patch-workbench border border-border rounded-[8px] bg-card overflow-hidden">
    <div class="patch-grid grid grid-cols-1 lg:grid-cols-12 gap-px bg-border">
      <!-- LEFT COLUMN (01 · CONFIGURE BUILD) -->
      <div class="patch-card patch-col-config lg:col-span-5 bg-card flex flex-col min-w-0">
        <div class="patch-sec-hdr">
          <div class="patch-sec-id">
            <span class="patch-sec-num">01</span>
            <span aria-hidden="true" class="patch-sec-dot">·</span>
            <h2 class="patch-sec-title">Configure Build</h2>
          </div>
          <span
            class={[
              'patch-status-tag',
              {
                'loading-preview': manifestPending,
                'is-ok': targetReady,
              },
            ]}
          >
            {#if manifestPending}
              Loading…
            {:else if manifestError && !manifest}
              Unavailable
            {:else if hasHostedParts}
              Hosted Ready
            {:else}
              Coming Soon
            {/if}
          </span>
        </div>

        {#if manifestError}
          <div class="px-4 pt-3">
            <Alert role="alert" class="flex items-center justify-between gap-3 py-2 px-3 rounded-[6px]">
              <span class="text-xs">Could not load the release list.</span>
              <Button variant="outline" size="xs" onclick={retryManifest}>Retry</Button>
            </Alert>
          </div>
        {/if}

        <div class="flex flex-wrap items-center justify-between gap-2 border-b border-border px-4 py-2.5">
          <span
            id="patch-volume-label"
            class="shrink-0 whitespace-nowrap font-mono text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground"
          >
            Game volume
          </span>
          <RadioGroup.Root
            value={String(volume)}
            onValueChange={setVolume}
            aria-labelledby="patch-volume-label"
            class="ml-auto w-fit grid-cols-2 gap-0.5 rounded-[7px] border border-border bg-background p-[3px]"
          >
            {#each [1, 2] as choice (choice)}
              <RadioGroup.Item
                value={String(choice)}
                disabled={patching ||
                  !manifestLoaded ||
                  !manifest?.releases.some(
                    (r) => r.volume === choice && r.has3dBackgrounds && r.platform === outputPlatform,
                  )}
                class={[
                  'flex min-h-8 min-w-16 appearance-none items-center justify-center rounded-[4px] border-0 px-3 text-[13px] font-semibold leading-none transition-colors focus-visible:outline-2! focus-visible:outline-offset-1! focus-visible:outline-ring! focus-visible:ring-0 disabled:cursor-not-allowed pointer-coarse:min-h-10',
                  volume === choice
                    ? 'bg-primary text-primary-foreground'
                    : 'bg-transparent text-muted-foreground hover:bg-surface-elevated hover:text-foreground',
                ]}
              >
                {choice === 1 ? 'Vol. I' : 'Vol. II'}
              </RadioGroup.Item>
            {/each}
          </RadioGroup.Root>
        </div>

        <!-- Both options stay mounted before the manifest arrives for 0.000 CLS -->
        <div class="px-4 pt-3 pb-2 flex items-center justify-between gap-2">
          <div
            id="patch-output-label"
            class="font-mono text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground"
          >
            Output Format
          </div>
          <span class="font-mono text-[10px] text-muted-foreground uppercase tracking-[0.06em]">
            {outputPlatform === '3ds-cia' ? 'New 3DS' : 'Nintendo DS'}
          </span>
        </div>

        <RadioGroup.Root
          value={outputPlatform}
          onValueChange={(v) => setOutputPlatform(v as OutputPlatform)}
          class="pform-choices grid grid-cols-2 gap-px bg-border border-y border-border"
          aria-labelledby="patch-output-label"
          aria-busy={!manifestLoaded}
        >
          <RadioGroup.Item
            value="nds-rom"
            class={['pform-choice', { active: outputPlatform === 'nds-rom' }]}
            disabled={!manifestLoaded || patching || !hasNdsOption}
          >
            <div class="flex items-center justify-between gap-1.5 min-w-0">
              <span class="pform-ch-title">DS ROM</span>
              <span class="pform-pill is-nds">.NDS</span>
            </div>
            <span class="pform-ch-desc">melonDS, Delta, RetroArch &amp; TWiLight Menu++</span>
            <ul class="pform-ch-feats">
              <li>Native DS resolution &amp; timing</li>
              <li>Clean <code>Black 2.nds</code> + BB2 <code>.xdelta</code></li>
              <li>{volume === 1 ? 'Chained BB2 + Vol. I patch' : 'Chained BB2 + Vol. II patch'}</li>
            </ul>
          </RadioGroup.Item>

          <RadioGroup.Item
            value="3ds-cia"
            class={['pform-choice', { active: outputPlatform === '3ds-cia' }]}
            disabled={!manifestLoaded || patching || !hasCiaOption}
          >
            <div class="flex items-center justify-between gap-1.5 min-w-0">
              <span class="pform-ch-title">New 3DS</span>
              <span class="pform-pill is-cia">.CIA</span>
            </div>
            <span class="pform-ch-desc">Widescreen, 3D depth, speed-up &amp; LiveSync</span>
            <ul class="pform-ch-feats">
              <li>Installable New 3DS CIA</li>
              <li>Clean <code>Black 2.nds</code> + BB2 <code>.xdelta</code></li>
              <li>
                {#if manifestLoaded && !hasCiaOption}
                  <span class="text-warning font-semibold">Coming soon</span>
                {:else}
                  {volume === 1 ? 'Chained BB2 + Vol. I patch' : 'Chained BB2 + Vol. II patch'}
                {/if}
              </li>
            </ul>
          </RadioGroup.Item>
        </RadioGroup.Root>

        {#if manifestPending || selectedRelease}
          <div class="pform-summary border-b border-border px-4 py-3 flex flex-col gap-2 bg-card">
            <div class="flex min-h-5 items-center justify-between gap-2">
              <span class="font-mono text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground">
                Build Spec
              </span>
              {#if selectedRelease}
                <span class="pform-sum-ver">v{selectedRelease.version}</span>
              {/if}
            </div>
            <dl class="pform-sum-grid m-0 flex flex-col gap-1.5">
              <div class="pform-sum-row">
                <dt>Output</dt>
                <dd class="is-mono">{selectedRelease?.outputFilename ?? '—'}</dd>
              </div>
              <div class="pform-sum-row">
                <dt>Base ROM</dt>
                <dd>Pokémon Black 2 (<code>{expectedInputGameCode}</code>)</dd>
              </div>
              {#if companionSpec}
                <div class="pform-sum-row">
                  <dt>Patch</dt>
                  <dd class="is-mono">{companionSpec.filename}</dd>
                </div>
              {/if}
              <div class="pform-sum-row">
                <dt>Delta</dt>
                <dd class="inline-flex items-center gap-1">
                  {#if !selectedRelease}
                    <span>—</span>
                  {:else if selectedRelease.patchSize > 0}
                    <span>{formatBytes(selectedRelease.patchSize)}</span>
                    {#if selectedRelease.outputSize > 0}
                      <span aria-hidden="true" class="ui-ic pl2-chev icon-[lucide--chevron-right]"></span>
                      <span>{formatBytes(selectedRelease.outputSize)}</span>
                    {/if}
                  {:else}
                    <span>Not hosted yet</span>
                  {/if}
                </dd>
              </div>
              <div class="pform-sum-row">
                <dt>Title ID</dt>
                <dd class="is-mono">{selectedRelease?.titleId ?? '—'}</dd>
              </div>
            </dl>

            {#if selectedRelease && !hasHostedParts}
              <div class="pform-unhosted">
                <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--triangle-alert]"></span>
                <span>
                  CDN chunks not published yet. Generate locally via
                  <code>make release-web-local</code>.
                </span>
              </div>
            {/if}
          </div>
        {/if}

        <!-- Matte Build Pipeline Strip -->
        {#if companionSpec}
          <div class="patch-pipeline-note">
            <div class="pl2-flow flex items-center flex-wrap gap-1.5" aria-label="Patch pipeline flow">
              {#if companionSpec.mode === 'chain'}
                <span class="pl2-node">Black 2.nds</span>
                <span class="pl2-sep" aria-hidden="true">+</span>
                <span class="pl2-node">BB2 v1.1.0</span>
                <span aria-hidden="true" class="ui-ic pl2-chev icon-[lucide--chevron-right]"></span>
                <span class="pl2-node is-accent">{volume === 1 ? 'Vol. I Delta' : 'Vol. II Delta'}</span>
                <span aria-hidden="true" class="ui-ic pl2-chev icon-[lucide--chevron-right]"></span>
                <span class="pl2-node is-done">{outputExt}</span>
              {/if}
            </div>
            <p class="m-0 text-[11.5px] leading-snug text-muted-foreground">
              Standard 3D backgrounds are off by default. Turn on 3D Backdrops in Options.
            </p>
          </div>
        {/if}

        {#if selectedRelease?.highlights && selectedRelease.highlights.length > 0}
          <div class="border-t border-border px-4 py-3">
            <ul class="patch-highlights">
              {#each selectedRelease.highlights as hl (hl)}
                <li>
                  <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--check]"></span>
                  <span>
                    {#each parseInlineCode(hl) as seg, segmentIndex (`${segmentIndex}-${seg.text}`)}
                      {#if seg.code}<code>{seg.text}</code>{:else}{seg.text}{/if}
                    {/each}
                  </span>
                </li>
              {/each}
            </ul>
          </div>
        {/if}

        <!-- Flush Bottom Trust Footer -->
        <div class="patch-card-foot mt-auto">
          <span aria-hidden="true" class="ui-ic ui-ic-emerald icon-[lucide--shield-check]"></span>
          <span>RFC 3284 VCDIFF runs locally in a Web Worker. Zero bytes uploaded.</span>
        </div>
      </div>

      <!-- RIGHT COLUMN (02 · SUPPLY REQUIRED FILES) -->
      <div class="patch-card patch-col-files lg:col-span-7 bg-card flex flex-col min-w-0">
        <div class="patch-sec-hdr">
          <div class="patch-sec-id">
            <span class="patch-sec-num">02</span>
            <span aria-hidden="true" class="patch-sec-dot">·</span>
            <h2 class="patch-sec-title">Supply Required Files</h2>
          </div>
          <span
            class={[
              'patch-status-tag',
              {
                'is-ok': inputsReady,
                'is-warn': romMatchState === 'mismatch' || companionMatchState === 'mismatch',
                'is-sky': romInspecting || companionInspecting,
              },
            ]}
          >
            {#if romInspecting || companionInspecting}
              Verifying…
            {:else if inputsReady}
              Ready
            {:else if romMatchState === 'mismatch' || companionMatchState === 'mismatch'}
              Mismatch
            {:else if companionSpec && (romReady || companionReady)}
              1 / 2 Ready
            {:else}
              Awaiting Files
            {/if}
          </span>
        </div>

        <!-- Intake Band 02A: Base Pokémon Black 2 ROM -->
        <div class="patch-intake-band">
          <div class="patch-sub-label">
            <span class="inline-flex items-center gap-1.5 min-w-0">
              <span class="font-mono text-[10.5px] font-bold tracking-[0.1em] text-milestone-fg tabular-nums shrink-0">
                02A
              </span>
              <span aria-hidden="true" class="patch-sec-dot">·</span>
              <span class="truncate">Base Pokémon Black 2 ROM</span>
            </span>
            <span class="patch-code-stamp">{expectedInputGameCode}</span>
          </div>

          <Label
            class={[
              'patch-dropzone relative has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-ring has-[:focus-visible]:ring-offset-1',
              {
                'drag-over': dragRomOver,
                'is-ok': romMatchState === 'exact' || romMatchState === 'trimmed-ok',
                'is-warn': romMatchState === 'mismatch',
              },
            ]}
            ondragenter={onRomDragEnter}
            ondragover={onRomDragOver}
            ondragleave={onRomDragLeave}
            ondrop={onRomDrop}
          >
            <Input type="file" accept=".nds" class="sr-only" onchange={onRomInputChange} disabled={patching} />
            <span
              class={[
                'dz-ico-box',
                {
                  'is-ok': romMatchState === 'exact' || romMatchState === 'trimmed-ok',
                  'is-warn': romMatchState === 'mismatch',
                },
              ]}
              aria-hidden="true"
            >
              {#if romMatchState === 'exact' || romMatchState === 'trimmed-ok'}
                <span class="ui-ic icon-[lucide--check]"></span>
              {:else if romMatchState === 'mismatch'}
                <span class="ui-ic icon-[lucide--triangle-alert]"></span>
              {:else}
                <span class="ui-ic icon-[lucide--upload]"></span>
              {/if}
            </span>
            <div class="dz-main">
              {#if romFile}
                <div class="dz-name">{romFile.name}</div>
                <div class="dz-hint">{formatBytes(romFile.size)} · Drop another .nds or click to replace</div>
              {:else}
                <div class="dz-name">Drop <code>{expectedInputTitle}</code> here</div>
                <div class="dz-hint">Trimmed dumps auto-padded to 512 MB · Processed locally</div>
              {/if}
            </div>
            <span class={[buttonVariants({ variant: 'outline', size: 'sm' }), 'dz-browse-pill']}>
              {romFile ? 'Replace' : 'Choose .nds'}
            </span>
          </Label>

          <!-- Sleek single-line monospace SHA-256 verification status footer -->
          <div class="rom-verify-slot" aria-live="polite">
            {#if romInspecting && romInspectProgress}
              <div class="patch-verify-busy">
                <Progress
                  class="patch-bar"
                  aria-label="Checking ROM"
                  value={Math.round(romInspectProgress.fraction * 100)}
                />
                <div class="patch-bar-lbl">
                  <span class="truncate">{romInspectProgress.detail}</span>
                  <span class="is-mono shrink-0">{Math.round(romInspectProgress.fraction * 100)}%</span>
                </div>
              </div>
            {:else if romError}
              <div class="patch-inline-err" role="alert">
                <span aria-hidden="true" class="ui-ic icon-[lucide--triangle-alert]"></span>
                <span>{romError}</span>
              </div>
            {:else if romInfo}
              {@const displaySha = romMatchState === 'trimmed-ok' ? romInfo.paddedSha256 : romInfo.rawSha256}
              <div
                class={[
                  'patch-verify-line',
                  {
                    'is-ok': romMatchState === 'exact' || romMatchState === 'trimmed-ok',
                    'is-warn': romMatchState === 'mismatch',
                  },
                ]}
              >
                <div class="patch-verify-main">
                  <span
                    class={[
                      'patch-verify-state',
                      {
                        'is-ok': romMatchState === 'exact' || romMatchState === 'trimmed-ok',
                        'is-warn': romMatchState === 'mismatch',
                      },
                    ]}
                  >
                    {#if romMatchState === 'exact'}
                      <span aria-hidden="true" class="ui-ic icon-[lucide--check]"></span>
                      <span>Verified {expectedInputShortName}</span>
                    {:else if romMatchState === 'trimmed-ok'}
                      <span aria-hidden="true" class="ui-ic icon-[lucide--check]"></span>
                      <span>Verified (Trimmed Auto-Padded)</span>
                    {:else}
                      <span aria-hidden="true" class="ui-ic icon-[lucide--triangle-alert]"></span>
                      <span>Checksum Mismatch</span>
                    {/if}
                  </span>
                  <span class="patch-verify-sep" aria-hidden="true">·</span>
                  <span class="patch-verify-meta">{romInfo.gameCode || '????'} · {formatBytes(romInfo.fileSize)}</span>
                  <span class="patch-verify-sep" aria-hidden="true">·</span>
                  <code class="rs-hash-val" title={displaySha}>{displaySha}</code>
                  <CopyButton
                    text={displaySha}
                    variant="outline"
                    size="icon-xs"
                    ariaLabel="Copy ROM SHA-256"
                    class="patch-copy-btn shrink-0"
                    onCopy={(status) => notifyCopy('ROM SHA-256', status)}
                  />
                </div>
                {#if romMatchState === 'mismatch'}
                  <div class="patch-mismatch-hint">
                    Expected <code>{expectedInputSha256.slice(0, 24)}…</code> ({expectedInputTitle}). Supply a clean
                    Pokémon Black 2 ROM.
                  </div>
                {/if}
              </div>
            {:else}
              <div class="patch-verify-idle" aria-hidden="true">
                <span class="patch-verify-k">SHA-256</span>
                <span class="truncate">Waiting for clean Black 2 .nds</span>
              </div>
            {/if}
          </div>
        </div>

        <!-- Intake Band 02B: Required Companion Patch (Boundless Black 2 v1.1.0 .xdelta) -->
        {#if companionSpec}
          <div class="patch-intake-band border-t border-border">
            <div class="patch-sub-label">
              <span class="inline-flex items-center gap-1.5 min-w-0">
                <span
                  class="font-mono text-[10.5px] font-bold tracking-[0.1em] text-milestone-fg tabular-nums shrink-0"
                >
                  02B
                </span>
                <span aria-hidden="true" class="patch-sec-dot">·</span>
                <span class="truncate">{companionSpec.title}</span>
              </span>
              {#if companionSpec.downloadUrl}
                <Button
                  variant="outline"
                  size="xs"
                  class="no-underline"
                  href={companionSpec.downloadUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  <span>{companionSpec.downloadLabel || 'Boundless Black 2 Download'}</span>
                  <span aria-hidden="true" class="ui-ic icon-[lucide--external-link]"></span>
                </Button>
              {/if}
            </div>

            <Label
              class={[
                'patch-dropzone relative has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-ring has-[:focus-visible]:ring-offset-1',
                {
                  'drag-over': dragCompanionOver,
                  'is-ok': companionMatchState === 'exact',
                  'is-warn': companionMatchState === 'mismatch',
                },
              ]}
              ondragenter={onCompanionDragEnter}
              ondragover={onCompanionDragOver}
              ondragleave={onCompanionDragLeave}
              ondrop={onCompanionDrop}
            >
              <Input
                type="file"
                accept=".xdelta,.vcdiff,.delta,.patch"
                class="sr-only"
                onchange={onCompanionInputChange}
                disabled={patching}
              />
              <span
                class={[
                  'dz-ico-box',
                  { 'is-ok': companionMatchState === 'exact', 'is-warn': companionMatchState === 'mismatch' },
                ]}
                aria-hidden="true"
              >
                {#if companionMatchState === 'exact'}
                  <span class="ui-ic icon-[lucide--check]"></span>
                {:else if companionMatchState === 'mismatch'}
                  <span class="ui-ic icon-[lucide--triangle-alert]"></span>
                {:else}
                  <span class="ui-ic icon-[lucide--upload]"></span>
                {/if}
              </span>
              <div class="dz-main">
                {#if companionFile}
                  <div class="dz-name">{companionFile.name}</div>
                  <div class="dz-hint">{formatBytes(companionFile.size)} · Shared across all official builds</div>
                {:else}
                  <div class="dz-name">Drop <code>{companionSpec.filename}</code> here</div>
                  <div class="dz-hint">
                    Expected {formatBytes(companionSpec.size)} · Required for all official builds
                  </div>
                {/if}
              </div>
              <span class={[buttonVariants({ variant: 'outline', size: 'sm' }), 'dz-browse-pill']}>
                {companionFile ? 'Replace' : 'Choose .xdelta'}
              </span>
            </Label>

            <!-- Sleek single-line monospace SHA-256 verification status footer -->
            <div class="rom-verify-slot" aria-live="polite">
              {#if companionInspecting && companionInspectProgress}
                <div class="patch-verify-busy">
                  <Progress
                    class="patch-bar"
                    aria-label="Checking companion patch"
                    value={Math.round(companionInspectProgress.fraction * 100)}
                  />
                  <div class="patch-bar-lbl">
                    <span class="truncate">{companionInspectProgress.detail}</span>
                    <span class="is-mono shrink-0">{Math.round(companionInspectProgress.fraction * 100)}%</span>
                  </div>
                </div>
              {:else if companionError}
                <div class="patch-inline-err" role="alert">
                  <span aria-hidden="true" class="ui-ic icon-[lucide--triangle-alert]"></span>
                  <span>{companionError}</span>
                </div>
              {:else if companionInfo}
                <div
                  class={[
                    'patch-verify-line',
                    { 'is-ok': companionMatchState === 'exact', 'is-warn': companionMatchState === 'mismatch' },
                  ]}
                >
                  <div class="patch-verify-main">
                    <span
                      class={[
                        'patch-verify-state',
                        { 'is-ok': companionMatchState === 'exact', 'is-warn': companionMatchState === 'mismatch' },
                      ]}
                    >
                      {#if companionMatchState === 'exact'}
                        <span aria-hidden="true" class="ui-ic icon-[lucide--check]"></span>
                        <span>Verified {companionSpec.title}</span>
                      {:else}
                        <span aria-hidden="true" class="ui-ic icon-[lucide--triangle-alert]"></span>
                        <span>Patch Checksum Mismatch</span>
                      {/if}
                    </span>
                    <span class="patch-verify-sep" aria-hidden="true">·</span>
                    <span class="patch-verify-meta">{formatBytes(companionInfo.fileSize)}</span>
                    <span class="patch-verify-sep" aria-hidden="true">·</span>
                    <code class="rs-hash-val" title={companionInfo.sha256}>{companionInfo.sha256}</code>
                    <CopyButton
                      text={companionInfo.sha256}
                      variant="outline"
                      size="icon-xs"
                      ariaLabel="Copy patch SHA-256"
                      class="patch-copy-btn shrink-0"
                      onCopy={(status) => notifyCopy('Patch SHA-256', status)}
                    />
                  </div>
                  {#if companionMatchState === 'mismatch'}
                    <div class="patch-mismatch-hint">
                      Expected <code>{companionSpec.sha256.slice(0, 24)}…</code> ({companionSpec.filename}, {formatBytes(
                        companionSpec.size,
                      )}).
                    </div>
                  {/if}
                </div>
              {:else}
                <div class="patch-verify-idle" aria-hidden="true">
                  <span class="patch-verify-k">SHA-256</span>
                  <span class="truncate">Waiting for {companionSpec.filename}</span>
                </div>
              {/if}
            </div>
          </div>
        {/if}
      </div>
    </div>

    <!-- FULL-WIDTH BOTTOM ACTION BAND (03 · BUILD & SAVE) -->
    <div class={['patch-action-band', { 'is-ready': canStartPatch }]}>
      <div class="patch-action-row flex items-center justify-between gap-4 flex-wrap">
        <div class="patch-action-info flex-1 min-w-0 flex flex-col gap-1">
          <div class="flex items-center gap-2.5 flex-wrap min-w-0">
            <div class="patch-sec-id">
              <span class="patch-sec-num">03</span>
              <span aria-hidden="true" class="patch-sec-dot">·</span>
              <h2 class="patch-sec-title">Build &amp; Save</h2>
            </div>
            <code class="patch-out-name" title={outputName}>{outputName}</code>
          </div>
          <p class="patch-action-sub m-0 text-xs text-muted-foreground leading-snug" role="status" aria-live="polite">
            {#if patching}
              {#if canDirectSave}
                Streaming directly to disk via File System Access API (~80 MB peak RAM).
              {:else}
                Streaming into disk-backed OPFS storage, then downloading (~80 MB peak RAM).
              {/if}
            {:else if canStartPatch}
              <span class="inline-flex items-center gap-1.5 text-success font-medium">
                <span aria-hidden="true" class="ui-ic icon-[lucide--check]"></span>
                <span>
                  Ready to build. {canDirectSave
                    ? 'Streams directly to disk (~80 MB peak RAM).'
                    : 'Streams via OPFS then downloads (~80 MB peak RAM).'}
                </span>
              </span>
            {:else if disabledReason}
              <span>{disabledReason}</span>
            {:else}
              <span>
                {canDirectSave
                  ? 'Streams directly to disk via File System Access API (~80 MB peak RAM).'
                  : 'Streams into disk-backed OPFS storage, then triggers a browser download (~80 MB peak RAM).'}
              </span>
            {/if}
          </p>
        </div>

        <div class="patch-action-btns shrink-0">
          {#if patching}
            <Button variant="destructive" size="default" class="patch-action-cta" onclick={cancelPatch}>
              <span aria-hidden="true" class="ui-ic icon-[lucide--square]"></span>
              <span>Cancel</span>
            </Button>
          {:else}
            <Button
              variant="default"
              size="default"
              type="button"
              class="patch-action-cta patch-btn-primary"
              disabled={!canStartPatch}
              title={disabledReason || undefined}
              onclick={startPatch}
            >
              <span aria-hidden="true" class="ui-ic icon-[lucide--zap]"></span>
              <span>Build &amp; Save <span class="font-mono">{outputExt}</span></span>
            </Button>
          {/if}
        </div>
      </div>

      <!-- Structured Build Progress / Error / Done Strip (only when active) -->
      {#if patching && patchProgress}
        <div class="patch-build-feedback" aria-live="polite">
          <div class="patch-prog-wrap">
            <Progress
              class="patch-bar patch-bar-lg"
              aria-label="Applying patch"
              value={Math.round(patchProgress.fraction * 100)}
            />
            <div class="patch-prog-meta">
              <span class="min-w-0 truncate font-semibold text-foreground">{patchProgress.detail}</span>
              <span class="is-mono patch-prog-stats">
                {Math.round(patchProgress.fraction * 100)}%
                {#if patchProgress.speedBps}
                  · {(patchProgress.speedBps / 1048576).toFixed(1)} MB/s
                {/if}
              </span>
            </div>
          </div>
        </div>
      {:else if patchError}
        <div class="patch-build-feedback" aria-live="polite">
          <div class="patch-inline-err" role="alert">
            <span aria-hidden="true" class="ui-ic icon-[lucide--triangle-alert]"></span>
            <span>{patchError}</span>
          </div>
        </div>
      {:else if patchResult}
        <div class="patch-build-feedback" aria-live="polite">
          <div class="patch-done-strip">
            <div class="flex items-center justify-between gap-2.5 flex-wrap">
              <span class="pd-ok">
                <span aria-hidden="true" class="ui-ic icon-[lucide--check]"></span>
                <span>{patchResult.outputFilename} ready</span>
              </span>
              <span class="font-mono text-[11px] text-muted-foreground tabular-nums">
                {formatBytes(patchResult.outputBytes)} · {(patchResult.elapsedMs / 1000).toFixed(1)}s · {patchResult.windows}
                windows
                {#if patchResult.sha256Verified === true}
                  · <strong class="text-success">SHA-256 Verified</strong>
                {/if}
              </span>
            </div>
            <div class="patch-verify-main">
              <span class="patch-verify-k">Output SHA-256</span>
              <code class="rs-hash-val" title={patchResult.outputSha256}>{patchResult.outputSha256}</code>
              <CopyButton
                text={patchResult.outputSha256}
                variant="outline"
                size="icon-xs"
                ariaLabel="Copy output SHA-256"
                class="patch-copy-btn shrink-0"
                onCopy={(status) => notifyCopy('Output SHA-256', status)}
              />
              {#if patchResult.delivery !== 'fs-handle'}
                <Button variant="outline" size="sm" class="ml-auto shrink-0" onclick={redownloadResult}>
                  <span aria-hidden="true" class="ui-ic icon-[lucide--download]"></span>
                  <span>Download Again</span>
                </Button>
              {/if}
            </div>
          </div>
        </div>
      {/if}
    </div>
  </div>
</section>

<style>
  .patch-wrap {
    overflow-x: clip;
    max-width: 100%;
  }
</style>
