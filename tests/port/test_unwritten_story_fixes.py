"""Unit tests for Unwritten story script, progression gate, and narrative SSOT fixes."""
from __future__ import annotations

import struct
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.port.test_unwritten_story_scripts import (
    _make_entity,
    _make_script,
    _make_synthetic_castelia,
    _make_synthetic_dragons_den,
    _make_synthetic_ilex,
    _make_synthetic_olivine,
    _make_text_bank,
    _run_mini_vm,
)
from tools.story.story_bible import SPEAKER_PREFIX_RE, validate_scene_payload
from tools.unwritten.base_lib import decode_gen5_text
from tools.unwritten.field_events import entry_offset
from tools.unwritten.story_act3_expansion import (
    AZALEA_ENT,
    AZALEA_SCR,
    AZALEA_TXT,
    FLAG_BADGE_FOG,
    FLAG_BADGE_HIVE,
    FLAG_BADGE_MINERAL,
    FLAG_BADGE_PLAIN,
    FLAG_BADGE_STORM,
    FLAG_BADGE_ZEPHYR,
    FLAG_ROUTE39_MILTANK_CLEAR,
    ICE_PATH_ENT,
    ICE_PATH_SCR,
    ICE_PATH_TXT,
    ILEX_GATE_S_ENT,
    ILEX_GATE_S_SCR,
    ILEX_GATE_S_TXT,
    MAHOGANY_ENT,
    MAHOGANY_SCR,
    MAHOGANY_TXT,
    NEW_BARK_ENT,
    NEW_BARK_SCR,
    NEW_BARK_TXT,
    OLIVINE_ENT,
    OLIVINE_INIT_ENTRY,
    OLIVINE_SCR,
    OLIVINE_TXT,
    PINWHEEL_OUTER_ENT,
    PINWHEEL_OUTER_SCR,
    PINWHEEL_OUTER_TXT,
    ROUTE_32_ENT,
    ROUTE_32_SCR,
    ROUTE_32_TXT,
    ROUTE_35_GATE_ENT,
    ROUTE_35_GATE_SCR,
    ROUTE_35_GATE_TXT,
    ROUTE_39_INIT_ENTRY,
    ROUTE_39_SCR,
    ROUTE_39_TXT,
    ROUTE_42_GATE_ENT,
    ROUTE_42_GATE_SCR,
    ROUTE_42_GATE_TXT,
    RUINS_EAST_GATE_ENT,
    RUINS_EAST_GATE_SCR,
    RUINS_EAST_GATE_TXT,
    SKYARROW_GATE_ENT,
    SKYARROW_GATE_INIT,
    SKYARROW_GATE_SCR,
    TRAINER_AZALEA_DEFECTOR,
    TRAINER_ICE_PATH_VETERAN,
    TRAINER_PINWHEEL_PLASMA,
    UNION_CAVE_1F_ENT,
    UNION_CAVE_1F_SCR,
    UNION_CAVE_1F_TXT,
    VIOLET_WEST_GATE_ENT,
    VIOLET_WEST_GATE_SCR,
    VIOLET_WEST_GATE_TXT,
    patch_azalea_plasma_rocket_handoff,
    patch_ice_path_colress_ambush,
    patch_johto_area_gates,
    patch_olivine_plaza_n_scene,
    patch_pinwheel_plasma_ambush,
    patch_skyarrow_gate_unlock,
    patch_unwritten_cameo_mart_rewards,
)
from tools.unwritten.story_johto_siege import (
    ILEX_GATE_N_ENT,
    ILEX_GATE_N_SCR,
    ILEX_GATE_N_TXT,
    OP_TRAINER_BATTLE,
    patch_s3_08a_ilex_siege_gate,
)
from tools.unwritten.story_scripts import (
    CHAPTER_KIDNAPPED,
    CHAPTER_SIEGE,
    CHAPTER_START,
    UNWRITTEN_WORK_ACT3_CHAPTER,
    BW1_MISTRALTON_TXT,
    BW1_NIMBASA_FERRIS_TXT,
    BW2_ASPERTIA_GYM_MSG11_OFF,
    BW2_ASPERTIA_GYM_SCR,
    BW2_ASPERTIA_GYM_TXT,
    BW2_ROUTE4_TXT,
    BW2_ROUTE4_W2_TXT,
    FLAG_HIDE_CASTELIA_ATTENDANT,
    FLAG_HIDE_CASTELIA_N,
    ILEX_COLRESS_UID,
    ILEX_FOREST_ENT,
    ILEX_FOREST_SCR,
    ILEX_FOREST_TXT,
    ILEX_HILBERT_UID,
    ILEX_N_UID,
    ILEX_ROSA_UID,
    MSGFILE_SCRIPT,
    OP_ACTOR_MSG,
    OP_HALT,
    STAGE_ACT2,
    STAGE_ACT3_HILBERT_FOUND,
    STAGE_ACT3_JOHTO,
    STAGE_ACT3_RETURN1_CLEARED,
    STAGE_TRUE_ENDING,
    UNWRITTEN_FLAG_HIDE_OLIVINE_PLAZA_N,
    UNWRITTEN_FLAG_HILBERT_MOM_SEEN,
    UNWRITTEN_FLAG_N_SEEN_BT,
    UNWRITTEN_FLAG_N_SEEN_OLIVINE,
    UNWRITTEN_FLAG_N_SEEN_RADIO,
    UNWRITTEN_FLAG_OLIVINE_PLAZA_N_SEEN,
    UNWRITTEN_WORK_CAMPAIGN_STAGE,
    UNWRITTEN_WORK_DRAGON_PARADOX,
    UNWRITTEN_WORK_PLAYING_HILBERT,
    UNWRITTEN_WORK_STORY_ACTION,
    parse_entity_table,
    patch_castelia_ferry_gate,
    patch_dragons_den_hilbert_reunion,
    patch_foreshadowing_dialogue,
    patch_ilex_forest_shrine,
    patch_olivine_harbor_clue,
)


