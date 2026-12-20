import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, test } from 'bun:test';
import { polishAtlasKeyRow } from '../src/lib/guide/editorial-routes';
import type { AtlasKeyElementLike, AtlasKeyNodeLike } from '../src/lib/guide/editorial-routes';
import { resolveRouteGate } from '../src/lib/route-gates';

const webRoot = resolve(import.meta.dirname, '..');

// Unicode arrow and chevron-triangle codepoints banned from rendered UI labels & chrome.
const UNICODE_ARROW_RE = /[\u2190-\u2199\u21c4\u21d0-\u21d4\u2794\u279c-\u27a4]/u;
const UNICODE_TRIANGLE_RE = /[\u25b2\u25b8\u25bc\u25be]/u;

interface FakeNode extends AtlasKeyNodeLike {
  readonly nodeType: number;
  nodeValue: string | null;
  parentElement: FakeElement | null;
  parentNode: FakeElement | null;
  readonly childNodes: Array<FakeNode>;
  previousSibling: FakeNode | null;
  nextSibling: FakeNode | null;
  remove(): void;
  get textContent(): string;
  set textContent(val: string | null);
}

class FakeText implements FakeNode {
  readonly nodeType = 3;
  nodeValue: string | null;
  parentElement: FakeElement | null = null;
  parentNode: FakeElement | null = null;
  readonly childNodes: Array<FakeNode> = [];
  previousSibling: FakeNode | null = null;
  nextSibling: FakeNode | null = null;

  constructor(value: string) {
    this.nodeValue = value;
  }

  get textContent(): string {
    return this.nodeValue ?? '';
  }

  set textContent(val: string | null) {
    this.nodeValue = val;
  }

  remove(): void {
    this.parentElement?.removeChild(this);
  }
}

class FakeElement implements FakeNode, AtlasKeyElementLike {
  readonly nodeType = 1;
  readonly tagName: string;
  nodeValue: string | null = null;
  parentElement: FakeElement | null = null;
  parentNode: FakeElement | null = null;
  readonly childNodes: Array<FakeNode> = [];
  previousSibling: FakeNode | null = null;
  nextSibling: FakeNode | null = null;
  readonly classes: Set<string>;
  readonly style = {
    removeProperty(): void {},
  };
  private _innerHtml = '';

  readonly classList = {
    add: (...tokens: Array<string>) => {
      for (const token of tokens) {
        this.classes.add(token);
      }
    },
    contains: (token: string) => this.classes.has(token),
    toggle: (token: string, force?: boolean) => {
      if (force === undefined) {
        if (this.classes.has(token)) {
          this.classes.delete(token);
          return false;
        }
        this.classes.add(token);
        return true;
      }
      if (force) {
        this.classes.add(token);
      } else {
        this.classes.delete(token);
      }
      return force;
    },
  };

  constructor(tag: string, classes: ReadonlyArray<string> = [], children: ReadonlyArray<FakeNode | string> = []) {
    this.tagName = tag.toUpperCase();
    this.classes = new Set(classes);
    for (const child of children) {
      this.append(typeof child === 'string' ? new FakeText(child) : child);
    }
  }

  get childElementCount(): number {
    let count = 0;
    for (const child of this.childNodes) {
      if (child.nodeType === 1) {
        count += 1;
      }
    }
    return count;
  }

  get firstChild(): FakeNode | null {
    return this.childNodes[0] ?? null;
  }

  get innerHTML(): string {
    return this._innerHtml;
  }

  set innerHTML(html: string) {
    this._innerHtml = html;
    this.childNodes.length = 0;
  }

  get textContent(): string {
    if (this._innerHtml && this.childNodes.length === 0) {
      return this._innerHtml.replaceAll(/<[^>]+>/g, '');
    }
    return this.childNodes.map((n) => n.textContent).join('');
  }

  set textContent(val: string | null) {
    this._innerHtml = '';
    this.childNodes.length = 0;
    this.append(new FakeText(val ?? ''));
  }

  private syncSiblings(): void {
    for (let i = 0; i < this.childNodes.length; i += 1) {
      const node = this.childNodes[i];
      if (!node) {
        continue;
      }
      node.previousSibling = i > 0 ? (this.childNodes[i - 1] ?? null) : null;
      node.nextSibling = i + 1 < this.childNodes.length ? (this.childNodes[i + 1] ?? null) : null;
    }
  }

