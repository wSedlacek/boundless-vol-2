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

    def test_python_c_layout_parity(self):
        hdr = (ROOT / "compat/boundless-vol3/src/vol3_bw1_offsets.h").read_text(encoding="utf-8")
        defines = {}
        for m in re.finditer(r"#define\s+(VOL3_[A-Z0-9_]+)\s+(0x[0-9A-Fa-f]+|\d+)u?", hdr):
            defines[m.group(1)] = int(m.group(2), 0)

        checked = [
            "VOL3_BW1_ZONE_BASE",
            "VOL3_BW1_ZONE_COUNT",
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
            "VOL3_BW1_ENCOUNTER_BASE",
            "VOL3_BW1_FLAG_BASE",
            "VOL3_BW1_FLAG_COUNT",
            "VOL3_BW1_HABITAT_FLAG",
            "VOL3_BW1_NUZLOCKE_FLAG",
            "VOL3_BW1_HIDDEN_ITEM_SCRIPT_START",
            "VOL3_BW1_HIDDEN_ITEM_COUNT",
            "VOL3_BW1_HABITAT_TABLE_FILE",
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
    for (unsigned start = 3000; start <= 5000; start += 2000) {
        for (unsigned i = 0; i < VOL3_BW1_TRAINER_COUNT; ++i) {
            assert(vol3_bw1_global_entry(start, start + VOL3_BW1_TRAINER_BASE + i) == i);
        }
        for (unsigned id = 1340; id <= 1343; ++id) {
            assert(vol3_uses_act_one_trainer_data(id));
            assert(!VOL3_IS_BW1_TRAINER(id));
            assert(vol3_bw1_global_entry(start, start + id) == 0);
        }
        assert(vol3_bw1_global_entry(start, start + 616) == 616);
    }
    assert(!vol3_uses_act_one_trainer_data(1339));
    assert(vol3_uses_act_one_trainer_data(1344));
    assert(vol3_uses_act_one_trainer_data(1959));
    assert(!vol3_uses_act_one_trainer_data(1960));
    assert(vol3_bw1_global_entry(7000, 7042) == 42);

    assert(argc == 2);
    (void)argv[1];
    vol3_save_set_flash_io(mock_flash_read, mock_flash_write);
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

    /* Progression-gated BW1 spread statics: Articuno (Badge 5, Cold Storage) & Diancie (BW1 Postgame, Challengers Cave) */
    assert(vol3_static_is_flag_suppressed(0x6B09u, true));  /* Articuno hidden at 0 badges */
    assert(vol3_static_is_flag_suppressed(0x6B18u, true));  /* Diancie hidden before BW1 HoF clear */
    assert(vol3_static_is_flag_suppressed(0x3109u, false)); /* Articuno stays in Cold Storage even if uncaught */
    for (uint8_t b = 0u; b < 5u; b++) {
        vol3_bw1_badge_set(b);
    }
    assert(!vol3_static_is_flag_suppressed(0x6B09u, true)); /* Articuno unlocks in Cold Storage at Badge 5! */
    assert(vol3_static_is_flag_suppressed(0x6B18u, true));  /* Diancie still hidden until BW1 HoF clear */
    vol3_static_on_flag_set(0x6B09u, true);                 /* Catch Articuno in BW1 Cold Storage */
    assert(vol3_static_is_flag_suppressed(0x6B09u, true));  /* Despawns in BW1 */
    assert(vol3_static_is_flag_suppressed(0x3109u, false)); /* Suppresses BW2 Giant Chasm Articuno duplicate! */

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
    vol3_save_record_bw1_mega_stone(698u); /* Scolipite */
    vol3_save_record_bw1_mega_stone(665u); /* Manectite */
    vol3_save_record_bw1_mega_stone(698u); /* Dedup */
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

    /* Second native flash write (Slot A, gen=2) */
    assert(vol3_save_write_to_flash(mock_flash_write, binding));

    /* Reset RAM and reload directly from native 2 MiB save.sav flash image */
    vol3_save_reset_all();
    assert(vol3_save_get_state()->bw1_completed == 0u);
    assert(vol3_save_load_from_flash(mock_flash_read, binding, 0));
    assert(vol3_save_get_state()->bw1_completed == 1u);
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
    vol3_set_partner(hilbert);
    vol3_swap_partner(rosa);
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
    vol3_swap_partner(rosa);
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
            self.assertEqual(len(inherited), 18)
            checks = "\n".join(
                f'assert(!vol3_static_is_flag_suppressed({row["bw2_flag"]}u, false));'
                for row in inherited
            )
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

    def test_boss_training_follows_damaging_moves(self):
        salamence = (95, 135, 80, 100, 110, 80)
        lucario = (70, 110, 70, 90, 115, 70)
        choose = trainer_profiles.choose_nature_and_evs
        nature, evs = choose(salamence, 508, {0, 2})
        self.assertEqual((nature, evs[1], evs[4]), (10, 0, 252))
        nature, evs = choose(lucario, 508, {1})
        self.assertEqual((nature, evs[1], evs[4]), (13, 252, 0))
        for categories in ({0}, {1, 2}):
            self.assertEqual(choose(salamence, 508, categories), choose(salamence, 508))

    def test_route_party_upgrade_uses_team_level_and_preserves_moves_and_items(self):
        policy = json.loads((ROOT / "data/vol3/bw1_trainers.json").read_text())["global_bw1_trainer_policy"]
        stats = {611: (66, 117, 70, 67, 40, 50)}
        moves = struct.pack("<4H", 349, 442, 269, 406)
        lead = struct.pack("<BBHHH", 0, 16, 40, 611, 0)
        ace = struct.pack("<BBHHH", 0, 16, 41, 611, 0)
        header, team, slots = trainer_profiles.upgrade_route_party(
            bytes([1, 0, 0, 2]), lead + moves + ace + moves, stats, policy,
        )
        self.assertEqual(header[0], 3)
        self.assertEqual(slots, [(611, 43), (611, 44)])
        self.assertEqual(struct.unpack_from("<H", team, 8)[0], 0)
        self.assertEqual(struct.unpack_from("<H", team, 26)[0], 266)
        self.assertEqual(team[10:18], moves)
        self.assertEqual(team[28:], moves)
        _, original, _ = trainer_profiles.upgrade_route_party(
            bytes([2, 0, 0, 1]), ace + struct.pack("<H", 158), stats, policy,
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
        self.assertEqual(len(jh["routes"]), 24)
        self.assertEqual(len(jh["boss_escalations"]), 24)


if __name__ == "__main__":
    unittest.main()
