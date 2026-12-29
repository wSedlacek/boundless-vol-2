"""Unit tests for Pokémon Unwritten compat inheritance, layout parity, and C save/timeskip state."""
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
from tools.unwritten import trainer_profiles, unwritten_layout  # noqa: E402


class TestUnwrittenCompat(unittest.TestCase):
    def test_trilogy_requires_complete_vol2_trainer_table(self):
        from tools.unwritten.teams import verify_base_parties

        files = [b''] * 1329
        for count, body in ((0, b''), (1272, bytes(288))):
            with self.assertRaisesRegex(ValueError, 'Vol. II'):
                verify_base_parties(files + [struct.pack('<4sHHII', b'TR3D', 1, count, 288, 0) + body])
        verify_base_parties(files + [struct.pack('<4sHHII', b'TR3D', 1, 1272, 288, 0) + bytes(1272 * 288)])

    def test_habitat_map_wraps_terrain_without_mirroring_roads(self):
        from tools.unwritten.habitats import habitat_maps

        graphics = [b''] * unwritten_layout.UNWRITTEN_HABITAT_MAP_BASE
        graphics[unwritten_layout.UNWRITTEN_BW1_TOWNMAP_GRA_BASE + 16] = b'NRCS' + bytes(16 + 2048)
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
        v3 = load_compat_manifest("unwritten")

        self.assertEqual(v3["id"], "unwritten")
        self.assertEqual(v3["extends"], "boundless-b2")
        self.assertEqual(v3["lineage"], ("boundless-b2", "unwritten"))
        self.assertEqual(v3["game"], "black2")
        # Inherits all boundless-b2 patches in order, then appends Unwritten patches
        self.assertEqual(v3["patches"][: len(b2["patches"])], b2["patches"])
        self.assertIn("compat/unwritten/patches/0001-unwritten-core-hooks.patch", v3["patches"])
        # Inherits all boundless-b2 files plus Unwritten C sources
        for dst in b2["files"].values():
            self.assertIn(dst, v3["files"].values())
        self.assertIn("port/game/src/unwritten_bw1_scrcmd.c", v3["files"].values())
        self.assertIn("port/game/src/unwritten_bw1_statics.c", v3["files"].values())
        self.assertIn("port/game/src/unwritten_save_timeskip.c", v3["files"].values())
        self.assertIn("port/game/src/unwritten_campaign.c", v3["files"].values())
        self.assertIn("port/game/src/unwritten_fracture.c", v3["files"].values())
        self.assertIn("compat/unwritten/patches/0019-unwritten-fracture.patch", v3["post_patches"])

    def test_python_c_layout_parity(self):
        hdr = (ROOT / "compat/unwritten/src/unwritten_bw1_offsets.h").read_text(encoding="utf-8")
        defines = {}
        for m in re.finditer(r"#define\s+(UNWRITTEN_[A-Z0-9_]+)\s+(0x[0-9A-Fa-f]+|\d+)u?", hdr):
            defines[m.group(1)] = int(m.group(2), 0)

        checked = [
            "UNWRITTEN_BW1_ZONE_BASE",
            "UNWRITTEN_BW1_ZONE_COUNT",
            "UNWRITTEN_KANTO_ZONE_COUNT",
            "UNWRITTEN_BW1_AREA_BASE",
            "UNWRITTEN_BW1_MATRIX_BASE",
            "UNWRITTEN_BW1_MAP_BASE",
            "UNWRITTEN_BW1_TEX_BASE",
            "UNWRITTEN_BW1_EXT_PROP_BASE",
            "UNWRITTEN_BW1_INT_PROP_BASE",
            "UNWRITTEN_BW1_OW_GFX_BASE",
            "UNWRITTEN_BW1_OBJ_CODE_BASE",
            "UNWRITTEN_BW1_ACTOR_TABLE_BASE",
            "UNWRITTEN_BW1_ACTOR_COUNT_MAX",
            "UNWRITTEN_BW1_ENTITY_BASE",
            "UNWRITTEN_BW1_SCRIPT_FILE_BASE",
            "UNWRITTEN_BW1_TEXT_BANK_BASE",
            "UNWRITTEN_BW1_FRONT_SPRITE_BASE",
            "UNWRITTEN_BW1_TRAINER_BASE",
            "UNWRITTEN_KANTO_TRAINER_COUNT",
            "UNWRITTEN_JOHTO_EXTRA_COUNT",
            "UNWRITTEN_SINNOH_ZONE_COUNT",
            "UNWRITTEN_SINNOH_CHAMPION_STAGE",
            "UNWRITTEN_SINNOH_STORY_WORK",
            "UNWRITTEN_SINNOH_SURF_STAGE",
            "UNWRITTEN_SINNOH_STRENGTH_STAGE",
            "UNWRITTEN_SINNOH_PORTAL_STAGE",
            "UNWRITTEN_SINNOH_WATERFALL_STAGE",
            "UNWRITTEN_SINNOH_TRAINER_BASE",
            "UNWRITTEN_SINNOH_TRAINER_COUNT",
            "UNWRITTEN_SINNOH_WIN_WORK",
            "UNWRITTEN_BW1_ENCOUNTER_BASE",
            "UNWRITTEN_BW1_FLAG_BASE",
            "UNWRITTEN_BW1_FLAG_COUNT",
            "UNWRITTEN_BW1_HABITAT_FLAG",
            "UNWRITTEN_BW1_NUZLOCKE_FLAG",
            "UNWRITTEN_BW1_HIDDEN_ITEM_SCRIPT_START",
            "UNWRITTEN_BW1_HIDDEN_ITEM_COUNT",
            "UNWRITTEN_BW1_HABITAT_TABLE_FILE",
            "UNWRITTEN_SINNOH_HABITAT_TABLE_FILE",
            "UNWRITTEN_SINNOH_NEWS_FILE",
            "UNWRITTEN_SINNOH_HIDDEN_TABLE_FILE",
            "UNWRITTEN_BW1_XTRANS_SCRIPT_BASE",
            "UNWRITTEN_BW1_XTRANS_TEXT_BASE",
            "UNWRITTEN_BW1_XTRANS_GFX_BASE",
            "UNWRITTEN_BW1_XTRANS_PERSON_BASE",
            "UNWRITTEN_BW1_XTRANS_CALL_COUNT",
            "UNWRITTEN_BW1_WORK_BASE",
            "UNWRITTEN_BW1_WORK_COUNT",
            "UNWRITTEN_BW1_BADGE_TEXT_BANK",
            "UNWRITTEN_BW1_BADGE_CASE_BASE",
            "UNWRITTEN_BW1_WORK_BADGE_DATE",
            "UNWRITTEN_BW1_TOWNMAP_TEXT_BANK",
            "UNWRITTEN_BW1_TOWNMAP_GRA_BASE",
            "UNWRITTEN_BW1_TOWNMAP_GRA_COUNT",
            "UNWRITTEN_BW1_TOWNMAP_DATA_FILE",
            "UNWRITTEN_BW1_TOWNMAP_PLACE_COUNT",
            "UNWRITTEN_HABITAT_MAP_BASE",
            "UNWRITTEN_JOHTO_PLACES",
            "UNWRITTEN_BW1_AREA_FILE_BASE",
            "UNWRITTEN_BW1_SLOPE_TABLE_COUNT",
            "UNWRITTEN_BW1_OFFSET_TABLE_COUNT",
        ]
        for name in checked:
            self.assertIn(name, defines, f"Missing {name} in unwritten_bw1_offsets.h")
            self.assertEqual(defines[name], getattr(unwritten_layout, name), f"Mismatch for {name}")

    def test_unwritten_save_timeskip_c_host(self):
        harness = r"""
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "unwritten_save_timeskip.h"
#include "unwritten_bw1_offsets.h"
#include "unwritten_battle_backgrounds.h"
#include "bb2_sha256.h"
#include <stddef.h>

static uint8_t binding[32];
static bool failBody;
static uint8_t sMockFlash[UNWRITTEN_SAVE_TOTAL_BYTES];

static bool mock_flash_read(uint32_t addr, void *dst, uint32_t len) {
    if (addr + len > sizeof(sMockFlash)) return false;
    memcpy(dst, sMockFlash + addr, len);
    return true;
}

static bool mock_flash_write(uint32_t addr, const void *src, uint32_t len) {
    if (addr + len > sizeof(sMockFlash)) return false;
    if (failBody && len == sizeof(UnwrittenSaveState)) return false;
    memcpy(sMockFlash + addr, src, len);
    return true;
}

int main(int argc, char **argv) {
    // Bianca on Route 2, Route 5 trainers and Pinwheel Forest's path.
    assert(unwritten_trainer_scene(UNWRITTEN_BW1_ZONE_BASE + 319, 1, 0) == 74);
    assert(unwritten_trainer_scene(UNWRITTEN_BW1_ZONE_BASE + 329, 4, 0) == 71);
    assert(unwritten_trainer_scene(UNWRITTEN_BW1_ZONE_BASE + 155, 4, 0) == 84);
    assert(unwritten_trainer_scene(1032, 4, 0) == 74);
    assert(unwritten_trainer_scene(UNWRITTEN_KANTO_ZONE_BASE + 42, 4, 0) == 84);
    assert(unwritten_trainer_scene(587, 14, 0) == 80);
    assert(unwritten_trainer_scene(370, 12, 0) == 108);
    assert(unwritten_trainer_scene(370, 4, 0) == 0);
    assert(unwritten_trainer_scene(1053, 0, 0) == 90);
    assert(unwritten_trainer_scene(374, 8, 0) == 71);
    assert(unwritten_trainer_scene(331, 11, 0) == 87);
    assert(unwritten_trainer_scene(346, 0, 3) == 0);
    assert(unwritten_trainer_scene(6, 4, 0) == 0);
    assert(unwritten_trainer_scene(489, 4, 0) == 27);
    // The Victory Road caverns use different map numbers in each Unova era.
    assert(unwritten_regional_scene(UNWRITTEN_BW1_ZONE_BASE + 215, 10, 0) == 80);
    assert(unwritten_regional_scene(215, 10, 0) == 0);
    assert(unwritten_regional_scene(UNWRITTEN_BW1_ZONE_BASE + 228, 10, 0) == 0);
    assert(unwritten_regional_scene(228, 10, 0) == 80);
    assert(unwritten_regional_scene(UNWRITTEN_KANTO_ZONE_BASE + 42, 5, 0) == 84);
    assert(unwritten_regional_scene(1120, 5, 0) == 84);
    assert(unwritten_regional_scene(1120, 6, 0) == 90);
    assert(unwritten_regional_scene(1120, 4, 0) == 0);
    assert(unwritten_regional_scene(346, 9, 2) == 147);
    assert(unwritten_regional_scene(346, 9, 3) == 0);
    assert(unwritten_regional_scene(489, 4, 0) == 27);
    assert(unwritten_regional_scene(531, 10, 0) == 150);
    assert(unwritten_regional_scene(200, 10, 0) == 151);
    assert(unwritten_regional_scene(1098, 4, 0) == 154);
    assert(unwritten_regional_scene(1271, 4, 0) == 47);
    assert(unwritten_regional_scene(UNWRITTEN_KANTO_ZONE_BASE + 120, 4, 0) == 152);
    for (unsigned start = 3000; start <= 5000; start += 2000) {
        for (unsigned i = 0; i < UNWRITTEN_BW1_TRAINER_COUNT; ++i) {
            assert(unwritten_bw1_global_entry(start, start + UNWRITTEN_BW1_TRAINER_BASE + i) == i);
        }
        for (unsigned id = 1340; id <= 1343; ++id) {
            assert(unwritten_uses_extended_trainer_data(id));
            assert(!UNWRITTEN_IS_BW1_TRAINER(id));
            assert(unwritten_bw1_global_entry(start, start + id) == 0);
        }
        assert(unwritten_bw1_global_entry(start, start + 616) == 616);
    }
    assert(!unwritten_uses_extended_trainer_data(1339));
    assert(unwritten_uses_extended_trainer_data(1344));
    assert(unwritten_uses_extended_trainer_data(1959));
    for (unsigned id = 1960; id < 2069; ++id) {
        assert(unwritten_uses_extended_trainer_data(id));
        assert(!unwritten_is_sinnoh_trainer(id));
        assert(!UNWRITTEN_IS_BW1_TRAINER(id));
    }
    assert(!unwritten_uses_extended_trainer_data(2069));
    assert(unwritten_news_next_day(0) == 0);
    assert(unwritten_news_next_day(25) == UNWRITTEN_NEWS_MISSED);
    assert(unwritten_news_next_day(UNWRITTEN_NEWS_MISSED) == UNWRITTEN_NEWS_MISSED);
    assert(unwritten_news_next_day(UNWRITTEN_NEWS_PAID) == UNWRITTEN_NEWS_READY);
    assert(unwritten_news_next_day(UNWRITTEN_NEWS_HELD + 15) == UNWRITTEN_NEWS_OVERDUE + 15);
    assert(unwritten_news_next_day(UNWRITTEN_NEWS_OVERDUE + 15) == UNWRITTEN_NEWS_OVERDUE + 15);
    const uint8_t awards[] = { SINNOH_AWARDS };
    for (unsigned i = 0; i < 8; ++i) {
        assert(unwritten_sinnoh_badges(awards[i] - 1) == i);
        assert(unwritten_sinnoh_badges(awards[i]) == i + 1);
        assert(unwritten_sinnoh_badges(awards[i] + 1) == i + 1);
    }
    assert(unwritten_sinnoh_badges(UNWRITTEN_SINNOH_CHAMPION_STAGE) == 8);
    assert(!unwritten_is_sinnoh_trainer(UNWRITTEN_SINNOH_TRAINER_BASE - 1));
    assert(!unwritten_is_sinnoh_trainer(UNWRITTEN_SINNOH_TRAINER_BASE + UNWRITTEN_SINNOH_TRAINER_COUNT));
    uint16_t wins[58] = {0};
    for (unsigned i = 0; i < UNWRITTEN_SINNOH_TRAINER_COUNT; ++i) {
        uint16_t id = UNWRITTEN_SINNOH_TRAINER_BASE + i;
        assert(unwritten_is_sinnoh_trainer(id));
        assert(!unwritten_uses_extended_trainer_data(id));
        unsigned word = unwritten_sinnoh_win_work(id) - 0x51A0u;
        assert(word < 58 && !(wins[word] & unwritten_sinnoh_win_mask(id)));
        wins[word] |= unwritten_sinnoh_win_mask(id);
    }
    for (unsigned i = 0; i < 58; ++i) assert(wins[i] == 0xFFFFu);
    assert(unwritten_bw1_global_entry(7000, 7042) == 42);

    assert(argc == 2);
    (void)argv[1];
    unwritten_save_set_flash_io(mock_flash_read, mock_flash_write);
    memset(sMockFlash, 0xFF, sizeof(sMockFlash));

    /* The old Sinnoh and new Kanto ranges overlap. Relocate only after
       Twinleaf, and never again after a successful postgame save. */
    unwritten_save_reset_all();
    uint16_t spawn = 1707, exit = 2333, town = 1706, unset = 0xffff, outside = 2334;
    uint16_t *zones[] = {&spawn, &exit, &town, &unset, &outside,
                         unwritten_event_work_get_work_ptr(UNWRITTEN_CRESSELIA_STATE + 1)};
    *zones[5] = 2050;
    unwritten_save_relocate_sinnoh(1, zones, 6);
    assert(spawn == 1707 && *zones[5] == 2050);
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_TRUE_ENDING);
    unwritten_save_relocate_sinnoh(0, zones, 6);
    assert(spawn == 1707 && exit == 2333 && *zones[5] == 2050);
    unwritten_save_relocate_sinnoh(1, zones, 6);
    assert(spawn == 1911 && exit == 2537 && *zones[5] == 2254);
    assert(town == 1706 && unset == 0xffff && outside == 2334);
    unwritten_save_relocate_sinnoh(1, zones, 6);
    assert(spawn == 1911 && *zones[5] == 2254);
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));
    unwritten_save_reset_all();
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    unwritten_save_relocate_sinnoh(1, zones, 6);
    assert(spawn == 1911 && *zones[5] == 2254);

    unwritten_save_reset_all();
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_TRUE_ENDING);
    spawn = 1707;
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));
    unwritten_save_reset_all();
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    unwritten_save_relocate_sinnoh(1, zones, 6);
    assert(spawn == 1707);
    memset(sMockFlash, 0xFF, sizeof(sMockFlash));

    unwritten_save_reset_all();
    assert(!unwritten_is_bw1_era());
    assert(!unwritten_save_load_from_flash(mock_flash_read, binding, 0));

    /* In BW2 era, raw BW2 flags (0x0100) do NOT route into Unwritten BW1 buffer */
    assert(unwritten_event_work_get_flag_byte(0x0100u, NULL) == NULL);
    assert(unwritten_event_work_get_work_ptr(0x4030u) == NULL);

    /* Explicit BW1 relocated ranges always route to Unwritten buffer */
    uint8_t shift = 0;
    uint8_t *fb = unwritten_event_work_get_flag_byte(0x6103u, &shift);
    assert(fb != NULL && shift == 3u);
    *fb |= (uint8_t)(1u << shift);

    /* Switch to BW1 era: raw BW1 saved flags/works now automatically isolate! */
    unwritten_set_active_era(UNWRITTEN_ERA_BW1);
    assert(unwritten_is_bw1_era());
    uint8_t *fb_raw = unwritten_event_work_get_flag_byte(0x0103u, &shift);
    assert(fb_raw == fb && shift == 3u);
    assert((*fb_raw & (1u << 3u)) != 0u);

    uint16_t *w = unwritten_event_work_get_work_ptr(0x4035u);
    assert(w != NULL);
    *w = 0x1234u;
    assert(*unwritten_event_work_get_work_ptr(0x6035u) == 0x1234u);

    /* P0-1 regression: BW1 PlayerInitSetup (Frame 1) hides Musharna (0x02EC), Reshiram (0x0294),
     * and Landorus (0x02EE), and KO/flee sets NPC hide flags (0x0289, 0x030B) - NONE may poison caught_statics! */
    unwritten_static_on_flag_set(0x02ECu, true);
    unwritten_static_on_flag_set(0x6294u, true);
    unwritten_static_on_flag_set(0x02EEu, true);
    unwritten_static_on_flag_set(0x0289u, true);
    unwritten_static_on_flag_set(0x630Bu, true);
    assert(unwritten_static_get_mask() == 0ull);
    assert(unwritten_static_is_flag_suppressed(0x0322u, false));
    assert(unwritten_static_is_flag_suppressed(0x30DAu, false));
    assert(!unwritten_static_is_bit_caught(32u));

    assert(!unwritten_static_is_flag_suppressed(0x03A0u, false));
    assert(!unwritten_static_is_flag_suppressed(0x313Eu, false));
    assert(!unwritten_static_is_flag_suppressed(0x029Bu, false));

    /* Wild non-static Musharna (518) or Volcarona (637) must NOT suppress Dreamyard/Relic Castle static! */
    unwritten_static_on_species_captured(518u, 0u, false);
    unwritten_static_on_species_captured(637u, 0u, false);
    assert(unwritten_static_get_mask() == 0ull);

    /* Johto Galarian Articuno (144, form=1) must NOT suppress Kanto Articuno (bit 9, form=0)! */
    unwritten_static_on_species_captured(144u, 1u, true);
    assert(!unwritten_static_is_bit_caught(9u));

    /* Real capture of Cobalion (638) & Victini (494) suppresses both BW1 & BW2 counterparts! */
    unwritten_static_on_species_captured(638u, 0u, true);
    unwritten_static_on_species_captured(494u, 0u, true);
    assert(unwritten_static_is_flag_suppressed(0x0322u, false));  /* BW2 Cobalion suppressed */
    assert(unwritten_static_is_flag_suppressed(0x30DAu, false));  /* BW2 Victini suppressed */
    assert(unwritten_static_is_flag_suppressed(0x6289u, true));   /* Relocated BW1 query also works */
    assert(unwritten_static_is_flag_suppressed(0x032Au, false)); /* Terrakion belongs to the first journey even if skipped */

    /* Curated Act I statics: Kanto & non-Unova shrines suppressed; Keldeo requires 7 badges + all 3 Swords! */
    assert(unwritten_static_is_flag_suppressed(0x6B09u, true));  /* Articuno permanently suppressed in Act I */
    assert(unwritten_static_is_flag_suppressed(0x6B08u, true));  /* Tapu Lele permanently suppressed in Act I */
    assert(unwritten_static_is_flag_suppressed(0x6B18u, true));  /* Diancie hidden in Act I */
    assert(unwritten_static_is_flag_suppressed(0x3109u, false)); /* Original Articuno actor */
    assert(unwritten_static_is_flag_suppressed(0x3174u, false)); /* Original Mewtwo actor */
    assert(unwritten_static_is_flag_suppressed(0x3150u, false)); /* Pinwheel Celebi suppressed (Continue gift) */
    assert(unwritten_static_is_flag_suppressed(0x3FEFu, false)); /* Johto Paradox Iron Boulder suppressed */
    assert(unwritten_static_is_flag_suppressed(0x316Au, false)); /* Champion Leon permanently removed */
    assert(unwritten_static_is_flag_suppressed(0x3E60u, false)); /* Champion Diantha permanently removed */
    assert(unwritten_static_is_flag_suppressed(0x3FD2u, false)); /* Raikou gated to Postgame */
    assert(unwritten_static_is_flag_suppressed(0x3FD9u, false)); /* Ho-Oh gated to Postgame */

    /* Keldeo (0x6B0C) stays hidden at 7 badges until Terrakion + Virizion are also caught (Cobalion already bit 0). */
    for (uint8_t b = 0u; b < 7u; b++) {
        unwritten_bw1_badge_set(b);
    }
    assert(unwritten_static_is_flag_suppressed(0x6B0Cu, true));  /* Missing Terrakion & Virizion */
    unwritten_static_on_species_captured(639u, 0u, true);        /* Terrakion (bit 1) */
    assert(unwritten_static_is_flag_suppressed(0x6B0Cu, true));  /* Still missing Virizion */
    unwritten_static_on_species_captured(640u, 0u, true);        /* Virizion (bit 2) */
    assert(!unwritten_static_is_flag_suppressed(0x6B0Cu, true)); /* Keldeo unlocks in Moor of Icirrus! */
    unwritten_static_on_flag_set(0x6B0Cu, true);                 /* Catch Keldeo */
    assert(unwritten_static_is_flag_suppressed(0x6B0Cu, true));  /* Despawns in BW1 */
    assert(unwritten_static_is_flag_suppressed(0x30DBu, false)); /* Suppresses BW2 Pledge Grove Keldeo duplicate! */

    assert(unwritten_static_is_flag_suppressed(0x3E80u, false));
    assert(unwritten_static_is_flag_suppressed(0x3EBFu, false));
    assert(!unwritten_static_is_flag_suppressed(0x3EC0u, false)); /* Kanto visits before the ending */
    assert(!unwritten_static_is_flag_suppressed(0x3ECAu, false)); /* no Kanto page on packs without maps */
    assert(unwritten_static_is_flag_suppressed(0x3ECCu, false));
    assert(unwritten_static_is_flag_suppressed(0x3EFEu, false));
    assert(unwritten_static_is_flag_suppressed(0x3EFFu, false));
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_TRUE_ENDING);
    assert(!unwritten_static_is_flag_suppressed(0x3E80u, false));
    assert(!unwritten_static_is_flag_suppressed(0x3EFEu, false));
    assert(unwritten_static_is_flag_suppressed(0x3EFFu, false));
    assert(unwritten_static_is_flag_suppressed(0x316Au, false));  /* Leon permanently removed in Unwritten */
    assert(unwritten_static_is_flag_suppressed(0x3E60u, false));  /* Diantha permanently removed in Unwritten */
    assert(unwritten_static_is_flag_suppressed(0x3FC1u, false));  /* Team Flare permanently removed in Unwritten */
    assert(!unwritten_static_is_flag_suppressed(0x3FD2u, false)); /* Raikou unlocked in Postgame */
    assert(!unwritten_static_is_flag_suppressed(0x3FD9u, false)); /* Ho-Oh unlocked in Postgame */
    assert(unwritten_static_is_flag_suppressed(0x3109u, false));  /* Original Articuno flag stays hidden */
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT1);

    /* Ending save keeps the outgoing era until Continue & header flags */
    uint16_t name[UNWRITTEN_PLAYER_NAME_MAX] = { 'H', 'i', 'l', 'b', 'e', 'r', 't', 0 };
    unwritten_save_mark_bw1_e4_member_defeated(UNWRITTEN_HDR_FLAG_E4_SHAUNTAL);
    unwritten_save_mark_bw1_e4_member_defeated(UNWRITTEN_HDR_FLAG_E4_GRIMSLEY);
    unwritten_save_mark_bw1_e4_member_defeated(UNWRITTEN_HDR_FLAG_E4_MARSHAL);
    assert(!unwritten_save_is_bw1_e4_cleared());
    unwritten_save_mark_bw1_e4_member_defeated(UNWRITTEN_HDR_FLAG_E4_CAITLIN);
    assert(unwritten_save_is_bw1_e4_cleared());
    assert(!unwritten_save_is_bw1_liberty_pass_claimed());
    unwritten_save_mark_bw1_liberty_pass_claimed();
    assert(unwritten_save_is_bw1_liberty_pass_claimed());
    for (uint8_t b = 5u; b < 8u; b++) {
        unwritten_bw1_badge_set(b);
    }
    unwritten_save_mark_bw1_completed(0u, 1u, name);
    assert(unwritten_save_get_state()->bw1_completed == 1u);
    assert(unwritten_is_bw1_era()); /* The outgoing team must still be available for the vault. */
    assert(unwritten_static_is_flag_suppressed(0x6B18u, true)); /* Archived eastern Unova shrine. */
    /* INHERITED_BATTLES */
    unwritten_static_on_species_captured(967u, 0u, true);
    assert(unwritten_static_is_flag_suppressed(0x31A0u, false)); /* BW2 Victory Road Diancie suppressed! */

    /* Reshiram (bit 32): catching Reshiram (643) in BW1 N's Castle sets bit 32 without matching flag 0x0000 in BW2 */
    assert(!unwritten_static_is_bit_caught(32u));
    unwritten_static_on_species_captured(643u, 0u, true);
    assert(unwritten_static_is_bit_caught(32u));
    assert(!unwritten_static_is_flag_suppressed(0x0000u, false));
    assert(!unwritten_static_is_flag_suppressed(0x029Bu, false)); /* Zekrom stays active until 0x01E0 is set */

    assert(unwritten_save_get_state()->bw2_intro_pending == UNWRITTEN_SCENE_TWO_YEARS_LATER);

    /* BW1 Ancient Key Stone & Boss Mega Stone ledger */
    assert(!unwritten_save_is_bw1_mega_ring_claimed());
    unwritten_save_mark_bw1_mega_ring_claimed();
    unwritten_save_record_bw1_mega_stone(685u); /* Beedrillite */
    unwritten_save_record_bw1_mega_stone(665u); /* Manectite */
    unwritten_save_record_bw1_mega_stone(685u); /* Dedup */
    assert(unwritten_save_get_bw1_mega_stone_count() == 2u);

    /* Badges + First native flash write (Slot B, gen=1) */
    assert(unwritten_bw1_badge_count() == 8);
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));

    failBody = true;
    for (int retry = 0; retry < 2; retry++)
        assert(!unwritten_save_write_to_flash(mock_flash_write, binding));
    failBody = false;
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_save_get_state()->generation == 1);
    binding[0] = 1;
    assert(!unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_bw1_badge_count() == 8);

    /* Full PC + Party Legacy Vault streaming write (60 mons = 6 party + 54 PC mons) */
    assert(unwritten_vault_write_begin(mock_flash_write));
    for (uint16_t i = 0; i < 60u; i++) {
        uint8_t mon136[UNWRITTEN_BOX_MON_RAW_BYTES];
        memset(mon136, (uint8_t)(0x20u + i), sizeof(mon136));
        mon136[0] = (uint8_t)(i & 0xFFu);
        mon136[135] = (uint8_t)((i * 7u) & 0xFFu);
        assert(unwritten_vault_write_mon(mock_flash_write, mon136));
    }
    assert(unwritten_vault_write_commit(mock_flash_write));
    assert(unwritten_save_get_state()->vault_mon_count == 60u);

    /* Timeskip archives BW1 HoF team, sets bw2_intro_pending, flips to BW2 era */
    uint8_t fake_mons[2 * UNWRITTEN_PARTY_MON_RAW_BYTES];
    memset(fake_mons, 0x5Au, sizeof(fake_mons));
    unwritten_timeskip_archive_bw1_team(fake_mons, 2u, 0u, 1u, name);
    assert(!unwritten_is_bw1_era());
    assert(unwritten_save_is_bw2_intro_pending());
    assert(unwritten_save_get_state()->bw1_completed == 1u);
    assert(unwritten_legacy_box_has_unclaimed_team());

    /* Zero-loss incremental vault claim: partial claim leaves remaining mons unclaimed! */
    unwritten_save_set_vault_claimed_count(40u);
    assert(unwritten_save_get_vault_claimed_count() == 40u);
    assert(unwritten_legacy_box_has_unclaimed_team());
    unwritten_save_set_vault_claimed_count(60u);
    assert(unwritten_legacy_box_has_unclaimed_team()); /* Still true until legacy_box_claimed==1 */
    unwritten_save_set_vault_claimed_count(0u);

    /* Emulate an older watch-only save without reintroducing its gameplay API. */
    uint8_t snapshot[8192];
    UnwrittenSaveState legacy;
    UnwrittenWatchData watch = {0};
    watch.marks[5] = 2;
    watch.pixels[119] = 0xc0;
    memcpy(watch.pixels, "BRY1", 4);
    watch.pixels[4] = 1;
    watch.pixels[18] = 32;
    assert(unwritten_save_serialize(snapshot, sizeof(snapshot)) == sizeof(legacy));
    memcpy(&legacy, snapshot, sizeof(legacy));
    legacy.bw1_works[31] = 0x5057;
    Bb2Sha256Ctx digest;
    bb2_sha256_init(&digest);
    bb2_sha256_update(&digest, &legacy, offsetof(UnwrittenSaveState, sha256));
    bb2_sha256_final(&digest, legacy.sha256);
    memcpy(snapshot, &legacy, sizeof(legacy));
    memcpy(snapshot + sizeof(legacy), &watch, sizeof(watch));
    size_t length = sizeof(legacy) + sizeof(watch) + 32;
    bb2_sha256_init(&digest);
    bb2_sha256_update(&digest, snapshot, length - 32);
    bb2_sha256_final(&digest, snapshot + length - 32);
    unwritten_save_reset_all();
    assert(unwritten_save_deserialize(snapshot, length));
    assert(unwritten_save_serialize(snapshot, sizeof(snapshot)) == length);
    assert(!memcmp(snapshot + sizeof(legacy), &watch, sizeof(watch)));
    snapshot[length - 33] ^= 1;
    assert(!unwritten_save_deserialize(snapshot, length));

    /* A watch-only save upgrades on the first Poffin and keeps both payloads. */
    UnwrittenPoffinCase *box = unwritten_poffin_case();
    assert(!box->count);
    box->entries[0] = (UnwrittenPoffin){{60,30,30,30,30},40};
    box->count = box->hall_gift = 1;
    length = unwritten_save_serialize(snapshot, sizeof(snapshot));
    assert(!memcmp(snapshot + sizeof(legacy), &watch, sizeof(watch)));
    assert(length == sizeof(UnwrittenSaveState) + 772 + 32);
    unwritten_save_reset_all();
    assert(unwritten_save_deserialize(snapshot, length));
    assert(unwritten_poffin_case()->entries[0].smoothness == 40);
    snapshot[length - 33] ^= 1;
    assert(!unwritten_save_deserialize(snapshot, length));

    /* Second native flash write (Slot A, gen=2) */
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));

    sMockFlash[UNWRITTEN_FLASH_SLOT_A_OFFSET + UNWRITTEN_POKETCH_OFFSET] ^= 1;
    assert(!unwritten_save_load_from_flash(mock_flash_read, binding, 0) || unwritten_save_get_state()->generation == 1);
    sMockFlash[UNWRITTEN_FLASH_SLOT_A_OFFSET + UNWRITTEN_POKETCH_OFFSET] ^= 1;
    sMockFlash[UNWRITTEN_FLASH_SLOT_A_OFFSET + UNWRITTEN_POKETCH_OFFSET + 172] ^= 1;
    assert(!unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    binding[0] = 0;
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_save_get_state()->generation == 1 && !unwritten_poffin_case()->count);
    binding[0] = 1;
    sMockFlash[UNWRITTEN_FLASH_SLOT_A_OFFSET + UNWRITTEN_POKETCH_OFFSET + 172] ^= 1;
    /* Reset RAM and reload directly from native 2 MiB save.sav flash image */
    unwritten_save_reset_all();
    assert(unwritten_save_get_state()->bw1_completed == 0u);
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_save_get_state()->bw1_completed == 1u);
    assert(unwritten_save_serialize(snapshot, sizeof(snapshot)) == length);
    assert(!memcmp(snapshot + sizeof(legacy), &watch, sizeof(watch)));
    assert(unwritten_poffin_case()->count == 1 && unwritten_poffin_case()->hall_gift);
    assert(unwritten_poffin_case()->entries[0].flavor[0] == 60);
    uint16_t dedication[UNWRITTEN_THANKS_LENGTH + 1];
    const uint16_t tablet_name[] = {'F','r','i','e','n','d','s',' ','1','2',0xffff};
    assert(!unwritten_tablet_read(dedication));
    assert(unwritten_tower_records().rooms[0] == 0);
    for (unsigned mode = 0; mode < 4; mode++) {
        assert(unwritten_factory_record(mode).rooms == 0);
        unwritten_factory_store(mode, (UnwrittenFactoryRecord){mode + 1, 14 + mode, 3 * mode});
    }
    UnwrittenTowerRecords tower = {{7, 3}, {52, 28}};
    unwritten_tower_store(&tower);
    unwritten_tablet_write(tablet_name, UNWRITTEN_THANKS_LENGTH);
    assert(unwritten_berry_plot(0, 60)->stage == 6);
    assert(unwritten_berry_plot(117, 60)->stage == 6);
    assert(unwritten_berry_plot(1, 60)->stage == 0);
    assert(!unwritten_berry_plot(118, 60));
    UnwrittenBerryPlot *tree = unwritten_berry_plot(0, 60);
    *tree = (UnwrittenBerryPlot){60, (1 << 11) | (15 << 5) | 3, 150, 1, 3, 100, 5, 0};
    assert(unwritten_berry_plot(0, 239)->stage == 1);
    assert(unwritten_berry_plot(0, 240)->stage == 2);
    assert(unwritten_berry_plot(0, 1)->moisture == 55);
    assert(unwritten_berry_plot(0, 420)->stage == 3);
    assert(tree->moisture == 10);
    tree->moisture = 100;
    assert(unwritten_berry_plot(0, 600)->stage == 4);
    assert(unwritten_berry_plot(0, 780)->stage == 5 && tree->rating == 5);
    assert(unwritten_poffin_case()->entries[0].smoothness == 40);
    length = unwritten_save_serialize(snapshot, sizeof(snapshot));
    assert(length == sizeof(UnwrittenSaveState) + 2188 + 32);
    assert(unwritten_save_deserialize(snapshot, length));
    uint8_t *nursery = unwritten_solaceon_daycare();
    assert(nursery[0] == 0 && nursery[UNWRITTEN_DAYCARE_BYTES - 1] == 0);
    assert(unwritten_tower_records().best[1] == 28);
    tower.rooms[1] = 0;
    unwritten_tower_store(&tower);
    assert(unwritten_save_get_state()->bw1_works[31] == 0x505A);
    nursery[0] = 47;
    nursery[UNWRITTEN_DAYCARE_BYTES - 1] = 90;
    length = unwritten_save_serialize(snapshot, sizeof(snapshot));
    assert(length == sizeof(UnwrittenSaveState) + 2656 + 32);
    assert(unwritten_save_deserialize(snapshot, length));
    assert(!unwritten_castle_record(0).rooms && !unwritten_arcade_record(1).best);
    for (unsigned i = 0; i < 2; i++) {
        unwritten_castle_store(i, (UnwrittenCastleRecord){i + 2, 21 + i, 400 + i, 9});
        unwritten_arcade_store(i, (UnwrittenArcadeRecord){i + 3, 49 + i, 3, 8 + i});
    }
    unwritten_castle_store(2, (UnwrittenCastleRecord){0});
    unwritten_arcade_store(2, (UnwrittenArcadeRecord){0});
    UnwrittenHallRecord *hall = unwritten_hall_record(1);
    assert(hall->wins == 0 && !unwritten_hall_record(2));
    hall->species = 1025;
    hall->wins = 255;
    hall->ranks[16] = 6;
    unwritten_hall_note_win(hall);
    assert(unwritten_solaceon_daycare() == nursery && unwritten_save_get_state()->bw1_works[31] == 0x505B);
    length = unwritten_save_serialize(snapshot, sizeof(snapshot));
    assert(length == sizeof(UnwrittenSaveState) + 5072 + 32);
    const uint16_t team_positions[6] = {1, 30, 31, 257, 515, 720};
    assert(!unwritten_sinnoh_team_position(0));
    unwritten_sinnoh_store_team(team_positions);
    assert(unwritten_sinnoh_npc_set(20) && unwritten_sinnoh_npc_set(128));
    uint8_t oldB[UNWRITTEN_FLASH_SLOT_SIZE];
    memcpy(oldB, sMockFlash + UNWRITTEN_FLASH_SLOT_B_OFFSET, sizeof(oldB));
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));
    unwritten_save_reset_all();
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_save_get_state()->generation == 3);
    unwritten_sinnoh_npc_new_day();
    assert(unwritten_sinnoh_npc_get(20) && !unwritten_sinnoh_npc_get(128));
    assert(!unwritten_sinnoh_npc_get(UNWRITTEN_SINNOH_REUNITED));
    for (unsigned i = 0; i < 6; ++i) assert(unwritten_sinnoh_team_position(i) == team_positions[i]);
    assert(unwritten_sinnoh_npc_set(UNWRITTEN_SINNOH_REUNITED));
    assert(unwritten_save_serialize(snapshot, sizeof(snapshot)) == length);
    /* Upgrade a Hall-era slot without moving its preceding records in the export. */
    assert(!unwritten_frontier_rest());
    UnwrittenFrontierRest rest = {
        .facility = 4, .mode = 1, .round = 3,
        .trainers = {87, 93, 102, 106, 114, 118, 121},
        .slots = {5, 2, 0}, .levels = {70, 40, 50},
        .pid = {0x12345678, 0x12345679, 0x1234567a}, .ot = {855, 376, 33},
        .payload = {42, 7, [35] = 0xa5},
    };
    uint8_t checkpoint[8192], oldA[UNWRITTEN_FLASH_SLOT_SIZE];
    memcpy(oldA, sMockFlash + UNWRITTEN_FLASH_SLOT_A_OFFSET, sizeof(oldA));
    unwritten_frontier_store(&rest);
    assert(unwritten_save_get_state()->bw1_works[31] == 0x505C);
    size_t checkpoint_len = unwritten_save_serialize(checkpoint, sizeof(checkpoint));
    assert(checkpoint_len == length + 96);
    assert(!memcmp(checkpoint + sizeof(legacy), snapshot + sizeof(legacy), 5072));
    assert(!memcmp(checkpoint + length - 32, &rest, sizeof(rest)));
    unwritten_save_reset_all();
    assert(!unwritten_frontier_rest());
    assert(!unwritten_save_deserialize(checkpoint, checkpoint_len - 1));
    assert(unwritten_save_deserialize(checkpoint, checkpoint_len));
    assert(unwritten_frontier_rest() && !memcmp(unwritten_frontier_rest(), &rest, sizeof(rest)));
    checkpoint[checkpoint_len - 33] ^= 1;
    assert(!unwritten_save_deserialize(checkpoint, checkpoint_len));
    uint8_t next_binding[32] = {2};
    assert(unwritten_save_write_to_flash(mock_flash_write, next_binding));
    unwritten_save_reset_all();
    assert(unwritten_save_load_from_flash(mock_flash_read, next_binding, 0));
    assert(unwritten_save_get_state()->generation == 4);
    assert(unwritten_sinnoh_npc_get(UNWRITTEN_SINNOH_REUNITED));
    assert(unwritten_frontier_rest() && !memcmp(unwritten_frontier_rest(), &rest, sizeof(rest)));
    assert(unwritten_hall_best(unwritten_hall_record(1), 1025) == 256);
    nursery = unwritten_solaceon_daycare();
    assert(nursery[0] == 47);
    assert(unwritten_save_get_state()->bw1_works[31] == 0x505C);
    unwritten_frontier_store(NULL);
    assert(unwritten_save_serialize(checkpoint, sizeof(checkpoint)) == checkpoint_len);
    assert(unwritten_save_deserialize(checkpoint, checkpoint_len) && !unwritten_frontier_rest());

    /* The compulsory resume save retires only on a cold load, never during
     * write verification or on a later, ordinary save in the same session. */
    uint8_t campaigns[2 * UNWRITTEN_FLASH_SLOT_SIZE], resume_binding[32] = {3};
    memcpy(campaigns, sMockFlash + UNWRITTEN_FLASH_SLOT_A_OFFSET, sizeof(campaigns));
    for (unsigned facility = REST_TOWER; facility <= REST_ARCADE; ++facility) {
        assert(unwritten_save_deserialize(checkpoint, checkpoint_len));
        UnwrittenTowerRecords before = {{2, 3}, {24, 25}};
        unwritten_tower_store(&before);
        hall = unwritten_hall_record(1);
        hall->wins = 169;
        hall->prints = 1;
        memset(hall->ranks, 10, sizeof(hall->ranks));
        hall->ranks[0] = 9;
        UnwrittenFrontierRest pending = {.facility = facility, .mode = 1, .round = 3};
        unwritten_frontier_store(&pending);
        unwritten_frontier_mark_resumed();
        assert(!unwritten_frontier_rest());
        failBody = true;
        assert(!unwritten_save_write_to_flash(mock_flash_write, resume_binding));
        failBody = false;
        unwritten_frontier_store(&pending); /* 0x2D6 rolls back the failed save */
        assert(!memcmp(unwritten_frontier_rest(), &pending, sizeof(pending)));
        unwritten_frontier_mark_resumed();
        assert(unwritten_save_write_to_flash(mock_flash_write, resume_binding));
        assert(!unwritten_frontier_rest() && hall->wins == 169);
        assert(unwritten_tower_records().rooms[1] && unwritten_factory_record(1).trades);
        assert(unwritten_castle_record(1).points && unwritten_arcade_record(1).board);
        assert(unwritten_save_write_to_flash(mock_flash_write, next_binding));
        unwritten_save_reset_all();
        assert(unwritten_save_load_from_flash(mock_flash_read, next_binding, 0));
        assert(!unwritten_frontier_rest() && unwritten_hall_record(1)->wins == 169);
        assert(unwritten_tower_records().rooms[1] && unwritten_factory_record(1).trades);
        assert(unwritten_castle_record(1).points && unwritten_arcade_record(1).board);
        unwritten_save_reset_all();
        assert(unwritten_save_load_from_flash(mock_flash_read, resume_binding, 0));
        assert(!unwritten_frontier_rest());
        UnwrittenTowerRecords t = unwritten_tower_records();
        UnwrittenFactoryRecord f = unwritten_factory_record(1);
        UnwrittenCastleRecord c = unwritten_castle_record(1);
        UnwrittenArcadeRecord a = unwritten_arcade_record(1);
        hall = unwritten_hall_record(1);
        assert(t.rooms[0] == 2 && t.best[1] == 25 && t.rooms[1] == (facility == REST_TOWER ? 0 : 3));
        assert(f.best == 15 && f.rooms == (facility == REST_FACTORY ? 0 : 2));
        assert(f.trades == (facility == REST_FACTORY ? 0 : 3));
        assert(hall->prints == 1 && unwritten_hall_best(hall, 1025) == 256);
        assert(hall->wins == (facility == REST_HALL ? 0 : 169));
        assert(hall->ranks[16] == (facility == REST_HALL ? 0 : 10));
        assert(c.best == 22 && c.rooms == (facility == REST_CASTLE ? 0 : 3));
        assert(c.points == (facility == REST_CASTLE ? 0 : 401));
        assert(c.upgrades == (facility == REST_CASTLE ? 0 : 9));
        assert(a.best == 50 && a.prints == 3 && a.rooms == (facility == REST_ARCADE ? 0 : 4));
        assert(a.board == (facility == REST_ARCADE ? 0 : 9));
    }
    memcpy(sMockFlash + UNWRITTEN_FLASH_SLOT_A_OFFSET, campaigns, sizeof(campaigns));

    /* The last payload byte sits immediately before the commit marker. */
    sMockFlash[UNWRITTEN_FLASH_SLOT_A_OFFSET + UNWRITTEN_FLASH_COMMIT_OFFSET - 1] ^= 1;
    unwritten_save_reset_all();
    /* A previous campaign can only recover with its matching stock bank. */
    assert(!unwritten_save_load_from_flash(mock_flash_read, next_binding, 0));
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_save_get_state()->generation == 3 && !unwritten_frontier_rest());
    assert(unwritten_save_get_state()->bw1_works[31] == 0x505B);
    memcpy(sMockFlash + UNWRITTEN_FLASH_SLOT_A_OFFSET, oldA, sizeof(oldA));
    for (unsigned i = 0; i < 2; i++) {
        UnwrittenCastleRecord castle = unwritten_castle_record(i);
        UnwrittenArcadeRecord arcade = unwritten_arcade_record(i);
        assert(castle.rooms == i + 2 && castle.best == 21 + i && castle.points == 400 + i && castle.upgrades == 9);
        assert(arcade.rooms == i + 3 && arcade.best == 49 + i && arcade.prints == 3 && arcade.board == 8 + i);
    }
    assert(unwritten_hall_best(unwritten_hall_record(1), 1025) == 256);
    assert(unwritten_hall_record(1)->ranks[16] == 6 && !unwritten_hall_record(0)->wins);
    nursery = unwritten_solaceon_daycare();
    assert(nursery[0] == 47 && nursery[UNWRITTEN_DAYCARE_BYTES - 1] == 90);
    for (unsigned mode = 0; mode < 4; mode++) {
        UnwrittenFactoryRecord record = unwritten_factory_record(mode);
        assert(record.rooms == mode + 1 && record.best == 14 + mode && record.trades == 3 * mode);
    }
    UnwrittenTowerRecords restored = unwritten_tower_records();
    assert(!memcmp(&restored, &tower, sizeof(tower)));
    assert(unwritten_poffin_case()->entries[0].smoothness == 40);
    assert(unwritten_tablet_read(dedication) && !memcmp(tablet_name, dedication, sizeof(tablet_name)));
    assert(unwritten_berry_plot(0, 780)->stage == 5);
    sMockFlash[UNWRITTEN_FLASH_SLOT_B_OFFSET + UNWRITTEN_POKETCH_OFFSET + 2187] ^= 1;
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_save_get_state()->generation == 2);
    memcpy(sMockFlash + UNWRITTEN_FLASH_SLOT_B_OFFSET, oldB, sizeof(oldB));
    assert(unwritten_save_deserialize(snapshot, length));
    assert(unwritten_berry_plot(0, 1500)->stage == 2);
    assert(unwritten_berry_plot(0, 2040)->rating == 0);
    assert(unwritten_berry_plot(0, 999999)->stage == 6);
    /* Chesto normally takes three hours per stage, losing 15 moisture per hour. */
    for (unsigned mulch = 1; mulch <= 4; ++mulch) {
        uint16_t growth = (mulch << 13) | (1 << 11) | (15 << 5) | 3;
        UnwrittenBerryPlot *plot = unwritten_berry_plot(mulch, 0);
        *plot = (UnwrittenBerryPlot){0, growth, 150, 1, unwritten_berry_duration(growth, false), 100, 5, 0};
        unsigned duration = mulch == 1 ? 135 : mulch == 2 ? 270 : 180;
        assert(unwritten_berry_plot(mulch, duration - 1)->stage == 1);
        assert(unwritten_berry_plot(mulch, duration)->stage == 2);
        assert(plot->moisture == (mulch == 1 ? 56 : mulch == 2 ? 72 : 55));
        assert(unwritten_berry_plot(mulch, 4 * duration - 1)->stage == 4);
        assert(unwritten_berry_plot(mulch, 4 * duration)->stage == 5);
        unsigned harvest = (mulch == 3 ? 6 : 4) * duration;
        assert(unwritten_berry_plot(mulch, 4 * duration + harvest - 1)->stage == 5);
        assert(unwritten_berry_plot(mulch, 4 * duration + harvest)->stage == 2);
        unsigned lifetime = duration + (mulch == 4 ? 15 : 10) * (duration * 3 + harvest);
        assert(unwritten_berry_plot(mulch, lifetime - 1)->stage == 5);
        assert(unwritten_berry_plot(mulch, lifetime)->stage == 6);
    }
    assert(unwritten_poffin_case()->entries[0].smoothness == 40);
    assert(unwritten_save_is_bw2_intro_pending());
    assert(unwritten_save_is_bw1_mega_ring_claimed());
    assert(unwritten_save_get_bw1_mega_stone_count() == 2u);
    assert(unwritten_save_get_bw1_mega_stone(1u) == 665u);
    assert(unwritten_static_is_flag_suppressed(0x0322u, false));

    /* An interrupted newer archive with the same count must not replace this team. */
    assert(unwritten_vault_write_begin(mock_flash_write));
    uint8_t other[UNWRITTEN_BOX_MON_RAW_BYTES] = {99};
    for (unsigned i = 0; i < 60; i++) assert(unwritten_vault_write_mon(mock_flash_write, other));
    assert(unwritten_vault_write_commit(mock_flash_write));
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));

    /* Stream all 60 vaulted BW1 PC+Party mons back out and verify byte-exact fidelity */
    uint16_t vc = unwritten_vault_read_begin(mock_flash_read);
    assert(vc == 60u);
    for (uint16_t i = 0; i < vc; i++) {
        uint8_t got[UNWRITTEN_BOX_MON_RAW_BYTES];
        assert(unwritten_vault_read_mon(mock_flash_read, i, got));
        assert(got[0] == (uint8_t)(i & 0xFFu));
        assert(got[10] == (uint8_t)(0x20u + i));
        assert(got[135] == (uint8_t)((i * 7u) & 0xFFu));
    }

    /* Act I Bag snapshot (UWBG at 0x132000..0x132FFF) round-trip + claim tracking */
    uint8_t bag_in[2540];
    uint8_t bag_out[2540];
    for (size_t i = 0; i < sizeof(bag_in); ++i) bag_in[i] = (uint8_t)((i * 13u + 7u) & 0xFFu);
    memset(bag_out, 0, sizeof(bag_out));
    assert(!unwritten_bag_snapshot_has_unclaimed());
    assert(unwritten_bag_snapshot_save(bag_in, (uint32_t)sizeof(bag_in)));
    assert(unwritten_bag_snapshot_has_unclaimed());
    assert(unwritten_bag_snapshot_load(bag_out, (uint32_t)sizeof(bag_out)));
    assert(memcmp(bag_in, bag_out, sizeof(bag_in)) == 0);
    unwritten_bag_snapshot_mark_claimed();
    assert(!unwritten_bag_snapshot_has_unclaimed());

    /* Only the matching main bank may recover its previous campaign. */
    sMockFlash[UNWRITTEN_FLASH_SLOT_A_OFFSET + 16] ^= 0xFFu;
    unwritten_save_reset_all();
    assert(!unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    binding[0] = 0;
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_is_bw1_era());
    assert(unwritten_bw1_badge_count() == 8);

    /* Erase wipes both metadata slots AND Full PC Vault cleanly */
    assert(unwritten_save_erase_from_flash(mock_flash_write));
    assert(!unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_vault_read_begin(mock_flash_read) == 0u);

    unwritten_save_set_flash_io(mock_flash_read, mock_flash_write);
    unwritten_save_after_iris();
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));
    unwritten_save_reset_all();
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_save_get_state()->bw2_intro_pending == UNWRITTEN_SCENE_MEMORIES);
    uint8_t blocks[4097] = {42}, extra[3] = {1, 2, 3};
    blocks[4096] = 73;
    assert(unwritten_rosa_checkpoint(blocks, sizeof(blocks), extra, sizeof(extra), false));
    unwritten_save_clear_bw2_intro_pending();
    unwritten_set_active_era(UNWRITTEN_ERA_BW1);
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));
    unwritten_save_reset_all();
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_is_bw1_era());
    unwritten_save_mark_bw1_completed(0, 1, name);
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));
    unwritten_save_reset_all();
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_is_bw1_era() && unwritten_save_get_state()->bw2_intro_pending == UNWRITTEN_SCENE_RETURN);
    unwritten_timeskip_archive_bw1_team(fake_mons, 2u, 0u, 1u, name);
    assert(unwritten_save_get_state()->bw2_intro_pending == UNWRITTEN_SCENE_RETURN);
    assert(!unwritten_is_bw1_era());
    blocks[0] = blocks[4096] = extra[2] = 0;
    sMockFlash[UNWRITTEN_SAVE_TOTAL_BYTES - 1] ^= 1;
    assert(!unwritten_rosa_checkpoint(blocks, sizeof(blocks), extra, sizeof(extra), true));
    assert(blocks[0] == 0 && extra[2] == 0);
    sMockFlash[UNWRITTEN_SAVE_TOTAL_BYTES - 1] ^= 1;
    assert(unwritten_rosa_checkpoint(blocks, sizeof(blocks), extra, sizeof(extra), true));
    assert(blocks[0] == 42 && blocks[4096] == 73 && extra[2] == 3);
    unwritten_save_clear_bw2_intro_pending();
    unwritten_save_after_iris();
    assert(!unwritten_save_is_bw2_intro_pending());

    unwritten_save_start_campaign();
    unwritten_set_active_era(UNWRITTEN_ERA_BW1);
    unwritten_save_mark_bw1_completed(0, 1, name);
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));
    unwritten_save_reset_all();
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_is_bw1_era() && unwritten_save_get_state()->bw2_intro_pending == UNWRITTEN_SCENE_TWO_YEARS_LATER);
    unwritten_timeskip_archive_bw1_team(fake_mons, 2u, 0u, 1u, name);
    assert(unwritten_save_get_state()->bw2_intro_pending == UNWRITTEN_SCENE_TWO_YEARS_LATER);
    unwritten_save_clear_bw2_intro_pending();
    unwritten_save_after_iris();
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));
    unwritten_save_reset_all();
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_save_get_state()->bw2_intro_pending == UNWRITTEN_SCENE_MEETING);
    unwritten_save_clear_bw2_intro_pending();
    assert(unwritten_save_take_reunion());
    assert(!unwritten_save_take_reunion());
    assert(unwritten_reunited() && !unwritten_playing_hilbert());
    uint8_t rosa[32] = {1}, hilbert[32] = {2};
    unwritten_set_partner(hilbert, 0);
    assert(unwritten_swap_partner(rosa, 8) == 0);
    assert(rosa[0] == 2 && unwritten_playing_hilbert());
    uint8_t events[1246] = {11};
    unwritten_store_events(events);
    events[0] = 22;
    uint64_t before = unwritten_save_get_state()->generation;
    unwritten_cross_time(events, 66);
    assert(unwritten_is_bw1_era() && events[0] == 11 && unwritten_save_get_state()->return_cap == 66);
    assert(unwritten_save_get_state()->generation == before);
    events[0] = 33;
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));
    unwritten_save_reset_all();
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_is_bw1_era() && unwritten_playing_hilbert());
    assert(unwritten_swap_partner(rosa, 3) == 8);
    assert(rosa[0] == 1 && !unwritten_playing_hilbert());
    unwritten_cross_time(events, 0);
    assert(!unwritten_is_bw1_era() && events[0] == 22);
    unwritten_cross_time(events, 68);
    assert(unwritten_is_bw1_era() && events[0] == 33 && unwritten_save_get_state()->return_cap == 68);
    /* Midnight clears the parked trainer's daily flags and nothing either side of them. */
    memset(events, 0xff, sizeof(events));
    unwritten_store_events(events);
    unwritten_save_reset_parked_daily(0x35e, 0x0aa0, 0x0b03, 1245);
    const uint8_t *parked = unwritten_save_get_state()->other_events + 0x35e;
    for (unsigned flag = 0x0a90; flag <= 0x0b10; ++flag) {
        bool set = parked[flag / 8] & (1u << (flag & 7));
        assert(set == (flag < 0x0aa0 || flag > 0x0b03));
    }
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            main_c = tdir / "test_unwritten.c"
            bin_path = tdir / "test_unwritten"
            save_path = tdir / "unwritten_ext.bin"
            linked = json.loads((ROOT / "data/unwritten/statics.json").read_text())["linked_statics"]
            inherited = [row for row in linked if row["stage"] == "bw2_postgame"]
            self.assertEqual(len(inherited), 4)
            checks = "\n".join(
                f'assert(!unwritten_static_is_flag_suppressed({row["bw2_flag"]}u, false));'
                for row in inherited
            )
            harness = harness.replace("SINNOH_AWARDS", ", ".join(map(str, unwritten_layout.UNWRITTEN_SINNOH_BADGE_STAGES)))
            main_c.write_text(harness.replace("/* INHERITED_BATTLES */", checks), encoding="utf-8")
            cmd = [
                "cc",
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                f"-I{ROOT / 'compat/unwritten/src'}",
                f"-I{ROOT / 'compat/boundless-b2/src'}",
                str(main_c),
                str(ROOT / "compat/unwritten/src/unwritten_save_timeskip.c"),
                str(ROOT / "compat/boundless-b2/src/bb2_sha256.c"),
                "-o",
                str(bin_path),
            ]
            subprocess.run(cmd, check=True)
            subprocess.run([str(bin_path), str(save_path)], check=True)

    def test_unwritten_story_stage_dex_snapshots_and_option_a_caps_c_host(self):
        harness = r"""
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "unwritten_save_timeskip.h"

