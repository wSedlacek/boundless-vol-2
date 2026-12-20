"""Exercise the production brightness resolver for cut-in and field-dialogue white fades."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path('port/game/resident/port_compose_pica.c')


class ItemReceiveBrightnessTests(unittest.TestCase):
    def test_completed_white_fade_cannot_blank_a_newer_field_picture(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            target = tree / SOURCE
            target.parent.mkdir(parents=True)
            shutil.copy2(ROOT / '3ds_port/game/resident/port_compose_pica.c', target)
            subprocess.run([
                'git', 'apply', '--include=' + str(SOURCE),
                str(ROOT / 'patches/port/0009-resident-pica200-compositor-and-3d.patch'),
            ], cwd=tree, check=True, capture_output=True)
            src = target.read_text()
            start = src.index('static int master_brightness_v32(')
            end = src.index('\nstatic void master_brightness_of(', start)
            resolver = src[start:end]
            start = src.index('static int picture_of_frame(')
            end = src.index('\n}', start) + 2
            picture = src[start:end]
            driver = tree / 'brightness.c'
            driver.write_text(r'''
#include <assert.h>
#include <stdint.h>
#include <stddef.h>
typedef struct { unsigned masterBright; uint32_t stamp; int gpuCircle; } ComposeLayers;
typedef struct { uint32_t swap_seq, stamp; } NitroGx3dScene;
static int noteA, noteB, interpolate, known = 1;
static uint32_t noteAt;
static int bright_of(uint32_t seq, uint32_t stamp, int *v, uint32_t *at, int *kind) {
    (void)stamp;
    *v = seq == 1 ? noteA : noteB;
    *at = seq == 1 ? noteAt : noteAt - 1;
    *kind = 0;
    return known;
}
static int frame_before(const NitroGx3dScene *scene, uint32_t *seq, uint32_t *stamp) {
    (void)scene; *seq = 2; *stamp = noteAt - 1; return interpolate;
}
''' + picture + '\n' + resolver + r'''
int main(void) {
    ComposeLayers field = {0, 101, 0};
    NitroGx3dScene scene = {1, 100};
    noteAt = 100; noteA = 16;
    /* The cut-in has finished: a later field picture must stay visible,
       even if the last 3D scene's note still says full white. */
    assert(master_brightness_v32(&field, &scene) == 0);
    field.stamp = 102;
    assert(master_brightness_v32(&field, &scene) == 0);
    interpolate = 1; noteB = 16;
    assert(master_brightness_v32(&field, &scene) == 0);
    noteB = 0;
    assert(master_brightness_v32(&field, &scene) == 0);
    /* Same-stamp cleared LayerSet must not be re-blanked by a leftover white
       note (post cut-in). A newer note may still blank an older clear picture. */
    interpolate = 0; field.stamp = 100;
    assert(master_brightness_v32(&field, &scene) == 0);
    interpolate = 1; noteB = 0;
    assert(master_brightness_v32(&field, &scene) == 16);
    interpolate = 0; field.stamp = 99;
    assert(master_brightness_v32(&field, &scene) == 32);
    /* A genuinely white picture stays white; partial fades and black
       transitions keep their existing scene-aligned behavior. */
    field.stamp = 101; field.masterBright = 0x4010;
    assert(master_brightness_v32(&field, &scene) == 32);
    /* Field dialogue: partial white MASTER_BRIGHT must not be promoted to a
       full-white flash by a same-era full-white scene note. */
    field.stamp = 100; field.masterBright = 0x400c; noteA = 16;
    assert(master_brightness_v32(&field, &scene) == 24);
    field.masterBright = 0x4008; noteA = 16;
    assert(master_brightness_v32(&field, &scene) == 16);
    /* In-between frames may still blend from notes while 2D holds an endpoint. */
    interpolate = 1; noteB = 8; field.masterBright = 0x400c;
    assert(master_brightness_v32(&field, &scene) == 24);
    interpolate = 0;
    field.masterBright = 0; noteA = 8;
    assert(master_brightness_v32(&field, &scene) == 0);
    field.stamp = 99; noteA = -16;
    assert(master_brightness_v32(&field, &scene) == -32);
    field.stamp = 100;
    known = 0;
    assert(master_brightness_v32(&field, &scene) == 0);
    /* V-blank timestamps wrap. */
    known = 1; noteAt = UINT32_MAX; scene.stamp = UINT32_MAX;
    field.stamp = 0; noteA = 16;
    assert(master_brightness_v32(&field, &scene) == 0);
    return 0;
}
''')
            exe = tree / 'brightness'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', str(driver), '-o', str(exe)], check=True, capture_output=True)
            subprocess.run([str(exe)], check=True)