  append(...nodes: Array<AtlasKeyNodeLike>): void {
    for (const node of nodes) {
      const fn = node as FakeNode;
      fn.parentElement = this;
      fn.parentNode = this;
      this.childNodes.push(fn);
    }
    this.syncSiblings();
  }

  prepend(...nodes: Array<AtlasKeyNodeLike>): void {
    for (let i = nodes.length - 1; i >= 0; i -= 1) {
      const node = nodes[i];
      if (!node) {
        continue;
      }
      const fn = node as FakeNode;
      fn.parentElement = this;
      fn.parentNode = this;
      this.childNodes.unshift(fn);
    }
    this.syncSiblings();
  }

  removeChild(node: FakeNode): void {
    const idx = this.childNodes.indexOf(node);
    if (idx >= 0) {
      this.childNodes.splice(idx, 1);
      node.parentElement = null;
      node.parentNode = null;
      this.syncSiblings();
    }
  }

  remove(): void {
    this.parentElement?.removeChild(this);
  }

  matches(selector: string): boolean {
    const parts = selector.split(',').map((s) => s.trim());
    for (const part of parts) {
      if (this.matchesSingle(part)) {
        return true;
      }
    }
    return false;
  }

  private matchesSingle(sel: string, scopeRoot?: FakeElement): boolean {
    if (sel.includes(' > ')) {
      const segs = sel.split(' > ').map((s) => s.trim());
      let cur: FakeElement | null = this;
      for (let i = segs.length - 1; i >= 0; i -= 1) {
        const seg = segs[i];
        if (!seg || !cur) {
          return false;
        }
        if (seg === ':scope') {
          if (cur !== scopeRoot) {
            return false;
          }
        } else if (!cur.matchesSimple(seg)) {
          return false;
        }
        if (i > 0) {
          cur = cur.parentElement;
        }
      }
      return true;
    }
    return this.matchesSimple(sel);
  }

  private matchesSimple(sel: string): boolean {
    if (!sel || sel === '*') {
      return true;
    }
    if (sel.startsWith('[') || sel.includes(' ')) {
      return false;
    }
    const clsMatches = [...sel.matchAll(/\.([a-zA-Z0-9_-]+)/g)].map((m) => m[1] ?? '');
    const tagMatch = /^([a-zA-Z0-9]+)/.exec(sel)?.[1];
    if (tagMatch && tagMatch.toUpperCase() !== this.tagName) {
      return false;
    }
    for (const cls of clsMatches) {
      if (cls && !this.classes.has(cls)) {
        return false;
      }
    }
    return true;
  }

  closest(selector: string): FakeElement | null {
    let cur: FakeElement | null = this;
    while (cur) {
      if (cur.matches(selector)) {
        return cur;
      }
      cur = cur.parentElement;
    }
    return null;
  }

  querySelector(selector: string): FakeElement | null {
    return this.querySelectorAll(selector)[0] ?? null;
  }

  querySelectorAll(selector: string): Array<FakeElement> {
    const out: Array<FakeElement> = [];
    const parts = selector.split(',').map((s) => s.trim());
    const walk = (el: FakeElement): void => {
      for (const child of el.childNodes) {
        if (child.nodeType !== 1) {
          continue;
        }
        const childEl = child as FakeElement;
        for (const part of parts) {
          if (childEl.matchesSingle(part, this)) {
            out.push(childEl);
            break;
          }
        }
        walk(childEl);
      }
    };
    walk(this);
    return out;
  }
}

function buildExitRow(codeText: string, titleHtmlChildren: Array<FakeNode | string>, subText: string): FakeElement {
  const code = new FakeElement('span', ['ak-code'], [codeText]);
  const bold = new FakeElement('b', [], titleHtmlChildren);
  const link = new FakeElement('a', ['ak-link'], [bold]);
  const sub = new FakeElement('span', ['ak-sub'], [subText]);
  const textDiv = new FakeElement('div', [], [link, sub]);
  return new FakeElement('div', ['ak-row', 'ak-jump'], [code, textDiv]);
}