static uint8_t binding[32] = { 0x11, 0x22, 0x33, 0x44 };
static uint8_t sMockFlash[UNWRITTEN_SAVE_TOTAL_BYTES];

static bool mock_flash_read(uint32_t addr, void *dst, uint32_t len) {
    if (addr + len > sizeof(sMockFlash)) return false;
    memcpy(dst, sMockFlash + addr, len);
    return true;
}

static int fail_write;
static bool mock_flash_write(uint32_t addr, const void *src, uint32_t len) {
    if (addr + len > sizeof(sMockFlash)) return false;
    if (fail_write && --fail_write == 0) return false;
    memcpy(sMockFlash + addr, src, len);
    return true;
}

int main(void) {
    /* ABI invariant: UnwrittenSaveState sha256 stays at byte offset 2948. */
    assert(offsetof(UnwrittenSaveState, sha256) == 2948u);

    unwritten_save_set_flash_io(mock_flash_read, mock_flash_write);
    memset(sMockFlash, 0xFF, sizeof(sMockFlash));
    unwritten_save_reset_all();

    /* 1. CampaignStage & IdeologyChoice state machine + flash round-trip. */
    assert(unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_ACT1);
    assert(unwritten_save_get_ideology_choice() == UNWRITTEN_IDEOLOGY_UNSET);
    assert(!unwritten_save_is_act3_fresh_johto());
    assert(!unwritten_save_is_true_ending());
    assert(!unwritten_reunited());

    /* Out-of-range values are ignored cleanly. */
    unwritten_save_set_campaign_stage(99u);
    unwritten_save_set_ideology_choice(99u);
    assert(unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_ACT1);
    assert(unwritten_save_get_ideology_choice() == UNWRITTEN_IDEOLOGY_UNSET);

    unwritten_save_set_ideology_choice(UNWRITTEN_IDEOLOGY_TRUTH);
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT2_FRACTURED);
    assert(unwritten_save_get_ideology_choice() == UNWRITTEN_IDEOLOGY_TRUTH);
    assert(unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_ACT2_FRACTURED);
    assert(!unwritten_save_is_act3_fresh_johto());
    assert(!unwritten_save_is_true_ending());
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));

    unwritten_save_reset_all();
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_save_get_ideology_choice() == UNWRITTEN_IDEOLOGY_TRUTH);
    assert(unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_ACT2_FRACTURED);

    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT3_JOHTO);
    assert(unwritten_save_is_act3_fresh_johto());
    assert(!unwritten_save_is_true_ending());
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT3_HILBERT_FOUND);
    assert(unwritten_save_is_act3_fresh_johto());
    assert(!unwritten_save_is_true_ending());

    /* New progression requires UNWRITTEN_STAGE_TRUE_ENDING for unwritten_reunited(). */
    uint16_t name[UNWRITTEN_PLAYER_NAME_MAX] = { 'H', 'i', 'l', 'b', 'e', 'r', 't', 0 };
    unwritten_save_mark_bw1_completed(0u, 1u, name);
    unwritten_save_clear_bw2_intro_pending();
    unwritten_save_after_iris();
    unwritten_save_clear_bw2_intro_pending();
    (void)unwritten_save_take_reunion();
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_RETURN1_CLEARED);
    assert(!unwritten_save_is_act3_fresh_johto());
    assert(!unwritten_save_is_true_ending());
    assert(!unwritten_reunited());

    unwritten_save_set_ideology_choice(UNWRITTEN_IDEOLOGY_NEGATED);
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_TRUE_ENDING);
    assert(unwritten_save_is_true_ending());
    assert(unwritten_reunited());
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));

    unwritten_save_reset_all();
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_TRUE_ENDING);
    assert(unwritten_save_get_ideology_choice() == UNWRITTEN_IDEOLOGY_NEGATED);
    assert(unwritten_save_is_true_ending());
    assert(unwritten_reunited());

    /* 2. Separate Act I & Act II Pokédex snapshots + SHA-256 verification + corruption rejection. */
    assert(!unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT1));
    assert(!unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT2));

    uint8_t act1_dex[UNWRITTEN_STOCK_DEX_BYTES];
    uint8_t act2_dex[UNWRITTEN_STOCK_DEX_BYTES];
    uint8_t out_dex[UNWRITTEN_STOCK_DEX_BYTES];
    memset(act1_dex, 0, sizeof(act1_dex));
    memset(act2_dex, 0, sizeof(act2_dex));

    uint8_t bag[256] = {0};
    const UnwrittenSaveState before = *unwritten_save_get_state();
    uint8_t archived[UNWRITTEN_BOX_MON_RAW_BYTES] = {1};
    /* Vault invalidation and record, both three-write snapshots, then vault header and commit. */
    for (int step = 1; step <= 10; ++step) {
        fail_write = step;
        assert(!(unwritten_vault_write_begin(mock_flash_write) &&
                 unwritten_vault_write_mon(mock_flash_write, archived) &&
                 unwritten_commit_act1_archive(act1_dex, sizeof(act1_dex), bag, sizeof(bag))));
        assert(fail_write == 0);
        assert(memcmp(unwritten_save_get_state(), &before, sizeof(before)) == 0);
    }
    assert(unwritten_vault_write_begin(mock_flash_write));
    assert(unwritten_vault_write_mon(mock_flash_write, archived));
    assert(unwritten_commit_act1_archive(act1_dex, sizeof(act1_dex), bag, sizeof(bag)));
    assert(unwritten_vault_read_begin(mock_flash_read) == 1u);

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

    assert(unwritten_dex_snapshot_save(UNWRITTEN_DEX_SLOT_ACT1, act1_dex, sizeof(act1_dex)));
    assert(unwritten_dex_snapshot_save(UNWRITTEN_DEX_SLOT_ACT2, act2_dex, sizeof(act2_dex)));
    assert(unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT1));
    assert(unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT2));
    assert((unwritten_save_get_state()->dex_snapshot_flags &
            (UNWRITTEN_DEX_FLAG_ACT1_SAVED | UNWRITTEN_DEX_FLAG_ACT2_SAVED)) ==
           (UNWRITTEN_DEX_FLAG_ACT1_SAVED | UNWRITTEN_DEX_FLAG_ACT2_SAVED));

    memset(out_dex, 0, sizeof(out_dex));
    assert(unwritten_dex_snapshot_load(UNWRITTEN_DEX_SLOT_ACT1, out_dex, sizeof(out_dex)));
    assert(memcmp(out_dex, act1_dex, sizeof(act1_dex)) == 0);
    assert(unwritten_dex_snapshot_load(UNWRITTEN_DEX_SLOT_ACT2, out_dex, sizeof(out_dex)));
    assert(memcmp(out_dex, act2_dex, sizeof(act2_dex)) == 0);

    /* Payload bitflip must fail SHA-256 without clobbering caller buffer. */
    sMockFlash[UNWRITTEN_DEX_SLOT_ACT1_OFFSET + UNWRITTEN_DEX_HEADER_SIZE + 12u] ^= 0x01u;
    assert(!unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT1));
    memset(out_dex, 0xCC, sizeof(out_dex));
    assert(!unwritten_dex_snapshot_load(UNWRITTEN_DEX_SLOT_ACT1, out_dex, sizeof(out_dex)));
    assert(out_dex[0] == 0xCCu && out_dex[UNWRITTEN_STOCK_DEX_BYTES - 1u] == 0xCCu);
    sMockFlash[UNWRITTEN_DEX_SLOT_ACT1_OFFSET + UNWRITTEN_DEX_HEADER_SIZE + 12u] ^= 0x01u;
    assert(unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT1));

    /* True Ending merge verification. */
    uint8_t merged[UNWRITTEN_STOCK_DEX_BYTES];
    memcpy(merged, act2_dex, sizeof(merged));
    assert(unwritten_dex_merge_into(merged, act1_dex, sizeof(merged)));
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

    /* 3. Zero-overlap verification against max-capacity 1,208-mon UWPC Vault (both banks) + Rosa checkpoint. */
    uint8_t mon136[UNWRITTEN_BOX_MON_RAW_BYTES];
    for (int bank = 0; bank < 2; ++bank) {
        assert(unwritten_vault_write_begin(mock_flash_write));
        for (uint16_t i = 0u; i < UNWRITTEN_VAULT_MAX_MONS; ++i) {
            memset(mon136, (uint8_t)((i + (uint16_t)bank) & 0xFFu), sizeof(mon136));
            assert(unwritten_vault_write_mon(mock_flash_write, mon136));
        }
        assert(unwritten_vault_write_commit(mock_flash_write));
    }
    uint8_t rosa_blocks[8192];
    uint8_t rosa_extra[1024];
    memset(rosa_blocks, 0xA5, sizeof(rosa_blocks));
    memset(rosa_extra, 0x5A, sizeof(rosa_extra));
    assert(unwritten_rosa_checkpoint(rosa_blocks, sizeof(rosa_blocks), rosa_extra, sizeof(rosa_extra), false));

    /* Both Dex snapshots must remain completely untouched after max UWPC Vault + Rosa checkpoint writes. */
    assert(unwritten_dex_snapshot_load(UNWRITTEN_DEX_SLOT_ACT1, out_dex, sizeof(out_dex)));
    assert(memcmp(out_dex, act1_dex, sizeof(act1_dex)) == 0);
    assert(unwritten_dex_snapshot_load(UNWRITTEN_DEX_SLOT_ACT2, out_dex, sizeof(out_dex)));
    assert(memcmp(out_dex, act2_dex, sizeof(act2_dex)) == 0);

    /* Re-saving both Dex snapshots must leave UWPC Vault + Rosa checkpoint completely intact. */
    assert(unwritten_dex_snapshot_save(UNWRITTEN_DEX_SLOT_ACT1, act1_dex, sizeof(act1_dex)));
    assert(unwritten_dex_snapshot_save(UNWRITTEN_DEX_SLOT_ACT2, act2_dex, sizeof(act2_dex)));
    assert(unwritten_vault_read_begin(mock_flash_read) == UNWRITTEN_VAULT_MAX_MONS);
    assert(unwritten_vault_read_mon(mock_flash_read, UNWRITTEN_VAULT_MAX_MONS - 1u, mon136));
    assert(mon136[0] == (uint8_t)((UNWRITTEN_VAULT_MAX_MONS - 1u + 1u) & 0xFFu));
    memset(rosa_blocks, 0, sizeof(rosa_blocks));
    memset(rosa_extra, 0, sizeof(rosa_extra));
    assert(unwritten_rosa_checkpoint(rosa_blocks, sizeof(rosa_blocks), rosa_extra, sizeof(rosa_extra), true));
    assert(rosa_blocks[0] == 0xA5u && rosa_extra[1023] == 0x5Au);

    /* Erase invalidates both Dex snapshots. */
    assert(unwritten_save_erase_from_flash(mock_flash_write));
    assert(!unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT1));
    assert(!unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT2));

    /* 4. Option A Act III level cap progression. */
    assert(unwritten_compute_act3_level_cap(UNWRITTEN_STAGE_ACT1, 0u, false, false, false) == 0u);
    assert(unwritten_compute_act3_level_cap(UNWRITTEN_STAGE_ACT2, 0u, false, false, false) == 0u);
    assert(unwritten_compute_act3_level_cap(UNWRITTEN_STAGE_ACT2_FRACTURED, 0u, false, false, false) == 0u);

    static const uint32_t kExpectedJohto[9] = { 24u, 29u, 34u, 39u, 44u, 49u, 54u, 59u, 62u };
    for (uint8_t b = 0u; b <= 8u; ++b) {
        assert(unwritten_compute_act3_level_cap(UNWRITTEN_STAGE_ACT3_JOHTO, b, false, false, false) == kExpectedJohto[b]);
        assert(unwritten_compute_act3_level_cap(UNWRITTEN_STAGE_ACT3_HILBERT_FOUND, b, false, false, false) == kExpectedJohto[b]);
    }
    assert(unwritten_compute_act3_level_cap(UNWRITTEN_STAGE_RETURN1_CLEARED, 8u, false, false, false) == 67u);
    assert(unwritten_compute_act3_level_cap(UNWRITTEN_STAGE_TRUE_ENDING, 8u, false, false, false) == 82u);
    assert(unwritten_compute_act3_level_cap(UNWRITTEN_STAGE_TRUE_ENDING, 8u, true, false, false) == 86u);
    assert(unwritten_compute_act3_level_cap(UNWRITTEN_STAGE_TRUE_ENDING, 8u, true, true, false) == 95u);
    assert(unwritten_compute_act3_level_cap(UNWRITTEN_STAGE_TRUE_ENDING, 8u, true, true, true) == 100u);

    return 0;
}
"""
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            main_c = tdir / "test_unwritten_stage1.c"
            bin_path = tdir / "test_unwritten_stage1"
            main_c.write_text(harness, encoding="utf-8")
            cmd = [
                "cc",
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                f"-I{ROOT / 'compat/unwritten/src'}",
                f"-I{ROOT / 'compat/boundless-b2/src'}",
                str(main_c),
                str(ROOT / "compat/unwritten/src/unwritten_save_timeskip.c"),
                str(ROOT / "compat/boundless-b2/src/bb2_sha256.c"),
                "-o",
                str(bin_path),
            ]
            subprocess.run(cmd, check=True)
            subprocess.run([str(bin_path)], check=True)

    def test_unwritten_fracture_dual_order_vault2_and_ideology_c_host(self):
        harness = r"""
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "unwritten_fracture.h"