def _simple_script(num_entries: int = 20) -> bytes:
    entries = [0x0100 + i * 0x10 for i in range(num_entries)]
    patches = {off: struct.pack("<H", OP_HALT) for off in entries}
    return _make_script(0x0100 + num_entries * 0x10 + 0x20, entries, patches)


def _make_synthetic_aspertia_gym() -> bytes:
    entries = [0x0040 + i * 0x10 for i in range(7)]
    entries[3] = 0x026C
    return _make_script(
        0x0400,
        entries,
        {
            BW2_ASPERTIA_GYM_MSG11_OFF: struct.pack("<6H", OP_ACTOR_MSG, MSGFILE_SCRIPT, 11, 0, 0, 0)
            + struct.pack("<H", OP_HALT),
        },
    )


class TestAct3ExpansionFixes(unittest.TestCase):
    def test_story_trainer_ids_relocated_out_of_legacy_boss_bank(self):
        self.assertEqual(TRAINER_PINWHEEL_PLASMA, 1220)
        self.assertEqual(TRAINER_AZALEA_DEFECTOR, 1222)
        self.assertEqual(TRAINER_ICE_PATH_VETERAN, 1224)
        for tid in (TRAINER_PINWHEEL_PLASMA, TRAINER_AZALEA_DEFECTOR, TRAINER_ICE_PATH_VETERAN):
            self.assertLess(tid, 1272)

        vol2_scripts = [b""] * 1800
        vol2_texts = [b""] * 950
        vol2_entities = [b""] * 900
        for sid, tid, eid in (
            (PINWHEEL_OUTER_SCR, PINWHEEL_OUTER_TXT, PINWHEEL_OUTER_ENT),
            (AZALEA_SCR, AZALEA_TXT, AZALEA_ENT),
            (ICE_PATH_SCR, ICE_PATH_TXT, ICE_PATH_ENT),
        ):
            vol2_scripts[sid] = _simple_script(20)
            vol2_texts[tid] = _make_text_bank([f"T{i}" for i in range(10)])
            vol2_entities[eid] = _make_entity([0, 1])

        r_pw = patch_pinwheel_plasma_ambush(vol2_scripts, vol2_texts, vol2_entities)
        r_az = patch_azalea_plasma_rocket_handoff(vol2_scripts, vol2_texts, vol2_entities)
        r_ip = patch_ice_path_colress_ambush(vol2_scripts, vol2_texts, vol2_entities)

        self.assertEqual(r_pw["trainer_id"], 1220)
        self.assertEqual(r_az["trainer_id"], 1222)
        self.assertEqual(r_ip["trainer_id"], 1224)
        self.assertIn(struct.pack("<HH", OP_TRAINER_BATTLE, 1220), vol2_scripts[PINWHEEL_OUTER_SCR])
        self.assertIn(struct.pack("<HH", OP_TRAINER_BATTLE, 1222), vol2_scripts[AZALEA_SCR])
        self.assertIn(struct.pack("<HH", OP_TRAINER_BATTLE, 1224), vol2_scripts[ICE_PATH_SCR])

    def test_mainland_first_johto_gates_and_olivine_plaza_n_trigger(self):
        vol2_scripts = [b""] * 1800
        vol2_texts = [b""] * 950
        vol2_entities = [b""] * 900
        for sid, tid, eid in (
            (ROUTE_39_SCR, ROUTE_39_TXT, None),
            (VIOLET_WEST_GATE_SCR, VIOLET_WEST_GATE_TXT, VIOLET_WEST_GATE_ENT),
            (RUINS_EAST_GATE_SCR, RUINS_EAST_GATE_TXT, RUINS_EAST_GATE_ENT),
            (ROUTE_35_GATE_SCR, ROUTE_35_GATE_TXT, ROUTE_35_GATE_ENT),
            (ROUTE_32_SCR, ROUTE_32_TXT, ROUTE_32_ENT),
            (UNION_CAVE_1F_SCR, UNION_CAVE_1F_TXT, UNION_CAVE_1F_ENT),
            (ILEX_GATE_S_SCR, ILEX_GATE_S_TXT, ILEX_GATE_S_ENT),
            (ROUTE_42_GATE_SCR, ROUTE_42_GATE_TXT, ROUTE_42_GATE_ENT),
            (MAHOGANY_SCR, MAHOGANY_TXT, MAHOGANY_ENT),
            (NEW_BARK_SCR, NEW_BARK_TXT, NEW_BARK_ENT),
        ):
            vol2_scripts[sid] = _simple_script(12)
            vol2_texts[tid] = _make_text_bank([f"G{i}" for i in range(6)])
            if eid is not None:
                vol2_entities[eid] = _make_entity([0])

        report = patch_johto_area_gates(vol2_scripts, vol2_texts, vol2_entities)

        # 1. Route 39 Miltank/Farmer blocker clears immediately on Stage 3+ (0 badges/HMs) so player walks to Ecruteak (#1 Morty)
        r39_init_pc = entry_offset(vol2_scripts[ROUTE_39_SCR], ROUTE_39_INIT_ENTRY - 1)
        r39_act2 = _run_mini_vm(
            vol2_scripts[ROUTE_39_SCR],
            r39_init_pc,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT2},
            flags={FLAG_ROUTE39_MILTANK_CLEAR: 0},
        )
        self.assertEqual(r39_act2["flags"][FLAG_ROUTE39_MILTANK_CLEAR], 0)
        for stage in (STAGE_ACT3_JOHTO, STAGE_ACT3_HILBERT_FOUND, STAGE_ACT3_RETURN1_CLEARED, STAGE_TRUE_ENDING):
            r39_open = _run_mini_vm(
                vol2_scripts[ROUTE_39_SCR],
                r39_init_pc,
                works={UNWRITTEN_WORK_CAMPAIGN_STAGE: stage},
                flags={FLAG_ROUTE39_MILTANK_CLEAR: 0},
            )
            self.assertEqual(
                r39_open["flags"][FLAG_ROUTE39_MILTANK_CLEAR],
                1,
                f"Route 39 must clear Miltank blocker on stage {stage}",
            )

        # 2. Violet West Gate requires Burned Tower N + Fog (Morty) + Storm (Chuck) + Mineral (Jasmine)
        vw_info = report["violet_west_gate_ecruteak_to_violet"]
        for req in (UNWRITTEN_FLAG_N_SEEN_BT, FLAG_BADGE_FOG, FLAG_BADGE_STORM, FLAG_BADGE_MINERAL):
            self.assertIn(hex(req), vw_info["required_flags"])
        # The Ruins of Alph are the other road from Route 36 to Violet
        self.assertEqual(report["ruins_of_alph_east_gate_to_violet"]["required_flags"], vw_info["required_flags"])
        vw_pc = entry_offset(vol2_scripts[VIOLET_WEST_GATE_SCR], vw_info["entry"] - 1)
        vw_all = {
            UNWRITTEN_FLAG_N_SEEN_BT: 1,
            FLAG_BADGE_FOG: 1,
            FLAG_BADGE_STORM: 1,
            FLAG_BADGE_MINERAL: 1,
        }
        for missing in (UNWRITTEN_FLAG_N_SEEN_BT, FLAG_BADGE_FOG, FLAG_BADGE_STORM, FLAG_BADGE_MINERAL):
            flags = dict(vw_all)
            flags[missing] = 0
            blocked = _run_mini_vm(
                vol2_scripts[VIOLET_WEST_GATE_SCR],
                vw_pc,
                works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
                flags=flags,
            )
            self.assertEqual(len(blocked["shown_msgs"]), 1, f"Violet West Gate should block without {hex(missing)}")
            self.assertEqual(len(blocked["movements"]), 1)
        vw_ok = _run_mini_vm(
            vol2_scripts[VIOLET_WEST_GATE_SCR],
            vw_pc,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags=vw_all,
        )
        self.assertEqual(vw_ok["shown_msgs"], [])
        self.assertEqual(vw_ok["movements"], [])

        # 3. Route 32 (Zephyr), Route 35 Gate (Hive), and Ilex South Gate (Hive) match Mainland-first order
        self.assertIn(hex(FLAG_BADGE_ZEPHYR), report["route32_violet_to_azalea"]["required_flags"])
        self.assertIn(hex(FLAG_BADGE_HIVE), report["route35_gate_backdoor_to_goldenrod"]["required_flags"])
        self.assertIn(hex(FLAG_BADGE_HIVE), report["ilex_south_gate_azalea_to_ilex"]["required_flags"])

        # 4. Route 42 gate must require Radio Tower AND all 6 pre-Pryce badges (Fog..Plain)
        r42_info = report["route42_gate_ecruteak_to_mahogany"]
        r42_reqs = (
            UNWRITTEN_FLAG_N_SEEN_RADIO,
            FLAG_BADGE_FOG,
            FLAG_BADGE_STORM,
            FLAG_BADGE_MINERAL,
            FLAG_BADGE_ZEPHYR,
            FLAG_BADGE_HIVE,
            FLAG_BADGE_PLAIN,
        )
        for req in r42_reqs:
            self.assertIn(hex(req), r42_info["required_flags"])
        r42_pc = entry_offset(vol2_scripts[ROUTE_42_GATE_SCR], r42_info["entry"] - 1)
        r42_all = {req: 1 for req in r42_reqs}
        for missing in r42_reqs:
            flags = dict(r42_all)
            flags[missing] = 0
            r42_blocked = _run_mini_vm(
                vol2_scripts[ROUTE_42_GATE_SCR],
                r42_pc,
                works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
                flags=flags,
            )
            self.assertEqual(len(r42_blocked["shown_msgs"]), 1, f"Route 42 should block without {hex(missing)}")
            self.assertEqual(len(r42_blocked["movements"]), 1)
        r42_ok = _run_mini_vm(
            vol2_scripts[ROUTE_42_GATE_SCR],
            r42_pc,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags=r42_all,
        )
        self.assertEqual(r42_ok["shown_msgs"], [])
        self.assertEqual(r42_ok["movements"], [])

        # 5. New Bark east shore gate blocks Stages 3, 4, and 5; allows Act II and Postgame (Stage 6)
        nb_info = report["new_bark_east_to_route27_postgame"]
        nb_pc = entry_offset(vol2_scripts[NEW_BARK_SCR], nb_info["entry"] - 1)
        for blocked_stage in (STAGE_ACT3_JOHTO, STAGE_ACT3_HILBERT_FOUND, STAGE_ACT3_RETURN1_CLEARED):
            res = _run_mini_vm(
                vol2_scripts[NEW_BARK_SCR],
                nb_pc,
                works={UNWRITTEN_WORK_CAMPAIGN_STAGE: blocked_stage},
            )
            self.assertEqual(len(res["shown_msgs"]), 1, f"Stage {blocked_stage} should be blocked")
            self.assertEqual(len(res["movements"]), 1, f"Stage {blocked_stage} should push player west")
        for open_stage in (STAGE_ACT2, STAGE_TRUE_ENDING):
            res = _run_mini_vm(
                vol2_scripts[NEW_BARK_SCR],
                nb_pc,
                works={UNWRITTEN_WORK_CAMPAIGN_STAGE: open_stage},
            )
            self.assertEqual(res["shown_msgs"], [], f"Stage {open_stage} should allow Route 27")
            self.assertEqual(res["movements"], [])

        nb_trigs = parse_entity_table(vol2_entities[NEW_BARK_ENT])["triggers"]
        self.assertEqual(len(nb_trigs), 3)
        self.assertEqual(
            {struct.unpack_from("<H", t, 2)[0] for t in nb_trigs},
            {STAGE_ACT3_JOHTO, STAGE_ACT3_HILBERT_FOUND, STAGE_ACT3_RETURN1_CLEARED},
        )

        # 6. S3-05B (Olivine City Plaza N check-in) triggers on Mineral Badge (0x3F67), NOT Storm Badge alone
        vol2_scripts[OLIVINE_SCR] = _simple_script(24)
        vol2_texts[OLIVINE_TXT] = _make_text_bank([f"O{i}" for i in range(10)])
        vol2_entities[OLIVINE_ENT] = _make_entity([0, 1])
        ol_info = patch_olivine_plaza_n_scene(vol2_scripts, vol2_texts, vol2_entities)
        ol_init_pc = entry_offset(vol2_scripts[OLIVINE_SCR], OLIVINE_INIT_ENTRY - 1)
        ol_scene_pc = entry_offset(vol2_scripts[OLIVINE_SCR], ol_info["scene_entry"] - 1)

        storm_only_flags = {
            UNWRITTEN_FLAG_N_SEEN_OLIVINE: 1,
            FLAG_BADGE_STORM: 1,
            FLAG_BADGE_MINERAL: 0,
            UNWRITTEN_FLAG_OLIVINE_PLAZA_N_SEEN: 0,
        }
        ol_init_storm = _run_mini_vm(
            vol2_scripts[OLIVINE_SCR],
            ol_init_pc,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags=storm_only_flags,
        )
        self.assertEqual(ol_init_storm["flags"][UNWRITTEN_FLAG_HIDE_OLIVINE_PLAZA_N], 1)
        ol_scene_storm = _run_mini_vm(
            vol2_scripts[OLIVINE_SCR],
            ol_scene_pc,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags=storm_only_flags,
        )
        self.assertEqual(ol_scene_storm["shown_msgs"], [])
        self.assertEqual(ol_scene_storm["flags"][UNWRITTEN_FLAG_OLIVINE_PLAZA_N_SEEN], 0)

        mineral_flags = {
            UNWRITTEN_FLAG_N_SEEN_OLIVINE: 1,
            FLAG_BADGE_STORM: 1,
            FLAG_BADGE_MINERAL: 1,
            UNWRITTEN_FLAG_OLIVINE_PLAZA_N_SEEN: 0,
        }
        ol_init_mineral = _run_mini_vm(
            vol2_scripts[OLIVINE_SCR],
            ol_init_pc,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags=mineral_flags,
        )
        self.assertEqual(ol_init_mineral["flags"][UNWRITTEN_FLAG_HIDE_OLIVINE_PLAZA_N], 0)
        ol_scene_mineral = _run_mini_vm(
            vol2_scripts[OLIVINE_SCR],
            ol_scene_pc,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags=mineral_flags,
        )
        self.assertEqual(len(ol_scene_mineral["shown_msgs"]), 1)
        self.assertEqual(ol_scene_mineral["flags"][UNWRITTEN_FLAG_OLIVINE_PLAZA_N_SEEN], 1)
        self.assertEqual(ol_scene_mineral["flags"][UNWRITTEN_FLAG_HIDE_OLIVINE_PLAZA_N], 1)

    def test_skyarrow_gate_preserves_existing_init_trailer_and_fails_closed(self):
        vol2_scripts = [b""] * 600
        vol2_entities = [b""] * 500
        vol2_scripts[SKYARROW_GATE_SCR] = _simple_script(4)
        # Pre-existing Type 2 init entry (2, 3) + terminator (0, 0)
        existing_trailer = struct.pack("<HHHH", 2, 3, 0, 0)
        vol2_scripts[SKYARROW_GATE_INIT] = existing_trailer
        base_ent = _make_entity([0])
        body_sz = struct.unpack_from("<I", base_ent, 0)[0]
        vol2_entities[SKYARROW_GATE_ENT] = base_ent[: 4 + body_sz] + existing_trailer

        info = patch_skyarrow_gate_unlock(vol2_scripts, vol2_entities)
        init_entry = info["init_entry"]
        expected = struct.pack("<HHHHHH", 2, 3, 2, init_entry, 0, 0)
        self.assertEqual(vol2_scripts[SKYARROW_GATE_INIT], expected)
        eb = vol2_entities[SKYARROW_GATE_ENT]
        self.assertEqual(eb[4 + body_sz :], expected)

        # Unsupported Type 1 trailer must fail closed instead of clobbering
        vol2_scripts[SKYARROW_GATE_INIT] = struct.pack("<HIH", 1, 8, 0)
        with self.assertRaises(ValueError):
            patch_skyarrow_gate_unlock(vol2_scripts, vol2_entities)


