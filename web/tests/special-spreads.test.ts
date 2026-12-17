import { describe, expect, it } from 'bun:test';
import { spawnSync } from 'node:child_process';
import path from 'node:path';

const repoRoot = path.resolve(import.meta.dirname, '../..');

function parseLabel(label: string) {
  const py = `
from tools.guide.special_spreads import parse_special_pin_label
import json
print(json.dumps(parse_special_pin_label(${JSON.stringify(label)})))
`;

  const res = spawnSync('python3', ['-c', py], {
    cwd: repoRoot,
    encoding: 'utf8',
    env: { ...process.env, PYTHONPATH: repoRoot },
  });

  if (res.status !== 0) {
    throw new Error(res.stderr || res.stdout || 'parse failed');
  }

  return JSON.parse(res.stdout.trim());
}

describe('special pin label parsing', () => {
  it('parses a single static legendary', () => {
    expect(parseLabel('Static: Ting-Lu (Lv 66)')).toEqual([
      { kind: 'static', name: 'Ting-Lu', level: 66, is_egg: false },
    ]);
  });

  it('parses multi-choice starters', () => {
    expect(parseLabel('Gift: Starter: Snivy / Tepig / Oshawott (Lv 5)')).toEqual([
      { kind: 'gift', name: 'Snivy', level: 5, is_egg: false },
      { kind: 'gift', name: 'Tepig', level: 5, is_egg: false },
      { kind: 'gift', name: 'Oshawott', level: 5, is_egg: false },
    ]);
  });

  it('parses gift eggs', () => {
    expect(parseLabel('Gift: Manaphy Egg')).toEqual([{ kind: 'egg', name: 'Manaphy', level: 1, is_egg: true }]);
  });

  it('parses ambush labels without levels', () => {
    expect(parseLabel('Foongus / Amoonguss Ambush')).toEqual([
      { kind: 'static', name: 'Foongus', level: 0, is_egg: false },
      { kind: 'static', name: 'Amoonguss', level: 0, is_egg: false },
    ]);
  });

  it('parses dual-level statics', () => {
    expect(parseLabel('Static: Volcarona (Lv 35) / Volcarona (Lv 65)')).toEqual([
      { kind: 'static', name: 'Volcarona', level: 35, is_egg: false },
      { kind: 'static', name: 'Volcarona', level: 65, is_egg: false },
    ]);
  });
});

describe('special spread plan interiors', () => {
  it('anchors interior statics onto parent zone pages', () => {
    const py = `
from tools.guide.special_spreads import build_special_spread_plan
import json

def sid(n):
    table = {'Musharna': 518, 'Foongus': 590, 'Amoonguss': 591, 'Deerling': 585}
    return table[n]

maps = [{'zid': 152, 'ch': 'ch-10', 'title': 'Dreamyard', 'pins': []}]
interiors = [{
    'zid': 153, 'ch': 'ch-10', 'title': 'Dreamyard  -  Inner Area',
    'interior': True, 'parent_zid': 152, 'parent_title': 'Dreamyard',
    'pins': [{'k': 'static', 'l': 'Static: Musharna (Lv 66)', 'x': 10, 'y': 10}],
}]
plan = build_special_spread_plan(maps, {}, [], sid, {}, {}, interior_manifest=interiors)
print(json.dumps({
    'pin_ea': interiors[0]['pins'][0].get('ea'),
    'pages': [p['anchor'] for p in plan['pages_by_zid'].get(152, [])],
    'excl_parent': sorted(list(plan['exclude_by_zid'].get(152, []))),
    'excl_int': sorted(list(plan['exclude_by_zid'].get(153, []))),
}))
`;

    const res = spawnSync('python3', ['-c', py], {
      cwd: repoRoot,
      encoding: 'utf8',
      env: { ...process.env, PYTHONPATH: repoRoot },
    });

    if (res.status !== 0) {
      throw new Error(res.stderr || res.stdout || 'plan failed');
    }

    const out = JSON.parse(res.stdout.trim());
    expect(out.pin_ea).toBe('static-518-0');
    expect(out.pages).toEqual(['static-518-0']);
    expect(out.excl_parent).toEqual([['musharna', 0]]);
    expect(out.excl_int).toEqual([['musharna', 0]]);
  });
});