describe('unicode arrow ban & duplicate exit subtitle removal', () => {
  test('polishAtlasKeyRow strips unicode arrows and removes duplicate Join Avenue & Gear Station subtitles', () => {
    const joinRow = buildExitRow('\u2192', ['\u2192 Join Avenue'], 'Jump to Join Avenue \u2192');
    polishAtlasKeyRow(joinRow, false);

    expect(joinRow.querySelector('.ak-code')?.innerHTML).toContain('<svg');
    expect(joinRow.querySelector('b')?.textContent).toBe('Join Avenue');
    expect(joinRow.querySelector('.ak-sub')).toBeNull();
    expect(UNICODE_ARROW_RE.test(joinRow.textContent)).toBe(false);

    const gearRow = buildExitRow('\u2192', ['\u2192 Gear Station'], 'Jump to Gear Station \u2192');
    polishAtlasKeyRow(gearRow, false);

    expect(gearRow.querySelector('b')?.textContent).toBe('Gear Station');
    expect(gearRow.querySelector('.ak-sub')).toBeNull();
    expect(UNICODE_ARROW_RE.test(gearRow.textContent)).toBe(false);
  });

  test('polishAtlasKeyRow strips arrows after inline SVG icons and keeps distinct non-duplicate subtitles', () => {
    const svg = new FakeElement('svg', ['ui-ic']);
    const parkRow = buildExitRow(
      '\u279c',
      [svg, ' \u2192 Amusement Park (Gym #4)'],
      'Jump to Nimbasa Amusement Park \u2192',
    );
    polishAtlasKeyRow(parkRow, false);

    expect(parkRow.querySelector('b')?.textContent.trim()).toBe('Amusement Park (Gym #4)');
    expect(parkRow.querySelector('.ak-sub')?.textContent).toBe('Nimbasa Amusement Park');
    expect(UNICODE_ARROW_RE.test(parkRow.textContent)).toBe(false);

    const gateRow = buildExitRow(
      'B1',
      ['Aspertia Gate'],
      'Aspertia City \u2194 Route\u00a019 · 1 Item · Open map \u2192',
    );
    polishAtlasKeyRow(gateRow, false);

    expect(gateRow.querySelector('.ak-sub')?.textContent).toBe('Aspertia City · Route\u00a019 · 1 Item');
    expect(UNICODE_ARROW_RE.test(gateRow.textContent)).toBe(false);
  });

  test('route-gates cleanExitTitle strips all unicode arrow prefixes', () => {
    const mockMaps = {
      '10': { t: 'City A', int: 0, p: [] },
      '20': {
        t: 'City A Gate',
        int: 1,
        p: [
          { k: 'warp', tz: 10, l: '\u2190 Exit (City A)' },
          { k: 'warp', tz: 30, l: '\u279c \u21d2 Route 99' },
        ],
      },
      '30': { t: 'Route 99', int: 0, p: [] },
    };
    const res = resolveRouteGate(10, 20, mockMaps);
    expect(res?.nextTitle).toBe('Route 99');
    expect(UNICODE_ARROW_RE.test(res?.nextTitle || '')).toBe(false);
  });

  test('owned UI components emit zero raw unicode arrow literals', () => {
    const ownedUiFiles = [
      'src/components/Topbar.svelte',
      'src/components/TopbarExtras.svelte',
      'src/routes/layout.svelte',
      'src/lib/guide/engine-atlas.ts',
      'src/lib/guide/gym-overlays.ts',
      'src/lib/route-gates.ts',
    ];
    for (const rel of ownedUiFiles) {
      const src = readFileSync(resolve(webRoot, rel), 'utf8');
      expect(UNICODE_ARROW_RE.test(src), `${rel} must not contain raw unicode arrow glyphs`).toBe(false);
    }

    for (const rel of ['src/components/Topbar.svelte', 'src/components/TopbarExtras.svelte']) {
      const src = readFileSync(resolve(webRoot, rel), 'utf8');
      expect(UNICODE_TRIANGLE_RE.test(src), `${rel} must not contain raw unicode triangle chevrons`).toBe(false);
    }
  });

  test('engine-atlas routes all warp pins through resolveWarpArrowAngle defaulting mid-map doorways north', () => {
    const src = readFileSync(resolve(webRoot, 'src/lib/guide/engine-atlas.ts'), 'utf8');
    expect(src).toContain('export function resolveWarpArrowAngle(');
    expect(src).toContain('renderWarpArrowHtml(');
    expect(src).not.toContain('warpArrow(');
  });
});