class TestCasteliaFerryAndDragonsDenFixes(unittest.TestCase):
    def test_castelia_ferry_init_restores_attendant_after_olivine_and_later_stages(self):
        scr = bytearray(_make_synthetic_castelia())
        scr[0x053E : 0x053E + 6] = bytes.fromhex("2e0064000300")
        txt = _make_text_bank([f"Cas {i}" for i in range(25)])
        patched, _info = patch_castelia_ferry_gate(bytes(scr), txt)
        init_pc = 0x0470

        # Returning to Castelia Pier in Stage 3 after meeting N at Olivine (0x315A was 1!)
        after_olivine = _run_mini_vm(
            patched,
            init_pc,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags={
                UNWRITTEN_FLAG_HILBERT_MOM_SEEN: 1,
                UNWRITTEN_FLAG_N_SEEN_OLIVINE: 1,
                FLAG_HIDE_CASTELIA_N: 0,
                FLAG_HIDE_CASTELIA_ATTENDANT: 1,
            },
        )
        self.assertEqual(after_olivine["flags"][FLAG_HIDE_CASTELIA_N], 1)
        self.assertEqual(after_olivine["flags"][FLAG_HIDE_CASTELIA_ATTENDANT], 0)

        # Returning in Stage 4, 5, or 6 must also unconditionally restore default attendant & hide N
        for stage in (STAGE_ACT2, STAGE_ACT3_HILBERT_FOUND, STAGE_ACT3_RETURN1_CLEARED, STAGE_TRUE_ENDING):
            res = _run_mini_vm(
                patched,
                init_pc,
                works={UNWRITTEN_WORK_CAMPAIGN_STAGE: stage},
                flags={
                    FLAG_HIDE_CASTELIA_N: 0,
                    FLAG_HIDE_CASTELIA_ATTENDANT: 1,
                },
            )
            self.assertEqual(res["flags"][FLAG_HIDE_CASTELIA_N], 1, f"N must be hidden in stage {stage}")
            self.assertEqual(res["flags"][FLAG_HIDE_CASTELIA_ATTENDANT], 0, f"Attendant must show in stage {stage}")

    def test_dragons_den_wait_r2_rosa_no_fallthrough(self):
        scr, txt, ent = _make_synthetic_dragons_den()
        p_scr, _p_txt, _p_ent, info = patch_dragons_den_hilbert_reunion(scr, txt, ent)
        pc = entry_offset(p_scr, 6)

        # Stage 5 as Hilbert -> wait_r2_rosa must show ONLY msg_rosa_wait_r2 (index 7), no fallthrough!
        r5_h = _run_mini_vm(
            p_scr,
            pc,
            works={
                UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_RETURN1_CLEARED,
                UNWRITTEN_WORK_PLAYING_HILBERT: 1,
            },
        )
        self.assertEqual(r5_h["shown_msgs"], [info["appended_msgs"][12]])


