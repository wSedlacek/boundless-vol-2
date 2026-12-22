// Vite, pack and native plugins report diagnostics through different streams.
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { stripVTControlCharacters } from 'node:util';
import { overBudget } from './lib/bundle-budget';

const target = process.argv[2];
if (target !== 'build' && target !== 'pack') {
  throw new Error('Expected build or pack');
}

if (target === 'build' && existsSync('src/sw.ts')) {
  const swResult = spawnSync(
    'bun',
    ['build', '--no-bundle', 'src/sw.ts', '--outfile', 'public/sw.js', '--target', 'browser'],
    {
      encoding: 'utf8',
      maxBuffer: 16 * 1024 * 1024,
    },
  );
  if (swResult.error) {
    throw swResult.error;
  }
  process.stdout.write(swResult.stdout);
  process.stderr.write(swResult.stderr);
  if (swResult.status !== 0) {
    process.exit(swResult.status ?? 1);
  }
  const fmtResult = spawnSync('vp', ['fmt', 'public/sw.js'], {
    encoding: 'utf8',
    maxBuffer: 4 * 1024 * 1024,
  });
  if (fmtResult.error) {
    throw fmtResult.error;
  }
  if (fmtResult.status !== 0) {
    process.stdout.write(fmtResult.stdout);
    process.stderr.write(fmtResult.stderr);
    process.exit(fmtResult.status ?? 1);
  }
}

const result = spawnSync('vp', [target, ...process.argv.slice(3)], { encoding: 'utf8', maxBuffer: 16 * 1024 * 1024 });
if (result.error) {
  throw result.error;
}
process.stdout.write(result.stdout);
process.stderr.write(result.stderr);
// Match genuine Vite/Rollup/Rolldown/CSS/Svelte warnings without false-failing on
// benign `[INFO]` lines or asset filenames containing the word "warning".
const WARNING_RE =
  /\(!\)|(?:\s|^)warn(?:ing)?:\s|\w+Warning:|⚠|▲|^\s*\[(?:WARN(?:ING)?|[A-Z0-9_]*WARNING[A-Z0-9_]*|CIRCULAR_DEPENDENCY|EVAL|THIS_IS_UNDEFINED|UNUSED_EXTERNAL_IMPORT|SOURCEMAP_ERROR|EMPTY_BUNDLE|MISSING_EXPORT|UNRESOLVED_IMPORT|INVALID_ANNOTATION|MIXED_EXPORTS|INEFFECTIVE_DYNAMIC_IMPORT|MISSING_GLOBAL_NAME)\]|possible Vite plugin ordering conflicts/imu;

if (result.status !== 0) {
  process.exitCode = result.status ?? 1;
} else if (WARNING_RE.test(stripVTControlCharacters(result.stdout + result.stderr))) {
  throw new Error('Build emitted warnings. Resolve the diagnostics above.');
}

if (target === 'build' && !process.exitCode) {
  const over = overBudget('dist');
  if (over.length > 0) {
    throw new Error('First load is over budget.\n' + over.join('\n'));
  }
}
