"""Host unit tests for 3DS native storage (ARCHIVE_SAVEDATA, ARCHIVE_EXTDATA, romfs:/wide)."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CARD = Path("port/nitro/src/port_card.c")


OPTIONS_ARCHIVE_HARNESS = r"""
#define _POSIX_C_SOURCE 200809L
#define NITRO_PORT_TEST_SAVE_ARCHIVE 1
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "nitro_port_options.h"

void NitroPort_Log(const char *fmt, ...) { (void)fmt; }
uint32_t NitroPort_CardSaveBytes(void) { return 1024u * 1024u; }

static int sMockArchAvail = 1;
static int sMockHasSettings = 0;
static int sMockWrites = 0;
static uint32_t sMockSettingsLen = 0;
static uint8_t sMockSettings[8192];

int NitroPortPlatform_SaveArchiveInit(uint32_t expectedBytes) {
    assert(expectedBytes == 1024u * 1024u);
    return sMockArchAvail;
}
int NitroPortPlatform_SaveArchiveReadFile(const char *relPath, void *dst, uint32_t maxBytes, uint32_t *outSize) {
    assert(strcmp(relPath, "/settings.bin") == 0);
    if (!sMockArchAvail) return -1;
    if (!sMockHasSettings) return 0;
    if (sMockSettingsLen > maxBytes) return -1;
    memcpy(dst, sMockSettings, sMockSettingsLen);
    if (outSize) *outSize = sMockSettingsLen;
    return 1;
}
int NitroPortPlatform_SaveArchiveWriteFile(const char *relPath, const void *src, uint32_t size) {
    assert(strcmp(relPath, "/settings.bin") == 0);
    if (!sMockArchAvail || size > sizeof(sMockSettings)) return 0;
    memcpy(sMockSettings, src, size);
    sMockSettingsLen = size;
    sMockHasSettings = 1;
    sMockWrites++;
    return 1;
}

