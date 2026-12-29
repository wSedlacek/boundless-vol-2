import { mkdir, writeFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { RELAY_URL } from '../../../../web/src/lib/relay';

const args = Bun.argv.slice(2);
const download = args[0] === '--attachments';
if (download) args.shift();
const [raw, ...extra] = args;
const id = Number(raw);
if (extra.length || ((download || raw !== undefined) && (!Number.isSafeInteger(id) || id < 1))) {
  console.error('Usage: bun pull.ts [before-id] | --attachments report-id');
  process.exit(1);
}
const localToken = Bun.file(`${homedir()}/.config/pokemon-unwritten/bug-reports-token`);
const token = Bun.env.BUG_REPORTS_TOKEN?.trim() || ((await localToken.exists()) && (await localToken.text()).trim());
if (!token) {
  console.error('Set BUG_REPORTS_TOKEN or configure ~/.config/pokemon-unwritten/bug-reports-token.');
  process.exit(1);
}

async function get(params: Record<string, string>) {
  const url = new URL('/api/v1/bug-reports', RELAY_URL);
  url.search = new URLSearchParams(params).toString();
  const response = await fetch(url, {
    headers: { Authorization: `Bearer ${token}` },
    redirect: 'error',
    signal: AbortSignal.timeout(60000),
  });
  if (!response.ok) {
    console.error(`Report retrieval failed (HTTP ${response.status}).`);
    process.exit(1);
  }
  return response;
}

const page = await get(raw ? { before: String(download ? id + 1 : id) } : {});
const reports: unknown = await page.json();
if (!Array.isArray(reports)) throw new Error('Unexpected inbox response');
if (!download) {
  console.log(JSON.stringify(reports, null, 2));
} else {
  const report = reports.find((row) => row.id === id);
  if (!report) throw new Error('Report not found');
  const dir = `build/bug-reports/${id}`;
  const files = {
    screenshot: 'screenshot.jpg',
    telemetry: report.telemetry_format === 'otel.bin' ? 'telemetry.otel.bin' : 'telemetry.txt',
  };
  if (!report.screenshot_bytes && !report.telemetry_bytes) console.log('No attachments.');
  for (const [kind, name] of Object.entries(files)) {
    const size = report[kind + '_bytes'];
    if (!size) continue;
    const response = await get({ id: String(id), file: kind });
    const data = new Uint8Array(await response.arrayBuffer());
    if (data.length !== size) throw new Error('Unexpected attachment size');
    await mkdir(dir, { recursive: true, mode: 0o700 });
    await writeFile(`${dir}/${name}`, data, { mode: 0o600 });
    console.log(`${dir}/${name}`);
  }
}
