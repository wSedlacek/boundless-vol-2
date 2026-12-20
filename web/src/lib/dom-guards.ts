export function isNode(value: EventTarget | Node | null | undefined): value is Node {
  return value !== null && value !== undefined && 'nodeType' in value && typeof value.nodeType === 'number';
}

export function isElement(value: EventTarget | Node | null | undefined): value is Element {
  return isNode(value) && value.nodeType === 1;
}

export function isTextNode(value: Node | null | undefined): value is Text {
  return isNode(value) && value.nodeType === 3;
}

export function isHtmlElement(value: EventTarget | Node | null | undefined): value is HTMLElement {
  return isElement(value) && 'style' in value && 'focus' in value && typeof value.focus === 'function';
}

export function isSvgElement(value: Node | null | undefined): value is SVGElement {
  return isElement(value) && value.namespaceURI === 'http://www.w3.org/2000/svg';
}

export function isHtmlInputElement(value: EventTarget | Node | null | undefined): value is HTMLInputElement {
  return isHtmlElement(value) && value.tagName === 'INPUT';
}

export function isSet<T>(value: Set<T> | ReadonlyArray<T> | null | undefined): value is Set<T> {
  return Object.prototype.toString.call(value) === '[object Set]';
}

export interface ReplaceableElement<TNode = Node> {
  readonly ownerDocument: {
    createElement(tagName: 'template'): {
      innerHTML: string;
      readonly content: TNode;
    };
  };
  replaceWith(node: TNode): void;
}

// Safari throws NoModificationAllowedError when assigning outerHTML on an
// element whose parent is a DocumentFragment; parse via <template> instead.
export function replaceElementWithHtml<TNode = Node>(el: ReplaceableElement<TNode>, html: string): void {
  const tpl = el.ownerDocument.createElement('template');
  tpl.innerHTML = html;
  el.replaceWith(tpl.content);
}
