"""Unit tests for Boundless Vol. 3 compat inheritance, layout parity, and C save/timeskip state."""
from __future__ import annotations

import json
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "port"))

from prepare_project import load_compat_manifest  # noqa: E402
from tools.vol3 import trainer_profiles, vol3_layout  # noqa: E402


class TestVol3Compat(unittest.TestCase):
    def test_trilogy_requires_complete_vol2_trainer_table(self):
        from tools.vol3.teams import verify_vol2_parties

        files = [b''] * 1329
        for count, body in ((0, b''), (1272, bytes(288))):
            with self.assertRaisesRegex(ValueError, 'Vol. II'):
                verify_vol2_parties(files + [struct.pack('<4sHHII', b'TR3D', 1, count, 288, 0) + body])
        verify_vol2_parties(files + [struct.pack('<4sHHII', b'TR3D', 1, 1272, 288, 0) + bytes(1272 * 288)])

    def test_habitat_map_wraps_terrain_without_mirroring_roads(self):
        from tools.vol3.habitats import habitat_maps

        graphics = [b''] * vol3_layout.VOL3_HABITAT_MAP_BASE
        graphics[vol3_layout.VOL3_BW1_TOWNMAP_GRA_BASE + 16] = b'NRCS' + bytes(16 + 2048)
        graphics[22] = b'RAHC' + bytes(28 + 64) + bytes([7]) * 64
        graphics[23] = bytes(512) + bytes(x // 8 for x in range(512)) * 256
        roads = bytearray(8192)
        struct.pack_into('<H', roads, 2 * (64 + 32), 0xC01)
        graphics[24] = bytes(roads)
        places = [b'', struct.pack('<27H', 1024, 0, 300, *([0] * 22), 300, 0), b'']
        habitat_maps(graphics, places, bytes(54), 85)
        _, screen, terrain, overlay, tiles, _ = graphics[-6:]
        entries = struct.unpack('<2048H', screen)
        for y in (0, 1, 20):
            row = 1024 + 32 * y
            west = entries[row + 28:row + 32]
            self.assertEqual([terrain[i * 64] for i in west], [28, 29, 30, 31])
            self.assertEqual(entries[row:row + 4], tuple(0x400 | (32 * y + 31 - x) for x in range(4)))
        self.assertEqual(len(overlay), 2048)
        self.assertEqual(struct.unpack_from('<H', overlay, 64)[0], 0xC01)
        self.assertEqual(tiles[64:], bytes([7]) * 64)
        place = struct.unpack_from('<27H', places[-1])
        self.assertEqual((place[2], place[25]), (44, 44))

    def test_compat_extends_boundless_b2(self):
        b2 = load_compat_manifest("boundless-b2")
        v3 = load_compat_manifest("boundless-vol3")

        self.assertEqual(v3["id"], "boundless-vol3")
        self.assertEqual(v3["extends"], "boundless-b2")
        self.assertEqual(v3["lineage"], ("boundless-b2", "boundless-vol3"))
        self.assertEqual(v3["game"], "black2")
        # Inherits all boundless-b2 patches in order, then appends Vol. 3 patches
        self.assertEqual(v3["patches"][: len(b2["patches"])], b2["patches"])
        self.assertIn("compat/boundless-vol3/patches/0001-vol3-core-hooks.patch", v3["patches"])
        # Inherits all boundless-b2 files plus Vol. 3 C sources
        for dst in b2["files"].values():
            self.assertIn(dst, v3["files"].values())
        self.assertIn("port/game/src/vol3_bw1_scrcmd.c", v3["files"].values())
        self.assertIn("port/game/src/vol3_bw1_statics.c", v3["files"].values())
        self.assertIn("port/game/src/vol3_save_timeskip.c", v3["files"].values())
        self.assertIn("port/game/src/vol3_campaign.c", v3["files"].values())
        self.assertIn("port/game/src/vol3_fracture.c", v3["files"].values())
        self.assertIn("compat/boundless-vol3/patches/0019-vol3-fracture.patch", v3["post_patches"])

    def test_python_c_layout_parity(self):
        hdr = (ROOT / "compat/boundless-vol3/src/vol3_bw1_offsets.h").read_text(encoding="utf-8")
        defines = {}
        for m in re.finditer(r"#define\s+(VOL3_[A-Z0-9_]+)\s+(0x[0-9A-Fa-f]+|\d+)u?", hdr):
            defines[m.group(1)] = int(m.group(2), 0)

        checked = [
            "VOL3_BW1_ZONE_BASE",
            "VOL3_BW1_ZONE_COUNT",
            "VOL3_KANTO_ZONE_COUNT",
            "VOL3_BW1_AREA_BASE",
            "VOL3_BW1_MATRIX_BASE",
            "VOL3_BW1_MAP_BASE",
            "VOL3_BW1_TEX_BASE",
            "VOL3_BW1_EXT_PROP_BASE",
            "VOL3_BW1_INT_PROP_BASE",
            "VOL3_BW1_OW_GFX_BASE",
            "VOL3_BW1_OBJ_CODE_BASE",
            "VOL3_BW1_ACTOR_TABLE_BASE",
            "VOL3_BW1_ACTOR_COUNT_MAX",
            "VOL3_BW1_ENTITY_BASE",
            "VOL3_BW1_SCRIPT_FILE_BASE",
            "VOL3_BW1_TEXT_BANK_BASE",
            "VOL3_BW1_FRONT_SPRITE_BASE",
            "VOL3_BW1_TRAINER_BASE",
            "VOL3_KANTO_TRAINER_COUNT",
            "VOL3_JOHTO_EXTRA_COUNT",
            "VOL3_SINNOH_ZONE_COUNT",
            "VOL3_SINNOH_CHAMPION_STAGE",
            "VOL3_SINNOH_STORY_WORK",
            "VOL3_SINNOH_SURF_STAGE",
            "VOL3_SINNOH_STRENGTH_STAGE",
            "VOL3_SINNOH_PORTAL_STAGE",
            "VOL3_SINNOH_WATERFALL_STAGE",
            "VOL3_SINNOH_TRAINER_BASE",
            "VOL3_SINNOH_TRAINER_COUNT",
            "VOL3_SINNOH_WIN_WORK",
            "VOL3_BW1_ENCOUNTER_BASE",
            "VOL3_BW1_FLAG_BASE",
            "VOL3_BW1_FLAG_COUNT",
            "VOL3_BW1_HABITAT_FLAG",
            "VOL3_BW1_NUZLOCKE_FLAG",
            "VOL3_BW1_HIDDEN_ITEM_SCRIPT_START",
            "VOL3_BW1_HIDDEN_ITEM_COUNT",
            "VOL3_BW1_HABITAT_TABLE_FILE",
            "VOL3_SINNOH_HABITAT_TABLE_FILE",
            "VOL3_SINNOH_NEWS_FILE",
            "VOL3_SINNOH_HIDDEN_TABLE_FILE",
            "VOL3_BW1_XTRANS_SCRIPT_BASE",
            "VOL3_BW1_XTRANS_TEXT_BASE",
            "VOL3_BW1_XTRANS_GFX_BASE",
            "VOL3_BW1_XTRANS_PERSON_BASE",
            "VOL3_BW1_XTRANS_CALL_COUNT",
            "VOL3_BW1_WORK_BASE",
            "VOL3_BW1_WORK_COUNT",
            "VOL3_BW1_BADGE_TEXT_BANK",
            "VOL3_BW1_BADGE_CASE_BASE",
            "VOL3_BW1_WORK_BADGE_DATE",
            "VOL3_BW1_TOWNMAP_TEXT_BANK",
            "VOL3_BW1_TOWNMAP_GRA_BASE",
            "VOL3_BW1_TOWNMAP_GRA_COUNT",
            "VOL3_BW1_TOWNMAP_DATA_FILE",
            "VOL3_BW1_TOWNMAP_PLACE_COUNT",
            "VOL3_HABITAT_MAP_BASE",
            "VOL3_JOHTO_PLACES",
            "VOL3_BW1_AREA_FILE_BASE",
            "VOL3_BW1_SLOPE_TABLE_COUNT",
            "VOL3_BW1_OFFSET_TABLE_COUNT",
        ]
        for name in checked:
            self.assertIn(name, defines, f"Missing {name} in vol3_bw1_offsets.h")
            self.assertEqual(defines[name], getattr(vol3_layout, name), f"Mismatch for {name}")

    def test_vol3_save_timeskip_c_host(self):
        harness = r"""
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "vol3_save_timeskip.h"
#include "vol3_bw1_offsets.h"
#include "vol3_battle_backgrounds.h"
#include "bb2_sha256.h"
#include <stddef.h>

static uint8_t binding[32];
static bool failBody;
static uint8_t sMockFlash[VOL3_SAVE_TOTAL_BYTES];

static bool mock_flash_read(uint32_t addr, void *dst, uint32_t len) {
    if (addr + len > sizeof(sMockFlash)) return false;
    memcpy(dst, sMockFlash + addr, len);
    return true;
}

static bool mock_flash_write(uint32_t addr, const void *src, uint32_t len) {
    if (addr + len > sizeof(sMockFlash)) return false;
    if (failBody && len == sizeof(Vol3SaveState)) return false;
    memcpy(sMockFlash + addr, src, len);
    return true;
}

int main(int argc, char **argv) {
    // The Victory Road caverns use different map numbers in each Unova era.
    assert(vol3_regional_scene(VOL3_BW1_ZONE_BASE + 215, 10, 0) == 80);
    assert(vol3_regional_scene(215, 10, 0) == 0);
    assert(vol3_regional_scene(VOL3_BW1_ZONE_BASE + 228, 10, 0) == 0);
    assert(vol3_regional_scene(228, 10, 0) == 80);
    assert(vol3_regional_scene(VOL3_KANTO_ZONE_BASE + 42, 5, 0) == 84);
    assert(vol3_regional_scene(1120, 5, 0) == 84);
    assert(vol3_regional_scene(1120, 6, 0) == 90);
    assert(vol3_regional_scene(1120, 4, 0) == 0);
    assert(vol3_regional_scene(346, 9, 2) == 147);
    assert(vol3_regional_scene(346, 9, 3) == 0);
    assert(vol3_regional_scene(489, 4, 0) == 27);
    assert(vol3_regional_scene(531, 10, 0) == 150);
    assert(vol3_regional_scene(200, 10, 0) == 151);
    assert(vol3_regional_scene(1098, 4, 0) == 154);
    assert(vol3_regional_scene(1271, 4, 0) == 47);
    assert(vol3_regional_scene(VOL3_KANTO_ZONE_BASE + 120, 4, 0) == 152);
    for (unsigned start = 3000; start <= 5000; start += 2000) {
        for (unsigned i = 0; i < VOL3_BW1_TRAINER_COUNT; ++i) {
            assert(vol3_bw1_global_entry(start, start + VOL3_BW1_TRAINER_BASE + i) == i);
        }
        for (unsigned id = 1340; id <= 1343; ++id) {
            assert(vol3_uses_extended_trainer_data(id));
            assert(!VOL3_IS_BW1_TRAINER(id));
            assert(vol3_bw1_global_entry(start, start + id) == 0);
        }
        assert(vol3_bw1_global_entry(start, start + 616) == 616);
    }
    assert(!vol3_uses_extended_trainer_data(1339));
    assert(vol3_uses_extended_trainer_data(1344));
    assert(vol3_uses_extended_trainer_data(1959));
    for (unsigned id = 1960; id < 2069; ++id) {
        assert(vol3_uses_extended_trainer_data(id));
        assert(!vol3_is_sinnoh_trainer(id));
        assert(!VOL3_IS_BW1_TRAINER(id));
    }
    assert(!vol3_uses_extended_trainer_data(2069));
    assert(vol3_news_next_day(0) == 0);
    assert(vol3_news_next_day(25) == VOL3_NEWS_MISSED);
    assert(vol3_news_next_day(VOL3_NEWS_MISSED) == VOL3_NEWS_MISSED);
    assert(vol3_news_next_day(VOL3_NEWS_PAID) == VOL3_NEWS_READY);
    assert(vol3_news_next_day(VOL3_NEWS_HELD + 15) == VOL3_NEWS_OVERDUE + 15);
    assert(vol3_news_next_day(VOL3_NEWS_OVERDUE + 15) == VOL3_NEWS_OVERDUE + 15);
    const uint8_t awards[] = { SINNOH_AWARDS };
    for (unsigned i = 0; i < 8; ++i) {
        assert(vol3_sinnoh_badges(awards[i] - 1) == i);
        assert(vol3_sinnoh_badges(awards[i]) == i + 1);
        assert(vol3_sinnoh_badges(awards[i] + 1) == i + 1);
    }
    assert(vol3_sinnoh_badges(VOL3_SINNOH_CHAMPION_STAGE) == 8);
    assert(!vol3_is_sinnoh_trainer(VOL3_SINNOH_TRAINER_BASE - 1));
    assert(!vol3_is_sinnoh_trainer(VOL3_SINNOH_TRAINER_BASE + VOL3_SINNOH_TRAINER_COUNT));
    uint16_t wins[58] = {0};
    for (unsigned i = 0; i < VOL3_SINNOH_TRAINER_COUNT; ++i) {
        uint16_t id = VOL3_SINNOH_TRAINER_BASE + i;
        assert(vol3_is_sinnoh_trainer(id));
        assert(!vol3_uses_extended_trainer_data(id));
        unsigned word = vol3_sinnoh_win_work(id) - 0x51A0u;
        assert(word < 58 && !(wins[word] & vol3_sinnoh_win_mask(id)));
        wins[word] |= vol3_sinnoh_win_mask(id);
    }
    for (unsigned i = 0; i < 58; ++i) assert(wins[i] == 0xFFFFu);
    assert(vol3_bw1_global_entry(7000, 7042) == 42);

    assert(argc == 2);
    (void)argv[1];
    vol3_save_set_flash_io(mock_flash_read, mock_flash_write);
    memset(sMockFlash, 0xFF, sizeof(sMockFlash));

    /* The old Sinnoh and new Kanto ranges overlap. Relocate only after
       Twinleaf, and never again after a successful postgame save. */
    vol3_save_reset_all();
    uint16_t spawn = 1707, exit = 2333, town = 1706, unset = 0xffff, outside = 2334;
    uint16_t *zones[] = {&spawn, &exit, &town, &unset, &outside,
                         vol3_event_work_get_work_ptr(VOL3_CRESSELIA_STATE + 1)};
    *zones[5] = 2050;
    vol3_save_relocate_sinnoh(1, zones, 6);
    assert(spawn == 1707 && *zones[5] == 2050);
    vol3_save_set_campaign_stage(VOL3_STAGE_TRUE_ENDING);
    vol3_save_relocate_sinnoh(0, zones, 6);
    assert(spawn == 1707 && exit == 2333 && *zones[5] == 2050);
    vol3_save_relocate_sinnoh(1, zones, 6);
    assert(spawn == 1911 && exit == 2537 && *zones[5] == 2254);
    assert(town == 1706 && unset == 0xffff && outside == 2334);
    vol3_save_relocate_sinnoh(1, zones, 6);
    assert(spawn == 1911 && *zones[5] == 2254);
    assert(vol3_save_write_to_flash(mock_flash_write, binding));
    vol3_save_reset_all();
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    vol3_save_relocate_sinnoh(1, zones, 6);
    assert(spawn == 1911 && *zones[5] == 2254);

    vol3_save_reset_all();
    vol3_save_set_campaign_stage(VOL3_STAGE_TRUE_ENDING);
    spawn = 1707;
    assert(vol3_save_write_to_flash(mock_flash_write, binding));
    vol3_save_reset_all();
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    vol3_save_relocate_sinnoh(1, zones, 6);
    assert(spawn == 1707);
    memset(sMockFlash, 0xFF, sizeof(sMockFlash));

    vol3_save_reset_all();
    assert(!vol3_is_bw1_era());
    assert(!vol3_save_load_from_flash(mock_flash_read, binding, 0));

    /* In BW2 era, raw BW2 flags (0x0100) do NOT route into Vol3 BW1 buffer */
    assert(vol3_event_work_get_flag_byte(0x0100u, NULL) == NULL);
    assert(vol3_event_work_get_work_ptr(0x4030u) == NULL);

    /* Explicit BW1 relocated ranges always route to Vol3 buffer */
    uint8_t shift = 0;
    uint8_t *fb = vol3_event_work_get_flag_byte(0x6103u, &shift);
    assert(fb != NULL && shift == 3u);
    *fb |= (uint8_t)(1u << shift);

    /* Switch to BW1 era: raw BW1 saved flags/works now automatically isolate! */
    vol3_set_active_era(VOL3_ERA_BW1);
    assert(vol3_is_bw1_era());
    uint8_t *fb_raw = vol3_event_work_get_flag_byte(0x0103u, &shift);
    assert(fb_raw == fb && shift == 3u);
    assert((*fb_raw & (1u << 3u)) != 0u);

    uint16_t *w = vol3_event_work_get_work_ptr(0x4035u);
    assert(w != NULL);
    *w = 0x1234u;
    assert(*vol3_event_work_get_work_ptr(0x6035u) == 0x1234u);

    /* P0-1 regression: BW1 PlayerInitSetup (Frame 1) hides Musharna (0x02EC), Reshiram (0x0294),
     * and Landorus (0x02EE), and KO/flee sets NPC hide flags (0x0289, 0x030B) - NONE may poison caught_statics! */
    vol3_static_on_flag_set(0x02ECu, true);
    vol3_static_on_flag_set(0x6294u, true);
    vol3_static_on_flag_set(0x02EEu, true);
    vol3_static_on_flag_set(0x0289u, true);
    vol3_static_on_flag_set(0x630Bu, true);
    assert(vol3_static_get_mask() == 0ull);
    assert(vol3_static_is_flag_suppressed(0x0322u, false));
    assert(vol3_static_is_flag_suppressed(0x30DAu, false));
    assert(!vol3_static_is_bit_caught(32u));

    assert(!vol3_static_is_flag_suppressed(0x03A0u, false));
    assert(!vol3_static_is_flag_suppressed(0x313Eu, false));
    assert(!vol3_static_is_flag_suppressed(0x029Bu, false));

    /* Wild non-static Musharna (518) or Volcarona (637) must NOT suppress Dreamyard/Relic Castle static! */
    vol3_static_on_species_captured(518u, 0u, false);
    vol3_static_on_species_captured(637u, 0u, false);
    assert(vol3_static_get_mask() == 0ull);

    /* Johto Galarian Articuno (144, form=1) must NOT suppress Kanto Articuno (bit 9, form=0)! */
    vol3_static_on_species_captured(144u, 1u, true);
    assert(!vol3_static_is_bit_caught(9u));

    /* Real capture of Cobalion (638) & Victini (494) suppresses both BW1 & BW2 counterparts! */
    vol3_static_on_species_captured(638u, 0u, true);
    vol3_static_on_species_captured(494u, 0u, true);
    assert(vol3_static_is_flag_suppressed(0x0322u, false));  /* BW2 Cobalion suppressed */
    assert(vol3_static_is_flag_suppressed(0x30DAu, false));  /* BW2 Victini suppressed */
    assert(vol3_static_is_flag_suppressed(0x6289u, true));   /* Relocated BW1 query also works */
    assert(vol3_static_is_flag_suppressed(0x032Au, false)); /* Terrakion belongs to the first journey even if skipped */

    /* Curated Act I statics: Kanto & non-Unova shrines suppressed; Keldeo requires 7 badges + all 3 Swords! */
    assert(vol3_static_is_flag_suppressed(0x6B09u, true));  /* Articuno permanently suppressed in Act I */
    assert(vol3_static_is_flag_suppressed(0x6B08u, true));  /* Tapu Lele permanently suppressed in Act I */
    assert(vol3_static_is_flag_suppressed(0x6B18u, true));  /* Diancie hidden in Act I */
    assert(vol3_static_is_flag_suppressed(0x3109u, false)); /* Original Articuno actor */
    assert(vol3_static_is_flag_suppressed(0x3174u, false)); /* Original Mewtwo actor */
    assert(vol3_static_is_flag_suppressed(0x3150u, false)); /* Pinwheel Celebi suppressed (Continue gift) */
    assert(vol3_static_is_flag_suppressed(0x3FEFu, false)); /* Johto Paradox Iron Boulder suppressed */
    assert(vol3_static_is_flag_suppressed(0x316Au, false)); /* Champion Leon permanently removed */
    assert(vol3_static_is_flag_suppressed(0x3E60u, false)); /* Champion Diantha permanently removed */
    assert(vol3_static_is_flag_suppressed(0x3FD2u, false)); /* Raikou gated to Postgame */
    assert(vol3_static_is_flag_suppressed(0x3FD9u, false)); /* Ho-Oh gated to Postgame */

    /* Keldeo (0x6B0C) stays hidden at 7 badges until Terrakion + Virizion are also caught (Cobalion already bit 0). */
    for (uint8_t b = 0u; b < 7u; b++) {
        vol3_bw1_badge_set(b);
    }
    assert(vol3_static_is_flag_suppressed(0x6B0Cu, true));  /* Missing Terrakion & Virizion */
    vol3_static_on_species_captured(639u, 0u, true);        /* Terrakion (bit 1) */
    assert(vol3_static_is_flag_suppressed(0x6B0Cu, true));  /* Still missing Virizion */
    vol3_static_on_species_captured(640u, 0u, true);        /* Virizion (bit 2) */
    assert(!vol3_static_is_flag_suppressed(0x6B0Cu, true)); /* Keldeo unlocks in Moor of Icirrus! */
    vol3_static_on_flag_set(0x6B0Cu, true);                 /* Catch Keldeo */
    assert(vol3_static_is_flag_suppressed(0x6B0Cu, true));  /* Despawns in BW1 */
    assert(vol3_static_is_flag_suppressed(0x30DBu, false)); /* Suppresses BW2 Pledge Grove Keldeo duplicate! */

    assert(vol3_static_is_flag_suppressed(0x3E80u, false));
    assert(vol3_static_is_flag_suppressed(0x3EBFu, false));
    assert(!vol3_static_is_flag_suppressed(0x3EC0u, false)); /* Kanto visits before the ending */
    assert(!vol3_static_is_flag_suppressed(0x3ECAu, false)); /* no Kanto page on packs without maps */
    assert(vol3_static_is_flag_suppressed(0x3ECCu, false));
    assert(vol3_static_is_flag_suppressed(0x3EFEu, false));
    assert(vol3_static_is_flag_suppressed(0x3EFFu, false));
    vol3_save_set_campaign_stage(VOL3_STAGE_TRUE_ENDING);
    assert(!vol3_static_is_flag_suppressed(0x3E80u, false));
    assert(!vol3_static_is_flag_suppressed(0x3EFEu, false));
    assert(vol3_static_is_flag_suppressed(0x3EFFu, false));
    assert(vol3_static_is_flag_suppressed(0x316Au, false));  /* Leon permanently removed in Vol. III */
    assert(vol3_static_is_flag_suppressed(0x3E60u, false));  /* Diantha permanently removed in Vol. III */
    assert(vol3_static_is_flag_suppressed(0x3FC1u, false));  /* Team Flare permanently removed in Vol. III */
    assert(!vol3_static_is_flag_suppressed(0x3FD2u, false)); /* Raikou unlocked in Postgame */
    assert(!vol3_static_is_flag_suppressed(0x3FD9u, false)); /* Ho-Oh unlocked in Postgame */
    assert(vol3_static_is_flag_suppressed(0x3109u, false));  /* Original Articuno flag stays hidden */
    vol3_save_set_campaign_stage(VOL3_STAGE_ACT1);

    /* Ending save keeps the outgoing era until Continue & header flags */
    uint16_t name[VOL3_PLAYER_NAME_MAX] = { 'H', 'i', 'l', 'b', 'e', 'r', 't', 0 };
    vol3_save_mark_bw1_e4_member_defeated(VOL3_HDR_FLAG_E4_SHAUNTAL);
    vol3_save_mark_bw1_e4_member_defeated(VOL3_HDR_FLAG_E4_GRIMSLEY);
    vol3_save_mark_bw1_e4_member_defeated(VOL3_HDR_FLAG_E4_MARSHAL);
    assert(!vol3_save_is_bw1_e4_cleared());
    vol3_save_mark_bw1_e4_member_defeated(VOL3_HDR_FLAG_E4_CAITLIN);
    assert(vol3_save_is_bw1_e4_cleared());
    assert(!vol3_save_is_bw1_liberty_pass_claimed());
    vol3_save_mark_bw1_liberty_pass_claimed();
    assert(vol3_save_is_bw1_liberty_pass_claimed());
    for (uint8_t b = 5u; b < 8u; b++) {
        vol3_bw1_badge_set(b);
    }
    vol3_save_mark_bw1_completed(0u, 1u, name);
    assert(vol3_save_get_state()->bw1_completed == 1u);
    assert(vol3_is_bw1_era()); /* The outgoing team must still be available for the vault. */
    assert(vol3_static_is_flag_suppressed(0x6B18u, true)); /* Archived eastern Unova shrine. */
    /* INHERITED_BATTLES */
    vol3_static_on_species_captured(967u, 0u, true);
    assert(vol3_static_is_flag_suppressed(0x31A0u, false)); /* BW2 Victory Road Diancie suppressed! */

    /* Reshiram (bit 32): catching Reshiram (643) in BW1 N's Castle sets bit 32 without matching flag 0x0000 in BW2 */
    assert(!vol3_static_is_bit_caught(32u));
    vol3_static_on_species_captured(643u, 0u, true);
    assert(vol3_static_is_bit_caught(32u));
    assert(!vol3_static_is_flag_suppressed(0x0000u, false));
    assert(!vol3_static_is_flag_suppressed(0x029Bu, false)); /* Zekrom stays active until 0x01E0 is set */

    assert(vol3_save_get_state()->bw2_intro_pending == VOL3_SCENE_TWO_YEARS_LATER);

    /* BW1 Ancient Key Stone & Boss Mega Stone ledger */
    assert(!vol3_save_is_bw1_mega_ring_claimed());
    vol3_save_mark_bw1_mega_ring_claimed();
    vol3_save_record_bw1_mega_stone(685u); /* Beedrillite */
    vol3_save_record_bw1_mega_stone(665u); /* Manectite */
    vol3_save_record_bw1_mega_stone(685u); /* Dedup */
    assert(vol3_save_get_bw1_mega_stone_count() == 2u);

    /* Badges + First native flash write (Slot B, gen=1) */
    assert(vol3_bw1_badge_count() == 8);
    assert(vol3_save_write_to_flash(mock_flash_write, binding));

    failBody = true;
    for (int retry = 0; retry < 2; retry++)
        assert(!vol3_save_write_to_flash(mock_flash_write, binding));
    failBody = false;
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_save_get_state()->generation == 1);
    binding[0] = 1;
    assert(!vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_bw1_badge_count() == 8);

    /* Full PC + Party Legacy Vault streaming write (60 mons = 6 party + 54 PC mons) */
    assert(vol3_vault_write_begin(mock_flash_write));
    for (uint16_t i = 0; i < 60u; i++) {
        uint8_t mon136[VOL3_BOX_MON_RAW_BYTES];
        memset(mon136, (uint8_t)(0x20u + i), sizeof(mon136));
        mon136[0] = (uint8_t)(i & 0xFFu);
        mon136[135] = (uint8_t)((i * 7u) & 0xFFu);
        assert(vol3_vault_write_mon(mock_flash_write, mon136));
    }
    assert(vol3_vault_write_commit(mock_flash_write));
    assert(vol3_save_get_state()->vault_mon_count == 60u);

    /* Timeskip archives BW1 HoF team, sets bw2_intro_pending, flips to BW2 era */
    uint8_t fake_mons[2 * VOL3_PARTY_MON_RAW_BYTES];
    memset(fake_mons, 0x5Au, sizeof(fake_mons));
    vol3_timeskip_archive_bw1_team(fake_mons, 2u, 0u, 1u, name);
    assert(!vol3_is_bw1_era());
    assert(vol3_save_is_bw2_intro_pending());
    assert(vol3_save_get_state()->bw1_completed == 1u);
    assert(vol3_legacy_box_has_unclaimed_team());

    /* Zero-loss incremental vault claim: partial claim leaves remaining mons unclaimed! */
    vol3_save_set_vault_claimed_count(40u);
    assert(vol3_save_get_vault_claimed_count() == 40u);
    assert(vol3_legacy_box_has_unclaimed_team());
    vol3_save_set_vault_claimed_count(60u);
    assert(vol3_legacy_box_has_unclaimed_team()); /* Still true until legacy_box_claimed==1 */
    vol3_save_set_vault_claimed_count(0u);

    /* Emulate an older watch-only save without reintroducing its gameplay API. */
    uint8_t snapshot[8192];
    Vol3SaveState legacy;
    Vol3WatchData watch = {0};
    watch.marks[5] = 2;
    watch.pixels[119] = 0xc0;
    memcpy(watch.pixels, "BRY1", 4);
    watch.pixels[4] = 1;
    watch.pixels[18] = 32;
    assert(vol3_save_serialize(snapshot, sizeof(snapshot)) == sizeof(legacy));
    memcpy(&legacy, snapshot, sizeof(legacy));
    legacy.bw1_works[31] = 0x5057;
    Bb2Sha256Ctx digest;
    bb2_sha256_init(&digest);
    bb2_sha256_update(&digest, &legacy, offsetof(Vol3SaveState, sha256));
    bb2_sha256_final(&digest, legacy.sha256);
    memcpy(snapshot, &legacy, sizeof(legacy));
    memcpy(snapshot + sizeof(legacy), &watch, sizeof(watch));
    size_t length = sizeof(legacy) + sizeof(watch) + 32;
    bb2_sha256_init(&digest);
    bb2_sha256_update(&digest, snapshot, length - 32);
    bb2_sha256_final(&digest, snapshot + length - 32);
    vol3_save_reset_all();
    assert(vol3_save_deserialize(snapshot, length));
    assert(vol3_save_serialize(snapshot, sizeof(snapshot)) == length);
    assert(!memcmp(snapshot + sizeof(legacy), &watch, sizeof(watch)));
    snapshot[length - 33] ^= 1;
    assert(!vol3_save_deserialize(snapshot, length));

    /* A watch-only save upgrades on the first Poffin and keeps both payloads. */
    Vol3PoffinCase *box = vol3_poffin_case();
    assert(!box->count);
    box->entries[0] = (Vol3Poffin){{60,30,30,30,30},40};
    box->count = box->hall_gift = 1;
    length = vol3_save_serialize(snapshot, sizeof(snapshot));
    assert(!memcmp(snapshot + sizeof(legacy), &watch, sizeof(watch)));
    assert(length == sizeof(Vol3SaveState) + 772 + 32);
    vol3_save_reset_all();
    assert(vol3_save_deserialize(snapshot, length));
    assert(vol3_poffin_case()->entries[0].smoothness == 40);
    snapshot[length - 33] ^= 1;
    assert(!vol3_save_deserialize(snapshot, length));

    /* Second native flash write (Slot A, gen=2) */
    assert(vol3_save_write_to_flash(mock_flash_write, binding));

    sMockFlash[VOL3_FLASH_SLOT_A_OFFSET + VOL3_POKETCH_OFFSET] ^= 1;
    assert(!vol3_save_load_from_flash(mock_flash_read, binding, 0) || vol3_save_get_state()->generation == 1);
    sMockFlash[VOL3_FLASH_SLOT_A_OFFSET + VOL3_POKETCH_OFFSET] ^= 1;
    sMockFlash[VOL3_FLASH_SLOT_A_OFFSET + VOL3_POKETCH_OFFSET + 172] ^= 1;
    assert(!vol3_save_load_from_flash(mock_flash_read, binding, 0));
    binding[0] = 0;
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_save_get_state()->generation == 1 && !vol3_poffin_case()->count);
    binding[0] = 1;
    sMockFlash[VOL3_FLASH_SLOT_A_OFFSET + VOL3_POKETCH_OFFSET + 172] ^= 1;
    /* Reset RAM and reload directly from native 2 MiB save.sav flash image */
    vol3_save_reset_all();
    assert(vol3_save_get_state()->bw1_completed == 0u);
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_save_get_state()->bw1_completed == 1u);
    assert(vol3_save_serialize(snapshot, sizeof(snapshot)) == length);
    assert(!memcmp(snapshot + sizeof(legacy), &watch, sizeof(watch)));
    assert(vol3_poffin_case()->count == 1 && vol3_poffin_case()->hall_gift);
    assert(vol3_poffin_case()->entries[0].flavor[0] == 60);
    uint16_t dedication[VOL3_THANKS_LENGTH + 1];
    const uint16_t tablet_name[] = {'F','r','i','e','n','d','s',' ','1','2',0xffff};
    assert(!vol3_tablet_read(dedication));
    assert(vol3_tower_records().rooms[0] == 0);
    for (unsigned mode = 0; mode < 4; mode++) {
        assert(vol3_factory_record(mode).rooms == 0);
        vol3_factory_store(mode, (Vol3FactoryRecord){mode + 1, 14 + mode, 3 * mode});
    }
    Vol3TowerRecords tower = {{7, 3}, {52, 28}};
    vol3_tower_store(&tower);
    vol3_tablet_write(tablet_name, VOL3_THANKS_LENGTH);
    assert(vol3_berry_plot(0, 60)->stage == 6);
    assert(vol3_berry_plot(117, 60)->stage == 6);
    assert(vol3_berry_plot(1, 60)->stage == 0);
    assert(!vol3_berry_plot(118, 60));
    Vol3BerryPlot *tree = vol3_berry_plot(0, 60);
    *tree = (Vol3BerryPlot){60, (1 << 11) | (15 << 5) | 3, 150, 1, 3, 100, 5, 0};
    assert(vol3_berry_plot(0, 239)->stage == 1);
    assert(vol3_berry_plot(0, 240)->stage == 2);
    assert(vol3_berry_plot(0, 1)->moisture == 55);
    assert(vol3_berry_plot(0, 420)->stage == 3);
    assert(tree->moisture == 10);
    tree->moisture = 100;
    assert(vol3_berry_plot(0, 600)->stage == 4);
    assert(vol3_berry_plot(0, 780)->stage == 5 && tree->rating == 5);
    assert(vol3_poffin_case()->entries[0].smoothness == 40);
    length = vol3_save_serialize(snapshot, sizeof(snapshot));
    assert(length == sizeof(Vol3SaveState) + 2188 + 32);
    assert(vol3_save_deserialize(snapshot, length));
    uint8_t *nursery = vol3_solaceon_daycare();
    assert(nursery[0] == 0 && nursery[VOL3_DAYCARE_BYTES - 1] == 0);
    assert(vol3_tower_records().best[1] == 28);
    tower.rooms[1] = 0;
    vol3_tower_store(&tower);
    assert(vol3_save_get_state()->bw1_works[31] == 0x505A);
    nursery[0] = 47;
    nursery[VOL3_DAYCARE_BYTES - 1] = 90;
    length = vol3_save_serialize(snapshot, sizeof(snapshot));
    assert(length == sizeof(Vol3SaveState) + 2656 + 32);
    assert(vol3_save_deserialize(snapshot, length));
    assert(!vol3_castle_record(0).rooms && !vol3_arcade_record(1).best);
    for (unsigned i = 0; i < 2; i++) {
        vol3_castle_store(i, (Vol3CastleRecord){i + 2, 21 + i, 400 + i, 9});
        vol3_arcade_store(i, (Vol3ArcadeRecord){i + 3, 49 + i, 3, 8 + i});
    }
    vol3_castle_store(2, (Vol3CastleRecord){0});
    vol3_arcade_store(2, (Vol3ArcadeRecord){0});
    Vol3HallRecord *hall = vol3_hall_record(1);
    assert(hall->wins == 0 && !vol3_hall_record(2));
    hall->species = 1025;
    hall->wins = 255;
    hall->ranks[16] = 6;
    vol3_hall_note_win(hall);
    assert(vol3_solaceon_daycare() == nursery && vol3_save_get_state()->bw1_works[31] == 0x505B);
    length = vol3_save_serialize(snapshot, sizeof(snapshot));
    assert(length == sizeof(Vol3SaveState) + 5072 + 32);
    const uint16_t team_positions[6] = {1, 30, 31, 257, 515, 720};
    assert(!vol3_sinnoh_team_position(0));
    vol3_sinnoh_store_team(team_positions);
    assert(vol3_sinnoh_npc_set(20) && vol3_sinnoh_npc_set(128));
    uint8_t oldB[VOL3_FLASH_SLOT_SIZE];
    memcpy(oldB, sMockFlash + VOL3_FLASH_SLOT_B_OFFSET, sizeof(oldB));
    assert(vol3_save_write_to_flash(mock_flash_write, binding));
    vol3_save_reset_all();
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_save_get_state()->generation == 3);
    vol3_sinnoh_npc_new_day();
    assert(vol3_sinnoh_npc_get(20) && !vol3_sinnoh_npc_get(128));
    assert(!vol3_sinnoh_npc_get(VOL3_SINNOH_REUNITED));
    for (unsigned i = 0; i < 6; ++i) assert(vol3_sinnoh_team_position(i) == team_positions[i]);
    assert(vol3_sinnoh_npc_set(VOL3_SINNOH_REUNITED));
    assert(vol3_save_serialize(snapshot, sizeof(snapshot)) == length);
    /* Upgrade a Hall-era slot without moving its preceding records in the export. */
    assert(!vol3_frontier_rest());
    Vol3FrontierRest rest = {
        .facility = 4, .mode = 1, .round = 3,
        .trainers = {87, 93, 102, 106, 114, 118, 121},
        .slots = {5, 2, 0}, .levels = {70, 40, 50},
        .pid = {0x12345678, 0x12345679, 0x1234567a}, .ot = {855, 376, 33},
        .payload = {42, 7, [35] = 0xa5},
    };
    uint8_t checkpoint[8192], oldA[VOL3_FLASH_SLOT_SIZE];
    memcpy(oldA, sMockFlash + VOL3_FLASH_SLOT_A_OFFSET, sizeof(oldA));
    vol3_frontier_store(&rest);
    assert(vol3_save_get_state()->bw1_works[31] == 0x505C);
    size_t checkpoint_len = vol3_save_serialize(checkpoint, sizeof(checkpoint));
    assert(checkpoint_len == length + 96);
    assert(!memcmp(checkpoint + sizeof(legacy), snapshot + sizeof(legacy), 5072));
    assert(!memcmp(checkpoint + length - 32, &rest, sizeof(rest)));
    vol3_save_reset_all();
    assert(!vol3_frontier_rest());
    assert(!vol3_save_deserialize(checkpoint, checkpoint_len - 1));
    assert(vol3_save_deserialize(checkpoint, checkpoint_len));
    assert(vol3_frontier_rest() && !memcmp(vol3_frontier_rest(), &rest, sizeof(rest)));
    checkpoint[checkpoint_len - 33] ^= 1;
    assert(!vol3_save_deserialize(checkpoint, checkpoint_len));
    uint8_t next_binding[32] = {2};
    assert(vol3_save_write_to_flash(mock_flash_write, next_binding));
    vol3_save_reset_all();
    assert(vol3_save_load_from_flash(mock_flash_read, next_binding, 0));
    assert(vol3_save_get_state()->generation == 4);
    assert(vol3_sinnoh_npc_get(VOL3_SINNOH_REUNITED));
    assert(vol3_frontier_rest() && !memcmp(vol3_frontier_rest(), &rest, sizeof(rest)));
    assert(vol3_hall_best(vol3_hall_record(1), 1025) == 256);
    nursery = vol3_solaceon_daycare();
    assert(nursery[0] == 47);
    assert(vol3_save_get_state()->bw1_works[31] == 0x505C);
    vol3_frontier_store(NULL);
    assert(vol3_save_serialize(checkpoint, sizeof(checkpoint)) == checkpoint_len);
    assert(vol3_save_deserialize(checkpoint, checkpoint_len) && !vol3_frontier_rest());

    /* The compulsory resume save retires only on a cold load, never during
     * write verification or on a later, ordinary save in the same session. */
    uint8_t campaigns[2 * VOL3_FLASH_SLOT_SIZE], resume_binding[32] = {3};
    memcpy(campaigns, sMockFlash + VOL3_FLASH_SLOT_A_OFFSET, sizeof(campaigns));
    for (unsigned facility = REST_TOWER; facility <= REST_ARCADE; ++facility) {
        assert(vol3_save_deserialize(checkpoint, checkpoint_len));
        Vol3TowerRecords before = {{2, 3}, {24, 25}};
        vol3_tower_store(&before);
        hall = vol3_hall_record(1);
        hall->wins = 169;
        hall->prints = 1;
        memset(hall->ranks, 10, sizeof(hall->ranks));
        hall->ranks[0] = 9;
        Vol3FrontierRest pending = {.facility = facility, .mode = 1, .round = 3};
        vol3_frontier_store(&pending);
        vol3_frontier_mark_resumed();
        assert(!vol3_frontier_rest());
        failBody = true;
        assert(!vol3_save_write_to_flash(mock_flash_write, resume_binding));
        failBody = false;
        vol3_frontier_store(&pending); /* 0x2D6 rolls back the failed save */
        assert(!memcmp(vol3_frontier_rest(), &pending, sizeof(pending)));
        vol3_frontier_mark_resumed();
        assert(vol3_save_write_to_flash(mock_flash_write, resume_binding));
        assert(!vol3_frontier_rest() && hall->wins == 169);
        assert(vol3_tower_records().rooms[1] && vol3_factory_record(1).trades);
        assert(vol3_castle_record(1).points && vol3_arcade_record(1).board);
        assert(vol3_save_write_to_flash(mock_flash_write, next_binding));
        vol3_save_reset_all();
        assert(vol3_save_load_from_flash(mock_flash_read, next_binding, 0));
        assert(!vol3_frontier_rest() && vol3_hall_record(1)->wins == 169);
        assert(vol3_tower_records().rooms[1] && vol3_factory_record(1).trades);
        assert(vol3_castle_record(1).points && vol3_arcade_record(1).board);
        vol3_save_reset_all();
        assert(vol3_save_load_from_flash(mock_flash_read, resume_binding, 0));
        assert(!vol3_frontier_rest());
        Vol3TowerRecords t = vol3_tower_records();
        Vol3FactoryRecord f = vol3_factory_record(1);
        Vol3CastleRecord c = vol3_castle_record(1);
        Vol3ArcadeRecord a = vol3_arcade_record(1);
        hall = vol3_hall_record(1);
        assert(t.rooms[0] == 2 && t.best[1] == 25 && t.rooms[1] == (facility == REST_TOWER ? 0 : 3));
        assert(f.best == 15 && f.rooms == (facility == REST_FACTORY ? 0 : 2));
        assert(f.trades == (facility == REST_FACTORY ? 0 : 3));
        assert(hall->prints == 1 && vol3_hall_best(hall, 1025) == 256);
        assert(hall->wins == (facility == REST_HALL ? 0 : 169));
        assert(hall->ranks[16] == (facility == REST_HALL ? 0 : 10));
        assert(c.best == 22 && c.rooms == (facility == REST_CASTLE ? 0 : 3));
        assert(c.points == (facility == REST_CASTLE ? 0 : 401));
        assert(c.upgrades == (facility == REST_CASTLE ? 0 : 9));
        assert(a.best == 50 && a.prints == 3 && a.rooms == (facility == REST_ARCADE ? 0 : 4));
        assert(a.board == (facility == REST_ARCADE ? 0 : 9));
    }
    memcpy(sMockFlash + VOL3_FLASH_SLOT_A_OFFSET, campaigns, sizeof(campaigns));

    /* The last payload byte sits immediately before the commit marker. */
    sMockFlash[VOL3_FLASH_SLOT_A_OFFSET + VOL3_FLASH_COMMIT_OFFSET - 1] ^= 1;
    vol3_save_reset_all();
    /* A previous campaign can only recover with its matching stock bank. */
    assert(!vol3_save_load_from_flash(mock_flash_read, next_binding, 0));
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_save_get_state()->generation == 3 && !vol3_frontier_rest());
    assert(vol3_save_get_state()->bw1_works[31] == 0x505B);
    memcpy(sMockFlash + VOL3_FLASH_SLOT_A_OFFSET, oldA, sizeof(oldA));
    for (unsigned i = 0; i < 2; i++) {
        Vol3CastleRecord castle = vol3_castle_record(i);
        Vol3ArcadeRecord arcade = vol3_arcade_record(i);
        assert(castle.rooms == i + 2 && castle.best == 21 + i && castle.points == 400 + i && castle.upgrades == 9);
        assert(arcade.rooms == i + 3 && arcade.best == 49 + i && arcade.prints == 3 && arcade.board == 8 + i);
    }
    assert(vol3_hall_best(vol3_hall_record(1), 1025) == 256);
    assert(vol3_hall_record(1)->ranks[16] == 6 && !vol3_hall_record(0)->wins);
    nursery = vol3_solaceon_daycare();
    assert(nursery[0] == 47 && nursery[VOL3_DAYCARE_BYTES - 1] == 90);
    for (unsigned mode = 0; mode < 4; mode++) {
        Vol3FactoryRecord record = vol3_factory_record(mode);
        assert(record.rooms == mode + 1 && record.best == 14 + mode && record.trades == 3 * mode);
    }
    Vol3TowerRecords restored = vol3_tower_records();
    assert(!memcmp(&restored, &tower, sizeof(tower)));
    assert(vol3_poffin_case()->entries[0].smoothness == 40);
    assert(vol3_tablet_read(dedication) && !memcmp(tablet_name, dedication, sizeof(tablet_name)));
    assert(vol3_berry_plot(0, 780)->stage == 5);
    sMockFlash[VOL3_FLASH_SLOT_B_OFFSET + VOL3_POKETCH_OFFSET + 2187] ^= 1;
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_save_get_state()->generation == 2);
    memcpy(sMockFlash + VOL3_FLASH_SLOT_B_OFFSET, oldB, sizeof(oldB));
    assert(vol3_save_deserialize(snapshot, length));
    assert(vol3_berry_plot(0, 1500)->stage == 2);
    assert(vol3_berry_plot(0, 2040)->rating == 0);
    assert(vol3_berry_plot(0, 999999)->stage == 6);
    /* Chesto normally takes three hours per stage, losing 15 moisture per hour. */
    for (unsigned mulch = 1; mulch <= 4; ++mulch) {
        uint16_t growth = (mulch << 13) | (1 << 11) | (15 << 5) | 3;
        Vol3BerryPlot *plot = vol3_berry_plot(mulch, 0);
        *plot = (Vol3BerryPlot){0, growth, 150, 1, vol3_berry_duration(growth, false), 100, 5, 0};
        unsigned duration = mulch == 1 ? 135 : mulch == 2 ? 270 : 180;
        assert(vol3_berry_plot(mulch, duration - 1)->stage == 1);
        assert(vol3_berry_plot(mulch, duration)->stage == 2);
        assert(plot->moisture == (mulch == 1 ? 56 : mulch == 2 ? 72 : 55));
        assert(vol3_berry_plot(mulch, 4 * duration - 1)->stage == 4);
        assert(vol3_berry_plot(mulch, 4 * duration)->stage == 5);
        unsigned harvest = (mulch == 3 ? 6 : 4) * duration;
        assert(vol3_berry_plot(mulch, 4 * duration + harvest - 1)->stage == 5);
        assert(vol3_berry_plot(mulch, 4 * duration + harvest)->stage == 2);
        unsigned lifetime = duration + (mulch == 4 ? 15 : 10) * (duration * 3 + harvest);
        assert(vol3_berry_plot(mulch, lifetime - 1)->stage == 5);
        assert(vol3_berry_plot(mulch, lifetime)->stage == 6);
    }
    assert(vol3_poffin_case()->entries[0].smoothness == 40);
    assert(vol3_save_is_bw2_intro_pending());
    assert(vol3_save_is_bw1_mega_ring_claimed());
    assert(vol3_save_get_bw1_mega_stone_count() == 2u);
    assert(vol3_save_get_bw1_mega_stone(1u) == 665u);
    assert(vol3_static_is_flag_suppressed(0x0322u, false));

    /* An interrupted newer archive with the same count must not replace this team. */
    assert(vol3_vault_write_begin(mock_flash_write));
    uint8_t other[VOL3_BOX_MON_RAW_BYTES] = {99};
    for (unsigned i = 0; i < 60; i++) assert(vol3_vault_write_mon(mock_flash_write, other));
    assert(vol3_vault_write_commit(mock_flash_write));
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));

    /* Stream all 60 vaulted BW1 PC+Party mons back out and verify byte-exact fidelity */
    uint16_t vc = vol3_vault_read_begin(mock_flash_read);
    assert(vc == 60u);
    for (uint16_t i = 0; i < vc; i++) {
        uint8_t got[VOL3_BOX_MON_RAW_BYTES];
        assert(vol3_vault_read_mon(mock_flash_read, i, got));
        assert(got[0] == (uint8_t)(i & 0xFFu));
        assert(got[10] == (uint8_t)(0x20u + i));
        assert(got[135] == (uint8_t)((i * 7u) & 0xFFu));
    }

    /* Act I Bag snapshot (V3BG at 0x132000..0x132FFF) round-trip + claim tracking */
    uint8_t bag_in[2540];
    uint8_t bag_out[2540];
    for (size_t i = 0; i < sizeof(bag_in); ++i) bag_in[i] = (uint8_t)((i * 13u + 7u) & 0xFFu);
    memset(bag_out, 0, sizeof(bag_out));
    assert(!vol3_bag_snapshot_has_unclaimed());
    assert(vol3_bag_snapshot_save(bag_in, (uint32_t)sizeof(bag_in)));
    assert(vol3_bag_snapshot_has_unclaimed());
    assert(vol3_bag_snapshot_load(bag_out, (uint32_t)sizeof(bag_out)));
    assert(memcmp(bag_in, bag_out, sizeof(bag_in)) == 0);
    vol3_bag_snapshot_mark_claimed();
    assert(!vol3_bag_snapshot_has_unclaimed());

    /* Only the matching main bank may recover its previous campaign. */
    sMockFlash[VOL3_FLASH_SLOT_A_OFFSET + 16] ^= 0xFFu;
    vol3_save_reset_all();
    assert(!vol3_save_load_from_flash(mock_flash_read, binding, 0));
    binding[0] = 0;
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_is_bw1_era());
    assert(vol3_bw1_badge_count() == 8);

    /* Erase wipes both metadata slots AND Full PC Vault cleanly */
    assert(vol3_save_erase_from_flash(mock_flash_write));
    assert(!vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_vault_read_begin(mock_flash_read) == 0u);

    vol3_save_set_flash_io(mock_flash_read, mock_flash_write);
    vol3_save_after_iris();
    assert(vol3_save_write_to_flash(mock_flash_write, binding));
    vol3_save_reset_all();
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_save_get_state()->bw2_intro_pending == VOL3_SCENE_MEMORIES);
    uint8_t blocks[4097] = {42}, extra[3] = {1, 2, 3};
    blocks[4096] = 73;
    assert(vol3_rosa_checkpoint(blocks, sizeof(blocks), extra, sizeof(extra), false));
    vol3_save_clear_bw2_intro_pending();
    vol3_set_active_era(VOL3_ERA_BW1);
    assert(vol3_save_write_to_flash(mock_flash_write, binding));
    vol3_save_reset_all();
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_is_bw1_era());
    vol3_save_mark_bw1_completed(0, 1, name);
    assert(vol3_save_write_to_flash(mock_flash_write, binding));
    vol3_save_reset_all();
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_is_bw1_era() && vol3_save_get_state()->bw2_intro_pending == VOL3_SCENE_RETURN);
    vol3_timeskip_archive_bw1_team(fake_mons, 2u, 0u, 1u, name);
    assert(vol3_save_get_state()->bw2_intro_pending == VOL3_SCENE_RETURN);
    assert(!vol3_is_bw1_era());
    blocks[0] = blocks[4096] = extra[2] = 0;
    sMockFlash[VOL3_SAVE_TOTAL_BYTES - 1] ^= 1;
    assert(!vol3_rosa_checkpoint(blocks, sizeof(blocks), extra, sizeof(extra), true));
    assert(blocks[0] == 0 && extra[2] == 0);
    sMockFlash[VOL3_SAVE_TOTAL_BYTES - 1] ^= 1;
    assert(vol3_rosa_checkpoint(blocks, sizeof(blocks), extra, sizeof(extra), true));
    assert(blocks[0] == 42 && blocks[4096] == 73 && extra[2] == 3);
    vol3_save_clear_bw2_intro_pending();
    vol3_save_after_iris();
    assert(!vol3_save_is_bw2_intro_pending());

    vol3_save_start_campaign();
    vol3_set_active_era(VOL3_ERA_BW1);
    vol3_save_mark_bw1_completed(0, 1, name);
    assert(vol3_save_write_to_flash(mock_flash_write, binding));
    vol3_save_reset_all();
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_is_bw1_era() && vol3_save_get_state()->bw2_intro_pending == VOL3_SCENE_TWO_YEARS_LATER);
    vol3_timeskip_archive_bw1_team(fake_mons, 2u, 0u, 1u, name);
    assert(vol3_save_get_state()->bw2_intro_pending == VOL3_SCENE_TWO_YEARS_LATER);
    vol3_save_clear_bw2_intro_pending();
    vol3_save_after_iris();
    assert(vol3_save_write_to_flash(mock_flash_write, binding));
    vol3_save_reset_all();
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_save_get_state()->bw2_intro_pending == VOL3_SCENE_MEETING);
    vol3_save_clear_bw2_intro_pending();
    assert(vol3_save_take_reunion());
    assert(!vol3_save_take_reunion());
    assert(vol3_reunited() && !vol3_playing_hilbert());
    uint8_t rosa[32] = {1}, hilbert[32] = {2};
    vol3_set_partner(hilbert, 0);
    assert(vol3_swap_partner(rosa, 8) == 0);
    assert(rosa[0] == 2 && vol3_playing_hilbert());
    uint8_t events[1246] = {11};
    vol3_store_events(events);
    events[0] = 22;
    uint64_t before = vol3_save_get_state()->generation;
    vol3_cross_time(events, 66);
    assert(vol3_is_bw1_era() && events[0] == 11 && vol3_save_get_state()->return_cap == 66);
    assert(vol3_save_get_state()->generation == before);
    events[0] = 33;
    assert(vol3_save_write_to_flash(mock_flash_write, binding));
    vol3_save_reset_all();
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_is_bw1_era() && vol3_playing_hilbert());
    assert(vol3_swap_partner(rosa, 3) == 8);
    assert(rosa[0] == 1 && !vol3_playing_hilbert());
    vol3_cross_time(events, 0);
    assert(!vol3_is_bw1_era() && events[0] == 22);
    vol3_cross_time(events, 68);
    assert(vol3_is_bw1_era() && events[0] == 33 && vol3_save_get_state()->return_cap == 68);
    /* Midnight clears the parked trainer's daily flags and nothing either side of them. */
    memset(events, 0xff, sizeof(events));
    vol3_store_events(events);
    vol3_save_reset_parked_daily(0x35e, 0x0aa0, 0x0b03, 1245);
    const uint8_t *parked = vol3_save_get_state()->other_events + 0x35e;
    for (unsigned flag = 0x0a90; flag <= 0x0b10; ++flag) {
        bool set = parked[flag / 8] & (1u << (flag & 7));
        assert(set == (flag < 0x0aa0 || flag > 0x0b03));
    }
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            main_c = tdir / "test_vol3.c"
            bin_path = tdir / "test_vol3"
            save_path = tdir / "vol3_ext.bin"
            linked = json.loads((ROOT / "data/vol3/statics.json").read_text())["linked_statics"]
            inherited = [row for row in linked if row["stage"] == "bw2_postgame"]
            self.assertEqual(len(inherited), 4)
            checks = "\n".join(
                f'assert(!vol3_static_is_flag_suppressed({row["bw2_flag"]}u, false));'
                for row in inherited
            )
            harness = harness.replace("SINNOH_AWARDS", ", ".join(map(str, vol3_layout.VOL3_SINNOH_BADGE_STAGES)))
            main_c.write_text(harness.replace("/* INHERITED_BATTLES */", checks), encoding="utf-8")
            cmd = [
                "cc",
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                f"-I{ROOT / 'compat/boundless-vol3/src'}",
                f"-I{ROOT / 'compat/boundless-b2/src'}",
                str(main_c),
                str(ROOT / "compat/boundless-vol3/src/vol3_save_timeskip.c"),
                str(ROOT / "compat/boundless-b2/src/bb2_sha256.c"),
                "-o",
                str(bin_path),
            ]
            subprocess.run(cmd, check=True)
            subprocess.run([str(bin_path), str(save_path)], check=True)

    def test_vol3_story_stage_dex_snapshots_and_option_a_caps_c_host(self):
        harness = r"""
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "vol3_save_timeskip.h"

static uint8_t binding[32] = { 0x11, 0x22, 0x33, 0x44 };
static uint8_t sMockFlash[VOL3_SAVE_TOTAL_BYTES];

static bool mock_flash_read(uint32_t addr, void *dst, uint32_t len) {
    if (addr + len > sizeof(sMockFlash)) return false;
    memcpy(dst, sMockFlash + addr, len);
    return true;
}

static bool mock_flash_write(uint32_t addr, const void *src, uint32_t len) {
    if (addr + len > sizeof(sMockFlash)) return false;
    memcpy(sMockFlash + addr, src, len);
    return true;
}

int main(void) {
    /* ABI invariant: Vol3SaveState sha256 stays at byte offset 2948. */
    assert(offsetof(Vol3SaveState, sha256) == 2948u);

    vol3_save_set_flash_io(mock_flash_read, mock_flash_write);
    memset(sMockFlash, 0xFF, sizeof(sMockFlash));
    vol3_save_reset_all();

    /* 1. CampaignStage & IdeologyChoice state machine + flash round-trip. */
    assert(vol3_save_get_campaign_stage() == VOL3_STAGE_ACT1);
    assert(vol3_save_get_ideology_choice() == VOL3_IDEOLOGY_UNSET);
    assert(!vol3_save_is_act3_fresh_johto());
    assert(!vol3_save_is_true_ending());
    assert(!vol3_reunited());

    /* Out-of-range values are ignored cleanly. */
    vol3_save_set_campaign_stage(99u);
    vol3_save_set_ideology_choice(99u);
    assert(vol3_save_get_campaign_stage() == VOL3_STAGE_ACT1);
    assert(vol3_save_get_ideology_choice() == VOL3_IDEOLOGY_UNSET);

    vol3_save_set_ideology_choice(VOL3_IDEOLOGY_TRUTH);
    vol3_save_set_campaign_stage(VOL3_STAGE_ACT2_FRACTURED);
    assert(vol3_save_get_ideology_choice() == VOL3_IDEOLOGY_TRUTH);
    assert(vol3_save_get_campaign_stage() == VOL3_STAGE_ACT2_FRACTURED);
    assert(!vol3_save_is_act3_fresh_johto());
    assert(!vol3_save_is_true_ending());
    assert(vol3_save_write_to_flash(mock_flash_write, binding));

    vol3_save_reset_all();
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_save_get_ideology_choice() == VOL3_IDEOLOGY_TRUTH);
    assert(vol3_save_get_campaign_stage() == VOL3_STAGE_ACT2_FRACTURED);

    vol3_save_set_campaign_stage(VOL3_STAGE_ACT3_JOHTO);
    assert(vol3_save_is_act3_fresh_johto());
    assert(!vol3_save_is_true_ending());
    vol3_save_set_campaign_stage(VOL3_STAGE_ACT3_HILBERT_FOUND);
    assert(vol3_save_is_act3_fresh_johto());
    assert(!vol3_save_is_true_ending());

    /* New progression requires VOL3_STAGE_TRUE_ENDING for vol3_reunited(). */
    uint16_t name[VOL3_PLAYER_NAME_MAX] = { 'H', 'i', 'l', 'b', 'e', 'r', 't', 0 };
    vol3_save_mark_bw1_completed(0u, 1u, name);
    vol3_save_clear_bw2_intro_pending();
    vol3_save_after_iris();
    vol3_save_clear_bw2_intro_pending();
    (void)vol3_save_take_reunion();
    vol3_save_set_campaign_stage(VOL3_STAGE_RETURN1_CLEARED);
    assert(!vol3_save_is_act3_fresh_johto());
    assert(!vol3_save_is_true_ending());
    assert(!vol3_reunited());

    vol3_save_set_ideology_choice(VOL3_IDEOLOGY_NEGATED);
    vol3_save_set_campaign_stage(VOL3_STAGE_TRUE_ENDING);
    assert(vol3_save_is_true_ending());
    assert(vol3_reunited());
    assert(vol3_save_write_to_flash(mock_flash_write, binding));

    vol3_save_reset_all();
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_save_get_campaign_stage() == VOL3_STAGE_TRUE_ENDING);
    assert(vol3_save_get_ideology_choice() == VOL3_IDEOLOGY_NEGATED);
    assert(vol3_save_is_true_ending());
    assert(vol3_reunited());

    /* 2. Separate Act I & Act II Pokédex snapshots + SHA-256 verification + corruption rejection. */
    assert(!vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT1));
    assert(!vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT2));

    uint8_t act1_dex[VOL3_STOCK_DEX_BYTES];
    uint8_t act2_dex[VOL3_STOCK_DEX_BYTES];
    uint8_t out_dex[VOL3_STOCK_DEX_BYTES];
    memset(act1_dex, 0, sizeof(act1_dex));
    memset(act2_dex, 0, sizeof(act2_dex));

    uint32_t magic = 0xbeefcafeu;
    memcpy(act1_dex, &magic, 4u);
    memcpy(act2_dex, &magic, 4u);
    /* Act I: nationalObtained=0, habitatListEnabled=1, given=1, lastSpecies=495 */
    uint32_t flags1 = (1u << 1) | (1u << 2) | (495u << 12);
    /* Act II: nationalObtained=1, habitatListEnabled=0, given=1, mode=1, lastSpecies=646 */
    uint32_t flags2 = (1u << 0) | (1u << 2) | (1u << 10) | (646u << 12);
    memcpy(act1_dex + 4u, &flags1, 4u);
    memcpy(act2_dex + 4u, &flags2, 4u);
    act1_dex[0x008u] = 0x0Fu; /* caught species bits 0..3 */
    act2_dex[0x008u] = 0xF0u; /* caught species bits 4..7 */
    act1_dex[0x05Cu] = 0x0Fu; /* seen male */
    act2_dex[0x05Cu] = 0xF0u; /* seen male */
    /* shown: bit 0 set in kind 1 (female) for act2, kind 0 (male) for act1 -> act2's choice must win for bit 0,
     * while bit 1 (absent in act2) copies from act1! */
    act1_dex[0x1ACu + 0u] = 0x03u;              /* kind 0: bits 0,1 */
    act2_dex[0x1ACu + 0x54u + 0u] = 0x01u;      /* kind 1: bit 0 */
    act1_dex[0x2FCu] = 0x05u;                   /* seenForms */
    act2_dex[0x2FCu] = 0x0Au;
    act1_dex[0x328u] = 0x11u;                   /* languages */
    act2_dex[0x328u] = 0x22u;
    uint32_t spinda1 = 0x12345678u;
    memcpy(act1_dex + 0x4D8u, &spinda1, 4u);

    assert(vol3_dex_snapshot_save(VOL3_DEX_SLOT_ACT1, act1_dex, sizeof(act1_dex)));
    assert(vol3_dex_snapshot_save(VOL3_DEX_SLOT_ACT2, act2_dex, sizeof(act2_dex)));
    assert(vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT1));
    assert(vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT2));
    assert((vol3_save_get_state()->dex_snapshot_flags &
            (VOL3_DEX_FLAG_ACT1_SAVED | VOL3_DEX_FLAG_ACT2_SAVED)) ==
           (VOL3_DEX_FLAG_ACT1_SAVED | VOL3_DEX_FLAG_ACT2_SAVED));

    memset(out_dex, 0, sizeof(out_dex));
    assert(vol3_dex_snapshot_load(VOL3_DEX_SLOT_ACT1, out_dex, sizeof(out_dex)));
    assert(memcmp(out_dex, act1_dex, sizeof(act1_dex)) == 0);
    assert(vol3_dex_snapshot_load(VOL3_DEX_SLOT_ACT2, out_dex, sizeof(out_dex)));
    assert(memcmp(out_dex, act2_dex, sizeof(act2_dex)) == 0);

    /* Payload bitflip must fail SHA-256 without clobbering caller buffer. */
    sMockFlash[VOL3_DEX_SLOT_ACT1_OFFSET + VOL3_DEX_HEADER_SIZE + 12u] ^= 0x01u;
    assert(!vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT1));
    memset(out_dex, 0xCC, sizeof(out_dex));
    assert(!vol3_dex_snapshot_load(VOL3_DEX_SLOT_ACT1, out_dex, sizeof(out_dex)));
    assert(out_dex[0] == 0xCCu && out_dex[VOL3_STOCK_DEX_BYTES - 1u] == 0xCCu);
    sMockFlash[VOL3_DEX_SLOT_ACT1_OFFSET + VOL3_DEX_HEADER_SIZE + 12u] ^= 0x01u;
    assert(vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT1));

    /* True Ending merge verification. */
    uint8_t merged[VOL3_STOCK_DEX_BYTES];
    memcpy(merged, act2_dex, sizeof(merged));
    assert(vol3_dex_merge_into(merged, act1_dex, sizeof(merged)));
    uint32_t mflags = 0u;
    memcpy(&mflags, merged + 4u, 4u);
    assert((mflags & 0x3u) == 0x3u);                    /* nationalObtained | habitatListEnabled */
    assert(((mflags >> 10) & 0x3u) == 1u);              /* dst mode preserved */
    assert(((mflags >> 12) & 0x7FFu) == 646u);          /* dst lastSpecies preserved */
    assert(merged[0x008u] == 0xFFu);                    /* caught OR'd */
    assert(merged[0x05Cu] == 0xFFu);                    /* seen OR'd */
    assert(merged[0x1ACu + 0u] == 0x02u);               /* bit 1 copied from act1, bit 0 NOT duplicated */
    assert(merged[0x1ACu + 0x54u + 0u] == 0x01u);       /* bit 0 preserved from act2 */
    assert(merged[0x2FCu] == 0x0Fu);                    /* seenForms OR'd */
    assert(merged[0x328u] == 0x33u);                    /* languages OR'd */
    uint32_t mspinda = 0u;
    memcpy(&mspinda, merged + 0x4D8u, 4u);
    assert(mspinda == spinda1);                         /* empty dst spinda filled from src */

    /* 3. Zero-overlap verification against max-capacity 1,208-mon V3PC Vault (both banks) + Rosa checkpoint. */
    uint8_t mon136[VOL3_BOX_MON_RAW_BYTES];
    for (int bank = 0; bank < 2; ++bank) {
        assert(vol3_vault_write_begin(mock_flash_write));
        for (uint16_t i = 0u; i < VOL3_VAULT_MAX_MONS; ++i) {
            memset(mon136, (uint8_t)((i + (uint16_t)bank) & 0xFFu), sizeof(mon136));
            assert(vol3_vault_write_mon(mock_flash_write, mon136));
        }
        assert(vol3_vault_write_commit(mock_flash_write));
    }
    uint8_t rosa_blocks[8192];
    uint8_t rosa_extra[1024];
    memset(rosa_blocks, 0xA5, sizeof(rosa_blocks));
    memset(rosa_extra, 0x5A, sizeof(rosa_extra));
    assert(vol3_rosa_checkpoint(rosa_blocks, sizeof(rosa_blocks), rosa_extra, sizeof(rosa_extra), false));

    /* Both Dex snapshots must remain completely untouched after max V3PC Vault + Rosa checkpoint writes. */
    assert(vol3_dex_snapshot_load(VOL3_DEX_SLOT_ACT1, out_dex, sizeof(out_dex)));
    assert(memcmp(out_dex, act1_dex, sizeof(act1_dex)) == 0);
    assert(vol3_dex_snapshot_load(VOL3_DEX_SLOT_ACT2, out_dex, sizeof(out_dex)));
    assert(memcmp(out_dex, act2_dex, sizeof(act2_dex)) == 0);

    /* Re-saving both Dex snapshots must leave V3PC Vault + Rosa checkpoint completely intact. */
    assert(vol3_dex_snapshot_save(VOL3_DEX_SLOT_ACT1, act1_dex, sizeof(act1_dex)));
    assert(vol3_dex_snapshot_save(VOL3_DEX_SLOT_ACT2, act2_dex, sizeof(act2_dex)));
    assert(vol3_vault_read_begin(mock_flash_read) == VOL3_VAULT_MAX_MONS);
    assert(vol3_vault_read_mon(mock_flash_read, VOL3_VAULT_MAX_MONS - 1u, mon136));
    assert(mon136[0] == (uint8_t)((VOL3_VAULT_MAX_MONS - 1u + 1u) & 0xFFu));
    memset(rosa_blocks, 0, sizeof(rosa_blocks));
    memset(rosa_extra, 0, sizeof(rosa_extra));
    assert(vol3_rosa_checkpoint(rosa_blocks, sizeof(rosa_blocks), rosa_extra, sizeof(rosa_extra), true));
    assert(rosa_blocks[0] == 0xA5u && rosa_extra[1023] == 0x5Au);

    /* Erase invalidates both Dex snapshots. */
    assert(vol3_save_erase_from_flash(mock_flash_write));
    assert(!vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT1));
    assert(!vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT2));

    /* 4. Option A Act III level cap progression. */
    assert(vol3_compute_act3_level_cap(VOL3_STAGE_ACT1, 0u, false, false, false) == 0u);
    assert(vol3_compute_act3_level_cap(VOL3_STAGE_ACT2, 0u, false, false, false) == 0u);
    assert(vol3_compute_act3_level_cap(VOL3_STAGE_ACT2_FRACTURED, 0u, false, false, false) == 0u);

    static const uint32_t kExpectedJohto[9] = { 24u, 29u, 34u, 39u, 44u, 49u, 54u, 59u, 62u };
    for (uint8_t b = 0u; b <= 8u; ++b) {
        assert(vol3_compute_act3_level_cap(VOL3_STAGE_ACT3_JOHTO, b, false, false, false) == kExpectedJohto[b]);
        assert(vol3_compute_act3_level_cap(VOL3_STAGE_ACT3_HILBERT_FOUND, b, false, false, false) == kExpectedJohto[b]);
    }
    assert(vol3_compute_act3_level_cap(VOL3_STAGE_RETURN1_CLEARED, 8u, false, false, false) == 67u);
    assert(vol3_compute_act3_level_cap(VOL3_STAGE_TRUE_ENDING, 8u, false, false, false) == 82u);
    assert(vol3_compute_act3_level_cap(VOL3_STAGE_TRUE_ENDING, 8u, true, false, false) == 86u);
    assert(vol3_compute_act3_level_cap(VOL3_STAGE_TRUE_ENDING, 8u, true, true, false) == 95u);
    assert(vol3_compute_act3_level_cap(VOL3_STAGE_TRUE_ENDING, 8u, true, true, true) == 100u);

    return 0;
}
"""
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            main_c = tdir / "test_vol3_stage1.c"
            bin_path = tdir / "test_vol3_stage1"
            main_c.write_text(harness, encoding="utf-8")
            cmd = [
                "cc",
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                f"-I{ROOT / 'compat/boundless-vol3/src'}",
                f"-I{ROOT / 'compat/boundless-b2/src'}",
                str(main_c),
                str(ROOT / "compat/boundless-vol3/src/vol3_save_timeskip.c"),
                str(ROOT / "compat/boundless-b2/src/bb2_sha256.c"),
                "-o",
                str(bin_path),
            ]
            subprocess.run(cmd, check=True)
            subprocess.run([str(bin_path)], check=True)

    def test_vol3_fracture_dual_order_vault2_and_ideology_c_host(self):
        harness = r"""
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "vol3_fracture.h"

