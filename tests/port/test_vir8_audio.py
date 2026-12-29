from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
VIR8_SRC = ROOT / "compat/boundless-b2/src/bb2_vir8_audio.c"
VIR8_INC = ROOT / "compat/boundless-b2/src"
UNWRITTEN_BASE_ROM = ROOT / "build/nds/unwritten_base.nds"


HARNESS_C = r"""
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "bb2_vir8_audio.h"

static void put_le32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)((v >> 8) & 0xFFu);
    p[2] = (uint8_t)((v >> 16) & 0xFFu);
    p[3] = (uint8_t)((v >> 24) & 0xFFu);
}

static void test_header_and_swar_sanitizer(void) {
    uint8_t swar[0x400];
    memset(swar, 0xCC, sizeof(swar));

    /* Non-VIR8 SWAR must remain untouched. */
    uint8_t copy[sizeof(swar)];
    memcpy(copy, swar, sizeof(swar));
    bb2_vir8_sanitize_loaded_swar(swar, sizeof(swar));
    assert(memcmp(swar, copy, sizeof(swar)) == 0);

    /* Valid VIR8 header at +0x80 with two sample headers at buf0_off-12 and buf1_off-12. */
    uint8_t *hdr = swar + BB2_VIR8_HEADER_OFF;
    put_le32(hdr + 0x00, BB2_VIR8_MAGIC);
    put_le32(hdr + 0x04, 0x2F80u); /* data_off */
    put_le32(hdr + 0x08, 64u);     /* total_frames */
    put_le32(hdr + 0x0C, 32u);     /* loop_frame */
    put_le32(hdr + 0x10, 128u);    /* loop_off */
    put_le32(hdr + 0x14, 256u);    /* stream_len */
    put_le32(hdr + 0x18, 0u);
    put_le32(hdr + 0x1C, 0x100u);
    put_le32(hdr + 0x20, 0x200u);
    put_le32(hdr + 0x24, 0x200u);  /* buf0_off */
    put_le32(hdr + 0x28, 0x300u);  /* buf1_off */
    put_le32(hdr + 0x2C, 0x400u);  /* swar_size */

    Bb2Vir8Header parsed;
    assert(bb2_vir8_parse_header(hdr, BB2_VIR8_HEADER_SIZE, &parsed));
    assert(parsed.total_frames == 64u);
    assert(parsed.loop_frame == 32u);
    assert(parsed.loop_off == 128u);
    assert(parsed.stream_len == 256u);
    assert(!bb2_vir8_parse_header(hdr, BB2_VIR8_HEADER_SIZE - 1u, &parsed));

    /* Out-of-bounds loop_off or zero total_frames must fail validation. */
    put_le32(hdr + 0x10, 512u);
    assert(!bb2_vir8_parse_header(hdr, BB2_VIR8_HEADER_SIZE, &parsed));
    put_le32(hdr + 0x10, 128u);

    bb2_vir8_sanitize_loaded_swar(swar, sizeof(swar));

    const uint32_t offs[2] = { 0x200u, 0x300u };
    for (int i = 0; i < 2; ++i) {
        const uint8_t *w = swar + offs[i] - 12u;
        assert(w[0] == 1u); /* PCM16 */
        assert(w[1] == 1u); /* loop */
        assert((w[2] | ((uint16_t)w[3] << 8)) == 32728u);
        assert((w[4] | ((uint16_t)w[5] << 8)) == 512u);
        assert((w[6] | ((uint16_t)w[7] << 8)) == 0u);
        assert((w[8] | ((uint32_t)w[9] << 8) | ((uint32_t)w[10] << 16) | ((uint32_t)w[11] << 24)) == 1u);
        for (int b = 0; b < 4; ++b) {
            assert(swar[offs[i] + (uint32_t)b] == 0u);
        }
    }
}

static int decode_stream_file(const char *path) {
    FILE *fp = fopen(path, "rb");
    if (!fp) return 2;
    fseek(fp, 0, SEEK_END);
    long sz = ftell(fp);
    fseek(fp, 0, SEEK_SET);
    if (sz < (long)BB2_VIR8_HEADER_SIZE) {
        fclose(fp);
        return 3;
    }
    uint8_t *buf = (uint8_t *)malloc((size_t)sz);
    if (!buf) {
        fclose(fp);
        return 4;
    }
    if (fread(buf, 1, (size_t)sz, fp) != (size_t)sz) {
        free(buf);
        fclose(fp);
        return 5;
    }
    fclose(fp);

    Bb2Vir8Header hdr;
    if (!bb2_vir8_parse_header(buf, BB2_VIR8_HEADER_SIZE, &hdr)) {
        free(buf);
        return 6;
    }

    Bb2Vir8Decoder *dec = (Bb2Vir8Decoder *)calloc(1, sizeof(Bb2Vir8Decoder));
    assert(dec != NULL);
    bb2_vir8_init(dec);
    assert(bb2_vir8_open_memory(dec, &hdr, buf + BB2_VIR8_HEADER_SIZE, (size_t)sz - BB2_VIR8_HEADER_SIZE));

    int16_t left[BB2_VIR8_FRAME_SAMPLES];
    int16_t right[BB2_VIR8_FRAME_SAMPLES];
    int64_t energy = 0;
    int64_t boundary_diff = 0;
    int64_t inner_diff = 0;
    int16_t prev_l = 0;
    uint32_t check_frames = hdr.total_frames < 96u ? hdr.total_frames : 96u;
    for (uint32_t f = 0; f < check_frames; ++f) {
        if ((f & 31u) == 0u) {
            uint32_t chunk = f >> 5;
            assert(chunk < dec->seek_count);
            assert(dec->stream_pos == dec->seek_table[chunk]);
        }
        assert(bb2_vir8_decode_frame(dec, left, right));
        if (f > 0) {
            int32_t bd = (int32_t)left[0] - (int32_t)prev_l;
            boundary_diff += bd < 0 ? -bd : bd;
        }
        for (uint32_t i = 0; i < BB2_VIR8_FRAME_SAMPLES; ++i) {
            energy += (int64_t)left[i] * (int64_t)left[i] + (int64_t)right[i] * (int64_t)right[i];
            if (i > 0) {
                int32_t id = (int32_t)left[i] - (int32_t)left[i - 1u];
                inner_diff += id < 0 ? -id : id;
            }
        }
        prev_l = left[BB2_VIR8_FRAME_SAMPLES - 1u];
    }
    assert(energy > 0);
    /* Boundary continuity: frame seams must not jump wildly compared to intra-frame slope. */
    double avg_boundary = (double)boundary_diff / (double)(check_frames - 1u);
    double avg_inner = (double)inner_diff / (double)(check_frames * (BB2_VIR8_FRAME_SAMPLES - 1u));
    assert(avg_boundary <= avg_inner * 2.5 + 100.0);

    /* Seek to loop_frame and decode across wrap to confirm loop point works cleanly. */
    uint32_t target = hdr.total_frames > 2u ? hdr.total_frames - 2u : 0u;
    assert(bb2_vir8_seek_frame(dec, target));
    for (int k = 0; k < 4; ++k) {
        assert(bb2_vir8_decode_frame(dec, left, right));
    }
    assert(dec->cur_frame >= hdr.loop_frame && dec->cur_frame < hdr.total_frames);

    free(dec);
    free(buf);
    return 0;
}

int main(int argc, char **argv) {
    test_header_and_swar_sanitizer();
    for (int i = 1; i < argc; ++i) {
        int rc = decode_stream_file(argv[i]);
        if (rc != 0) {
            fprintf(stderr, "VIR8 decode failed for %s (rc=%d)\n", argv[i], rc);
            return rc;
        }
    }
    printf("vir8_audio: ok (files=%d)\n", argc - 1);
    return 0;
}
"""


