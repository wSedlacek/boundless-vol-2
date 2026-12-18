<script lang="ts">
  import * as RadioGroup from '$lib/components/ui/radio-group';
  import { Label } from '$lib/components/ui/label';
  import EffectTask from './EffectTask.svelte';
  import { Effect } from 'effect';
  import { createQuery } from '@tanstack/svelte-query';
  import { optional } from '$lib/tasks';
  import { Progress } from '$lib/components/ui/progress';
  import { Alert } from '$lib/components/ui/alert';
  import { Badge } from '$lib/components/ui/badge';
  import { Button } from '$lib/components/ui/button';
  import { Card } from '$lib/components/ui/card';
  import { Input } from '$lib/components/ui/input';

  import type {
    FileInspectResult,
    PatchCompanionSpec,
    PatchDoneResult,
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
    formatBuildSummaryLabel,
    pickInitialFormState,
    resolveCompanionSpec,
    resolvePatcherRelease,
  } from '../lib/patcher-form';
  import type { BuildSource, OutputPlatform } from '../lib/patcher-form';

  type RomSlotKey = 'black2' | 'custom';

  interface CachedRomEntry {
    file: File;
    info: RomInspectResult;
  }

  let buildSource = $state<BuildSource>('hosted');

  // Official releases ship classic backgrounds only; keep false for manifest matching.
  const use3dBackgrounds = false;

  // Remember inspected ROMs per input family so platform toggles restore without re-hashing.
  let cachedRoms = $state<Partial<Record<RomSlotKey, CachedRomEntry>>>({});

  let romFile = $state.raw<File | null>(null);
  let romInfo = $state<RomInspectResult | null>(null);
  let romInspecting = $state(false);
  let romInspectProgress = $state<PatchProgressEvent | null>(null);
  let romError = $state('');

  // Shared companion patch (e.g. boundless-black-2-v1.1.0.xdelta)
  let companionFile = $state.raw<File | null>(null);
  let companionInfo = $state<FileInspectResult | null>(null);
  let companionInspecting = $state(false);
  let companionInspectProgress = $state<PatchProgressEvent | null>(null);
  let companionError = $state('');

  let patching = $state(false);
  let patchProgress = $state<PatchProgressEvent | null>(null);
  let patchResult = $state<PatchDoneResult | null>(null);
  let patchError = $state('');
  let activeJob: ApplyPatchJob | null = null;

  let dragRomOver = $state(false);
  let dragCompanionOver = $state(false);
  let copiedKey = $state<string>('');
  let _copyTimer: ReturnType<typeof setTimeout> | null = null;

  const releases = createQuery(() => ({
    queryKey: ['patcher', 'manifest'],
    enabled: appState.view === 'patcher' && !patching,
    staleTime: 5 * 60_000,
    retry: 1,
    queryFn: ({ signal }) => Effect.runPromise(loadPatchManifest, { signal }),
  }));

  const manifest = $derived(releases.data ?? null);
  const manifestLoaded = $derived(!releases.isPending);
  let chosenPlatform = $state<OutputPlatform | null>(null);
  const outputPlatform = $derived(chosenPlatform ?? pickInitialFormState(manifest?.releases).platform);

  const selectedRelease = $derived<PatchReleaseEntry | null>(
    resolvePatcherRelease(manifest?.releases, outputPlatform, use3dBackgrounds),
  );

  // Always required: ROM + Boundless Black 2 patch are chained with our hosted delta
  const companionSpec = $derived<PatchCompanionSpec | null>(resolveCompanionSpec(selectedRelease));

  const hasOfficialReleases = $derived<boolean>((manifest?.releases?.length ?? 0) > 0);

  const hasNdsOption = $derived<boolean>(
    !hasOfficialReleases || (manifest?.releases ?? []).some((r) => r.platform === 'nds-rom'),
  );

  const hasCiaOption = $derived<boolean>(
    !hasOfficialReleases || (manifest?.releases ?? []).some((r) => r.platform === '3ds-cia'),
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

  const outputName = $derived<string>(
    selectedRelease?.outputFilename ||
      `boundless-black2-enhanced-redux${use3dBackgrounds ? '-3d' : ''}${outputPlatform === '3ds-cia' ? '.cia' : '.nds'}`,
  );

  const outputExt = $derived<'.nds' | '.cia'>(outputPlatform === '3ds-cia' ? '.cia' : '.nds');

  const buildSummaryLabel = $derived<string>(formatBuildSummaryLabel(buildSource, outputPlatform, use3dBackgrounds));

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
        return `Select or drop your ${expectedInputTitle} in Step 2 first.`;
      }

      if (!romInfo) {
        return 'Resolve the ROM error in Step 2 before building.';
      }

      if (romMatchState === 'mismatch') {
        return `Your .nds SHA-256 does not match ${expectedInputTitle}. Supply a clean Pokémon Black 2 ROM.`;
      }

      if (companionSpec && !companionFile) {
        return `Select or drop ${companionSpec.filename} in Step 2 to continue.`;
      }

      if (companionSpec && companionMatchState === 'mismatch') {
        return `Your companion patch SHA-256 does not match ${companionSpec.filename}. Use the official v1.1.0 release.`;
      }

      if (!hasHostedParts) {
        return companionSpec
          ? `Hosted release patches are coming soon  -  your ROM and ${companionSpec.title} are verified.`
          : 'Hosted release patches are coming soon  -  your ROM is verified.';
      }

      if (!selectedRelease) {
        return `The Redux ${outputPlatform === '3ds-cia' ? 'New 3DS CIA' : 'DS ROM'} patch isn't published yet  -  your files are verified and ready for when it is.`;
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

  async function copyText(key: string, text: string, label: string): Promise<void> {
    try {
      await navigator.clipboard.writeText(text);
      copiedKey = key;

      if (_copyTimer) {
        clearTimeout(_copyTimer);
      }

      _copyTimer = setTimeout(() => {
        copiedKey = '';
      }, 1800);
      showGuideToast(`Copied ${label}`, 'ok');
    } catch {
      showGuideToast('Clipboard unavailable in this browser context', 'err');
    }
  }

  const preparePatcher = optional(cleanupStaleOpfsTempFiles).pipe(Effect.asVoid);

  $effect(() => {
    void appState.patcherDropSeq;
    const { rom, patch } = consumePendingPatcherDrop();

    if (patch) {
      if (companionSpec) {
        handleCompanionPicked(patch);
      } else {
        showGuideToast('Drop the Boundless Black 2 companion patch once a release is selected.', 'err');
      }
    }

    if (rom) {
      handleRomPicked(rom);
    }
  });

  function syncRomForForm(nextSource: BuildSource, nextPlatform: OutputPlatform, nextUse3d: boolean): void {
    patchError = '';
    patchResult = null;
    romError = '';

    const nextRel = nextSource === 'custom' ? null : resolvePatcherRelease(manifest?.releases, nextPlatform, nextUse3d);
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

  function setOutputPlatform(next: OutputPlatform): void {
    if (patching || outputPlatform === next) {
      return;
    }

    chosenPlatform = next;
    syncRomForForm(buildSource, next, use3dBackgrounds);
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

    if (target && e.relatedTarget instanceof Node && target.contains(e.relatedTarget)) {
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

    if (target && e.relatedTarget instanceof Node && target.contains(e.relatedTarget)) {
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

    patching = true;
    patchProgress = {
      phase: companionSpec?.mode === 'chain' ? 'stage-1' : 'download-patch',
      stageIndex: 1,
      stageCount: companionSpec?.mode === 'chain' ? 2 : 1,
      fraction: 0,
      bytesDone: 0,
      bytesTotal: selectedRelease?.outputSize || 0,
      detail:
        companionSpec?.mode === 'chain'
          ? `Stage 1/2: Applying ${companionSpec.stage1OutputLabel || companionSpec.filename}...`
          : companionSpec?.mode === 'composite'
            ? 'Preparing 3-way merge stream...'
            : 'Connecting to patch stream...',
    };

    const virtualRomSize = romMatchState === 'trimmed-ok' ? selectedRelease!.expectedInputSize : romFile.size;

    const parts = selectedRelease ? resolveReleaseParts(selectedRelease, manifest) : undefined;

    const job = applyPatchInWorker({
      romFile,
      virtualRomSize,
      companionFile: companionSpec ? companionFile! : undefined,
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
        showGuideToast(`Built ${res.outputFilename}  -  download started!`, 'ok');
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

<section
  id="vol-patcher"
  class="patch-wrap w-full max-w-[1200px] [margin:12px_auto_28px] py-0 px-4.5 flex flex-col gap-3.5 box-border"
  aria-label="Client-Side ROM &amp; 3DS CIA Patcher"
>
  <!-- Header matching Strategy Guide & Trainer Profile hierarchy -->
  <header class="patch-top-hdr flex items-end justify-between gap-4 flex-wrap [padding:4px_2px_2px]">
    <div class="patch-top-copy">
      <div class="patch-kicker text-[10.5px] font-extrabold tracking-[0.08em] uppercase text-amber-700 mb-[3px]">
        100% Client-Side · Zero ROM Upload · SHA-256 Verified
      </div>
      <h1 class="patch-title">ROM &amp; New 3DS CIA Patcher</h1>
      <p class="patch-sub m-0 max-w-[680px] text-[12.5px] text-muted-foreground leading-[1.48]">
        Pick your output format below, supply your ROM and <strong>Boundless Black 2 v1.1.0</strong> patch, and build your
        DS ROM or native New 3DS CIA locally in the browser.
      </p>
    </div>
    <div class="patch-spec-strip" aria-label="Patcher guarantees">
      <span
        class="patch-spec-chip inline-flex items-center gap-[5px] h-7 py-0 px-2.5 rounded-[8px] bg-card [border:1px_solid_var(--line)] text-foreground text-[11px] font-extrabold whitespace-nowrap"
      >
        <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--zap]"></span>
        <span>~80 MB RAM</span>
      </span>
      <span
        class="patch-spec-chip inline-flex items-center gap-[5px] h-7 py-0 px-2.5 rounded-[8px] bg-card [border:1px_solid_var(--line)] text-foreground text-[11px] font-extrabold whitespace-nowrap"
      >
        <span aria-hidden="true" class="ui-ic ui-ic-emerald icon-[lucide--sliders-horizontal]"></span>
        <span>100% Local</span>
      </span>
      <span
        class="patch-spec-chip inline-flex items-center gap-[5px] h-7 py-0 px-2.5 rounded-[8px] bg-card [border:1px_solid_var(--line)] text-foreground text-[11px] font-extrabold whitespace-nowrap"
      >
        <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--shield]"></span>
        <span>SHA-256 Verified</span>
      </span>
    </div>
  </header>

  <!-- Live 3-Stage Pipeline Stepper -->
  <div
    class="patch-stepper flex items-center gap-2 py-[9px] px-3.5 rounded-[12px] bg-card [border:1px_solid_var(--line)] [box-shadow:0_1px_4px_rgba(15,_23,_42,_0.04)]"
    aria-label="Patching progress overview"
  >
    <div class="ps-step" class:is-done={targetReady} class:is-active={!targetReady}>
      <span
        class="ps-dot w-6 h-6 rounded-full shrink-0 inline-flex items-center justify-center text-[11.5px] font-black bg-slate-100 text-slate-500 [border:1px_solid_#cbd5e1]"
        aria-hidden="true"
      >
        {#if targetReady}
          <span aria-hidden="true" class="ui-ic icon-[lucide--check]"></span>
        {:else}
          1
        {/if}
      </span>
      <div class="ps-copy min-w-0 flex-1 flex flex-col leading-[1.2]">
        <b>Configure Build</b>
        <span>
          {#if hasHostedParts}
            {buildSummaryLabel}
          {:else}
            {buildSummaryLabel} · Not hosted
          {/if}
        </span>
      </div>
    </div>
    <span class="ps-arrow text-slate-400 shrink-0 inline-flex" aria-hidden="true">
      <svg
        width="14"
        height="14"
        viewBox="0 0 16 16"
        fill="none"
        stroke="currentColor"
        stroke-width="1.8"
        stroke-linecap="round"
        stroke-linejoin="round"
      >
        <path d="M3 8h10M9.5 4.5 13 8l-3.5 3.5" />
      </svg>
    </span>
    <div
      class="ps-step"
      class:is-done={inputsReady}
      class:is-warn={romMatchState === 'mismatch' || companionMatchState === 'mismatch'}
      class:is-active={targetReady && !inputsReady}
    >
      <span
        class="ps-dot w-6 h-6 rounded-full shrink-0 inline-flex items-center justify-center text-[11.5px] font-black bg-slate-100 text-slate-500 [border:1px_solid_#cbd5e1]"
        aria-hidden="true"
      >
        {#if inputsReady}
          <span aria-hidden="true" class="ui-ic icon-[lucide--check]"></span>
        {:else if romMatchState === 'mismatch' || companionMatchState === 'mismatch'}
          <span aria-hidden="true" class="ui-ic icon-[lucide--triangle-alert]"></span>
        {:else}
          2
        {/if}
      </span>
      <div class="ps-copy min-w-0 flex-1 flex flex-col leading-[1.2]">
        <b>{companionSpec ? 'ROM + BB2 Patch' : 'Base .nds ROM'}</b>
        <span>
          {#if romInspecting || companionInspecting}
            Verifying checksums…
          {:else if inputsReady}
            {companionSpec ? `Verified ${expectedInputGameCode} + BB2 v1.1.0` : `Verified ${expectedInputGameCode}`}
          {:else if romMatchState === 'mismatch' || companionMatchState === 'mismatch'}
            Checksum mismatch
          {:else if romReady && companionSpec && !companionFile}
            ROM verified · add BB2 patch
          {:else if companionSpec && companionReady && !romFile}
            BB2 patch verified · add {expectedInputGameCode} .nds
          {:else}
            Drop {expectedInputGameCode} .nds{companionSpec ? ' + BB2 .xdelta' : ''}
          {/if}
        </span>
      </div>
    </div>
    <span class="ps-arrow text-slate-400 shrink-0 inline-flex" aria-hidden="true">
      <svg
        width="14"
        height="14"
        viewBox="0 0 16 16"
        fill="none"
        stroke="currentColor"
        stroke-width="1.8"
        stroke-linecap="round"
        stroke-linejoin="round"
      >
        <path d="M3 8h10M9.5 4.5 13 8l-3.5 3.5" />
      </svg>
    </span>
    <div class="ps-step" class:is-done={!!patchResult} class:is-active={canStartPatch || patching}>
      <span
        class="ps-dot w-6 h-6 rounded-full shrink-0 inline-flex items-center justify-center text-[11.5px] font-black bg-slate-100 text-slate-500 [border:1px_solid_#cbd5e1]"
        aria-hidden="true"
      >
        {#if patchResult}
          <span aria-hidden="true" class="ui-ic icon-[lucide--check]"></span>
        {:else}
          3
        {/if}
      </span>
      <div class="ps-copy min-w-0 flex-1 flex flex-col leading-[1.2]">
        <b>Build {outputExt}</b>
        <span>
          {#if patchResult}
            Complete · {formatBytes(patchResult.outputBytes)}
          {:else if patching && patchProgress}
            Building {Math.round(patchProgress.fraction * 100)}%
          {:else if canStartPatch}
            Ready to build
          {:else}
            Awaiting inputs
          {/if}
        </span>
      </div>
    </div>
  </div>

  <!-- Main 2-Column Workspace -->
  <div class="patch-grid grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-3.5 items-stretch">
    <!-- STEP 1: Build Configuration Form -->
    <Card size="sm" class="patch-card">
      <div class="patch-card-head flex items-center justify-between gap-2.5 flex-nowrap">
        <div class="patch-head-id">
          <span class="patch-orb is-gold" aria-hidden="true">
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <polygon points="12 2 2 7 12 12 22 7 12 2" />
              <polyline points="2 17 12 22 22 17" />
              <polyline points="2 12 12 17 22 12" />
            </svg>
          </span>
          <div class="patch-head-titles min-w-0">
            <h2>1. Configure Build</h2>
            <p>Select your DS ROM or New 3DS CIA output</p>
          </div>
        </div>
        <Badge
          variant="outline"
          class={[
            'patch-status-pill min-w-25 inline-flex items-center justify-center py-[3px] px-[9px] rounded-full text-[10.5px] font-extrabold whitespace-nowrap shrink-0 bg-slate-100 text-slate-600 [border:1px_solid_#e2e8f0]',
            { 'is-ok': targetReady, 'is-warn': !!selectedRelease && !hasHostedParts },
          ]}
        >
          {#if releases.isPending}
            Loading…
          {:else if releases.isError && !manifest}
            Unavailable
          {:else if hasHostedParts}
            Hosted Ready
          {:else}
            Coming soon...
          {/if}
        </Badge>
      </div>

      <div class="pform">
        {#if releases.isError}
          <Alert role="alert" class="flex items-center justify-between gap-3">
            Could not load the release list.
            <Button variant="outline" size="sm" onclick={() => releases.refetch()}>Retry</Button>
          </Alert>
        {/if}
        <!-- Both options are known before the manifest arrives. Reserve the
             final geometry and enable only the available formats on arrival. -->
        <!-- Keep the label in normal flow. A flex fieldset can reserve the legend height twice on first layout. -->
        <div class="grid min-w-0 gap-1.5">
          <div id="patch-output-label" class="text-base font-black uppercase tracking-[0.06em] text-muted-foreground">
            Output Format
          </div>
          <RadioGroup.Root
            value={outputPlatform}
            onValueChange={(v) => setOutputPlatform(v as OutputPlatform)}
            class="pform-choices grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2.5"
            aria-labelledby="patch-output-label"
            aria-busy={!manifestLoaded}
          >
            <RadioGroup.Item
              value={'nds-rom'}
              class={['pform-choice pform-choice-tile', { active: outputPlatform === 'nds-rom' }]}
              disabled={!manifestLoaded || patching || !hasNdsOption}
            >
              <div class="pform-ch-top flex items-center justify-between gap-1.5 min-w-0">
                <span class="pform-ch-title">DS ROM</span>
                <Badge variant="outline" class="pform-pill is-nds">.nds</Badge>
              </div>
              <span class="pform-ch-desc text-[11.5px] text-muted-foreground leading-[1.38] text-balance">
                melonDS, Delta, RetroArch &amp; TWiLight Menu++
              </span>
              <ul class="pform-ch-feats">
                <li>Native DS resolution &amp; timing</li>
                <li>Clean <code>Black 2.nds</code> + BB2 <code>.xdelta</code></li>
                <li>Chained BB2 → Redux patch</li>
              </ul>
            </RadioGroup.Item>
            <RadioGroup.Item
              value={'3ds-cia'}
              class={['pform-choice pform-choice-tile', { active: outputPlatform === '3ds-cia' }]}
              disabled={!manifestLoaded || patching || !hasCiaOption}
            >
              <div class="pform-ch-top flex items-center justify-between gap-1.5 min-w-0">
                <span class="pform-ch-title">New 3DS</span>
                <Badge variant="outline" class="pform-pill is-cia">.cia</Badge>
              </div>
              <span class="pform-ch-desc text-[11.5px] text-muted-foreground leading-[1.38] text-balance">
                Widescreen, 3D depth, speed-up &amp; LiveSync
              </span>
              <ul class="pform-ch-feats">
                <li>Installable New 3DS CIA</li>
                <li>Clean <code>Black 2.nds</code> + BB2 <code>.xdelta</code></li>
                <li>Chained BB2 → Redux patch</li>
              </ul>
            </RadioGroup.Item>
          </RadioGroup.Root>
        </div>

        <!-- Live Resolved Build Summary -->
        {#if selectedRelease}
          <div
            class="pform-summary py-[11px] px-[13px] rounded-[11px] bg-background [border:1px_solid_var(--line)] flex flex-col gap-[9px]"
          >
            <div class="pform-sum-hdr">
              <span class="pform-sum-k text-[10.5px] font-black uppercase tracking-[0.06em] text-muted-foreground">
                Build Summary
              </span>
              <span class="pform-sum-ver">v{selectedRelease.version}</span>
            </div>
            <dl class="pform-sum-grid m-0 flex flex-col gap-[5px]">
              <div class="pform-sum-row">
                <dt>Output</dt>
                <dd class="is-mono">{selectedRelease.outputFilename}</dd>
              </div>
              <div class="pform-sum-row">
                <dt>Base ROM</dt>
                <dd>Pokémon Black 2 (<code>{selectedRelease.expectedInputGameCode}</code>)</dd>
              </div>
              {#if selectedRelease.companionPatch}
                <div class="pform-sum-row">
                  <dt>Patch</dt>
                  <dd class="is-mono">{selectedRelease.companionPatch.filename}</dd>
                </div>
              {/if}
              <div class="pform-sum-row">
                <dt>Delta</dt>
                <dd>
                  {#if selectedRelease.patchSize > 0}
                    {formatBytes(selectedRelease.patchSize)}
                    {#if selectedRelease.outputSize > 0}
                      → {formatBytes(selectedRelease.outputSize)}
                    {/if}
                  {:else}
                    Not hosted yet
                  {/if}
                </dd>
              </div>
              {#if selectedRelease.titleId}
                <div class="pform-sum-row">
                  <dt>Title ID</dt>
                  <dd class="is-mono">{selectedRelease.titleId}</dd>
                </div>
              {/if}
            </dl>

            {#if !hasHostedParts}
              <div
                class="pform-unhosted py-2 px-2.5 rounded-[8px] [background:rgba(217,_119,_6,_0.08)] [border:1px_solid_rgba(217,_119,_6,_0.28)] text-amber-800 text-[11.5px] leading-[1.42] flex items-start gap-[7px]"
              >
                <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--triangle-alert]"></span>
                <span>
                  CDN chunks not published yet - generate locally via
                  <code>{outputPlatform === 'nds-rom' ? 'make release-web-local' : 'make release-cia-local'}</code>.
                </span>
              </div>
            {/if}
          </div>
        {/if}
      </div>

      {#if companionSpec}
        <div
          class="patch-pipeline-note py-2.5 px-3 rounded-[10px] [background:rgba(139,_92,_246,_0.06)] [border:1px_solid_rgba(139,_92,_246,_0.25)] flex flex-col gap-[7px]"
          class:is-chain-flow={companionSpec.mode === 'chain'}
        >
          <div class="pl2-flow flex items-center flex-wrap gap-1.5" aria-label="Patch pipeline flow">
            {#if companionSpec.mode === 'chain'}
              <span class="pl2-node">Black 2.nds</span>
              <span class="pl2-arrow text-[12px] font-extrabold text-slate-400" aria-hidden="true">+</span>
              <span class="pl2-node">BB2 v1.1.0 Patch</span>
              <span class="pl2-arrow text-[12px] font-extrabold text-slate-400" aria-hidden="true">→</span>
              <span class="pl2-node is-accent">+ Redux Delta</span>
              <span class="pl2-arrow text-[12px] font-extrabold text-slate-400" aria-hidden="true">→</span>
              <span class="pl2-node is-done">Boundless Build</span>
            {/if}
          </div>
          <p>{companionSpec.description || selectedRelease?.inputHint}</p>
        </div>
      {/if}

      {#if selectedRelease?.highlights && selectedRelease.highlights.length > 0}
        <ul class="patch-highlights">
          {#each selectedRelease.highlights as hl, highlightIndex (highlightIndex)}
            <li>
              <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--check]"></span>
              <span>
                {#each parseInlineCode(hl) as seg, segmentIndex (segmentIndex)}
                  {#if seg.code}<code>{seg.text}</code>{:else}{seg.text}{/if}
                {/each}
              </span>
            </li>
          {/each}
        </ul>
      {/if}

      <div
        class="patch-card-foot mt-auto flex items-center gap-2 py-2 px-[11px] rounded-[9px] bg-slate-50 [border:1px_solid_#e2e8f0] text-[11px] font-semibold text-slate-600 leading-[1.35]"
      >
        <span aria-hidden="true" class="ui-ic ui-ic-emerald icon-[lucide--shield]"></span>
        <span>RFC 3284 VCDIFF decoder runs locally in a dedicated Web Worker - zero bytes ever uploaded.</span>
      </div>
    </Card>

    <!-- STEP 2: Source ROM & Companion / Local Patch -->
    <Card size="sm" class="patch-card">
      <div class="patch-card-head flex items-center justify-between gap-2.5 flex-nowrap">
        <div class="patch-head-id">
          <span class="patch-orb is-sky" aria-hidden="true">
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M5 3h11l3 3v15a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Z" />
              <path d="M8 3v6h8V3" />
              <rect x="8" y="13" width="8" height="5" rx="1" />
            </svg>
          </span>
          <div class="patch-head-titles min-w-0">
            <h2>2. Supply Required Files</h2>
            <p>
              <strong>{expectedInputTitle}</strong> (<code>{expectedInputGameCode}</code>)
              {#if companionSpec}
                + <strong>{companionSpec.filename}</strong>
              {/if}
            </p>
          </div>
        </div>
        <Badge
          variant="outline"
          class={[
            'patch-status-pill min-w-25 inline-flex items-center justify-center py-[3px] px-[9px] rounded-full text-[10.5px] font-extrabold whitespace-nowrap shrink-0 bg-slate-100 text-slate-600 [border:1px_solid_#e2e8f0]',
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
            All Verified
          {:else if romMatchState === 'mismatch' || companionMatchState === 'mismatch'}
            Mismatch
          {:else if companionSpec && (romReady || companionReady)}
            1 / 2 Ready
          {:else}
            Awaiting Files
          {/if}
        </Badge>
      </div>

      <!-- Input 2A: Base .nds ROM -->
      <div class="patch-sub-label">
        <span>2A. Base Pokémon Black 2 ROM</span>
        <code>{expectedInputGameCode}</code>
      </div>
      <Label
        class={[
          'patch-dropzone',
          {
            'patch-dropzone-sm': !!companionSpec,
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
        <Input type="file" accept=".nds" hidden onchange={onRomInputChange} disabled={patching} />
        <span
          class="dz-ico-box"
          class:dz-ico-sm={!!companionSpec}
          class:is-ok={romMatchState === 'exact' || romMatchState === 'trimmed-ok'}
          class:is-warn={romMatchState === 'mismatch'}
          aria-hidden="true"
        >
          {#if romMatchState === 'exact' || romMatchState === 'trimmed-ok'}
            <svg
              width="17"
              height="17"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2.4"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M20 6 9 17l-5-5" />
            </svg>
          {:else if romMatchState === 'mismatch'}
            <svg
              width="17"
              height="17"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2.2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" /><path
                d="M12 9v4"
              /><circle cx="12" cy="17" r=".6" fill="currentColor" />
            </svg>
          {:else}
            <svg
              width="17"
              height="17"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2.1"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="17 8 12 3 7 8" /><line
                x1="12"
                y1="3"
                x2="12"
                y2="15"
              />
            </svg>
          {/if}
        </span>
        <div class="dz-main" class:dz-main-left={!!companionSpec}>
          {#if romFile}
            <div
              class="dz-name font-extrabold text-[13px] text-foreground [word-break:break-word] leading-[1.25] max-w-full"
            >
              {romFile.name}
            </div>
            <div class="dz-hint text-[11.5px] text-muted-foreground leading-[1.35]">
              {formatBytes(romFile.size)} · Drop another <code>.nds</code> or click to replace
            </div>
          {:else}
            <div
              class="dz-name font-extrabold text-[13px] text-foreground [word-break:break-word] leading-[1.25] max-w-full"
            >
              Drop <code>{expectedInputTitle}</code> here
            </div>
            <div class="dz-hint text-[11.5px] text-muted-foreground leading-[1.35]">
              Trimmed dumps auto-padded to 512 MB · Processed locally
            </div>
          {/if}
        </div>
        <span class="dz-browse-pill" class:dz-browse-sm={!!companionSpec}>{romFile ? 'Replace' : 'Choose .nds'}</span>
      </Label>

      <!-- Fixed-height verify slot: progress / result / idle  -  no layout jump -->
      <div class="rom-verify-slot min-h-23 flex flex-col" aria-live="polite">
        {#if romInspecting && romInspectProgress}
          <div class="rom-status is-busy">
            <div class="patch-mini-prog is-slot">
              <Progress
                class="patch-bar"
                aria-label="Checking ROM"
                value={Math.round(romInspectProgress.fraction * 100)}
              />
              <div class="patch-bar-lbl">
                <span>{romInspectProgress.detail}</span>
                <span>{Math.round(romInspectProgress.fraction * 100)}%</span>
              </div>
            </div>
          </div>
        {:else if romError}
          <Alert variant="destructive" class="patch-alert patch-alert-err is-slot">
            <span aria-hidden="true" class="ui-ic icon-[lucide--triangle-alert]"></span>
            <span>{romError}</span>
          </Alert>
        {:else if romInfo}
          {@const displaySha = romMatchState === 'trimmed-ok' ? romInfo.paddedSha256 : romInfo.rawSha256}
          <div
            class="rom-status"
            class:ok={romMatchState === 'exact' || romMatchState === 'trimmed-ok'}
            class:warn={romMatchState === 'mismatch'}
          >
            <div class="rs-row flex items-center justify-between gap-2 flex-wrap">
              <Badge
                variant="outline"
                class={[
                  'rs-badge',
                  {
                    ok: romMatchState === 'exact' || romMatchState === 'trimmed-ok',
                    warn: romMatchState === 'mismatch',
                  },
                ]}
              >
                {#if romMatchState === 'exact'}
                  <span aria-hidden="true" class="ui-ic icon-[lucide--check]"></span>
                  Verified {expectedInputShortName}
                {:else if romMatchState === 'trimmed-ok'}
                  <span aria-hidden="true" class="ui-ic icon-[lucide--check]"></span>
                  Verified {expectedInputShortName} (Trimmed Auto-Padded)
                {:else}
                  <span aria-hidden="true" class="ui-ic icon-[lucide--triangle-alert]"></span>
                  Checksum Mismatch
                {/if}
              </Badge>
              <div class="rs-chips">
                <span class="rs-chip">{romInfo.headerTitle || 'NDS'}</span>
                <span class="rs-chip is-mono">{romInfo.gameCode || '????'}</span>
                <span class="rs-chip is-mono">{formatBytes(romInfo.fileSize)}</span>
              </div>
            </div>
            <div class="rs-hash-row">
              <span
                class="rs-hash-lbl text-[10px] font-extrabold uppercase tracking-[0.05em] text-muted-foreground shrink-0"
              >
                SHA-256
              </span>
              <code class="rs-hash-val">{displaySha}</code>
              <Button
                variant="ghost"
                size="auto"
                type="button"
                class="patch-copy-btn inline-flex items-center justify-center w-6.5 h-6.5 rounded-[6px] [border:1px_solid_#cbd5e1] bg-white text-slate-600 cursor-pointer shrink-0 [transition:border-color_0.12s_ease,_color_0.12s_ease,_background_0.12s_ease]"
                title="Copy ROM SHA-256"
                onclick={() => copyText('rom-sha', displaySha, 'ROM SHA-256')}
              >
                <svg class="ui-ic" aria-hidden="true">
                  <use href={copiedKey === 'rom-sha' ? '#ic-check' : '#ic-clipboard'} />
                </svg>
              </Button>
            </div>
            {#if romMatchState === 'mismatch'}
              <div class="rs-mismatch-note text-amber-800 text-[11.5px] leading-[1.42]">
                Expected <code>{expectedInputSha256.slice(0, 24)}…</code>
                ({expectedInputTitle}). Official release patching requires a clean Pokémon Black 2 ROM.
              </div>
            {/if}
          </div>
        {:else}
          <div class="rom-status is-idle" aria-hidden="true">
            <div class="rs-row flex items-center justify-between gap-2 flex-wrap">
              <Badge variant="outline" class="rs-badge">Waiting for clean Black 2 <code>.nds</code></Badge>
            </div>
            <div class="rs-hash-row is-idle-hash">
              <span
                class="rs-hash-lbl text-[10px] font-extrabold uppercase tracking-[0.05em] text-muted-foreground shrink-0"
              >
                SHA-256
              </span>
              <code class="rs-hash-val">Verification appears here after you drop a ROM</code>
            </div>
          </div>
        {/if}
      </div>

      <!-- Input 2B: Required Companion Patch (Boundless Black 2 v1.1.0 .xdelta) -->
      {#if companionSpec}
        <div class="patch-companion-box flex flex-col gap-2.5 pt-3 [border-top:1px_solid_var(--line)]">
          <div class="patch-sub-label">
            <span>2B. {companionSpec.title}</span>
            {#if companionSpec.downloadUrl}
              <a
                class="patch-ext-link flex-none max-w-full text-[11px] font-extrabold normal-case tracking-[0] text-sky-600 no-underline"
                href={companionSpec.downloadUrl}
                target="_blank"
                rel="noopener noreferrer"
              >
                {companionSpec.downloadLabel || 'Get official patch'} ↗
              </a>
            {/if}
          </div>

          <Label
            class={[
              'patch-dropzone patch-dropzone-sm',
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
              hidden
              onchange={onCompanionInputChange}
              disabled={patching}
            />
            <span
              class="dz-ico-box dz-ico-sm"
              class:is-ok={companionMatchState === 'exact'}
              class:is-warn={companionMatchState === 'mismatch'}
              aria-hidden="true"
            >
              {#if companionMatchState === 'exact'}
                <svg
                  width="17"
                  height="17"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2.4"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path d="M20 6 9 17l-5-5" />
                </svg>
              {:else if companionMatchState === 'mismatch'}
                <svg
                  width="17"
                  height="17"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2.2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" /><path
                    d="M12 9v4"
                  /><circle cx="12" cy="17" r=".6" fill="currentColor" />
                </svg>
              {:else}
                <svg
                  width="17"
                  height="17"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z" /><polyline
                    points="14 2 14 8 20 8"
                  /><path d="M9 15h6" /><path d="M12 12v6" />
                </svg>
              {/if}
            </span>
            <div class="dz-main dz-main-left">
              {#if companionFile}
                <div
                  class="dz-name font-extrabold text-[13px] text-foreground [word-break:break-word] leading-[1.25] max-w-full"
                >
                  {companionFile.name}
                </div>
                <div class="dz-hint text-[11.5px] text-muted-foreground leading-[1.35]">
                  {formatBytes(companionFile.size)} · Shared across all official builds
                </div>
              {:else}
                <div
                  class="dz-name font-extrabold text-[13px] text-foreground [word-break:break-word] leading-[1.25] max-w-full"
                >
                  Drop <code>{companionSpec.filename}</code> here
                </div>
                <div class="dz-hint text-[11.5px] text-muted-foreground leading-[1.35]">
                  Expected {formatBytes(companionSpec.size)} · Required for all official builds
                </div>
              {/if}
            </div>
            <span class="dz-browse-pill dz-browse-sm">{companionFile ? 'Replace' : 'Choose .xdelta'}</span>
          </Label>

          <div class="rom-verify-slot min-h-23 flex flex-col" aria-live="polite">
            {#if companionInspecting && companionInspectProgress}
              <div class="rom-status is-busy">
                <div class="patch-mini-prog is-slot">
                  <Progress
                    class="patch-bar"
                    aria-label="Checking companion patch"
                    value={Math.round(companionInspectProgress.fraction * 100)}
                  />
                  <div class="patch-bar-lbl">
                    <span>{companionInspectProgress.detail}</span>
                    <span>{Math.round(companionInspectProgress.fraction * 100)}%</span>
                  </div>
                </div>
              </div>
            {:else if companionError}
              <Alert variant="destructive" class="patch-alert patch-alert-err is-slot">
                <span aria-hidden="true" class="ui-ic icon-[lucide--triangle-alert]"></span>
                <span>{companionError}</span>
              </Alert>
            {:else if companionInfo}
              <div
                class="rom-status"
                class:ok={companionMatchState === 'exact'}
                class:warn={companionMatchState === 'mismatch'}
              >
                <div class="rs-row flex items-center justify-between gap-2 flex-wrap">
                  <Badge
                    variant="outline"
                    class={[
                      'rs-badge',
                      { ok: companionMatchState === 'exact', warn: companionMatchState === 'mismatch' },
                    ]}
                  >
                    {#if companionMatchState === 'exact'}
                      <span aria-hidden="true" class="ui-ic icon-[lucide--check]"></span>
                      Verified {companionSpec.title}
                    {:else}
                      <span aria-hidden="true" class="ui-ic icon-[lucide--triangle-alert]"></span>
                      Patch Checksum Mismatch
                    {/if}
                  </Badge>
                  <div class="rs-chips">
                    <span class="rs-chip">
                      {companionSpec.mode === 'composite' ? '3-Way Merge Input' : 'Stage 1 Patch'}
                    </span>
                    <span class="rs-chip is-mono">{formatBytes(companionInfo.fileSize)}</span>
                  </div>
                </div>
                <div class="rs-hash-row">
                  <span
                    class="rs-hash-lbl text-[10px] font-extrabold uppercase tracking-[0.05em] text-muted-foreground shrink-0"
                  >
                    SHA-256
                  </span>
                  <code class="rs-hash-val">{companionInfo.sha256}</code>
                  <Button
                    variant="ghost"
                    size="auto"
                    type="button"
                    class="patch-copy-btn inline-flex items-center justify-center w-6.5 h-6.5 rounded-[6px] [border:1px_solid_#cbd5e1] bg-white text-slate-600 cursor-pointer shrink-0 [transition:border-color_0.12s_ease,_color_0.12s_ease,_background_0.12s_ease]"
                    title="Copy patch SHA-256"
                    onclick={() => copyText('comp-sha', companionInfo!.sha256, 'Patch SHA-256')}
                  >
                    <svg class="ui-ic" aria-hidden="true">
                      <use href={copiedKey === 'comp-sha' ? '#ic-check' : '#ic-clipboard'} />
                    </svg>
                  </Button>
                </div>
                {#if companionMatchState === 'mismatch'}
                  <div class="rs-mismatch-note text-amber-800 text-[11.5px] leading-[1.42]">
                    Expected <code>{companionSpec.sha256.slice(0, 24)}…</code> ({companionSpec.filename}, {formatBytes(
                      companionSpec.size,
                    )}).
                  </div>
                {/if}
              </div>
            {:else}
              <div class="rom-status is-idle" aria-hidden="true">
                <div class="rs-row flex items-center justify-between gap-2 flex-wrap">
                  <Badge variant="outline" class="rs-badge">Waiting for <code>{companionSpec.filename}</code></Badge>
                </div>
                <div class="rs-hash-row is-idle-hash">
                  <span
                    class="rs-hash-lbl text-[10px] font-extrabold uppercase tracking-[0.05em] text-muted-foreground shrink-0"
                  >
                    SHA-256
                  </span>
                  <code class="rs-hash-val">Verification appears here after you drop the patch</code>
                </div>
              </div>
            {/if}
          </div>
        </div>
      {/if}
    </Card>
  </div>

  <!-- STEP 3: Build & Save Action Dock -->
  <Card size="sm" class={['patch-card patch-action-card', { 'is-ready': canStartPatch }]}>
    <div class="patch-action-row flex items-center justify-between gap-4 flex-wrap">
      <div class="patch-action-info">
        <span
          class="patch-orb"
          class:is-emerald={canStartPatch || !!patchResult}
          class:is-neutral={!canStartPatch && !patchResult}
          aria-hidden="true"
        >
          <svg
            width="18"
            height="18"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2.1"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
            <polyline points="7 10 12 15 17 10" />
            <line x1="12" y1="15" x2="12" y2="3" />
          </svg>
        </span>
        <div class="patch-action-copy flex-[1_1_0] min-w-0">
          <div class="patch-action-title-row">
            <h2>3. Build &amp; Save</h2>
            <code
              class="patch-out-name block flex-initial min-w-0 max-w-full overflow-hidden text-ellipsis whitespace-nowrap text-[12px]"
              title={outputName}
            >
              {outputName}
            </code>
          </div>
          <p class="patch-action-sub [margin:3px_0_0] text-[12px] text-muted-foreground">
            {#if canDirectSave}
              Streams directly to disk via File System Access API (~80 MB peak RAM).
            {:else}
              Streams into disk-backed OPFS storage, then triggers a browser download (~80 MB peak RAM).
            {/if}
          </p>
        </div>
      </div>

      <div class="patch-action-btns">
        {#if patching}
          <Button variant="ghost" size="auto" class="patch-btn patch-btn-cancel patch-action-cta" onclick={cancelPatch}>
            <span aria-hidden="true" class="ui-ic icon-[lucide--square]"></span>
            Cancel
          </Button>
        {:else}
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="patch-btn patch-btn-primary patch-action-cta"
            disabled={!canStartPatch}
            title={disabledReason || undefined}
            onclick={startPatch}
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--zap]"></span>
            <span>Build &amp; Save <span class="inline-block w-[4ch] text-left font-mono">{outputExt}</span></span>
          </Button>
        {/if}
      </div>
    </div>

    <!-- Fixed dock footer: hint / progress / error / done share one reserved slot (no build CLS) -->
    <div class="patch-build-slot min-h-14 flex flex-col justify-center" aria-live="polite">
      {#if patching && patchProgress}
        <div class="patch-prog-wrap is-slot">
          <Progress
            class="patch-bar patch-bar-lg"
            aria-label="Applying patch"
            value={Math.round(patchProgress.fraction * 100)}
          />
          <div class="patch-prog-meta">
            <span
              class="patch-prog-detail min-w-0 overflow-hidden text-ellipsis whitespace-nowrap [font-weight:650] text-foreground"
            >
              {patchProgress.detail}
            </span>
            <span class="is-mono patch-prog-stats">
              {Math.round(patchProgress.fraction * 100)}%
              {#if patchProgress.speedBps}
                · {(patchProgress.speedBps / 1048576).toFixed(1)} MB/s
              {/if}
            </span>
          </div>
        </div>
      {:else if patchError}
        <Alert variant="destructive" class="patch-alert patch-alert-err is-slot">
          <span aria-hidden="true" class="ui-ic icon-[lucide--triangle-alert]"></span>
          <span>{patchError}</span>
        </Alert>
      {:else if patchResult}
        <div class="patch-done is-slot">
          <div class="pd-hdr flex items-center justify-between gap-2.5 flex-wrap">
            <span class="pd-ok">
              <span aria-hidden="true" class="ui-ic icon-[lucide--check]"></span>
              {patchResult.outputFilename} ready
            </span>
            <span class="pd-stats text-[11.5px] text-muted-foreground">
              {formatBytes(patchResult.outputBytes)} · {(patchResult.elapsedMs / 1000).toFixed(1)}s · {patchResult.windows}
              windows
              {#if patchResult.sha256Verified === true}
                · <strong>SHA-256 Verified</strong>
              {/if}
            </span>
          </div>
          <div class="rs-hash-row">
            <span
              class="rs-hash-lbl text-[10px] font-extrabold uppercase tracking-[0.05em] text-muted-foreground shrink-0"
            >
              Output SHA-256
            </span>
            <code class="rs-hash-val">{patchResult.outputSha256}</code>
            <Button
              variant="ghost"
              size="auto"
              type="button"
              class="patch-copy-btn inline-flex items-center justify-center w-6.5 h-6.5 rounded-[6px] [border:1px_solid_#cbd5e1] bg-white text-slate-600 cursor-pointer shrink-0 [transition:border-color_0.12s_ease,_color_0.12s_ease,_background_0.12s_ease]"
              title="Copy output SHA-256"
              onclick={() => copyText('out-sha', patchResult!.outputSha256, 'Output SHA-256')}
            >
              <svg class="ui-ic" aria-hidden="true">
                <use href={copiedKey === 'out-sha' ? '#ic-check' : '#ic-clipboard'} />
              </svg>
            </Button>
          </div>
          {#if patchResult.delivery !== 'fs-handle'}
            <div class="pd-actions">
              <Button variant="ghost" size="auto" class="patch-btn patch-btn-sec" onclick={redownloadResult}>
                <span aria-hidden="true" class="ui-ic icon-[lucide--download]"></span>
                Download Again
              </Button>
            </div>
          {/if}
        </div>
      {:else if disabledReason}
        <div class="patch-hint-bar is-slot" role="status">
          <div
            class="patch-hint-msg inline-flex items-center gap-2 min-w-0 text-[12.5px] font-bold text-muted-foreground leading-[1.35]"
          >
            <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--triangle-alert]"></span>
            <span>{disabledReason}</span>
          </div>
        </div>
      {:else}
        <div class="patch-hint-bar is-slot is-idle" aria-hidden="true">
          <div
            class="patch-hint-msg inline-flex items-center gap-2 min-w-0 text-[12.5px] font-bold text-muted-foreground leading-[1.35]"
          >
            <span aria-hidden="true" class="ui-ic ui-ic-emerald icon-[lucide--zap]"></span>
            <span>Ready - progress appears here while building</span>
          </div>
        </div>
      {/if}
    </div>
  </Card>
</section>
