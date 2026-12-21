<script lang="ts">
  import { Toggle } from '$lib/components/ui/toggle';
  import { appState } from '$lib/state.svelte';
  import { liveLocation } from '$lib/live-location';
  import { ButtonGroup } from '$lib/components/ui/button-group';
  import { Button } from '$lib/components/ui/button';
  import type { Attachment } from 'svelte/attachments';

  const w = () => window as any;

  const TRAIL_ARROW_RE = /\s*(?:\u2192|\u279C|->|\u2197)\s*$/;
  const CHEVRON_RIGHT_HTML =
    '<span class="icon-[lucide--chevron-right] size-3 shrink-0 opacity-70 inline-block align-middle ml-0.5" aria-hidden="true"></span>';

  function cleanAtlasKeyArrows(root: HTMLElement): void {
    root.querySelectorAll<HTMLElement>('.ak-sub, .ak-link, .bt-orig-link').forEach((el) => {
      if (el.childElementCount !== 0 || !el.textContent || !TRAIL_ARROW_RE.test(el.textContent)) {
        return;
      }
      const cleaned = el.textContent.replace(TRAIL_ARROW_RE, '').trim();
      el.textContent = cleaned;
      if (el.matches('a, button, .bt-orig-link')) {
        el.insertAdjacentHTML('beforeend', CHEVRON_RIGHT_HTML);
      }
    });
  }

  /** Keep native <dialog>.showModal() from landing a yellow auto-focus ring on the Close button. */
  const atlasModalBehavior: Attachment<HTMLDialogElement> = (dialog) => {
    let wasOpen = dialog.open;
    const keyEl = dialog.querySelector<HTMLElement>('#atlas-modal-key');

    const syncOpenFocus = () => {
      const isOpen = dialog.open;
      if (isOpen && !wasOpen) {
        if (keyEl) {
          cleanAtlasKeyArrows(keyEl);
        }
        const active = document.activeElement;
        if (active && active.closest('.atlas-modal-close')) {
          const inner = dialog.querySelector<HTMLElement>('.atlas-modal-inner');
          inner?.focus({ preventScroll: true });
        }
      }
      wasOpen = isOpen;
    };

    const attrObs = new MutationObserver(syncOpenFocus);
    attrObs.observe(dialog, { attributes: true, attributeFilter: ['open'] });

    const keyObs = keyEl
      ? new MutationObserver(() => {
          cleanAtlasKeyArrows(keyEl);
        })
      : null;
    if (keyEl && keyObs) {
      keyObs.observe(keyEl, { childList: true, subtree: true });
    }

    return () => {
      attrObs.disconnect();
      keyObs?.disconnect();
    };
  };
</script>