static uint8_t binding[32] = { 0xA1, 0xB2, 0xC3, 0xD4 };
static uint8_t sMockFlash[UNWRITTEN_SAVE_TOTAL_BYTES];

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
    MOCK_TRAY_BYTES      = MOCK_SLOTS_PER_BOX * UNWRITTEN_BOX_MON_RAW_BYTES,
    MOCK_SAVE_SIZE       = MOCK_BOXES_BASE_OFF + (MOCK_BOX_COUNT * MOCK_TRAY_BYTES),
    MOCK_EXTRA_SIZE      = 512u
};

static uint8_t sMockRosaSave[MOCK_SAVE_SIZE];
static uint8_t sMockRosaExtra[MOCK_EXTRA_SIZE];
static uint32_t sMockTrayOffsets[MOCK_BOX_COUNT];

typedef struct {
    uint8_t slots[64][UNWRITTEN_BOX_MON_RAW_BYTES];
    uint16_t count;
    uint16_t capacity;
} MockLivePc;

static bool mock_is_occupied(const uint8_t mon[UNWRITTEN_BOX_MON_RAW_BYTES], void *ctx) {
    (void)ctx;
    return mon[0] != 0u || mon[1] != 0u;
}

static bool mock_insert_mon(const uint8_t mon[UNWRITTEN_BOX_MON_RAW_BYTES], void *ctx) {
    MockLivePc *pc = (MockLivePc *)ctx;
    if (pc->count >= pc->capacity) {
        return false;
    }
    memcpy(pc->slots[pc->count++], mon, UNWRITTEN_BOX_MON_RAW_BYTES);
    return true;
}

