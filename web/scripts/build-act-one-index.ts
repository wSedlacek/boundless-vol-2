import { writeFileSync } from 'node:fs';
import { buildActOneIndex } from './lib/act-one-index';

writeFileSync(new URL('../src/lib/act-one-index.json', import.meta.url), JSON.stringify(buildActOneIndex()) + '\n');
