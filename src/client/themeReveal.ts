import { flushSync } from 'react-dom';

export type ThemeMode = 'light' | 'dark';
export type RevealOrigin = { x: number; y: number };

const SHAPE_POINTS = 72;
let activeTransition: ViewTransition | undefined;
let requestNumber = 0;

// An expanding, irregular edge inspired by Codemure's Ink Bleed demo.
function inkOutline(origin: RevealOrigin, radius: number, phase: number): string {
  const points = Array.from({ length: SHAPE_POINTS }, (_, index) => {
    const angle = (index / SHAPE_POINTS) * 2 * Math.PI;
    const edge = 1
      + 0.09 * Math.sin(5 * angle + phase)
      + 0.05 * Math.cos(9 * angle - phase)
      + 0.03 * Math.sin(13 * angle + 2 * phase);
    const x = origin.x + Math.cos(angle) * radius * edge;
    const y = origin.y + Math.sin(angle) * radius * edge;
    return `${x.toFixed(2)}px ${y.toFixed(2)}px`;
  });
  return `polygon(${points.join(', ')})`;
}

export function revealTheme(origin: RevealOrigin, applyTheme: () => void): void {
  const root = document.documentElement;
  const request = ++requestNumber;
  activeTransition?.skipTransition();
  activeTransition = undefined;

  const clearReveal = () => {
    root.removeAttribute('data-theme-reveal');
    root.style.removeProperty('--ad-ink-start');
    root.style.removeProperty('--ad-ink-middle');
    root.style.removeProperty('--ad-ink-end');
  };

  if (
    typeof document.startViewTransition !== 'function' ||
    window.matchMedia('(prefers-reduced-motion: reduce)').matches ||
    !CSS.supports('clip-path', 'polygon(0 0, 100% 0, 0 100%)')
  ) {
    clearReveal();
    applyTheme();
    return;
  }

  const farthestX = Math.max(origin.x, root.clientWidth - origin.x);
  const farthestY = Math.max(origin.y, root.clientHeight - origin.y);
  // The smallest lobe and the polygon edges must also reach the farthest corner.
  const coverRadius = Math.hypot(farthestX, farthestY) / 0.8;
  root.style.setProperty('--ad-ink-start', inkOutline(origin, 0, 0));
  root.style.setProperty('--ad-ink-middle', inkOutline(origin, coverRadius * 0.6, 1.4));
  root.style.setProperty('--ad-ink-end', inkOutline(origin, coverRadius, 2.5));
  root.setAttribute('data-theme-reveal', '');

  try {
    const transition = document.startViewTransition(() => {
      if (request === requestNumber) flushSync(applyTheme);
    });
    activeTransition = transition;
    // Browsers can skip a snapshot, including when a newer switch supersedes it.
    void transition.ready.catch(() => {});
    void transition.finished.catch(() => {}).finally(() => {
      if (activeTransition !== transition) return;
      activeTransition = undefined;
      clearReveal();
    });
  } catch {
    clearReveal();
    applyTheme();
  }
}