static uint8_t binding[32] = { 0xA1, 0xB2, 0xC3, 0xD4 };
static uint8_t sMockFlash[VOL3_SAVE_TOTAL_BYTES];

static bool mock_flash_read(uint32_t addr, void *dst, uint32_t len) {
    if (addr + len > sizeof(sMockFlash)) return false;
    memcpy(dst, sMockFlash + addr, len);
    return true;
}

static bool mock_flash_write(uint32_t addr, const void *src, uint32_t len) {
    if (addr + len > sizeof(sMockFlash)) return false;
    memcpy(sMockFlash + addr, src, len);
    return true;
}

/* Mock save block layout for Rosa's Act II checkpoint (Party + Day Care + 40 PC Boxes). */
enum {
    MOCK_PARTY_COUNT_OFF = 64u,
    MOCK_PARTY_MONS_OFF  = 68u,
    MOCK_DAYCARE_OFF     = 2048u,
    MOCK_DC_SLOT_STRIDE  = 244u,
    MOCK_BOXES_BASE_OFF  = 4096u,
    MOCK_BOX_COUNT       = 40u,
    MOCK_SLOTS_PER_BOX   = 30u,
    MOCK_TRAY_BYTES      = MOCK_SLOTS_PER_BOX * VOL3_BOX_MON_RAW_BYTES,
    MOCK_SAVE_SIZE       = MOCK_BOXES_BASE_OFF + (MOCK_BOX_COUNT * MOCK_TRAY_BYTES),
    MOCK_EXTRA_SIZE      = 512u
};

