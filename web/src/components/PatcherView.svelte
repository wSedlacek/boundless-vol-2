<script lang="ts">
  import { onMount } from 'svelte';
  import '../styles/10-patcher.css';
  import type {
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
    inspectRomInWorker,
    loadPatchManifest,
    promptSaveFileHandle,
    resolveReleaseParts,
    supportsSaveFilePicker,
    triggerResultDownload,
    type ApplyPatchJob,
  } from '../lib/patcher-client';
  import { showGuideToast } from '../lib/state.svelte';

  const CLEAN_B2_SHA256 = '2e6b2415354aa41471bc7617068dce059a59931bf5c4348a264f8043f297683a';
  const CLEAN_B2_SIZE = 536870912;

  let manifest = $state<PatchManifest | null>(null);
  let manifestLoaded = $state(false);
  let selectedId = $state<string>('custom');

  let romFile = $state<File | null>(null);
  let romInfo = $state<RomInspectResult | null>(null);
  let romInspecting = $state(false);
  let romInspectProgress = $state<PatchProgressEvent | null>(null);
  let romError = $state('');

  let localPatchFile = $state<File | null>(null);
  let customOutputName = $state('boundless-black2-enhanced-redux.cia');
  let customPadTo512 = $state(true);

  let patching = $state(false);
  let patchProgress = $state<PatchProgressEvent | null>(null);
  let patchResult = $state<PatchDoneResult | null>(null);
  let patchError = $state('');
  let activeJob: ApplyPatchJob | null = null;

  let dragRomOver = $state(false);
  let dragPatchOver = $state(false);

  const selectedRelease = $derived<PatchReleaseEntry | null>(
    selectedId === 'custom'
      ? null
      : (manifest?.releases.find((r) => r.id === selectedId) ?? null),
  );

  const hasHostedParts = $derived<boolean>(
    !!selectedRelease && Array.isArray(selectedRelease.parts) && selectedRelease.parts.length > 0,
  );

  const romMatchState = $derived<'none' | 'checking' | 'exact' | 'trimmed-ok' | 'mismatch'>((() => {
    if (romInspecting) return 'checking';
    if (!romInfo) return 'none';
    const expected = selectedRelease?.expectedInputSha256?.toLowerCase() || CLEAN_B2_SHA256;
    if (romInfo.rawSha256 === expected) return 'exact';
    if (romInfo.isTrimmed && romInfo.paddedSha256 === expected) return 'trimmed-ok';
    return 'mismatch';
  })());

  const canStartPatch = $derived<boolean>((() => {
    if (patching || romInspecting || !romFile || !romInfo) return false;
    if (selectedId === 'custom') {
      return !!localPatchFile;
    }
    if (!selectedRelease || !hasHostedParts) return false;
    return romMatchState === 'exact' || romMatchState === 'trimmed-ok';
  })());

  const canDirectSave = typeof window !== 'undefined' && supportsSaveFilePicker();

  onMount(() => {
    cleanupStaleOpfsTempFiles().catch(() => {});
    loadPatchManifest()
      .then((m) => {
        manifest = m;
        manifestLoaded = true;
        if (m && m.releases.length > 0) {
          const playable = m.releases.find((r) => r.featured && r.parts.length > 0)
            || m.releases.find((r) => r.parts.length > 0)
            || m.releases.find((r) => r.featured)
            || m.releases[0];
          selectedId = playable.id;
        } else {
          selectedId = 'custom';
        }
      })
      .catch(() => {
        manifestLoaded = true;
        selectedId = 'custom';
      });
  });

  function selectTarget(id: string): void {
    if (patching) return;
    selectedId = id;
    patchError = '';
    patchResult = null;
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
      const expectedSize = selectedRelease?.expectedInputSize || CLEAN_B2_SIZE;
      const info = await inspectRomInWorker(file, {
        expectedSize,
        onProgress(p) {
          romInspectProgress = p;
        },
      });
      romInfo = info;
    } catch (err) {
      romError = err instanceof Error ? err.message : String(err);
    } finally {
      romInspecting = false;
      romInspectProgress = null;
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
      customOutputName = /cia/i.test(file.name) ? `${base}.cia` : `${base}.cia`;
    } else if (base) {
      customOutputName = base;
    }
  }

  function onRomInputChange(e: Event): void {
    const input = e.currentTarget as HTMLInputElement;
    handleRomPicked(input.files?.[0]);
  }

  function onPatchInputChange(e: Event): void {
    const input = e.currentTarget as HTMLInputElement;
    handleLocalPatchPicked(input.files?.[0]);
  }

  function onRomDrop(e: DragEvent): void {
    e.preventDefault();
    dragRomOver = false;
    const file = e.dataTransfer?.files?.[0];
    if (file) handleRomPicked(file);
  }

  function onPatchDrop(e: DragEvent): void {
    e.preventDefault();
    dragPatchOver = false;
    const file = e.dataTransfer?.files?.[0];
    if (file) handleLocalPatchPicked(file);
  }

  async function startPatch(): Promise<void> {
    if (!canStartPatch || !romFile || !romInfo) return;

    patchError = '';
    patchResult = null;

    const outputFilename =
      selectedId === 'custom'
        ? (customOutputName.trim() || 'patched-output.cia')
        : selectedRelease!.outputFilename;

    let saveHandle: any = null;
    if (canDirectSave) {
      try {
        saveHandle = await promptSaveFileHandle(outputFilename);
      } catch (err: any) {
        if (err?.name === 'AbortError') return; // User closed Save dialog
        saveHandle = null;
      }
    }

    patching = true;
    patchProgress = {
      phase: selectedId === 'custom' ? 'apply-patch' : 'download-patch',
      fraction: 0,
      bytesDone: 0,
      bytesTotal: selectedRelease?.outputSize || 0,
      detail: selectedId === 'custom' ? 'Reading local patch...' : 'Connecting to patch stream...',
    };

    const virtualRomSize =
      selectedId === 'custom'
        ? (customPadTo512 && romFile.size < CLEAN_B2_SIZE ? CLEAN_B2_SIZE : romFile.size)
        : (romMatchState === 'trimmed-ok' ? selectedRelease!.expectedInputSize : romFile.size);

    const parts = selectedRelease ? resolveReleaseParts(selectedRelease, manifest) : undefined;

    const job = applyPatchInWorker({
      romFile,
      virtualRomSize,
      localPatchFile: selectedId === 'custom' ? localPatchFile! : undefined,
      parts: selectedId === 'custom' ? undefined : parts,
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

<section id="vol-patcher" class="patch-wrap" aria-label="3DS CIA &amp; ROM Patcher">
  <header class="patch-hero">
    <div class="patch-hero-top">
      <div>
        <div class="patch-kicker">100% Client-Side · Zero ROM Upload · Streaming VCDIFF</div>
        <h1 class="patch-title">New 3DS CIA &amp; ROM Patcher</h1>
        <p class="patch-sub">
          Exchange your legally dumped <strong>Pokémon Black 2 (USA, Europe).nds</strong> for a native New 3DS
          <code>.cia</code> build directly in your browser. Your ROM never leaves your device — only the delta patch is
          streamed and applied locally with full SHA-256 verification.
        </p>
      </div>
      <div class="patch-badges">
        <span class="patch-pill patch-pill-sky">Streaming ~80 MB RAM</span>
        <span class="patch-pill patch-pill-emerald">Auto-Untrim 0xFF</span>
        <span class="patch-pill patch-pill-gold">SHA-256 Verified</span>
      </div>
    </div>
  </header>

  <div class="patch-grid">
    <!-- STEP 1: Target Build -->
    <div class="patch-card">
      <div class="patch-step-hdr">
        <span class="patch-step-num">1</span>
        <div>
          <h2>Choose Output Build</h2>
          <p>Select a hosted release or apply a local <code>.vcdiff.gz</code> / <code>.xdelta</code> patch file.</p>
        </div>
      </div>

      <div class="patch-targets" role="radiogroup" aria-label="Patch target builds">
        {#if manifest && manifest.releases.length > 0}
          {#each manifest.releases as rel (rel.id)}
            {@const active = selectedId === rel.id}
            {@const hosted = rel.parts && rel.parts.length > 0}
            <button
              type="button"
              class="patch-target"
              class:active
              role="radio"
              aria-checked={active}
              disabled={patching}
              onclick={() => selectTarget(rel.id)}
            >
              <div class="pt-top">
                <span class="pt-title">{rel.title}</span>
                {#if rel.badge}
                  <span class="pt-badge" class:pt-badge-cia={rel.platform === '3ds-cia'}>{rel.badge}</span>
                {/if}
              </div>
              <div class="pt-sub">{rel.subtitle}</div>
              <div class="pt-meta">
                <span>v{rel.version}</span>
                <span>·</span>
                <span>Patch: <b>{rel.patchSize > 0 ? formatBytes(rel.patchSize) : 'Not hosted yet'}</b></span>
                <span>·</span>
                <span>Output: <b>{rel.outputSize > 0 ? formatBytes(rel.outputSize) : '—'}</b></span>
                {#if rel.titleId}
                  <span>·</span>
                  <span>TID <code>{rel.titleId}</code></span>
                {/if}
              </div>
              {#if !hosted}
                <div class="pt-unhosted">
                  Release chunks not uploaded to CDN yet — build locally with <code>make release-cia</code> or use Custom Local Patch below.
                </div>
              {/if}
            </button>
          {/each}
        {:else if !manifestLoaded}
          <div class="patch-muted-note">Loading release manifest…</div>
        {/if}

        <button
          type="button"
          class="patch-target"
          class:active={selectedId === 'custom'}
          role="radio"
          aria-checked={selectedId === 'custom'}
          disabled={patching}
          onclick={() => selectTarget('custom')}
        >
          <div class="pt-top">
            <span class="pt-title">Custom Local Patch File</span>
            <span class="pt-badge pt-badge-custom">Offline / Local</span>
          </div>
          <div class="pt-sub">
            Drop any <code>.vcdiff.gz</code> or uncompressed <code>.xdelta</code> (<code>xdelta3 -S none</code>) generated by <code>make release-cia</code>.
          </div>
          <div class="pt-meta">
            <span>Works 100% offline · Supports both .cia and .nds outputs</span>
          </div>
        </button>
      </div>

      {#if selectedRelease?.highlights && selectedRelease.highlights.length > 0}
        <ul class="patch-highlights">
          {#each selectedRelease.highlights as hl}
            <li>{hl}</li>
          {/each}
        </ul>
      {/if}
    </div>

    <!-- STEP 2: Input Files -->
    <div class="patch-card">
      <div class="patch-step-hdr">
        <span class="patch-step-num">2</span>
        <div>
          <h2>Select Your Clean <code>.nds</code> ROM</h2>
          <p>
            Required base: <b>{selectedRelease?.expectedInputTitle || 'Pokémon Black 2 (USA, Europe).nds'}</b>
            (<code>{selectedRelease?.expectedInputGameCode || 'IREO'}</code> · trimmed dumps auto-padded).
          </p>
        </div>
      </div>

      <label
        class="patch-dropzone"
        class:drag-over={dragRomOver}
        class:is-ok={romMatchState === 'exact' || romMatchState === 'trimmed-ok'}
        class:is-warn={romMatchState === 'mismatch'}
        ondragover={(e) => { e.preventDefault(); dragRomOver = true; }}
        ondragleave={() => { dragRomOver = false; }}
        ondrop={onRomDrop}
      >
        <input type="file" accept=".nds" onchange={onRomInputChange} disabled={patching} />
        <div class="dz-icon" aria-hidden="true">🎮</div>
        <div class="dz-main">
          {#if romFile}
            <div class="dz-name">{romFile.name}</div>
            <div class="dz-hint">{formatBytes(romFile.size)} · Click or drop another .nds to replace</div>
          {:else}
            <div class="dz-name">Drop <code>Pokémon Black 2 (USA, Europe).nds</code> here</div>
            <div class="dz-hint">or click to browse · processed locally in a Web Worker</div>
          {/if}
        </div>
      </label>

      {#if romInspecting && romInspectProgress}
        <div class="patch-mini-prog">
          <div class="patch-bar"><div class="patch-bar-fill" style:width={`${Math.round(romInspectProgress.fraction * 100)}%`}></div></div>
          <div class="patch-bar-lbl">{romInspectProgress.detail}</div>
        </div>
      {/if}

      {#if romError}
        <div class="patch-alert patch-alert-err">{romError}</div>
      {/if}

      {#if romInfo}
        <div class="rom-status" class:ok={romMatchState === 'exact' || romMatchState === 'trimmed-ok'} class:warn={romMatchState === 'mismatch'}>
          <div class="rs-row">
            {#if romMatchState === 'exact'}
              <span class="rs-badge ok">✓ Verified Clean Black 2</span>
            {:else if romMatchState === 'trimmed-ok'}
              <span class="rs-badge ok">✓ Verified (Trimmed Dump Auto-Padded)</span>
            {:else}
              <span class="rs-badge warn">! Checksum Mismatch</span>
            {/if}
            <span class="rs-code">{romInfo.headerTitle || 'NDS'} · <code>{romInfo.gameCode || '????'}</code> · {formatBytes(romInfo.fileSize)}</span>
          </div>
          <div class="rs-hash">
            SHA-256: <code>{(romInfo.isTrimmed ? romInfo.paddedSha256 : romInfo.rawSha256).slice(0, 24)}…</code>
            {#if romMatchState === 'mismatch'}
              <div class="rs-mismatch-note">
                Expected <code>{(selectedRelease?.expectedInputSha256 || CLEAN_B2_SHA256).slice(0, 24)}…</code>
                ({selectedRelease?.expectedInputTitle || 'Clean Pokémon Black 2 USA/Europe'}).
                {#if selectedId === 'custom'}
                  Custom patch mode still allows patching if your local patch targets this ROM.
                {:else}
                  Hosted release patching is locked until the matching base ROM is selected.
                {/if}
              </div>
            {/if}
          </div>
        </div>
      {/if}

      {#if selectedId === 'custom'}
        <div class="patch-custom-box">
          <label
            class="patch-dropzone patch-dropzone-sm"
            class:drag-over={dragPatchOver}
            class:is-ok={!!localPatchFile}
            ondragover={(e) => { e.preventDefault(); dragPatchOver = true; }}
            ondragleave={() => { dragPatchOver = false; }}
            ondrop={onPatchDrop}
          >
            <input type="file" accept=".gz,.vcdiff,.xdelta,.delta,.patch" onchange={onPatchInputChange} disabled={patching} />
            <div class="dz-icon" aria-hidden="true">🧩</div>
            <div class="dz-main">
              {#if localPatchFile}
                <div class="dz-name">{localPatchFile.name}</div>
                <div class="dz-hint">{formatBytes(localPatchFile.size)} · Click or drop another patch file</div>
              {:else}
                <div class="dz-name">Drop <code>.vcdiff.gz</code> or uncompressed <code>.xdelta</code> patch</div>
                <div class="dz-hint">Generated with <code>xdelta3 -S none -B 536870912</code> (+ gzip)</div>
              {/if}
            </div>
          </label>

          <div class="custom-opts">
            <label class="custom-field">
              <span>Output filename</span>
              <input type="text" bind:value={customOutputName} disabled={patching} placeholder="boundless-black2-enhanced-redux.cia" />
            </label>
            <label class="custom-chk">
              <input type="checkbox" bind:checked={customPadTo512} disabled={patching} />
              <span>Auto-pad trimmed <code>.nds</code> to 512 MB with <code>0xFF</code></span>
            </label>
          </div>
        </div>
      {/if}
    </div>
  </div>

  <!-- STEP 3: Build & Save -->
  <div class="patch-card patch-action-card">
    <div class="patch-action-row">
      <div class="patch-action-info">
        <div class="patch-step-hdr" style="margin-bottom:4px">
          <span class="patch-step-num">3</span>
          <h2>Build &amp; Save {selectedRelease ? selectedRelease.outputFilename : customOutputName}</h2>
        </div>
        <p class="patch-action-sub">
          {#if canDirectSave}
            Streams directly to your chosen file via File System Access API (~80 MB peak RAM).
          {:else}
            Streams into disk-backed OPFS storage, then triggers a browser download (~80 MB peak RAM).
          {/if}
        </p>
      </div>

      <div class="patch-action-btns">
        {#if patching}
          <button type="button" class="patch-btn patch-btn-cancel" onclick={cancelPatch}>Cancel</button>
        {:else}
          <button
            type="button"
            class="patch-btn patch-btn-primary"
            disabled={!canStartPatch}
            onclick={startPatch}
          >
            ⚡ Build &amp; Save {selectedRelease?.platform === 'nds-rom' ? '.nds' : '.cia'}
          </button>
        {/if}
      </div>
    </div>

    {#if patching && patchProgress}
      <div class="patch-prog-wrap">
        <div class="patch-bar patch-bar-lg">
          <div class="patch-bar-fill" style:width={`${Math.max(2, Math.round(patchProgress.fraction * 100))}%`}></div>
        </div>
        <div class="patch-prog-meta">
          <span>{patchProgress.detail}</span>
          <span>
            {Math.round(patchProgress.fraction * 100)}%
            {#if patchProgress.speedBps}
              · {(patchProgress.speedBps / 1048576).toFixed(1)} MB/s
            {/if}
          </span>
        </div>
      </div>
    {/if}

    {#if patchError}
      <div class="patch-alert patch-alert-err">{patchError}</div>
    {/if}

    {#if patchResult}
      <div class="patch-done">
        <div class="pd-hdr">
          <span class="pd-ok">✓ {patchResult.outputFilename} ready!</span>
          <span class="pd-stats">
            {formatBytes(patchResult.outputBytes)} · {(patchResult.elapsedMs / 1000).toFixed(1)}s · {patchResult.windows} windows
            {#if patchResult.sha256Verified === true}
              · <b>SHA-256 Verified</b>
            {/if}
          </span>
        </div>
        <div class="pd-hash">Output SHA-256: <code>{patchResult.outputSha256}</code></div>
        {#if patchResult.delivery !== 'fs-handle'}
          <button type="button" class="patch-btn patch-btn-sec" onclick={redownloadResult}>
            ↓ Download Again
          </button>
        {/if}
      </div>
    {/if}
  </div>

  <!-- 3DS Install & Save Parity Guide -->
  <div class="patch-card patch-guide-card">
    <h3>Installing on New Nintendo 3DS &amp; Save Parity</h3>
    <div class="patch-guide-cols">
      <div>
        <h4>1. Install via FBI</h4>
        <p>
          Copy the generated <code>.cia</code> to <code>sdmc:/cias/</code> on your New 3DS SD card (Luma3DS CFW),
          open <b>FBI</b> → <b>SD</b> → <code>cias/</code> → <b>Install and delete CIA</b>.
        </p>
      </div>
      <div>
        <h4>2. Exact 1 MiB DS Save Parity</h4>
        <p>
          Saves live at <code>{selectedRelease?.savePath || 'sdmc:/3ds/pokebw-3ds/boundless-b2/save.sav'}</code> —
          byte-for-byte compatible with melonDS / TWiLight Menu++ <code>boundless_black2_enhanced.sav</code> files and
          the <b>Trainer Profile &amp; C-Gear LiveSync</b> tab right here in this guide.
        </p>
      </div>
      <div>
        <h4>3. Desktop CLI Alternative</h4>
        <p>
          Every <code>.vcdiff.gz</code> patch is standard RFC 3284 VCDIFF:
          <code>gunzip -c patch.vcdiff.gz | xdelta3 -d -B 536870912 -s "Black 2.nds" - out.cia</code>
        </p>
      </div>
    </div>
  </div>
</section>
