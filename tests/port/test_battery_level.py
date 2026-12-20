from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import PATCHES, apply_patch


class BatteryLevelTests(unittest.TestCase):
    def test_port_pm_reports_platform_battery_level_and_low_flag(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in ('port/nitro/src/port_pm.c', 'port/nitro/src/port_platform.h'):
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / '3ds_port' / Path(relative).relative_to('port')).read_bytes())
                for name in PATCHES:
                    patch = ROOT / name
                    if f'--- a/{relative}\n' in patch.read_text():
                        apply_patch(root, patch, include=relative)

            stub_inc = root / 'stub_inc'
            stub_inc.mkdir()
            (stub_inc / 'nitro.h').write_text(
                '#ifndef STUB_NITRO_H\n'
                '#define STUB_NITRO_H\n'
                '#include <stdint.h>\n'
                'typedef uint8_t u8;\n'
                'typedef uint16_t u16;\n'
                'typedef uint32_t u32;\n'
                'typedef int BOOL;\n'
                '#define TRUE 1\n'
                '#define FALSE 0\n'
                '#define PXI_FIFO_TAG_PM 5\n'
                '#endif\n'
            )
            (stub_inc / 'nitro_port.h').write_text(
                '#ifndef STUB_NITRO_PORT_H\n'
                '#define STUB_NITRO_PORT_H\n'
                '#include <nitro.h>\n'
                'void NitroPort_Arm7Reply(int tag, u32 data, BOOL err);\n'
                'void NitroPort_Log(const char *fmt, ...);\n'
                '#endif\n'
            )

            fixture = root / 'pm_battery_fixture.c'
            fixture.write_text(
                '#include <assert.h>\n'
                '#include <stdint.h>\n'
                '#include <nitro.h>\n'
                '#include "port_platform.h"\n'
                'void NitroPort_ResetPmState(void);\n'
                'void NitroPort_HandlePm(int tag, u32 data, BOOL err);\n'
                'static uint8_t g_mock_level = 5;\n'
                'static int g_reply_count = 0;\n'
                'static int g_last_tag = -1;\n'
                'static u32 g_last_data = 0;\n'
                'static BOOL g_last_err = TRUE;\n'
                'uint8_t NitroPortPlatform_BatteryLevel(void) { return g_mock_level; }\n'
                'void NitroPort_Log(const char *fmt, ...) { (void)fmt; }\n'
                'void NitroPort_Arm7Reply(int tag, u32 data, BOOL err) {\n'
                '    g_reply_count++;\n'
                '    g_last_tag = tag;\n'
                '    g_last_data = data;\n'
                '    g_last_err = err;\n'
                '}\n'
                'static u32 read_pm_reg(u16 reg) {\n'
                '    int before = g_reply_count;\n'
                '    NitroPort_HandlePm(PXI_FIFO_TAG_PM, 0x02000000u | (0x61u << 8) | 0x0fu, FALSE);\n'
                '    NitroPort_HandlePm(PXI_FIFO_TAG_PM, 0x01000000u | (1u << 16) | reg, FALSE);\n'
                '    assert(g_reply_count == before + 1);\n'
                '    assert(g_last_tag == PXI_FIFO_TAG_PM);\n'
                '    assert(g_last_err == FALSE);\n'
                '    assert(((g_last_data >> 8) & 0x7fu) == 0x61u);\n'
                '    return g_last_data & 0xffu;\n'
                '}\n'
                'int main(void) {\n'
                '    static const uint8_t cases[][3] = {\n'
                '        { 0, 0, 1 },\n'
                '        { 1, 1, 1 },\n'
                '        { 2, 2, 1 },\n'
                '        { 3, 3, 0 },\n'
                '        { 4, 4, 0 },\n'
                '        { 5, 5, 0 },\n'
                '        { 6, 5, 0 },\n'
                '        { 255, 5, 0 },\n'
                '    };\n'
                '    NitroPort_ResetPmState();\n'
                '    for (unsigned i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {\n'
                '        g_mock_level = cases[i][0];\n'
                '        assert(read_pm_reg(1) == cases[i][1]);\n'
                '        assert(read_pm_reg(0) == cases[i][2]);\n'
                '    }\n'
                '    return 0;\n'
                '}\n'
            )

            binary = root / 'pm-battery-test'
            subprocess.run(
                ['cc', '-std=c99', '-Wall', '-Wextra', '-Werror',
                 '-I' + str(stub_inc),
                 '-I' + str(root / 'port/nitro/src'),
                 str(root / 'port/nitro/src/port_pm.c'),
                 str(fixture),
                 '-o', str(binary)],
                check=True,
            )
            subprocess.run([str(binary)], check=True)

    def test_3ds_ptmu_and_game_battery_patch_contracts(self):
        port_patch = (ROOT / 'patches/port/0002-nitro-platform-fs-os-options.patch').read_text()
        self.assertIn('NitroPortPlatform_BatteryLevel', port_patch)
        self.assertIn('ptmuInit()', port_patch)
        self.assertIn('PTMU_GetBatteryLevel(&level)', port_patch)
        self.assertIn('ptmuExit()', port_patch)

        sdk_patch = (ROOT / 'patches/pokebw2/0001-sdk-native-3ds-port.patch').read_text()
        self.assertIn('diff --git a/lib/nitro/src/spi/pm.c b/lib/nitro/src/spi/pm.c', sdk_patch)
        self.assertIn('return PMi_GetBatteryLevelCore(level);', sdk_patch)

        core_patch = (ROOT / 'patches/pokebw2/0002-game-core-runtime-save-and-qol.patch').read_text()
        self.assertIn('sLastBatteryVBlank', core_patch)
        self.assertIn('PM_GetBatteryLevel(&level)', core_patch)
        self.assertIn('diff --git a/src/system/ui/ui_info_window.c b/src/system/ui/ui_info_window.c', core_patch)
        self.assertIn('dsiBatteryLevels[sInfoWindow->batteryLevel < 6 ? sInfoWindow->batteryLevel : 5]', core_patch)

        cgear_patch = (ROOT / 'patches/pokebw2/0010-wide-trainer-card-map-and-offline-apps.patch').read_text()
        self.assertIn('diff --git a/src/app/c_gear/c_gear.c b/src/app/c_gear/c_gear.c', cgear_patch)
        self.assertIn('CGearSw_SetActorAnim(work->actors[ACTOR_BATTERY], 4);', cgear_patch)


if __name__ == '__main__':
    unittest.main()