static uint8_t sMockRosaSave[MOCK_SAVE_SIZE];
static uint8_t sMockRosaExtra[MOCK_EXTRA_SIZE];
static uint32_t sMockTrayOffsets[MOCK_BOX_COUNT];

typedef struct {
    uint8_t slots[64][VOL3_BOX_MON_RAW_BYTES];
    uint16_t count;
    uint16_t capacity;
} MockLivePc;

static bool mock_is_occupied(const uint8_t mon[VOL3_BOX_MON_RAW_BYTES], void *ctx) {
    (void)ctx;
    return mon[0] != 0u || mon[1] != 0u;
}

static bool mock_insert_mon(const uint8_t mon[VOL3_BOX_MON_RAW_BYTES], void *ctx) {
    MockLivePc *pc = (MockLivePc *)ctx;
    if (pc->count >= pc->capacity) {
        return false;
    }
    memcpy(pc->slots[pc->count++], mon, VOL3_BOX_MON_RAW_BYTES);
    return true;
}

static void make_mon(uint8_t out[VOL3_BOX_MON_RAW_BYTES], uint8_t tag, uint8_t seq) {
    memset(out, tag, VOL3_BOX_MON_RAW_BYTES);
    out[0] = tag;
    out[1] = seq;
    out[135] = (uint8_t)(tag ^ seq);
}

