import { createContext } from 'svelte';
import type { ToggleSize, ToggleVariant } from '$lib/components/ui/toggle/variants.js';

export interface ToggleGroupContext {
  readonly variant: ToggleVariant;
  readonly size: ToggleSize;
}

export const [getToggleGroupContext, setToggleGroupContext] = createContext<ToggleGroupContext>();
