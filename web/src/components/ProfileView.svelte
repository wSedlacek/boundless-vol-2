<script lang="ts">
  import '../styles/09-profile.css';
  import { onDestroy, onMount, tick } from 'svelte';
  import { META, replaceUiEmojisInNode } from '../lib/assets';
  import {
    ensureCoreLoaded,
    ensureDexLoaded,
    ensurePfDataLoaded,
    ensureTrMonsLoaded,
    fetchChunk,
  } from '../lib/data';
  import { initProfileEngine } from '../generated/profile-engine.js';
  import { appState } from '../lib/state.svelte';
  import ProfileSkeleton from './ProfileSkeleton.svelte';

  let { onReady }: { onReady?: () => void } = $props();
  let html = $state('');
  let ready = $state(false);
  let _emojiObs: MutationObserver | null = null;
  let _emojiRaf = 0;

  function _sweepProfileEmojis() {
    if (_emojiRaf) return;
    _emojiRaf = requestAnimationFrame(() => {
      _emojiRaf = 0;
      const vp = document.getElementById('view-profile');
      const lb = document.getElementById('ls-live-bar');
      if (vp) replaceUiEmojisInNode(vp);
      if (lb) replaceUiEmojisInNode(lb);
    });
  }

  onDestroy(() => {
    if (_emojiObs) { _emojiObs.disconnect(); _emojiObs = null; }
    if (_emojiRaf) { cancelAnimationFrame(_emojiRaf); _emojiRaf = 0; }
  });

  function _enhanceCompanionTools() {
    const pane = document.querySelector('#view-profile .pf-pane[data-pfpane="tools"]');
    if (!pane || pane.querySelector('.pf-tools-nav')) return;
    const blocks = Array.from(pane.children).filter(
      (el): el is HTMLElement => el instanceof HTMLElement && !el.classList.contains('pf-tools-nav')
    );
    if (blocks.length < 3) return;
    const defs = [
      { key: 'dex', label: 'Dex Zones & Journal', icon: 'map', cls: 'ui-ic-sky' },
      { key: 'cmp', label: 'Pokémon Comparator', icon: 'shield', cls: 'ui-ic-gold' },
      { key: 'vault', label: 'Save Vault & Memory Link', icon: 'save', cls: 'ui-ic-emerald' },
    ];
    const nav = document.createElement('div');
    nav.className = 'pf-tools-nav';
    nav.setAttribute('role', 'tablist');
    nav.setAttribute('aria-label', 'Companion Tools');
    const activate = (key: string) => {
      blocks.forEach((b, idx) => {
        const k = defs[idx]?.key || 'vault';
        b.classList.add('pf-tools-group');
        b.hidden = k !== key;
      });
      nav.querySelectorAll<HTMLButtonElement>('.pf-tools-tab').forEach((btn) => {
        const on = btn.dataset.tkey === key;
        btn.classList.toggle('active', on);
        btn.setAttribute('aria-selected', on ? 'true' : 'false');
      });
    };
    defs.forEach((d, idx) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'pf-tools-tab' + (idx === 0 ? ' active' : '');
      btn.dataset.tkey = d.key;
      btn.setAttribute('role', 'tab');
      btn.setAttribute('aria-selected', idx === 0 ? 'true' : 'false');
      btn.innerHTML = `<svg class="ui-ic ${d.cls}" aria-hidden="true"><use href="#ic-${d.icon}"/></svg> ${d.label}`;
      btn.addEventListener('click', () => activate(d.key));
      nav.appendChild(btn);
    });
    pane.insertBefore(nav, blocks[0]);
    activate('dex');
  }

  onMount(async () => {
    try {
      const [profileHtml] = await Promise.all([
        fetchChunk(META.chunks.viewProfile),
        ensureCoreLoaded(),
        ensureDexLoaded(),
        ensureTrMonsLoaded(),
        ensurePfDataLoaded(),
      ]);
      html = profileHtml;
      await tick();
      const w = window as any;
      const deps = typeof w.__bb2GetProfileDeps === 'function' ? w.__bb2GetProfileDeps() : null;
      if (deps) {
        initProfileEngine(deps);
      }
      _enhanceCompanionTools();
      _sweepProfileEmojis();
      const vp = document.getElementById('view-profile');
      const lb = document.getElementById('ls-live-bar');
      if (typeof MutationObserver !== 'undefined') {
        _emojiObs = new MutationObserver(() => _sweepProfileEmojis());
        if (vp) _emojiObs.observe(vp, { childList: true, subtree: true, characterData: true });
        if (lb) _emojiObs.observe(lb, { childList: true, subtree: true, characterData: true });
      }
      ready = true;
      appState.profileLoaded = true;
      onReady?.();
    } catch (err) {
      console.error('Failed to load Trainer Profile suite:', err);
    }
  });
</script>

{#if html}
  {@html html}
{:else}
  <ProfileSkeleton />
{/if}