static void init_mock_layout(Vol3Vault2Layout *layout) {
    for (uint32_t t = 0u; t < MOCK_BOX_COUNT; ++t) {
        sMockTrayOffsets[t] = MOCK_BOXES_BASE_OFF + (t * MOCK_TRAY_BYTES);
    }
    memset(layout, 0, sizeof(*layout));
    layout->save_size = MOCK_SAVE_SIZE;
    layout->extra_size = MOCK_EXTRA_SIZE;
    layout->party_count_offset = MOCK_PARTY_COUNT_OFF;
    layout->party_mons_offset = MOCK_PARTY_MONS_OFF;
    layout->party_mon_stride = VOL3_PARTY_MON_RAW_BYTES;
    layout->box_tray_count = MOCK_BOX_COUNT;
    layout->box_tray_offsets = sMockTrayOffsets;
    layout->box_slots_per_tray = MOCK_SLOTS_PER_BOX;
    layout->has_daycare = true;
    layout->daycare_used_offsets[0] = MOCK_DAYCARE_OFF;
    layout->daycare_pkm_offsets[0] = MOCK_DAYCARE_OFF + 4u;
    layout->daycare_used_offsets[1] = MOCK_DAYCARE_OFF + MOCK_DC_SLOT_STRIDE;
    layout->daycare_pkm_offsets[1] = MOCK_DAYCARE_OFF + MOCK_DC_SLOT_STRIDE + 4u;
}

static void populate_mock_rosa_act2_save(void) {
    memset(sMockRosaSave, 0, sizeof(sMockRosaSave));
    memset(sMockRosaExtra, 0x3C, sizeof(sMockRosaExtra));
    sMockRosaSave[0] = 0x5Au; /* Act II world state marker */
    sMockRosaExtra[MOCK_EXTRA_SIZE - 1u] = 0xC3u;

    /* 3 Act II Party mons */
    int32_t party_count = 3;
    memcpy(sMockRosaSave + MOCK_PARTY_COUNT_OFF, &party_count, sizeof(party_count));
    for (uint8_t i = 0u; i < 3u; ++i) {
        uint8_t mon[VOL3_BOX_MON_RAW_BYTES];
        make_mon(mon, 0x10u, (uint8_t)(i + 1u));
        memcpy(sMockRosaSave + MOCK_PARTY_MONS_OFF + (i * VOL3_PARTY_MON_RAW_BYTES), mon, sizeof(mon));
    }
    /* 1 Day Care mon in slot 1 */
    uint32_t dc_used = 1u;
    memcpy(sMockRosaSave + MOCK_DAYCARE_OFF + MOCK_DC_SLOT_STRIDE, &dc_used, sizeof(dc_used));
    {
        uint8_t mon[VOL3_BOX_MON_RAW_BYTES];
        make_mon(mon, 0x20u, 1u);
        memcpy(sMockRosaSave + MOCK_DAYCARE_OFF + MOCK_DC_SLOT_STRIDE + 4u, mon, sizeof(mon));
    }
    /* 4 PC Box mons including extended Box 35 (> 24 stock boxes!) */
    const uint32_t trays[4] = { 0u, 7u, 23u, 35u };
    const uint32_t slots[4] = { 0u, 14u, 29u, 5u };
    for (uint8_t i = 0u; i < 4u; ++i) {
        uint8_t mon[VOL3_BOX_MON_RAW_BYTES];
        make_mon(mon, 0x30u, (uint8_t)(i + 1u));
        uint32_t off = sMockTrayOffsets[trays[i]] + (slots[i] * VOL3_BOX_MON_RAW_BYTES);
        memcpy(sMockRosaSave + off, mon, sizeof(mon));
    }
}

