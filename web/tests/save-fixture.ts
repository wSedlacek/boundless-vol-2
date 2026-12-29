import path from 'node:path';

export const casteliaSavePath = path.join(
  process.env['BW2_SAVE_COLLECTION'] || path.resolve(import.meta.dirname, '../../build/save-collection'),
  'boundless-castelia-gym.sav',
);
