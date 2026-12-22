import { cn } from '../../../utils';
import { esc } from '../../../text-utils';
import type { ClassValue } from 'clsx';

export function nativeSelectClass(inline: boolean, extra?: ClassValue) {
  return cn(
    'border-input placeholder:text-muted-foreground selection:bg-primary selection:text-primary-foreground dark:bg-input/30 dark:hover:bg-input/50 focus-visible:border-ring focus-visible:ring-ring/50 aria-invalid:ring-destructive/20 dark:aria-invalid:ring-destructive/40 aria-invalid:border-destructive dark:aria-invalid:border-destructive/50 h-8 w-full min-w-0 appearance-none rounded-lg border bg-transparent py-1 pr-8 pl-2.5 text-sm transition-colors select-none focus-visible:ring-3 aria-invalid:ring-3 data-[size=sm]:h-7 data-[size=sm]:rounded-[min(var(--radius-md),10px)] data-[size=sm]:py-0.5 outline-none disabled:pointer-events-none disabled:cursor-not-allowed',
    inline && 'appearance-auto w-auto pr-2',
    extra,
  );
}
export function nativeOptionClass(extra?: ClassValue) {
  return cn('bg-[Canvas] text-[CanvasText]', extra);
}

type Value = string | number;
type Choice = readonly [value: Value, label: string];
type Group = { group: string; choices: readonly Choice[] };

export function optionHtml(value: Value, label: string, selected?: Value) {
  return `<option data-slot="native-select-option" class="${nativeOptionClass()}" value="${esc(value)}"${value === selected ? ' selected' : ''}>${esc(label)}</option>`;
}

export function selectHtml(
  label: string,
  choices: readonly (Choice | Group)[],
  {
    selected,
    onchange,
    classes = '',
    id,
    size = 'default',
  }: { selected?: Value | undefined; onchange?: string; classes?: string; id?: string; size?: 'sm' | 'default' } = {},
) {
  const option = ([value, text]: Choice) => optionHtml(value, text, selected);
  const options = choices
    .map((choice) =>
      'group' in choice
        ? `<optgroup label="${esc(choice.group)}">${choice.choices.map(option).join('')}</optgroup>`
        : option(choice),
    )
    .join('');
  return `<select data-slot="native-select" data-size="${size}" class="${esc(nativeSelectClass(true, classes))}" aria-label="${esc(label)}"${id ? ` id="${esc(id)}"` : ''}${onchange ? ` onchange="${esc(onchange)}"` : ''}>${options}</select>`;
}