static void init_dex(uint8_t dex[VOL3_STOCK_DEX_BYTES], uint8_t caught_mask, uint8_t seen_mask) {
    memset(dex, 0, VOL3_STOCK_DEX_BYTES);
    uint32_t magic = 0xbeefcafeu;
    uint32_t flags = (1u << 2);
    memcpy(dex, &magic, 4u);
    memcpy(dex + 4u, &flags, 4u);
    dex[0x008u] = caught_mask;
    dex[0x05Cu] = seen_mask;
    dex[0x1ACu] = seen_mask;
}

int main(void) {
    Vol3Vault2Layout layout;
    init_mock_layout(&layout);

    vol3_save_set_flash_io(mock_flash_read, mock_flash_write);
    memset(sMockFlash, 0xFF, sizeof(sMockFlash));
    vol3_save_reset_all();

    /* === 1. Trigger gating: NEVER fires on defeat, wrong trainer, wrong zone, BW1 era, or non-Act2 stage === */
    vol3_set_active_era(VOL3_ERA_BW2);
    vol3_save_set_campaign_stage(VOL3_STAGE_ACT2);
    assert(!vol3_fracture_should_trigger_for_state(345u, 604u, false)); /* Real loss retries normally! */
    assert(!vol3_fracture_should_trigger_for_state(344u, 604u, true));  /* Wrong trainer */
    assert(!vol3_fracture_should_trigger_for_state(345u, 605u, true));  /* Wrong zone */
    assert(vol3_fracture_should_trigger_for_state(345u, 604u, true));   /* Exact Act II Ghetsis win */

    /* Mid-battle lethal clamp: Ghetsis's LAST mon survives at 1 HP and never faints! */
    uint16_t dmg = 200u;
    assert(!vol3_fracture_check_lethal_lockout_core(345u, 604u, true, 2u, 120, &dmg)); /* Not last mon */
    assert(dmg == 200u);
    assert(!vol3_fracture_check_lethal_lockout_core(345u, 604u, false, 1u, 120, &dmg)); /* Player mon */
    assert(dmg == 200u);
    dmg = 80u;
    assert(!vol3_fracture_check_lethal_lockout_core(345u, 604u, true, 1u, 120, &dmg)); /* Non-lethal hit */
    assert(dmg == 80u);
    dmg = 200u;
    assert(vol3_fracture_check_lethal_lockout_core(345u, 604u, true, 1u, 120, &dmg));  /* Lethal hit on last mon! */
    assert(dmg == 119u); /* Clamped so enemy survives at 1 HP */
    dmg = 50u;
    assert(vol3_fracture_check_lethal_lockout_core(345u, 604u, true, 1u, 1, &dmg));    /* Multi-hit safety at 1 HP */
    assert(dmg == 0u);

    vol3_set_active_era(VOL3_ERA_BW1);
    assert(!vol3_fracture_should_trigger_for_state(345u, 604u, true));  /* Never in BW1 era */
    vol3_set_active_era(VOL3_ERA_BW2);
    vol3_save_set_campaign_stage(VOL3_STAGE_ACT3_HILBERT_FOUND);
    assert(!vol3_fracture_should_trigger_for_state(345u, 604u, true));  /* Return #1 resolves cleanly! */
    dmg = 200u;
    assert(!vol3_fracture_check_lethal_lockout_core(345u, 604u, true, 1u, 120, &dmg)); /* Return #1 lets Ghetsis faint! */
    assert(dmg == 200u);

    /* === 2. Order 1: Act I (Hilbert) -> Act II (Rosa) -> Fracture -> Title -> Act III -> Vault #2 Restore === */
    vol3_save_reset_all();
    vol3_set_active_era(VOL3_ERA_BW1);
    vol3_save_set_campaign_stage(VOL3_STAGE_ACT1);

    /* Accumula Town ideology choice via VOL3_BW1_WORK_IDEOLOGY (0x41F0) */
    vol3_sync_bw1_ideology_from_work(VOL3_IDEOLOGY_TRUTH);
    assert(vol3_save_get_ideology_choice() == VOL3_IDEOLOGY_TRUTH);
    uint16_t *ideo_work = vol3_event_work_get_work_ptr(VOL3_BW1_WORK_IDEOLOGY);
    assert(ideo_work != NULL && *ideo_work == VOL3_IDEOLOGY_TRUTH);

    uint8_t dex1[VOL3_STOCK_DEX_BYTES];
    uint8_t dex2[VOL3_STOCK_DEX_BYTES];
    uint8_t live_dex[VOL3_STOCK_DEX_BYTES];
    init_dex(dex1, 0x03u, 0x07u);
    init_dex(dex2, 0x0Cu, 0x1Cu);

    uint16_t hname[VOL3_PLAYER_NAME_MAX] = { 'H', 'i', 'l', 'b', 'e', 'r', 't', 0 };
    assert(vol3_dex_snapshot_save(VOL3_DEX_SLOT_ACT1, dex1, sizeof(dex1)));
    vol3_save_mark_bw1_completed(0u, 0u, hname);
    assert(vol3_save_get_state()->bw2_intro_pending == VOL3_SCENE_TWO_YEARS_LATER);
    uint8_t fake_bw1[VOL3_PARTY_MON_RAW_BYTES];
    memset(fake_bw1, 0x77, sizeof(fake_bw1));
    vol3_timeskip_archive_bw1_team(fake_bw1, 1u, 0u, 0u, hname);
    assert(!vol3_is_bw1_era());
    vol3_save_clear_bw2_intro_pending();
    vol3_save_set_campaign_stage(VOL3_STAGE_ACT2);
    assert(!vol3_playing_hilbert() && !(vol3_save_get_state()->header_flags & VOL3_HDR_FLAG_HILBERT));

    /* Rosa plays Act II with Dex2 and beats Ghetsis (tr=345, z=604) */
    populate_mock_rosa_act2_save();
    memcpy(live_dex, dex2, sizeof(live_dex));
    bool clear_roster = false, aspertia_spawn = false;
    assert(vol3_fracture_apply_transition_core(
        sMockRosaSave, sizeof(sMockRosaSave), sMockRosaExtra, sizeof(sMockRosaExtra),
        live_dex, sizeof(live_dex), &clear_roster, &aspertia_spawn));
    assert(clear_roster && aspertia_spawn);
    assert(vol3_save_is_act2_fracture_vault_active());
    assert(vol3_save_get_campaign_stage() == VOL3_STAGE_ACT3_JOHTO);
    assert(vol3_save_get_state()->bw2_intro_pending == VOL3_SCENE_ACT3_WAKE);
    assert((vol3_save_get_dex_snapshot_flags() & VOL3_DEX_FLAG_HILBERT_ACTIVE) != 0u);
    assert(live_dex[0x008u] == (0x03u | 0x0Cu)); /* Pokédex never resets: Dex1 | Dex2 preserved! */
    assert(vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT2));

    /* Persist to flash, reload, and clear VOL3_SCENE_ACT3_WAKE on Continue */
    assert(vol3_save_write_to_flash(mock_flash_write, binding));
    vol3_save_reset_all();
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_save_is_act2_fracture_vault_active());
    assert(vol3_save_get_campaign_stage() == VOL3_STAGE_ACT3_JOHTO);
    assert(vol3_save_get_state()->bw2_intro_pending == VOL3_SCENE_ACT3_WAKE);
    assert(vol3_save_get_ideology_choice() == VOL3_IDEOLOGY_TRUTH);
    vol3_save_clear_bw2_intro_pending();
    assert(!vol3_save_take_reunion());
    assert(!vol3_reunited());

    /* Act III Johto: Rosa catches 3 Johto mons + marks Johto species 0x20 in live_dex */
    MockLivePc live_pc;
    memset(&live_pc, 0, sizeof(live_pc));
    live_pc.capacity = 64u;
    for (uint8_t i = 0u; i < 3u; ++i) {
        uint8_t jmon[VOL3_BOX_MON_RAW_BYTES];
        make_mon(jmon, 0x90u, (uint8_t)(i + 1u));
        assert(mock_insert_mon(jmon, &live_pc));
    }
    live_dex[0x008u] |= 0x20u;
    live_dex[0x05Cu] |= 0x20u;

    /* Vault #2 corruption check must fail closed without altering state or live PC! */
    sMockFlash[VOL3_SAVE_TOTAL_BYTES - 1u] ^= 0x80u;
    uint16_t restored = 0u;
    assert(!vol3_fracture_restore_vault2_core(
        &layout, live_dex, sizeof(live_dex), mock_is_occupied, mock_insert_mon, &live_pc, &restored));
    assert(restored == 0u && live_pc.count == 3u);
    assert(vol3_save_is_act2_fracture_vault_active());
    assert(vol3_save_get_campaign_stage() == VOL3_STAGE_ACT3_JOHTO);
    sMockFlash[VOL3_SAVE_TOTAL_BYTES - 1u] ^= 0x80u;

    /* Vault #2 stays shut until Return #1, which only a reunited Rosa can reach. */
    assert(!vol3_fracture_restore_vault2_core(
        &layout, live_dex, sizeof(live_dex), mock_is_occupied, mock_insert_mon, &live_pc, &restored));
    assert(restored == 0u && live_pc.count == 3u && vol3_save_is_act2_fracture_vault_active());
    vol3_save_set_campaign_stage(VOL3_STAGE_ACT3_HILBERT_FOUND);

    /* Valid Return #1 Vault #2 restoration: non-destructive + Dex2 merge + stage advance! */
    assert(vol3_fracture_restore_vault2_core(
        &layout, live_dex, sizeof(live_dex), mock_is_occupied, mock_insert_mon, &live_pc, &restored));
    assert(restored == 8u);
    assert(live_pc.count == 11u); /* 3 Johto mons preserved + 8 Act II mons appended */
    for (uint8_t i = 0u; i < 3u; ++i) {
        assert(live_pc.slots[i][0] == 0x90u && live_pc.slots[i][1] == (uint8_t)(i + 1u));
    }
    assert(live_pc.slots[3][0] == 0x10u && live_pc.slots[3][1] == 1u);   /* Act II Party[0] */
    assert(live_pc.slots[5][0] == 0x10u && live_pc.slots[5][1] == 3u);   /* Act II Party[2] */
    assert(live_pc.slots[6][0] == 0x20u && live_pc.slots[6][1] == 1u);   /* Act II DayCare[1] */
    assert(live_pc.slots[7][0] == 0x30u && live_pc.slots[7][1] == 1u);   /* Act II Box 0 */
    assert(live_pc.slots[10][0] == 0x30u && live_pc.slots[10][1] == 4u); /* Act II Ext Box 35 */
    assert(live_dex[0x008u] == (0x03u | 0x20u | 0x0Cu));                 /* Dex1 | Johto | Dex2 */
    assert(!vol3_save_is_act2_fracture_vault_active());
    assert(vol3_save_get_campaign_stage() == VOL3_STAGE_RETURN1_CLEARED);

    /* Bug A1 & C5 regression: Postgame stage 6 must never be downgraded back to 5,
     * AND True Ending in BW1 era must still flush any pending Vault #2 mons! */
    vol3_save_set_campaign_stage(VOL3_STAGE_TRUE_ENDING);
    vol3_set_active_era(VOL3_ERA_BW1);
    vol3_save_set_act2_fracture_vault_active(true);
    assert(vol3_fracture_restore_vault2_core(
        &layout, live_dex, sizeof(live_dex), mock_is_occupied, mock_insert_mon, &live_pc, &restored));
    assert(vol3_save_get_campaign_stage() == VOL3_STAGE_TRUE_ENDING);
    assert(!vol3_save_is_act2_fracture_vault_active());
    /* H3/H4 regression: SELECT trainer switching blocked in Ilex/Giant Chasm/Accumula pre-True-Ending,
     * allowed in normal Johto zones and everywhere once True Ending is reached. */
    vol3_set_active_era(VOL3_ERA_BW2);
    vol3_save_set_campaign_stage(VOL3_STAGE_ACT3_HILBERT_FOUND);
    assert(vol3_can_switch_trainer_in_zone(1055u));
    assert(!vol3_can_switch_trainer_in_zone(1120u));
    assert(!vol3_can_switch_trainer_in_zone(604u));
    assert(!vol3_can_switch_trainer_in_zone(1677u));
    vol3_save_set_ideology_choice(VOL3_IDEOLOGY_NEGATED);
    vol3_save_set_campaign_stage(VOL3_STAGE_TRUE_ENDING);
    assert(vol3_can_switch_trainer_in_zone(1120u));
    /* C3 regression: Perish Song / Destiny Bond faint lockout guards Ghetsis's final mon in Act II. */
    vol3_save_set_campaign_stage(VOL3_STAGE_ACT2);
    assert(vol3_fracture_check_faint_lockout_core(345u, 604u, true, 1u));
    assert(!vol3_fracture_check_faint_lockout_core(345u, 604u, true, 2u));
    assert(!vol3_fracture_check_faint_lockout_core(345u, 604u, false, 1u));
    vol3_save_set_campaign_stage(VOL3_STAGE_RETURN1_CLEARED);

    /* === 3. Order 2: Act II (Rosa) -> Fracture -> Title -> Act I (Hilbert) -> Title -> Act III === */
    memset(sMockFlash, 0xFF, sizeof(sMockFlash));
    vol3_save_reset_all();
    vol3_set_active_era(VOL3_ERA_BW2);
    vol3_save_set_campaign_stage(VOL3_STAGE_ACT2);
    assert(vol3_save_get_state()->bw1_completed == 0u);

    populate_mock_rosa_act2_save();
    memcpy(live_dex, dex2, sizeof(live_dex));
    clear_roster = true;
    aspertia_spawn = true;
    assert(vol3_fracture_apply_transition_core(
        sMockRosaSave, sizeof(sMockRosaSave), sMockRosaExtra, sizeof(sMockRosaExtra),
        live_dex, sizeof(live_dex), &clear_roster, &aspertia_spawn));
    assert(!clear_roster && !aspertia_spawn);
    assert(vol3_save_is_act2_fracture_vault_active());
    assert(vol3_save_get_campaign_stage() == VOL3_STAGE_ACT2_FRACTURED);
    assert(vol3_save_get_state()->bw2_intro_pending == VOL3_SCENE_MEMORIES);
    assert(vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT2));
    assert(vol3_save_write_to_flash(mock_flash_write, binding));

    /* Continue (VOL3_SCENE_MEMORIES) -> launch Hilbert Act I with blank Dex1, keeping 0x180000 intact */
    assert(vol3_rosa_checkpoint_verify(sizeof(sMockRosaSave), sizeof(sMockRosaExtra)));
    vol3_set_active_era(VOL3_ERA_BW1);
    vol3_save_clear_bw2_intro_pending();
    assert(vol3_playing_hilbert() && (vol3_save_get_state()->header_flags & VOL3_HDR_FLAG_HILBERT));

    /* Hilbert sets Ideals directly through BW1 EventWork 0x41F0 */
    uint16_t *wptr = vol3_event_work_get_work_ptr(VOL3_BW1_WORK_IDEOLOGY);
    assert(wptr != NULL);
    *wptr = VOL3_IDEOLOGY_IDEALS;
    assert(vol3_save_get_ideology_choice() == VOL3_IDEOLOGY_IDEALS);

    /* Hilbert finishes Act I -> must queue VOL3_SCENE_RETURN (not VOL3_SCENE_TWO_YEARS_LATER) */
    vol3_save_mark_bw1_completed(0u, 2u, hname);
    assert(vol3_save_get_state()->bw1_completed == 1u);
    assert(vol3_save_get_state()->bw2_intro_pending == VOL3_SCENE_RETURN);
    vol3_timeskip_archive_bw1_team(fake_bw1, 1u, 0u, 2u, hname);
    assert(!vol3_is_bw1_era());
    assert(vol3_save_get_state()->bw2_intro_pending == VOL3_SCENE_RETURN);

    /* Continue (VOL3_SCENE_RETURN) -> restore Rosa 0x180000 non-destructively + swap Dex1 + Act III */
    uint8_t restored_save[MOCK_SAVE_SIZE];
    uint8_t restored_extra[MOCK_EXTRA_SIZE];
    memset(restored_save, 0, sizeof(restored_save));
    memset(restored_extra, 0, sizeof(restored_extra));
    memcpy(live_dex, dex1, sizeof(live_dex)); /* Starts as Hilbert's live BW1 Dex1 */

    assert(vol3_fracture_apply_return_from_act1_core(
        restored_save, sizeof(restored_save), restored_extra, sizeof(restored_extra),
        live_dex, sizeof(live_dex), &clear_roster, &aspertia_spawn));
    assert(clear_roster && aspertia_spawn);
    assert(restored_save[0] == 0x5Au && restored_extra[MOCK_EXTRA_SIZE - 1u] == 0xC3u);
    assert(vol3_save_is_act2_fracture_vault_active()); /* Vault #2 NOT erased! */
    assert(vol3_rosa_checkpoint_verify(sizeof(sMockRosaSave), sizeof(sMockRosaExtra)));
    assert(vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT1));
    assert(live_dex[0x008u] == (0x03u | 0x0Cu)); /* Pokédex never resets: Dex1 | Dex2 preserved! */
    assert((vol3_save_get_dex_snapshot_flags() & VOL3_DEX_FLAG_HILBERT_ACTIVE) != 0u);
    assert(vol3_save_get_campaign_stage() == VOL3_STAGE_ACT3_JOHTO);
    vol3_save_clear_bw2_intro_pending();
    assert(!vol3_playing_hilbert() && !(vol3_save_get_state()->header_flags & VOL3_HDR_FLAG_HILBERT));
    assert(!vol3_save_take_reunion()); /* Vault #1 stays sealed until True Ending! */
    assert(!vol3_reunited());

    /* Verify Order 2 Act II dragon coin flip + contradiction paradox + flash persistence */
    uint8_t seen_b2 = 0u, seen_w2 = 0u;
    for (uint32_t seed = 0u; seed < 32u; ++seed) {
        uint8_t rolled = vol3_save_roll_act2_dragon_coinflip(seed);
        if (rolled == VOL3_ACT2_DRAGON_BLACK2) seen_b2 = 1u;
        if (rolled == VOL3_ACT2_DRAGON_WHITE2) seen_w2 = 1u;
    }
    assert(seen_b2 && seen_w2);
    /* Lock Order 2 Act II to Black 2 while Act I picked Ideals -> dragon paradox is true! */
    vol3_save_set_act2_dragon_version(VOL3_ACT2_DRAGON_BLACK2);
    assert(vol3_save_get_act2_dragon_version() == VOL3_ACT2_DRAGON_BLACK2);
    assert(vol3_save_has_dragon_paradox());
    /* Lock to White 2 matching Act I Ideals -> no paradox */
    vol3_save_set_act2_dragon_version(VOL3_ACT2_DRAGON_WHITE2);
    assert(!vol3_save_has_dragon_paradox());
    /* Negate ideology on Return #2 & verify flash persistence (dragon lock persists!) */
    vol3_save_set_act2_dragon_version(VOL3_ACT2_DRAGON_BLACK2);
    vol3_sync_bw1_ideology_from_work(VOL3_IDEOLOGY_NEGATED);
    assert(vol3_save_get_ideology_choice() == VOL3_IDEOLOGY_NEGATED);
    assert(vol3_save_write_to_flash(mock_flash_write, binding));
    vol3_save_reset_all();
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_save_get_ideology_choice() == VOL3_IDEOLOGY_NEGATED);
    assert(vol3_save_get_act2_dragon_version() == VOL3_ACT2_DRAGON_BLACK2);
    assert(vol3_save_is_act2_fracture_vault_active());
    assert(vol3_save_get_campaign_stage() == VOL3_STAGE_ACT3_JOHTO);

    return 0;
}
"""
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            main_c = tdir / "test_vol3_fracture.c"
            bin_path = tdir / "test_vol3_fracture"
            main_c.write_text(harness, encoding="utf-8")
            cmd = [
                "cc",
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-DBB2_HOST_TEST",
                f"-I{ROOT / 'compat/boundless-vol3/src'}",
                f"-I{ROOT / 'compat/boundless-b2/src'}",
                str(main_c),
                str(ROOT / "compat/boundless-vol3/src/vol3_save_timeskip.c"),
                str(ROOT / "compat/boundless-vol3/src/vol3_fracture.c"),
                str(ROOT / "compat/boundless-b2/src/bb2_sha256.c"),
                "-o",
                str(bin_path),
            ]
            subprocess.run(cmd, check=True)
            subprocess.run([str(bin_path)], check=True)

    def test_vol3_reunion_c_host(self):
        harness = r"""