static void make_mon(uint8_t out[UNWRITTEN_BOX_MON_RAW_BYTES], uint8_t tag, uint8_t seq) {
    memset(out, tag, UNWRITTEN_BOX_MON_RAW_BYTES);
    out[0] = tag;
    out[1] = seq;
    out[135] = (uint8_t)(tag ^ seq);
}

static void init_mock_layout(UnwrittenVault2Layout *layout) {
    for (uint32_t t = 0u; t < MOCK_BOX_COUNT; ++t) {
        sMockTrayOffsets[t] = MOCK_BOXES_BASE_OFF + (t * MOCK_TRAY_BYTES);
    }
    memset(layout, 0, sizeof(*layout));
    layout->save_size = MOCK_SAVE_SIZE;
    layout->extra_size = MOCK_EXTRA_SIZE;
    layout->party_count_offset = MOCK_PARTY_COUNT_OFF;
    layout->party_mons_offset = MOCK_PARTY_MONS_OFF;
    layout->party_mon_stride = UNWRITTEN_PARTY_MON_RAW_BYTES;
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
        uint8_t mon[UNWRITTEN_BOX_MON_RAW_BYTES];
        make_mon(mon, 0x10u, (uint8_t)(i + 1u));
        memcpy(sMockRosaSave + MOCK_PARTY_MONS_OFF + (i * UNWRITTEN_PARTY_MON_RAW_BYTES), mon, sizeof(mon));
    }
    /* 1 Day Care mon in slot 1 */
    uint32_t dc_used = 1u;
    memcpy(sMockRosaSave + MOCK_DAYCARE_OFF + MOCK_DC_SLOT_STRIDE, &dc_used, sizeof(dc_used));
    {
        uint8_t mon[UNWRITTEN_BOX_MON_RAW_BYTES];
        make_mon(mon, 0x20u, 1u);
        memcpy(sMockRosaSave + MOCK_DAYCARE_OFF + MOCK_DC_SLOT_STRIDE + 4u, mon, sizeof(mon));
    }
    /* 4 PC Box mons including extended Box 35 (> 24 stock boxes!) */
    const uint32_t trays[4] = { 0u, 7u, 23u, 35u };
    const uint32_t slots[4] = { 0u, 14u, 29u, 5u };
    for (uint8_t i = 0u; i < 4u; ++i) {
        uint8_t mon[UNWRITTEN_BOX_MON_RAW_BYTES];
        make_mon(mon, 0x30u, (uint8_t)(i + 1u));
        uint32_t off = sMockTrayOffsets[trays[i]] + (slots[i] * UNWRITTEN_BOX_MON_RAW_BYTES);
        memcpy(sMockRosaSave + off, mon, sizeof(mon));
    }
}

