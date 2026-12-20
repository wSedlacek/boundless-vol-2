"""Host tests for the default QWERTY keyboard feature (patches/pokebw2/0002)."""
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]

from prepare_project import PATCHES, apply_patch, load_compat_manifest  # noqa: E402
from tools.workspace import resolve_upstream_dir  # noqa: E402

PATCH_REL = 'patches/pokebw2/0002-game-core-runtime-save-and-qol.patch'
PATCH = ROOT / PATCH_REL
TARGET_FILES = (
    'include/app/name_input/name_input_setup.h',
    'src/app/name_input/name_input.c',
    'src/system/save_data/save_data_trainer_game_info.c',
)


class DefaultQwertyKeyboardTests(unittest.TestCase):
    def test_patch_is_registered_in_prepare_project(self):
        self.assertIn(PATCH_REL, PATCHES)
        self.assertTrue(PATCH.is_file())

    def test_patch_applies_cleanly_and_defaults_to_qwerty(self):
        lock = json.loads((ROOT / 'upstream.lock').read_text())
        commit = lock['sources']['pokebw2']['commit']
        with tempfile.TemporaryDirectory() as temporary:
            tree = Path(temporary) / 'src'
            tree.mkdir()
            with tempfile.TemporaryFile() as archive:
                subprocess.run(
                    ['git', '-C', str(resolve_upstream_dir('pokebw2')), 'archive', commit, *TARGET_FILES],
                    stdout=archive,
                    check=True,
                )
                archive.seek(0)
                with tarfile.open(fileobj=archive, mode='r:') as tf:
                    tf.extractall(tree, filter='data')

            for target in TARGET_FILES:
                apply_patch(tree, PATCH, include=target)

            setup_h = (tree / 'include/app/name_input/name_input_setup.h').read_text()
            self.assertIn('#define NAME_INPUT_KEYBOARD_TYPE_QWERTY 3', setup_h)

            name_input_c = (tree / 'src/app/name_input/name_input.c').read_text()
            self.assertIn('_Static_assert(KEYBOARD_TYPE_QWERTY == NAME_INPUT_KEYBOARD_TYPE_QWERTY,', name_input_c)

            proc_init = name_input_c.split(
                'BOOL NameEntry_ProcInit(GameProc *proc, u32 *state, void *arg, void *unused) {', 1
            )[1].split('BOOL NameEntry_ProcExit(', 1)[0]
            self.assertIn('int keyboardType = KEYBOARD_TYPE_QWERTY;', proc_init)
            self.assertIn('if (param->mode == NAME_ENTRY_GAME_SYNC_ID) {', proc_init)
            self.assertIn('keyboardType = KEYBOARD_TYPE_UPPERCASE;', proc_init)
            # Every keyboard opens on QWERTY: the port never restores the layout last used (vanilla still does)
            port_init = proc_init.split('#if defined(SDK_PORT_3DS)\n    // Every keyboard opens on QWERTY', 1)[1]
            port_init = port_init.split('#else', 1)[0]
            self.assertNotIn('TrainerGameInfo_GetKeyboardType', port_init)
            self.assertIn('keyboardType = TrainerGameInfo_GetKeyboardType(param->gameInfo, slot);', proc_init)

            tgi_c = (tree / 'src/system/save_data/save_data_trainer_game_info.c').read_text()
            clear_fn = tgi_c.split(
                'static void TrainerGameInfo_ClearKeyboardTypes(TrainerGameInfoSave *info) {', 1
            )[1].split('}', 1)[0]
            self.assertIn(
                'MI_CpuFill8(info->keyboardTypes, NAME_INPUT_KEYBOARD_TYPE_QWERTY, TRAINER_GAME_INFO_KEYBOARD_COUNT);',
                clear_fn,
            )
            self.assertIn(
                'MI_CpuFill8(info->keyboardTypes, 0, TRAINER_GAME_INFO_KEYBOARD_COUNT);',
                clear_fn,
            )

    def test_zero_overlap_with_other_pokebw2_and_boundless_patches(self):
        compat = load_compat_manifest('boundless-b2')
        other_patches = [p for p in PATCHES if p.startswith('patches/pokebw2/') and p != PATCH_REL]
        other_patches.extend(compat['patches'])
        for rel in other_patches:
            text = (ROOT / rel).read_text()
            for target in TARGET_FILES:
                self.assertNotIn(f'diff --git a/{target} b/{target}', text, msg=f'{rel} overlaps {target}')


if __name__ == '__main__':
    unittest.main()