#include <assert.h>
#include <string.h>
#include "vol3_reunion.h"

static uint8_t flash[VOL3_SAVE_TOTAL_BYTES], live[40][VOL3_REUNION_TRAY_BYTES], parked[40][VOL3_REUNION_TRAY_BYTES];
static bool rd(uint32_t a, void *d, uint32_t n) { memcpy(d, flash + a, n); return a + n <= sizeof(flash); }
static bool wr(uint32_t a, const void *s, uint32_t n) { memcpy(flash + a, s, n); return a + n <= sizeof(flash); }
static bool occupied(const uint8_t *m) { return m[0] != 0; }
static void clear(uint8_t *m) { memset(m, 0, VOL3_BOX_MON_RAW_BYTES); }
static void put(uint8_t (*b)[VOL3_REUNION_TRAY_BYTES], unsigned slot, uint8_t who, unsigned id)
{
    uint8_t *m = b[slot / 30] + slot % 30 * VOL3_BOX_MON_RAW_BYTES;
    memset(m, who, VOL3_BOX_MON_RAW_BYTES);
    m[1] = (uint8_t)id; m[2] = (uint8_t)(id >> 8);
}
static unsigned seen(uint8_t who, unsigned id)
{
    unsigned n = 0;
    for (unsigned s = 0; s < 1200; ++s) {
        uint8_t *m = live[s / 30] + s % 30 * VOL3_BOX_MON_RAW_BYTES;
        n += m[0] == who && m[1] == (uint8_t)id && m[2] == (uint8_t)(id >> 8);
    }
    return n;
}
/* `gap` spreads a collection out so that it leaves empty slots behind. */
static uint8_t run(Vol3ReunionBoxes *b, unsigned rosa, unsigned rgap, unsigned his, unsigned hgap, unsigned team)
{
    static uint8_t party[6][VOL3_BOX_MON_RAW_BYTES];
    memset(live, 0, sizeof(live)); memset(parked, 0, sizeof(parked)); memset(b, 0, sizeof(*b));
    for (unsigned i = 0; i < rosa; ++i) put(parked, i * rgap, 'R', i);
    for (unsigned i = 0; i < his; ++i) put(live, i * hgap, 'H', i);
    for (unsigned i = 0; i < team; ++i) { memset(party[i], 'T', sizeof(party[i])); party[i][1] = (uint8_t)i; party[i][2] = 0; }
    for (unsigned t = 0; t < 40; ++t) b->trays[t] = live[t];
    b->party = (const uint8_t (*)[VOL3_BOX_MON_RAW_BYTES])party; b->party_count = (uint8_t)team;
    b->parked = (const uint8_t (*)[VOL3_REUNION_TRAY_BYTES])parked; b->occupied = occupied; b->clear = clear;
    uint8_t layout = vol3_reunion_merge_boxes(b);
    if (layout != VOL3_REUNION_FULL) {
        unsigned total = 0;
        for (unsigned s = 0; s < 1200; ++s) total += occupied(live[s / 30] + s % 30 * VOL3_BOX_MON_RAW_BYTES);
        assert(total == rosa + his + team);
        for (unsigned i = 0; i < rosa; ++i) assert(seen('R', i) == 1);
        for (unsigned i = 0; i < his; ++i) assert(seen('H', i) == 1);
        for (unsigned i = 0; i < team; ++i) assert(seen('T', i) == 1);
    }
    return layout;
}

