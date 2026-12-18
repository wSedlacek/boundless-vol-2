import { prefersReducedMotion } from 'svelte/motion';

// Resolve only the innermost action, including controls inside cards and lazy HTML.
const actions = [
  'button, a[href], summary, select, label[for], [onclick], [data-pressable]',
  'input:is([type=button],[type=submit],[type=reset],[type=checkbox],[type=radio],[type=file],[type=image])',
  '[role=button], [role=link], [role=tab], [role=radio], [role=switch], [role=checkbox], [role=option]',
  '[role=menuitem], [role=menuitemradio], [role=menuitemcheckbox], .cursor-pointer, .clk-inline, .is-click',
].join(',');

const isJourneyRail = (el: Element): boolean =>
  el.classList.contains('journey-bar') ||
  el.classList.contains('journey-sc') ||
  el.classList.contains('journey-dock') ||
  el.classList.contains('journey-inner') ||
  el.classList.contains('journey-track') ||
  el.id === 'journey-bar' ||
  el.id === 'journey-sc' ||
  el.id === 'journey-dock';

const skipPress = (el: Element | null | undefined): boolean =>
  !el ||
  // Filter on a root <svg> recolors every child (world map flash on click).
  el instanceof SVGSVGElement ||
  // Gold brand mark  -  inset currentColor wash muddies the logo.
  Boolean(el.closest('.topbar-brand')) ||
  // Journey rail itself (not chapter .j-step chips inside it).
  isJourneyRail(el) ||
  Boolean(el.closest('[data-no-press]'));

const actionFor = (target: unknown): Element | null | false => {
  if (!(target instanceof Element) || target.closest(':disabled, [aria-disabled=true], [inert], [data-no-press]')) {
    return false;
  }

  // Prefer the chapter step chip; never promote the journey rail behind it.
  const step = target.closest('.j-step');

  if (step) {
    return skipPress(step) ? false : step;
  }

  const action = target.closest(actions);

  if (action) {
    return skipPress(action) ? false : action;
  }

  if (getComputedStyle(target).cursor !== 'pointer') {
    return null;
  }

  // Exported guide rows can use delegated handlers with only a pointer cursor.
  let row: Element = target;

  while (row.parentElement && getComputedStyle(row.parentElement).cursor === 'pointer') {
    row = row.parentElement;
  }

  return skipPress(row) ? false : row;
};

// Add an inset wash to the live shadow stack. Keep text, focus rings and positioning intact.
const frames = [
  { boxShadow: 'inset 0 0 0 100vmax transparent' },
  { boxShadow: 'inset 0 0 0 100vmax color-mix(in srgb, currentColor 10%, transparent)' },
];

const controller = new AbortController();
const options = { capture: true, passive: true, signal: controller.signal };
const feedback = new WeakMap<Pick<Element, 'animate'>, Animation>();
let held: { source: number | string; animation: Animation } | false = false;

const end = (source: number | string = ''): void => {
  if (!held || (source && held.source !== source)) {
    return;
  }

  const { animation } = held;
  held = false;

  if (prefersReducedMotion.current) {
    animation.cancel();

    return;
  }

  // A tap may finish before the first paint. Reverse from a visible frame.
  animation.currentTime = Math.max(20, Number(animation.currentTime));
  animation.updatePlaybackRate(-0.5);
  animation.play();
};

const animatePress = (action: Pick<Element, 'animate'>): Animation => {
  const previous = feedback.get(action);

  if (previous) {
    previous.updatePlaybackRate(1);
    previous.play();

    return previous;
  }

  // Small SVG controls have no CSS box to shade; never filter a root <svg>
  // (that recolors the whole document  -  e.g. the world map).
  let effect: Array<Keyframe> = frames;

  if (action instanceof SVGElement && !(action instanceof SVGSVGElement)) {
    effect = [{ filter: 'brightness(1)' }, { filter: 'brightness(1.18)' }];
  }

  const animation = action.animate(effect, { duration: 75, easing: 'ease-out', fill: 'forwards', composite: 'add' });
  feedback.set(action, animation);

  return animation;
};

const start = (target: unknown, source: number | string): void => {
  end();
  const action = actionFor(target);

  if (!action) {
    return;
  }

  const animation = animatePress(action);

  if (prefersReducedMotion.current) {
    animation.finish();
  }

  held = { source, animation };
};

interface PressEvent {
  readonly target: unknown;
  readonly button: number;
  readonly isPrimary: boolean;
  readonly pointerId: number;
}

interface KeyEvent {
  readonly target: unknown;
  readonly key: string;
  readonly repeat: boolean;
  readonly isComposing: boolean;
}

const pointerEnd = (event: Pick<PressEvent, 'pointerId'>): void => {
  end(event.pointerId);
};

export const installPressFeedback = (): void => {
  globalThis.addEventListener(
    'pointerdown',
    (event: PressEvent) => {
      if (event.isPrimary && event.button === 0) {
        start(event.target, event.pointerId);
      }
    },
    options,
  );
  globalThis.addEventListener('pointerup', pointerEnd, options);
  globalThis.addEventListener('pointercancel', pointerEnd, options);
  globalThis.addEventListener(
    'keydown',
    (event: KeyEvent) => {
      if (!event.repeat && !event.isComposing && (event.key === 'Enter' || event.key === ' ')) {
        start(event.target, event.key);
      }
    },
    options,
  );
  globalThis.addEventListener(
    'keyup',
    (event: Pick<KeyEvent, 'key'>) => {
      end(event.key);
    },
    options,
  );
  globalThis.addEventListener(
    'blur',
    () => {
      end();
    },
    { signal: controller.signal },
  );
};

export const disposePressFeedback = (): void => {
  controller.abort();

  if (held) {
    held.animation.cancel();
  }
};
