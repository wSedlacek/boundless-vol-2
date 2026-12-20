import { prefersReducedMotion } from 'svelte/motion';
import type { Attachment } from 'svelte/attachments';

const SPRING_STIFFNESS = 220;
const SPRING_DAMPING = 28;
const SPRING_MASS = 0.7;
const SPRING_EPSILON = 0.05;
const SPRING_MAX_DT = 0.05;
const SPRING_STEP = 1 / 120;

/**
 * Compositor-only cover compass motion (CSS @keyframes in tailwind/motion.ts).
 * JS only toggles pause state when scrolled offscreen or when the tab is hidden.
 */
export const animateCompass: Attachment<HTMLElement> = (cover) => {
  const orbit = cover.querySelector<SVGGElement>('[data-orbit]');
  const bearing = cover.querySelector<SVGGElement>('[data-bearing]');
  if (!orbit || !bearing || prefersReducedMotion.current || typeof IntersectionObserver === 'undefined') {
    return;
  }

  let visible = false;
  cover.classList.add('is-compass-active', 'is-compass-paused');

  const sync = (): void => {
    cover.classList.toggle('is-compass-paused', !visible || document.hidden);
  };

  const observer = new IntersectionObserver(([entry]) => {
    visible = Boolean(entry?.isIntersecting);
    sync();
  });
  observer.observe(cover);
  document.addEventListener('visibilitychange', sync);

  return () => {
    observer.disconnect();
    document.removeEventListener('visibilitychange', sync);
    cover.classList.remove('is-compass-active', 'is-compass-paused');
  };
};

export const scrollBehavior = (): ScrollBehavior => {
  if (prefersReducedMotion.current) {
    return 'instant';
  }

  return 'smooth';
};

export interface AnchorScrollPolicyInput {
  readonly requestedBehavior?: ScrollBehavior | undefined;
  readonly reducedMotion?: boolean;
  readonly isSafari: boolean;
  readonly currentChapterIndex: number | null;
  readonly targetChapterIndex: number | null;
}

export const resolveAnchorScrollBehavior = ({
  requestedBehavior,
  reducedMotion = prefersReducedMotion.current,
  isSafari,
  currentChapterIndex,
  targetChapterIndex,
}: AnchorScrollPolicyInput): ScrollBehavior => {
  if (reducedMotion || requestedBehavior === 'instant') {
    return 'instant';
  }
  if (isSafari) {
    return requestedBehavior || 'smooth';
  }
  if (
    currentChapterIndex !== null &&
    targetChapterIndex !== null &&
    Math.abs(targetChapterIndex - currentChapterIndex) > 1
  ) {
    return 'instant';
  }
  return requestedBehavior || 'smooth';
};

export const tweenProgress = (from: number, target: number, paint: (percent: number) => void): (() => void) => {
  if (prefersReducedMotion.current || from === target || typeof requestAnimationFrame === 'undefined') {
    paint(target);

    return () => {};
  }

  let position = from;
  let velocity = 0;
  let lastTime = 0;
  let rafId = 0;
  let stopped = false;

  const tick = (now: number): void => {
    if (stopped) {
      return;
    }

    let dt = lastTime ? Math.min((now - lastTime) / 1000, SPRING_MAX_DT) : 1 / 60;
    lastTime = now;

    while (dt > 0) {
      const h = Math.min(dt, SPRING_STEP);
      const acceleration = (-SPRING_STIFFNESS * (position - target) - SPRING_DAMPING * velocity) / SPRING_MASS;
      velocity += acceleration * h;
      position += velocity * h;
      dt -= h;
    }

    if (Math.abs(target - position) < SPRING_EPSILON && Math.abs(velocity) < SPRING_EPSILON) {
      position = target;
      stopped = true;
      paint(target);
      return;
    }

    paint(position);
    rafId = requestAnimationFrame(tick);
  };

  rafId = requestAnimationFrame(tick);

  return () => {
    stopped = true;
    cancelAnimationFrame(rafId);
  };
};
