import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { closeNativeDialog, isNativeDialogOpen, openNativeDialog } from '../src/lib/native-dialog';
import { readProfileEngineSource } from './fixtures';

describe('native dialog helpers', () => {
  test('opens and closes dialog-like elements via showModal/close', () => {
    const dlg = {
      open: false,
      showModal() {
        this.open = true;
      },
      close() {
        this.open = false;
      },
      setAttribute() {},
      removeAttribute() {},
    };

    expect(isNativeDialogOpen(dlg)).toBe(false);

    openNativeDialog(dlg);

    expect(dlg.open).toBe(true);
    expect(isNativeDialogOpen(dlg)).toBe(true);

    closeNativeDialog(dlg);

    expect(dlg.open).toBe(false);
    expect(isNativeDialogOpen(dlg)).toBe(false);
  });

  test('falls back to hidden for non-dialog elements', () => {
    const el = { hidden: true } as HTMLElement;
    openNativeDialog(el);

    expect(el.hidden).toBe(false);
    expect(isNativeDialogOpen(el)).toBe(true);

    closeNativeDialog(el);

    expect(el.hidden).toBe(true);
  });

  test('no-ops on nullish values', () => {
    expect(() => {
      openNativeDialog(null);
    }).not.toThrow();
    expect(() => {
      closeNativeDialog(undefined);
    }).not.toThrow();
    expect(isNativeDialogOpen(null)).toBe(false);
  });

  test('profile overlays are native dialogs with glass ::backdrop styling', () => {
    const tools = readFileSync(resolve(import.meta.dirname, '../src/components/ProfileTools.svelte'), 'utf8');

    const dialog = readFileSync(
      resolve(import.meta.dirname, '../src/lib/components/layout/ActionDialog.svelte'),
      'utf8',
    );
    expect(tools.match(/<ActionDialog\b/g)).toHaveLength(4);
    expect(dialog).toContain('<DialogShell');
    expect(dialog).toContain('{onDismiss}');
    const shell = readFileSync(resolve(import.meta.dirname, '../src/lib/components/layout/DialogShell.svelte'), 'utf8');
    expect(shell).toContain('<dialog');
    expect(shell).toContain('oncancel=');
    expect(shell).toContain('event.target === event.currentTarget');
    expect(tools).toContain('id="pf-share-modal"');
    expect(tools).toContain('id="uc-cfg-modal"');
    expect(tools).toContain('id="uc-profile-modal"');
    expect(tools).toContain('id="ls-qr-modal"');
    expect(dialog).toContain('class="qr-modal"');
    expect(dialog).not.toContain('qr-modal-backdrop');
    expect(tools).not.toContain('qr-modal-backdrop');

    const base = readFileSync(resolve(import.meta.dirname, '../tailwind/base-topbar.ts'), 'utf8');

    expect(base).toContain('dialog.qr-modal::backdrop');
    expect(base).toContain('backdrop-filter:blur(14px)');
    expect(base).toContain('prefers-reduced-motion: reduce');

    const engine = readProfileEngineSource();

    expect(engine).toContain('openNativeDialog');
    expect(engine).toContain('closeNativeDialog');
  });
});
