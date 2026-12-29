"""ROM-free unit tests for the N+3 Storytelling Ensemble tooling (`stage_inspect.py` & `story_bible.py`)."""
from __future__ import annotations

import json
import re
import sqlite3
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.story.stage_inspect import (  # noqa: E402
    CHUNK_TILES,
    TileInfo,
    TriggerEntity,
    decode_sec1_tile,
    extract_sec1_from_chunk,
    parse_matrix_blob,
    parse_move_spec,
    parse_zone_entities,
    render_ascii_stage,
    scan_script_anchors,
    simulate_path,
)
from tools.story.story_bible import (  # noqa: E402
    SCENES_DIR,
    build_character_dossier,
    build_scene_brief,
    check_continuity,
    export_scene_to_script_sketch,
    extract_canonical_samples,
    load_characters,
    load_timeline,
    validate_scene_payload,
)
from tools.unwritten.story_scripts import build_entity_table, make_npc_record  # noqa: E402


def _make_synthetic_wb_chunk(blocked_tiles: set[tuple[int, int]] | None = None) -> bytes:
    """Create a valid minimal WB chunk with a 32x32 sec1 collision grid."""
    blocked_tiles = blocked_tiles or set()
    bmd0 = b"BMD0" + b"\x00" * 16
    sec1 = bytearray(struct.pack("<HH", CHUNK_TILES, CHUNK_TILES))
    for lz in range(CHUNK_TILES):
        for lx in range(CHUNK_TILES):
            flags = 0x0001 if (lx, lz) in blocked_tiles else 0x0000
            sec1.extend(struct.pack("<hhHH", 0, 0, 0x0080, flags))
    props = struct.pack("<I", 0)
    o_mdl = 20
    o_ter = o_mdl + len(bmd0)
    o_prp = o_ter + len(sec1)
    o_end = o_prp + len(props)
    hdr = struct.pack("<2sHIIII", b"WB", 3, o_mdl, o_ter, o_prp, o_end)
    return hdr + bmd0 + bytes(sec1) + props