static void init_dex(uint8_t dex[UNWRITTEN_STOCK_DEX_BYTES], uint8_t caught_mask, uint8_t seen_mask) {
    memset(dex, 0, UNWRITTEN_STOCK_DEX_BYTES);
    uint32_t magic = 0xbeefcafeu;
    uint32_t flags = (1u << 2);
    memcpy(dex, &magic, 4u);
    memcpy(dex + 4u, &flags, 4u);
    dex[0x008u] = caught_mask;
    dex[0x05Cu] = seen_mask;
    dex[0x1ACu] = seen_mask;
}

int main(void) {
    UnwrittenVault2Layout layout;
    init_mock_layout(&layout);

    unwritten_save_set_flash_io(mock_flash_read, mock_flash_write);
    memset(sMockFlash, 0xFF, sizeof(sMockFlash));
    unwritten_save_reset_all();

    /* === 1. Trigger gating: NEVER fires on defeat, wrong trainer, wrong zone, BW1 era, or non-Act2 stage === */
    unwritten_set_active_era(UNWRITTEN_ERA_BW2);
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT2);
    assert(!unwritten_fracture_should_trigger_for_state(345u, 604u, false)); /* Real loss retries normally! */
    assert(!unwritten_fracture_should_trigger_for_state(344u, 604u, true));  /* Wrong trainer */
    assert(!unwritten_fracture_should_trigger_for_state(345u, 605u, true));  /* Wrong zone */
    assert(unwritten_fracture_should_trigger_for_state(345u, 604u, true));   /* Exact Act II Ghetsis win */

    /* Mid-battle lethal clamp: Ghetsis's LAST mon survives at 1 HP and never faints! */
    uint16_t dmg = 200u;
    assert(!unwritten_fracture_check_lethal_lockout_core(345u, 604u, true, 2u, 120, &dmg)); /* Not last mon */
    assert(dmg == 200u);
    assert(!unwritten_fracture_check_lethal_lockout_core(345u, 604u, false, 1u, 120, &dmg)); /* Player mon */
    assert(dmg == 200u);
    dmg = 80u;
    assert(!unwritten_fracture_check_lethal_lockout_core(345u, 604u, true, 1u, 120, &dmg)); /* Non-lethal hit */
    assert(dmg == 80u);
    dmg = 200u;
    assert(unwritten_fracture_check_lethal_lockout_core(345u, 604u, true, 1u, 120, &dmg));  /* Lethal hit on last mon! */
    assert(dmg == 119u); /* Clamped so enemy survives at 1 HP */
    dmg = 50u;
    assert(unwritten_fracture_check_lethal_lockout_core(345u, 604u, true, 1u, 1, &dmg));    /* Multi-hit safety at 1 HP */
    assert(dmg == 0u);

    unwritten_set_active_era(UNWRITTEN_ERA_BW1);
    assert(!unwritten_fracture_should_trigger_for_state(345u, 604u, true));  /* Never in BW1 era */
    unwritten_set_active_era(UNWRITTEN_ERA_BW2);
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT3_HILBERT_FOUND);
    assert(!unwritten_fracture_should_trigger_for_state(345u, 604u, true));  /* Return #1 resolves cleanly! */
    dmg = 200u;
    assert(!unwritten_fracture_check_lethal_lockout_core(345u, 604u, true, 1u, 120, &dmg)); /* Return #1 lets Ghetsis faint! */
    assert(dmg == 200u);

    /* === 2. Order 1: Act I (Hilbert) -> Act II (Rosa) -> Fracture -> Title -> Act III -> Vault #2 Restore === */
    unwritten_save_reset_all();
    unwritten_set_active_era(UNWRITTEN_ERA_BW1);
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT1);

    /* Accumula Town ideology choice via UNWRITTEN_BW1_WORK_IDEOLOGY (0x41F0) */
    unwritten_sync_bw1_ideology_from_work(UNWRITTEN_IDEOLOGY_TRUTH);
    assert(unwritten_save_get_ideology_choice() == UNWRITTEN_IDEOLOGY_TRUTH);
    uint16_t *ideo_work = unwritten_event_work_get_work_ptr(UNWRITTEN_BW1_WORK_IDEOLOGY);
    assert(ideo_work != NULL && *ideo_work == UNWRITTEN_IDEOLOGY_TRUTH);

    uint8_t dex1[UNWRITTEN_STOCK_DEX_BYTES];
    uint8_t dex2[UNWRITTEN_STOCK_DEX_BYTES];
    uint8_t live_dex[UNWRITTEN_STOCK_DEX_BYTES];
    init_dex(dex1, 0x03u, 0x07u);
    init_dex(dex2, 0x0Cu, 0x1Cu);

    uint16_t hname[UNWRITTEN_PLAYER_NAME_MAX] = { 'H', 'i', 'l', 'b', 'e', 'r', 't', 0 };
    assert(unwritten_dex_snapshot_save(UNWRITTEN_DEX_SLOT_ACT1, dex1, sizeof(dex1)));
    unwritten_save_mark_bw1_completed(0u, 0u, hname);
    assert(unwritten_save_get_state()->bw2_intro_pending == UNWRITTEN_SCENE_TWO_YEARS_LATER);
    uint8_t fake_bw1[UNWRITTEN_PARTY_MON_RAW_BYTES];
    memset(fake_bw1, 0x77, sizeof(fake_bw1));
    unwritten_timeskip_archive_bw1_team(fake_bw1, 1u, 0u, 0u, hname);
    assert(!unwritten_is_bw1_era());
    unwritten_save_clear_bw2_intro_pending();
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT2);
    assert(!unwritten_playing_hilbert() && !(unwritten_save_get_state()->header_flags & UNWRITTEN_HDR_FLAG_HILBERT));

    /* Rosa plays Act II with Dex2 and beats Ghetsis (tr=345, z=604) */
    populate_mock_rosa_act2_save();
    memcpy(live_dex, dex2, sizeof(live_dex));
    bool clear_roster = false, aspertia_spawn = false;
    assert(unwritten_fracture_apply_transition_core(
        sMockRosaSave, sizeof(sMockRosaSave), sMockRosaExtra, sizeof(sMockRosaExtra),
        live_dex, sizeof(live_dex), &clear_roster, &aspertia_spawn));
    assert(clear_roster && aspertia_spawn);
    assert(unwritten_save_is_act2_fracture_vault_active());
    assert(unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_ACT3_JOHTO);
    assert(unwritten_save_get_state()->bw2_intro_pending == UNWRITTEN_SCENE_ACT3_WAKE);
    assert((unwritten_save_get_dex_snapshot_flags() & UNWRITTEN_DEX_FLAG_HILBERT_ACTIVE) != 0u);
    assert(live_dex[0x008u] == (0x03u | 0x0Cu)); /* Pokédex never resets: Dex1 | Dex2 preserved! */
    assert(unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT2));

    /* Persist to flash, reload, and clear UNWRITTEN_SCENE_ACT3_WAKE on Continue */
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));
    unwritten_save_reset_all();
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_save_is_act2_fracture_vault_active());
    assert(unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_ACT3_JOHTO);
    assert(unwritten_save_get_state()->bw2_intro_pending == UNWRITTEN_SCENE_ACT3_WAKE);
    assert(unwritten_save_get_ideology_choice() == UNWRITTEN_IDEOLOGY_TRUTH);
    unwritten_save_clear_bw2_intro_pending();
    assert(!unwritten_save_take_reunion());
    assert(!unwritten_reunited());

    /* Act III Johto: Rosa catches 3 Johto mons + marks Johto species 0x20 in live_dex */
    MockLivePc live_pc;
    memset(&live_pc, 0, sizeof(live_pc));
    live_pc.capacity = 64u;
    for (uint8_t i = 0u; i < 3u; ++i) {
        uint8_t jmon[UNWRITTEN_BOX_MON_RAW_BYTES];
        make_mon(jmon, 0x90u, (uint8_t)(i + 1u));
        assert(mock_insert_mon(jmon, &live_pc));
    }
    live_dex[0x008u] |= 0x20u;
    live_dex[0x05Cu] |= 0x20u;

    /* Vault #2 corruption check must fail closed without altering state or live PC! */
    sMockFlash[UNWRITTEN_SAVE_TOTAL_BYTES - 1u] ^= 0x80u;
    uint16_t restored = 0u;
    assert(!unwritten_fracture_restore_vault2_core(
        &layout, live_dex, sizeof(live_dex), mock_is_occupied, mock_insert_mon, &live_pc, &restored));
    assert(restored == 0u && live_pc.count == 3u);
    assert(unwritten_save_is_act2_fracture_vault_active());
    assert(unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_ACT3_JOHTO);
    sMockFlash[UNWRITTEN_SAVE_TOTAL_BYTES - 1u] ^= 0x80u;

    /* Vault #2 stays shut until Return #1, which only a reunited Rosa can reach. */
    assert(!unwritten_fracture_restore_vault2_core(
        &layout, live_dex, sizeof(live_dex), mock_is_occupied, mock_insert_mon, &live_pc, &restored));
    assert(restored == 0u && live_pc.count == 3u && unwritten_save_is_act2_fracture_vault_active());
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT3_HILBERT_FOUND);

    /* Valid Return #1 Vault #2 restoration: non-destructive + Dex2 merge + stage advance! */
    assert(unwritten_fracture_restore_vault2_core(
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
    assert(!unwritten_save_is_act2_fracture_vault_active());
    assert(unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_RETURN1_CLEARED);

    /* Bug A1 & C5 regression: Postgame stage 6 must never be downgraded back to 5,
     * AND True Ending in BW1 era must still flush any pending Vault #2 mons! */
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_TRUE_ENDING);
    unwritten_set_active_era(UNWRITTEN_ERA_BW1);
    unwritten_save_set_act2_fracture_vault_active(true);
    assert(unwritten_fracture_restore_vault2_core(
        &layout, live_dex, sizeof(live_dex), mock_is_occupied, mock_insert_mon, &live_pc, &restored));
    assert(unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_TRUE_ENDING);
    assert(!unwritten_save_is_act2_fracture_vault_active());
    /* H3/H4 regression: SELECT trainer switching blocked in Ilex/Giant Chasm/Accumula pre-True-Ending,
     * allowed in normal Johto zones and everywhere once True Ending is reached. */
    unwritten_set_active_era(UNWRITTEN_ERA_BW2);
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT3_HILBERT_FOUND);
    assert(unwritten_can_switch_trainer_in_zone(1055u));
    assert(!unwritten_can_switch_trainer_in_zone(1120u));
    assert(!unwritten_can_switch_trainer_in_zone(604u));
    assert(!unwritten_can_switch_trainer_in_zone(1677u));
    unwritten_save_set_ideology_choice(UNWRITTEN_IDEOLOGY_NEGATED);
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_TRUE_ENDING);
    assert(unwritten_can_switch_trainer_in_zone(1120u));
    /* C3 regression: Perish Song / Destiny Bond faint lockout guards Ghetsis's final mon in Act II. */
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT2);
    assert(unwritten_fracture_check_faint_lockout_core(345u, 604u, true, 1u));
    assert(!unwritten_fracture_check_faint_lockout_core(345u, 604u, true, 2u));
    assert(!unwritten_fracture_check_faint_lockout_core(345u, 604u, false, 1u));
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_RETURN1_CLEARED);

    /* === 3. Order 2: Act II (Rosa) -> Fracture -> Title -> Act I (Hilbert) -> Title -> Act III === */
    memset(sMockFlash, 0xFF, sizeof(sMockFlash));
    unwritten_save_reset_all();
    unwritten_set_active_era(UNWRITTEN_ERA_BW2);
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT2);
    assert(unwritten_save_get_state()->bw1_completed == 0u);

    populate_mock_rosa_act2_save();
    memcpy(live_dex, dex2, sizeof(live_dex));
    clear_roster = true;
    aspertia_spawn = true;
    assert(unwritten_fracture_apply_transition_core(
        sMockRosaSave, sizeof(sMockRosaSave), sMockRosaExtra, sizeof(sMockRosaExtra),
        live_dex, sizeof(live_dex), &clear_roster, &aspertia_spawn));
    assert(!clear_roster && !aspertia_spawn);
    assert(unwritten_save_is_act2_fracture_vault_active());
    assert(unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_ACT2_FRACTURED);
    assert(unwritten_save_get_state()->bw2_intro_pending == UNWRITTEN_SCENE_MEMORIES);
    assert(unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT2));
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));

    /* Continue (UNWRITTEN_SCENE_MEMORIES) -> launch Hilbert Act I with blank Dex1, keeping 0x180000 intact */
    assert(unwritten_rosa_checkpoint_verify(sizeof(sMockRosaSave), sizeof(sMockRosaExtra)));
    unwritten_set_active_era(UNWRITTEN_ERA_BW1);
    unwritten_save_clear_bw2_intro_pending();
    assert(unwritten_playing_hilbert() && (unwritten_save_get_state()->header_flags & UNWRITTEN_HDR_FLAG_HILBERT));

    /* Hilbert sets Ideals directly through BW1 EventWork 0x41F0 */
    uint16_t *wptr = unwritten_event_work_get_work_ptr(UNWRITTEN_BW1_WORK_IDEOLOGY);
    assert(wptr != NULL);
    *wptr = UNWRITTEN_IDEOLOGY_IDEALS;
    assert(unwritten_save_get_ideology_choice() == UNWRITTEN_IDEOLOGY_IDEALS);

    /* Hilbert finishes Act I -> must queue UNWRITTEN_SCENE_RETURN (not UNWRITTEN_SCENE_TWO_YEARS_LATER) */
    unwritten_save_mark_bw1_completed(0u, 2u, hname);
    assert(unwritten_save_get_state()->bw1_completed == 1u);
    assert(unwritten_save_get_state()->bw2_intro_pending == UNWRITTEN_SCENE_RETURN);
    unwritten_timeskip_archive_bw1_team(fake_bw1, 1u, 0u, 2u, hname);
    assert(!unwritten_is_bw1_era());
    assert(unwritten_save_get_state()->bw2_intro_pending == UNWRITTEN_SCENE_RETURN);

    /* Continue (UNWRITTEN_SCENE_RETURN) -> restore Rosa 0x180000 non-destructively + swap Dex1 + Act III */
    uint8_t restored_save[MOCK_SAVE_SIZE];
    uint8_t restored_extra[MOCK_EXTRA_SIZE];
    memset(restored_save, 0, sizeof(restored_save));
    memset(restored_extra, 0, sizeof(restored_extra));
    memcpy(live_dex, dex1, sizeof(live_dex)); /* Starts as Hilbert's live BW1 Dex1 */

    assert(unwritten_fracture_apply_return_from_act1_core(
        restored_save, sizeof(restored_save), restored_extra, sizeof(restored_extra),
        live_dex, sizeof(live_dex), &clear_roster, &aspertia_spawn));
    assert(clear_roster && aspertia_spawn);
    assert(restored_save[0] == 0x5Au && restored_extra[MOCK_EXTRA_SIZE - 1u] == 0xC3u);
    assert(unwritten_save_is_act2_fracture_vault_active()); /* Vault #2 NOT erased! */
    assert(unwritten_rosa_checkpoint_verify(sizeof(sMockRosaSave), sizeof(sMockRosaExtra)));
    assert(unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT1));
    assert(live_dex[0x008u] == (0x03u | 0x0Cu)); /* Pokédex never resets: Dex1 | Dex2 preserved! */
    assert((unwritten_save_get_dex_snapshot_flags() & UNWRITTEN_DEX_FLAG_HILBERT_ACTIVE) != 0u);
    assert(unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_ACT3_JOHTO);
    unwritten_save_clear_bw2_intro_pending();
    assert(!unwritten_playing_hilbert() && !(unwritten_save_get_state()->header_flags & UNWRITTEN_HDR_FLAG_HILBERT));
    assert(!unwritten_save_take_reunion()); /* Vault #1 stays sealed until True Ending! */
    assert(!unwritten_reunited());

    /* Verify Order 2 Act II dragon coin flip + contradiction paradox + flash persistence */
    uint8_t seen_b2 = 0u, seen_w2 = 0u;
    for (uint32_t seed = 0u; seed < 32u; ++seed) {
        uint8_t rolled = unwritten_save_roll_act2_dragon_coinflip(seed);
        if (rolled == UNWRITTEN_ACT2_DRAGON_BLACK2) seen_b2 = 1u;
        if (rolled == UNWRITTEN_ACT2_DRAGON_WHITE2) seen_w2 = 1u;
    }
    assert(seen_b2 && seen_w2);
    /* Lock Order 2 Act II to Black 2 while Act I picked Ideals -> dragon paradox is true! */
    unwritten_save_set_act2_dragon_version(UNWRITTEN_ACT2_DRAGON_BLACK2);
    assert(unwritten_save_get_act2_dragon_version() == UNWRITTEN_ACT2_DRAGON_BLACK2);
    assert(unwritten_save_has_dragon_paradox());
    /* Lock to White 2 matching Act I Ideals -> no paradox */
    unwritten_save_set_act2_dragon_version(UNWRITTEN_ACT2_DRAGON_WHITE2);
    assert(!unwritten_save_has_dragon_paradox());
    /* Negate ideology on Return #2 & verify flash persistence (dragon lock persists!) */
    unwritten_save_set_act2_dragon_version(UNWRITTEN_ACT2_DRAGON_BLACK2);
    unwritten_sync_bw1_ideology_from_work(UNWRITTEN_IDEOLOGY_NEGATED);
    assert(unwritten_save_get_ideology_choice() == UNWRITTEN_IDEOLOGY_NEGATED);
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));
    unwritten_save_reset_all();
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(unwritten_save_get_ideology_choice() == UNWRITTEN_IDEOLOGY_NEGATED);
    assert(unwritten_save_get_act2_dragon_version() == UNWRITTEN_ACT2_DRAGON_BLACK2);
    assert(unwritten_save_is_act2_fracture_vault_active());
    assert(unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_ACT3_JOHTO);

    return 0;
}
"""
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            main_c = tdir / "test_unwritten_fracture.c"
            bin_path = tdir / "test_unwritten_fracture"
            main_c.write_text(harness, encoding="utf-8")
            cmd = [
                "cc",
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-DBB2_HOST_TEST",
                f"-I{ROOT / 'compat/unwritten/src'}",
                f"-I{ROOT / 'compat/boundless-b2/src'}",
                str(main_c),
                str(ROOT / "compat/unwritten/src/unwritten_save_timeskip.c"),
                str(ROOT / "compat/unwritten/src/unwritten_fracture.c"),
                str(ROOT / "compat/boundless-b2/src/bb2_sha256.c"),
                "-o",
                str(bin_path),
            ]
            subprocess.run(cmd, check=True)
            subprocess.run([str(bin_path)], check=True)

    def test_unwritten_reunion_c_host(self):
        harness = r"""