class TestIlexShrineAndParadoxAndSiegeFixes(unittest.TestCase):
    def test_ilex_shrine_companions_use_non_triggering_talk_scripts(self):
        scr, txt, ent = _make_synthetic_ilex()
        p_scr, _p_txt, p_ent, info = patch_ilex_forest_shrine(scr, txt, ent)

        parsed = parse_entity_table(p_ent)
        npc_scr_by_uid = {
            struct.unpack_from("<H", n, 0)[0]: struct.unpack_from("<H", n, 10)[0]
            for n in parsed["npcs"]
        }
        talk_entries = info["companion_talk_entries"]
        self.assertEqual(npc_scr_by_uid[ILEX_N_UID], talk_entries["n"])
        self.assertEqual(npc_scr_by_uid[ILEX_COLRESS_UID], talk_entries["colress"])
        self.assertEqual(npc_scr_by_uid[ILEX_HILBERT_UID], talk_entries["companion"])
        self.assertEqual(npc_scr_by_uid[ILEX_ROSA_UID], talk_entries["companion"])
        for uid in (ILEX_N_UID, ILEX_COLRESS_UID, ILEX_HILBERT_UID, ILEX_ROSA_UID):
            self.assertNotEqual(npc_scr_by_uid[uid], 32)

        # Talking to any companion emits zero walk commands and never triggers a warp action
        for key, expected_kind in (("n", "parent_actor"), ("colress", "parent_actor"), ("companion", "system")):
            talk_pc = entry_offset(p_scr, talk_entries[key] - 1)
            res = _run_mini_vm(p_scr, talk_pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_HILBERT_FOUND})
            self.assertEqual(len(res["shown_events"]), 1)
            self.assertEqual(res["shown_events"][0][0], expected_kind)
            self.assertEqual(res["movements"], [])
            self.assertNotIn(UNWRITTEN_WORK_STORY_ACTION, res["works"])

    def test_aspertia_gym_cheren_paradox_branch_wired(self):
        vol2_texts = [b""] * 600
        bw1_texts = [b""] * 200
        vol2_scripts = [b""] * 1000

        bw1_texts[BW1_NIMBASA_FERRIS_TXT] = _make_text_bank([f"Nim {i}" for i in range(10)])
        bw1_texts[BW1_MISTRALTON_TXT] = _make_text_bank([f"Mis {i}" for i in range(30)])
        vol2_texts[BW2_ASPERTIA_GYM_TXT] = _make_text_bank([f"Gym {i}" for i in range(20)])
        vol2_texts[BW2_ROUTE4_TXT] = _make_text_bank([f"R4 {i}" for i in range(12)])
        vol2_texts[BW2_ROUTE4_W2_TXT] = _make_text_bank([f"R4W {i}" for i in range(12)])
        vol2_scripts[BW2_ASPERTIA_GYM_SCR] = _make_synthetic_aspertia_gym()

        report = patch_foreshadowing_dialogue(vol2_texts, bw1_texts, vol2_scripts=vol2_scripts)
        paradox_msg = report["aspertia_paradox_msg_id"]
        self.assertIsNotNone(report["aspertia_paradox_routine_offset"])

        # Order 1 / no paradox -> msg 11
        res_normal = _run_mini_vm(
            vol2_scripts[BW2_ASPERTIA_GYM_SCR],
            BW2_ASPERTIA_GYM_MSG11_OFF,
            works={UNWRITTEN_WORK_DRAGON_PARADOX: 0},
        )
        self.assertEqual(res_normal["shown_msgs"], [11])

        # Order 2 dragon paradox -> appended paradox message
        res_paradox = _run_mini_vm(
            vol2_scripts[BW2_ASPERTIA_GYM_SCR],
            BW2_ASPERTIA_GYM_MSG11_OFF,
            works={UNWRITTEN_WORK_DRAGON_PARADOX: 1},
        )
        self.assertEqual(res_paradox["shown_msgs"], [paradox_msg])

        decoded = decode_gen5_text(vol2_texts[BW2_ASPERTIA_GYM_TXT])
        self.assertIn("opposite dragon", decoded[paradox_msg])
        self.assertIn("couldn't even agree", decoded[11])

        # Mismatched signature fails closed
        vol2_scripts[BW2_ASPERTIA_GYM_SCR] = b"\x00" * 0x400
        with self.assertRaises(ValueError):
            patch_foreshadowing_dialogue(vol2_texts, bw1_texts, vol2_scripts=vol2_scripts)

    def test_olivine_harbor_clue_fails_closed_on_n_init_mismatch(self):
        scr, txt = _make_synthetic_olivine()
        bad = bytearray(scr)
        scr3_off = entry_offset(bad, 2)
        bad[scr3_off] ^= 0xFF
        with self.assertRaises(ValueError):
            patch_olivine_harbor_clue(bytes(bad), txt)

    def test_ilex_siege_gates_route34_south_gate_during_the_siege(self):
        vol2_scripts = [b""] * 1600
        vol2_texts = [b""] * 900
        vol2_entities = [b""] * 800

        scr, txt, ent = _make_synthetic_ilex()
        vol2_scripts[ILEX_FOREST_SCR], vol2_texts[ILEX_FOREST_TXT], vol2_entities[ILEX_FOREST_ENT], _ = (
            patch_ilex_forest_shrine(scr, txt, ent)
        )
        vol2_scripts[ILEX_GATE_N_SCR] = _simple_script(4)
        vol2_texts[ILEX_GATE_N_TXT] = _make_text_bank([f"Gate {i}" for i in range(4)])
        vol2_entities[ILEX_GATE_N_ENT] = _make_entity([0, 1])

        info = patch_s3_08a_ilex_siege_gate(vol2_scripts, vol2_texts, vol2_entities)
        self.assertIsNotNone(info["north_gate_entry"])
        gate_pc = entry_offset(vol2_scripts[ILEX_GATE_N_SCR], info["north_gate_entry"] - 1)

        # During the siege it blocks the northern approach & pushes the player UP
        blocked = _run_mini_vm(vol2_scripts[ILEX_GATE_N_SCR], gate_pc, works={UNWRITTEN_WORK_ACT3_CHAPTER: CHAPTER_SIEGE})
        self.assertEqual(len(blocked["shown_msgs"]), 1)
        self.assertEqual(len(blocked["movements"]), 1)

        # Before and after it the gate is open
        for chapter in (CHAPTER_START, CHAPTER_KIDNAPPED):
            cleared = _run_mini_vm(vol2_scripts[ILEX_GATE_N_SCR], gate_pc, works={UNWRITTEN_WORK_ACT3_CHAPTER: chapter})
            self.assertEqual(cleared["shown_msgs"], [])
            self.assertEqual(cleared["movements"], [])

    def test_story_bible_catches_bracketed_speaker_prefix_in_narration(self):
        self.assertIsNotNone(SPEAKER_PREFIX_RE.search("[HILBERT]'s Mom: Welcome home!"))
        bad_scene = {
            "scene_id": "S3-02B",
            "director_plan": {"backdrop_summary": "test", "actors": {"rosa": {"x": 5, "z": 8}}},
            "beats": [
                {"kind": "narration", "text": "[HILBERT]'s Mom: Hop in the cab."},
            ],
        }
        res = validate_scene_payload("S3-02B", bad_scene)
        self.assertFalse(res["ok"])
        self.assertTrue(any("BLACK-BOX VIOLATION" in e for e in res["errors"]))

    def test_cameo_mart_rewards_relocate_tm96_floettite_and_kanto_gmax_stones(self):
        marts = [b""] * 101
        marts[10] = struct.pack("<3H", 400, 401, 343)
        marts[96] = struct.pack("<3HH3I", 702, 703, 704, 0xFFFF, 50000, 50000, 50000)
        marts[100] = struct.pack("<2HH2I", 856, 859, 0xFFFF, 50000, 50000)

        patch_unwritten_cameo_mart_rewards(marts)
        self.assertEqual(struct.unpack("<4H", marts[10]), (400, 401, 343, 1024))
        self.assertEqual(
            struct.unpack("<4HH4I", marts[96]),
            (702, 703, 704, 706, 0xFFFF, 50000, 50000, 50000, 50000),
        )
        self.assertEqual(
            struct.unpack("<4HH4I", marts[100]),
            (856, 859, 854, 857, 0xFFFF, 50000, 50000, 50000, 50000),
        )
        # Idempotent on repeat calls
        snap = (marts[10], marts[96], marts[100])
        patch_unwritten_cameo_mart_rewards(marts)
        self.assertEqual((marts[10], marts[96], marts[100]), snap)


if __name__ == "__main__":
    unittest.main()