int main(void)
{
    const uint16_t rosa[8] = {'R','o','s','a',0xffff,1};
    const uint16_t same[8] = {'R','o','s','a',0,2};
    const uint16_t hilbert[8] = {'H','i','l','b','e','r','t',0xffff};
    assert(vol3_same_trainer_name(rosa, same));
    assert(!vol3_same_trainer_name(rosa, hilbert));
    assert(vol3_distinct_trainer_id(17, 42) == 17);
    for (uint32_t id = 0; id <= 0xffff; ++id) {
        assert((uint16_t)vol3_distinct_trainer_id(id, id) != id);
        assert((uint16_t)vol3_distinct_trainer_id(id | 0xabcd0000u, id) != id);
    }
    static Vol3ReunionBoxes b;
    /* Rosa's 40 across 4 boxes stay put, his six get box 5, and his own gaps survive in boxes 6..8. */
    assert(run(&b, 40, 3, 25, 3, 6) == VOL3_REUNION_SEPARATE);
    assert(b.hilbert_first_tray == 4 && b.hilbert_tray_count == 4);
    for (unsigned i = 0; i < 40; ++i) assert(live[i * 3 / 30][i * 3 % 30 * VOL3_BOX_MON_RAW_BYTES] == 'R');
    for (unsigned i = 0; i < 6; ++i) assert(live[4][i * VOL3_BOX_MON_RAW_BYTES] == 'T');
    for (unsigned i = 0; i < 25; ++i) assert(live[5 + i * 3 / 30][i * 3 % 30 * VOL3_BOX_MON_RAW_BYTES] == 'H');
    assert(run(&b, 0, 1, 0, 1, 6) == VOL3_REUNION_SEPARATE && b.hilbert_first_tray == 0 && b.hilbert_tray_count == 1);
    assert(run(&b, 9, 1, 0, 1, 0) == VOL3_REUNION_SEPARATE && b.hilbert_first_tray == VOL3_REUNION_NO_TRAY);
    /* 20 + 1 + 20 boxes don't fit in 40, but his 599 do without their gaps. */
    assert(run(&b, 600, 1, 300, 2, 6) == VOL3_REUNION_COMPACT && b.hilbert_first_tray == 20 && b.hilbert_tray_count == 11);
    assert(live[20][0] == 'T' && live[20][6 * VOL3_BOX_MON_RAW_BYTES] == 'H');
    /* Rosa has one Pokémon in box 40: only packing everyone fits. */
    assert(run(&b, 400, 2, 700, 1, 6) == VOL3_REUNION_PACKED && b.hilbert_first_tray == VOL3_REUNION_NO_TRAY);
    assert(run(&b, 600, 1, 594, 1, 6) == VOL3_REUNION_COMPACT);
    assert(run(&b, 594, 2, 600, 1, 6) == VOL3_REUNION_PACKED);
    /* One too many: refused before anything moves. */
    assert(run(&b, 595, 2, 600, 1, 6) == VOL3_REUNION_FULL);
    for (unsigned i = 0; i < 600; ++i) assert(live[i / 30][i % 30 * VOL3_BOX_MON_RAW_BYTES] == 'H');

    assert(vol3_reunion_stack_room(0, 5, false) == 5 && vol3_reunion_stack_room(990, 50, false) == 9);
    assert(vol3_reunion_stack_room(999, 1, false) == 0 && vol3_reunion_stack_room(1000, 1, false) == 0);
    assert(vol3_reunion_stack_room(0, 3, true) == 1 && vol3_reunion_stack_room(1, 1, true) == 0);
    assert(vol3_reunion_item_is_unique(641) && !vol3_reunion_item_is_unique(242));
    assert(vol3_reunion_item_is_dropped(616) && vol3_reunion_item_is_dropped(422) && !vol3_reunion_item_is_dropped(483));
    assert(vol3_reunion_join_cash(1000, 2000) == 3000 && vol3_reunion_join_cash(9999999, 1) == 9999999);
    assert(vol3_reunion_join_cash(0xFFFFFFFFu, 0xFFFFFFFFu) == 9999999);

    /* Parking uses the vault slot that does not hold Hilbert's Act I team, and fails closed. */
    vol3_save_set_flash_io(rd, wr);
    vol3_save_reset_all();
    static uint8_t mon[VOL3_BOX_MON_RAW_BYTES] = { 7 }, back[VOL3_BOX_MON_RAW_BYTES], blob[0x2BF00], out[64];
    for (unsigned gen = 1; gen <= 2; ++gen) {
        assert(vol3_vault_write_begin(wr) && vol3_vault_write_mon(wr, mon) && vol3_vault_write_commit(wr));
        memset(blob, 0x40 + (int)gen, sizeof(blob));
        const Vol3ParkPart parts[2] = { { blob, 100 }, { blob, sizeof(blob) - 100 } };
        assert(vol3_park_write(parts, 2) && vol3_park_verify(sizeof(blob)) && !vol3_park_verify(sizeof(blob) - 1));
        assert(vol3_surplus_bag_save(blob, 0x9ec));
        assert(vol3_vault_read_begin(rd) == 1 && vol3_vault_read_mon(rd, 0, back) && !memcmp(mon, back, sizeof(mon)));
        assert(vol3_park_verify(sizeof(blob)) && vol3_park_read(sizeof(blob) - 64, out, 64) && out[0] == 0x40 + (int)gen);
        flash[vol3_save_park_base() + 0x1000] ^= 1;
        assert(!vol3_park_verify(sizeof(blob)));
    }
    const Vol3ParkPart too_big = { blob, VOL3_PARK_PAYLOAD_LIMIT };
    assert(!vol3_park_write(&too_big, 1));

    /* Saves where Hilbert already joined at Dragon's Den keep going from the lit shrine. */
    vol3_save_reset_all();
    vol3_save_set_campaign_stage(VOL3_STAGE_ACT3_HILBERT_FOUND);
    assert(vol3_save_get_act3_chapter() == VOL3_ACT3_CH_SHRINE_LIT && !vol3_escape_active());
    vol3_save_reset_all();
    vol3_save_set_campaign_stage(VOL3_STAGE_ACT3_JOHTO);
    assert(vol3_save_get_act3_chapter() == VOL3_ACT3_CH_START);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as td:
            main_c, bin_path = Path(td) / "test_vol3_reunion.c", Path(td) / "test_vol3_reunion"
            main_c.write_text(harness, encoding="utf-8")
            subprocess.run([
                "cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined", "-DBB2_HOST_TEST",
                f"-I{ROOT / 'compat/boundless-vol3/src'}", f"-I{ROOT / 'compat/boundless-b2/src'}", str(main_c),
                str(ROOT / "compat/boundless-vol3/src/vol3_reunion.c"),
                str(ROOT / "compat/boundless-vol3/src/vol3_save_timeskip.c"),
                str(ROOT / "compat/boundless-b2/src/bb2_sha256.c"), "-o", str(bin_path),
            ], check=True)
            subprocess.run([str(bin_path)], check=True)

    def test_vol3_full_story_runtime_dual_orders_c_host(self):
        harness = r"""
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "vol3_fracture.h"

static uint8_t binding[32] = { 0x55, 0x66, 0x77, 0x88 };
static uint8_t sMockFlash[VOL3_SAVE_TOTAL_BYTES];

static bool mock_flash_read(uint32_t addr, void *dst, uint32_t len) {
    if (addr + len > sizeof(sMockFlash)) return false;
    memcpy(dst, sMockFlash + addr, len);
    return true;
}

static bool mock_flash_write(uint32_t addr, const void *src, uint32_t len) {
    if (addr + len > sizeof(sMockFlash)) return false;
    memcpy(sMockFlash + addr, src, len);
    return true;
}

enum {
    MOCK_PARTY_COUNT_OFF = 64u,
    MOCK_PARTY_MONS_OFF  = 68u,
    MOCK_DAYCARE_OFF     = 2048u,
    MOCK_DC_SLOT_STRIDE  = 244u,
    MOCK_BOXES_BASE_OFF  = 4096u,
    MOCK_BOX_COUNT       = 40u,
    MOCK_SLOTS_PER_BOX   = 30u,
    MOCK_TRAY_BYTES      = MOCK_SLOTS_PER_BOX * VOL3_BOX_MON_RAW_BYTES,
    MOCK_SAVE_SIZE       = MOCK_BOXES_BASE_OFF + (MOCK_BOX_COUNT * MOCK_TRAY_BYTES),
    MOCK_EXTRA_SIZE      = 512u
};

static uint8_t sMockRosaSave[MOCK_SAVE_SIZE];
static uint8_t sMockRosaExtra[MOCK_EXTRA_SIZE];
static uint32_t sMockTrayOffsets[MOCK_BOX_COUNT];

typedef struct {
    uint8_t slots[64][VOL3_BOX_MON_RAW_BYTES];
    uint16_t count;
    uint16_t capacity;
} MockLivePc;

static bool mock_is_occupied(const uint8_t mon[VOL3_BOX_MON_RAW_BYTES], void *ctx) {
    (void)ctx;
    return mon[0] != 0u || mon[1] != 0u;
}

static bool mock_insert_mon(const uint8_t mon[VOL3_BOX_MON_RAW_BYTES], void *ctx) {
    MockLivePc *pc = (MockLivePc *)ctx;
    if (pc->count >= pc->capacity) {
        return false;
    }
    memcpy(pc->slots[pc->count++], mon, VOL3_BOX_MON_RAW_BYTES);
    return true;
}

static void make_mon(uint8_t out[VOL3_BOX_MON_RAW_BYTES], uint8_t tag, uint8_t seq) {
    memset(out, tag, VOL3_BOX_MON_RAW_BYTES);
    out[0] = tag;
    out[1] = seq;
    out[135] = (uint8_t)(tag ^ seq);
}

static void init_mock_layout(Vol3Vault2Layout *layout) {
    for (uint32_t t = 0u; t < MOCK_BOX_COUNT; ++t) {
        sMockTrayOffsets[t] = MOCK_BOXES_BASE_OFF + (t * MOCK_TRAY_BYTES);
    }
    memset(layout, 0, sizeof(*layout));
    layout->save_size = MOCK_SAVE_SIZE;
    layout->extra_size = MOCK_EXTRA_SIZE;
    layout->party_count_offset = MOCK_PARTY_COUNT_OFF;
    layout->party_mons_offset = MOCK_PARTY_MONS_OFF;
    layout->party_mon_stride = VOL3_PARTY_MON_RAW_BYTES;
    layout->box_tray_count = MOCK_BOX_COUNT;
    layout->box_tray_offsets = sMockTrayOffsets;
    layout->box_slots_per_tray = MOCK_SLOTS_PER_BOX;
    layout->has_daycare = true;
    layout->daycare_used_offsets[0] = MOCK_DAYCARE_OFF;
    layout->daycare_pkm_offsets[0] = MOCK_DAYCARE_OFF + 4u;
    layout->daycare_used_offsets[1] = MOCK_DAYCARE_OFF + MOCK_DC_SLOT_STRIDE;
    layout->daycare_pkm_offsets[1] = MOCK_DAYCARE_OFF + MOCK_DC_SLOT_STRIDE + 4u;
}

static void populate_mock_rosa_act2_save(void) {
    memset(sMockRosaSave, 0, sizeof(sMockRosaSave));
    memset(sMockRosaExtra, 0x3Cu, sizeof(sMockRosaExtra));
    sMockRosaSave[0] = 0x5Au;
    sMockRosaExtra[MOCK_EXTRA_SIZE - 1u] = 0xC3u;

    /* 3 Act II Party mons (tag 0x10) */
    int32_t party_count = 3;
    memcpy(sMockRosaSave + MOCK_PARTY_COUNT_OFF, &party_count, sizeof(party_count));
    for (uint8_t i = 0u; i < 3u; ++i) {
        uint8_t mon[VOL3_BOX_MON_RAW_BYTES];
        make_mon(mon, 0x10u, (uint8_t)(i + 1u));
        memcpy(sMockRosaSave + MOCK_PARTY_MONS_OFF + (i * VOL3_PARTY_MON_RAW_BYTES), mon, sizeof(mon));
    }
    /* 1 Act II Day Care mon (tag 0x20) */
    uint32_t dc_used = 1u;
    memcpy(sMockRosaSave + MOCK_DAYCARE_OFF + MOCK_DC_SLOT_STRIDE, &dc_used, sizeof(dc_used));
    {
        uint8_t mon[VOL3_BOX_MON_RAW_BYTES];
        make_mon(mon, 0x20u, 1u);
        memcpy(sMockRosaSave + MOCK_DAYCARE_OFF + MOCK_DC_SLOT_STRIDE + 4u, mon, sizeof(mon));
    }
    /* 4 Act II PC Box mons (tag 0x30) including extended Box 35 */
    const uint32_t trays[4] = { 0u, 7u, 23u, 35u };
    const uint32_t slots[4] = { 0u, 14u, 29u, 5u };
    for (uint8_t i = 0u; i < 4u; ++i) {
        uint8_t mon[VOL3_BOX_MON_RAW_BYTES];
        make_mon(mon, 0x30u, (uint8_t)(i + 1u));
        uint32_t off = sMockTrayOffsets[trays[i]] + (slots[i] * VOL3_BOX_MON_RAW_BYTES);
        memcpy(sMockRosaSave + off, mon, sizeof(mon));
    }
}

static void archive_hilbert_vault1_5_mons(const uint16_t *hname, uint8_t starter) {
    assert(vol3_vault_write_begin(mock_flash_write));
    for (uint8_t i = 0u; i < 5u; ++i) {
        uint8_t hmon[VOL3_BOX_MON_RAW_BYTES];
        make_mon(hmon, 0x70u, (uint8_t)(i + 1u));
        assert(vol3_vault_write_mon(mock_flash_write, hmon));
    }
    assert(vol3_vault_write_commit(mock_flash_write));
    assert(vol3_save_get_state()->vault_mon_count == 5u);

    uint8_t hof_raw[VOL3_PARTY_MON_RAW_BYTES];
    memset(hof_raw, 0x70, sizeof(hof_raw));
    vol3_timeskip_archive_bw1_team(hof_raw, 1u, 0u, starter, hname);
    uint8_t bw1_events[1246];
    memset(bw1_events, 0x11, sizeof(bw1_events));
    vol3_store_events(bw1_events);
    uint8_t partner[32];
    memset(partner, 0x22, sizeof(partner));
    vol3_set_partner(partner, 0);
}

static void claim_vault1_into_pc(MockLivePc *pc) {
    assert(vol3_vault1_is_claimable());
    assert(vol3_legacy_box_has_unclaimed_team());
    uint16_t count = vol3_vault_read_begin(mock_flash_read);
    assert(count == 5u);
    for (uint16_t i = 0u; i < count; ++i) {
        uint8_t got[VOL3_BOX_MON_RAW_BYTES];
        assert(vol3_vault_read_mon(mock_flash_read, i, got));
        assert(mock_insert_mon(got, pc));
    }
    vol3_save_set_vault_claimed_count(count);
    vol3_legacy_box_mark_claimed();
    assert(!vol3_legacy_box_has_unclaimed_team());
}

static void init_dex(uint8_t dex[VOL3_STOCK_DEX_BYTES], uint8_t caught_mask, uint8_t seen_mask) {
    memset(dex, 0, VOL3_STOCK_DEX_BYTES);
    uint32_t magic = 0xbeefcafeu;
    uint32_t flags = (1u << 2);
    memcpy(dex, &magic, 4u);
    memcpy(dex + 4u, &flags, 4u);
    dex[0x008u] = caught_mask;
    dex[0x05Cu] = seen_mask;
    dex[0x1ACu] = seen_mask;
}

static uint16_t read_vwork(uint16_t id) {
    uint16_t *p = vol3_event_work_get_work_ptr(id);
    assert(p != NULL);
    assert(vol3_story_work_id_from_ptr(p) == id);
    return *p;
}

static uint16_t write_vwork(uint16_t id, uint16_t val, uint8_t *live_dex, uint16_t *out_warp) {
    uint16_t *p = vol3_event_work_get_work_ptr(id);
    assert(p != NULL);
    uint16_t mapped = vol3_story_work_id_from_ptr(p);
    assert(mapped == id);
    uint16_t res = vol3_story_write_virtual_work_core(mapped, val, live_dex, VOL3_STOCK_DEX_BYTES, out_warp);
    *p = res;
    return res;
}

static void run_act3_to_true_ending(
    const Vol3Vault2Layout *layout,
    uint8_t live_dex[VOL3_STOCK_DEX_BYTES],
    uint8_t johto_dex_bit,
    uint8_t expected_initial_ideology)
{
    uint16_t warp = 0u;
    assert(!vol3_is_bw1_era());
    assert(!vol3_reunited());
    assert(read_vwork(VOL3_WORK_CAMPAIGN_STAGE) == VOL3_STAGE_ACT3_JOHTO);
    assert(read_vwork(VOL3_WORK_IDEOLOGY_CHOICE) == expected_initial_ideology);
    assert(!vol3_can_cross_era_to_zone(VOL3_BW1_ACCUMULA_ZONE));
    assert(!vol3_can_cross_era_to_zone(VOL3_BW1_NUVEMA_EXT_ZONE));

    /* Premature Return #1, Return #2, and True Ending actions must fail closed. */
    assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_RETURN1_GIANT_CHASM, live_dex, &warp) == 0u);
    assert(warp == 0u && read_vwork(VOL3_WORK_STORY_ACTION) == 0u);
    assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_RETURN2_ACCUMULA, live_dex, &warp) == 0u);
    assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_TRUE_ENDING, live_dex, &warp) == 0u);
    assert(!vol3_reunited());

    /* Act III footing + fresh Johto team (4 mons, tag 0x90) + Johto Pokédex entries */
    assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_ACT3_FOOTING, live_dex, &warp) == 1u);
    assert(read_vwork(VOL3_WORK_STORY_ACTION) == 1u);

    MockLivePc live_pc;
    memset(&live_pc, 0, sizeof(live_pc));
    live_pc.capacity = 64u;
    for (uint8_t i = 0u; i < 4u; ++i) {
        uint8_t jmon[VOL3_BOX_MON_RAW_BYTES];
        make_mon(jmon, 0x90u, (uint8_t)(i + 1u));
        assert(mock_insert_mon(jmon, &live_pc));
    }
    live_dex[0x008u] |= johto_dex_bit;
    live_dex[0x05Cu] |= johto_dex_bit;
    live_dex[0x1ACu] |= johto_dex_bit;

    /* Dragon's Den only sends N and Hilbert ahead to Ilex: he joins after the Power Plant escape. */
    assert(read_vwork(VOL3_WORK_ACT3_CHAPTER) == VOL3_ACT3_CH_START);
    assert(write_vwork(VOL3_WORK_ACT3_CHAPTER, VOL3_ACT3_CH_SIEGE, live_dex, &warp) == VOL3_ACT3_CH_SIEGE);
    assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_ESCAPE_BEGIN, live_dex, &warp) == 0u);
    assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_ESCAPE_JOIN, live_dex, &warp) == 0u);
    assert(!vol3_vault1_is_claimable());
    assert(!vol3_can_switch_trainer());
    assert(read_vwork(VOL3_WORK_PLAYING_HILBERT) == 0u);
    assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_GAG_ENDING, live_dex, &warp) == 1u);
    assert(write_vwork(VOL3_WORK_ACT3_CHAPTER, VOL3_ACT3_CH_KIDNAPPED, live_dex, &warp) == VOL3_ACT3_CH_KIDNAPPED);
    assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_GAG_ENDING, live_dex, &warp) == 1u);
    assert(warp == 0u);
    assert(write_vwork(VOL3_WORK_ACT3_CHAPTER, VOL3_ACT3_CH_KANTO, live_dex, &warp) == VOL3_ACT3_CH_KANTO);
    assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_ESCAPE_BEGIN, live_dex, &warp) == 1u);
    assert(warp == VOL3_POWER_PLANT_CELLS_ZONE_ID);
    {
        /* Playing Hilbert again, but alone: no SELECT and no shared vault yet. */
        uint8_t live_info[32], hilbert_info[32], rosa_info[32];
        memset(rosa_info, 0x11, sizeof(rosa_info));
        memset(hilbert_info, 0x22, sizeof(hilbert_info));
        memcpy(live_info, rosa_info, sizeof(live_info));
        vol3_set_partner(hilbert_info, 0);
        vol3_save_reunion()->escape_phase = VOL3_ESCAPE_ACTIVE;
        (void)vol3_swap_partner(live_info, 0);
        assert(vol3_playing_hilbert() && !memcmp(live_info, hilbert_info, sizeof(live_info)));
        assert(!vol3_can_switch_trainer() && !vol3_partner_unlocked() && !vol3_vault1_is_claimable());
        assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_ESCAPE_JOIN, live_dex, &warp) == 1u);
        assert(warp == VOL3_POWER_PLANT_HALL_ZONE_ID);
        (void)vol3_swap_partner(live_info, 0);
        vol3_save_reunion()->escape_phase = VOL3_ESCAPE_JOINED;
        vol3_save_set_act3_chapter(VOL3_ACT3_CH_JOINED);
        vol3_save_set_campaign_stage(VOL3_STAGE_ACT3_HILBERT_FOUND);
    }
    assert(read_vwork(VOL3_WORK_CAMPAIGN_STAGE) == VOL3_STAGE_ACT3_HILBERT_FOUND);
    assert(vol3_vault1_is_claimable());
    assert(vol3_can_switch_trainer());
    assert(!vol3_playing_hilbert());
    assert(read_vwork(VOL3_WORK_PLAYING_HILBERT) == 0u);
    /* Verify Select-menu trainer switching toggles vol3_playing_hilbert() & VOL3_WORK_PLAYING_HILBERT cleanly at stage 4,
     * and that climax zones block manual SELECT while keeping partner system unlocked for Return #1/#2 warps. */
    {
        uint8_t rosa_info[32], hilbert_info[32];
        memset(rosa_info, 0x11, sizeof(rosa_info));
        memset(hilbert_info, 0x22, sizeof(hilbert_info));
        assert(vol3_partner_unlocked());
        assert(!vol3_can_switch_trainer_in_zone(1120u));
        assert(!vol3_can_switch_trainer_in_zone(604u));
        vol3_set_partner(hilbert_info, 5);
        uint8_t active[32];
        memcpy(active, rosa_info, sizeof(active));
        assert(vol3_swap_partner(active, 2) == 5);
        assert(!memcmp(active, hilbert_info, sizeof(active)));
        assert(!memcmp(vol3_save_get_state()->partner, rosa_info, sizeof(active)));
        assert(vol3_playing_hilbert());
        assert(read_vwork(VOL3_WORK_PLAYING_HILBERT) == 1u);
        assert(vol3_swap_partner(active, 7) == 2);
        assert(!memcmp(active, rosa_info, sizeof(active)));
        assert(!memcmp(vol3_save_get_state()->partner, hilbert_info, sizeof(active)));
        assert(!vol3_playing_hilbert());
        assert(read_vwork(VOL3_WORK_PLAYING_HILBERT) == 0u);
    }
    assert(!vol3_reunited());
    assert(!vol3_can_cross_era_to_zone(VOL3_BW1_ACCUMULA_ZONE));

    /* Celebi can't send anyone back until Ho-Oh has lit the shrine again. */
    assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_RETURN1_GIANT_CHASM, live_dex, &warp) == 0u);
    assert(write_vwork(VOL3_WORK_ACT3_CHAPTER, VOL3_ACT3_CH_SHRINE_LIT, live_dex, &warp) == VOL3_ACT3_CH_SHRINE_LIT);

    /* Ilex Shrine Return #1: constrained warp into Giant Chasm (z=604) */
    assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_RETURN1_GIANT_CHASM, live_dex, &warp) == 1u);
    assert(warp == VOL3_GIANT_CHASM_CAVE_ZONE_ID);
    assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_RETURN2_ACCUMULA, live_dex, &warp) == 0u);
    assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_TRUE_ENDING, live_dex, &warp) == 0u);

    /* Giant Chasm Return #1 Ghetsis (tr=345, z=604): Act II fracture does NOT fire; Return #1 DOES fire on win! */
    assert(!vol3_fracture_should_trigger_for_state(345u, 604u, true));
    assert(!vol3_fracture_should_trigger_return1_for_state(345u, 604u, false));
    assert(vol3_fracture_should_trigger_return1_for_state(345u, 604u, true));

    uint16_t restored = 0u;
    assert(vol3_fracture_restore_vault2_core(
        layout, live_dex, VOL3_STOCK_DEX_BYTES, mock_is_occupied, mock_insert_mon, &live_pc, &restored));
    assert(restored == 8u);
    assert(live_pc.count == 12u); /* 4 Johto + 8 Act II Rosa mons */
    assert(!vol3_save_is_act2_fracture_vault_active());
    assert(read_vwork(VOL3_WORK_CAMPAIGN_STAGE) == VOL3_STAGE_RETURN1_CLEARED);
    assert(!vol3_reunited()); /* Still locked during RETURN1_CLEARED! */

    claim_vault1_into_pc(&live_pc);

    /* Before the sacrifice, check every recovered partner: 4 Johto + 8 Act II + 5 Act I = 17 mons! */
    assert(live_pc.count == 17u);
    uint8_t count_act1 = 0u, count_act2_party = 0u, count_act2_dc = 0u, count_act2_pc = 0u, count_johto = 0u;
    for (uint16_t i = 0u; i < live_pc.count; ++i) {
        switch (live_pc.slots[i][0]) {
        case 0x70u: count_act1++; break;
        case 0x10u: count_act2_party++; break;
        case 0x20u: count_act2_dc++; break;
        case 0x30u: count_act2_pc++; break;
        case 0x90u: count_johto++; break;
        default: assert(0 && "Unexpected mon tag");
        }
    }
    assert(count_act1 == 5u);
    assert(count_act2_party == 3u);
    assert(count_act2_dc == 1u);
    assert(count_act2_pc == 4u);
    assert(count_johto == 4u);

    /* Constrained Return #2 Celebi warp: ONLY Accumula Town (1677) allowed into BW1! */
    assert(vol3_can_cross_era_to_zone(VOL3_BW1_ACCUMULA_ZONE));
    assert(!vol3_can_cross_era_to_zone(VOL3_BW1_NUVEMA_EXT_ZONE));
    assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_RETURN2_ACCUMULA, live_dex, &warp) == 1u);
    assert(warp == VOL3_BW1_ACCUMULA_ZONE);
    assert(read_vwork(VOL3_WORK_CAMPAIGN_STAGE) == VOL3_STAGE_RETURN1_CLEARED);

    uint8_t bw2_events[1246];
    memset(bw2_events, 0x33, sizeof(bw2_events));
    vol3_cross_time(bw2_events, 62u);
    assert(vol3_is_bw1_era());
    assert(read_vwork(VOL3_WORK_CAMPAIGN_STAGE) == VOL3_STAGE_RETURN1_CLEARED);
    assert(!vol3_can_switch_trainer()); /* Locked to Hilbert during constrained Return #2 */
    assert(vol3_playing_hilbert());
    assert(read_vwork(VOL3_WORK_PLAYING_HILBERT) == 1u);
    assert(vol3_can_cross_era_to_zone(427u)); /* Clean return to BW2 allowed */
    assert(!vol3_reunited());

    /* A full PC can leave trades in either vault until after the ending. */
    vol3_save_set_act2_fracture_vault_active(true);
    vol3_save_set_vault_claimed_count(2u);
    /* Verify each ending survives a reload, then reset the stage and era for the next answer. */
    assert(vol3_save_write_to_flash(mock_flash_write, binding));
    for (uint8_t answer = VOL3_IDEOLOGY_TRUTH; answer <= VOL3_IDEOLOGY_IDEALS; ++answer) {
        bool same = answer == expected_initial_ideology;
        assert(write_vwork(VOL3_WORK_IDEOLOGY_CHOICE, answer, live_dex, NULL) == answer);
        assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_TRUE_ENDING, live_dex, &warp) == 1u);
        if (!same) vol3_cross_time(bw2_events, 0u);
        assert(vol3_save_write_to_flash(mock_flash_write, binding));
        vol3_save_reset_all();
        assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
        assert(vol3_ending() == (same ? VOL3_ENDING_HILBERT : VOL3_ENDING_ROSA));
        assert(vol3_save_is_act2_fracture_vault_active());
        assert(vol3_save_get_vault_claimed_count() == 2u);
        assert(vol3_playing_hilbert() == same);
        assert(vol3_is_bw1_era() == same);
        assert(!vol3_reunited() && !vol3_can_switch_trainer());
        assert(!vol3_can_cross_era_to_zone(same ? 427u : VOL3_BW1_NUVEMA_EXT_ZONE));
        assert(read_vwork(VOL3_WORK_BW1_IDEOLOGY) == expected_initial_ideology);
        assert(read_vwork(VOL3_WORK_IDEOLOGY_CHOICE) == answer);
        assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_TRUE_ENDING, live_dex, &warp) == 0u);
        vol3_save_set_campaign_stage(VOL3_STAGE_RETURN1_CLEARED);
        vol3_set_active_era(VOL3_ERA_BW1);
    }
    assert(write_vwork(VOL3_WORK_IDEOLOGY_CHOICE, VOL3_IDEOLOGY_NEGATED, live_dex, NULL) == VOL3_IDEOLOGY_NEGATED);
    assert(write_vwork(VOL3_WORK_STORY_ACTION, VOL3_STORY_ACT_TRUE_ENDING, live_dex, &warp) == 1u);
    assert(read_vwork(VOL3_WORK_IDEOLOGY_CHOICE) == VOL3_IDEOLOGY_NEGATED);
    /* Act I's original Truth/Ideals pick in bw1_works[0x1F0] MUST survive True Ending negation! */
    assert(*vol3_event_work_get_work_ptr(VOL3_WORK_BW1_IDEOLOGY) == expected_initial_ideology);
    assert(vol3_save_get_state()->bw1_works[VOL3_BW1_WORK_IDEOLOGY - 0x4000u] == expected_initial_ideology);
    assert(vol3_save_get_ideology_choice() == VOL3_IDEOLOGY_NEGATED);
    assert(read_vwork(VOL3_WORK_CAMPAIGN_STAGE) == VOL3_STAGE_TRUE_ENDING);
    assert(vol3_reunited());
    assert((vol3_save_get_dex_snapshot_flags() & VOL3_DEX_FLAG_HILBERT_ACTIVE) == 0u);
    assert(live_dex[0x008u] == (uint8_t)(0x03u | 0x0Cu | johto_dex_bit)); /* Dex1 | Dex2 | Johto */
    assert(live_dex[0x05Cu] == (uint8_t)(0x07u | 0x1Cu | johto_dex_bit));

    assert(vol3_ending() == VOL3_ENDING_BOTH);
    assert(vol3_is_bw1_era()); /* Nuvema homecoming */
    assert(vol3_can_cross_era_to_zone(427u));
    vol3_cross_time(bw2_events, 0u);
    assert(!vol3_is_bw1_era());
    assert(vol3_can_cross_era_to_zone(VOL3_BW1_NUVEMA_EXT_ZONE));
    assert(!vol3_save_take_reunion());
    assert(!vol3_legacy_box_has_unclaimed_team());
    assert(!vol3_save_is_act2_fracture_vault_active());

    /* Flash persistence check after True Ending */
    assert(vol3_save_write_to_flash(mock_flash_write, binding));
    vol3_save_reset_all();
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(read_vwork(VOL3_WORK_CAMPAIGN_STAGE) == VOL3_STAGE_TRUE_ENDING);
    assert(read_vwork(VOL3_WORK_IDEOLOGY_CHOICE) == VOL3_IDEOLOGY_NEGATED);
    assert(*vol3_event_work_get_work_ptr(VOL3_WORK_BW1_IDEOLOGY) == expected_initial_ideology);
    if (expected_initial_ideology == VOL3_IDEOLOGY_IDEALS &&
        ((vol3_save_get_state()->header_flags & VOL3_HDR_ACT2_DRAGON_MASK) >> VOL3_HDR_ACT2_DRAGON_SHIFT) == VOL3_ACT2_DRAGON_UNSET) {
        assert(vol3_save_get_act2_dragon_version() == VOL3_ACT2_DRAGON_WHITE2);
    }

    /* Act III Option A Mainland-First progressive HM lockdown & Johto Badge restoration policy */
    /* Act I & Act II & True Ending: all 6 HMs unrestricted */
    for (uint16_t hm = 420u; hm <= 425u; ++hm) {
        assert(vol3_act3_hm_allowed_core(VOL3_STAGE_ACT1, true, hm, 0u));
        assert(vol3_act3_hm_allowed_core(VOL3_STAGE_ACT2, false, hm, 0u));
        assert(vol3_act3_hm_allowed_core(VOL3_STAGE_TRUE_ENDING, false, hm, 0u));
        /* Act III start with 0 Johto Badges: ALL 6 HMs blocked */
        assert(!vol3_act3_hm_allowed_core(VOL3_STAGE_ACT3_JOHTO, false, hm, 0u));
    }
    /* Gym #1 Morty (Fog, bit 3) -> HM03 Surf (422) only */
    assert(vol3_act3_hm_allowed_core(VOL3_STAGE_ACT3_JOHTO, false, 422u, (1u << 3)));
    assert(!vol3_act3_hm_allowed_core(VOL3_STAGE_ACT3_JOHTO, false, 421u, (1u << 3)));
    /* Gym #2 Chuck (Storm, bit 4) -> HM02 Fly (421) only */
    assert(vol3_act3_hm_allowed_core(VOL3_STAGE_ACT3_JOHTO, false, 421u, (1u << 4)));
    assert(!vol3_act3_hm_allowed_core(VOL3_STAGE_ACT3_JOHTO, false, 422u, (1u << 4)));
    /* Gym #3 Jasmine (Mineral, bit 5) -> no HM */
    for (uint16_t hm = 420u; hm <= 425u; ++hm) {
        assert(!vol3_act3_hm_allowed_core(VOL3_STAGE_ACT3_JOHTO, false, hm, (1u << 5)));
    }
    /* Gym #4 Falkner (Zephyr, bit 0) -> HM04 Strength (423) only */
    assert(vol3_act3_hm_allowed_core(VOL3_STAGE_ACT3_JOHTO, false, 423u, (1u << 0)));
    assert(!vol3_act3_hm_allowed_core(VOL3_STAGE_ACT3_JOHTO, false, 420u, (1u << 0)));
    /* Gym #5 Bugsy (Hive, bit 1) -> HM01 Cut (420) only */
    assert(vol3_act3_hm_allowed_core(VOL3_STAGE_ACT3_JOHTO, false, 420u, (1u << 1)));
    assert(!vol3_act3_hm_allowed_core(VOL3_STAGE_ACT3_JOHTO, false, 423u, (1u << 1)));
    /* Gym #6 Whitney (Plain, bit 2) & Gym #7 Pryce (Glacier, bit 6) -> no HM */
    for (uint16_t hm = 420u; hm <= 425u; ++hm) {
        assert(!vol3_act3_hm_allowed_core(VOL3_STAGE_ACT3_JOHTO, false, hm, (1u << 2)));
        assert(!vol3_act3_hm_allowed_core(VOL3_STAGE_ACT3_JOHTO, false, hm, (1u << 6)));
    }
    /* Gym #8 Clair (Rising, bit 7) -> HM05 Waterfall (424) + HM06 Dive (425) */
    assert(vol3_act3_hm_allowed_core(VOL3_STAGE_ACT3_JOHTO, false, 424u, (1u << 7)));
    assert(vol3_act3_hm_allowed_core(VOL3_STAGE_ACT3_JOHTO, false, 425u, (1u << 7)));
    assert(!vol3_act3_hm_allowed_core(VOL3_STAGE_ACT3_JOHTO, false, 422u, (1u << 7)));

    /* Act III Johto Gym Mega Stone rewards: exact verified ROM item IDs with zero duplicates */
    {
        extern uint16_t vol3_act3_johto_badge_mega_stone(uint8_t badge_bit);
        assert(vol3_act3_johto_badge_mega_stone(3u) == 671u); /* Morty   -> Sablenite */
        assert(vol3_act3_johto_badge_mega_stone(4u) == 663u); /* Chuck   -> Heracronite */
        assert(vol3_act3_johto_badge_mega_stone(5u) == 678u); /* Jasmine -> Steelixite */
        assert(vol3_act3_johto_badge_mega_stone(0u) == 679u); /* Falkner -> Pidgeotite */
        assert(vol3_act3_johto_badge_mega_stone(1u) == 725u); /* Bugsy   -> Golisopite */
        assert(vol3_act3_johto_badge_mega_stone(2u) == 683u); /* Whitney -> Lopunnite */
        assert(vol3_act3_johto_badge_mega_stone(6u) == 657u); /* Pryce   -> Abomasite */
        assert(vol3_act3_johto_badge_mega_stone(7u) == 659u); /* Clair   -> Gyaradosite */
        assert(vol3_act3_johto_badge_mega_stone(8u) == 0u);
        uint16_t stones[8];
        for (uint8_t b = 0u; b < 8u; ++b) {
            stones[b] = vol3_act3_johto_badge_mega_stone(b);
            assert(stones[b] != 0u);
            for (uint8_t prev = 0u; prev < b; ++prev) {
                assert(stones[b] != stones[prev]);
            }
        }
    }
    assert(read_vwork(VOL3_WORK_IDEOLOGY_CHOICE) == VOL3_IDEOLOGY_NEGATED);
    assert(vol3_reunited());
}

int main(void) {
    Vol3Vault2Layout layout;
    init_mock_layout(&layout);

    uint8_t dex1[VOL3_STOCK_DEX_BYTES];
    uint8_t dex2[VOL3_STOCK_DEX_BYTES];
    uint8_t live_dex[VOL3_STOCK_DEX_BYTES];
    init_dex(dex1, 0x03u, 0x07u);
    init_dex(dex2, 0x0Cu, 0x1Cu);
    uint16_t hname[VOL3_PLAYER_NAME_MAX] = { 'H', 'i', 'l', 'b', 'e', 'r', 't', 0 };

    /* ========================================================================
     * ORDER 1: Hilbert -> Rosa -> Fracture -> Johto -> Hilbert Reunited
     *          -> Return #1 Vault #2 Restore -> Return #2 Negation -> True Ending
     * ======================================================================== */
    vol3_save_set_flash_io(mock_flash_read, mock_flash_write);
    memset(sMockFlash, 0xFF, sizeof(sMockFlash));
    vol3_save_reset_all();
    vol3_set_active_era(VOL3_ERA_BW1);
    assert(write_vwork(VOL3_WORK_CAMPAIGN_STAGE, VOL3_STAGE_ACT1, live_dex, NULL) == VOL3_STAGE_ACT1);
    assert(write_vwork(VOL3_WORK_IDEOLOGY_CHOICE, VOL3_IDEOLOGY_TRUTH, live_dex, NULL) == VOL3_IDEOLOGY_TRUTH);
    assert(!vol3_reunited());

    assert(vol3_dex_snapshot_save(VOL3_DEX_SLOT_ACT1, dex1, sizeof(dex1)));
    vol3_save_mark_bw1_completed(0u, 0u, hname);
    archive_hilbert_vault1_5_mons(hname, 0u);
    vol3_save_clear_bw2_intro_pending();
    assert(write_vwork(VOL3_WORK_CAMPAIGN_STAGE, VOL3_STAGE_ACT2, live_dex, NULL) == VOL3_STAGE_ACT2);
    assert(!vol3_reunited());

    populate_mock_rosa_act2_save();
    memcpy(live_dex, dex2, sizeof(live_dex));
    bool clear_roster = false, aspertia_spawn = false;
    assert(vol3_fracture_should_trigger_for_state(345u, 604u, true));
    assert(vol3_fracture_apply_transition_core(
        sMockRosaSave, sizeof(sMockRosaSave), sMockRosaExtra, sizeof(sMockRosaExtra),
        live_dex, sizeof(live_dex), &clear_roster, &aspertia_spawn));
    assert(clear_roster && aspertia_spawn);
    assert(live_dex[0x008u] == (0x03u | 0x0Cu));
    vol3_save_clear_bw2_intro_pending();

    run_act3_to_true_ending(&layout, live_dex, 0x20u, VOL3_IDEOLOGY_TRUTH);

    /* ========================================================================
     * ORDER 2: Rosa -> Fracture -> Hilbert -> Johto -> Hilbert Reunited
     *          -> Return #1 Vault #2 Restore -> Return #2 Negation -> True Ending
     * ======================================================================== */
    memset(sMockFlash, 0xFF, sizeof(sMockFlash));
    vol3_save_reset_all();
    vol3_set_active_era(VOL3_ERA_BW2);
    assert(write_vwork(VOL3_WORK_CAMPAIGN_STAGE, VOL3_STAGE_ACT2, live_dex, NULL) == VOL3_STAGE_ACT2);
    assert(!vol3_reunited());

    populate_mock_rosa_act2_save();
    memcpy(live_dex, dex2, sizeof(live_dex));
    assert(vol3_fracture_apply_transition_core(
        sMockRosaSave, sizeof(sMockRosaSave), sMockRosaExtra, sizeof(sMockRosaExtra),
        live_dex, sizeof(live_dex), &clear_roster, &aspertia_spawn));
    assert(!clear_roster && !aspertia_spawn);
    assert(read_vwork(VOL3_WORK_CAMPAIGN_STAGE) == VOL3_STAGE_ACT2_FRACTURED);
    assert(!vol3_reunited());
    vol3_save_clear_bw2_intro_pending();

    /* Hilbert Act I flashback via VOL3_SCENE_MEMORIES */
    vol3_set_active_era(VOL3_ERA_BW1);
    assert(write_vwork(VOL3_WORK_IDEOLOGY_CHOICE, VOL3_IDEOLOGY_IDEALS, live_dex, NULL) == VOL3_IDEOLOGY_IDEALS);
    assert(!vol3_reunited());
    vol3_save_mark_bw1_completed(0u, 2u, hname);
    archive_hilbert_vault1_5_mons(hname, 2u);
    assert(!vol3_is_bw1_era());
    assert(!vol3_reunited());

    /* Return from Act I -> non-destructive Rosa world restore + Dex1 swap -> Act III */
    uint8_t restored_save[MOCK_SAVE_SIZE];
    uint8_t restored_extra[MOCK_EXTRA_SIZE];
    memset(restored_save, 0, sizeof(restored_save));
    memset(restored_extra, 0, sizeof(restored_extra));
    memcpy(live_dex, dex1, sizeof(live_dex));
    assert(vol3_fracture_apply_return_from_act1_core(
        restored_save, sizeof(restored_save), restored_extra, sizeof(restored_extra),
        live_dex, sizeof(live_dex), &clear_roster, &aspertia_spawn));
    assert(clear_roster && aspertia_spawn);
    assert(live_dex[0x008u] == (0x03u | 0x0Cu));
    vol3_save_clear_bw2_intro_pending();

    run_act3_to_true_ending(&layout, live_dex, 0x40u, VOL3_IDEOLOGY_IDEALS);

    return 0;
}
"""
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            main_c = tdir / "test_vol3_story_runtime.c"
            bin_path = tdir / "test_vol3_story_runtime"
            main_c.write_text(harness, encoding="utf-8")
            cmd = [
                "cc",
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-DBB2_HOST_TEST",
                f"-I{ROOT / 'compat/boundless-vol3/src'}",
                f"-I{ROOT / 'compat/boundless-b2/src'}",
                str(main_c),
                str(ROOT / "compat/boundless-vol3/src/vol3_save_timeskip.c"),
                str(ROOT / "compat/boundless-vol3/src/vol3_fracture.c"),
                str(ROOT / "compat/boundless-b2/src/bb2_sha256.c"),
                "-o",
                str(bin_path),
            ]
            subprocess.run(cmd, check=True)
            subprocess.run([str(bin_path)], check=True)

    def test_every_act_uses_the_vol2_difficulty_engine(self):
        """Law 3: Easy never trains, an ordinary boss is never perfect on Normal, and Bianca stays modest."""
        from tools.vol3.trainer_profiles import Member, act_one_tier, build_tr3d_trainer_block

        salamence = dict(hp=95, atk=135, spe=100, spa=110, spd=80, type1=15, type2=2, **{"def": 80})
        team = [Member(373, 57, salamence, [("dracometeor", 15, 2, 130), ("fireblast", 9, 2, 110)]) for _ in range(3)]
        blocks = {tid: build_tr3d_trainer_block(team, act_one_tier(tid, handcrafted=True, opening=False), source=950)
                  for tid in (232, 586, 594)}

        def slot(tid, diff, index):
            row = blocks[tid][(diff * 6 + index) * 16:][:16]
            return row[1], list(row[2:8]), list(row[8:14])

        for tid in blocks:
            self.assertEqual(struct.unpack_from("<H", blocks[tid], 206)[0], 950)
            for index in range(3):
                self.assertEqual(slot(tid, 0, index)[2], [0] * 6)
                totals = [sum(slot(tid, diff, index)[2]) + sum(slot(tid, diff, index)[1]) for diff in range(3)]
                self.assertLess(totals[0], totals[1], (tid, index))
                if (tid, index) != (586, 2):  # A pinnacle ace is already perfect on Normal.
                    self.assertLess(totals[1], totals[2], (tid, index))
        nature, _, evs = slot(232, 2, 0)
        self.assertEqual((nature, sum(evs), evs[4]), (10, 508, 252))
        self.assertLess(sum(slot(232, 1, 2)[2]), 508)
        self.assertEqual([sum(slot(586, 1, i)[2]) == 508 for i in range(3)], [False, False, True])
        self.assertLessEqual(sum(slot(594, 1, 2)[2]), 40)

    def test_only_micks_exact_magikarp_party_can_repeat(self):
        def party(tid, species):
            raw = b"".join(struct.pack("<BBHHH", 0, 16, 60, sp, 0) for sp in species)
            return trainer_profiles.upgrade_route_party(bytes([0, 0, 0, len(species)]), raw, {}, {}, tid=tid, fair=True)

        self.assertEqual(party(434, [129] * 6)[2], [(129, 60)] * 6)
        for tid, species in ((433, [129] * 6), (434, [129] * 5), (434, [130] * 6), (434, [129] * 5 + [130])):
            with self.subTest(tid=tid, species=species), self.assertRaisesRegex(ValueError, "repeats species"):
                party(tid, species)

    def test_route_party_upgrade_uses_team_level_and_preserves_moves_and_items(self):
        policy = json.loads((ROOT / "data/vol3/bw1_trainers.json").read_text())["global_bw1_trainer_policy"]
        stats = {611: (66, 117, 70, 67, 40, 50)}
        moves = struct.pack("<4H", 349, 442, 269, 406)
        lead = struct.pack("<BBHHH", 0, 16, 40, 621, 0)
        ace = struct.pack("<BBHHH", 0, 16, 41, 611, 0)
        header, team, slots = trainer_profiles.upgrade_route_party(
            bytes([1, 0, 0, 2]), lead + moves + ace + moves, stats, policy, tid=271,
        )
        self.assertEqual(header[0], 3)
        self.assertEqual(slots, [(621, 43), (611, 44)])
        self.assertEqual(struct.unpack_from("<H", team, 8)[0], 0)
        self.assertEqual(struct.unpack_from("<H", team, 26)[0], 266)
        self.assertEqual(team[10:18], moves)
        self.assertEqual(team[28:], moves)
        _, original, _ = trainer_profiles.upgrade_route_party(
            bytes([2, 0, 0, 1]), ace + struct.pack("<H", 158), stats, policy, tid=271,
        )
        self.assertEqual(struct.unpack_from("<H", original, 8)[0], 158)

    def test_act_one_milestones_reject_late_recruits_and_recycled_tactics(self):
        from tools.vol3.validate_vol3_trilogy import check_milestones

        def load(name):
            return json.loads((ROOT / "data/vol3" / f"{name}.json").read_text())

        milestones = load("curriculum")["milestones"]
        routes = load("bw1_encounters")["routes"]
        bosses = {b["bw1_trainer_id"]: b for b in load("bw1_trainers")["boss_overrides"]}
        teams = load("trainer_teams")
        opening = milestones[0]
        opening["intended_solutions"][0].update(species="Munna", enc_id=3)
        opening["intended_solutions"][1].update(species="Mareep", enc_id=78)
        teams["764"]["pokemon"][0]["moves"] = opening["signature"]["moves"]
        errors = check_milestones(milestones, routes, bosses, teams)
        self.assertTrue(any("pre-battle answer Munna" in e for e in errors))
        self.assertTrue(any("reused" in e and "Mareep" in e for e in errors))
        self.assertTrue(any("Act II trainer 764" in e for e in errors))

    def test_vol3_acquisition_requires_a_source_and_respects_reservations(self):
        from tools.vol3 import placements, wild_laws
        from tools.vol3.build_dex_manifest import load

        self.assertNotIn(133, placements.reachable({134}))
        self.assertIn(134, placements.reachable({133}))
        plan = placements.load()
        statics = load('vol3/statics.json')
        manifest = load('vol3/trilogy_dex_manifest.json')
        overlays = {r['bw2_encounter_id']: r for r in load('vol3/bw2_trilogy_overlay.json')['routes']}
        overlays.update({r['enc_id']: r for r in load('vol3/johto_trilogy_overlay.json')['routes']})
        routes = load('vol3/bw1_encounters.json')['routes']
        wild = {wild_laws.facts({'name': name, 'form': form})['i']
                for _, _, name, form in wild_laws.trilogy_slots(routes, overlays)}
        self.assertEqual(placements.audit(plan, manifest, statics, wild), [])
        wild.remove(placements.species('Luvdisc'))
        wild.add(placements.species('Palkia'))
        first, second = [site['captures'] for site in plan['postgame'][:2]]
        second[next(iter(second))] = next(iter(first.values()))
        errors = placements.audit(plan, manifest, statics, wild)
        self.assertIn('Palkia: reserved but available', errors)
        self.assertIn('Luvdisc: no acquisition path', errors)
        self.assertIn('Duplicate or out-of-range postgame capture flag', errors)

    def test_vol3_redux_balance_specs(self):
        from tools.vol3 import validate_vol3_trilogy

        errors = validate_vol3_trilogy.validate_all()
        self.assertEqual(errors, [], f"Vol. 3 Trilogy Doctrine errors: {errors}")

        enc = json.loads((ROOT / "data/vol3/bw1_encounters.json").read_text(encoding="utf-8"))
        tr = json.loads((ROOT / "data/vol3/bw1_trainers.json").read_text(encoding="utf-8"))
        jh = json.loads((ROOT / "data/vol3/johto_trilogy_overlay.json").read_text(encoding="utf-8"))
        self.assertEqual(enc["schema"], 3)
        self.assertEqual(len(enc["routes"]), 112)
        self.assertEqual(tr["schema"], 3)
        self.assertEqual(len(tr["bw1_level_caps"]), 9)
        self.assertEqual(tr["bw1_level_caps"], sorted(tr["bw1_level_caps"]))
        self.assertGreaterEqual(len(tr["boss_overrides"]), 56)
        self.assertEqual(len(jh["routes"]), 63)
        self.assertEqual(len(jh["boss_escalations"]), 20)

    def test_normalize_bw1_trainer_nmar(self):
        from tools.vol3.build_vol3_pak import normalize_bw1_trainer_nmar

        def make_nmar(seqs: list[tuple[int, int, int]]) -> bytes:
            # seqs: list of (mode, mc_idx, duration)
            num_seq = len(seqs)
            seq_off = 0x18
            frame_off = seq_off + num_seq * 16
            res_off = frame_off + num_seq * 8
            knba_body = bytearray(struct.pack("<HHIII", num_seq, num_seq, seq_off, frame_off, res_off))
            knba_body += bytes(8)
            for i, (mode, _, _) in enumerate(seqs):
                knba_body += struct.pack("<HHIIi", 1, 0, 0x20000, mode, i * 8)
            for i, (_, _, dur) in enumerate(seqs):
                knba_body += struct.pack("<IHH", i * 4, dur, 0xBEEF)
            for _, mc_idx, _ in seqs:
                knba_body += struct.pack("<HH", mc_idx, 0)
            knba = struct.pack("<4sI", b"KNBA", 8 + len(knba_body)) + bytes(knba_body)
            hdr = struct.pack("<4sHHIHH", b"RAMN", 0xFFFE, 1, 16 + len(knba), 16, 1)
            return hdr + knba

        def read_seqs(blob: bytes) -> list[tuple[int, int, int]]:
            num_seq = struct.unpack_from("<H", blob, 24)[0]
            seq_off, frame_off, res_off = struct.unpack_from("<III", blob, 28)
            out = []
            for i in range(num_seq):
                _, _, _, mode, foff = struct.unpack_from("<HHIIi", blob, 24 + seq_off + i * 16)
                r_off, dur, _ = struct.unpack_from("<IHH", blob, 24 + frame_off + foff)
                mc_idx = struct.unpack_from("<H", blob, 24 + res_off + r_off)[0]
                out.append((mode, mc_idx, dur))
            return out

        # 1-sequence static BW1 sprites stay untouched.
        static_blob = make_nmar([(2, 0, 4)])
        self.assertEqual(normalize_bw1_trainer_nmar(static_blob), static_blob)

        # 2-sequence BW1 sprite (Cheren): swap seq 0 (static) <-> seq 1 (intro).
        cheren = make_nmar([(2, 0, 4), (1, 1, 164)])
        self.assertEqual(read_seqs(normalize_bw1_trainer_nmar(cheren)), [(1, 1, 164), (2, 0, 4)])

        # 3-sequence BW1 sprite (Bianca): seq 0 = intro, seq 1 & seq 2 = post-battle static.
        bianca = make_nmar([(2, 0, 4), (1, 1, 164), (2, 2, 4)])
        self.assertEqual(
            read_seqs(normalize_bw1_trainer_nmar(bianca)),
            [(1, 1, 164), (2, 2, 4), (2, 2, 4)],
        )

        with self.assertRaises(ValueError):
            normalize_bw1_trainer_nmar(b"NOT_NMAR" + bytes(40))


if __name__ == "__main__":
    unittest.main()
