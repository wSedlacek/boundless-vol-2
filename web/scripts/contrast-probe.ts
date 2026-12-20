/**
 * Self-contained in-page WCAG contrast probe (4.5:1 body, 3:1 large text/icons).
 * Serialized into the browser via `page.evaluate`, so it must keep zero outer-scope imports or refs.
 */
export interface ContrastIssue {
  sig: string;
  kind: 'text' | 'icon';
  ratio: number;
  min: number;
  fg: string;
  bg: string;
  sample: string;
  path: string;
}

export interface ProbeOptions {
  /** Restrict to elements intersecting the viewport (page scroll passes); modals probe everything inside `root`. */
  viewportOnly: boolean;
  rootSelector?: string;
}

export function contrastProbe(opts: ProbeOptions): Array<ContrastIssue> {
  type RGBA = [number, number, number, number];

  const w = window as Window & {
    __cpCanvas?: CanvasRenderingContext2D;
    __cpCache?: Map<string, RGBA>;
    __cpDone?: WeakMap<Element, string>;
  };

  let ctx = w.__cpCanvas;
  let cache = w.__cpCache;

  if (!ctx || !cache) {
    const c = document.createElement('canvas');
    c.width = c.height = 1;
    const nextCtx = c.getContext('2d', { willReadFrequently: true });

    if (!nextCtx) {
      return [];
    }

    ctx = nextCtx;
    cache = new Map();
    w.__cpCanvas = ctx;
    w.__cpCache = cache;
  }

  // Normalise any CSS colour (rgb, oklch, color-mix, hex…) through the canvas; alpha read from the 1×1 pixel.
  const parse = (css: string): RGBA | null => {
    if (!css || css === 'transparent' || css === 'none') {
      return [0, 0, 0, 0];
    }

    const hit = cache.get(css);

    if (hit) {
      return hit;
    }

    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = '#010203';
    ctx.fillStyle = css;

    if (ctx.fillStyle === '#010203' && css.replaceAll(/\s/g, '') !== '#010203') {
      return null;
    }

    ctx.fillRect(0, 0, 1, 1);
    const d = ctx.getImageData(0, 0, 1, 1).data;
    // GetImageData already returns straight RGB. Dividing again turns translucent
    // Tailwind backgrounds such as bg-white/5 into opaque-looking white.
    const [r = 0, g = 0, b = 0, a = 0] = d;
    const out: RGBA = [r, g, b, a / 255];
    cache.set(css, out);

    return out;
  };

  const over = (top: RGBA, under: RGBA): RGBA => {
    const a = top[3] + under[3] * (1 - top[3]);

    if (a <= 0) {
      return [0, 0, 0, 0];
    }

    const ch = (i: 0 | 1 | 2) => (top[i] * top[3] + under[i] * under[3] * (1 - top[3])) / a;

    return [ch(0), ch(1), ch(2), a];
  };

  const util = {
    lin(v: number) {
      const s = v / 255;

      return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
    },
    clampByte(v: number) {
      return Math.max(0, Math.min(255, Math.round(v)));
    },
    opacityOf(el: Element) {
      let o = 1;

      for (let n: Element | null = el; n; n = n.parentElement) {
        o *= Number.parseFloat(getComputedStyle(n).opacity || '1');
      }

      return o;
    },
    sigOf(el: Element) {
      const parts: Array<string> = [];

      for (let n: Element | null = el, i = 0; n && i < 4 && n !== document.body; n = n.parentElement, i++) {
        const cls = [...n.classList].filter((c) => !/^(is-|has-|active|svelte-)/.test(c)).slice(0, 2);

        const state = [...n.classList]
          .filter((c) => /^(is-|active$|claimed$|done$|checked$|collected$)/.test(c))
          .slice(0, 2);

        parts.unshift(n.tagName.toLowerCase() + cls.map((c) => `.${c}`).join('') + state.map((c) => `.${c}`).join(''));

        if (n.id && i > 0) {
          parts[0] += `#${n.id.replaceAll(/\d+/g, 'N')}`;
          break;
        }
      }

      return parts.join(' > ');
    },
    pathOf(el: Element) {
      const parts: Array<string> = [];

      for (let n: Element | null = el; n && n !== document.body && parts.length < 7; n = n.parentElement) {
        parts.unshift(
          n.tagName.toLowerCase() +
            (n.id ? `#${n.id}` : '') +
            (n.classList.length > 0 ? `.${Array.from(n.classList).slice(0, 3).join('.')}` : ''),
        );
      }

      return parts.join(' > ');
    },
    stateKey(el: Element) {
      let k = '';

      for (let n: Element | null = el, i = 0; n && i < 5; n = n.parentElement, i++) {
        k += n.className && typeof n.className === 'string' ? n.className + '/' : '/';
      }

      return k + document.documentElement.dataset['theme'];
    },
  };

  const lum = (c: RGBA) => 0.2126 * util.lin(c[0]) + 0.7152 * util.lin(c[1]) + 0.0722 * util.lin(c[2]);

  const ratio = (a: RGBA, b: RGBA) => {
    const la = lum(a);
    const lb = lum(b);

    return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
  };

  const hex = (c: RGBA) =>
    `#${([0, 1, 2] as const).map((i) => util.clampByte(c[i]).toString(16).padStart(2, '0')).join('')}`;

  const COLOR_TOKEN =
    /(rgba?\([^)]*\)|hsla?\([^)]*\)|oklch\([^)]*\)|oklab\([^)]*\)|lab\([^)]*\)|lch\([^)]*\)|color\([^)]*\)|#[0-9a-f]{3,8}\b)/gi;

  // Backdrop candidates for an element: composite every translucent layer up to the first opaque one. Each gradient
  // Contributes one candidate per stop so a light stop under light text is still caught.
  const bgCache = new Map<Element, Array<RGBA> | null>();

  const backdrops = (el: Element | null): Array<RGBA> | null => {
    if (!el) {
      const root = parse(getComputedStyle(document.documentElement).backgroundColor) || [0, 0, 0, 0];
      const body = parse(getComputedStyle(document.body).backgroundColor) || [0, 0, 0, 0];

      return [over(body, over(root, [255, 255, 255, 1]))];
    }

    const cached = bgCache.get(el);

    if (cached !== undefined) {
      return cached;
    }

    const cs = getComputedStyle(el);
    let layers: Array<RGBA> = [];
    const bc = parse(cs.backgroundColor);
    const bi = cs.backgroundImage;

    if (bi && bi !== 'none') {
      if (bi.includes('url(') && !bi.includes('gradient')) {
        bgCache.set(el, null);

        return null;
      }

      const stops = (bi.match(COLOR_TOKEN) || [])
        .map(parse)
        .filter((c): c is RGBA => c !== null && c !== undefined && c[3] > 0.02);

      if (stops.length > 0) {
        layers = stops.map((s) => (bc && bc[3] > 0 ? over(s, bc) : s));
      }
    }

    if (layers.length === 0) {
      layers = [bc || [0, 0, 0, 0]];
    }

    let res: Array<RGBA> | null;

    if (layers.every((l) => l[3] >= 0.999)) {
      res = layers;
    } else {
      const parentEl = el.parentElement || (el.getRootNode() as ShadowRoot).host || null;
      const under = backdrops(el === document.body || el === document.documentElement ? null : parentEl);
      res = under ? layers.flatMap((l) => under.map((u) => over(l, u))) : null;

      if (res && res.length > 8) {
        res = res.slice(0, 8);
      }
    }

    bgCache.set(el, res);

    return res;
  };

  const root: Element = (opts.rootSelector && document.querySelector(opts.rootSelector)) || document.body;
  const vh = window.innerHeight;
  const out: Array<ContrastIssue> = [];
  const seen = new Set<string>();
  // Scroll passes call the probe hundreds of times per page: skip elements already probed in the same class state
  if (!w.__cpDone) {
    w.__cpDone = new WeakMap();
  }

  const done = w.__cpDone;

  const consider = (el: Element, kind: 'text' | 'icon', sample: string) => {
    const r = el.getBoundingClientRect();

    if (r.width < 1 || r.height < 1) {
      return;
    }

    if (opts.viewportOnly && (r.bottom < 0 || r.top > vh)) {
      return;
    }

    const sk = util.stateKey(el);

    if (done.get(el) === sk) {
      return;
    }

    done.set(el, sk);
    const cs = getComputedStyle(el);

    if (cs.visibility !== 'visible') {
      return;
    }

    if (
      kind === 'text' &&
      /transparent|rgba\(0, 0, 0, 0\)/.test(cs.getPropertyValue('-webkit-text-fill-color')) &&
      cs.backgroundClip === 'text'
    ) {
      return;
    }

    const op = util.opacityOf(el);

    if (op < 0.05) {
      return;
    }

    const fgRaw = parse(kind === 'text' ? cs.getPropertyValue('-webkit-text-fill-color') || cs.color : cs.color);

    if (!fgRaw || fgRaw[3] === 0) {
      return;
    }

    const bgs = backdrops(el);

    if (!bgs) {
      return;
    }

    const sz = Number.parseFloat(cs.fontSize);
    const bold = Number.parseInt(cs.fontWeight, 10) >= 700;
    const min = kind === 'icon' ? 3 : sz >= 24 || (sz >= 18.66 && bold) ? 3 : 4.5;

    let worst = Infinity;
    let worstBg = bgs[0];
    if (!worstBg) {
      return;
    }
    let worstFg: RGBA = fgRaw;

    for (const bg of bgs) {
      const fg = over([fgRaw[0], fgRaw[1], fgRaw[2], fgRaw[3] * op], bg);
      const cr = ratio(fg, bg);

      if (cr < worst) {
        worst = cr;
        worstBg = bg;
        worstFg = fg;
      }
    }

    if (worst >= min) {
      return;
    }

    const sig = `${kind} ${util.sigOf(el)} | ${hex(worstFg)} on ${hex(worstBg)}`;

    if (seen.has(sig)) {
      return;
    }

    seen.add(sig);
    out.push({
      sig,
      kind,
      ratio: Math.round(worst * 100) / 100,
      min,
      fg: hex(worstFg),
      bg: hex(worstBg),
      sample: sample.slice(0, 60),
      path: util.pathOf(el),
    });
  };

  // Walk elements + text, pruning whole subtrees that sit fully outside the viewport (huge win on the Walkthrough)
  const offscreen = (el: Element) => {
    if (!opts.viewportOnly) {
      return false;
    }

    const r = el.getBoundingClientRect();

    return r.height > 0 && (r.bottom < -40 || r.top > vh + 40);
  };

  const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
    acceptNode: (n) => {
      if (n.nodeType === 1) {
        const el = n as Element;

        if (/^(SCRIPT|STYLE|TEMPLATE|NOSCRIPT|TITLE)$/.test(el.tagName) || el.hasAttribute('hidden')) {
          return NodeFilter.FILTER_REJECT;
        }

        if (offscreen(el)) {
          return NodeFilter.FILTER_REJECT;
        }

        return NodeFilter.FILTER_ACCEPT;
      }

      return n.nodeValue && n.nodeValue.trim().length > 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP;
    },
  });

  const textParents = new Set<Element>();

  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    if (n.nodeType === 1) {
      const el = n as Element;

      if (
        el.tagName.toLowerCase() === 'svg' &&
        (el.classList.contains('ui-ic') || /\bic\b|-ic\b|ico/.test(el.getAttribute('class') || ''))
      ) {
        const use = el.querySelector('use');
        consider(el, 'icon', use ? use.getAttribute('href') || '' : 'svg');
      }

      continue;
    }

    // Emoji-only runs are pictures, not text
    if (/^(?:[\s\p{Extended_Pictographic}\u200D·•|/– - -]|\uFE0F)+$/u.test(n.nodeValue || '')) {
      continue;
    }

    const p = n.parentElement;

    if (!p || textParents.has(p)) {
      continue;
    }

    // SVG <text> fill is often the same token as a sibling shape  -  skip map/diagram labels
    if (p.closest('svg')) {
      continue;
    }

    textParents.add(p);
    consider(p, 'text', (n.nodeValue || '').trim());
  }

  return out;
}
