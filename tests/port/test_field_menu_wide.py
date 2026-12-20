from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / 'patches/pokebw2/0005-wide-field-menus-dialogue-and-banners.patch'
PORT_RENDER2D = ROOT / 'patches/port/0003-nitro-2d-renderer-and-upscaling.patch'
PORT_RUNTIME = ROOT / 'patches/port/0008-resident-3ds-runtime-and-threading.patch'
PORT_COMPOSE = ROOT / 'patches/port/0009-resident-pica200-compositor-and-3d.patch'


class FieldMenuWideTests(unittest.TestCase):
    def test_native_lower_canvas_avoids_256_stretch(self):
        r2d = PORT_RENDER2D.read_text()
        rt = PORT_RUNTIME.read_text()
        compose = PORT_COMPOSE.read_text()
        self.assertIn('split.width = 256 + 2 * 32', rt)
        self.assertIn('split.objsInDs = 1', rt)
        self.assertIn('e->objsInDs = 0', r2d)
        self.assertIn('int clipDs = e->objsInDs && !obj->allowWide', r2d)
        self.assertIn('touch.px * 4 / 5', rt)
        self.assertIn('int canvasW = s == 0 && config->wide ? CANVAS_MAX : DS_W;', compose)

    def test_field_menu_touch_uses_full_width_points(self):
        patch = PATCH.read_text()
        self.assertIn('FieldMenu_StepScroll60', patch)
        self.assertNotIn('FieldQuickMenu_On', patch)
        # u8 TouchRect edges must not be used for the widened return button.
        self.assertNotIn('rects[6].left = (u8)(0xe0 + wide)', patch)
        self.assertNotIn('rects[6].right = (u8)(0xf8 + wide)', patch)

    def test_native_lower_clip_keeps_256_maps_from_wrapping(self):
        rt = PORT_RUNTIME.read_text()
        self.assertIn('memset(split.clip, 1, sizeof(split.clip))', rt)