<dialog id="atlas-modal" class="atlas-modal" aria-labelledby="atlas-modal-ttl" {@attach atlasModalBehavior}>
  <div class="atlas-modal-inner" tabindex="-1">
    <div
      class="atlas-modal-hdr grid grid-cols-[minmax(0,_1fr)_auto_auto] items-center gap-3 py-2 px-3.5 bg-card border-b border-border text-foreground shrink-0 touch-none overscroll-none"
    >
      <div class="atlas-modal-top">
        <div class="atlas-modal-ttl-wrap flex flex-row flex-wrap items-baseline gap-x-2.5 gap-y-0.5 min-w-0 order-[1]">
          <b id="atlas-modal-ttl">Map Zoom</b>
          <span class="atlas-modal-sub" id="atlas-modal-sub"></span>
        </div>
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class="atlas-modal-close modal-x-btn"
          onclick={() => w().closeAtlasZoom?.()}
          aria-label="Close map viewer"
          title="Close (Esc)"
        >
          <svg
            width="16"
            height="16"
            viewBox="0 0 16 16"
            fill="none"
            stroke="currentColor"
            stroke-width="2.2"
            stroke-linecap="round"
            aria-hidden="true"
          >
            <path d="M3.5 3.5l9 9M12.5 3.5l-9 9" />
          </svg>
        </Button>
      </div>
      <div
        class="atlas-zoom-tools inline-flex items-center gap-2 flex-nowrap order-[2]"
        role="toolbar"
        aria-label="Map zoom controls"
      >
        <ButtonGroup
          aria-label="Adjust map zoom"
          class="az-seg inline-flex items-center h-7 bg-[var(--surface-elevated)] border border-border rounded-[6px] p-0.5 gap-px"
        >
          <Button
            variant="ghost"
            size="auto"
            class="az-seg-btn"
            onclick={() => w().stepAtlasZoom?.(-0.25)}
            aria-label="Zoom out"
            title="Zoom Out (−)"
          >
            −
          </Button>
          <span class="az-pct" id="az-pct">100%</span>
          <Button
            variant="ghost"
            size="auto"
            class="az-seg-btn"
            onclick={() => w().stepAtlasZoom?.(0.25)}
            aria-label="Zoom in"
            title="Zoom In (+)"
          >
            +
          </Button>
        </ButtonGroup>
        <ButtonGroup
          aria-label="Map zoom presets"
          class="az-seg inline-flex items-center h-7 bg-[var(--surface-elevated)] border border-border rounded-[6px] p-0.5 gap-px"
        >
          <Button
            variant="ghost"
            size="auto"
            class="az-seg-btn"
            id="az-fit-btn"
            onclick={() => w().fitAtlasZoom?.()}
            title="Fit Entire Map (100%)"
          >
            Fit
          </Button>
          <Button
            variant="ghost"
            size="auto"
            class="az-seg-btn"
            id="az-150-btn"
            onclick={() => w().setAtlasZoomPct?.(1.5)}
            title="150% Zoom"
          >
            1.5×
          </Button>
          <Button
            variant="ghost"
            size="auto"
            class="az-seg-btn"
            id="az-200-btn"
            onclick={() => w().setAtlasZoomPct?.(2.0)}
            title="200% Close-Up"
          >
            2×
          </Button>
        </ButtonGroup>
        <Toggle
          pressed={appState.atlasLabels}
          variant="outline"
          size="auto"
          class={['az-lbl-btn', { active: appState.atlasLabels }]}
          id="az-lbl-btn"
          onPressedChange={() => w().toggleModalAtlasLabels?.()}
          title="Toggle Pin Labels"
        >
          <svg
            width="13"
            height="13"
            viewBox="0 0 16 16"
            fill="none"
            stroke="currentColor"
            stroke-width="1.8"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="M2 8.5V3a1 1 0 0 1 1-1h5.5l5.5 5.5-5.5 5.5L2 8.5Z" /><circle
              cx="5.5"
              cy="5.5"
              r="1"
              fill="currentColor"
              stroke="none"
            />
          </svg>
          <span>Labels</span>
        </Toggle>
        {#if $liveLocation.zoneId !== null}
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class={['az-live-btn', { 'is-live': $liveLocation.connected }]}
            onclick={() => w().centerAtlasOnLivePlayer?.()}
            title={$liveLocation.zoneName
              ? `Locate yourself: ${$liveLocation.zoneName}${$liveLocation.pos ? ` (${$liveLocation.pos.x >> 16}, ${$liveLocation.pos.z >> 16})` : ''}`
              : 'Locate yourself on the map'}
          >
            <span class="az-live-dot" aria-hidden="true"></span>
            <span>Locate</span>
          </Button>
        {/if}
      </div>
      <div class="atlas-modal-vars" id="atlas-modal-vars" role="group" aria-label="Map variant" hidden></div>
    </div>
    <div class="atlas-modal-split flex-auto min-h-0 flex flex-row overflow-hidden">
      <div class="atlas-modal-body" id="atlas-modal-body"></div>
      <aside class="atlas-modal-key atlas-key" id="atlas-modal-key" aria-label="Interior map legend" hidden></aside>
    </div>
    <footer class="gm-modal-foot shrink-0 border-t border-border" id="atlas-modal-foot"></footer>
  </div>
</dialog>

<style>
  :global(#atlas-modal .atlas-modal-inner) {
    background: var(--card) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-modal, 8px) !important;
    box-shadow: var(--shadow-modal) !important;
    backdrop-filter: none !important;
    -webkit-backdrop-filter: none !important;
    color: var(--foreground);
  }

  :global(#atlas-modal .atlas-modal-inner:focus) {
    outline: none !important;
    box-shadow: var(--shadow-modal) !important;
  }

  :global(#atlas-modal .atlas-modal-close.modal-x-btn) {
    width: 28px !important;
    height: 28px !important;
    border-radius: var(--radius-control, 6px) !important;
    background: var(--surface-elevated) !important;
    border: 1px solid var(--border) !important;
    color: var(--muted-foreground) !important;
    box-shadow: none !important;
  }

  :global(#atlas-modal .atlas-modal-close.modal-x-btn:hover) {
    background: var(--secondary) !important;
    border-color: var(--primary) !important;
    color: var(--foreground) !important;
  }

  :global(#atlas-modal .modal-x-btn:focus:not(:focus-visible)),
  :global(#atlas-modal .az-seg-btn:focus:not(:focus-visible)),
  :global(#atlas-modal .az-lbl-btn:focus:not(:focus-visible)),
  :global(#atlas-modal .atlas-var-btn:focus:not(:focus-visible)) {
    outline: none !important;
    box-shadow: none !important;
  }

  :global(#atlas-modal .atlas-modal-hdr) {
    background: var(--card) !important;
    border-bottom: 1px solid var(--border) !important;
    color: var(--foreground) !important;
    padding: 8px 14px !important;
    min-height: 46px !important;
  }

  :global(#atlas-modal .atlas-modal-sub:empty) {
    display: none;
  }

  :global(#atlas-modal .az-seg) {
    height: 28px !important;
    min-height: 28px !important;
    padding: 2px !important;
    gap: 1px !important;
    background: var(--surface-elevated) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-control, 6px) !important;
    box-sizing: border-box;
    flex-shrink: 0;
  }

  :global(#atlas-modal #atlas-modal-ttl) {
    font-family: var(--font-display) !important;
    font-variation-settings:
      'opsz' 48,
      'wght' 750,
      'SOFT' 0,
      'WONK' 0 !important;
    font-size: 16px !important;
    line-height: 1.2 !important;
    font-weight: 750 !important;
    letter-spacing: -0.025em !important;
    color: var(--foreground) !important;
  }

  :global(#atlas-modal .atlas-modal-sub) {
    font-family: var(--font-mono) !important;
    font-size: 10px !important;
    font-weight: 700 !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase;
    color: var(--milestone-fg) !important;
  }

  :global(#atlas-modal .az-pct) {
    font-family: var(--font-mono) !important;
    font-size: 10.5px !important;
    font-weight: 700 !important;
    font-variant-numeric: tabular-nums;
    color: var(--milestone-fg) !important;
  }

  :global(#atlas-modal .az-seg-btn),
  :global(#atlas-modal .az-lbl-btn) {
    font-family: var(--font-mono) !important;
    font-size: 10.5px !important;
    font-weight: 700 !important;
    box-shadow: none !important;
  }

  :global(#atlas-modal .az-seg-btn) {
    border-radius: 4px !important;
    height: 22px !important;
    min-height: 22px !important;
    min-width: 26px !important;
    padding: 0 8px !important;
    border: 1px solid transparent !important;
  }

  :global(#atlas-modal .az-seg-btn.active) {
    background: var(--card) !important;
    color: var(--foreground) !important;
    border-color: var(--border) !important;
    box-shadow: inset 0 -2px 0 var(--primary) !important;
  }

  :global(#atlas-modal .az-lbl-btn) {
    height: 28px !important;
    background: var(--surface-elevated) !important;
    border: 1px solid var(--border) !important;
    color: var(--foreground) !important;
    border-radius: var(--radius-control, 6px) !important;
  }

  :global(#atlas-modal .az-lbl-btn:hover) {
    background: var(--secondary) !important;
    border-color: var(--primary) !important;
  }

  :global(#atlas-modal .az-lbl-btn.active) {
    border-color: var(--primary) !important;
    color: var(--milestone-fg) !important;
    background: var(--milestone-bg) !important;
  }

  :global(#atlas-modal .az-live-btn) {
    display: inline-flex !important;
    align-items: center !important;
    gap: 5px !important;
    height: 28px !important;
    padding: 0 9px !important;
    border-radius: var(--radius-control, 6px) !important;
    border: 1px solid rgba(56, 189, 248, 0.5) !important;
    background: rgba(56, 189, 248, 0.1) !important;
    color: var(--foreground) !important;
    font-family: var(--font-mono) !important;
    font-size: 10.5px !important;
    font-weight: 700 !important;
    box-shadow: none !important;
    flex-shrink: 0 !important;
  }

  :global(#atlas-modal .az-live-btn.is-live) {
    border-color: rgba(16, 185, 129, 0.58) !important;
    background: rgba(16, 185, 129, 0.12) !important;
  }

  :global(#atlas-modal .az-live-btn:hover) {
    border-color: #34d399 !important;
    background: rgba(16, 185, 129, 0.2) !important;
  }

  :global(#atlas-modal .az-live-dot) {
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: #38bdf8;
    flex-shrink: 0;
  }

  :global(#atlas-modal .az-live-btn.is-live .az-live-dot) {
    background: #10b981;
    box-shadow: 0 0 0 2px rgba(16, 185, 129, 0.35);
  }

  /* Flush 30px Obsidian Swiss Hairline Floor / Variant Tabs */
  :global(#atlas-modal .atlas-modal-vars) {
    margin: 8px -14px -8px !important;
    padding: 0 12px 0 0 !important;
    gap: 0 !important;
    min-height: 30px !important;
    height: 30px !important;
    align-items: stretch !important;
    background: var(--background) !important;
    border-top: 1px solid var(--border) !important;
  }

  :global(#atlas-modal .atlas-modal-vars .atlas-var-lbl) {
    padding: 0 12px 0 14px !important;
    border-right: 1px solid var(--border) !important;
    display: inline-flex !important;
    align-items: center !important;
    font-family: var(--font-mono) !important;
    font-size: 9.5px !important;
    font-weight: 700 !important;
    letter-spacing: 0.1em !important;
    text-transform: uppercase;
    color: var(--muted-foreground) !important;
  }

  :global(#atlas-modal .atlas-modal-vars .atlas-var-btn) {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 5px !important;
    height: 30px !important;
    padding: 0 12px !important;
    font-family: var(--font-mono) !important;
    font-size: 10.5px !important;
    font-weight: 700 !important;
    border: 0 !important;
    border-right: 1px solid var(--border) !important;
    border-bottom: 2px solid transparent !important;
    border-radius: 0 !important;
    background: transparent !important;
    color: var(--muted-foreground) !important;
    box-shadow: none !important;
    transition:
      color 0.14s ease,
      background-color 0.14s ease,
      border-color 0.14s ease;
  }

  :global(#atlas-modal .atlas-modal-vars .atlas-var-btn:hover) {
    background: var(--surface-elevated) !important;
    color: var(--foreground) !important;
  }

  :global(#atlas-modal .atlas-modal-vars .atlas-var-btn.active) {
    border-bottom-color: var(--primary) !important;
    color: var(--foreground) !important;
    background: var(--surface-elevated) !important;
    box-shadow: none !important;
  }

  :global(#atlas-modal .atlas-modal-vars .aiv-cnt) {
    background: transparent !important;
    color: var(--muted-foreground) !important;
    border-radius: 0 !important;
    padding: 0 2px !important;
    font-family: var(--font-mono) !important;
    font-variant-numeric: tabular-nums;
  }

  :global(#atlas-modal .atlas-modal-vars .atlas-var-btn.active .aiv-cnt) {
    background: transparent !important;
    color: var(--milestone-fg) !important;
  }

  /* Crisp #050507 obsidian pixel-atlas stage matching V2 Route Folios */
  :global(#atlas-modal .atlas-modal-body) {
    background: #050507 !important;
  }

  :global(#atlas-modal .atlas-modal-body .atlas-viewport) {
    border: 1px solid rgba(255, 255, 255, 0.16) !important;
    border-radius: 6px !important;
    background: #050507;
    box-shadow: 0 14px 44px rgba(0, 0, 0, 0.72) !important;
  }

  :global(#atlas-modal .atlas-modal-body .atlas-img) {
    image-rendering: pixelated;
  }

  /* Sleek obsidian ringed map pins matching Route Folio .v2-pin */
  :global(#atlas-modal .atlas-modal-body .atlas-pin) {
    background: #09090b !important;
    border: 2px solid var(--primary) !important;
    color: #fbbf24 !important;
    font-family: var(--font-mono) !important;
    font-weight: 700 !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.72) !important;
  }

  :global(#atlas-modal .atlas-modal-body .atlas-pin.ap-item),
  :global(#atlas-modal .atlas-modal-body .atlas-pin.ap-tm) {
    border-color: #38bdf8 !important;
    color: #bae6fd !important;
  }

  :global(#atlas-modal .atlas-modal-body .atlas-pin.ap-tr),
  :global(#atlas-modal .atlas-modal-body .atlas-pin.ap-boss) {
    border-color: #fb7185 !important;
    color: #fecaca !important;
  }

  :global(#atlas-modal .atlas-modal-body .atlas-pin.ap-grotto) {
    border-color: #34d399 !important;
    color: #a7f3d0 !important;
  }

  :global(#atlas-modal .atlas-modal-key) {
    background: var(--card) !important;
    border: 0 !important;
    border-left: 1px solid var(--border) !important;
    border-radius: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
  }

  :global(#atlas-modal .gm-modal-foot) {
    background: var(--card) !important;
    border-top: 1px solid var(--border) !important;
    color: var(--muted-foreground) !important;
  }

  @media (max-width: 860px) {
    :global(#atlas-modal .atlas-modal-hdr) {
      display: flex !important;
      flex-direction: column !important;
      align-items: stretch !important;
      gap: 0 !important;
      padding: 0 !important;
      min-height: 0 !important;
    }

    :global(#atlas-modal .atlas-modal-top) {
      display: flex !important;
      align-items: center !important;
      justify-content: space-between !important;
      gap: 10px !important;
      padding: 10px 12px !important;
      min-width: 0 !important;
    }

    :global(#atlas-modal .atlas-modal-ttl-wrap) {
      display: flex !important;
      flex-direction: column !important;
      flex-wrap: nowrap !important;
      align-items: flex-start !important;
      gap: 2px !important;
      flex: 1 1 auto !important;
      min-width: 0 !important;
      order: 0 !important;
    }

    :global(#atlas-modal #atlas-modal-ttl) {
      font-size: 15px !important;
      line-height: 1.2 !important;
      max-width: 100% !important;
      overflow: hidden !important;
      text-overflow: ellipsis !important;
      white-space: nowrap !important;
    }

    :global(#atlas-modal .atlas-modal-sub) {
      font-size: 9.5px !important;
      line-height: 1.25 !important;
      max-width: 100% !important;
      overflow: hidden !important;
      text-overflow: ellipsis !important;
      white-space: nowrap !important;
    }

    :global(#atlas-modal .atlas-modal-close.modal-x-btn) {
      order: 0 !important;
      width: 30px !important;
      height: 30px !important;
      flex: 0 0 auto !important;
    }

    :global(#atlas-modal .atlas-zoom-tools) {
      order: 0 !important;
      width: 100% !important;
      box-sizing: border-box !important;
      display: flex !important;
      align-items: center !important;
      justify-content: space-between !important;
      flex-wrap: nowrap !important;
      gap: 6px !important;
      padding: 6px 12px !important;
      margin: 0 !important;
      border-top: 1px solid var(--border) !important;
      background: var(--background) !important;
      overflow-x: auto !important;
      scrollbar-width: none !important;
      -webkit-overflow-scrolling: touch;
    }

    :global(#atlas-modal .atlas-zoom-tools::-webkit-scrollbar) {
      display: none;
    }

    :global(#atlas-modal .az-seg) {
      height: 30px !important;
      min-height: 30px !important;
      padding: 2px !important;
      gap: 1px !important;
    }

    :global(#atlas-modal .az-seg-btn) {
      height: 24px !important;
      min-height: 24px !important;
      min-width: 26px !important;
      padding: 0 7px !important;
      font-size: 11px !important;
    }

    :global(#atlas-modal .az-pct) {
      min-width: 34px !important;
      font-size: 10.5px !important;
      padding: 0 2px !important;
    }

    :global(#atlas-modal .az-lbl-btn) {
      height: 30px !important;
      min-height: 30px !important;
      padding: 0 9px !important;
      font-size: 11px !important;
      gap: 4px !important;
      flex-shrink: 0 !important;
    }

    :global(#atlas-modal .atlas-modal-vars) {
      order: 0 !important;
      margin: 0 !important;
      padding: 0 !important;
      gap: 0 !important;
      flex-wrap: nowrap !important;
      overflow-x: auto !important;
      overflow-y: hidden !important;
      scrollbar-width: none !important;
      border-top: 1px solid var(--border) !important;
      background: var(--background) !important;
    }

    :global(#atlas-modal .atlas-modal-vars .atlas-var-lbl) {
      padding: 0 10px !important;
    }

    :global(#atlas-modal .atlas-modal-vars .atlas-var-btn) {
      padding: 0 10px !important;
      font-size: 10.5px !important;
    }
  }

  @media (max-width: 375px) {
    :global(#atlas-modal .atlas-modal-top) {
      padding: 9px 10px !important;
    }

    :global(#atlas-modal .atlas-zoom-tools) {
      padding: 6px 10px !important;
      gap: 4px !important;
    }

    :global(#atlas-modal .az-seg-btn) {
      min-width: 22px !important;
      padding: 0 5px !important;
      font-size: 10.5px !important;
    }

    :global(#atlas-modal .az-pct) {
      min-width: 30px !important;
      font-size: 10px !important;
    }

    :global(#atlas-modal .az-lbl-btn) {
      padding: 0 7px !important;
      font-size: 10.5px !important;
    }
  }

  @media (max-width: 720px) {
    :global(#atlas-modal .atlas-modal-inner) {
      border-radius: var(--radius-modal, 8px) !important;
    }
  }
</style>
