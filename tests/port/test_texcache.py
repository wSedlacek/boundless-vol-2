"""Host tests for RomFS build-time pre-xBRZ / pre-swizzled texture cache."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class TexCacheTests(unittest.TestCase):
    def test_content_key_matches_between_vram_banks_and_raw_bytes(self):
        """NitroPort_Gx3dTextureHashEx (VRAM banks, any offset/slot) and
        NitroPort_Gx3dTextureContentKeyRaw (raw TEX0 bytes) must produce
        identical (key64, verify32) across formats 1..7 and cross-bank boundaries."""
        cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
        self.assertIsNotNone(cc)

        harness = r"""
#include <nitro_port_gx3d_texture.h>
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

unsigned char NitroPort_IoReg[0x1000];
unsigned char NitroPort_LcdcVram[0xA4000];
void NitroPort_TexVramGenBump(void) {}

static void fill_pattern(unsigned char *p, size_t n, uint32_t seed)
{
    for (size_t i = 0; i < n; i++) {
        seed = seed * 1664525u + 1013904223u;
        p[i] = (unsigned char)(seed >> 24);
    }
}

int main(void)
{
    static const unsigned bitsPerTexel[8] = { 0, 8, 2, 4, 8, 2, 8, 16 };
    static const unsigned paletteColors[8] = { 0, 32, 4, 16, 256, 0, 8, 0 };
    unsigned char slot0[0x20000], slot1[0x20000], slot2[0x20000], slot3[0x20000];
    unsigned char pal0[0x4000], pal1[0x4000];
    NitroGx3dTexBanks banksA, banksB;

    memset(&banksA, 0, sizeof(banksA));
    memset(&banksB, 0, sizeof(banksB));
    banksA.texture[0] = slot0; banksA.texture[1] = slot1;
    banksA.texture[2] = slot2; banksA.texture[3] = slot3;
    banksA.palette[0] = pal0;  banksA.palette[1] = pal1;

    /* Different VRAM slot pointers to prove address independence. */
    banksB.texture[0] = slot2; banksB.texture[1] = slot3;
    banksB.texture[2] = slot0; banksB.texture[3] = slot1;
    banksB.palette[0] = pal1;  banksB.palette[1] = pal0;

    for (unsigned fmt = 1; fmt <= 7; fmt++) {
        unsigned w = 32, h = 16;
        uint32_t texLen = (w * h * bitsPerTexel[fmt]) / 8u;
        uint32_t descLen = (fmt == 5) ? ((w / 4u) * (h / 4u) * 2u) : 0u;
        uint32_t palLen = (fmt == 5) ? 64u : (paletteColors[fmt] * 2u);
        unsigned char tex[2048], desc[256], pal[512];

        fill_pattern(tex, texLen, 0x100u + fmt);
        fill_pattern(pal, palLen, 0x200u + fmt);
        if (fmt == 5) {
            /* Keep block descriptors within our 64-byte palette (max entry 32 colors). */
            for (unsigned b = 0; b < descLen / 2u; b++) {
                uint16_t d = (uint16_t)((b & 12u) | ((b & 3u) << 14));
                desc[b * 2u] = (unsigned char)(d & 0xFFu);
                desc[b * 2u + 1u] = (unsigned char)(d >> 8);
            }
            /* Recompute exact lastColor*2 as HashEx does. */
            uint32_t lastColor = 0;
            for (unsigned b = 0; b < descLen / 2u; b++) {
                uint16_t d = (uint16_t)(desc[b * 2u] | (desc[b * 2u + 1u] << 8));
                uint32_t entry = (d & 0x3fffu) * 2u + 4u;
                if (entry > lastColor) lastColor = entry;
            }
            palLen = lastColor * 2u;
        }

        /* Place at non-zero offsets in banksA and banksB. */
        memset(slot0, 0xAA, sizeof(slot0)); memset(slot1, 0x55, sizeof(slot1));
        memset(slot2, 0xCC, sizeof(slot2)); memset(slot3, 0x33, sizeof(slot3));
        memset(pal0, 0x11, sizeof(pal0));   memset(pal1, 0x22, sizeof(pal1));

        uint32_t addrA = (fmt == 5) ? 0x04000u : 0x1FF00u; /* cross-bank for non-fmt5! */
        if (addrA + texLen <= 0x20000u) {
            memcpy(slot0 + addrA, tex, texLen);
        } else {
            uint32_t first = 0x20000u - addrA;
            memcpy(slot0 + addrA, tex, first);
            memcpy(slot1, tex + first, texLen - first);
        }
        if (fmt == 5) {
            memcpy(slot1 + (addrA / 2u), desc, descLen);
        }
        uint32_t palBaseA = 0x10u;
        uint32_t palByteA = palBaseA * (fmt == 2 ? 8u : 16u);
        if (palLen > 0) memcpy(pal0 + palByteA, pal, palLen);

        uint32_t addrB = 0x08000u;
        memcpy(slot2 + addrB, tex, texLen);
        if (fmt == 5) memcpy(slot3 + (addrB / 2u), desc, descLen);
        uint32_t palBaseB = 0x40u;
        uint32_t palByteB = palBaseB * (fmt == 2 ? 8u : 16u);
        if (palLen > 0) memcpy(pal1 + palByteB, pal, palLen);

        uint32_t paramA = (fmt << 26) | (2u << 20) | (1u << 23) | (1u << 29) | (3u << 16) | (addrA >> 3);
        uint32_t paramB = (fmt << 26) | (2u << 20) | (1u << 23) | (1u << 29) | (3u << 16) | (addrB >> 3);
        uint32_t modeTag = 0x203u;

        uint64_t kRaw = 0, kA = 0, kB = 0;
        uint32_t vRaw = 0, vA = 0, vB = 0;
        NitroPort_Gx3dTextureContentKeyRaw(fmt, w, h, 1u, modeTag, tex, texLen,
                                           fmt == 5 ? desc : NULL, descLen,
                                           palLen ? pal : NULL, palLen, &kRaw, &vRaw);
        NitroPort_Gx3dTextureHashEx(&banksA, paramA, palBaseA, modeTag, &kA, &vA);
        NitroPort_Gx3dTextureHashEx(&banksB, paramB, palBaseB, modeTag, &kB, &vB);

        if (kRaw != kA || vRaw != vA || kRaw != kB || vRaw != vB) {
            fprintf(stderr, "Mismatch fmt=%u: raw=%llx/%x A=%llx/%x B=%llx/%x\n",
                    fmt, (unsigned long long)kRaw, vRaw,
                    (unsigned long long)kA, vA, (unsigned long long)kB, vB);
            return 1;
        }
    }
    printf("ok\n");
    return 0;
}
"""
        with tempfile.TemporaryDirectory(prefix="test-texcache-") as tmp:
            stage = Path(tmp)
            port_dir = stage / "port"
            shutil.copytree(ROOT / "3ds_port" / "nitro", port_dir / "nitro")
            patch = ROOT / "patches" / "port" / "0004-nitro-3d-geometry-engine.patch"
            subprocess.run(
                ["git", "apply", str(patch)],
                cwd=stage,
                check=True,
                capture_output=True,
                text=True,
            )
            src = stage / "harness.c"
            src.write_text(harness, encoding="utf-8")
            exe = stage / "harness"
            subprocess.run(
                [
                    cc,
                    "-std=c99",
                    "-O2",
                    "-fno-common",
                    "-Wall",
                    "-Wextra",
                    "-Wno-unused-function",
                    f"-I{port_dir / 'nitro' / 'include'}",
                    str(src),
                    str(port_dir / "nitro" / "src" / "port_gx3d_texture.c"),
                    "-o",
                    str(exe),
                ],
                check=True,
            )
            r = subprocess.run([str(exe)], check=True, capture_output=True, text=True)
            self.assertEqual(r.stdout.strip(), "ok")


if __name__ == "__main__":
    unittest.main()
