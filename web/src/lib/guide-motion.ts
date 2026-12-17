import { animate } from 'svelte-motion';
import { prefersReducedMotion } from 'svelte/motion';
import type { Attachment } from 'svelte/attachments';

/** A single motion clock keeps the two bearings in phase across pauses. */
export const animateCompass: Attachment<HTMLElement> = (cover) => {
  const orbit = cover.querySelector<SVGGElement>('[data-orbit]');
  const bearing = cover.querySelector<SVGGElement>('[data-bearing]');
  if (!orbit || !bearing || prefersReducedMotion.current || typeof IntersectionObserver === 'undefined') {
    return;
  }

  let visible = false;
  let phase = 0;
  let clock: { stop: () => void } | undefined;
  const sync = (): void => {
    if (!visible || document.hidden) {
      clock?.stop();
      clock = undefined;
      return;
    }
    if (clock) return;
    clock = animate(phase, phase + 360, {
      type: 'tween',
      duration: 28,
      ease: 'linear',
      repeat: Infinity,
      onUpdate: (angle) => {
        phase = angle % 360;
        // The SVG viewBox is centered on (0, 0). Rotate around that point.
        orbit.setAttribute('transform', `rotate(${phase})`);
        bearing.setAttribute('transform', `rotate(${18 * Math.sin((phase * Math.PI) / 90)})`);
      },
    });
  };
  const observer = new IntersectionObserver(([entry]) => {
    visible = Boolean(entry?.isIntersecting);
    sync();
  });
  observer.observe(cover);
  document.addEventListener('visibilitychange', sync);
  return () => {
    clock?.stop();
    observer.disconnect();
    document.removeEventListener('visibilitychange', sync);
  };
};

export const scrollBehavior = (): ScrollBehavior => {
  if (prefersReducedMotion.current) {
    return 'instant';
  }

  return 'smooth';
};

export const tweenProgress = (from: number, target: number, paint: (percent: number) => void): (() => void) => {
  if (prefersReducedMotion.current || from === target) {
    paint(target);

    return () => {};
  }

  const animation = animate(from, target, {
    type: 'spring',
    stiffness: 220,
    damping: 28,
    mass: 0.7,
    onUpdate: paint,
  });

  return () => animation.stop();
};
