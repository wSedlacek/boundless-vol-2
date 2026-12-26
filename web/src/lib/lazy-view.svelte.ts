import type { Component } from 'svelte';
import { isStaleReloadPending } from './lazy-recovery';
import { resilientLazyModule } from './tasks';

interface LazyViewOptions<C> {
  /** Set when the code arrived before the app mounted. */
  readonly ready?: C | undefined;
  readonly isActive: () => boolean;
  readonly onError?: (stale: boolean) => void;
}

/** A view whose code arrives on first use, with its load error kept for the retry panel. */
export class LazyView<C extends Component<any>> {
  component = $state.raw<C | null>(null);
  error = $state.raw<{ readonly stale: boolean } | null>(null);
  readonly #module;
  readonly #options: LazyViewOptions<C>;

  constructor(read: () => Promise<{ default: C }>, options: LazyViewOptions<C>) {
    this.#options = options;
    this.component = options.ready ?? null;
    this.#module = resilientLazyModule(
      read,
      (module) => {
        this.error = null;
        this.component = module.default;
      },
      {
        isActive: options.isActive,
        onStart: () => {
          this.error = null;
        },
        onError: (stale) => this.fail(stale),
      },
    );
  }

  load = () => this.#module.load();
  preload = () => this.#module.preload();

  fail(stale: boolean) {
    if (this.#options.isActive() && !isStaleReloadPending()) {
      this.error = { stale };
    }
    this.#options.onError?.(stale);
  }
}
