import { describe, expect, test } from 'bun:test';
import { classifyDroppedFile, classifyDroppedFiles } from '../src/lib/drop-router';

describe('drop-router file classification', () => {
  test('classifies save, NDS ROM, patch, and unknown filenames case-insensitively', () => {
    expect(classifyDroppedFile({ name: 'boundless_black2_enhanced.sav' })).toBe('save');
    expect(classifyDroppedFile({ name: 'Pokemon_B2.DSV' })).toBe('save');
    expect(classifyDroppedFile({ name: 'retroarch.srm' })).toBe('save');

    expect(classifyDroppedFile({ name: 'Pokemon - Black Version 2 (USA, Europe).nds' })).toBe('rom');
    expect(classifyDroppedFile({ name: 'ROM.NDS' })).toBe('rom');
    expect(classifyDroppedFile({ name: 'title.srl' })).toBe('rom');

    expect(classifyDroppedFile({ name: 'boundless-b2.vcdiff.gz' })).toBe('patch');
    expect(classifyDroppedFile({ name: 'redux.xdelta' })).toBe('patch');
    expect(classifyDroppedFile({ name: 'redux.xdelta.gz' })).toBe('patch');
    expect(classifyDroppedFile({ name: 'custom.patch' })).toBe('patch');

    expect(classifyDroppedFile({ name: 'readme.txt' })).toBe('unknown');
    expect(classifyDroppedFile({ name: '' })).toBe('unknown');
    expect(classifyDroppedFile(null)).toBe('unknown');
  });

  test('routes multi-file drops cleanly (.sav + .nds + .vcdiff.gz)', () => {
    const res = classifyDroppedFiles([
      { name: 'notes.txt' },
      { name: 'save.sav' },
      { name: 'Pokemon Black 2.nds' },
      { name: 'bb2-redux.vcdiff.gz' },
    ]);

    expect(res.saveFile?.name).toBe('save.sav');
    expect(res.romFile?.name).toBe('Pokemon Black 2.nds');
    expect(res.patchFile?.name).toBe('bb2-redux.vcdiff.gz');
    expect(res.unknownFiles.map((f) => f.name)).toEqual(['notes.txt']);
  });
});