class TestStageInspect(unittest.TestCase):
    def test_matrix_and_wb_chunk_sec1_decoding(self):
        mat = struct.pack("<IHH4I", 0, 2, 2, 10, 11, 12, 13)
        w, h, cids, hdrs = parse_matrix_blob(mat)
        self.assertEqual((w, h), (2, 2))
        self.assertEqual(cids, [10, 11, 12, 13])
        self.assertEqual(hdrs, [0, 0, 0, 0])

        chunk = _make_synthetic_wb_chunk(blocked_tiles={(5, 6)})
        sec1 = extract_sec1_from_chunk(chunk)
        self.assertIsNotNone(sec1)
        assert sec1 is not None
        t_open = decode_sec1_tile(sec1, 4, 6, 4, 6)
        t_wall = decode_sec1_tile(sec1, 5, 6, 5, 6)
        self.assertFalse(t_open.blocked)
        self.assertTrue(t_wall.blocked)

    def test_parse_zone_entities_decodes_npcs_warps_bgs_and_triggers(self):
        npc = make_npc_record(uid=9, obj_id=103, scr_id=5, x=23, z=31, flag=0x3E29, direction=0)
        bg = struct.pack("<HHHHiii", 11, 1, 0, 0, 48, 87, 0)
        warp = struct.pack("<HHBBHHHHHHH", 1024, 0, 1, 0, 0, 23 * 16 + 8, 0, 34 * 16 + 8, 1, 1, 0)
        trig = struct.pack("<5H4hhH", 7, 1, 0x407A, 0, 0, 27, 31, 4, 1, 0, 0)
        blob = build_entity_table({"bgs": [bg], "npcs": [npc], "warps": [warp], "triggers": [trig], "trailer": b""})
        ent = parse_zone_entities(blob)
        self.assertEqual(len(ent["npcs"]), 1)
        self.assertEqual((ent["npcs"][0].uid, ent["npcs"][0].x, ent["npcs"][0].z), (9, 23, 31))
        self.assertEqual((ent["warps"][0].x, ent["warps"][0].z), (23, 34))
        self.assertEqual((ent["bgs"][0].x, ent["bgs"][0].z), (48, 87))
        self.assertEqual((ent["triggers"][0].x, ent["triggers"][0].width), (27, 4))

    def test_simulate_path_detects_walls_actors_triggers_and_widescreen_clear(self):
        tiles = {
            (x, z): TileInfo(x=x, z=z, blocked=(x == 25 and z == 15), terrain=0x80, flags=1 if (x == 25 and z == 15) else 0, height_raw=0, slope_raw=0)
            for x in range(15, 35)
            for z in range(10, 26)
        }
        trig = TriggerEntity(index=0, scr_id=4, var_id=0x4000, var_val=1, x=27, z=16, width=2, height=1)

        # Clean 8-tile walk south clears 3DS widescreen vertically (>= 6)
        ok_res = simulate_path(tiles, (27, 13), parse_move_spec("DOWN:8"), triggers=[trig], camera_center=(27, 13))
        self.assertTrue(ok_res["ok"])
        self.assertEqual(ok_res["end"], [27, 21])
        self.assertTrue(ok_res["clears_3ds_widescreen"])
        self.assertTrue(any("TRIG[0]" in w for w in ok_res["warnings"]))

        # Blocked wall hit fails closed
        wall_res = simulate_path(tiles, (25, 13), parse_move_spec("DOWN:3"))
        self.assertFalse(wall_res["ok"])
        self.assertTrue(any("Blocked collision at (25, 15)" in e for e in wall_res["errors"]))

        # Actor overlap fails closed
        hit_res = simulate_path(tiles, (27, 13), parse_move_spec("DOWN:2"), occupied={(27, 14): "Rosa"})
        self.assertFalse(hit_res["ok"])
        self.assertTrue(any("Actor collision at (27, 14)" in e for e in hit_res["errors"]))

        # ASCII rendering plots walls, extra actors, and triggers
        ascii_map, _legend = render_ascii_stage(
            tiles,
            {"npcs": [], "warps": [], "triggers": [trig], "bgs": []},
            x_min=24,
            x_max=29,
            z_min=13,
            z_max=17,
            extra_actors={(27, 13): "@N"},
        )
        self.assertIn("@N", ascii_map)
        self.assertIn("##", ascii_map)
        self.assertIn("TT", ascii_map)

    def test_scan_script_anchors_finds_battles_and_odd_aligned_actor_msgs(self):
        # 1 entry pointing to offset 6, followed by CallTrainerBattle (tr=64), 1 pad byte, and odd-aligned ActorMsg (msg=29, actor=11)
        scr = bytearray(struct.pack("<IH", 2, 0xFD13))
        scr.extend(struct.pack("<HHHH", 0x0085, 64, 0, 0))
        scr.extend(b"\x00")  # force odd byte offset like BW1 scr=794 @0x0D0F
        scr.extend(struct.pack("<6H", 0x003C, 0x0400, 29, 11, 0, 0))
        anchors = scan_script_anchors(bytes(scr))
        self.assertEqual(anchors["entry_count"], 1)
        self.assertEqual(len(anchors["trainer_battles"]), 1)
        self.assertEqual(anchors["trainer_battles"][0]["trainer_id"], 64)
        self.assertEqual(len(anchors["actor_messages"]), 1)
        self.assertEqual((anchors["actor_messages"][0]["msg_id"], anchors["actor_messages"][0]["actor"]), (29, 11))


