export function enableKeyboardAction(element: HTMLElement): void {
  if (element.matches('button, a[href], input, select, textarea')) {
    return;
  }
  if (!element.hasAttribute('role')) {
    element.setAttribute('role', 'button');
  }
  element.dataset['keyboardAction'] = '';
  if (!element.hasAttribute('tabindex')) {
    element.setAttribute('tabindex', '0');
  }
}
