from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / 'patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch'
PREPARE = ROOT / 'tools/port/prepare_project.py'


class IntroMessageWideTests(unittest.TestCase):
    def test_intro_message_wide_window_lifecycle(self):
        p = PATCH.read_text()
        self.assertIn('intro_message.c', p)
        self.assertIn('NitroPort_WindowAdded(window, 1, 1, 19, 30, 4);', p)
        self.assertIn('NitroPort_WindowFramed(window, 3);', p)
        self.assertIn('NitroPort_WindowRemoved(msg->window);', p)
        self.assertIn('SDK_PORT_3DS', p)

    def test_wired_in_prepare(self):
        text = PREPARE.read_text()
        self.assertIn("patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch", text)
        self.assertLess(text.index("patches/pokebw2/0003-wide-layout-header-and-options-menu.patch"),
                        text.index("patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch"))