int main(int argc, char **argv) {
    const char *sdPath;
    uint8_t backupBuf[8192];
    uint32_t backupLen;
    FILE *f;

    assert(argc == 2);
    sdPath = argv[1];
    unlink(sdPath);

    /* 1. Fresh CIA: save options -> writes to ARCHIVE_SAVEDATA:/settings.bin + mirrors SD */
    assert(NitroPort_OptionsLoad(sdPath) == 0);
    NitroPort_OptionSet(NITRO_OPT_FPS_COUNTER, 1);
    assert(NitroPort_OptionsSave() == 1);
    assert(sMockHasSettings == 1 && sMockWrites == 1);
    assert(access(sdPath, F_OK) == 0);

    /* Snapshot this archive blob as a Checkpoint backup */
    memcpy(backupBuf, sMockSettings, sMockSettingsLen);
    backupLen = sMockSettingsLen;

    /* 2. Change option to 0 -> updates both archive and SD */
    NitroPort_OptionSet(NITRO_OPT_FPS_COUNTER, 0);
    assert(NitroPort_OptionsSave() == 1);
    assert(sMockWrites == 2);

    /* 3. Simulate Checkpoint Restore: put older backup (fps=1) back into ARCHIVE_SAVEDATA
     *    while SD still has fps=0. Next load MUST load fps=1 and sync SD! */
    memcpy(sMockSettings, backupBuf, backupLen);
    sMockSettingsLen = backupLen;
    assert(NitroPort_OptionsLoad(sdPath) == 1);
    assert(NitroPort_Option(NITRO_OPT_FPS_COUNTER) == 1);
    f = fopen(sdPath, "rb");
    assert(f != NULL);
    {
        uint8_t sdNow[8192];
        size_t n = fread(sdNow, 1, sizeof(sdNow), f);
        fclose(f);
        assert(n == backupLen && memcmp(sdNow, backupBuf, backupLen) == 0);
    }

    /* 4. Upgrade migration: empty archive + existing SD settings.bin (fps=1) -> migrates to archive! */
    sMockHasSettings = 0;
    sMockSettingsLen = 0;
    sMockWrites = 0;
    NitroPort_OptionSet(NITRO_OPT_FPS_COUNTER, 0);
    assert(NitroPort_OptionsLoad(sdPath) == 1);
    assert(NitroPort_Option(NITRO_OPT_FPS_COUNTER) == 1);
    assert(sMockHasSettings == 1 && sMockWrites == 1);
    return 0;
}
"""


class CheckpointSaveArchiveTests(unittest.TestCase):
    def _run_fixture(self, *, apply_boundless: bool) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary)
            card = source / CARD
            card.parent.mkdir(parents=True)
            card.write_bytes((ROOT / "3ds_port/nitro/src/port_card.c").read_bytes())
            subprocess.run(
                [
                    "git",
                    "apply",
                    "--include=port/nitro/src/port_card.c",
                    str(ROOT / "patches/port/0002-nitro-platform-fs-os-options.patch"),
                ],
                cwd=source,
                check=True,
            )
            if apply_boundless:
                subprocess.run(
                    [
                        "git",
                        "apply",
                        "--include=port/nitro/src/port_card.c",
                        str(ROOT / "compat/boundless-b2/patches/0001-port-card-and-compat-init.patch"),
                    ],
                    cwd=source,
                    check=True,
                )
            contents = card.read_text(encoding="utf-8")
            start = contents.index("#define SAVE_BYTES")
            (source / "port_card_body.inc").write_text(contents[start:], encoding="utf-8")
            binary = source / "checkpoint_save_archive"
            subprocess.run(
                [
                    "cc",
                    "-std=c99",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    "-Wno-unused-function",
                    "-I" + str(source),
                    str(ROOT / "tests/port/checkpoint_save_archive_fixture.c"),
                    "-o",
                    str(binary),
                ],
                check=True,
            )
            subprocess.run([str(binary), str(source / "save.sav")], check=True, timeout=10)

    def test_vanilla_512k_checkpoint_save_archive_lifecycle(self):
        self._run_fixture(apply_boundless=False)

    def test_boundless_1m_checkpoint_save_archive_lifecycle(self):
        self._run_fixture(apply_boundless=True)

    def test_options_settings_bin_archive_migration_and_checkpoint_restore(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary)
            for rel, src in [
                ("port/nitro/src/port_options.c", "3ds_port/nitro/src/port_options.c"),
                ("port/nitro/include/nitro_port_options.h", "3ds_port/nitro/include/nitro_port_options.h"),
                ("port/nitro/src/port_platform.h", "3ds_port/nitro/src/port_platform.h"),
            ]:
                dst = source / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes((ROOT / src).read_bytes())
            for inc in [
                "port/nitro/src/port_options.c",
                "port/nitro/include/nitro_port_options.h",
                "port/nitro/src/port_platform.h",
            ]:
                subprocess.run(
                    [
                        "git",
                        "apply",
                        f"--include={inc}",
                        str(ROOT / "patches/port/0002-nitro-platform-fs-os-options.patch"),
                    ],
                    cwd=source,
                    check=True,
                )
            harness = source / "options_archive_harness.c"
            harness.write_text(OPTIONS_ARCHIVE_HARNESS, encoding="utf-8")
            binary = source / "options_archive_test"
            subprocess.run(
                [
                    "cc",
                    "-std=c99",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    "-DNITRO_PORT_TEST_SAVE_ARCHIVE=1",
                    "-DBLACK2=1",
                    "-I" + str(source / "port/nitro/include"),
                    "-I" + str(source / "port/nitro/src"),
                    str(source / "port/nitro/src/port_options.c"),
                    str(harness),
                    "-o",
                    str(binary),
                ],
                check=True,
            )
            subprocess.run([str(binary), str(source / "settings.bin")], check=True, timeout=10)

    def test_3ds_platform_native_storage_and_twilight_removal(self):
        patch_0002 = (ROOT / "patches/port/0002-nitro-platform-fs-os-options.patch").read_text(
            encoding="utf-8"
        )
        for token in (
            "NitroPortPlatform_SaveArchiveInit",
            "NitroPortPlatform_SaveArchiveWriteRanges",
            "NitroPort_CardBeginBatch",
            "NitroPort_CardEndBatch",
            "NitroPortPlatform_SaveArchiveReadFile",
            "NitroPortPlatform_SaveArchiveWriteFile",
            "NitroPortPlatform_ExtDataInit",
            "NitroPortPlatform_ExtDataReadFile",
            "NitroPortPlatform_ExtDataWriteFile",
            "ARCHIVE_SAVEDATA",
            "ARCHIVE_EXTDATA",
            "ARCHIVE_ACTION_COMMIT_SAVE_DATA",
            "FSUSER_FormatSaveData",
            "FSUSER_CreateExtSaveData",
            "envIsHomebrew()",
            "#if defined(PORT_DEBUG) && PORT_DEBUG",
            "/settings.bin",
            "/nvram.bin",
            "/pak-warm.bin",
        ):
            self.assertIn(token, patch_0002)
        self.assertNotIn("NitroPort_CardPreferSdOnce", patch_0002)

        patch_0005 = (ROOT / "patches/port/0005-widescreen-layout-and-wideart.patch").read_text(
            encoding="utf-8"
        )
        self.assertIn("ROMFS_WIDE_ART_DIR", patch_0005)
        self.assertIn("romfs:/wide", patch_0005)

        patch_0006 = (ROOT / "patches/port/0006-classic-app-pipeline.patch").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("+    RomPick_OfferTwilightSave", patch_0006)

        patch_0008 = (ROOT / "patches/port/0008-resident-3ds-runtime-and-threading.patch").read_text(
            encoding="utf-8"
        )
        self.assertIn("NitroPort_CardShutdown()", patch_0008)
        self.assertIn("NitroPortPlatform_ExtDataClose()", patch_0008)
        self.assertNotIn("twilight-save-seen.txt", patch_0008)
        self.assertNotIn("RomPick_OfferTwilightSave", patch_0008)
        self.assertNotIn("sGeometryPath", patch_0008)
        self.assertNotIn("sWfcCaPath", patch_0008)
        self.assertNotIn("NitroPort_LoadWfcCa", patch_0008)
        self.assertNotIn("NitroPort_OptionsMigrateLegacyText", patch_0008)


if __name__ == "__main__":
    unittest.main()
