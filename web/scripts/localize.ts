// Run from web/ with Bun. Use the same lookup order as the live DOM translator.
import { writeFileSync, readdirSync, readFileSync } from 'node:fs';
import { parse } from 'svelte/compiler';
import ts from 'typescript';
import { DICT, SUPPORTED_LANGS } from '../src/lib/i18n';
import { PHRASE_DICT } from '../src/lib/i18n-dict';
import { lookupSingleTerm, registerStaticLangPack, shouldSkipText } from '../src/lib/i18n-content';

const sources = Object.assign(Object.create(null), JSON.parse(readFileSync(process.argv[2], 'utf8')));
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

function scan(path: string) {
  const raw = readFileSync(path, 'utf8');
  function add(value: string, pos: number, direct = false) {
    const text = value.trim().replace(/\s+/g, ' ');
    if (shouldSkipText(text)) return;
    const origin = (direct ? 'direct/' : '') + path + ':' + raw.slice(0, pos).split('\n').length;
    (sources[text] ??= []).push(origin);
  }
  function script(code: string, offset: number) {
    const file = ts.createSourceFile(path + '.ts', code, ts.ScriptTarget.Latest, true);
    function visit(node: ts.Node) {
      if (ts.isCallExpression(node) || ts.isNewExpression(node)) {
        const arg = node.arguments?.[0];
        const name = node.expression.getText(file).split('.').pop()!;
        if (arg && ts.isStringLiteralLike(arg)) {
          if (name === 't') keys.add(arg.text);
          if (directCall.test(name))
            add(arg.text, offset + arg.getStart(file), true);
        }
      }
      ts.forEachChild(node, visit);
    }
    visit(file);
  }
  if (!path.endsWith('.svelte')) return script(raw, 0);
  const root = parse(raw, { modern: true, filename: path });
  for (const block of [root.instance, root.module]) {
    if (block) script(raw.slice(block.content.start, block.content.end), block.content.start);
  }
  function walk(n: any) {
    if (!n || typeof n !== 'object') return;
    if (n.type === 'Text') return add(n.data, n.start);
    if (n.type === 'CallExpression' || n.type === 'NewExpression') {
      const name = n.callee.name ?? n.callee.property?.name;
      const arg = n.arguments[0];
      if (typeof arg?.value === 'string') {
        if (name === 't') keys.add(arg.value);
        if (directCall.test(name)) add(arg.value, arg.start, true);
      }
    }
    if (n.type === 'Attribute') {
      const value = n.value?.[0];
      if (n.name === 'data-i18n' && value?.data) keys.add(value.data);
      if (attrs.has(n.name) && value?.type === 'Text') add(value.data, value.start);
      for (const part of Array.isArray(n.value) ? n.value : [n.value]) {
        if (part?.type === 'ExpressionTag') walk(attrs.has(n.name) ? part : part.expression);
      }
      return;
    }
    if (n.type === 'RegularElement') {
      if (
        n.attributes.some(
          (a: any) =>
            a.name === 'data-no-translate' ||
            (a.name === 'class' && /\b(no-i18n|qx-lang)\b/.test(a.value?.[0]?.data)),
        )
      )
        return;
      n.attributes.forEach(walk);
      if (!skip.has(n.name) && !n.attributes.some((a: any) => a.name === 'data-i18n')) walk(n.fragment);
      return;
    }
    if (n.type === 'ExpressionTag') {
      function literal(e: any) {
        if (e.type === 'Literal' && typeof e.value === 'string') add(e.value, e.start);
        if (e.type === 'ConditionalExpression' && e.consequent.callee?.name !== 't') {
          literal(e.consequent);
          literal(e.alternate);
        }
      }
      literal(n.expression);
    }
    for (const [key, child] of Object.entries(n)) if (key !== 'loc' && key !== 'metadata') walk(child);
  }
  walk(root.fragment);
}

function directory(dir: string) {
  for (const f of readdirSync(dir, { withFileTypes: true }).sort((a, b) =>
    a.name.localeCompare(b.name),
  )) {
    const path = dir + '/' + f.name;
    if (f.isDirectory()) {
      if (f.name !== 'generated') directory(path);
    } else if (/\.(svelte|ts|js)$/.test(path)) scan(path);
  }
}
directory('src');
for (const key of keys) if (!Object.hasOwn(DICT, key)) throw Error('Unknown t() key ' + key);

const targets = Object.create(null);
const builtin = Object.create(null);
for (const { code } of SUPPORTED_LANGS) {
  if (code === 'en') continue;
  for (const source of Object.keys(sources)) {
    if (lookupSingleTerm(source, code)) (builtin[source] ??= []).push(code);
  }
  const pack = JSON.parse(readFileSync('public/i18n/' + code + '.json', 'utf8'));
  if (!pack || typeof pack !== 'object' || Array.isArray(pack)) throw Error(code + ': invalid pack');
  for (const [key, value] of Object.entries(pack))
    if (!key.trim() || typeof value !== 'string' || !value.trim())
      throw Error(code + ': invalid entry ' + key);
  registerStaticLangPack(code, pack);
  for (const source of Object.keys(sources))
    (targets[source] ??= {})[code] = lookupSingleTerm(source, code);
}
writeFileSync(
  process.argv[3],
  JSON.stringify({ sources, targets, builtin, dict: DICT, phrases: PHRASE_DICT }),
);
