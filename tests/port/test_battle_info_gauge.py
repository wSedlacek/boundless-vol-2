"""Exercise the Boundless type icon's nameplate lookup during a trainer switch."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class BattleInfoGaugeTests(unittest.TestCase):
    def test_new_name_sprite_precedes_visibility_flag(self):
        patch = next((ROOT / 'compat/boundless-b2/patches').glob('0007-*')).read_text()
        start = patch.index('+BOOL BB2_BattleViewGauge_GetSlotInfo(')
        lookup = patch[start:patch.index('\n+}', start) + 3].replace('+', '', 1).replace('\n+', '\n')
        code = """
#include <assert.h>
#include <stddef.h>
typedef int BOOL, CellActor;
enum { FALSE, TRUE };
typedef struct {
    struct {
        CellActor *nameActor;
        struct { BOOL shown, visible; } mon;
    } entries[8];
} BattleViewGauge;
""" + lookup + """
int main(void) {
    BattleViewGauge gauge = {0};
    CellActor name = 1, *actor = NULL;
    gauge.entries[1].nameActor = &name;
    assert(!BB2_BattleViewGauge_GetSlotInfo(&gauge, 1, &actor));
    gauge.entries[1].mon.shown = TRUE;  /* first slide frame after the mon reset */
    assert(BB2_BattleViewGauge_GetSlotInfo(&gauge, 1, &actor) && actor == &name);
    gauge.entries[1].mon.visible = TRUE;
    assert(BB2_BattleViewGauge_GetSlotInfo(&gauge, 1, &actor) && actor == &name);
    gauge.entries[1].mon.shown = FALSE;
    assert(!BB2_BattleViewGauge_GetSlotInfo(&gauge, 1, &actor));
}
"""
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / 'gauge'
            subprocess.run(['cc', '-std=c11', '-Wall', '-Werror', '-x', 'c', '-', '-o', str(exe)],
                           input=code, text=True, check=True)
            subprocess.run([str(exe)], check=True)
