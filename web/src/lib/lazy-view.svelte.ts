import type { Component } from 'svelte';
import { isStaleReloadPending } from './lazy-recovery';
import { resilientLazyModule } from './tasks';

interface LazyViewOptions {
  readonly isActive: () => boolean;
  readonly onError?: (stale: boolean) => void;
}

/** A view whose code arrives on first use, with its load error kept for the retry panel. */
export class LazyView<C extends Component<any>> {
  component = $state.raw<C | null>(null);
  error = $state.raw<{ readonly stale: boolean } | null>(null);
  readonly #module;
  readonly #options: LazyViewOptions;

  constructor(read: () => Promise<{ default: C }>, options: LazyViewOptions) {
    this.#options = options;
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
