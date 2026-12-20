"""The xBRZ 2D cache belongs to a screen, survives the engines changing
screens, and a picture published another way can't leave old strips behind.

IMG_0807 (2026-12-18): after a battle where Pokemon were switched, the field
showed the battle's text box and HUD in cut-off, flickering strips. The cache
was per engine and sized for the engine's screen, so the engines changing
screens freed and remade 3.4 MB of it; on a nearly full heap that failed, the
upper screen's pictures went through publish_whole (tiled 1:1 into the 2x
textures), and the layer sets kept their xBRZ tags, so later pictures skipped
"unchanged" strips that held old pixels.
"""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
REL = Path('port/game/resident/port_compose_pica.c')


def patched_source() -> str:
    patch = next((ROOT / 'patches/port').glob('0009-*'))
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        path = folder / REL
        path.parent.mkdir(parents=True)
        path.write_bytes((ROOT / '3ds_port/game/resident/port_compose_pica.c').read_bytes())
        subprocess.run(['git', 'apply', '--include=' + str(REL), str(patch)], cwd=folder, check=True)
        return path.read_text()


def function(source: str, signature: str) -> str:
    start = source.index(signature)
    end = source.index('\n}\n', start)
    return source[start:end]


class XbrzScreenCacheTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = patched_source()

    def test_cache_is_indexed_by_screen_never_by_engine(self):
        src = self.source
        self.assertNotIn('sXbrz2d[e]', src)
        self.assertNotIn('lastScreen', src)
        self.assertIn('Xbrz2dCache *st = &sXbrz2d[si];', function(src, 'static int publish_xbrz_locked('))
        self.assertIn('Xbrz2dCache *st = &sXbrz2d[s];', function(src, 'static int xbrz_ready_locked(int e, int s)\n{'))
        self.assertIn('Xbrz2dCache *st = &sXbrz2d[s];', function(src, 'int NitroPort_ComposeXbrzStep('))
        # (each screen at its own textures' size: remade only when that changes)
        ensure = function(src, 'static int xbrz2d_ensure(int s, int texW, int needOver)')
        self.assertIn('if (st->cachedTexW != texW) {\n        xbrz2d_free_screen(s);', ensure)

    def test_both_drawers_take_the_screens_lock(self):
        src = self.source
        wrapper = function(src, 'static int publish_xbrz(int e,')
        self.assertRegex(wrapper, r'LightLock_Lock\(&sXbrzLock\[si\]\);\s*ok = publish_xbrz_locked\(')
        self.assertIn('LightLock_Unlock(&sXbrzLock[si]);', wrapper)
        ready = function(src, 'int NitroPort_ComposeXbrzReady(')
        self.assertRegex(ready, r'LightLock_Lock\(&sXbrzLock\[s\]\);\s*ready = xbrz_ready_locked\(e, s\);')
        step = function(src, 'int NitroPort_ComposeXbrzStep(')
        # every return after the lock unlocks first; the publish runs unlocked
        # (publish_xbrz takes the lock itself: LightLock isn't recursive)
        locked = step[step.index('LightLock_Lock(&sXbrzLock[s]);'):]
        self.assertEqual(locked.count('return'), locked.count('LightLock_Unlock(&sXbrzLock[s]);'))
        self.assertTrue(locked.rstrip().endswith('return compose_publish_impl(engine, screen, 1) > 0 ? 1 : 0;'))
        self.assertIn('LightLock_Init(&sXbrzLock[0]);', src)
        self.assertIn('LightLock_Init(&sXbrzLock[1]);', src)

    def test_upgrades_wait_for_the_engine_the_cache_holds(self):
        src = self.source
        self.assertIn('if (st->lastEngine != e) {', function(src, 'static int xbrz_ready_locked(int e, int s)\n{'))
        self.assertIn('if (st->lastEngine != e) {', function(src, 'int NitroPort_ComposeXbrzStep('))
        self.assertIn('st->lastEngine = e;', function(src, 'static int publish_xbrz_locked('))

    def test_dirty_ranges_count_only_for_the_engine_that_drew_them(self):
        body = function(self.source, 'static int publish_xbrz_locked(')
        for layer, rows in (('under', 'h'), ('over', 'overRows')):
            pattern = (rf'int useDirtyRange = \(!fullRedraw && st->{layer}Valid && st->{layer}DrawEngine == e &&\s*'
                       rf'st->{layer}DrawGen \+ 1u == drawGen && dLo >= 0 && dHi <= {rows}\);')
            self.assertRegex(body, pattern)
            self.assertRegex(body, rf'st->{layer}DrawGen = drawGen;\s*st->{layer}DrawEngine = \(int8_t\)e;')

    def test_no_memory_for_the_front_layers_cache_keeps_the_xbrz_path(self):
        src = self.source
        ensure = function(src, 'static int xbrz2d_ensure(int s, int texW, int needOver)')
        tail = ensure[ensure.index('if (needOver && !st->cachedOver) {'):]
        failed = tail[tail.index('if (!st->cachedOver) {'):tail.index('memset(st->cachedOver')]
        self.assertIn('return 1;', failed)
        self.assertNotIn('return 0;', failed)
        # (without it every use of a cached strip checks it's there)
        uses = re.findall(r'(\S+) st->overCachedGen\[(?:s|edgeTr)\] == st->overGen\[(?:s|edgeTr)\]', src)
        self.assertEqual(len(uses), 4)
        for prefix in uses:
            self.assertEqual(prefix, '&&')
        self.assertEqual(len(re.findall(r'st->cachedOver && st->overCachedGen\[(?:s|edgeTr)\] == st->overGen', src)), 4)
        self.assertIn('!st->cachedOver) {\n        return 0;', function(src, 'static int xbrz2d_upgrade_over_strip('))

    def test_the_whole_way_fills_the_2x_textures_at_2x(self):
        body = function(self.source, 'static void publish_whole(')
        under = body[:body.index('if (l->has3d)')]
        self.assertRegex(under, r'if \(texScale == 2 && \(sConfig\.filter == COMPOSE_FILTER_SCALE2X \|\| '
                                r'sConfig\.filter == COMPOSE_FILTER_XBRZ\)\) \{\s*NitroPort_Scale2xTiled16\(')
        self.assertRegex(under, r'\} else if \(texScale == 2\) \{\s*NitroPort_Double2xTiled16\(')
        # 1:1 only when the textures are 1 texel a pixel
        self.assertRegex(under, r'\} else \{\s*NitroPort_Tile16\(c16, w, h, set->under, scr->texW\);\s*'
                                r'if \(texScale == 1\)')
        over = body[body.index('if (l->has3d)'):]
        self.assertRegex(over, r'if \(texScale == 2 &&\s*\(sConfig\.filter == COMPOSE_FILTER_SCALE2X \|\| '
                               r'sConfig\.filter == COMPOSE_FILTER_XBRZ\)\) \{\s*NitroPort_Scale2xTiled32\(')
        self.assertRegex(over, r'\} else if \(texScale == 2\) \{\s*NitroPort_Double2xTiled32\(')

    def test_a_set_written_another_way_loses_its_xbrz_tags(self):
        body = function(self.source, 'static int compose_publish_impl(')
        self.assertRegex(body, r'publish_xbrz\(e, l, scr, set, w, h, upgradeOnly\)\) \{\s*/\*[^*]*\*/\s*viaXbrz = 1;')
        self.assertRegex(body, r'(?s)if \(!l->displayOff && !viaXbrz\) \{\s*(/\*.*?\*/\s*)?'
                               r'set->xbrzUnderValid = 0;\s*set->xbrzOverValid = 0;')
        # (after every other way a set is written)
        self.assertLess(body.index('publish_whole(e, l, scr, set, w, h, texScale);'),
                        body.index('if (!l->displayOff && !viaXbrz) {'))
        self.assertLess(body.index('NitroPort_PublishDoubledOver('), body.index('if (!l->displayOff && !viaXbrz) {'))


if __name__ == '__main__':
    unittest.main()
