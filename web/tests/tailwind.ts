// Inspect the same ordered utility lists used by the Tailwind plugin, including
// Responsive branches. Keep selectors readable without depending on JS quoting.
export function utilityList(rules: ReadonlyArray<ReadonlyArray<unknown>>): string {
  return rules
    .map(([selector, utilities]) => {
      const value = Array.isArray(utilities)
        ? `\n${utilityList(utilities)}`
        : typeof utilities === 'string'
          ? utilities
          : JSON.stringify(utilities);

      if (typeof selector !== 'string') {
        throw new TypeError('Expected a selector');
      }

      return `${selector} ${value}`;
    })
    .join('\n');
}