#include <assert.h>
#include <string.h>
#include "unwritten_reunion.h"

static uint8_t flash[UNWRITTEN_SAVE_TOTAL_BYTES], live[40][UNWRITTEN_REUNION_TRAY_BYTES], parked[40][UNWRITTEN_REUNION_TRAY_BYTES];
static bool rd(uint32_t a, void *d, uint32_t n) { memcpy(d, flash + a, n); return a + n <= sizeof(flash); }
static bool wr(uint32_t a, const void *s, uint32_t n) { memcpy(flash + a, s, n); return a + n <= sizeof(flash); }
static bool occupied(const uint8_t *m) { return m[0] != 0; }
static void clear(uint8_t *m) { memset(m, 0, UNWRITTEN_BOX_MON_RAW_BYTES); }
static void put(uint8_t (*b)[UNWRITTEN_REUNION_TRAY_BYTES], unsigned slot, uint8_t who, unsigned id)
{
    uint8_t *m = b[slot / 30] + slot % 30 * UNWRITTEN_BOX_MON_RAW_BYTES;
    memset(m, who, UNWRITTEN_BOX_MON_RAW_BYTES);
    m[1] = (uint8_t)id; m[2] = (uint8_t)(id >> 8);
}
static unsigned seen(uint8_t who, unsigned id)
{
    unsigned n = 0;
    for (unsigned s = 0; s < 1200; ++s) {
        uint8_t *m = live[s / 30] + s % 30 * UNWRITTEN_BOX_MON_RAW_BYTES;
        n += m[0] == who && m[1] == (uint8_t)id && m[2] == (uint8_t)(id >> 8);
    }
    return n;
}
/* `gap` spreads a collection out so that it leaves empty slots behind. */
static uint8_t run(UnwrittenReunionBoxes *b, unsigned rosa, unsigned rgap, unsigned his, unsigned hgap, unsigned team)
{
    static uint8_t party[6][UNWRITTEN_BOX_MON_RAW_BYTES];
    memset(live, 0, sizeof(live)); memset(parked, 0, sizeof(parked)); memset(b, 0, sizeof(*b));
    for (unsigned i = 0; i < rosa; ++i) put(parked, i * rgap, 'R', i);
    for (unsigned i = 0; i < his; ++i) put(live, i * hgap, 'H', i);
    for (unsigned i = 0; i < team; ++i) { memset(party[i], 'T', sizeof(party[i])); party[i][1] = (uint8_t)i; party[i][2] = 0; }
    for (unsigned t = 0; t < 40; ++t) b->trays[t] = live[t];
    b->party = (const uint8_t (*)[UNWRITTEN_BOX_MON_RAW_BYTES])party; b->party_count = (uint8_t)team;
    b->parked = (const uint8_t (*)[UNWRITTEN_REUNION_TRAY_BYTES])parked; b->occupied = occupied; b->clear = clear;
    uint8_t layout = unwritten_reunion_merge_boxes(b);
    if (layout != UNWRITTEN_REUNION_FULL) {
        unsigned total = 0;
        for (unsigned s = 0; s < 1200; ++s) total += occupied(live[s / 30] + s % 30 * UNWRITTEN_BOX_MON_RAW_BYTES);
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
    assert(unwritten_same_trainer_name(rosa, same));
    assert(!unwritten_same_trainer_name(rosa, hilbert));
    assert(unwritten_distinct_trainer_id(17, 42) == 17);
    for (uint32_t id = 0; id <= 0xffff; ++id) {
        assert((uint16_t)unwritten_distinct_trainer_id(id, id) != id);
        assert((uint16_t)unwritten_distinct_trainer_id(id | 0xabcd0000u, id) != id);
    }
    static UnwrittenReunionBoxes b;
    /* Rosa's 40 across 4 boxes stay put, his six get box 5, and his own gaps survive in boxes 6..8. */
    assert(run(&b, 40, 3, 25, 3, 6) == UNWRITTEN_REUNION_SEPARATE);
    assert(b.hilbert_first_tray == 4 && b.hilbert_tray_count == 4);
    for (unsigned i = 0; i < 40; ++i) assert(live[i * 3 / 30][i * 3 % 30 * UNWRITTEN_BOX_MON_RAW_BYTES] == 'R');
    for (unsigned i = 0; i < 6; ++i) assert(live[4][i * UNWRITTEN_BOX_MON_RAW_BYTES] == 'T');
    for (unsigned i = 0; i < 25; ++i) assert(live[5 + i * 3 / 30][i * 3 % 30 * UNWRITTEN_BOX_MON_RAW_BYTES] == 'H');
    assert(run(&b, 0, 1, 0, 1, 6) == UNWRITTEN_REUNION_SEPARATE && b.hilbert_first_tray == 0 && b.hilbert_tray_count == 1);
    assert(run(&b, 9, 1, 0, 1, 0) == UNWRITTEN_REUNION_SEPARATE && b.hilbert_first_tray == UNWRITTEN_REUNION_NO_TRAY);
    /* 20 + 1 + 20 boxes don't fit in 40, but his 599 do without their gaps. */
    assert(run(&b, 600, 1, 300, 2, 6) == UNWRITTEN_REUNION_COMPACT && b.hilbert_first_tray == 20 && b.hilbert_tray_count == 11);
    assert(live[20][0] == 'T' && live[20][6 * UNWRITTEN_BOX_MON_RAW_BYTES] == 'H');
    /* Rosa has one Pokémon in box 40: only packing everyone fits. */
    assert(run(&b, 400, 2, 700, 1, 6) == UNWRITTEN_REUNION_PACKED && b.hilbert_first_tray == UNWRITTEN_REUNION_NO_TRAY);
    assert(run(&b, 600, 1, 594, 1, 6) == UNWRITTEN_REUNION_COMPACT);
    assert(run(&b, 594, 2, 600, 1, 6) == UNWRITTEN_REUNION_PACKED);
    /* One too many: refused before anything moves. */
    assert(run(&b, 595, 2, 600, 1, 6) == UNWRITTEN_REUNION_FULL);
    for (unsigned i = 0; i < 600; ++i) assert(live[i / 30][i % 30 * UNWRITTEN_BOX_MON_RAW_BYTES] == 'H');

    assert(unwritten_reunion_stack_room(0, 5, false) == 5 && unwritten_reunion_stack_room(990, 50, false) == 9);
    assert(unwritten_reunion_stack_room(999, 1, false) == 0 && unwritten_reunion_stack_room(1000, 1, false) == 0);
    assert(unwritten_reunion_stack_room(0, 3, true) == 1 && unwritten_reunion_stack_room(1, 1, true) == 0);
    assert(unwritten_reunion_item_is_unique(641) && !unwritten_reunion_item_is_unique(242));
    assert(unwritten_reunion_item_is_dropped(616) && unwritten_reunion_item_is_dropped(422) && !unwritten_reunion_item_is_dropped(483));
    assert(unwritten_reunion_join_cash(1000, 2000) == 3000 && unwritten_reunion_join_cash(9999999, 1) == 9999999);
    assert(unwritten_reunion_join_cash(0xFFFFFFFFu, 0xFFFFFFFFu) == 9999999);

    /* Parking uses the vault slot that does not hold Hilbert's Act I team, and fails closed. */
    unwritten_save_set_flash_io(rd, wr);
    unwritten_save_reset_all();
    static uint8_t mon[UNWRITTEN_BOX_MON_RAW_BYTES] = { 7 }, back[UNWRITTEN_BOX_MON_RAW_BYTES], blob[0x2BF00], out[64];
    for (unsigned gen = 1; gen <= 2; ++gen) {
        assert(unwritten_vault_write_begin(wr) && unwritten_vault_write_mon(wr, mon) && unwritten_vault_write_commit(wr));
        memset(blob, 0x40 + (int)gen, sizeof(blob));
        const UnwrittenParkPart parts[2] = { { blob, 100 }, { blob, sizeof(blob) - 100 } };
        assert(unwritten_park_write(parts, 2) && unwritten_park_verify(sizeof(blob)) && !unwritten_park_verify(sizeof(blob) - 1));
        assert(unwritten_surplus_bag_save(blob, 0x9ec));
        assert(unwritten_vault_read_begin(rd) == 1 && unwritten_vault_read_mon(rd, 0, back) && !memcmp(mon, back, sizeof(mon)));
        assert(unwritten_park_verify(sizeof(blob)) && unwritten_park_read(sizeof(blob) - 64, out, 64) && out[0] == 0x40 + (int)gen);
        flash[unwritten_save_park_base() + 0x1000] ^= 1;
        assert(!unwritten_park_verify(sizeof(blob)));
    }
    const UnwrittenParkPart too_big = { blob, UNWRITTEN_PARK_PAYLOAD_LIMIT };
    assert(!unwritten_park_write(&too_big, 1));

    /* Saves where Hilbert already joined at Dragon's Den keep going from the lit shrine. */
    unwritten_save_reset_all();
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT3_HILBERT_FOUND);
    assert(unwritten_save_get_act3_chapter() == UNWRITTEN_ACT3_CH_SHRINE_LIT && !unwritten_escape_active());
    unwritten_save_reset_all();
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT3_JOHTO);
    assert(unwritten_save_get_act3_chapter() == UNWRITTEN_ACT3_CH_START);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as td:
            main_c, bin_path = Path(td) / "test_unwritten_reunion.c", Path(td) / "test_unwritten_reunion"
            main_c.write_text(harness, encoding="utf-8")
            subprocess.run([
                "cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined", "-DBB2_HOST_TEST",
                f"-I{ROOT / 'compat/unwritten/src'}", f"-I{ROOT / 'compat/boundless-b2/src'}", str(main_c),
                str(ROOT / "compat/unwritten/src/unwritten_reunion.c"),
                str(ROOT / "compat/unwritten/src/unwritten_save_timeskip.c"),
                str(ROOT / "compat/boundless-b2/src/bb2_sha256.c"), "-o", str(bin_path),
            ], check=True)
            subprocess.run([str(bin_path)], check=True)

    def test_unwritten_full_story_runtime_dual_orders_c_host(self):
        harness = r"""
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "unwritten_fracture.h"

static uint8_t binding[32] = { 0x55, 0x66, 0x77, 0x88 };
static uint8_t sMockFlash[UNWRITTEN_SAVE_TOTAL_BYTES];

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
    MOCK_TRAY_BYTES      = MOCK_SLOTS_PER_BOX * UNWRITTEN_BOX_MON_RAW_BYTES,
    MOCK_SAVE_SIZE       = MOCK_BOXES_BASE_OFF + (MOCK_BOX_COUNT * MOCK_TRAY_BYTES),
    MOCK_EXTRA_SIZE      = 512u
};

static uint8_t sMockRosaSave[MOCK_SAVE_SIZE];
static uint8_t sMockRosaExtra[MOCK_EXTRA_SIZE];
static uint32_t sMockTrayOffsets[MOCK_BOX_COUNT];

typedef struct {
    uint8_t slots[64][UNWRITTEN_BOX_MON_RAW_BYTES];
    uint16_t count;
    uint16_t capacity;
} MockLivePc;

static bool mock_is_occupied(const uint8_t mon[UNWRITTEN_BOX_MON_RAW_BYTES], void *ctx) {
    (void)ctx;
    return mon[0] != 0u || mon[1] != 0u;
}

static bool mock_insert_mon(const uint8_t mon[UNWRITTEN_BOX_MON_RAW_BYTES], void *ctx) {
    MockLivePc *pc = (MockLivePc *)ctx;
    if (pc->count >= pc->capacity) {
        return false;
    }
    memcpy(pc->slots[pc->count++], mon, UNWRITTEN_BOX_MON_RAW_BYTES);
    return true;
}

static void make_mon(uint8_t out[UNWRITTEN_BOX_MON_RAW_BYTES], uint8_t tag, uint8_t seq) {
    memset(out, tag, UNWRITTEN_BOX_MON_RAW_BYTES);
    out[0] = tag;
    out[1] = seq;
    out[135] = (uint8_t)(tag ^ seq);
}

static void init_mock_layout(UnwrittenVault2Layout *layout) {
    for (uint32_t t = 0u; t < MOCK_BOX_COUNT; ++t) {
        sMockTrayOffsets[t] = MOCK_BOXES_BASE_OFF + (t * MOCK_TRAY_BYTES);
    }
    memset(layout, 0, sizeof(*layout));
    layout->save_size = MOCK_SAVE_SIZE;
    layout->extra_size = MOCK_EXTRA_SIZE;
    layout->party_count_offset = MOCK_PARTY_COUNT_OFF;
    layout->party_mons_offset = MOCK_PARTY_MONS_OFF;
    layout->party_mon_stride = UNWRITTEN_PARTY_MON_RAW_BYTES;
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
        uint8_t mon[UNWRITTEN_BOX_MON_RAW_BYTES];
        make_mon(mon, 0x10u, (uint8_t)(i + 1u));
        memcpy(sMockRosaSave + MOCK_PARTY_MONS_OFF + (i * UNWRITTEN_PARTY_MON_RAW_BYTES), mon, sizeof(mon));
    }
    /* 1 Act II Day Care mon (tag 0x20) */
    uint32_t dc_used = 1u;
    memcpy(sMockRosaSave + MOCK_DAYCARE_OFF + MOCK_DC_SLOT_STRIDE, &dc_used, sizeof(dc_used));
    {
        uint8_t mon[UNWRITTEN_BOX_MON_RAW_BYTES];
        make_mon(mon, 0x20u, 1u);
        memcpy(sMockRosaSave + MOCK_DAYCARE_OFF + MOCK_DC_SLOT_STRIDE + 4u, mon, sizeof(mon));
    }
    /* 4 Act II PC Box mons (tag 0x30) including extended Box 35 */
    const uint32_t trays[4] = { 0u, 7u, 23u, 35u };
    const uint32_t slots[4] = { 0u, 14u, 29u, 5u };
    for (uint8_t i = 0u; i < 4u; ++i) {
        uint8_t mon[UNWRITTEN_BOX_MON_RAW_BYTES];
        make_mon(mon, 0x30u, (uint8_t)(i + 1u));
        uint32_t off = sMockTrayOffsets[trays[i]] + (slots[i] * UNWRITTEN_BOX_MON_RAW_BYTES);
        memcpy(sMockRosaSave + off, mon, sizeof(mon));
    }
}

static void archive_hilbert_vault1_5_mons(const uint16_t *hname, uint8_t starter) {
    assert(unwritten_vault_write_begin(mock_flash_write));
    for (uint8_t i = 0u; i < 5u; ++i) {
        uint8_t hmon[UNWRITTEN_BOX_MON_RAW_BYTES];
        make_mon(hmon, 0x70u, (uint8_t)(i + 1u));
        assert(unwritten_vault_write_mon(mock_flash_write, hmon));
    }
    assert(unwritten_vault_write_commit(mock_flash_write));
    assert(unwritten_save_get_state()->vault_mon_count == 5u);

    uint8_t hof_raw[UNWRITTEN_PARTY_MON_RAW_BYTES];
    memset(hof_raw, 0x70, sizeof(hof_raw));
    unwritten_timeskip_archive_bw1_team(hof_raw, 1u, 0u, starter, hname);
    uint8_t bw1_events[1246];
    memset(bw1_events, 0x11, sizeof(bw1_events));
    unwritten_store_events(bw1_events);
    uint8_t partner[32];
    memset(partner, 0x22, sizeof(partner));
    unwritten_set_partner(partner, 0);
}

static void claim_vault1_into_pc(MockLivePc *pc) {
    assert(unwritten_vault1_is_claimable());
    assert(unwritten_legacy_box_has_unclaimed_team());
    uint16_t count = unwritten_vault_read_begin(mock_flash_read);
    assert(count == 5u);
    for (uint16_t i = 0u; i < count; ++i) {
        uint8_t got[UNWRITTEN_BOX_MON_RAW_BYTES];
        assert(unwritten_vault_read_mon(mock_flash_read, i, got));
        assert(mock_insert_mon(got, pc));
    }
    unwritten_save_set_vault_claimed_count(count);
    unwritten_legacy_box_mark_claimed();
    assert(!unwritten_legacy_box_has_unclaimed_team());
}

static void init_dex(uint8_t dex[UNWRITTEN_STOCK_DEX_BYTES], uint8_t caught_mask, uint8_t seen_mask) {
    memset(dex, 0, UNWRITTEN_STOCK_DEX_BYTES);
    uint32_t magic = 0xbeefcafeu;
    uint32_t flags = (1u << 2);
    memcpy(dex, &magic, 4u);
    memcpy(dex + 4u, &flags, 4u);
    dex[0x008u] = caught_mask;
    dex[0x05Cu] = seen_mask;
    dex[0x1ACu] = seen_mask;
}

static uint16_t read_vwork(uint16_t id) {
    uint16_t *p = unwritten_event_work_get_work_ptr(id);
    assert(p != NULL);
    assert(unwritten_story_work_id_from_ptr(p) == id);
    return *p;
}

static uint16_t write_vwork(uint16_t id, uint16_t val, uint8_t *live_dex, uint16_t *out_warp) {
    uint16_t *p = unwritten_event_work_get_work_ptr(id);
    assert(p != NULL);
    uint16_t mapped = unwritten_story_work_id_from_ptr(p);
    assert(mapped == id);
    uint16_t res = unwritten_story_write_virtual_work_core(mapped, val, live_dex, UNWRITTEN_STOCK_DEX_BYTES, out_warp);
    *p = res;
    return res;
}

static void run_act3_to_true_ending(
    const UnwrittenVault2Layout *layout,
    uint8_t live_dex[UNWRITTEN_STOCK_DEX_BYTES],
    uint8_t johto_dex_bit,
    uint8_t expected_initial_ideology)
{
    uint16_t warp = 0u;
    assert(!unwritten_is_bw1_era());
    assert(!unwritten_reunited());
    assert(read_vwork(UNWRITTEN_WORK_CAMPAIGN_STAGE) == UNWRITTEN_STAGE_ACT3_JOHTO);
    assert(read_vwork(UNWRITTEN_WORK_IDEOLOGY_CHOICE) == expected_initial_ideology);
    assert(!unwritten_can_cross_era_to_zone(UNWRITTEN_BW1_ACCUMULA_ZONE));
    assert(!unwritten_can_cross_era_to_zone(UNWRITTEN_BW1_NUVEMA_EXT_ZONE));

    /* Premature Return #1, Return #2, and True Ending actions must fail closed. */
    assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_RETURN1_GIANT_CHASM, live_dex, &warp) == 0u);
    assert(warp == 0u && read_vwork(UNWRITTEN_WORK_STORY_ACTION) == 0u);
    assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_RETURN2_ACCUMULA, live_dex, &warp) == 0u);
    assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_TRUE_ENDING, live_dex, &warp) == 0u);
    assert(!unwritten_reunited());

    /* Act III footing + fresh Johto team (4 mons, tag 0x90) + Johto Pokédex entries */
    assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_ACT3_FOOTING, live_dex, &warp) == 1u);
    assert(read_vwork(UNWRITTEN_WORK_STORY_ACTION) == 1u);

    MockLivePc live_pc;
    memset(&live_pc, 0, sizeof(live_pc));
    live_pc.capacity = 64u;
    for (uint8_t i = 0u; i < 4u; ++i) {
        uint8_t jmon[UNWRITTEN_BOX_MON_RAW_BYTES];
        make_mon(jmon, 0x90u, (uint8_t)(i + 1u));
        assert(mock_insert_mon(jmon, &live_pc));
    }
    live_dex[0x008u] |= johto_dex_bit;
    live_dex[0x05Cu] |= johto_dex_bit;
    live_dex[0x1ACu] |= johto_dex_bit;

    /* Dragon's Den only sends N and Hilbert ahead to Ilex: he joins after the Power Plant escape. */
    assert(read_vwork(UNWRITTEN_WORK_ACT3_CHAPTER) == UNWRITTEN_ACT3_CH_START);
    assert(write_vwork(UNWRITTEN_WORK_ACT3_CHAPTER, UNWRITTEN_ACT3_CH_SIEGE, live_dex, &warp) == UNWRITTEN_ACT3_CH_SIEGE);
    assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_ESCAPE_BEGIN, live_dex, &warp) == 0u);
    assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_ESCAPE_JOIN, live_dex, &warp) == 0u);
    assert(!unwritten_vault1_is_claimable());
    assert(!unwritten_can_switch_trainer());
    assert(read_vwork(UNWRITTEN_WORK_PLAYING_HILBERT) == 0u);
    assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_GAG_ENDING, live_dex, &warp) == 1u);
    assert(write_vwork(UNWRITTEN_WORK_ACT3_CHAPTER, UNWRITTEN_ACT3_CH_KIDNAPPED, live_dex, &warp) == UNWRITTEN_ACT3_CH_KIDNAPPED);
    assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_GAG_ENDING, live_dex, &warp) == 1u);
    assert(warp == 0u);
    assert(write_vwork(UNWRITTEN_WORK_ACT3_CHAPTER, UNWRITTEN_ACT3_CH_KANTO, live_dex, &warp) == UNWRITTEN_ACT3_CH_KANTO);
    assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_ESCAPE_BEGIN, live_dex, &warp) == 1u);
    assert(warp == UNWRITTEN_POWER_PLANT_CELLS_ZONE_ID);
    {
        /* Playing Hilbert again, but alone: no SELECT and no shared vault yet. */
        uint8_t live_info[32], hilbert_info[32], rosa_info[32];
        memset(rosa_info, 0x11, sizeof(rosa_info));
        memset(hilbert_info, 0x22, sizeof(hilbert_info));
        memcpy(live_info, rosa_info, sizeof(live_info));
        unwritten_set_partner(hilbert_info, 0);
        unwritten_save_reunion()->escape_phase = UNWRITTEN_ESCAPE_ACTIVE;
        (void)unwritten_swap_partner(live_info, 0);
        assert(unwritten_playing_hilbert() && !memcmp(live_info, hilbert_info, sizeof(live_info)));
        assert(!unwritten_can_switch_trainer() && !unwritten_partner_unlocked() && !unwritten_vault1_is_claimable());
        assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_ESCAPE_JOIN, live_dex, &warp) == 1u);
        assert(warp == UNWRITTEN_POWER_PLANT_HALL_ZONE_ID);
        (void)unwritten_swap_partner(live_info, 0);
        unwritten_save_reunion()->escape_phase = UNWRITTEN_ESCAPE_JOINED;
        unwritten_save_set_act3_chapter(UNWRITTEN_ACT3_CH_JOINED);
        unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT3_HILBERT_FOUND);
    }
    assert(read_vwork(UNWRITTEN_WORK_CAMPAIGN_STAGE) == UNWRITTEN_STAGE_ACT3_HILBERT_FOUND);
    assert(unwritten_vault1_is_claimable());
    assert(unwritten_can_switch_trainer());
    assert(!unwritten_playing_hilbert());
    assert(read_vwork(UNWRITTEN_WORK_PLAYING_HILBERT) == 0u);
    /* Verify Select-menu trainer switching toggles unwritten_playing_hilbert() & UNWRITTEN_WORK_PLAYING_HILBERT cleanly at stage 4,
     * and that climax zones block manual SELECT while keeping partner system unlocked for Return #1/#2 warps. */
    {
        uint8_t rosa_info[32], hilbert_info[32];
        memset(rosa_info, 0x11, sizeof(rosa_info));
        memset(hilbert_info, 0x22, sizeof(hilbert_info));
        assert(unwritten_partner_unlocked());
        assert(!unwritten_can_switch_trainer_in_zone(1120u));
        assert(!unwritten_can_switch_trainer_in_zone(604u));
        unwritten_set_partner(hilbert_info, 5);
        uint8_t active[32];
        memcpy(active, rosa_info, sizeof(active));
        assert(unwritten_swap_partner(active, 2) == 5);
        assert(!memcmp(active, hilbert_info, sizeof(active)));
        assert(!memcmp(unwritten_save_get_state()->partner, rosa_info, sizeof(active)));
        assert(unwritten_playing_hilbert());
        assert(read_vwork(UNWRITTEN_WORK_PLAYING_HILBERT) == 1u);
        assert(unwritten_swap_partner(active, 7) == 2);
        assert(!memcmp(active, rosa_info, sizeof(active)));
        assert(!memcmp(unwritten_save_get_state()->partner, hilbert_info, sizeof(active)));
        assert(!unwritten_playing_hilbert());
        assert(read_vwork(UNWRITTEN_WORK_PLAYING_HILBERT) == 0u);
    }
    assert(!unwritten_reunited());
    assert(!unwritten_can_cross_era_to_zone(UNWRITTEN_BW1_ACCUMULA_ZONE));

    /* Celebi can't send anyone back until Ho-Oh has lit the shrine again. */
    assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_RETURN1_GIANT_CHASM, live_dex, &warp) == 0u);
    assert(write_vwork(UNWRITTEN_WORK_ACT3_CHAPTER, UNWRITTEN_ACT3_CH_SHRINE_LIT, live_dex, &warp) == UNWRITTEN_ACT3_CH_SHRINE_LIT);

    /* Ilex Shrine Return #1: constrained warp into Giant Chasm (z=604) */
    assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_RETURN1_GIANT_CHASM, live_dex, &warp) == 1u);
    assert(warp == UNWRITTEN_GIANT_CHASM_CAVE_ZONE_ID);
    assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_RETURN2_ACCUMULA, live_dex, &warp) == 0u);
    assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_TRUE_ENDING, live_dex, &warp) == 0u);

    /* Giant Chasm Return #1 Ghetsis (tr=345, z=604): Act II fracture does NOT fire; Return #1 DOES fire on win! */
    assert(!unwritten_fracture_should_trigger_for_state(345u, 604u, true));
    assert(!unwritten_fracture_should_trigger_return1_for_state(345u, 604u, false));
    assert(unwritten_fracture_should_trigger_return1_for_state(345u, 604u, true));

    uint16_t restored = 0u;
    assert(unwritten_fracture_restore_vault2_core(
        layout, live_dex, UNWRITTEN_STOCK_DEX_BYTES, mock_is_occupied, mock_insert_mon, &live_pc, &restored));
    assert(restored == 8u);
    assert(live_pc.count == 12u); /* 4 Johto + 8 Act II Rosa mons */
    assert(!unwritten_save_is_act2_fracture_vault_active());
    assert(read_vwork(UNWRITTEN_WORK_CAMPAIGN_STAGE) == UNWRITTEN_STAGE_RETURN1_CLEARED);
    assert(!unwritten_reunited()); /* Still locked during RETURN1_CLEARED! */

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
    assert(unwritten_can_cross_era_to_zone(UNWRITTEN_BW1_ACCUMULA_ZONE));
    assert(!unwritten_can_cross_era_to_zone(UNWRITTEN_BW1_NUVEMA_EXT_ZONE));
    assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_RETURN2_ACCUMULA, live_dex, &warp) == 1u);
    assert(warp == UNWRITTEN_BW1_ACCUMULA_ZONE);
    assert(read_vwork(UNWRITTEN_WORK_CAMPAIGN_STAGE) == UNWRITTEN_STAGE_RETURN1_CLEARED);

    uint8_t bw2_events[1246];
    memset(bw2_events, 0x33, sizeof(bw2_events));
    unwritten_cross_time(bw2_events, 62u);
    assert(unwritten_is_bw1_era());
    assert(read_vwork(UNWRITTEN_WORK_CAMPAIGN_STAGE) == UNWRITTEN_STAGE_RETURN1_CLEARED);
    assert(!unwritten_can_switch_trainer()); /* Locked to Hilbert during constrained Return #2 */
    assert(unwritten_playing_hilbert());
    assert(read_vwork(UNWRITTEN_WORK_PLAYING_HILBERT) == 1u);
    assert(unwritten_can_cross_era_to_zone(427u)); /* Clean return to BW2 allowed */
    assert(!unwritten_reunited());

    /* A full PC can leave trades in either vault until after the ending. */
    unwritten_save_set_act2_fracture_vault_active(true);
    unwritten_save_set_vault_claimed_count(2u);
    /* Verify each ending survives a reload, then reset the stage and era for the next answer. */
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));
    for (uint8_t answer = UNWRITTEN_IDEOLOGY_TRUTH; answer <= UNWRITTEN_IDEOLOGY_IDEALS; ++answer) {
        bool same = answer == expected_initial_ideology;
        assert(write_vwork(UNWRITTEN_WORK_IDEOLOGY_CHOICE, answer, live_dex, NULL) == answer);
        assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_TRUE_ENDING, live_dex, &warp) == 1u);
        if (!same) unwritten_cross_time(bw2_events, 0u);
        assert(unwritten_save_write_to_flash(mock_flash_write, binding));
        unwritten_save_reset_all();
        assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
        assert(unwritten_ending() == (same ? UNWRITTEN_ENDING_HILBERT : UNWRITTEN_ENDING_ROSA));
        assert(unwritten_save_is_act2_fracture_vault_active());
        assert(unwritten_save_get_vault_claimed_count() == 2u);
        assert(unwritten_playing_hilbert() == same);
        assert(unwritten_is_bw1_era() == same);
        assert(!unwritten_reunited() && !unwritten_can_switch_trainer());
        assert(!unwritten_can_cross_era_to_zone(same ? 427u : UNWRITTEN_BW1_NUVEMA_EXT_ZONE));
        assert(read_vwork(UNWRITTEN_WORK_BW1_IDEOLOGY) == expected_initial_ideology);
        assert(read_vwork(UNWRITTEN_WORK_IDEOLOGY_CHOICE) == answer);
        assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_TRUE_ENDING, live_dex, &warp) == 0u);
        unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_RETURN1_CLEARED);
        unwritten_set_active_era(UNWRITTEN_ERA_BW1);
    }
    assert(write_vwork(UNWRITTEN_WORK_IDEOLOGY_CHOICE, UNWRITTEN_IDEOLOGY_NEGATED, live_dex, NULL) == UNWRITTEN_IDEOLOGY_NEGATED);
    assert(write_vwork(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_STORY_ACT_TRUE_ENDING, live_dex, &warp) == 1u);
    assert(read_vwork(UNWRITTEN_WORK_IDEOLOGY_CHOICE) == UNWRITTEN_IDEOLOGY_NEGATED);
    /* Act I's original Truth/Ideals pick in bw1_works[0x1F0] MUST survive True Ending negation! */
    assert(*unwritten_event_work_get_work_ptr(UNWRITTEN_WORK_BW1_IDEOLOGY) == expected_initial_ideology);
    assert(unwritten_save_get_state()->bw1_works[UNWRITTEN_BW1_WORK_IDEOLOGY - 0x4000u] == expected_initial_ideology);
    assert(unwritten_save_get_ideology_choice() == UNWRITTEN_IDEOLOGY_NEGATED);
    assert(read_vwork(UNWRITTEN_WORK_CAMPAIGN_STAGE) == UNWRITTEN_STAGE_TRUE_ENDING);
    assert(unwritten_reunited());
    assert((unwritten_save_get_dex_snapshot_flags() & UNWRITTEN_DEX_FLAG_HILBERT_ACTIVE) == 0u);
    assert(live_dex[0x008u] == (uint8_t)(0x03u | 0x0Cu | johto_dex_bit)); /* Dex1 | Dex2 | Johto */
    assert(live_dex[0x05Cu] == (uint8_t)(0x07u | 0x1Cu | johto_dex_bit));

    assert(unwritten_ending() == UNWRITTEN_ENDING_BOTH);
    assert(unwritten_is_bw1_era()); /* Nuvema homecoming */
    assert(unwritten_can_cross_era_to_zone(427u));
    unwritten_cross_time(bw2_events, 0u);
    assert(!unwritten_is_bw1_era());
    assert(unwritten_can_cross_era_to_zone(UNWRITTEN_BW1_NUVEMA_EXT_ZONE));
    assert(!unwritten_save_take_reunion());
    assert(!unwritten_legacy_box_has_unclaimed_team());
    assert(!unwritten_save_is_act2_fracture_vault_active());

    /* Flash persistence check after True Ending */
    assert(unwritten_save_write_to_flash(mock_flash_write, binding));
    unwritten_save_reset_all();
    assert(unwritten_save_load_from_flash(mock_flash_read, binding, 0));
    assert(read_vwork(UNWRITTEN_WORK_CAMPAIGN_STAGE) == UNWRITTEN_STAGE_TRUE_ENDING);
    assert(read_vwork(UNWRITTEN_WORK_IDEOLOGY_CHOICE) == UNWRITTEN_IDEOLOGY_NEGATED);
    assert(*unwritten_event_work_get_work_ptr(UNWRITTEN_WORK_BW1_IDEOLOGY) == expected_initial_ideology);
    if (expected_initial_ideology == UNWRITTEN_IDEOLOGY_IDEALS &&
        ((unwritten_save_get_state()->header_flags & UNWRITTEN_HDR_ACT2_DRAGON_MASK) >> UNWRITTEN_HDR_ACT2_DRAGON_SHIFT) == UNWRITTEN_ACT2_DRAGON_UNSET) {
        assert(unwritten_save_get_act2_dragon_version() == UNWRITTEN_ACT2_DRAGON_WHITE2);
    }

    /* Act III Option A Mainland-First progressive HM lockdown & Johto Badge restoration policy */
    /* Act I & Act II & True Ending: all 6 HMs unrestricted */
    for (uint16_t hm = 420u; hm <= 425u; ++hm) {
        assert(unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT1, true, hm, 0u));
        assert(unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT2, false, hm, 0u));
        assert(unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_TRUE_ENDING, false, hm, 0u));
        /* Act III start with 0 Johto Badges: ALL 6 HMs blocked */
        assert(!unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT3_JOHTO, false, hm, 0u));
    }
    /* Gym #1 Morty (Fog, bit 3) -> HM03 Surf (422) only */
    assert(unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT3_JOHTO, false, 422u, (1u << 3)));
    assert(!unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT3_JOHTO, false, 421u, (1u << 3)));
    /* Gym #2 Chuck (Storm, bit 4) -> HM02 Fly (421) only */
    assert(unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT3_JOHTO, false, 421u, (1u << 4)));
    assert(!unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT3_JOHTO, false, 422u, (1u << 4)));
    /* Gym #3 Jasmine (Mineral, bit 5) -> no HM */
    for (uint16_t hm = 420u; hm <= 425u; ++hm) {
        assert(!unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT3_JOHTO, false, hm, (1u << 5)));
    }
    /* Gym #4 Falkner (Zephyr, bit 0) -> HM04 Strength (423) only */
    assert(unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT3_JOHTO, false, 423u, (1u << 0)));
    assert(!unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT3_JOHTO, false, 420u, (1u << 0)));
    /* Gym #5 Bugsy (Hive, bit 1) -> HM01 Cut (420) only */
    assert(unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT3_JOHTO, false, 420u, (1u << 1)));
    assert(!unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT3_JOHTO, false, 423u, (1u << 1)));
    /* Gym #6 Whitney (Plain, bit 2) & Gym #7 Pryce (Glacier, bit 6) -> no HM */
    for (uint16_t hm = 420u; hm <= 425u; ++hm) {
        assert(!unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT3_JOHTO, false, hm, (1u << 2)));
        assert(!unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT3_JOHTO, false, hm, (1u << 6)));
    }
    /* Gym #8 Clair (Rising, bit 7) -> HM05 Waterfall (424) + HM06 Dive (425) */
    assert(unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT3_JOHTO, false, 424u, (1u << 7)));
    assert(unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT3_JOHTO, false, 425u, (1u << 7)));
    assert(!unwritten_act3_hm_allowed_core(UNWRITTEN_STAGE_ACT3_JOHTO, false, 422u, (1u << 7)));

    /* Act III Johto Gym Mega Stone rewards: exact verified ROM item IDs with zero duplicates */
    {
        extern uint16_t unwritten_act3_johto_badge_mega_stone(uint8_t badge_bit);
        assert(unwritten_act3_johto_badge_mega_stone(3u) == 671u); /* Morty   -> Sablenite */
        assert(unwritten_act3_johto_badge_mega_stone(4u) == 663u); /* Chuck   -> Heracronite */
        assert(unwritten_act3_johto_badge_mega_stone(5u) == 678u); /* Jasmine -> Steelixite */
        assert(unwritten_act3_johto_badge_mega_stone(0u) == 679u); /* Falkner -> Pidgeotite */
        assert(unwritten_act3_johto_badge_mega_stone(1u) == 725u); /* Bugsy   -> Golisopite */
        assert(unwritten_act3_johto_badge_mega_stone(2u) == 683u); /* Whitney -> Lopunnite */
        assert(unwritten_act3_johto_badge_mega_stone(6u) == 657u); /* Pryce   -> Abomasite */
        assert(unwritten_act3_johto_badge_mega_stone(7u) == 659u); /* Clair   -> Gyaradosite */
        assert(unwritten_act3_johto_badge_mega_stone(8u) == 0u);
        uint16_t stones[8];
        for (uint8_t b = 0u; b < 8u; ++b) {
            stones[b] = unwritten_act3_johto_badge_mega_stone(b);
            assert(stones[b] != 0u);
            for (uint8_t prev = 0u; prev < b; ++prev) {
                assert(stones[b] != stones[prev]);
            }
        }
    }
    assert(read_vwork(UNWRITTEN_WORK_IDEOLOGY_CHOICE) == UNWRITTEN_IDEOLOGY_NEGATED);
    assert(unwritten_reunited());
}

int main(void) {
    UnwrittenVault2Layout layout;
    init_mock_layout(&layout);

    uint8_t dex1[UNWRITTEN_STOCK_DEX_BYTES];
    uint8_t dex2[UNWRITTEN_STOCK_DEX_BYTES];
    uint8_t live_dex[UNWRITTEN_STOCK_DEX_BYTES];
    init_dex(dex1, 0x03u, 0x07u);
    init_dex(dex2, 0x0Cu, 0x1Cu);
    uint16_t hname[UNWRITTEN_PLAYER_NAME_MAX] = { 'H', 'i', 'l', 'b', 'e', 'r', 't', 0 };

    /* ========================================================================
     * ORDER 1: Hilbert -> Rosa -> Fracture -> Johto -> Hilbert Reunited
     *          -> Return #1 Vault #2 Restore -> Return #2 Negation -> True Ending
     * ======================================================================== */
    unwritten_save_set_flash_io(mock_flash_read, mock_flash_write);
    memset(sMockFlash, 0xFF, sizeof(sMockFlash));
    unwritten_save_reset_all();
    unwritten_set_active_era(UNWRITTEN_ERA_BW1);
    assert(write_vwork(UNWRITTEN_WORK_CAMPAIGN_STAGE, UNWRITTEN_STAGE_ACT1, live_dex, NULL) == UNWRITTEN_STAGE_ACT1);
    assert(write_vwork(UNWRITTEN_WORK_IDEOLOGY_CHOICE, UNWRITTEN_IDEOLOGY_TRUTH, live_dex, NULL) == UNWRITTEN_IDEOLOGY_TRUTH);
    assert(!unwritten_reunited());

    assert(unwritten_dex_snapshot_save(UNWRITTEN_DEX_SLOT_ACT1, dex1, sizeof(dex1)));
    unwritten_save_mark_bw1_completed(0u, 0u, hname);
    archive_hilbert_vault1_5_mons(hname, 0u);
    unwritten_save_clear_bw2_intro_pending();
    assert(write_vwork(UNWRITTEN_WORK_CAMPAIGN_STAGE, UNWRITTEN_STAGE_ACT2, live_dex, NULL) == UNWRITTEN_STAGE_ACT2);
    assert(!unwritten_reunited());

    populate_mock_rosa_act2_save();
    memcpy(live_dex, dex2, sizeof(live_dex));
    bool clear_roster = false, aspertia_spawn = false;
    assert(unwritten_fracture_should_trigger_for_state(345u, 604u, true));
    assert(unwritten_fracture_apply_transition_core(
        sMockRosaSave, sizeof(sMockRosaSave), sMockRosaExtra, sizeof(sMockRosaExtra),
        live_dex, sizeof(live_dex), &clear_roster, &aspertia_spawn));
    assert(clear_roster && aspertia_spawn);
    assert(live_dex[0x008u] == (0x03u | 0x0Cu));
    unwritten_save_clear_bw2_intro_pending();

    run_act3_to_true_ending(&layout, live_dex, 0x20u, UNWRITTEN_IDEOLOGY_TRUTH);

    /* ========================================================================
     * ORDER 2: Rosa -> Fracture -> Hilbert -> Johto -> Hilbert Reunited
     *          -> Return #1 Vault #2 Restore -> Return #2 Negation -> True Ending
     * ======================================================================== */
    memset(sMockFlash, 0xFF, sizeof(sMockFlash));
    unwritten_save_reset_all();
    unwritten_set_active_era(UNWRITTEN_ERA_BW2);
    assert(write_vwork(UNWRITTEN_WORK_CAMPAIGN_STAGE, UNWRITTEN_STAGE_ACT2, live_dex, NULL) == UNWRITTEN_STAGE_ACT2);
    assert(!unwritten_reunited());

    populate_mock_rosa_act2_save();
    memcpy(live_dex, dex2, sizeof(live_dex));
    assert(unwritten_fracture_apply_transition_core(
        sMockRosaSave, sizeof(sMockRosaSave), sMockRosaExtra, sizeof(sMockRosaExtra),
        live_dex, sizeof(live_dex), &clear_roster, &aspertia_spawn));
    assert(!clear_roster && !aspertia_spawn);
    assert(read_vwork(UNWRITTEN_WORK_CAMPAIGN_STAGE) == UNWRITTEN_STAGE_ACT2_FRACTURED);
    assert(!unwritten_reunited());
    unwritten_save_clear_bw2_intro_pending();

    /* Hilbert Act I flashback via UNWRITTEN_SCENE_MEMORIES */
    unwritten_set_active_era(UNWRITTEN_ERA_BW1);
    assert(write_vwork(UNWRITTEN_WORK_IDEOLOGY_CHOICE, UNWRITTEN_IDEOLOGY_IDEALS, live_dex, NULL) == UNWRITTEN_IDEOLOGY_IDEALS);
    assert(!unwritten_reunited());
    unwritten_save_mark_bw1_completed(0u, 2u, hname);
    archive_hilbert_vault1_5_mons(hname, 2u);
    assert(!unwritten_is_bw1_era());
    assert(!unwritten_reunited());

    /* Return from Act I -> non-destructive Rosa world restore + Dex1 swap -> Act III */
    uint8_t restored_save[MOCK_SAVE_SIZE];
    uint8_t restored_extra[MOCK_EXTRA_SIZE];
    memset(restored_save, 0, sizeof(restored_save));
    memset(restored_extra, 0, sizeof(restored_extra));
    memcpy(live_dex, dex1, sizeof(live_dex));
    assert(unwritten_fracture_apply_return_from_act1_core(
        restored_save, sizeof(restored_save), restored_extra, sizeof(restored_extra),
        live_dex, sizeof(live_dex), &clear_roster, &aspertia_spawn));
    assert(clear_roster && aspertia_spawn);
    assert(live_dex[0x008u] == (0x03u | 0x0Cu));
    unwritten_save_clear_bw2_intro_pending();

    run_act3_to_true_ending(&layout, live_dex, 0x40u, UNWRITTEN_IDEOLOGY_IDEALS);

    return 0;
}
"""
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            main_c = tdir / "test_unwritten_story_runtime.c"
            bin_path = tdir / "test_unwritten_story_runtime"
            main_c.write_text(harness, encoding="utf-8")
            cmd = [
                "cc",
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-DBB2_HOST_TEST",
                f"-I{ROOT / 'compat/unwritten/src'}",
                f"-I{ROOT / 'compat/boundless-b2/src'}",
                str(main_c),
                str(ROOT / "compat/unwritten/src/unwritten_save_timeskip.c"),
                str(ROOT / "compat/unwritten/src/unwritten_fracture.c"),
                str(ROOT / "compat/boundless-b2/src/bb2_sha256.c"),
                "-o",
                str(bin_path),
            ]
            subprocess.run(cmd, check=True)
            subprocess.run([str(bin_path)], check=True)

    def test_every_act_uses_the_vol2_difficulty_engine(self):
        """Law 3: Easy never trains, an ordinary boss is never perfect on Normal, and Bianca stays modest."""
        from tools.unwritten.trainer_profiles import Member, act_one_tier, build_tr3d_trainer_block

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
        policy = json.loads((ROOT / "data/unwritten/bw1_trainers.json").read_text())["global_bw1_trainer_policy"]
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
        from tools.unwritten.validate_unwritten_trilogy import check_milestones

        def load(name):
            return json.loads((ROOT / "data/unwritten" / f"{name}.json").read_text())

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

    def test_unwritten_acquisition_requires_a_source_and_respects_reservations(self):
        from tools.unwritten import placements, wild_laws
        from tools.unwritten.build_dex_manifest import load

        self.assertNotIn(133, placements.reachable({134}))
        self.assertIn(134, placements.reachable({133}))
        plan = placements.load()
        statics = load('unwritten/statics.json')
        manifest = load('unwritten/trilogy_dex_manifest.json')
        overlays = {r['bw2_encounter_id']: r for r in load('unwritten/bw2_trilogy_overlay.json')['routes']}
        overlays.update({r['enc_id']: r for r in load('unwritten/johto_trilogy_overlay.json')['routes']})
        routes = load('unwritten/bw1_encounters.json')['routes']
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

    def test_unwritten_redux_balance_specs(self):
        from tools.unwritten import validate_unwritten_trilogy

        errors = validate_unwritten_trilogy.validate_all()
        self.assertEqual(errors, [], f"Unwritten Trilogy Doctrine errors: {errors}")

        enc = json.loads((ROOT / "data/unwritten/bw1_encounters.json").read_text(encoding="utf-8"))
        tr = json.loads((ROOT / "data/unwritten/bw1_trainers.json").read_text(encoding="utf-8"))
        jh = json.loads((ROOT / "data/unwritten/johto_trilogy_overlay.json").read_text(encoding="utf-8"))
        self.assertEqual(enc["schema"], 3)
        self.assertEqual(len(enc["routes"]), 112)
        self.assertEqual(tr["schema"], 3)
        self.assertEqual(len(tr["bw1_level_caps"]), 9)
        self.assertEqual(tr["bw1_level_caps"], sorted(tr["bw1_level_caps"]))
        self.assertGreaterEqual(len(tr["boss_overrides"]), 56)
        self.assertEqual(len(jh["routes"]), 63)
        self.assertEqual(len(jh["boss_escalations"]), 20)

    def test_normalize_bw1_trainer_nmar(self):
        from tools.unwritten.build_unwritten_pak import normalize_bw1_trainer_nmar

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
        normalized = normalize_bw1_trainer_nmar(bianca)
        seq_base = 24 + struct.unpack_from("<I", normalized, 28)[0]
        offsets = [struct.unpack_from("<I", normalized, seq_base + i * 16 + 12)[0] for i in range(3)]
        self.assertEqual(len(set(offsets)), 3)
        self.assertEqual(
            read_seqs(normalized),
            [(1, 1, 164), (2, 2, 4), (2, 2, 4)],
        )

        with self.assertRaises(ValueError):
            normalize_bw1_trainer_nmar(b"NOT_NMAR" + bytes(40))


if __name__ == "__main__":
    unittest.main()
