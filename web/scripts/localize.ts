// Run from web/ with Bun. Use the same lookup order as the live DOM translator.
import { writeFileSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { parse } from 'svelte/compiler';
import ts from 'typescript';
import { DICT, SUPPORTED_LANGS } from '../src/lib/i18n';
import { PHRASE_DICT, translatePattern } from '../src/lib/i18n-dict';
import { lookupSingleTerm, registerPhraseDict, registerStaticLangPack, shouldSkipText } from '../src/lib/i18n-content';
import { DEFAULT_BB2_COMPANION_SPEC } from '../src/lib/patcher-form';

registerPhraseDict({ PHRASE_DICT, translatePattern });

const [, , input, output, rootDir = '.'] = process.argv;
if (!input || !output) {
  throw new Error('Expected localization input and output paths');
}
const sources = Object.assign(Object.create(null), JSON.parse(readFileSync(input, 'utf8')));
const attrs = new Set(['title', 'aria-label', 'alt', 'placeholder']);

const skip = new Set([
  'script',
  'style',
  'svg',
  'code',
  'pre',
  'kbd',
  'samp',
  'canvas',
  'select',
  'option',
  'textarea',
]);

const keys = new Set<string>();
const directCall = /^(confirm|alert|prompt|toast|notify|Error|setCustomValidity)$/;

interface SvelteAstNode {
  readonly type?: string;
  readonly start?: number;
  readonly end?: number;
  readonly data?: string;
  readonly name?: string;
  readonly value?: string | number | boolean | bigint | RegExp | SvelteAstNode | readonly SvelteAstNode[] | null;
  readonly callee?: SvelteAstNode;
  readonly property?: SvelteAstNode;
  readonly arguments?: readonly SvelteAstNode[];
  readonly attributes?: readonly SvelteAstNode[];
  readonly fragment?: SvelteAstNode;
  readonly expression?: SvelteAstNode;
  readonly consequent?: SvelteAstNode;
  readonly alternate?: SvelteAstNode;
}

function isNodeList(value: SvelteAstNode | readonly SvelteAstNode[]): value is readonly SvelteAstNode[] {
  return Array.isArray(value);
}

function isAstNode(value: SvelteAstNode['value']): value is SvelteAstNode {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function firstTextPart(attr: SvelteAstNode): { readonly data: string; readonly start: number } | null {
  if (attr.type !== 'Attribute' || !Array.isArray(attr.value)) {
    return null;
  }
  const first = attr.value[0];
  if (first && first.type === 'Text' && typeof first.data === 'string' && typeof first.start === 'number') {
    return { data: first.data, start: first.start };
  }
  return null;
}

function scan(relPath: string) {
  const raw = readFileSync(join(rootDir, relPath), 'utf8');

  // The patcher uses this label even when no release manifest is installed.
  const companionLabel = DEFAULT_BB2_COMPANION_SPEC.stage1OutputLabel;
  if (relPath === 'src/lib/patcher-form.ts' && companionLabel) {
    const origins: string[] = (sources[companionLabel] ??= []);
    if (!origins.includes('patcher')) {
      origins.push('patcher');
    }
  }

  function add(value: string, pos: number, direct = false) {
    const text = value.trim().replaceAll(/\s+/g, ' ');

    if (shouldSkipText(text)) {
      return;
    }

    const origin = `${(direct ? 'direct/' : '') + relPath}:${raw.slice(0, pos).split('\n').length}`;
    (sources[text] ??= []).push(origin);
  }

  function script(code: string, offset: number) {
    const file = ts.createSourceFile(`${relPath}.ts`, code, ts.ScriptTarget.Latest, true);

    function visit(node: ts.Node) {
      if (ts.isCallExpression(node) || ts.isNewExpression(node)) {
        const arg = node.arguments?.[0];
        const name = node.expression.getText(file).split('.').pop() ?? '';

        if (arg && ts.isStringLiteralLike(arg)) {
          if (name === 't') {
            keys.add(arg.text);
          }

          if (directCall.test(name)) {
            add(arg.text, offset + arg.getStart(file), true);
          }
        }
      }

      ts.forEachChild(node, visit);
    }

    visit(file);
  }

  if (!relPath.endsWith('.svelte')) {
    script(raw, 0);

    return;
  }

  const root = parse(raw, { modern: true, filename: relPath });

  for (const block of [root.instance, root.module]) {
    if (!block) {
      continue;
    }

    // Svelte supplies offsets on ESTree nodes, unlike ESTree's base Program type.
    const { start, end } = block.content as typeof block.content & { start: number; end: number };
    script(raw.slice(start, end), start);
  }

  function walk(n: SvelteAstNode | readonly SvelteAstNode[] | null | undefined) {
    if (!n || typeof n !== 'object') {
      return;
    }

    if (isNodeList(n)) {
      for (const item of n) {
        walk(item);
      }

      return;
    }

    const node: SvelteAstNode = n;

    if (node.type === 'Text' && typeof node.data === 'string' && typeof node.start === 'number') {
      add(node.data, node.start);

      return;
    }

    if (node.type === 'CallExpression' || node.type === 'NewExpression') {
      const name = node.callee?.name ?? node.callee?.property?.name;
      const arg = node.arguments?.[0];

      if (name && arg && typeof arg.value === 'string' && typeof arg.start === 'number') {
        if (name === 't') {
          keys.add(arg.value);
        }

        if (directCall.test(name)) {
          add(arg.value, arg.start, true);
        }
      }
    }

    if (node.type === 'Attribute' && typeof node.name === 'string') {
      const firstText = firstTextPart(node);

      if (node.name === 'data-i18n' && firstText) {
        keys.add(firstText.data);
      }

      if (attrs.has(node.name) && firstText) {
        add(firstText.data, firstText.start);
      }

      const parts = Array.isArray(node.value) ? node.value : isAstNode(node.value) ? [node.value] : [];
      for (const part of parts) {
        if (part.type === 'ExpressionTag') {
          walk(attrs.has(node.name) ? part : part.expression);
        }
      }

      return;
    }

    if (node.type === 'RegularElement' && typeof node.name === 'string') {
      const elAttrs = node.attributes ?? [];
      if (
        elAttrs.some((a) => {
          if (a.type !== 'Attribute') {
            return false;
          }
          if (a.name === 'data-no-translate') {
            return true;
          }
          if (a.name !== 'class') {
            return false;
          }
          const cls = firstTextPart(a);
          return cls !== null && /\b(no-i18n|qx-lang)\b/.test(cls.data);
        })
      ) {
        return;
      }

      elAttrs.forEach(walk);

      if (!skip.has(node.name) && !elAttrs.some((a) => a.type === 'Attribute' && a.name === 'data-i18n')) {
        walk(node.fragment);
      }

      return;
    }

    if (node.type === 'ExpressionTag' && node.expression) {
      function literal(e: SvelteAstNode) {
        if (e.type === 'Literal' && typeof e.value === 'string' && typeof e.start === 'number') {
          add(e.value, e.start);
        }

        if (e.type === 'ConditionalExpression' && e.consequent && e.alternate && e.consequent.callee?.name !== 't') {
          literal(e.consequent);
          literal(e.alternate);
        }
      }

      literal(node.expression);
    }

    for (const [key, child] of Object.entries(node)) {
      if (key !== 'loc' && key !== 'metadata' && typeof child === 'object' && child !== null) {
        walk(child as SvelteAstNode | readonly SvelteAstNode[]);
      }
    }
  }

  walk(root.fragment);
}

function directory(dir: string) {
  for (const f of readdirSync(join(rootDir, dir), { withFileTypes: true }).sort((a, b) =>
    a.name.localeCompare(b.name),
  )) {
    const relPath = `${dir}/${f.name}`;

    if (f.isDirectory()) {
      if (f.name !== 'generated') {
        directory(relPath);
      }
    } else if (/\.(svelte|ts|js)$/.test(relPath)) {
      scan(relPath);
    }
  }
}

directory('src');

for (const key of keys) {
  if (!Object.hasOwn(DICT, key)) {
    throw new Error('Unknown t() key ' + key);
  }
}

const targets = Object.create(null);
const builtin = Object.create(null);

for (const { code } of SUPPORTED_LANGS) {
  if (code === 'en') {
    continue;
  }

  for (const source of Object.keys(sources)) {
    if (lookupSingleTerm(source, code)) {
      (builtin[source] ??= []).push(code);
    }
  }

  const pack = JSON.parse(readFileSync(join(rootDir, `public/i18n/${code}.json`), 'utf8'));

  if (!pack || typeof pack !== 'object' || Array.isArray(pack)) {
    throw new Error(code + ': invalid pack');
  }

  for (const [key, value] of Object.entries(pack)) {
    if (!key.trim() || typeof value !== 'string' || !value.trim()) {
      throw new Error(code + ': invalid entry ' + key);
    }
  }

  registerStaticLangPack(code, pack);

  for (const source of Object.keys(sources)) {
    (targets[source] ??= {})[code] = lookupSingleTerm(source, code);
  }
}

writeFileSync(output, JSON.stringify({ sources, targets, builtin, dict: DICT, phrases: PHRASE_DICT }));
