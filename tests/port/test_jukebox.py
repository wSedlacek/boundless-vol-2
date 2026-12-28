from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]


class JukeboxCatalogAndPolicyTests(unittest.TestCase):
    def test_catalog_sanitize_policy_and_ui_invariants(self) -> None:
        harness = r"""
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "bb2_jukebox.h"

#define BB2_JUKEBOX_INCLUDE_CATALOG
#include "jukebox_catalog.h"

static uint16_t s_mock_rgnv_slot = 0u;

uint16_t *bb2_event_work_get_work_ptr(uint16_t work_id) {
    if (work_id == BB2_JUKEBOX_RGNV_WORK) {
        return &s_mock_rgnv_slot;
    }
    return NULL;
}

int main(void) {
    assert(bb2_jukebox_track_count() == BB2_JUKEBOX_TRACK_COUNT);
    assert(bb2_jukebox_track_id(0u) == 0u);
    assert(bb2_jukebox_find_index(0u) == 0u);

    /* 1. Every catalog track survives sanitize_id, round-trips through RGNV 0x51FF,
     *    maps back to its exact index, and formats cleanly within 20 chars. */
    for (uint32_t i = 0u; i < BB2_JUKEBOX_TRACK_COUNT; ++i) {
        uint16_t id = kBb2JukeboxTrackIds[i];
        assert(bb2_jukebox_track_id(i) == id);
        if (i == 0u) {
            assert(id == 0u);
            assert(bb2_jukebox_sanitize_id(0u) == 0u);
        } else {
            assert(id != 0u);
            assert(bb2_jukebox_is_selectable_bgm(id) == 1);
            assert(bb2_jukebox_sanitize_id(id) == id);
            assert(bb2_jukebox_find_index(id) == i);
            bb2_jukebox_set_track(id);
            assert(s_mock_rgnv_slot == id);
            assert(bb2_jukebox_get_track() == id);
        }
        char lbl[64];
        bb2_jukebox_format_label(i, lbl, sizeof(lbl));
        assert(lbl[0] == '<' && lbl[1] == ' ');
        size_t len = strlen(lbl);
        assert(len >= 5u && len <= 20u);
        assert(lbl[len - 2u] == ' ' && lbl[len - 1u] == '>');
    }

    /* 2. Title / Theme / Ending are selectable in Jukebox, but NOT overridable as incoming game BGM. */
    const uint16_t kProtectedSelectable[3] = { 0x03EBu, 0x03EFu, 0x03F8u };
    for (size_t k = 0u; k < 3u; ++k) {
        uint16_t id = kProtectedSelectable[k];
        assert(!bb2_jukebox_is_overridable_seq(id));
        assert(bb2_jukebox_sanitize_id(id) == id);
        bb2_jukebox_set_track(id);
        assert(bb2_jukebox_get_track() == id);
    }

    /* 3. Dead SDAT entries & invalid IDs are rejected cleanly to 0. */
    const uint16_t kRejected[5] = { 0x03ECu, 0x0493u, 0x050Au, 0x050Bu, 0xFFFFu };
    for (size_t k = 0u; k < 5u; ++k) {
        bb2_jukebox_set_track(kRejected[k]);
        assert(bb2_jukebox_get_track() == 0u);
    }

    /* 4. Track & category wrap-around stepping. */
    assert(bb2_jukebox_step_track(0u, -1) == BB2_JUKEBOX_TRACK_COUNT - 1u);
    assert(bb2_jukebox_step_track(BB2_JUKEBOX_TRACK_COUNT - 1u, 1) == 0u);
    assert(bb2_jukebox_step_category(0u, 1) == kBb2JukeboxCatBounds[1]);
    assert(bb2_jukebox_step_category(0u, -1) == kBb2JukeboxCatBounds[BB2_JUKEBOX_CAT_COUNT - 1u]);
    assert(bb2_jukebox_step_category(BB2_JUKEBOX_TRACK_COUNT - 1u, 1) == 0u);

    /* 5. Gameplay active refcount resists nested temporary GameData create/free. */
    assert(!bb2_jukebox_is_gameplay_active());
    bb2_jukebox_set_gameplay_active(true);
    bb2_jukebox_set_gameplay_active(true);
    bb2_jukebox_set_gameplay_active(false);
    assert(bb2_jukebox_is_gameplay_active());
    bb2_jukebox_set_gameplay_active(false);
    assert(!bb2_jukebox_is_gameplay_active());
    bb2_jukebox_set_gameplay_active(false); /* clamp at 0 */
    assert(!bb2_jukebox_is_gameplay_active());

    /* 6. Zone BGM restore remembers true un-overridden field BGM even when Jukebox is active. */
    bb2_jukebox_set_track(0x04EDu); /* Vs Iris */
    assert(bb2_jukebox_decide_zone_bgm(0x03FAu) == 0x04EDu); /* Nuvema Town overridden by Vs Iris */
    assert(bb2_jukebox_get_restore_bgm(0x04EDu) == 0x03FAu); /* Restores Nuvema Town, not Vs Iris! */

    int cmd = 5;
    uint32_t bgm = 0x03FBu; /* Accumula Town */
    uint16_t fade = 30u;
    assert(!bb2_jukebox_filter_field_request(&cmd, &bgm, &fade));
    assert(bgm == 0x04EDu);
    assert(bb2_jukebox_get_restore_bgm(0x04EDu) == 0x03FBu);

    /* Battle entry pushes the field song and sends PLAY with a different battle theme. */
    cmd = 3;
    bgm = 0u;
    assert(!bb2_jukebox_filter_field_request(&cmd, &bgm, &fade));
    cmd = 7;
    bgm = kBb2JukeboxTrackIds[kBb2JukeboxCatBounds[7]];
    assert(bgm != 0x04EDu);
    assert(!bb2_jukebox_filter_field_request(&cmd, &bgm, &fade));
    assert(bgm == 0x04EDu);
    cmd = 4;
    bgm = 0u;
    assert(!bb2_jukebox_filter_field_request(&cmd, &bgm, &fade));
    assert(bb2_jukebox_get_restore_bgm(0x04EDu) == 0x03FBu);

    puts("jukebox-host-ok");
    return 0;
}
"""
        self._run_catalog(harness)

    def test_vol3_soundtrack(self) -> None:
        self._run_catalog(r"""
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "bb2_jukebox.h"
#include "jukebox_catalog.h"

static uint16_t slot;
uint16_t *bb2_event_work_get_work_ptr(uint16_t work_id) {
    assert(work_id == BB2_JUKEBOX_RGNV_WORK);
    return &slot;
}

int main(void) {
    uint32_t count = bb2_jukebox_track_count();
    assert(count > 512 && bb2_jukebox_step_track(0, -1) == count - 1);
    uint32_t category = 0;
    for (uint32_t i = 1; i < count; i++) {
        uint16_t id = bb2_jukebox_track_id(i);
        assert(id && bb2_jukebox_find_index(id) == i);
        bb2_jukebox_set_track(id);
        assert(slot == id && bb2_jukebox_get_track() == id);
        char label[32], desc[128];
        bb2_jukebox_format_label(i, label, sizeof(label));
        bb2_jukebox_format_desc(i, desc, sizeof(desc));
        assert(strlen(label) > 4 && strlen(label) <= 20);
        assert(strstr(desc, "L/R") && !strstr(desc, "Default"));
        if (i == bb2_jukebox_step_category(category, 1)) {
            assert(bb2_jukebox_step_category(i, -1) == category);
            category = i;
        }
    }
    assert(bb2_jukebox_step_category(category, 1) == 0);
    assert(bb2_jukebox_step_category(0, -1) == category);
    assert(bb2_jukebox_track_id(count) == 0);
    for (uint16_t id = 3003; id <= 3350; ++id) {
        assert((bb2_jukebox_find_index(id) != 0) == (id != 3350));
    }
    for (uint16_t id = 2964; id <= 3002; ++id) {
        assert((bb2_jukebox_find_index(id) != 0) == (id != 2976));
    }
    for (uint16_t id = 2416; id <= 2489; ++id) assert(bb2_jukebox_find_index(id));
    assert(bb2_jukebox_find_index(1000));
    for (uint16_t id = 1003; id <= 1292; ++id) {
        assert((bb2_jukebox_find_index(id) != 0) ==
               (id != 1005 && id != 1006 && id != 1017 && id != 1272 && id != 1291));
    }
    bb2_jukebox_set_track(3024);
    assert(bb2_jukebox_decide_zone_bgm(3255) == 3024);
    int cmd = 5;
    uint32_t bgm = 3076;
    uint16_t fade = 4;
    assert(!bb2_jukebox_filter_field_request(&cmd, &bgm, &fade));
    assert(bgm == 3024 && bb2_jukebox_get_restore_bgm(0) == 3076);
    bb2_jukebox_set_track(3350);
    assert(slot == 0 && bb2_jukebox_decide_zone_bgm(3255) == 3255);
    puts("jukebox-host-ok");
}
""", vol3=True)

    def _run_catalog(self, harness: str, *, vol3: bool = False) -> None:
        with tempfile.TemporaryDirectory(prefix="bb2-jukebox-test-") as td:
            td_path = Path(td)
            stub_hdr = td_path / "bb2_ext_save.h"
            stub_hdr.write_text(
                "#ifndef BB2_EXT_SAVE_H\n#define BB2_EXT_SAVE_H\n"
                "#include <stdint.h>\n"
                "uint16_t *bb2_event_work_get_work_ptr(uint16_t work_id);\n"
                "#endif\n",
                encoding="utf-8",
            )
            harness_c = td_path / "harness.c"
            harness_c.write_text(harness, encoding="utf-8")
            out_bin = td_path / "jukebox_test"
            cc = os.environ.get("CC", "cc")
            subprocess.run(
                [
                    cc,
                    "-std=c11",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    f"-I{td_path}",
                    f"-I{REPO_ROOT / 'shared'}",
                    f"-I{REPO_ROOT / 'compat' / 'boundless-b2' / 'src'}",
                    *([f"-I{REPO_ROOT / 'compat' / 'boundless-vol3' / 'src'}"] if vol3 else []),
                    str(harness_c),
                    str(REPO_ROOT / "compat" / "boundless-b2" / "src" / "bb2_jukebox.c"),
                    "-o",
                    str(out_bin),
                ],
                check=True,
            )
            res = subprocess.run([str(out_bin)], check=True, capture_output=True, text=True)
            self.assertIn("jukebox-host-ok", res.stdout)


if __name__ == "__main__":
    unittest.main()
