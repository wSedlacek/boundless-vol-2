import { warpAngle, warpLabel } from '../src/lib/warp-label';
import { describe, expect, it } from 'bun:test';
import { spawnSync } from 'node:child_process';
import path from 'node:path';

const repoRoot = path.resolve(import.meta.dirname, '../..');

describe('split-route warp landings', () => {
  it('documents Virbank Gate → Route 20 East and peer adjacencies in build_full_guide', () => {
    const src = spawnSync(
      'python3',
      [
        '-c',
        `
from pathlib import Path
text = Path('tools/guide/build_full_guide.py').read_text()
assert '447: 44602' in text  # Virbank Gate → Route 20 East
assert '448: 44602' in text  # Virbank City → Route 20 East
assert '51: 32601' in text   # Castelia Gate → Route 4 South
assert '517: 44603' in text  # Cave of Being → Route 20 South
assert '376: 37402' in text  # Abundant Shrine → Route 14 plateau
assert 'list(maps_manifest) + list(interior_manifest)' in text
print('ok')
`,
      ],
      { cwd: repoRoot, encoding: 'utf8' },
    );

    expect(src.status).toBe(0);
    expect(src.stdout.trim()).toBe('ok');
  });
});

describe('warp marker labels', () => {
  it('keeps the route half without the walkthrough instructions', () => {
    const sep = String.fromCharCode(0x20_14);
    expect(warpLabel(`→ Route 20 ${sep} East (Past Hiker Jerome to Virbank City)`)).toBe('→ Route 20 East');
    expect(warpLabel(`← Exit (Route 4 ${sep} South (Before Crustle Roadblock))`)).toBe('← Route 4 South');
    expect(warpLabel(`↓ Route 14 ${sep} Lower Bridges & Trails`)).toBe('↓ Route 14 Lower');
    expect(warpLabel(`→ Route 20 ${sep} South Riverbank & Cave of Being (Surf Detour)`)).toBe('→ Route 20 South');
  });
  it('keeps floors and distinct cave branches', () => {
    expect(warpLabel('← Exit (Olivine Lighthouse (1F))')).toBe('← Olivine Lighthouse (1F)');
    expect(warpLabel('→ Grove Trail (B)')).toBe('→ Grove Trail (B)');
  });
});

describe('warp direction', () => {
  it('points opposite ways at paired gate exits and split routes', () => {
    expect(warpAngle(19.57, 55.2)).toBe(180);
    expect(warpAngle(80.47, 55.2)).toBe(0);
    expect(warpAngle(77.3, 6)).toBe(-90);
    expect(warpAngle(77.3, 96.5)).toBe(90);
  });

  it('keeps Route 1 exits pointing along the path even near the right edge', () => {
    expect(warpAngle(88.48, 3.76, '↑ Accumula Town')).toBe(-90);
    expect(warpAngle(85.21, 71.51, '↓ Nuvema Town')).toBe(90);
    expect(warpAngle(19.57, 55.2, '→ Exit')).toBe(180);
  });
});
