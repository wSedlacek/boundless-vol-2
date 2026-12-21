import { typeSlug } from './type-slug';
import { esc } from '../../text-utils';
export const CAT_LBL = ['Status', 'Physical', 'Special'] as const;
const typeClasses = { thumbnail: 'us-mv-thumb', small: 't-img-sm', tiny: 't-img t-img-xs', normal: 't-img' };
export type TypeIconSize = keyof typeof typeClasses;
export function typeIconClass(name: string, size: TypeIconSize = 'normal') {
  return `${typeClasses[size]} t-bg-${typeSlug(name)}`;
}
export function categoryIconClass(category: number, small = false) {
  return `${small ? 'cat-img-sm' : 'cat-img'} cat-bg-${category}`;
}
export function battleIcon(classes: string, label: string, title = label): string {
  return `<i class="${esc(classes)}" role="img" aria-label="${esc(label)}" title="${esc(title)}"></i>`;
}

export function typeIconHtml(label: string, slug = label, title = label, small = false) {
  return battleIcon(typeIconClass(slug, small ? 'small' : 'normal'), label, title);
}
