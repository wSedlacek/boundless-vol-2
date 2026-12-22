import { esc } from '../assets';

type AtlasOption =
  | { kind: 'floor'; zone: number; count: number }
  | { kind: 'variant'; zone: number; key: string }
  | { kind: 'layer'; key: string };

export function atlasOptionHtml(label: string, active: boolean, option: AtlasOption) {
  let attrs: string;
  if (option.kind === 'floor') {
    attrs = `onclick="openInteriorMap(${option.zone})"`;
  } else if (option.kind === 'variant') {
    attrs = `data-vk="${esc(option.key)}" onclick="setAtlasVariant(${option.zone},this.dataset.vk,this)"`;
  } else {
    attrs = `data-layer="${esc(option.key)}"`;
  }
  const badge = option.kind === 'floor' && option.count ? `<span class="aiv-cnt">${option.count}</span>` : '';
  return `<button type="button" class="atlas-var-btn${active ? ' active' : ''}" aria-pressed="${active}" ${attrs}>${esc(label)}${badge}</button>`;
}

export function syncAtlasOptions(root: Element, key: string) {
  for (const button of root.querySelectorAll<HTMLButtonElement>(
    '.atlas-var-btn[data-vk], .atlas-var-btn[data-layer]',
  )) {
    const active = (button.dataset['vk'] ?? button.dataset['layer']) === key;
    button.classList.toggle('active', active);
    button.setAttribute('aria-pressed', String(active));
    if (active && root.scrollWidth > root.clientWidth) {
      const delta = button.getBoundingClientRect().left - root.getBoundingClientRect().left;
      if (delta < 0 || delta + button.offsetWidth > root.clientWidth) {
        root.scrollLeft += delta + (button.offsetWidth - root.clientWidth) / 2;
      }
    }
  }
}

const transitions = new WeakMap<HTMLElement, Animation>();
const decodedImages = new Set<string>();

export function prefetchAtlasImage(url: string) {
  if (!url || decodedImages.has(url)) {
    return;
  }
  decodedImages.add(url);
  const image = new Image();
  image.src = url;
  void image.decode().catch(() => {});
}

export async function decodeAtlasImage(url: string) {
  if (!url) {
    return;
  }
  decodedImages.add(url);
  const image = new Image();
  image.src = url;
  await image.decode().catch(() => {});
}

export function prepareAtlasChange(card: HTMLElement | null) {
  const panel = card?.querySelector<HTMLElement>('.rs-body');
  if (!panel || !panel.clientHeight || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    return;
  }
  const start = panel.getBoundingClientRect().height;
  transitions.get(panel)?.cancel();
  return () => {
    if (!panel.isConnected) {
      return;
    }
    const end = panel.getBoundingClientRect().height;
    if (Math.abs(end - start) < 2) {
      return;
    }
    const animation = panel.animate(
      [
        { height: start + 'px', overflow: 'clip' },
        { height: end + 'px', overflow: 'clip' },
      ],
      { duration: 220, easing: 'cubic-bezier(.22,.7,.2,1)' },
    );
    transitions.set(panel, animation);
  };
}
