#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "nitro_port_options.h"

void NitroPort_Log(const char *format, ...) { (void)format; }

int main(int argc, char **argv) {
    assert(argc == 3);
    const char *mode = argv[1];
    const char *path = argv[2];

    if (strcmp(mode, "roundtrip") == 0) {
        /* Loading a missing binary file must NOT auto-create it. */
        assert(NitroPort_OptionsLoad(path) == 0);
        assert(fopen(path, "rb") == NULL);

        /* Session-only updates must not dirty settings.bin. */
        NitroPort_OptionSetSession(NITRO_OPT_ACCENT_THEME, NITRO_ACCENT_TEAL);
        assert(NitroPort_Option(NITRO_OPT_ACCENT_THEME) == NITRO_ACCENT_TEAL);
        assert(NitroPort_OptionsSave() == 1);
        assert(fopen(path, "rb") == NULL);

        /* Persistent updates write binary settings.bin atomically. */
        NitroPort_OptionSet(NITRO_OPT_SPRITE_STYLE, 1);
        NitroPort_OptionSet(NITRO_OPT_FPS_COUNTER, 1);
        NitroPort_OptionSet(NITRO_OPT_UI_THEME, 1);
        NitroPort_OptionSet(NITRO_OPT_LIVESYNC_AUTOSTART, 1);
        NitroPort_OptionSet(NITRO_OPT_AUTO_FAST_FORWARD, 1);
        NitroPort_SetGameFile("sdmc:/roms/b2.nds");
        assert(NitroPort_OptionsSave() == 1);
        return 0;
    }

    if (strcmp(mode, "verify") == 0) {
        assert(NitroPort_OptionsLoad(path) == 1);
        assert(NitroPort_Option(NITRO_OPT_SPRITE_STYLE) == 1);
        assert(NitroPort_Option(NITRO_OPT_FPS_COUNTER) == 1);
        assert(NitroPort_Option(NITRO_OPT_UI_THEME) == 1);
        assert(NitroPort_Option(NITRO_OPT_LIVESYNC_AUTOSTART) == 1);
        assert(NitroPort_Option(NITRO_OPT_AUTO_FAST_FORWARD) == 1);
        assert(strcmp(NitroPort_GameFile(), "sdmc:/roms/b2.nds") == 0);
        return 0;
    }

    if (strcmp(mode, "corrupt") == 0) {
        /* Corrupted binary CRC must be rejected safely and keep defaults. */
        assert(NitroPort_OptionsLoad(path) == 0);
        assert(NitroPort_Option(NITRO_OPT_SPRITE_STYLE) == 0);
        assert(NitroPort_Option(NITRO_OPT_FPS_COUNTER) == 0);
        assert(NitroPort_Option(NITRO_OPT_AUTO_FAST_FORWARD) == 0);
        return 0;
    }

    if (strcmp(mode, "migrate") == 0) {
        char legacy[300];
        snprintf(legacy, sizeof(legacy), "%s.legacy.txt", path);
        assert(NitroPort_OptionsLoad(path) == 0);
        assert(NitroPort_OptionsMigrateLegacyText(legacy) == 1);
        assert(NitroPort_Option(NITRO_OPT_SPRITE_STYLE) == 1);
        assert(NitroPort_Option(NITRO_OPT_FPS_COUNTER) == 1);
        assert(NitroPort_Option(NITRO_OPT_UI_THEME) == 1);
        /* Build-time service endpoints must ignore runtime text values. */
        assert(strcmp(NitroPort_WfcDns(), NITRO_PORT_WFC_DNS) == 0);
        assert(NitroPort_WfcPortShift() == NITRO_PORT_WFC_PORT_SHIFT);
        assert(NitroPort_LiveSyncPort() == NITRO_PORT_LIVESYNC_PORT);
        assert(strcmp(NitroPort_LiveSyncGuideUrl(), NITRO_PORT_LIVESYNC_GUIDE_URL) == 0);
        assert(strcmp(NitroPort_LinkRelayUrl(), NITRO_PORT_LINK_RELAY_URL) == 0);
        /* Legacy text file must be removed after successful migration. */
        assert(fopen(legacy, "r") == NULL);
        return 0;
    }

    if (strcmp(mode, "overlay") == 0) {
        assert(NitroPort_OptionsLoadTextOverlay(path) == 1);
        assert(NitroPort_Option(NITRO_OPT_SMOOTH3D) == 0);
        assert(NitroPort_Option(NITRO_OPT_FPS_COUNTER) == 1);
        return 0;
    }

    return 1;
}