def _extract_sample_vir8_blobs(rom_path: Path, out_dir: Path, max_tracks: int = 4) -> list[Path]:
    import ndspy.rom

    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    sdat = rom.getFileByName("swan_sound_data.sdat")
    fat_off = struct.unpack_from("<I", sdat, 0x20)[0]
    fat_count = struct.unpack_from("<I", sdat, fat_off + 8)[0]

    paths: list[Path] = []
    for file_id in range(fat_count):
        f_off, f_size = struct.unpack_from("<II", sdat, fat_off + 12 + file_id * 16)
        if f_size < 0xB0 or sdat[f_off + 0x80 : f_off + 0x84] != b"VIR8":
            continue
        hdr_bytes = sdat[f_off + 0x80 : f_off + 0xB0]
        _, data_off, total_frames, _, _, stream_len = struct.unpack_from("<6I", hdr_bytes, 0)
        seek_bytes = ((total_frames + 31) // 32) * 4
        payload = sdat[f_off + data_off : f_off + data_off + stream_len + seek_bytes]
        out_path = out_dir / f"file_{file_id}.vir8"
        out_path.write_bytes(hdr_bytes + payload)
        paths.append(out_path)
        if len(paths) >= max_tracks:
            break
    return paths


class Vir8AudioTests(unittest.TestCase):
    def test_vir8_codec_and_swar_sanitizer(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            harness_path = tmp / "test_vir8.c"
            bin_path = tmp / "test_vir8"
            harness_path.write_text(HARNESS_C)
            subprocess.run(
                [
                    "cc",
                    "-std=c11",
                    "-O2",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    f"-I{VIR8_INC}",
                    str(VIR8_SRC),
                    str(harness_path),
                    "-o",
                    str(bin_path),
                ],
                check=True,
            )

            sample_files: list[str] = []
            if UNWRITTEN_BASE_ROM.is_file():
                sample_files = [str(p) for p in _extract_sample_vir8_blobs(UNWRITTEN_BASE_ROM, tmp)]
                self.assertEqual(len(sample_files), 4, "Expected VIR8 tracks in Unwritten base ROM SDAT")

            res = subprocess.run([str(bin_path), *sample_files], check=True, text=True, capture_output=True)
            self.assertIn(f"vir8_audio: ok (files={len(sample_files)})", res.stdout)


if __name__ == "__main__":
    unittest.main()
