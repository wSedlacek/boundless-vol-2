import type { ShellText, ShellTextWindow } from '../lib/shell-text';

declare const __SHELL_STRINGS__: ShellText;
const shellText = __SHELL_STRINGS__;

const ATTRIBUTES = ['placeholder', 'aria-label', 'title', 'alt'];
// Keep in step with skipTags and excluded in i18n-content.ts.
const SKIPPED =
  'script,style,noscript,svg,code,pre,textarea,input,select,option,kbd,samp,canvas,[data-no-translate],.qx-lang,.no-i18n';

// This whole file loads only for a reader of another language, before the page is parsed.
function translateShell(root: ParentNode): void {
  const { ui, text } = shellText;
  const translate = (source: string, skip: boolean): string | undefined => {
    const key = source.replaceAll(/\s+/g, ' ').trim();
    const value = Object.hasOwn(ui, key) ? ui[key] : !skip && Object.hasOwn(text, key) ? text[key] : undefined;
    return value === undefined ? undefined : source.replace(/^(\s*)[^]*?(\s*)$/, (_, a, b) => a + value + b);
  };
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const source = node.nodeValue ?? '';
    const next = source.trim() && translate(source, Boolean(node.parentElement?.closest(SKIPPED)));
    if (next) {
      node.nodeValue = next;
    }
  }
  for (const name of ATTRIBUTES) {
    for (const el of root.querySelectorAll(`[${name}]`)) {
      const next = translate(el.getAttribute(name) ?? '', Boolean(el.closest('[data-no-translate],.qx-lang,.no-i18n')));
      if (next) {
        el.setAttribute(name, next);
      }
    }
  }
}

const target: ShellTextWindow = window;
target.__bb2ShellText = { ...shellText, translate: translateShell };