class TestStoryBibleAndLedger(unittest.TestCase):
    def test_scene_numbers_follow_play_order(self):
        scenes = load_timeline()["scenes"]
        ids = [s["id"] for s in scenes]
        self.assertEqual([s["order"] for s in scenes], list(range(1, len(ids) + 1)))
        self.assertEqual(ids, sorted(set(ids)))
        self.assertEqual({p.stem for p in SCENES_DIR.glob("*.json")}, set(ids))
        letters: dict[str, str] = {}
        for sid in ids:
            letters[sid[:5]] = letters.get(sid[:5], "") + sid[5:]
        for number, used in letters.items():
            self.assertEqual(used, "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[: len(used)], number)
        for act in "123":
            numbers = [int(n[3:]) for n in letters if n[1] == act]
            self.assertEqual(numbers, list(range(1, len(numbers) + 1)))
        guide = (ROOT / "web/src/lib/unwritten-act3.ts").read_text(encoding="utf-8")
        codes = re.findall(r"code: '(S3-\w+)'", guide)
        self.assertEqual(codes, sorted(codes))
        self.assertLessEqual(set(codes), set(ids))

    def test_dossier_time_gates_strictly_with_zero_future_spoilers(self):
        # At S1-02 (Accumula Act I), N must NOT know about Act II/III or Burned Tower/Dragon's Den!
        d_early = build_character_dossier("n", as_of_scene="S1-02", include_rom_samples=False)
        self.assertEqual(d_early["arc_so_far"], {})
        self.assertEqual(d_early["past_onscreen_scenes"], [])
        self.assertEqual([e["before_scene"] for e in d_early["offscreen_actions_to_date"]], ["S1-02"])

        # At S3-07 (Dragon's Den), N knows Act I & II completed arcs, Castelia/Olivine/Burned Tower/Radio Tower,
        # and his offscreen rush to Dragon's Den — NOT Ilex Shrine or Accumula Return #2!
        d_dd = build_character_dossier("n", as_of_scene="S3-07", include_rom_samples=False)
        self.assertEqual(sorted(d_dd["arc_so_far"].keys()), ["act1", "act2"])
        past_ids = [s["scene_id"] for s in d_dd["past_onscreen_scenes"]]
        self.assertIn("S1-02", past_ids)
        self.assertIn("S3-06", past_ids)
        self.assertNotIn("S3-07", past_ids)
        self.assertNotIn("S3-09", past_ids)
        self.assertNotIn("S3-11", past_ids)
        off_scenes = [e["before_scene"] for e in d_dd["offscreen_actions_to_date"]]
        self.assertIn("S3-07", off_scenes)
        self.assertNotIn("S3-09", off_scenes)

    def test_actor_memory_respects_choices_and_return(self):
        early = build_character_dossier("n", as_of_scene="S1-02")
        for spoiler in ("Giant Chasm", "Rosa", "Colress", "Act III", "S3-"):
            self.assertNotIn(spoiler, json.dumps(early))
        self.assertEqual(early["canonical_verbatim_samples"], [])
        for branch, count in ((None, 1), ("truth", 2), ("ideals", 2)):
            choices = {"post_choice_reply": branch} if branch else {}
            actor = build_character_dossier("n", as_of_scene="S1-03", branches=choices)
            lines = actor["recorded_scene_memories"][0]["lines_spoken"]
            self.assertEqual(len(lines), count)
            if branch:
                self.assertTrue(lines[-1].lower().startswith(branch))
        self.assertFalse(build_character_dossier("n", as_of_scene="S3-11")["recorded_scene_memories"])
        self.assertTrue(build_character_dossier("hilbert", as_of_scene="S3-11")["recorded_scene_memories"])
        for scene in ("S3-11A", "S3-11B", "S3-11C"):
            self.assertEqual(build_scene_brief(scene)["previous_scene"]["id"], "S3-11")
        self.assertEqual(build_scene_brief("S3-12")["previous_scene"]["id"], "S3-11A")
        memories = build_character_dossier("hilbert", as_of_scene="S3-12")["recorded_scene_memories"]
        self.assertNotIn("S3-11B", [m["scene_id"] for m in memories])

    def test_witnesses_learn_only_their_route_and_current_relationship(self):
        for starter in ("grookey", "fennekin", "popplio"):
            rosa = build_character_dossier("rosa", as_of_scene="S3-02A", branches={"starter": starter})
            heard = rosa["recorded_scene_memories"][-1]["lines_heard"]
            self.assertEqual(len(heard), 1)
            self.assertIn(starter.title(), heard[0])
        before = build_character_dossier("silver", as_of_scene="S3-08A")
        after = build_character_dossier("silver", as_of_scene="S3-08D")
        self.assertNotIn("giovanni", before["relationships"])
        self.assertIn("giovanni", after["relationships"])
        self.assertNotEqual(before["core_motives"], after["core_motives"])
        morty = build_character_dossier("morty", as_of_scene="S3-08D")
        self.assertNotIn("Any second now", str(morty["recorded_scene_memories"]))

    def test_story_threads_and_accumula_echo(self):
        timeline = load_timeline()
        self.assertTrue(check_continuity(timeline_data=timeline)["ok"])
        timeline["threads"]["impossible"] = ["HOME_ROSA_DEX", "ROOM_NAMES"]
        self.assertIn("impossible", str(check_continuity(timeline_data=timeline)["errors"]))
        first, last = [json.loads((SCENES_DIR / f"{i}.json").read_text())["beats"]
                       for i in ("S1-02", "S3-11")]
        self.assertEqual(first[1]["text"], last[0]["text"] + "[PAGE]" + last[1]["text"])

    def test_dossier_pulls_recorded_memories_from_prior_scenes_only(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            sdir = Path(tmpdir)
            (sdir / "S3-04.json").write_text(
                json.dumps(
                    {
                        "scene_id": "S3-04",
                        "title": "Olivine Harbor",
                        "director_plan": {"actors": {"n": {"x": 60, "z": 54}}},
                        "beats": [{"kind": "dialogue", "speaker": "n", "text": "N: Let's split up here."}],
                        "character_updates": {"n": "Headed inland to Ecruteak."},
                    }
                ),
                encoding="utf-8",
            )
            (sdir / "S3-06.json").write_text(
                json.dumps(
                    {
                        "scene_id": "S3-06",
                        "title": "Radio Tower 6F",
                        "director_plan": {"actors": {"n": {"x": 27, "z": 13}}},
                        "beats": [{"kind": "dialogue", "speaker": "n", "text": "N: Meet me at Dragon's Den!"}],
                        "character_updates": {"n": "Headed east to Blackthorn."},
                    }
                ),
                encoding="utf-8",
            )
            # As of S3-05, N remembers S3-04 ONLY (never future S3-06!)
            d = build_character_dossier("n", as_of_scene="S3-05", scenes_dir=sdir, include_rom_samples=False)
            self.assertEqual([m["scene_id"] for m in d["recorded_scene_memories"]], ["S3-04"])
            self.assertEqual(d["recorded_scene_memories"][0]["update"], "Headed inland to Ecruteak.")

    def test_canonical_sqlite_sample_extraction_prefers_character_speaker(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db = Path(tmpdir) / "catalog.sqlite"
            conn = sqlite3.connect(str(db))
            conn.executescript(
                """
                CREATE TABLE sources (id INTEGER PRIMARY KEY, slug TEXT NOT NULL);
                CREATE TABLE dialogue (source_id INTEGER, bank_id INTEGER, entry_id INTEGER, text TEXT);
                INSERT INTO sources (id, slug) VALUES (1, 'base_heartgold');
                INSERT INTO dialogue VALUES
                  (1, 60, 0, 'Morty: My friend Eusine is chasing Suicune right now.'),
                  (1, 61, 0, 'Eusine: Did you see it? Suicune raced right past me!');
                """
            )
            conn.commit()
            conn.close()

            chars = load_characters()["characters"]
            samples = extract_canonical_samples(chars["eusine"], max_samples=4, catalog_db=db)
            self.assertEqual(len(samples), 1)
            self.assertTrue(samples[0]["text"].startswith("Eusine:"))

    def test_scene_brief_computes_n_plus_3_agent_count(self):
        brief = build_scene_brief("S3-07")
        self.assertEqual(brief["scene"]["cast"], ["rosa", "hilbert", "n"])
        self.assertEqual(brief["agent_count"], 6)  # Editor + Director + Narrator + Rosa + Hilbert + N
        voiceless_map = {c["id"]: c["voiceless"] for c in brief["cast_details"]}
        self.assertEqual(voiceless_map, {"rosa": True, "hilbert": True, "n": False})

    def test_validate_scene_enforces_voiceless_blackbox_width_and_deaify(self):
        valid_scene = {
            "scene_id": "S3-07",
            "title": "Dragon's Den Reunion",
            "dramatic_turn": "N recognizes the Trainer.",
            "director_plan": {
                "backdrop_summary": "Dragon Shrine deck over water",
                "actors": {"rosa": {"x": 30, "z": 42}, "hilbert": {"x": 30, "z": 41}, "n": {"x": 28, "z": 38}},
            },
            "beats": [
                {"kind": "emote", "actor": "hilbert", "actor_uid": 10, "emote": "MOV_EXMARK"},
                {"kind": "narration", "text": "Hilbert freezes, eyes fixed on\nthe corner scratch."},
                {"kind": "move", "actor": "n", "actor_uid": 11, "moves": [["DOWN", 3]]},
                {"kind": "dialogue", "speaker": "n", "actor_uid": 11, "text": "N: ...Hilbert! You really are\nhere!"},
            ],
            "character_updates": {"n": "Found Hilbert by the Dragon Shrine."},
        }
        res_ok = validate_scene_payload("S3-07", valid_scene)
        self.assertTrue(res_ok["ok"], res_ok)

        # Sketch export contains dialogue constant and ScriptBuilder calls
        sketch = export_scene_to_script_sketch(valid_scene)
        self.assertIn("S3_07_N_2", sketch)
        self.assertIn("sb.actor_move(11, ((MOV_WALK_DOWN_8F, 3),))", sketch)

        # Rejects voiceless Hilbert speaking
        bad_voice = json.loads(json.dumps(valid_scene))
        bad_voice["beats"].append({"kind": "dialogue", "speaker": "hilbert", "text": "Hilbert: Hello."})
        self.assertFalse(validate_scene_payload("S3-07", bad_voice)["ok"])

        # Rejects speaker prefix inside black narration box
        bad_box = json.loads(json.dumps(valid_scene))
        bad_box["beats"][1]["text"] = "N: This should not be black box."
        self.assertFalse(validate_scene_payload("S3-07", bad_box)["ok"])

        # Rejects line > 34 characters
        bad_len = json.loads(json.dumps(valid_scene))
        bad_len["beats"][3]["text"] = "N: This line is far too long for a Gen 5 text balloon!"
        self.assertFalse(validate_scene_payload("S3-07", bad_len)["ok"])

        for line in ("[ROSA] said hello.", "[ROSA]" + "x" * 28, "Wait–what?"):
            invalid = json.loads(json.dumps(valid_scene))
            invalid["beats"][3]["text"] = line
            self.assertFalse(validate_scene_payload("S3-07", invalid)["ok"], line)

        # Rejects AI-writing tell
        bad_ai = json.loads(json.dumps(valid_scene))
        bad_ai["beats"][1]["text"] = "A tapestry of quiet memories."
        self.assertFalse(validate_scene_payload("S3-07", bad_ai)["ok"])

        # Continuity check over temp ledger
        with tempfile.TemporaryDirectory() as tmpdir:
            sdir = Path(tmpdir)
            (sdir / "S3-07.json").write_text(json.dumps(valid_scene), encoding="utf-8")
            cc = check_continuity(act="act3", scenes_dir=sdir)
            self.assertTrue(cc["ok"])
            self.assertEqual(cc["recorded_count"], 1)
            self.assertEqual(cc["total_scenes"], len([s for s in load_timeline()["scenes"] if s["act"] == "act3"]))

    def test_existing_scene_modify_charter_and_baseline_guard(self):
        # 1. Baseline scene (S1-01) rejects unauthorized script changes, accepts explicit no_changes=True
        self.assertFalse(
            validate_scene_payload(
                "S1-01",
                {
                    "scene_id": "S1-01",
                    "director_plan": {"backdrop_summary": "Lab"},
                    "beats": [{"kind": "dialogue", "speaker": "juniper", "text": "Juniper: New line."}],
                },
            )["ok"]
        )
        self.assertTrue(validate_scene_payload("S1-01", {"scene_id": "S1-01", "no_changes": True})["ok"])

        # 2. Modify scene (S1-02, max_new_dialogue_beats=2) requires modification_plan
        base_mod = {
            "scene_id": "S1-02",
            "title": "Accumula Plaza — Truth or Ideals",
            "dramatic_turn": "A Pokémon answers first.",
            "character_updates": {"n": "I heard the answer first."},
            "modification_plan": {
                "narrative_purpose": "Plant D03 Truth/Ideals choice inside N's existing post-battle beat.",
                "scope": "minimal_insertion",
                "anchor_description": "Immediately after txt[29] (@0x0D0F) in BW1 scr=794.",
                "preserved_elements": ["Ghetsis speech", "N battle tr=64", "N canonical txt[29] and exit"],
            },
            "director_plan": {"backdrop_summary": "Existing Accumula Plaza staging preserved untouched.", "actors": {}},
            "beats": [
                {
                    "kind": "dialogue",
                    "speaker": "n",
                    "actor_uid": 11,
                    "edit_op": "insert_after",
                    "target_msg_id": 29,
                    "text": "N: Truth... or the ideals people\ndream of?",
                },
                {
                    "kind": "dialogue",
                    "speaker": "n",
                    "actor_uid": 11,
                    "edit_op": "insert_after",
                    "target_msg_id": 29,
                    "text": "N: ...Odd. Your Pokémon answered\nbefore you even nodded.",
                },
            ],
        }
        self.assertTrue(validate_scene_payload("S1-02", base_mod)["ok"])

        # Export includes surgical modification header & anchor comment
        sketch = export_scene_to_script_sketch(base_mod)
        self.assertIn("Mode: MODIFY EXISTING SCENE (minimal_insertion)", sketch)
        self.assertIn("# insert_after msg[29]", sketch)

        # Missing modification_plan fails closed
        no_plan = json.loads(json.dumps(base_mod))
        del no_plan["modification_plan"]
        self.assertFalse(validate_scene_payload("S1-02", no_plan)["ok"])

        # Exceeding max_new_dialogue_beats (3 > 2) fails closed
        over_budget = json.loads(json.dumps(base_mod))
        over_budget["beats"].append(
            {
                "kind": "dialogue",
                "speaker": "n",
                "actor_uid": 11,
                "edit_op": "insert_after",
                "target_msg_id": 29,
                "text": "N: One extra line too many.",
            }
        )
        res_over = validate_scene_payload("S1-02", over_budget)
        self.assertFalse(res_over["ok"])
        self.assertTrue(any("CHANGE BUDGET EXCEEDED" in e for e in res_over["errors"]))

        # Scene brief surfaces scene_mode and modification_charter cleanly
        brief = build_scene_brief("S1-02")
        self.assertEqual(brief["scene_mode"], "modify")
        self.assertEqual(brief["modification_charter"]["change_budget"], "minimal_insertion")
        self.assertEqual(brief["modification_charter"]["max_new_dialogue_beats"], 2)

    def test_shot_video_compile_and_pbwv_encoder(self):
        import shutil
        import struct
        from tools.port import replay_harness as rh
        from tools.story.stage_inspect import encode_clip_raw_to_mp4

        _script, shots_txt, _labels = rh.compile_script_and_shots(
            [
                {"wait": 30},
                {"shot_video": {"step": 1}, "actions": [{"wait": 60}]},
                {"shot_done": True},
            ]
        )
        self.assertIn("video 30 90 1", shots_txt)

        if shutil.which("ffmpeg") is None:
            return
        with tempfile.TemporaryDirectory() as tmpdir:
            td = Path(tmpdir)
            w, h, n = 400, 240, 4
            clip_raw = td / "clip.raw"
            hdr = struct.pack("<4I", rh.CLIP_MAGIC, w | (h << 16), 1, 100)
            frame_bytes = b"\x1f\x00" * (w * h)
            clip_raw.write_bytes(hdr + frame_bytes * n)
            out_mp4 = td / "out.mp4"
            sheet = td / "sheet.png"
            meta = encode_clip_raw_to_mp4(clip_raw, out_mp4, sheet_out=sheet, sheet_samples=4, cols=4)
            self.assertEqual(meta["frames"], n)
            self.assertEqual(meta["fps"], 60.0)
            self.assertTrue(out_mp4.is_file() and out_mp4.stat().st_size > 0)
            self.assertTrue(sheet.is_file() and sheet.stat().st_size > 0)


if __name__ == "__main__":
    unittest.main()
