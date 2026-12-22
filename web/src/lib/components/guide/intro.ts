import type { Difficulty } from '$lib/types';

const text = (node: Element, selector: string) => node.querySelector(selector)?.textContent?.trim() ?? '';

// Keep the ROM snapshot as the source of the difficulty rules and the SSR fallback.
export function readIntro(html: string) {
  if (typeof document === 'undefined') {
    return { html };
  }
  const template = document.createElement('template');
  template.innerHTML = html;
  const section = template.content.querySelector('#difficulty-select');
  if (!section) {
    return { html };
  }

  const icons = { easy: 'icon-[lucide--leaf]', normal: 'icon-[lucide--swords]', challenge: 'icon-[lucide--flame]' };
  const modes: Difficulty[] = ['easy', 'normal', 'challenge'];
  const bestFor = text(section, '.dc-who b');
  const options = modes.flatMap((value) => {
    const card = section.querySelector(`.diff-card[data-diff-card="${value}"]`);
    if (!card) {
      return [];
    }
    return [
      {
        value,
        icon: icons[value],
        title: text(card, '.dc-title'),
        tag: text(card, '.dc-tag'),
        pitch: text(card, '.dc-pitch'),
        specs: [...card.querySelectorAll('.dc-spec-row')].map(
          (row) => [text(row, '.dc-spec-k'), text(row, '.dc-spec-v')] as const,
        ),
        who: text(card, '.dc-who').slice(bestFor.length).trim(),
        idle: card.querySelector<HTMLElement>('.dc-cta')?.dataset['ctaIdle'] ?? text(card, '.dc-cta-lbl'),
      },
    ];
  });
  if (options.length !== modes.length) {
    return { html };
  }
  section.remove();
  const contents = template.content.querySelector('#toc');
  const references = contents?.querySelector('.toc-ref-shelf')?.outerHTML ?? '';
  const basics = contents?.querySelector('.toc-mini-list')?.outerHTML ?? '';
  contents?.remove();
  return {
    html: template.innerHTML,
    references,
    basics,
    difficulty: {
      options,
      bestFor,
      heading: text(section, 'h2'),
      eyebrow: text(section, '.sec-eyebrow'),
      sub: text(section, '.diff-sec-sub'),
      sync: text(section, '.diff-sync-note'),
    },
  };
}
