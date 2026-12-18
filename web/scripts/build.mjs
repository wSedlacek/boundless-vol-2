// Vite, pack and native plugins report diagnostics through different streams.
import { spawnSync } from 'node:child_process';
import { stripVTControlCharacters } from 'node:util';

const target = process.argv[2];
if (target !== 'build' && target !== 'pack') {
  throw new Error('Expected build or pack');
}
const result = spawnSync('vp', [target, ...process.argv.slice(3)], { encoding: 'utf8', maxBuffer: 16 * 1024 * 1024 });
if (result.error) {
  throw result.error;
}
process.stdout.write(result.stdout);
process.stderr.write(result.stderr);
if (result.status !== 0) {
  process.exitCode = result.status ?? 1;
} else if (
  /\(!\)|\bwarn(?:ing)?\b|\w+Warning:|⚠|▲|^\s*\[[A-Z][A-Z_]+\]|possible Vite plugin ordering conflicts/imu.test(
    stripVTControlCharacters(result.stdout + result.stderr),
  )
) {
  throw new Error('Build emitted warnings. Resolve the diagnostics above.');
}
