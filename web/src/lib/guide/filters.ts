export function normalizeSearchQuery(raw: string | null | undefined): string {
  return (raw ?? '').trim().toLowerCase();
}

export function matchesQuery(haystack: string | null | undefined, query: string): boolean {
  const q = normalizeSearchQuery(query);
  if (!q) {
    return true;
  }
  return (haystack ?? '').toLowerCase().includes(q);
}

export function matchesCategoryAndQuery(
  category: string | undefined,
  activeCategory: string,
  haystack: string | null | undefined,
  query: string,
): boolean {
  if (activeCategory !== 'all' && category !== activeCategory) {
    return false;
  }
  return matchesQuery(haystack, query);
}

export type FilterKey = string | Element;

export interface DebouncedFilterScheduler {
  readonly schedule: (key: FilterKey, fn: () => void, immediate?: boolean) => void;
  readonly cancel: (key: FilterKey) => void;
  readonly cancelAll: () => void;
  readonly pendingCount: () => number;
}

export function createDebouncedFilter(delayMs = 120): DebouncedFilterScheduler {
  const timers = new Map<FilterKey, ReturnType<typeof setTimeout>>();

  const cancel = (key: FilterKey): void => {
    const prev = timers.get(key);
    if (prev !== undefined) {
      clearTimeout(prev);
      timers.delete(key);
    }
  };

  const cancelAll = (): void => {
    for (const timer of timers.values()) {
      clearTimeout(timer);
    }
    timers.clear();
  };

  const schedule = (key: FilterKey, fn: () => void, immediate = false): void => {
    cancel(key);
    if (immediate) {
      fn();
      return;
    }
    const handle = setTimeout(() => {
      timers.delete(key);
      fn();
    }, delayMs);
    timers.set(key, handle);
  };

  return {
    schedule,
    cancel,
    cancelAll,
    pendingCount: () => timers.size,
  };
}

export function revealTrainer(target: Element | null) {
  const grid = target?.closest('[data-filtered-trainer]')?.parentElement;
  grid?.dispatchEvent(new Event('reveal-trainer'));
}
