// Enforce zero lint warnings and zero lint errors. Any diagnostic fails CI.
import { spawnSync } from 'node:child_process';

interface LintDiagnostic {
  readonly code?: string;
  readonly filename?: string;
  readonly labels?: ReadonlyArray<{ readonly span?: { readonly line?: number; readonly column?: number } }>;
  readonly message?: string;
  readonly severity?: string;
}

interface LintReport {
  readonly diagnostics: ReadonlyArray<LintDiagnostic>;
}

const result = spawnSync('effect-tsgo', ['--tsrs-lint', 'vp', 'lint', '--format=json'], {
  encoding: 'utf8',
  maxBuffer: 64 * 1024 * 1024,
  stdio: ['ignore', 'pipe', 'pipe'],
});

if (result.error) {
  throw result.error;
}

const report = result.stdout.trim();
const jsonStart = report.indexOf('{');

if (jsonStart < 0) {
  throw new Error(result.stderr || report || 'Missing Vite+ lint report');
}

const { diagnostics } = JSON.parse(report.slice(jsonStart)) as LintReport;
const warnings: string[] = [];
const errors: string[] = [];

for (const { code, filename, labels, message, severity } of diagnostics) {
  const location = labels?.[0]?.span;
  const description = `${filename ?? ''}:${location?.line}:${location?.column} ${code ?? ''} ${message ?? ''}`;

  if (severity === 'error') {
    errors.push(description);
  } else {
    warnings.push(description);
  }
}

console.log(`Vite+ reported ${diagnostics.length} diagnostics (0 allowed).`);

if (warnings.length > 0) {
  console.error(`Found ${warnings.length} lint warning(s); policy is zero warnings:`);

  for (const line of warnings.slice(0, 40)) {
    console.error(line);
  }

  if (warnings.length > 40) {
    console.error(`…and ${warnings.length - 40} more`);
  }
}

if (errors.length > 0) {
  console.error(`Found ${errors.length} lint error(s):`);

  for (const line of errors.slice(0, 40)) {
    console.error(line);
  }

  if (errors.length > 40) {
    console.error(`…and ${errors.length - 40} more`);
  }
}

if (warnings.length > 0 || errors.length > 0 || result.status !== 0) {
  process.exitCode = 1;
}
