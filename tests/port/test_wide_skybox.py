from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / 'patches/pokebw2/0005-wide-field-menus-dialogue-and-banners.patch'


class WideSkyboxTests(unittest.TestCase):
    def test_aspertia_lookout_skybox_and_backdrop_scale_in_widescreen(self):
        patch = PATCH.read_text(encoding='utf-8')
        self.assertIn('diff --git a/src/field/map/map_g3d_map.c b/src/field/map/map_g3d_map.c', patch)
        self.assertIn('FieldChunk_WideBackdropShpCallback', patch)
        self.assertIn('FieldProp_GetWideBackdropScale', patch)
        self.assertIn('"c12_sky_1"', patch)
        self.assertIn('"C12_sky02_1"', patch)
        for mat in ('"C12_yama001"', '"C12_yama002"', '"C12_yama003"', '"C12_yama004"', '"c12_air"'):
            self.assertIn(mat, patch)
        # Scaling must only happen in widescreen (NitroPort_WideScreenExtra() > 0)
        # and leave the normal/vector matrix untouched via GX_MTXMODE_POSITION.
        self.assertIn('NitroPort_WideScreenExtra()', patch)
        self.assertIn('GX_MTXMODE_POSITION', patch)

    def test_weather_3d_billboard_expands_for_widescreen(self):
        patch = PATCH.read_text(encoding='utf-8')
        self.assertIn('diff --git a/src/field/weather/weather_3d_bg.c b/src/field/weather/weather_3d_bg.c', patch)
        self.assertIn('(256 + 2 * wideExtra)', patch)
        self.assertIn('quad->texU0 = u - (wideExtra << FX32_SHIFT);', patch)
        self.assertIn('quad->texU1 = u + ((bg->width + wideExtra) << FX32_SHIFT);', patch)


if __name__ == '__main__':
    unittest.main()
