<script lang="ts">
  import { onMount } from 'svelte';
  import '../styles/10-patcher.css';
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
    type ApplyPatchJob,
  } from '../lib/patcher-client';
  import { appState, consumePendingPatcherDrop, showGuideToast } from '../lib/state.svelte';
  import { classifyDroppedFiles, extractDroppedFiles } from '../lib/drop-router';
  import {
    CASCADE_W2_SHA256,
    CASCADE_W2_SIZE,
    CLEAN_B2_SHA256,
    CLEAN_B2_SIZE,
    detectAlternateBuildOption,
    formatBuildSummaryLabel,
    pickInitialFormState,
    resolvePatcherRelease,
    type BuildSource,
    type OutputPlatform,
  } from '../lib/patcher-form';

  type RomSlotKey = 'black2' | 'cascade-w2' | 'custom';

  interface CachedRomEntry {
    file: File;
    info: RomInspectResult;
  }

  let manifest = $state<PatchManifest | null>(null);
  let manifestLoaded = $state(false);
  let buildSource = $state<BuildSource>('hosted');
  let outputPlatform = $state<OutputPlatform>('nds-rom');
  let use3dBackgrounds = $state<boolean>(false);

  // Remember inspected ROMs per input family so toggling between Classic 2D (Black 2)
  // and 3D Backgrounds (Cascade White 2) restores the matching ROM without re-hashing.
  let cachedRoms = $state<Partial<Record<RomSlotKey, CachedRomEntry>>>({});

  let romFile = $state.raw<File | null>(null);
  let romInfo = $state<RomInspectResult | null>(null);
  let romInspecting = $state(false);
  let romInspectProgress = $state<PatchProgressEvent | null>(null);
  let romError = $state('');

  // Shared companion patch (e.g. boundless-black-2-v1.1.0.xdelta) — persisted across Classic 2D & 3D builds
  let companionFile = $state.raw<File | null>(null);
  let companionInfo = $state<FileInspectResult | null>(null);
  let companionInspecting = $state(false);
  let companionInspectProgress = $state<PatchProgressEvent | null>(null);
  let companionError = $state('');

  let localPatchFile = $state.raw<File | null>(null);
  let customOutputName = $state('boundless-black2-enhanced-redux.nds');
  let customPadTo512 = $state(true);

  let patching = $state(false);
  let patchProgress = $state<PatchProgressEvent | null>(null);
  let patchResult = $state<PatchDoneResult | null>(null);
  let patchError = $state('');
  let activeJob: ApplyPatchJob | null = null;

  let dragRomOver = $state(false);
  let dragCompanionOver = $state(false);
  let dragPatchOver = $state(false);
  let copiedKey = $state<string>('');
  let _copyTimer: ReturnType<typeof setTimeout> | null = null;

  const isCustomMode = $derived<boolean>(buildSource === 'custom');

  const selectedRelease = $derived<PatchReleaseEntry | null>(
    isCustomMode ? null : resolvePatcherRelease(manifest?.releases, outputPlatform, use3dBackgrounds),
  );

  const companionSpec = $derived<PatchCompanionSpec | null>(
    selectedRelease?.companionPatch ?? null,
  );

  const hasOfficialReleases = $derived<boolean>((manifest?.releases?.length ?? 0) > 0);
  const hasNdsOption = $derived<boolean>(
    !hasOfficialReleases || (manifest?.releases ?? []).some((r) => r.platform === 'nds-rom'),
  );
  const hasCiaOption = $derived<boolean>(
    !hasOfficialReleases || (manifest?.releases ?? []).some((r) => r.platform === '3ds-cia'),
  );
  const hasClassicOption = $derived<boolean>(
    !hasOfficialReleases ||
      (manifest?.releases ?? []).some((r) => r.platform === outputPlatform && !r.has3dBackgrounds),
  );
  const has3dOption = $derived<boolean>(
    !hasOfficialReleases ||
      (manifest?.releases ?? []).some((r) => r.platform === outputPlatform && Boolean(r.has3dBackgrounds)),
  );

  function slotKeyForRelease(rel: PatchReleaseEntry | null): RomSlotKey {
    if (!rel) return 'custom';
    const sha = rel.expectedInputSha256?.toLowerCase();
    if (sha === CASCADE_W2_SHA256 || Boolean(rel.has3dBackgrounds) || rel.expectedInputGameCode === 'IRDO') {
      return 'cascade-w2';
    }
    return 'black2';
  }

  const activeSlotKey = $derived<RomSlotKey>(slotKeyForRelease(selectedRelease));
  const requiresCascadeRom = $derived<boolean>(activeSlotKey === 'cascade-w2');

  const expectedInputTitle = $derived<string>(
    selectedRelease?.expectedInputTitle || 'Pokémon Black 2 (USA, Europe).nds',
  );
  const expectedInputGameCode = $derived<string>(
    selectedRelease?.expectedInputGameCode || 'IREO',
  );
  const expectedInputSize = $derived<number>(
    selectedRelease?.expectedInputSize || CLEAN_B2_SIZE,
  );
  const expectedInputSha256 = $derived<string>(
    (selectedRelease?.expectedInputSha256 || CLEAN_B2_SHA256).toLowerCase(),
  );
  const expectedInputShortName = $derived<string>(
    requiresCascadeRom ? 'Cascade White 2' : 'Clean Black 2',
  );

  const hasHostedParts = $derived<boolean>(
    !!selectedRelease && Array.isArray(selectedRelease.parts) && selectedRelease.parts.length > 0,
  );

  const romMatchState = $derived<'none' | 'checking' | 'exact' | 'trimmed-ok' | 'mismatch'>((() => {
    if (romInspecting) return 'checking';
    if (!romInfo) return 'none';
    if (romInfo.rawSha256 === expectedInputSha256) return 'exact';
    if (
      romInfo.isTrimmed &&
      romInfo.virtualSize === expectedInputSize &&
      romInfo.paddedSha256 === expectedInputSha256
    ) {
      return 'trimmed-ok';
    }
    return 'mismatch';
  })());

  const companionMatchState = $derived<'none' | 'checking' | 'exact' | 'mismatch'>((() => {
    if (!companionSpec) return 'none';
    if (companionInspecting) return 'checking';
    if (!companionInfo) return 'none';
    return companionInfo.sha256 === companionSpec.sha256.toLowerCase() ? 'exact' : 'mismatch';
  })());

  // Detect when a user dropped the valid ROM for the alternate background option so we can offer a 1-click toggle.
  const alternateSuggestion = $derived(
    detectAlternateBuildOption(
      romInfo,
      romMatchState,
      buildSource,
      outputPlatform,
      use3dBackgrounds,
      manifest?.releases,
    ),
  );

  const targetReady = $derived<boolean>(
    isCustomMode ? !!localPatchFile : hasHostedParts,
  );

  const companionReady = $derived<boolean>(
    !companionSpec || (!!companionFile && !!companionInfo && !companionInspecting && companionMatchState === 'exact'),
  );

  const romReady = $derived<boolean>(
    !!romFile &&
      !!romInfo &&
      !romInspecting &&
      (isCustomMode || romMatchState === 'exact' || romMatchState === 'trimmed-ok'),
  );

  const inputsReady = $derived<boolean>(
    isCustomMode ? romReady && !!localPatchFile : romReady && companionReady,
  );

  const outputName = $derived<string>(
    isCustomMode
      ? (customOutputName.trim() || 'patched-output.nds')
      : (selectedRelease?.outputFilename ||
          `boundless-black2-enhanced-redux${use3dBackgrounds ? '-3d' : ''}${outputPlatform === '3ds-cia' ? '.cia' : '.nds'}`),
  );

  const outputExt = $derived<'.nds' | '.cia'>(
    isCustomMode
      ? (/\.cia$/i.test(outputName) ? '.cia' : '.nds')
      : (outputPlatform === '3ds-cia' ? '.cia' : '.nds'),
  );

  const buildSummaryLabel = $derived<string>(
    formatBuildSummaryLabel(buildSource, outputPlatform, use3dBackgrounds, localPatchFile?.name),
  );

  const canStartPatch = $derived<boolean>((() => {
    if (patching || romInspecting || companionInspecting || !romFile || !romInfo) return false;
    if (isCustomMode) {
      return !!localPatchFile;
    }
    if (!selectedRelease || !hasHostedParts) return false;
    const romOk = romMatchState === 'exact' || romMatchState === 'trimmed-ok';
    return romOk && companionReady;
  })());

  const disabledReason = $derived<string>((() => {
    if (patching || canStartPatch) return '';
    if (romInspecting) return 'Verifying your .nds ROM checksum…';
    if (companionInspecting) return `Verifying ${companionSpec?.filename || 'companion patch'} checksum…`;
    if (!romFile) return `Select or drop your ${expectedInputTitle} in Step 2 first.`;
    if (!romInfo) return 'Resolve the ROM error in Step 2 before building.';
    if (isCustomMode && !localPatchFile) {
      return 'Drop or browse for a local .vcdiff.gz or .xdelta patch file in Step 2 to enable building.';
    }
    if (selectedRelease && romMatchState === 'mismatch') {
      return `Your .nds SHA-256 does not match ${expectedInputTitle}. Supply the matching ROM or toggle Battle Backgrounds in Step 1.`;
    }
    if (companionSpec && !companionFile) {
      return `Select or drop ${companionSpec.filename} in Step 2 to continue.`;
    }
    if (companionSpec && companionMatchState === 'mismatch') {
      return `Your companion patch SHA-256 does not match ${companionSpec.filename}. Use the official v1.1.0 release.`;
    }
    if (selectedRelease && !hasHostedParts) {
      return 'Hosted release chunks are not uploaded to CDN yet — switch to Custom Local Patch in Step 1 to apply a local .vcdiff.gz / .xdelta patch.';
    }
    return '';
  })());

  const cliCommand = $derived<string>((() => {
    if (companionSpec?.mode === 'chain') {
      return `xdelta3 -d -B 536870912 -s "Black 2.nds" ${companionSpec.filename} bb2.nds && gunzip -c ${outputName}.vcdiff.gz | xdelta3 -d -B 536870912 -s bb2.nds - ${outputName}`;
    }
    if (companionSpec?.mode === 'composite') {
      return `cat "CascadeWhite2.nds" ${companionSpec.filename} > merged.bin && gunzip -c ${outputName}.vcdiff.gz | xdelta3 -d -B 536870912 -s merged.bin - ${outputName}`;
    }
    const srcName = requiresCascadeRom ? 'CascadeWhite2.nds' : 'Black 2.nds';
    return `gunzip -c ${outputName}.vcdiff.gz | xdelta3 -d -B 536870912 -s "${srcName}" - ${outputName}`;
  })());

  const canDirectSave = typeof window !== 'undefined' && supportsSaveFilePicker();

  function parseInlineCode(text: string): Array<{ code: boolean; text: string }> {
    const parts = String(text || '').split(/(`[^`]+`)/g);
    return parts
      .filter((p) => p.length > 0)
      .map((p) => (p.startsWith('`') && p.endsWith('`') ? { code: true, text: p.slice(1, -1) } : { code: false, text: p }));
  }

  async function copyText(key: string, text: string, label: string): Promise<void> {
    try {
      await navigator.clipboard.writeText(text);
      copiedKey = key;
      if (_copyTimer) clearTimeout(_copyTimer);
      _copyTimer = setTimeout(() => { copiedKey = ''; }, 1800);
      showGuideToast(`Copied ${label}`, 'ok');
    } catch {
      showGuideToast('Clipboard unavailable in this browser context', 'err');
    }
  }

  function openTrainerProfile(): void {
    const w = window as any;
    if (typeof w.setGuideView === 'function') {
      w.setGuideView('profile');
    }
  }

  onMount(() => {
    cleanupStaleOpfsTempFiles().catch(() => {});
    loadPatchManifest()
      .then((m) => {
        manifest = m;
        manifestLoaded = true;
        if (!localPatchFile) {
          const init = pickInitialFormState(m?.releases);
          buildSource = init.source;
          outputPlatform = init.platform;
          use3dBackgrounds = init.use3dBackgrounds;
        }
      })
      .catch(() => {
        manifestLoaded = true;
        buildSource = 'custom';
      });
  });

  $effect(() => {
    void appState.patcherDropSeq;
    const { rom, patch } = consumePendingPatcherDrop();
    if (patch) {
      if (companionSpec && !isCustomMode) {
        handleCompanionPicked(patch);
      } else {
        setBuildSource('custom');
        handleLocalPatchPicked(patch);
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

  function setBuildSource(next: BuildSource): void {
    if (patching || buildSource === next) return;
    buildSource = next;
    syncRomForForm(next, outputPlatform, use3dBackgrounds);
  }

  function setOutputPlatform(next: OutputPlatform): void {
    if (patching || outputPlatform === next) return;
    outputPlatform = next;
    syncRomForForm(buildSource, next, use3dBackgrounds);
  }

  function setUse3dBackgrounds(next: boolean): void {
    if (patching || use3dBackgrounds === next) return;
    use3dBackgrounds = next;
    syncRomForForm(buildSource, outputPlatform, next);
  }

  async function handleRomPicked(file: File | null | undefined): Promise<void> {
    if (!file || patching) return;
    romFile = file;
    romInfo = null;
    romError = '';
    patchError = '';
    patchResult = null;
    romInspecting = true;
    romInspectProgress = null;

    try {
      const inspectExpectedSize =
        isCustomMode
          ? (customPadTo512 && file.size < CLEAN_B2_SIZE ? CLEAN_B2_SIZE : file.size)
          : expectedInputSize;

      const info = await inspectRomInWorker(file, {
        expectedSize: inspectExpectedSize,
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
      } else if (info.rawSha256 === CASCADE_W2_SHA256) {
        cachedRoms = { ...cachedRoms, 'cascade-w2': { file, info } };
      } else if (isCustomMode) {
        cachedRoms = { ...cachedRoms, custom: { file, info } };
      }
    } catch (err) {
      romError = err instanceof Error ? err.message : String(err);
    } finally {
      romInspecting = false;
      romInspectProgress = null;
    }
  }

  async function handleCompanionPicked(file: File | null | undefined): Promise<void> {
    if (!file || patching) return;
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
    } catch (err) {
      companionError = err instanceof Error ? err.message : String(err);
    } finally {
      companionInspecting = false;
      companionInspectProgress = null;
    }
  }

  function handleLocalPatchPicked(file: File | null | undefined): void {
    if (!file || patching) return;
    localPatchFile = file;
    patchError = '';
    patchResult = null;
    const base = file.name
      .replace(/\.vcdiff\.gz$/i, '')
      .replace(/\.xdelta\.gz$/i, '')
      .replace(/\.(vcdiff|xdelta|delta|patch|gz)$/i, '');
    if (base && !base.endsWith('.cia') && !base.endsWith('.nds')) {
      customOutputName = `${base}.nds`;
    } else if (base) {
      customOutputName = base;
    }
  }

  function onRomInputChange(e: Event): void {
    const input = e.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    input.value = '';
    if (file) handleRomPicked(file);
  }

  function onCompanionInputChange(e: Event): void {
    const input = e.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    input.value = '';
    if (file) handleCompanionPicked(file);
  }

  function onPatchInputChange(e: Event): void {
    const input = e.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    input.value = '';
    if (file) handleLocalPatchPicked(file);
  }

  function onRomDragEnter(e: DragEvent): void {
    e.preventDefault();
    dragRomOver = true;
  }

  function onRomDragOver(e: DragEvent): void {
    e.preventDefault();
    if (e.dataTransfer) e.dataTransfer.dropEffect = 'copy';
    dragRomOver = true;
  }

  function onRomDragLeave(e: DragEvent): void {
    const target = e.currentTarget as HTMLElement | null;
    if (target && e.relatedTarget instanceof Node && target.contains(e.relatedTarget)) return;
    dragRomOver = false;
  }

  function onRomDrop(e: DragEvent): void {
    e.preventDefault();
    e.stopPropagation();
    dragRomOver = false;
    const files = extractDroppedFiles(e.dataTransfer);
    if (!files.length) return;
    const { saveFile, romFile: droppedRom, patchFile, unknownFiles } = classifyDroppedFiles(files);
    if (saveFile && typeof (window as any).__bb2HandleDroppedFiles === 'function') {
      (window as any).__bb2HandleDroppedFiles([saveFile]);
    }
    if (patchFile) {
      if (companionSpec && !isCustomMode) {
        handleCompanionPicked(patchFile);
      } else {
        setBuildSource('custom');
        handleLocalPatchPicked(patchFile);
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
    if (e.dataTransfer) e.dataTransfer.dropEffect = 'copy';
    dragCompanionOver = true;
  }

  function onCompanionDragLeave(e: DragEvent): void {
    const target = e.currentTarget as HTMLElement | null;
    if (target && e.relatedTarget instanceof Node && target.contains(e.relatedTarget)) return;
    dragCompanionOver = false;
  }

  function onCompanionDrop(e: DragEvent): void {
    e.preventDefault();
    e.stopPropagation();
    dragCompanionOver = false;
    const files = extractDroppedFiles(e.dataTransfer);
    if (!files.length) return;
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

  function onPatchDragEnter(e: DragEvent): void {
    e.preventDefault();
    dragPatchOver = true;
  }

  function onPatchDragOver(e: DragEvent): void {
    e.preventDefault();
    if (e.dataTransfer) e.dataTransfer.dropEffect = 'copy';
    dragPatchOver = true;
  }

  function onPatchDragLeave(e: DragEvent): void {
    const target = e.currentTarget as HTMLElement | null;
    if (target && e.relatedTarget instanceof Node && target.contains(e.relatedTarget)) return;
    dragPatchOver = false;
  }

  function onPatchDrop(e: DragEvent): void {
    e.preventDefault();
    e.stopPropagation();
    dragPatchOver = false;
    const files = extractDroppedFiles(e.dataTransfer);
    if (!files.length) return;
    const { saveFile, romFile: droppedRom, patchFile, unknownFiles } = classifyDroppedFiles(files);
    if (saveFile && typeof (window as any).__bb2HandleDroppedFiles === 'function') {
      (window as any).__bb2HandleDroppedFiles([saveFile]);
    }
    if (droppedRom) {
      handleRomPicked(droppedRom);
    }
    if (patchFile) {
      handleLocalPatchPicked(patchFile);
    } else if (!droppedRom && !saveFile && unknownFiles[0]) {
      handleLocalPatchPicked(unknownFiles[0]);
    }
  }

  async function startPatch(): Promise<void> {
    if (!canStartPatch || !romFile || !romInfo) return;

    patchError = '';
    patchResult = null;

    const outputFilename = outputName;

    let saveHandle: any = null;
    if (canDirectSave) {
      try {
        saveHandle = await promptSaveFileHandle(outputFilename);
      } catch (err: any) {
        if (err?.name === 'AbortError') return;
        saveHandle = null;
      }
    }

    patching = true;
    patchProgress = {
      phase: companionSpec?.mode === 'chain' ? 'stage-1' : isCustomMode ? 'apply-patch' : 'download-patch',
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
            : isCustomMode
              ? 'Reading local patch...'
              : 'Connecting to patch stream...',
    };

    const virtualRomSize =
      isCustomMode
        ? (customPadTo512 && romFile.size < CLEAN_B2_SIZE ? CLEAN_B2_SIZE : romFile.size)
        : (romMatchState === 'trimmed-ok' ? selectedRelease!.expectedInputSize : romFile.size);

    const parts = selectedRelease ? resolveReleaseParts(selectedRelease, manifest) : undefined;

    const job = applyPatchInWorker({
      romFile,
      virtualRomSize,
      companionFile: companionSpec ? companionFile! : undefined,
      companionMode: companionSpec?.mode,
      companionStage1ExpectedSize: companionSpec?.stage1OutputSize,
      companionStage1ExpectedSha256: companionSpec?.stage1OutputSha256,
      companionStage1Label: companionSpec?.stage1OutputLabel,
      localPatchFile: isCustomMode ? localPatchFile! : undefined,
      parts: isCustomMode ? undefined : parts,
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
        showGuideToast(`Built ${res.outputFilename} — download started!`, 'ok');
      }
    } catch (err: any) {
      if (err?.name === 'AbortError') {
        patchError = 'Patching cancelled.';
      } else {
        patchError = err instanceof Error ? err.message : String(err);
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
    if (!patchResult || patchResult.delivery === 'fs-handle') return;
    try {
      await triggerResultDownload(patchResult);
    } catch (err) {
      patchError = err instanceof Error ? err.message : String(err);
    }
  }
</script>

<section id="vol-patcher" class="patch-wrap" aria-label="Client-Side ROM &amp; 3DS CIA Patcher">
  <!-- Header matching Strategy Guide & Trainer Profile hierarchy -->
  <header class="patch-top-hdr">
    <div class="patch-top-copy">
      <div class="patch-kicker">100% Client-Side · Zero ROM Upload · SHA-256 Verified</div>
      <h1 class="patch-title">ROM &amp; New 3DS CIA Patcher</h1>
      <p class="patch-sub">
        Pick your output format and battle backgrounds below, supply your ROM and <strong>Boundless Black 2 v1.1.0</strong> patch,
        and build your DS ROM or native New 3DS CIA locally in the browser.
      </p>
    </div>
    <div class="patch-spec-strip" aria-label="Patcher guarantees">
      <span class="patch-spec-chip">
        <svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-bolt"/></svg>
        <span>~80 MB RAM</span>
      </span>
      <span class="patch-spec-chip">
        <svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-sliders"/></svg>
        <span>100% Local</span>
      </span>
      <span class="patch-spec-chip">
        <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-shield"/></svg>
        <span>SHA-256 Verified</span>
      </span>
    </div>
  </header>

  <!-- Live 3-Stage Pipeline Stepper -->
  <div class="patch-stepper" aria-label="Patching progress overview">
    <div class="ps-step" class:is-done={targetReady} class:is-active={!targetReady}>
      <span class="ps-dot" aria-hidden="true">
        {#if targetReady}
          <svg class="ui-ic" aria-hidden="true"><use href="#ic-check"/></svg>
        {:else}
          1
        {/if}
      </span>
      <div class="ps-copy">
        <b>Configure Build</b>
        <span>
          {#if isCustomMode}
            {buildSummaryLabel}
          {:else if hasHostedParts}
            {buildSummaryLabel}
          {:else}
            {buildSummaryLabel} · Not hosted
          {/if}
        </span>
      </div>
    </div>
    <span class="ps-arrow" aria-hidden="true">
      <svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8h10M9.5 4.5 13 8l-3.5 3.5"/></svg>
    </span>
    <div
      class="ps-step"
      class:is-done={inputsReady}
      class:is-warn={(romMatchState === 'mismatch' || companionMatchState === 'mismatch') && !isCustomMode}
      class:is-active={targetReady && !inputsReady}
    >
      <span class="ps-dot" aria-hidden="true">
        {#if inputsReady}
          <svg class="ui-ic" aria-hidden="true"><use href="#ic-check"/></svg>
        {:else if (romMatchState === 'mismatch' || companionMatchState === 'mismatch') && !isCustomMode}
          <svg class="ui-ic" aria-hidden="true"><use href="#ic-warn"/></svg>
        {:else}
          2
        {/if}
      </span>
      <div class="ps-copy">
        <b>{isCustomMode ? 'ROM + Local Patch' : companionSpec ? 'ROM + BB2 Patch' : 'Base .nds ROM'}</b>
        <span>
          {#if romInspecting || companionInspecting}
            Verifying checksums…
          {:else if inputsReady}
            {isCustomMode ? 'ROM & patch loaded' : companionSpec ? `Verified ${expectedInputGameCode} + BB2 v1.1.0` : `Verified ${expectedInputGameCode}`}
          {:else if romMatchState === 'mismatch' || companionMatchState === 'mismatch'}
            Checksum mismatch
          {:else if romReady && companionSpec && !companionFile}
            ROM verified · add BB2 patch
          {:else if romReady && isCustomMode && !localPatchFile}
            ROM loaded · add local patch
          {:else}
            Drop {expectedInputGameCode} .nds{companionSpec ? ' + BB2 .xdelta' : isCustomMode ? ' + local patch' : ''}
          {/if}
        </span>
      </div>
    </div>
    <span class="ps-arrow" aria-hidden="true">
      <svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8h10M9.5 4.5 13 8l-3.5 3.5"/></svg>
    </span>
    <div class="ps-step" class:is-done={!!patchResult} class:is-active={canStartPatch || patching}>
      <span class="ps-dot" aria-hidden="true">
        {#if patchResult}
          <svg class="ui-ic" aria-hidden="true"><use href="#ic-check"/></svg>
        {:else}
          3
        {/if}
      </span>
      <div class="ps-copy">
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
  <div class="patch-grid">
    <!-- STEP 1: Build Configuration Form -->
    <div class="patch-card">
      <div class="patch-card-head">
        <div class="patch-head-id">
          <span class="patch-orb is-gold" aria-hidden="true">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <polygon points="12 2 2 7 12 12 22 7 12 2"/>
              <polyline points="2 17 12 22 22 17"/>
              <polyline points="2 12 12 17 22 12"/>
            </svg>
          </span>
          <div class="patch-head-titles">
            <h2>1. Configure Build</h2>
            <p>Select your output format, battle backgrounds, or a local patch file</p>
          </div>
        </div>
        <span class="patch-status-pill" class:is-ok={targetReady} class:is-warn={!isCustomMode && !!selectedRelease && !hasHostedParts}>
          {#if isCustomMode}
            {localPatchFile ? 'Patch Loaded' : 'Local Mode'}
          {:else if hasHostedParts}
            Hosted Ready
          {:else}
            Not Hosted
          {/if}
        </span>
      </div>

      <div class="pform">
        <!-- Patch Source Segmented Control -->
        <div class="pform-field">
          <div class="pform-lbl">Patch Source</div>
          <div class="pform-seg" role="tablist" aria-label="Patch source">
            <button
              type="button"
              role="tab"
              aria-selected={!isCustomMode}
              class="pform-seg-btn"
              class:active={!isCustomMode}
              disabled={patching || (manifestLoaded && !hasOfficialReleases)}
              onclick={() => setBuildSource('hosted')}
            >
              Official Release
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={isCustomMode}
              class="pform-seg-btn"
              class:active={isCustomMode}
              disabled={patching}
              onclick={() => setBuildSource('custom')}
            >
              Custom Local Patch
            </button>
          </div>
        </div>

        {#if !isCustomMode}
          {#if !manifestLoaded}
            <div class="patch-muted-note">Loading release manifest…</div>
          {:else}
            <!-- Output Format Field -->
            <div class="pform-field">
              <div class="pform-lbl">Output Format</div>
              <div class="pform-choices" role="radiogroup" aria-label="Output format">
                <button
                  type="button"
                  role="radio"
                  aria-checked={outputPlatform === 'nds-rom'}
                  class="pform-choice"
                  class:active={outputPlatform === 'nds-rom'}
                  disabled={patching || !hasNdsOption}
                  onclick={() => setOutputPlatform('nds-rom')}
                >
                  <div class="pform-ch-top">
                    <span class="pform-ch-title">DS ROM</span>
                    <span class="pform-pill is-nds">.nds</span>
                  </div>
                  <span class="pform-ch-desc">melonDS, Delta, RetroArch &amp; TWiLight</span>
                </button>
                <button
                  type="button"
                  role="radio"
                  aria-checked={outputPlatform === '3ds-cia'}
                  class="pform-choice"
                  class:active={outputPlatform === '3ds-cia'}
                  disabled={patching || !hasCiaOption}
                  onclick={() => setOutputPlatform('3ds-cia')}
                >
                  <div class="pform-ch-top">
                    <span class="pform-ch-title">New 3DS</span>
                    <span class="pform-pill is-cia">.cia</span>
                  </div>
                  <span class="pform-ch-desc">Widescreen, 3D, speed-up &amp; LiveSync</span>
                </button>
              </div>
            </div>

            <!-- Battle Backgrounds Field -->
            <div class="pform-field">
              <div class="pform-lbl">Battle Backgrounds</div>
              <div class="pform-choices" role="radiogroup" aria-label="Battle backgrounds">
                <button
                  type="button"
                  role="radio"
                  aria-checked={!use3dBackgrounds}
                  class="pform-choice"
                  class:active={!use3dBackgrounds}
                  disabled={patching || !hasClassicOption}
                  onclick={() => setUse3dBackgrounds(false)}
                >
                  <div class="pform-ch-top">
                    <span class="pform-ch-title">Classic 2D</span>
                    <span class="pform-pill is-2d">2D</span>
                  </div>
                  <span class="pform-ch-desc">Uses clean <code>Black 2.nds</code></span>
                </button>
                <button
                  type="button"
                  role="radio"
                  aria-checked={use3dBackgrounds}
                  class="pform-choice"
                  class:active={use3dBackgrounds}
                  disabled={patching || !has3dOption}
                  onclick={() => setUse3dBackgrounds(true)}
                >
                  <div class="pform-ch-top">
                    <span class="pform-ch-title">3D Backdrops</span>
                    <span class="pform-pill is-3d">84 3D</span>
                  </div>
                  <span class="pform-ch-desc">Uses <code>Cascade White 2.nds</code></span>
                </button>
              </div>
            </div>

            <!-- Live Resolved Build Summary -->
            {#if selectedRelease}
              <div class="pform-summary">
                <div class="pform-sum-hdr">
                  <span class="pform-sum-k">Build Summary</span>
                  <span class="pform-sum-ver">v{selectedRelease.version}</span>
                </div>
                <dl class="pform-sum-grid">
                  <div class="pform-sum-row">
                    <dt>Output</dt>
                    <dd class="is-mono">{selectedRelease.outputFilename}</dd>
                  </div>
                  <div class="pform-sum-row">
                    <dt>Base ROM</dt>
                    <dd>{requiresCascadeRom ? 'Cascade White 2 v0.1.82' : 'Pokémon Black 2'} (<code>{selectedRelease.expectedInputGameCode}</code>)</dd>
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
                  <div class="pform-unhosted">
                    <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-warn"/></svg>
                    <span>
                      CDN chunks not published yet — generate locally via
                      <code>{outputPlatform === 'nds-rom' ? 'make release-web-local' : 'make release-cia-local'}</code>
                      or switch to <strong>Custom Local Patch</strong> above.
                    </span>
                  </div>
                {/if}
              </div>
            {/if}
          {/if}
        {:else}
          <!-- Custom Local Patch Form Options -->
          <div class="pform-custom-note">
            Apply any local <code>.vcdiff.gz</code> or uncompressed <code>.xdelta</code>
            (<code>xdelta3 -S none</code>) 100% offline. Supports both <code>.nds</code> and <code>.cia</code> outputs.
          </div>

          <label class="custom-field">
            <span>Output Filename</span>
            <input
              type="text"
              bind:value={customOutputName}
              disabled={patching}
              placeholder="boundless-black2-enhanced-redux.nds"
            />
          </label>

          <label class="patch-toggle-row">
            <span class="patch-toggle-lbl">
              <b>Auto-pad trimmed <code>.nds</code> to 512 MB</b>
              <span>Fills trailing bytes with <code>0xFF</code> to match untrimmed Black 2 dumps (disable for Cascade White 2 ROMs)</span>
            </span>
            <span class="patch-switch">
              <input type="checkbox" bind:checked={customPadTo512} disabled={patching} />
              <span class="patch-switch-track"></span>
            </span>
          </label>
        {/if}
      </div>

      {#if !isCustomMode && selectedRelease?.highlights && selectedRelease.highlights.length > 0}
        <ul class="patch-highlights">
          {#each selectedRelease.highlights as hl}
            <li>
              <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-check"/></svg>
              <span>
                {#each parseInlineCode(hl) as seg}
                  {#if seg.code}<code>{seg.text}</code>{:else}{seg.text}{/if}
                {/each}
              </span>
            </li>
          {/each}
        </ul>
      {/if}

      <div class="patch-card-foot">
        <svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-shield"/></svg>
        <span>RFC 3284 VCDIFF decoder runs locally in a dedicated Web Worker — zero bytes ever uploaded.</span>
      </div>
    </div>

    <!-- STEP 2: Source ROM & Companion / Local Patch -->
    <div class="patch-card">
      <div class="patch-card-head">
        <div class="patch-head-id">
          <span class="patch-orb is-sky" aria-hidden="true">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M5 3h11l3 3v15a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Z"/>
              <path d="M8 3v6h8V3"/>
              <rect x="8" y="13" width="8" height="5" rx="1"/>
            </svg>
          </span>
          <div class="patch-head-titles">
            <h2>2. Supply Required Files</h2>
            <p>
              {#if isCustomMode}
                Base <strong>.nds ROM</strong> + local <strong>.vcdiff.gz / .xdelta</strong> patch
              {:else}
                <strong>{expectedInputTitle}</strong> (<code>{expectedInputGameCode}</code>)
                {#if companionSpec}
                  + <strong>{companionSpec.filename}</strong>
                {/if}
              {/if}
            </p>
          </div>
        </div>
        <span
          class="patch-status-pill"
          class:is-ok={inputsReady}
          class:is-warn={!isCustomMode && (romMatchState === 'mismatch' || companionMatchState === 'mismatch')}
          class:is-sky={romInspecting || companionInspecting}
        >
          {#if romInspecting || companionInspecting}
            Verifying…
          {:else if inputsReady}
            All Verified
          {:else if !isCustomMode && (romMatchState === 'mismatch' || companionMatchState === 'mismatch')}
            Mismatch
          {:else if romReady && (companionSpec || isCustomMode)}
            1 / 2 Ready
          {:else}
            Awaiting Files
          {/if}
        </span>
      </div>

      {#if companionSpec && !isCustomMode}
        <div class="patch-pipeline-note" class:is-chain-flow={companionSpec.mode === 'chain'}>
          <div class="pl2-flow" aria-label="Patch pipeline flow">
            {#if companionSpec.mode === 'chain'}
              <span class="pl2-node">Black 2.nds</span>
              <span class="pl2-arrow" aria-hidden="true">+</span>
              <span class="pl2-node">BB2 v1.1.0 Patch</span>
              <span class="pl2-arrow" aria-hidden="true">→</span>
              <span class="pl2-node is-accent">+ Redux Delta</span>
              <span class="pl2-arrow" aria-hidden="true">→</span>
              <span class="pl2-node is-done">Classic 2D Build</span>
            {:else}
              <span class="pl2-node">Cascade White 2 ROM</span>
              <span class="pl2-arrow" aria-hidden="true">+</span>
              <span class="pl2-node">BB2 v1.1.0 Patch</span>
              <span class="pl2-arrow" aria-hidden="true">→</span>
              <span class="pl2-node is-accent">3-Way Merge Delta</span>
              <span class="pl2-arrow" aria-hidden="true">→</span>
              <span class="pl2-node is-done">+3D Backdrops Build</span>
            {/if}
          </div>
          <p>{companionSpec.description || selectedRelease?.inputHint}</p>
        </div>
      {/if}

      <!-- Input 2A: Base .nds ROM -->
      <div class="patch-sub-label">
        <span>2A. {isCustomMode ? 'Base .nds ROM' : requiresCascadeRom ? 'Cascade White 2 v0.1.82 ROM' : 'Base Pokémon Black 2 ROM'}</span>
        {#if !isCustomMode}
          <code>{expectedInputGameCode}</code>
        {/if}
      </div>
      <label
        class="patch-dropzone"
        class:drag-over={dragRomOver}
        class:is-ok={romMatchState === 'exact' || romMatchState === 'trimmed-ok'}
        class:is-warn={romMatchState === 'mismatch'}
        ondragenter={onRomDragEnter}
        ondragover={onRomDragOver}
        ondragleave={onRomDragLeave}
        ondrop={onRomDrop}
      >
        <input type="file" accept=".nds" hidden onchange={onRomInputChange} disabled={patching} />
        <span class="dz-ico-box" class:is-ok={romMatchState === 'exact' || romMatchState === 'trimmed-ok'} class:is-warn={romMatchState === 'mismatch'} aria-hidden="true">
          {#if romMatchState === 'exact' || romMatchState === 'trimmed-ok'}
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>
          {:else if romMatchState === 'mismatch'}
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4"/><circle cx="12" cy="17" r=".6" fill="currentColor"/></svg>
          {:else}
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
          {/if}
        </span>
        <div class="dz-main">
          {#if romFile}
            <div class="dz-name">{romFile.name}</div>
            <div class="dz-hint">{formatBytes(romFile.size)} · Drop another <code>.nds</code> or click to replace</div>
          {:else}
            <div class="dz-name">Drop <code>{isCustomMode ? 'your base .nds ROM' : expectedInputTitle}</code> here</div>
            <div class="dz-hint">
              {#if !isCustomMode && requiresCascadeRom}
                Expected {formatBytes(CASCADE_W2_SIZE)} Cascade White 2 v0.1.82 ROM · Processed locally
              {:else}
                Trimmed dumps auto-padded to 512 MB · Processed locally
              {/if}
            </div>
          {/if}
        </div>
        <span class="dz-browse-pill">{romFile ? 'Replace ROM' : 'Choose .nds'}</span>
      </label>

      {#if romInspecting && romInspectProgress}
        <div class="patch-mini-prog">
          <div class="patch-bar"><div class="patch-bar-fill" style:width={`${Math.round(romInspectProgress.fraction * 100)}%`}></div></div>
          <div class="patch-bar-lbl">
            <span>{romInspectProgress.detail}</span>
            <span>{Math.round(romInspectProgress.fraction * 100)}%</span>
          </div>
        </div>
      {/if}

      {#if romError}
        <div class="patch-alert patch-alert-err">
          <svg class="ui-ic" aria-hidden="true"><use href="#ic-warn"/></svg>
          <span>{romError}</span>
        </div>
      {/if}

      {#if romInfo}
        {@const displaySha = romMatchState === 'trimmed-ok' ? romInfo.paddedSha256 : romInfo.rawSha256}
        <div class="rom-status" class:ok={romMatchState === 'exact' || romMatchState === 'trimmed-ok'} class:warn={romMatchState === 'mismatch'}>
          <div class="rs-row">
            <span class="rs-badge" class:ok={romMatchState === 'exact' || romMatchState === 'trimmed-ok'} class:warn={romMatchState === 'mismatch'}>
              {#if romMatchState === 'exact'}
                <svg class="ui-ic" aria-hidden="true"><use href="#ic-check"/></svg>
                Verified {expectedInputShortName}
              {:else if romMatchState === 'trimmed-ok'}
                <svg class="ui-ic" aria-hidden="true"><use href="#ic-check"/></svg>
                Verified {expectedInputShortName} (Trimmed Auto-Padded)
              {:else}
                <svg class="ui-ic" aria-hidden="true"><use href="#ic-warn"/></svg>
                Checksum Mismatch
              {/if}
            </span>
            <div class="rs-chips">
              <span class="rs-chip">{romInfo.headerTitle || 'NDS'}</span>
              <span class="rs-chip is-mono">{romInfo.gameCode || '????'}</span>
              <span class="rs-chip is-mono">{formatBytes(romInfo.fileSize)}</span>
            </div>
          </div>
          <div class="rs-hash-row">
            <span class="rs-hash-lbl">SHA-256</span>
            <code class="rs-hash-val">{displaySha}</code>
            <button
              type="button"
              class="patch-copy-btn"
              title="Copy ROM SHA-256"
              onclick={() => copyText('rom-sha', displaySha, 'ROM SHA-256')}
            >
              <svg class="ui-ic" aria-hidden="true"><use href={copiedKey === 'rom-sha' ? '#ic-check' : '#ic-clipboard'}/></svg>
            </button>
          </div>
          {#if romMatchState === 'mismatch'}
            <div class="rs-mismatch-note">
              Expected <code>{expectedInputSha256.slice(0, 24)}…</code>
              ({expectedInputTitle}).
              {#if alternateSuggestion}
                <div class="rs-switch-row">
                  <span>Detected valid <strong>{alternateSuggestion.label}</strong>!</span>
                  <button
                    type="button"
                    class="patch-hint-link"
                    onclick={() => setUse3dBackgrounds(alternateSuggestion!.use3dBackgrounds)}
                  >
                    {alternateSuggestion.actionLabel}
                  </button>
                </div>
              {:else if isCustomMode}
                Custom Local Patch mode still allows building if your patch targets this ROM.
              {:else}
                Official release patching requires the matching base ROM for your selected battle backgrounds option.
              {/if}
            </div>
          {/if}
        </div>
      {/if}

      <!-- Input 2B: Required Companion Patch (Boundless Black 2 v1.1.0 .xdelta) -->
      {#if companionSpec && !isCustomMode}
        <div class="patch-companion-box">
          <div class="patch-sub-label">
            <span>2B. {companionSpec.title}</span>
            {#if companionSpec.downloadUrl}
              <a
                class="patch-ext-link"
                href={companionSpec.downloadUrl}
                target="_blank"
                rel="noopener noreferrer"
              >
                {companionSpec.downloadLabel || 'Get official patch'} ↗
              </a>
            {/if}
          </div>

          <label
            class="patch-dropzone patch-dropzone-sm"
            class:drag-over={dragCompanionOver}
            class:is-ok={companionMatchState === 'exact'}
            class:is-warn={companionMatchState === 'mismatch'}
            ondragenter={onCompanionDragEnter}
            ondragover={onCompanionDragOver}
            ondragleave={onCompanionDragLeave}
            ondrop={onCompanionDrop}
          >
            <input type="file" accept=".xdelta,.vcdiff,.delta,.patch" hidden onchange={onCompanionInputChange} disabled={patching} />
            <span
              class="dz-ico-box dz-ico-sm"
              class:is-ok={companionMatchState === 'exact'}
              class:is-warn={companionMatchState === 'mismatch'}
              aria-hidden="true"
            >
              {#if companionMatchState === 'exact'}
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>
              {:else if companionMatchState === 'mismatch'}
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4"/><circle cx="12" cy="17" r=".6" fill="currentColor"/></svg>
              {:else}
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><polyline points="14 2 14 8 20 8"/><path d="M9 15h6"/><path d="M12 12v6"/></svg>
              {/if}
            </span>
            <div class="dz-main dz-main-left">
              {#if companionFile}
                <div class="dz-name">{companionFile.name}</div>
                <div class="dz-hint">{formatBytes(companionFile.size)} · Shared across all official builds</div>
              {:else}
                <div class="dz-name">Drop <code>{companionSpec.filename}</code> here</div>
                <div class="dz-hint">Expected {formatBytes(companionSpec.size)} · Required for all official builds</div>
              {/if}
            </div>
            <span class="dz-browse-pill dz-browse-sm">{companionFile ? 'Replace' : 'Choose .xdelta'}</span>
          </label>

          {#if companionInspecting && companionInspectProgress}
            <div class="patch-mini-prog">
              <div class="patch-bar"><div class="patch-bar-fill" style:width={`${Math.round(companionInspectProgress.fraction * 100)}%`}></div></div>
              <div class="patch-bar-lbl">
                <span>{companionInspectProgress.detail}</span>
                <span>{Math.round(companionInspectProgress.fraction * 100)}%</span>
              </div>
            </div>
          {/if}

          {#if companionError}
            <div class="patch-alert patch-alert-err">
              <svg class="ui-ic" aria-hidden="true"><use href="#ic-warn"/></svg>
              <span>{companionError}</span>
            </div>
          {/if}

          {#if companionInfo}
            <div class="rom-status" class:ok={companionMatchState === 'exact'} class:warn={companionMatchState === 'mismatch'}>
              <div class="rs-row">
                <span class="rs-badge" class:ok={companionMatchState === 'exact'} class:warn={companionMatchState === 'mismatch'}>
                  {#if companionMatchState === 'exact'}
                    <svg class="ui-ic" aria-hidden="true"><use href="#ic-check"/></svg>
                    Verified {companionSpec.title}
                  {:else}
                    <svg class="ui-ic" aria-hidden="true"><use href="#ic-warn"/></svg>
                    Patch Checksum Mismatch
                  {/if}
                </span>
                <div class="rs-chips">
                  <span class="rs-chip">{companionSpec.mode === 'composite' ? '3-Way Merge Input' : 'Stage 1 Patch'}</span>
                  <span class="rs-chip is-mono">{formatBytes(companionInfo.fileSize)}</span>
                </div>
              </div>
              <div class="rs-hash-row">
                <span class="rs-hash-lbl">SHA-256</span>
                <code class="rs-hash-val">{companionInfo.sha256}</code>
                <button
                  type="button"
                  class="patch-copy-btn"
                  title="Copy patch SHA-256"
                  onclick={() => copyText('comp-sha', companionInfo!.sha256, 'Patch SHA-256')}
                >
                  <svg class="ui-ic" aria-hidden="true"><use href={copiedKey === 'comp-sha' ? '#ic-check' : '#ic-clipboard'}/></svg>
                </button>
              </div>
              {#if companionMatchState === 'mismatch'}
                <div class="rs-mismatch-note">
                  Expected <code>{companionSpec.sha256.slice(0, 24)}…</code> ({companionSpec.filename}, {formatBytes(companionSpec.size)}).
                </div>
              {/if}
            </div>
          {/if}
        </div>
      {/if}

      {#if isCustomMode}
        <div class="patch-custom-box">
          <div class="patch-sub-label"><span>2B. Local Delta Patch File</span></div>
          <label
            class="patch-dropzone patch-dropzone-sm"
            class:drag-over={dragPatchOver}
            class:is-ok={!!localPatchFile}
            ondragenter={onPatchDragEnter}
            ondragover={onPatchDragOver}
            ondragleave={onPatchDragLeave}
            ondrop={onPatchDrop}
          >
            <input type="file" accept=".gz,.vcdiff,.xdelta,.delta,.patch" hidden onchange={onPatchInputChange} disabled={patching} />
            <span class="dz-ico-box dz-ico-sm" class:is-ok={!!localPatchFile} aria-hidden="true">
              {#if localPatchFile}
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>
              {:else}
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><polyline points="14 2 14 8 20 8"/><path d="M9 15h6"/><path d="M12 12v6"/></svg>
              {/if}
            </span>
            <div class="dz-main dz-main-left">
              {#if localPatchFile}
                <div class="dz-name">{localPatchFile.name}</div>
                <div class="dz-hint">{formatBytes(localPatchFile.size)} · Click or drop to replace</div>
              {:else}
                <div class="dz-name">Drop <code>.vcdiff.gz</code> or <code>.xdelta</code> patch</div>
                <div class="dz-hint">Built with <code>xdelta3 -S none -B 536870912</code></div>
              {/if}
            </div>
            <span class="dz-browse-pill dz-browse-sm">{localPatchFile ? 'Replace' : 'Browse'}</span>
          </label>
        </div>
      {/if}
    </div>
  </div>

  <!-- STEP 3: Build & Save Action Dock -->
  <div class="patch-card patch-action-card" class:is-ready={canStartPatch}>
    <div class="patch-action-row">
      <div class="patch-action-info">
        <span class="patch-orb" class:is-emerald={canStartPatch || !!patchResult} class:is-neutral={!canStartPatch && !patchResult} aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
            <polyline points="7 10 12 15 17 10"/>
            <line x1="12" y1="15" x2="12" y2="3"/>
          </svg>
        </span>
        <div class="patch-action-copy">
          <div class="patch-action-title-row">
            <h2>3. Build &amp; Save</h2>
            <code class="patch-out-name">{outputName}</code>
          </div>
          <p class="patch-action-sub">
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
          <button type="button" class="patch-btn patch-btn-cancel" onclick={cancelPatch}>
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-stop"/></svg>
            Cancel
          </button>
        {:else}
          <button
            type="button"
            class="patch-btn patch-btn-primary"
            disabled={!canStartPatch}
            title={disabledReason || undefined}
            onclick={startPatch}
          >
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-bolt"/></svg>
            Build &amp; Save {outputExt}
          </button>
        {/if}
      </div>
    </div>

    {#if disabledReason}
      <div class="patch-hint-bar" role="status">
        <div class="patch-hint-msg">
          <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-warn"/></svg>
          <span>{disabledReason}</span>
        </div>
      </div>
    {/if}

    {#if patching && patchProgress}
      <div class="patch-prog-wrap">
        <div class="patch-bar patch-bar-lg">
          <div class="patch-bar-fill" style:width={`${Math.max(2, Math.round(patchProgress.fraction * 100))}%`}></div>
        </div>
        <div class="patch-prog-meta">
          <span>{patchProgress.detail}</span>
          <span class="is-mono">
            {Math.round(patchProgress.fraction * 100)}%
            {#if patchProgress.speedBps}
              · {(patchProgress.speedBps / 1048576).toFixed(1)} MB/s
            {/if}
          </span>
        </div>
      </div>
    {/if}

    {#if patchError}
      <div class="patch-alert patch-alert-err">
        <svg class="ui-ic" aria-hidden="true"><use href="#ic-warn"/></svg>
        <span>{patchError}</span>
      </div>
    {/if}

    {#if patchResult}
      <div class="patch-done">
        <div class="pd-hdr">
          <span class="pd-ok">
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-check"/></svg>
            {patchResult.outputFilename} ready
          </span>
          <span class="pd-stats">
            {formatBytes(patchResult.outputBytes)} · {(patchResult.elapsedMs / 1000).toFixed(1)}s · {patchResult.windows} windows
            {#if patchResult.sha256Verified === true}
              · <strong>SHA-256 Verified</strong>
            {/if}
          </span>
        </div>
        <div class="rs-hash-row">
          <span class="rs-hash-lbl">Output SHA-256</span>
          <code class="rs-hash-val">{patchResult.outputSha256}</code>
          <button
            type="button"
            class="patch-copy-btn"
            title="Copy output SHA-256"
            onclick={() => copyText('out-sha', patchResult!.outputSha256, 'Output SHA-256')}
          >
            <svg class="ui-ic" aria-hidden="true"><use href={copiedKey === 'out-sha' ? '#ic-check' : '#ic-clipboard'}/></svg>
          </button>
        </div>
        {#if patchResult.delivery !== 'fs-handle'}
          <button type="button" class="patch-btn patch-btn-sec" onclick={redownloadResult}>
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-install"/></svg>
            Download Again
          </button>
        {/if}
      </div>
    {/if}
  </div>

  <!-- Install & Save Parity Guide Cards -->
  <div class="patch-guide-grid">
    <div class="patch-info-card">
      <div class="pic-head">
        <span class="pic-ico is-gold" aria-hidden="true">
          <svg class="ui-ic" aria-hidden="true"><use href="#ic-install"/></svg>
        </span>
        <h3>{outputExt === '.nds' ? '1. Play on DS / Emulator' : '1. Install via FBI'}</h3>
      </div>
      {#if outputExt === '.nds'}
        <p>
          Open the generated <code>.nds</code> ROM directly in <strong>melonDS</strong>, <strong>Delta</strong>,
          <strong>RetroArch</strong>, or copy to your SD card for <strong>TWiLight Menu++</strong> / flashcarts.
        </p>
      {:else}
        <p>
          Copy the generated <code>.cia</code> to <code>sdmc:/cias/</code> on your New 3DS SD card (Luma3DS CFW),
          open <strong>FBI</strong> → <strong>SD</strong> → <code>cias/</code> → <strong>Install and delete CIA</strong>.
        </p>
      {/if}
    </div>

    <div class="patch-info-card">
      <div class="pic-head">
        <span class="pic-ico is-emerald" aria-hidden="true">
          <svg class="ui-ic" aria-hidden="true"><use href="#ic-save"/></svg>
        </span>
        <h3>2. Exact 1 MiB Save Parity</h3>
      </div>
      <p>
        All builds share byte-for-byte compatible 1 MiB saves
        {#if outputExt === '.cia'}
          at <code>{selectedRelease?.savePath || 'sdmc:/3ds/pokebw-3ds/boundless-b2/save.sav'}</code>
        {/if}
        — seamlessly transferable between Classic 2D, 3D Backdrops, melonDS, TWiLight Menu++, and New 3DS.
      </p>
      <button type="button" class="pic-action-btn" onclick={openTrainerProfile}>
        <svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-signal"/></svg>
        Open Trainer Profile &amp; LiveSync →
      </button>
    </div>

    <div class="patch-info-card">
      <div class="pic-head">
        <span class="pic-ico is-sky" aria-hidden="true">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>
        </span>
        <h3>3. Desktop CLI Alternative</h3>
      </div>
      <p>Every <code>.vcdiff.gz</code> patch is standard RFC 3284 VCDIFF:</p>
      <div class="pic-cli-box">
        <code>{cliCommand}</code>
        <button
          type="button"
          class="patch-copy-btn"
          title="Copy CLI command"
          onclick={() => copyText('cli', cliCommand, 'CLI command')}
        >
          <svg class="ui-ic" aria-hidden="true"><use href={copiedKey === 'cli' ? '#ic-check' : '#ic-clipboard'}/></svg>
        </button>
      </div>
    </div>
  </div>
</section>
