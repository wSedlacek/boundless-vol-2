"""Stage the Sinnoh field and a conditioned save in an isolated Vol. III debug build."""

from __future__ import annotations

import argparse
from collections import Counter
from functools import partial
import json
from pathlib import Path
import struct
import subprocess
import sys
from zipfile import ZipFile

from tools.vol3 import sinnoh_oreburgh as oreburgh, sinnoh_floaroma as floaroma
from tools.vol3 import (
    sinnoh_arcade,
    sinnoh_castle,
    sinnoh_extra_actors,
    sinnoh_factory,
    sinnoh_hall,
    sinnoh_frontier,
    sinnoh_ribbons as ribbons,
    sinnoh_villa,
    sinnoh_amity,
    sinnoh_grotto as grotto,
    sinnoh_moon as moon,
    sinnoh_rotom as rotom,
    sinnoh_ruins as ruins,
    sinnoh_turnback as turnback,
    sinnoh_shaymin as shaymin,
    sinnoh_events as special,
    sinnoh_honey,
    sinnoh_shops,
    sinnoh_trades,
    sinnoh_escorts as escorts,
    sinnoh_stark as stark,
    sinnoh_travel,
    sinnoh_town_map,
    sinnoh_elevators,
    sinnoh_ironworks,
    sinnoh_backgrounds,
    sinnoh_eterna,
    sinnoh_forest,
)
from tools.vol3.sinnoh_items import (
    field_items,
    place_items,
    place_berries,
    hidden_items,
    place_hidden,
    GIFTS,
    npc_gift,
)
from tools.vol3.sinnoh_jubilife import (
    JUBILIFE,
    SCHOOL,
    ROUTE_203,
    jubilife,
    school,
    route203,
)
from tools.vol3.sinnoh_verity import LAKEFRONT, LAKE_VERITY, lakefront
from tools.vol3 import sinnoh_lakes as lakes
from tools.vol3 import sinnoh_hq as hq
from tools.vol3 import sinnoh_coronet as mountain
from tools.vol3 import sinnoh_distortion as distortion
from tools.vol3 import sinnoh_marsh
from tools.vol3 import sinnoh_pal_park
from tools.vol3 import sinnoh_sunyshore as sun
from tools.vol3 import sinnoh_league as league
from tools.vol3 import sinnoh_climb
from tools.vol3 import sinnoh_snowpoint as snowpoint
from tools.vol3.sinnoh_sandgem import (
    SANDGEM,
    LAB,
    ROUTE_202,
    sandgem,
    lab,
    catching_lesson,
    DAWN_HOUSE,
    dawn_house,
)
from tools.vol3 import sinnoh_canalave as canalave
from tools.vol3 import sinnoh_poffins as poffins
from tools.vol3 import sinnoh_pastoria as pastoria, sinnoh_chase as chase
from tools.vol3 import sinnoh_veilstone as veilstone
from tools.vol3 import sinnoh_solaceon as solaceon, sinnoh_celestic as celestic
from tools.vol3 import sinnoh_hearthome as hearthome
from tools.vol3 import sinnoh_galactic as galactic, sinnoh_route207
from tools.vol3.sinnoh_actors import SCENE_ACTOR_BASE, install_actors
from tools.vol3.sinnoh_scripts import compile_zone
from tools.vol3.sinnoh_route201 import ROUTE_201, PARTNER, route201
from tools.vol3.sinnoh_trainers import CHOICES, add_trainers
from tools.vol3.sinnoh_twinleaf import (
    BEDROOM,
    DOWNSTAIRS,
    OPENING,
    TWINLEAF,
    RIVAL_HOME,
    RIVAL_ROOM,
    bedroom,
    downstairs,
    town,
    rival_home,
    rival_room,
)
from tools.vol3.story_scripts import build_entity_table, STAGE_TRUE_ENDING, STAGE_ACT3_JOHTO
from tools.vol3.vol3_layout import (
    VOL3_KANTO_ZONE_BASE,
    VOL3_KANTO_ZONE_COUNT,
    VOL3_SINNOH_BADGE_STAGES,
    VOL3_SINNOH_WIN_WORK,
    VOL3_SINNOH_ZONE_BASE as ZONE_BASE,
    VOL3_SINNOH_ZONE_COUNT,
)
from tools.vol2.vol2_lib import patch_gen5_dialogue_table
from tools.vol3 import build_vol3_pak as pak
from tools.vol3 import hgss_to_bw2_map as maps
from tools.vol3.import_sinnoh_maps import (
    OUTPUT,
    ROOT,
    SOURCE_SHA256,
    UPSTREAM,
    EMPTY,
    SCHEMA,
    SINJOH_EFFECTS,
)

DEBUG_DIR = ROOT / "build/sinnoh/region"
VOID = 0xFFFFFFFF
WARP = struct.Struct("<HHBBHhhhHHH")


def top_terrain(chunk):
    if chunk[:2] == b"GC":
        top, props = struct.unpack_from("<2I", chunk, 12)
        return chunk[top:props]
    return maps.unpack_bw2_wb_chunk(chunk)[1]


def field_chunk(wb, permissions, elevation, scenery, underpass=None, tree=None):
    model, terrain, props = maps.unpack_bw2_wb_chunk(wb)
    grid = bytearray(terrain)
    if elevation:
        model = maps.shift_bmd0_y(model, elevation)
    if elevation or tree:
        placements = maps.unpack_bw2_props(props)
        for entry in placements:
            entry["y"] += elevation * 4096
            if tree and entry["resource_id"] == tree[0]:
                entry["resource_id"] = tree[1]
        props = maps.pack_bw2_props(placements)
    for tile, behavior in enumerate(permissions[::2]):
        offset = 4 + tile * 8
        if scenery:
            struct.pack_into("<I", grid, offset + 4, 0x00810001)
        elif behavior in (0x10, 0x15) and permissions[tile * 2 + 1] == 0x95:
            # Reforged marks a one-tile bank between dry land and open water.
            # BW2 jumps this tile on both entry and exit.
            struct.pack_into("<I", grid, offset + 4, 0x00C30041)
        elif behavior in (0x0B, 0x7B, 0xA7) and not permissions[tile * 2 + 1] & 0x80:
            # Haunted floors, Wayward Cave and marsh grass use Sinnoh-only behaviors.
            tile_type = {0x0B: 0x00840000, 0x7B: 0x0084000A, 0xA7: 0x00240004}[behavior]
            struct.pack_into("<I", grid, offset + 4, tile_type)
        elif behavior == 0x17 and permissions[tile * 2 + 1] in (0x33, 0x34):
            # Mud retains the splash effect and rolls the land encounter table.
            struct.pack_into("<I", grid, offset + 4, 0x00140017)
        elif behavior == 0x65:
            # In Platinum this is the walkable south mat inside a house.
            struct.pack_into("<I", grid, offset + 4, 0x00800000)
        if elevation and not scenery:
            x, y = tile % 32, tile // 32
            sample = maps.decode_bw2_sec1_tile(terrain, x, y)
            slope, height = maps.quantize_bw2_height_plane(
                x, y, sample["y_world"] + elevation, *sample["normal"]
            )
            struct.pack_into("<HH", grid, offset, slope << 2, height)
    # Preserve the lower road before marking the bridge deck for battles.
    lower = bytearray(grid) if underpass and not scenery else None
    if not scenery:
        for tile, behavior in enumerate(permissions[::2]):
            if behavior not in (0x70, 0x71, 0x72, 0x73, 0x76):
                continue
            offset = 8 + tile * 8
            if struct.unpack_from("<I", grid, offset)[0] == 0x00800000:
                struct.pack_into("<I", grid, offset, 0x00800020)
    if lower is not None:
        for tile, (y, nx, ny, nz) in underpass.items():
            tile = int(tile)
            slope, height = maps.quantize_bw2_height_plane(
                tile % 32, tile // 32, y + elevation, nx, ny, nz
            )
            struct.pack_into("<HH", lower, 4 + tile * 8, slope << 2, height)
        base = 24 + len(model)
        top = base + len(lower)
        objects = top + len(grid)
        return (
            struct.pack(
                "<2sH5I", b"GC", 4, 24, base, top, objects, objects + len(props)
            )
            + model
            + lower
            + grid
            + props
        )
    return maps.pack_bw2_wb_chunk(model, grid, props, strip_embedded_tex=False)


def convert_field(archive, data, first):
    tree_id = data["prop_models"].index(619)
    trees = {
        (data["zones"][zone]["matrix"], x // 32, z // 32): (
            tree_id,
            sinnoh_honey.tree_resource(index),
        )
        for zone, (index, x, z, _) in data["tree_locations"].items()
    }
    lands, matrices, locations = [], [], []
    variants = {}
    members = set(archive.namelist())
    for mid, meta in enumerate(data["matrices"]):
        raw = archive.read(f"matrix/{mid}.bin")
        has_zones, _, w, h = struct.unpack_from("<4H", raw)
        n = w * h
        if n > 900:
            raise ValueError("Matrix exceeds the native field's 900-cell buffer")
        chunks = list(struct.unpack_from(f"<{n}I", raw, 8))
        zones = list(struct.unpack_from(f"<{n}I", raw, 8 + 4 * n)) if has_zones else []
        ids = []
        for i, chunk in enumerate(chunks):
            if chunk == VOID:
                ids.append(VOID)
                continue
            elevation = meta["heights"][i] * 8 if meta["heights"] else 0
            scenery = bool(zones and zones[i] in (0, VOID))
            tree = trees.get((mid, i % w, i // w))
            key = chunk, elevation, scenery, tree
            if key not in variants:
                variants[key] = len(lands)
                path = f"underpass/{chunk}.json"
                lands.append(
                    field_chunk(
                        archive.read(f"land/{chunk}.wb"),
                        archive.read(f"permissions/{chunk}.per"),
                        elevation,
                        scenery,
                        json.loads(archive.read(path)) if path in members else None,
                        tree,
                    )
                )
            ids.append(variants[key] + first)
        locations.append((w, h, chunks, ids))
        owners = [ZONE_BASE + v if v not in (0, VOID) else VOID for v in zones]
        matrices.append(raw[:8] + struct.pack(f"<{n + len(owners)}I", *ids, *owners))
    return lands, matrices, locations


def warp_entity(x, z, target, index, behavior, y):
    # Warp directions denote arrival facing. The player leaves in the opposite direction.
    direction = {
        0x5E: 3,
        0x5F: 4,
        0x62: 3,
        0x63: 4,
        0x65: 1,
        0x69: 2,
        0x6C: 3,
        0x6D: 4,
        0x6E: 2,
        0x6F: 1,
    }.get(behavior, 2)
    transition = 0
    if behavior in (0x5E, 0x5F):
        # Platinum names the landing. Black 2 checks the solid flight in
        # front of it and steps back onto the landing on arrival.
        x += 1 if behavior == 0x5E else -1
        transition = 2
    elif behavior == 0x67:
        direction, transition = 0, 5
    elif behavior == 0x69:
        z += 1
        transition = 1
    elif behavior == 0x65:
        transition = 1
    return WARP.pack(
        target,
        index,
        direction,
        transition,
        0,
        x * 16 + 8,
        round(y),
        z * 16 + 8,
        1,
        1,
        0,
    )


def bind_return_rooms(data):
    # Platinum uses a dynamic return slot in shared rooms. Give each entrance
    # its own header so a save inside still leads back to the right doorway.
    zones, events = data["zones"], data["events"]
    doors = [events[z["events"]]["warps"] for z in zones]
    rooms = {
        i
        for i, exits in enumerate(doors)
        if len(exits) == 1 and tuple(exits[0][2:4]) == (4095, 256)
    }
    used = set()
    for origin, exits in enumerate(doors):
        for index, (_, _, room, warp, _) in enumerate(exits):
            if room not in rooms:
                continue
            if warp != 0:
                raise ValueError("Invalid shared room entrance")
            if room in used:
                zones.append(zones[room].copy())
                events.append(
                    dict(events[zones[room]["events"]], warps=[doors[room][0].copy()])
                )
                zones[-1]["events"] = len(events) - 1
                room = len(zones) - 1
                exits[index][2] = room
            used.add(room)
            events[zones[room]["events"]]["warps"][0][2:4] = [origin, index]


def convert_events(archive, data, lands, locations, first, trainers, pickups):
    from tools.vol3.sinnoh_scripts import LOCAL_DIALOGUE

    from tools.vol3 import sinnoh_party

    tram_stops = sinnoh_marsh.stations(data)
    vendors = data["vendors"]

    scenes = {
        sinnoh_marsh.ENTRANCE: partial(sinnoh_marsh.entrance, zone_base=ZONE_BASE),
        sinnoh_marsh.OBSERVATORY: sinnoh_marsh.observatory,
        BEDROOM: bedroom,
        sinnoh_eterna.CITY: sinnoh_eterna.city,
        sinnoh_eterna.HOUSE: sinnoh_eterna.collector,
        **solaceon.SCENES,
        canalave.GATE: canalave.gate,
        canalave.CITY: partial(canalave.city, trainers=trainers, zone_base=ZONE_BASE),
        canalave.IRON_ISLAND: partial(canalave.island, zone_base=ZONE_BASE),
        canalave.READING_ROOM: canalave.library,
        **{
            zone: partial(
                canalave.gym, trainers=trainers, level=level, zone_base=ZONE_BASE
            )
            for level, zone in enumerate(canalave.FLOORS)
        },
        celestic.TOWN: partial(celestic.town, trainers=trainers),
        celestic.GRANDPARENTS: celestic.grandparents,
        celestic.RUINS: partial(celestic.ruins, trainers=trainers),
        chase.ROUTE: chase.route,
        chase.HOTEL: chase.hotel,
        chase.RESTAURANT: partial(
            chase.restaurant, trainers=trainers, zone_base=ZONE_BASE
        ),
        chase.VALOR: partial(
            chase.lake, trainers=trainers, unlocked=canalave.VALOR, restored=sun.ARRIVAL
        ),
        veilstone.WAREHOUSE: veilstone.warehouse,
        veilstone.CITY: partial(veilstone.city, trainers=trainers, zone_base=ZONE_BASE),
        pastoria.COMBEE_HOUSE: pastoria.combee_house,
        pastoria.CITY: partial(pastoria.city, trainers=trainers),
        **dict.fromkeys(pastoria.LEVELS, partial(pastoria.gym, trainers=trainers)),
        veilstone.GAME_CORNER: partial(veilstone.game_corner, arrest=stark.ARREST),
        veilstone.GYM: partial(veilstone.gym, trainers=trainers),
        hearthome.GATE: partial(hearthome.gate, trainers=trainers),
        hearthome.ENTRANCE: hearthome.entrance,
        hearthome.CITY: hearthome.city,
        hearthome.HALL: hearthome.hall,
        hearthome.BEBE: hearthome.bebe,
        hearthome.FAN_CLUB: hearthome.fan_club,
        hearthome.GYM: partial(hearthome.gym, trainers=trainers),
        galactic.SHOP: galactic.shop,
        sinnoh_route207.ROUTE: sinnoh_route207.route,
        sinnoh_route207.CORONET: sinnoh_route207.coronet,
        galactic.NORTH_GATE: partial(galactic.cycling_gate, north=True),
        galactic.SOUTH_GATE: partial(galactic.cycling_gate, north=False),
        galactic.OFFICE: partial(galactic.office, trainers=trainers),
        **{
            level: partial(galactic.floor, level=level)
            for level in (galactic.LOBBY, galactic.SECOND, galactic.THIRD)
        },
        sinnoh_frontier.GATE: sinnoh_frontier.gate,
        ribbons.CLUB: partial(ribbons.club, base=ZONE_BASE),
        **{
            room: partial(ribbons.services, room=room)
            for room in (ribbons.MARKET, ribbons.JULIA, ribbons.FOOTSTEP, ribbons.SPA)
        },
        sinnoh_frontier.TOWER: sinnoh_frontier.tower,
        sinnoh_arcade.ARCADE: sinnoh_arcade.arcade,
        sinnoh_castle.CASTLE: sinnoh_castle.castle,
        sinnoh_factory.FACTORY: sinnoh_factory.factory,
        sinnoh_hall.HALL: sinnoh_hall.hall,
        sinnoh_frontier.PLAZA: partial(sinnoh_frontier.plaza, base=ZONE_BASE),
        sinnoh_frontier.VICTORY_ROAD: sinnoh_frontier.collector,
        sinnoh_forest.FOREST: partial(sinnoh_forest.forest, trainers=trainers),
        floaroma.FACTORY: partial(floaroma.factory, trainers=trainers),
        floaroma.TOWN: floaroma.town,
        floaroma.ROUTE: floaroma.route,
        floaroma.MEADOW: partial(
            floaroma.meadow, trainers=trainers, shop=vendors[floaroma.MEADOW]
        ),
        floaroma.WINDWORKS: partial(floaroma.windworks, trainers=trainers),
        JUBILIFE: partial(jubilife, trainers=trainers),
        SCHOOL: partial(school, trainers=trainers),
        oreburgh.GATE: oreburgh.gate,
        oreburgh.CITY: oreburgh.city,
        oreburgh.MINE: oreburgh.mine,
        oreburgh.MUSEUM: oreburgh.museum,
        oreburgh.ETERNA_GYM: partial(oreburgh.eterna_gym, trainers=trainers),
        oreburgh.GYM: partial(oreburgh.gym, trainers=trainers),
        ROUTE_203: partial(route203, trainers=trainers),
        SANDGEM: partial(sandgem, zone_base=ZONE_BASE),
        LAB: partial(lab, return_stage=distortion.ROWAN),
        DAWN_HOUSE: partial(dawn_house, data=data),
        ROUTE_202: catching_lesson,
        LAKEFRONT: partial(lakefront, zone_base=ZONE_BASE),
        LAKE_VERITY: lakes.verity,
        **{
            i: partial(
                hq.interior, index=i, trainers=trainers, restored=distortion.RETURN
            )
            for i in range(305, 311)
        },
        mountain.MURAL: mountain.mural,
        mountain.NORTH: partial(
            mountain.north, cleared=lakes.ACUITY, restored=distortion.RETURN
        ),
        mountain.TUNNEL: mountain.tunnel,
        mountain.PILLAR: partial(
            mountain.pillar, trainers=trainers, zone_base=ZONE_BASE
        ),
        mountain.RIFT: partial(mountain.rift, zone_base=ZONE_BASE),
        mountain.WORLD: partial(mountain.world, zone_base=ZONE_BASE),
        mountain.WORLD + 1: partial(mountain.islands, zone_base=ZONE_BASE),
        mountain.WORLD + 3: partial(mountain.abyss, zone_base=ZONE_BASE),
        distortion.BOULDERS: distortion.boulders,
        distortion.PITS: partial(distortion.pits, zone_base=ZONE_BASE),
        distortion.DEPTHS: partial(
            distortion.depths, zone_base=ZONE_BASE, trainers=trainers
        ),
        distortion.GIRATINA: partial(distortion.giratina, zone_base=ZONE_BASE),
        distortion.SPRING: distortion.spring,
        sinnoh_villa.ROOM: partial(
            sinnoh_villa.room, base=ZONE_BASE, layout=data["villa"]
        ),
        sinnoh_villa.RESORT: partial(sinnoh_villa.resort, base=ZONE_BASE),
        league.LOBBY: partial(league.lobby, trainers=trainers),
        **{
            room: partial(league.member, trainers=trainers, index=index, base=ZONE_BASE)
            for index, room in enumerate(league.MEMBERS)
        },
        league.CHAMPION: partial(league.champion, trainers=trainers, base=ZONE_BASE),
        league.CORRIDOR: league.corridor,
        league.HALL: partial(league.hall, base=ZONE_BASE),
        sun.CITY: sun.city,
        sun.DECK: sun.deck,
        **dict.fromkeys(sun.ROOMS[0], sun.lobby),
        **dict.fromkeys(sun.ROOMS[2], partial(sun.gym, trainers=trainers)),
        hq.HALL: hq.hall,
        hq.CHAMBER: partial(hq.chamber, trainers=trainers),
        **{
            room: partial(escorts.install, room=room, trainers=trainers)
            for room in escorts.PARTNERS
        },
        special.HALL: special.hall,
        special.ROUTE_221: special.park_entrance,
        special.DEVELOPER: special.developer,
        special.LEVEL_HOUSE: special.level_house,
        special.OFFICE: special.backlot,
        special.BEDROOMS: special.mansion_beds,
        celestic.ROUTE_218: celestic.rehearsal,
        special.MANSION: partial(special.mansion, trainers=trainers),
        special.BERRY_HOUSE: partial(
            special.berry_house, shop=vendors[special.BERRY_HOUSE]
        ),
        **{
            room: partial(sinnoh_shops.food_counter, room=room, shop=vendors[room])
            for room in (sinnoh_shops.MILK, sinnoh_shops.COOKIE)
        },
        special.PAL_PARK: partial(special.oak, park=True),
        sinnoh_pal_park.GROUNDS: sinnoh_pal_park.grounds,
        special.OAK_HOUSE: partial(special.oak, park=False),
        **{room: partial(special.rift, room=room) for room, _, _ in special.ORB_ROOMS},
        **{room: partial(ruins.chamber, room=room) for room in ruins.CHAMBERS},
        **{
            room: partial(turnback.cave, room=room, base=ZONE_BASE)
            for room in turnback.MAZE
        },
        turnback.WORLD: partial(turnback.world, base=ZONE_BASE),
        shaymin.ROUTE: partial(shaymin.field, base=ZONE_BASE),
        shaymin.PARADISE: shaymin.paradise,
        ruins.TEMPLE: ruins.temple,
        ruins.IRON_CHAMBER: ruins.diancie,
        rotom.TV: rotom.television,
        rotom.ROOM: rotom.room,
        moon.HOUSE: moon.house,
        moon.INN: partial(moon.inn, base=ZONE_BASE),
        moon.CLEARING: moon.clearing,
        moon.DARKRAI: partial(moon.darkrai, base=ZONE_BASE),
        moon.FULLMOON: partial(moon.shore, base=ZONE_BASE, dream=False),
        moon.NEWMOON: partial(moon.shore, base=ZONE_BASE, dream=True),
        stark.ROUTE: stark.route,
        stark.OUTSIDE: stark.exterior,
        stark.FOYER: partial(stark.foyer, trainers=trainers, base=ZONE_BASE),
        stark.CAVE: partial(stark.cave, trainers=trainers),
        stark.CHAMBER: partial(stark.chamber, base=ZONE_BASE),
        stark.SURVIVAL: partial(stark.survival, trainers=trainers),
        stark.CLUB: partial(stark.club, trainers=trainers),
        sinnoh_frontier.SNOWPOINT: partial(
            sinnoh_frontier.port, base=ZONE_BASE, trainers=trainers, outward=True
        ),
        sinnoh_frontier.FIGHT_AREA: partial(
            sinnoh_frontier.port, base=ZONE_BASE, trainers=trainers, outward=False
        ),
        snowpoint.LODGE: snowpoint.lodge,
        snowpoint.SOUTH_HOUSE: partial(snowpoint.cabin, north=False),
        snowpoint.NORTH_HOUSE: partial(snowpoint.cabin, north=True),
        snowpoint.ROUTE: snowpoint.route,
        snowpoint.FRONT: snowpoint.front,
        snowpoint.CENTER: snowpoint.center,
        snowpoint.LAKE: snowpoint.lake,
        lakes.RAID: partial(lakes.verity, trainers=trainers),
        lakes.CAVERN: partial(lakes.cavern, trainers=trainers, restored=sun.ARRIVAL),
        lakes.VERITY_CAVERN: partial(lakes.release, restored=sun.ARRIVAL),
        lakes.ACUITY_CAVERN: partial(lakes.cavern, restored=sun.ARRIVAL),
        DOWNSTAIRS: downstairs,
        TWINLEAF: town,
        RIVAL_HOME: rival_home,
        RIVAL_ROOM: rival_room,
        ROUTE_201: partial(route201, trainers=trainers, zone_base=ZONE_BASE),
    }
    gym_entrances = (
        (oreburgh.GYM,),
        (oreburgh.ETERNA_GYM,),
        (hearthome.ENTRANCE,),
        (veilstone.GYM,),
        tuple(pastoria.LEVELS),
        (canalave.GYM,),
        (snowpoint.GYM,),
        sun.ROOMS[0],
    )
    plaques = {
        room: (stage, line)
        for rooms, stage, line in zip(
            gym_entrances,
            VOL3_SINNOH_BADGE_STAGES,
            (8, 15, 5, 8, 8, 8, 8, 2),
            strict=True,
        )
        for room in rooms
    }
    zones = data["zones"]
    warps = [data["events"][v["events"]]["warps"] for v in zones]
    elevators = sinnoh_elevators.cabins(zones, warps)
    entities, scripts, texts = [], [], []
    skipped = Counter()
    conversations = battles = scenery_count = pickup_count = rock_count = tree_count = 0
    disabled = []
    walls = sinnoh_climb.walls(archive, data)
    climb_count = 0
    missing = {
        (e["area"], e["index"]) for e in data["missing_bindings"] if e["kind"] == "land"
    }
    blocked = {
        i
        for i, v in enumerate(zones)
        if any((v["area"], k) in missing for k in locations[v["matrix"]][2])
    }

    def terrain_tile(zone, x, z):
        w, h, _, ids = locations[zone["matrix"]]
        if not (0 <= x < 32 * w and 0 <= z < 32 * h):
            return None
        idx = ids[z // 32 * w + x // 32]
        if idx == VOID:
            return None
        grid = top_terrain(lands[idx - first])
        return maps.decode_bw2_sec1_tile(grid, x % 32, z % 32)

    def walkable_tile(zone, x, z):
        tile = terrain_tile(zone, x, z)
        return None if tile is None or tile["blocked"] else tile

    def walkable_height(zone, x, z):
        tile = walkable_tile(zone, x, z)
        return None if tile is None else tile["y_world"]

    hidden_count = 0
    hidden_table = []
    trees = data["tree_locations"]
    routes = grotto.entrances(archive, data, walkable_height)
    for i, zone in enumerate(zones):
        w, h, chunks, ids = locations[zone["matrix"]]
        body = []
        for j, (x, z, dest, warp, _) in enumerate(warps[i]):
            if not (0 <= x < 32 * w and 0 <= z < 32 * h):
                raise ValueError(f"Off-map warp {i}/{j}")
            cell = z // 32 * w + x // 32
            k = chunks[cell]
            behavior = archive.read(f"permissions/{k}.per")[2 * (z % 32 * 32 + x % 32)]
            grid = top_terrain(lands[ids[cell] - first])
            y = maps.decode_bw2_sec1_tile(grid, x % 32, z % 32)["y_world"]
            if i == grotto.CLEARING and (x, z, dest, warp) == (15, 27, 4095, 256):
                continue
            if (dest, warp) == (4095, 256) or dest in blocked:
                disabled.append((i, j, dest, warp))
                target = warp = EMPTY
            elif dest >= len(zones) or warp >= len(warps[dest]):
                raise ValueError(f"Invalid warp {i}/{j} to {dest}/{warp}")
            else:
                if i in elevators and elevators[i][0] == sinnoh_elevators.LIGHTHOUSE:
                    _, rooms, current = elevators[i]
                    dest, warp = warps[rooms[1 - current]][0][2:4]
                if i in hearthome.CLUE_ROOMS and j > 1:
                    dest, warp = 88, 1
                if i in sun.STATES and j == 0 and dest in (154, 155):
                    dest = sun.ROOMS[dest - 154][2 if dest == 154 else 1]
                target = ZONE_BASE + dest
            body.append(warp_entity(x, z, target, warp, behavior, y))

        floor = partial(walkable_height, zone)
        objects = data["events"][zone["events"]]["objects"]
        if i == moon.CLEARING:
            objects = [o for o in objects if o[5] != 7092]
        balls = [o for o in objects if o[1] == 87 and o[5] in pickups]
        actors, script, text, count, scenery = compile_zone(
            archive,
            zone,
            [
                o
                for o in objects
                if (o[1], o[5]) not in ((85, 10001), (84, 10002))
                and not (i == hq.LOBBY and o[0] in (0, 1, 7, 8, 9))
                and i != special.BERRY_HOUSE
                and i != DAWN_HOUSE
                and i != 2  # Legacy tunnel saves return directly to the surface.
                and i not in elevators
                and not (
                    i == sinnoh_ironworks.IRONWORKS and o[0] == sinnoh_ironworks.FUEGO
                )
                and o not in balls
                and not (i in GIFTS and o[0] == GIFTS[i][0])
                and not (i == sinnoh_eterna.CITY and o[0] in (12, 30, 31))
                and not (i == celestic.GRANDPARENTS and o[0] in (0, 1, 3))
                and not (i == oreburgh.MUSEUM and o[0] == 3)
                and not (i == sinnoh_eterna.HOUSE and o[0] == 2)
                and not (i == ruins.TEMPLE and o[0] == 0)
                and not (i == chase.VALOR and o[0] == 9)
                and not (i == sinnoh_frontier.SNOWPOINT and o[0] in (6, 8))
                and not (i == shaymin.ROUTE and o[0] in (3, 16, 21))
                and not (i == shaymin.PARADISE and o[0] == 0)
                and not (i == floaroma.TOWN and o[0] == 3)
                and i
                not in (
                    rotom.ROOM,
                    turnback.SANCTUM,
                    hearthome.BEBE,
                    special.LEVEL_HOUSE,
                    special.DEVELOPER,
                    snowpoint.LODGE,
                    snowpoint.SOUTH_HOUSE,
                    snowpoint.NORTH_HOUSE,
                    solaceon.RUINS_HIKER,
                    solaceon.LOST_TOWER,
                    pastoria.COMBEE_HOUSE,
                )
                and not (i == special.OFFICE and o[0] in (1, 2, 3))
                and not (i == galactic.LOBBY and o[0] == 6)
                and not (
                    i
                    in (
                        moon.HOUSE,
                        moon.FULLMOON,
                        moon.NEWMOON,
                        moon.CLEARING,
                        moon.DARKRAI,
                        moon.INN,
                    )
                    and o[0] in (0, 1)
                )
                and not (i == hearthome.ENTRANCE and o[0] == 0)
                and not (
                    i in (sinnoh_frontier.SNOWPOINT, sinnoh_frontier.FIGHT_AREA)
                    and o[1] == 91
                )
                and not (i == sinnoh_frontier.FIGHT_AREA and o[0] in (6, 18))
                and not (i == sinnoh_marsh.ENTRANCE and o[0] in (0, 1))
                and not (i == galactic.SHOP and o[0] == 1)
                and not (i == solaceon.ROUTE_218_GATE and o[0] == 1)
            ],
            floor,
            skipped,
            trainers,
            ()
            if i in elevators
            or i
            in (
                special.OFFICE,
                BEDROOM,
                rotom.TV,
                rotom.ROOM,
                *turnback.MAZE,
                *ruins.CHAMBERS,
            )
            else data["events"][zone["events"]]["background"],
            actor_ids=data["actors"],
            shops=data["counters"],
            trainer_flags={655: hq.LOCAL_FLAG}
            if i in mountain.ASCENT
            else {567: hq.LOCAL_FLAG}
            if 305 <= i <= 310
            else {448: lakes.LOCAL_FLAG}
            if i == lakes.RAID
            else {0: lakes.LOCAL_FLAG}
            if i == lakes.DRAINED
            else {421: floaroma.LOCAL_FLAG}
            if i == floaroma.FACTORY
            else {509: galactic.LOCAL_FLAG}
            if galactic.LOBBY <= i <= galactic.THIRD
            else None,
        )
        scenery_count += len(scenery)
        conversations += len(actors) - count
        battles += count
        table = dict(
            bgs=scenery, npcs=actors, warps=body, triggers=[], trailer=bytes(4)
        )
        if i == sinnoh_amity.ZONE:
            script, text = sinnoh_amity.install(
                archive,
                zone,
                data["events"][zone["events"]],
                script,
                text,
                table,
                floor,
                ZONE_BASE,
            )
        if i == sinnoh_ironworks.IRONWORKS:
            script, text = sinnoh_ironworks.install(
                archive,
                zone,
                data["events"][zone["events"]],
                script,
                text,
                table,
                floor,
                locations[zone["matrix"]],
            )
        if i in elevators:
            script, text = sinnoh_elevators.controls(
                archive,
                zone,
                data["events"][zone["events"]],
                script,
                text,
                table,
                ZONE_BASE,
                *elevators[i],
            )
        script = ruins.entrance(script, table, warps[i])
        if i in hearthome.CLUE_ROOMS:
            script = hearthome.puzzle(script, table, i, data["clues"])
        if i in league.LIFTS:
            script = league.lift(script, table, i, ZONE_BASE)
        if i in sun.STATES:
            script = sun.switches(
                script, table, data["events"][zone["events"]], floor, i, ZONE_BASE
            )
        if i in pastoria.LEVELS:
            script = pastoria.switches(
                script, table, data["events"][zone["events"]], floor, i, ZONE_BASE
            )
        if sinnoh_marsh.FIRST <= i < sinnoh_marsh.FIRST + 6:
            script, text = sinnoh_marsh.tram(
                script, text, table, ZONE_BASE, tram_stops, i - sinnoh_marsh.FIRST
            )
        if i in sinnoh_party.FREE_TUTORS or i in sinnoh_party.SHARD_TUTORS:
            script, text = sinnoh_party.tutors(
                archive,
                zone,
                data["events"][zone["events"]],
                script,
                text,
                table,
                room=i,
            )
        if i in scenes:
            script, text = scenes[i](
                archive, zone, data["events"][zone["events"]], script, text, table
            )
        if i in (hearthome.HALL, poffins.HOUSE, poffins.SHOP):
            script, text = poffins.install(
                archive,
                zone,
                data["events"][zone["events"]],
                script,
                text,
                table,
                room=i,
            )
        if i in plaques:
            script, text = oreburgh.gym_plaques(
                archive,
                zone,
                data["events"][zone["events"]],
                script,
                text,
                table,
                floor,
                *plaques[i],
                rival_stage=league.GUARD if i in sun.ROOMS[0] else None,
            )
            scenery_count += 2
        if i == floaroma.TOWN:
            script, text = shaymin.beauty(
                archive, zone, data["events"][zone["events"]], script, text, table
            )
        if i in (mountain.PILLAR, special.DIALGA, special.PALKIA):
            script, text = special.flute(script, text, table, ZONE_BASE)
        if zone["matrix"] == 122:
            script, text = special.deliveries(
                data["events"][zone["events"]], script, text, table
            )
        if i in (mountain.PILLAR, mountain.RIFT, special.DIALGA, special.PALKIA):
            script, text = sinnoh_travel.summit(script, text, table)
        if zone["matrix"] == 116 or i == league.LOBBY:
            position = (8, 0) if i == league.LOBBY else (12, 3)
            script, text = sinnoh_travel.center_pc(script, text, table, position)
            scenery_count += 1
        if i == LAKEFRONT:
            script = lakes.entrances(script, table, data["events"][zone["events"]])
        if i == 215:
            script = mountain.stairs(script, table, data["events"][zone["events"]])
        elif i in mountain.ASCENT:
            script = mountain.visibility(script, table, [(hq.FREE, distortion.RETURN)])
        if i == snowpoint.GYM:
            script, text = snowpoint.gym(
                archive,
                zone,
                data["events"][zone["events"]],
                script,
                text,
                table,
                trainers=trainers,
                floor=floor,
            )
        if i == lakes.DRAINED:
            script, text = lakes.drained(
                archive,
                zone,
                data["events"][zone["events"]],
                script,
                text,
                table,
                floor=floor,
            )
        script, text = oreburgh.strength_rocks(
            data["events"][zone["events"]], floor, table, script, text, canalave.MINE
        )
        if i != oreburgh.MINE:
            before = len(table["npcs"])
            script, text = oreburgh.field_obstacles(
                data["events"][zone["events"]], floor, table, script, text, trees=False
            )
            rock_count += len(table["npcs"]) - before
        before = len(table["npcs"])
        script, text = oreburgh.field_obstacles(
            data["events"][zone["events"]], floor, table, script, text, trees=True
        )
        tree_count += len(table["npcs"]) - before
        if i in GIFTS:
            script, text = npc_gift(
                archive,
                zone,
                data["events"][zone["events"]],
                i,
                floor,
                table,
                script,
                text,
                data["gift_names"],
                data["gift_articles"],
            )
        if balls:
            script, text, placed = place_items(
                archive, balls, pickups, table, floor, script, text, skipped
            )
            pickup_count += placed
        if i in (mountain.WORLD + 2, mountain.HIGH_ISLANDS):
            script, text = mountain.upper(
                archive,
                zone,
                script,
                text,
                table,
                zone_base=ZONE_BASE,
                floor=floor,
                high=i == mountain.HIGH_ISLANDS,
            )
        if 576 <= i <= 580:
            script = distortion.connect(i, script, table, ZONE_BASE)
        if mountain.WORLD <= i <= 583 or i == mountain.HIGH_ISLANDS:
            script = mountain.gaps(
                archive, locations[zone["matrix"]], script, table, floor, ZONE_BASE + i
            )
        layout = walls.get(zone["matrix"])
        if layout and layout[2]:
            script, text, added = sinnoh_climb.install(
                script, text, table, floor, i, layout, ZONE_BASE
            )
            climb_count += added
        script, text = grotto.install(
            i, routes, script, text, table, ZONE_BASE, data["grotto_items"]
        )
        script, text, placed = place_hidden(
            archive,
            data["events"][zone["events"]]["background"],
            data["hidden_items"],
            table,
            floor,
            script,
            text,
            out=hidden_table,
            zone_id=ZONE_BASE + i,
            outdoors=zone["matrix"] == 0,
        )
        hidden_count += placed
        if i in (29, 306, 571):
            script, text = special.notebooks(
                archive, zone, objects, script, text, table, room=i
            )
        plots = [o for o in objects if o[5] == 2800]
        if plots:
            script, text = place_berries(data, plots, table, floor, script, text)
        if i in trees:
            script, text = sinnoh_honey.install(archive, trees[i], table, script, text)
        if i in LOCAL_DIALOGUE:
            text = patch_gen5_dialogue_table(text, LOCAL_DIALOGUE[i])
        script, text = special.signposts(
            archive,
            zone,
            objects,
            script,
            text,
            table,
            lambda x, z: round(terrain_tile(zone, x, z)["y_world"]),
        )
        script, text = sinnoh_extra_actors.install(
            archive, i, zone, objects, table, floor, script, text, data
        )
        if i in sinnoh_route207.MUD_SLOPES:
            script = sinnoh_route207.slopes(i, script, table)
        scripts.extend((script, bytes(4)))
        texts.append(text)
        if len(table["npcs"]) >= SCENE_ACTOR_BASE:
            raise ValueError(f"Static actors overlap temporary IDs in Sinnoh zone {i}")
        packed = build_entity_table(table)
        if len(packed) > 4 + 0x880:
            raise ValueError(f"Sinnoh zone {i} exceeds the field entity buffer")
        entities.append(packed)

    # The trilogy checks arrivals before the Sinnoh maps are appended.
    landings = 0
    for target, x, z in sorted(pak.SCRIPT_LANDINGS):
        index = target - ZONE_BASE
        if 0 <= index < len(zones):
            tile = walkable_tile(zones[index], x, z)
            surf = (
                index == distortion.BOULDERS and (x, z) == distortion.WATERFALL_LANDING
            )
            if tile is None or bool(tile["tile_flags"] & maps.BW2_FLAG_WATER) != surf:
                raise ValueError(
                    f"Invalid Sinnoh script landing in zone {index} at ({x}, {z})"
                )
            landings += 1
    return (
        entities,
        scripts,
        texts,
        dict(
            disabled_warps=disabled,
            script_landings=landings,
            climb_endpoints=climb_count,
            breakable_rocks=rock_count,
            cut_trees=tree_count,
            field_pickups=pickup_count,
            hidden_pickups=hidden_count,
            hidden_table=b"".join(hidden_table),
            conversations=conversations,
            scenery_interactions=scenery_count,
            trainer_battles=battles,
            skipped_objects=dict(skipped),
        ),
    )


def camera_bounds(permissions, warps, *, vertical_margin=36):
    # Unused space beyond the walls can also be marked walkable. Start at
    # each entrance so it cannot pull the camera away from the room.
    pending = [(x, z) for x, z, *_ in warps]
    floor = set()
    while pending:
        x, z = pending.pop()
        if (x, z) in floor or not (0 <= x < 32 and 0 <= z < 32):
            continue
        if permissions[2 * (32 * z + x) + 1] & 128:
            continue
        floor.add((x, z))
        pending.extend(((x - 1, z), (x + 1, z), (x, z - 1), (x, z + 1)))
    if not floor:
        return None

    def limits(values, margin):
        low, high = min(values) * 16 + 8, max(values) * 16 + 8
        middle = (low + high) // 2
        return min(middle, low + margin), max(middle, high - margin)

    xs, zs = zip(*floor)
    return struct.pack("<7i", 1, 1, 0, *limits(xs, 72), *limits(zs, vertical_margin))


def room_light_table(template, payload):
    if len(template) != 15 * 52 or len(payload) != 44:
        raise ValueError("Unexpected field lighting record size")
    result = bytearray(template)
    for offset in range(0, len(result), 52):
        result[offset + 4 : offset + 48] = payload
    return bytes(result)


# Native battle_bgs.h values. The five-bit field is independent of the
# transition effect below it and traversal flags above it.
def battle_background(index, kind, place):
    league = {177: 11, 179: 12, 181: 13, 183: 14, 185: 16}
    if index in league:
        return league[index]
    if index == celestic.RUINS:
        return 8
    if place == "Distortion World":
        return 15
    if kind == 4:
        return 9
    if place in {"Eterna Forest", "Hidden Grotto", "Trophy Garden"}:
        return 6
    if place in {"Solaceon Ruins", "Snowpoint Temple", "Turnback Cave"}:
        return 8
    if place in {"Old Chateau", "Lost Tower"}:
        return 17
    if place in {"Mt. Coronet", "Stark Mountain", "Spear Pillar"}:
        return 4 if kind == 3 else 7
    if place in {"Oreburgh Mine", "Iron Island"}:
        return 5
    if place == "Route 228":
        return 10
    if kind == 1:
        return 3 if place.endswith(" Town") else 2
    if kind == 3 and not place.startswith("Lake ") and not place.endswith(" Island"):
        return 4
    return 1


# Platinum's heavy snow and blizzard share Black 2's blowing snow effect.
# Snowpoint's ten special dates use diamond dust.
FIELD_WEATHER = {
    0: 0,
    1: 0,
    2: 2,
    3: 7,
    4: 6,
    5: 1,
    6: 4,
    7: 4,
    10: 3,
    11: 8,
    14: 9,
    15: 9,
}


def install_weather(rom, zones, daily, encounter_calendar):
    # Darkness and Flash are field permissions in Black 2, independent of weather.
    (flash,) = pak.load_narc(rom, "a/1/4/9")
    if any(zone >= ZONE_BASE for zone, _ in struct.iter_unpack("<HH", flash)):
        raise ValueError("Sinnoh Flash zones already installed")
    dark = [
        (ZONE_BASE + i, hearthome.GYM_FLASH if i in hearthome.CLUE_ROOMS else 1)
        for i, zone in enumerate(zones)
        if zone["weather"] == 16 or i in hearthome.CLUE_ROOMS
    ]
    if len(flash) // 4 + len(dark) > 255:
        raise ValueError("Flash table exceeds native zone count")
    pak.save_narc(
        rom, "a/1/4/9", [flash + b"".join(struct.pack("<HH", *row) for row in dark)]
    )

    path = "a/0/9/6"
    days, records = map(bytearray, pak.load_narc(rom, path))
    if len(daily) != 366 * 5 or len(records) != 98 or records[:2] != b"\x18\x00":
        raise ValueError("Unexpected Sinnoh or Unova weather calendar")
    seasonal = {
        zone["weather"]: i for i, zone in enumerate(zones) if zone["weather"] >= 32
    }
    if (
        set(seasonal) != set(range(32, 37))
        or sum(z["weather"] >= 32 for z in zones) != 5
    ):
        raise ValueError("Unexpected Sinnoh calendar zones")
    for source, index in seasonal.items():
        records.extend(struct.pack("<HH", ZONE_BASE + index, len(days)))
        days.extend(FIELD_WEATHER[w] for w in daily[source - 32 :: 5])
    struct.pack_into("<H", records, 0, (len(records) - 2) // 4)
    pak.save_narc(rom, path, [bytes(days), bytes(records), encounter_calendar])


def _overlay_sinnoh_wild_table(base_blob: bytes, spec: dict) -> bytes:
    """Apply Vol. III Sinnoh curated slots onto a Platinum Reforged wild encounter record.

    Preserves base encounter rates and any Platinum Old/Good Rod extension beyond byte 232.
    """
    buf = bytearray(base_blob)
    if len(buf) < 232:
        return base_blob

    def write_group(slots, offset, count):
        if not slots or len(slots) != count:
            return
        for idx, s in enumerate(slots):
            packed = int(s["species"]) | (int(s.get("form", 0)) << 11)
            struct.pack_into("<HBB", buf, offset + 4 * idx, packed, int(s["min_lv"]), int(s["max_lv"]))

    gr = spec.get("grass_slots")
    if gr and buf[0]:
        write_group(gr, 8, 12)
        buf[56:104] = buf[8:56]
        buf[104:152] = buf[8:56]
    sf = spec.get("surf_slots")
    if sf and buf[3]:
        write_group(sf, 152, 5)
    rd = spec.get("super_rod_slots")
    if rd and buf[5]:
        write_group(rd, 192, 5)
    return bytes(buf)


def _apply_vol3_sinnoh_encounters(data: dict, wild_tables: list[bytes]) -> int:
    """Overlay data/vol3/sinnoh_encounters.json onto Platinum Reforged wild tables by place name."""
    spec_path = Path(__file__).resolve().parents[2] / "data" / "vol3" / "sinnoh_encounters.json"
    if not spec_path.is_file():
        return 0
    doc = json.loads(spec_path.read_text(encoding="utf-8"))
    by_norm = {}
    for route in doc.get("routes", []):
        nm = str(route["name"])
        base_nm = nm.split(" (")[0].strip().lower()
        by_norm.setdefault(nm.lower(), route)
        by_norm.setdefault(base_nm, route)
    places = data.get("places", [])
    patched_eids = set()
    for zone in data.get("zones", []):
        wid = zone.get("wild", EMPTY)
        if wid == EMPTY or wid >= len(wild_tables) or wid in patched_eids:
            continue
        lbl = zone.get("label", 0)
        place = str(places[lbl]).strip().lower() if lbl < len(places) else ""
        spec = by_norm.get(place) or by_norm.get(place.replace("é", "e"))
        if spec is not None:
            wild_tables[wid] = _overlay_sinnoh_wild_table(wild_tables[wid], spec)
            patched_eids.add(wid)
    return len(patched_eids)


def _load_vol3_sinnoh_special_pools(default_honey, default_garden):
    spec_path = Path(__file__).resolve().parents[2] / "data" / "vol3" / "sinnoh_encounters.json"
    if not spec_path.is_file():
        return default_honey, default_garden
    doc = json.loads(spec_path.read_text(encoding="utf-8"))
    h = tuple(int(r["species"]) for r in doc.get("honey_trees", []))
    g = tuple(int(r["species"]) for r in doc.get("trophy_garden", []))
    return (h if len(h) == 18 else default_honey), (g if len(g) == 16 else default_garden)


def add_sinnoh(rom, archive_path=OUTPUT):
    def extend(path, additions):
        files = pak.load_narc(rom, path)
        first = len(files)
        files.extend(additions)
        pak.save_narc(rom, path, files)
        return first

    headers = bytearray(pak.load_narc(rom, "a/0/1/2")[0])
    # Keep Sinnoh save locations stable when the optional Kanto ROM is absent.
    kanto = len(headers) != VOL3_KANTO_ZONE_BASE * pak.ZONE_STRUCT.size
    if not kanto:
        headers.extend(headers[: pak.ZONE_STRUCT.size] * VOL3_KANTO_ZONE_COUNT)
    if len(headers) != ZONE_BASE * pak.ZONE_STRUCT.size:
        raise ValueError("Unexpected zone count before Sinnoh")
    with ZipFile(archive_path) as archive:
        data = json.loads(archive.read("manifest.json"))
        if (
            data["schema"] != SCHEMA
            or data["source_sha256"] != SOURCE_SHA256
            or data["upstream_commit"] != UPSTREAM["commit"]
        ):
            raise ValueError("Reimport the pinned Reforged ROM")
        if (
            extend("a/2/0/2", (archive.read(f"selector/{i}.bin") for i in range(10)))
            != 48
        ):
            raise ValueError("Unexpected starter selector archive layout")

        from tools.vol3 import sinnoh_badge_case

        sinnoh_town_map.install(rom, archive, ZONE_BASE, kanto=kanto)
        sdat_fid = rom.filenames.idOf("swan_sound_data.sdat")
        merged_sdat, pt_bgm_map, pt_tracks = pak.merge_bgm_into_sdat(
            archive.read("sound/pl_sound_data.sdat"),
            rom.files[sdat_fid],
            platinum=True,
        )
        rom.files[sdat_fid] = merged_sdat
        honey = struct.unpack("<18I", archive.read("wild/honey.bin"))
        garden = struct.unpack("<16I", archive.read("wild/garden.bin"))
        honey, garden = _load_vol3_sinnoh_special_pools(honey, garden)
        install_weather(
            rom,
            data["zones"],
            archive.read("weather.bin"),
            archive.read("wild/calendar.bin"),
        )
        install_actors(rom, archive, data["actors"])
        effects = [
            archive.read(f"sinjoh/{i}.bin") for _, members in SINJOH_EFFECTS for i in members
        ]
        if extend("a/0/7/4", effects) != 195:
            raise ValueError("Unexpected first Sinjoh field effect")
        trainers = add_trainers(rom, archive, data)
        card = pak.load_narc(rom, "a/0/3/9")
        tr_art = pak.load_narc(rom, "a/0/7/1")
        pak.save_narc(
            rom,
            "a/0/3/9",
            card + sinnoh_badge_case.build_sinnoh_badge_case(card, tr_art, archive),
        )
        sinnoh_frontier.install_rosters(rom, archive, pak)
        existing = pak.load_narc(rom, "a/0/0/8")
        data["tree_locations"] = sinnoh_honey.locations(archive, data)
        lands, matrices, locations = convert_field(archive, data, len(existing))
        bind_return_rooms(data)
        sinnoh_marsh.park_tram(data, locations, lands, len(existing))
        pastoria.water_maps(archive, data, lands, matrices, locations, len(existing))
        canalave.floor_maps(archive, data, lands, matrices, locations, len(existing))
        mountain.split_islands(data, lands, matrices, locations, len(existing))
        sun.gear_maps(data, lands, matrices, locations, len(existing))
        from tools.vol3 import sinnoh_boxing

        sinnoh_boxing.install(archive, data, lands, locations, len(existing))
        ruins_floors = ruins.install_floors(
            archive, data, lands, locations, len(existing)
        )
        hearthome.add_clues(data, lands, locations, len(existing))
        sinnoh_villa.furnish(data, lands, locations, len(existing))
        resources = sinnoh_backgrounds.install(rom, archive, data)
        system = pak.load_narc(rom, "a/0/0/2")
        from tools.vol3.sinnoh_defog import install as install_defog

        galactic.install_pass(system)
        if struct.unpack_from("<H", system[101], 2)[0] != 29:
            raise ValueError("Unexpected name entry message bank")
        system[101] = patch_gen5_dialogue_table(
            system[101],
            {29: "Who would you like to thank?\nB on an empty line cancels."},
        )
        sinnoh_marsh.safari_messages(system)
        install_defog(rom, archive, system, pak)
        # These dormant BW2 items have a key-item pocket but no "important"
        # bit. Keep them out of the Bag's Give and Trash menus.
        items = pak.load_narc(rom, "a/0/2/4")
        for item in (
            galactic.CYCLING_PASS,
            solaceon.OLD_ROD,
            solaceon.GOOD_ROD,
            hearthome.POFFIN_CASE,
        ):
            row = bytearray(items[item])
            row[8] |= 0x20
            # The Bag queries ITEM_PARAM_EVOLVE before field use. For value
            # items that returns the rod index, so 1 opens the party instead.
            if item == solaceon.GOOD_ROD:
                row[16] = 0
            items[item] = bytes(row)
        pak.save_narc(rom, "a/0/2/4", items)
        sinnoh_trades.install(rom, archive, system)
        data["counters"] = sinnoh_shops.install(rom, data, archive, system)
        pickups = field_items(archive, data, system)
        data["hidden_items"] = hidden_items(archive, system)
        records = list(grotto.rewards(archive.read("grotto.bin")))
        if extend("a/2/7/3", records) != 20:
            raise ValueError("Unexpected Unova grotto archive")
        from tools.vol2.vol2_lib import decode_gen5_text

        names = decode_gen5_text(system[481])
        data["gift_names"] = decode_gen5_text(system[64])
        data["gift_articles"] = names
        data["grotto_items"] = {
            item: names[item]
            for row in records
            for item in struct.unpack_from("<32H", row, 44)
        }
        entities, scripts, texts, stats = convert_events(
            archive, data, lands, locations, len(existing), trainers, pickups
        )
        stats["battle_resources"] = resources
        matrix_base = len(pak.load_narc(rom, "a/0/0/9"))
        replacements = pak.load_narc(rom, "a/0/1/0")
        records = bytearray(replacements[0])
        width, _, chunks, ids = locations[0]
        for x, z, old in ((28, 15, 115), (27, 16, 116), (28, 16, 117), (27, 17, 118)):
            cell = z * width + x
            if (
                chunks[cell] != old
                or ids.count(ids[cell]) != 1
                or data["matrices"][0]["heights"][cell]
            ):
                raise ValueError("Unexpected Route 224 matrix for Oak's Letter")
            opened = old + 4
            records.extend(
                struct.pack(
                    "<HBB6H",
                    matrix_base,
                    0,
                    13,
                    ids[cell],
                    len(existing) + len(lands),
                    0,
                    0,
                    0,
                    0,
                )
            )
            lands.append(
                field_chunk(
                    archive.read(f"land/{opened}.wb"),
                    archive.read(f"permissions/{opened}.per"),
                    0,
                    False,
                )
            )
        # The 3DS camera can see into the next row from the closed shore.
        # Use a private copy of the adjoining ocean until the path opens.
        shore = 14 * width + 28
        if chunks[shore : shore + 2] != [131, 814]:
            raise ValueError("Unexpected Seabreak shoreline")
        sea = len(existing) + len(lands)
        lands.append(lands[ids[shore + 1] - len(existing)])
        ocean = bytearray(matrices[0])
        struct.pack_into("<I", ocean, 8 + 4 * shore, sea)
        matrices[0] = bytes(ocean)
        records.extend(
            struct.pack("<HBB6H", matrix_base, 0, 13, sea, ids[shore], 0, 0, 0, 0)
        )
        matrix = data["zones"][distortion.GIRATINA]["matrix"]
        _, _, chunks, ids = locations[matrix]
        if chunks != [630]:
            raise ValueError("Unexpected Giratina room layout")
        original = ids[0] - len(existing)
        model, grid, props = maps.unpack_bw2_wb_chunk(lands[original])
        actors = maps.unpack_bw2_props(props)
        closed = [
            actor
            for actor in actors
            if actor["resource_id"] != data["dw_effects"]["portal"]
        ]
        if len(closed) + 1 != len(actors):
            raise ValueError("Missing Giratina portal model")
        records.extend(
            struct.pack(
                "<HBB6H",
                matrix_base + matrix,
                0,
                14,
                ids[0],
                len(existing) + len(lands),
                0,
                0,
                0,
                0,
            )
        )
        # Stop at the interaction tile before the camera moves beyond the arena.
        portal_grid = bytearray(grid)
        struct.pack_into("<I", portal_grid, 8 + (16 * 32 + 15) * 8, 0x00810001)
        lands.append(
            maps.pack_bw2_wb_chunk(
                model, bytes(portal_grid), props, strip_embedded_tex=False
            )
        )
        lands[original] = maps.pack_bw2_wb_chunk(
            model, grid, maps.pack_bw2_props(closed), strip_embedded_tex=False
        )
        extend("a/0/0/9", matrices)
        replacements[0] = bytes(records)
        pak.save_narc(rom, "a/0/1/0", replacements)
        pak.save_narc(rom, "a/0/0/8", existing + lands)
        sinnoh_travel.sinjoh(rom, headers, ZONE_BASE, pak)
        entity_base = extend("a/1/2/6", entities)
        # Longer wild records are interpreted as seasonal tables by EncounterData_Load.
        sinnoh_wild = [archive.read(f"wild/{i}.bin") for i in range(183)]
        _apply_vol3_sinnoh_encounters(data, sinnoh_wild)
        wild = [archive.read("wild/source/safari.bin")]
        wild.extend(sinnoh_wild)
        wild_base = extend("a/1/2/7", wild) + 1
        tex_base = extend(
            "a/0/1/4", (archive.read(f"terrain/{i}.nsbtx") for i in range(77))
        )
        areas = bytearray(rom.getFileByName("a/0/1/3"))
        lights = pak.load_narc(rom, "a/0/6/0")
        if len(lights) + 3 > 256:
            raise ValueError("Sinnoh lighting IDs exceed area record capacity")
        light_ids = [140]
        for i in range(1, 4):
            light_ids.append(len(lights))
            lights.append(
                room_light_table(lights[132], archive.read(f"lights/{i}.bin"))
            )
        pak.save_narc(rom, "a/0/6/0", lights)
        area_ids = {}
        bounds = pak.load_narc(rom, "a/1/0/9")
        cameras = {}
        for indoor, models, tex in (
            (True, "a/2/2/6", "a/1/7/5"),
            (False, "a/2/2/5", "a/1/7/4"),
        ):
            indices = sorted(
                {z["area"] for z in data["zones"] if (z["kind"] == 4) == indoor}
            )

            def bundle(i):
                if i in ruins_floors:
                    return ruins_floors[i][0]
                raw = archive.read(f"areas/{i}.ab")
                raw = sinnoh_honey.animated_bundle(archive, data, i, raw)
                if i == data["zones"][sinnoh_marsh.FIRST]["area"]:
                    return sinnoh_marsh.station_lighting(raw, data["prop_models"])
                if i == data["zones"][veilstone.GYM]["area"]:
                    return sinnoh_boxing.bundle(raw, data["prop_models"])
                if i == data["zones"][sun.GYM]["area"]:
                    return sun.vertical_gears(raw, data["prop_models"])
                if i == data["zones"][pastoria.GYM]["area"]:
                    return maps.append_models_to_prop_bundle(
                        raw,
                        [
                            (
                                len(data["prop_models"]),
                                archive.read("pastoria-water.nsbmd"),
                            )
                        ],
                    )
                return raw

            base = extend(models, map(bundle, indices))
            if (
                extend(
                    tex,
                    (
                        ruins_floors[i][1]
                        if i in ruins_floors
                        else archive.read(
                            f"props/{data['areas'][i]['prop_bank']}.nsbtx"
                        )
                        for i in indices
                    ),
                )
                != base
            ):
                raise ValueError("Sinnoh prop banks out of sync")
            for offset, i in enumerate(indices):
                light = data["areas"][i]["light"]
                area_ids[i, indoor] = len(areas) // pak.AREA_STRUCT.size
                areas.extend(
                    pak.AREA_STRUCT.pack(
                        base + offset,
                        tex_base + data["areas"][i]["map_bank"],
                        255,
                        255,
                        int(not indoor),
                        light_ids[light],
                        int(light != 0),
                        1,
                    )
                )
        for i, zone in enumerate(data["zones"]):
            w, h, chunks, _ = locations[zone["matrix"]]
            if (
                (zone["kind"] != 4 and i not in turnback.MAZE)
                or (w, h) != (1, 1)
                or chunks[0] == VOID
            ):
                continue
            rect = camera_bounds(
                archive.read(f"permissions/{chunks[0]}.per"),
                data["events"][zone["events"]]["warps"],
                vertical_margin=78 if i in turnback.MAZE else 36,
            )
            if rect:
                if rect not in bounds:
                    bounds.append(rect)
                cameras[i] = bounds.index(rect)
        pak.save_narc(rom, "a/1/0/9", bounds)
        if len(areas) > 0x600 * pak.AREA_STRUCT.size:
            raise ValueError("Sinnoh exceeds the native AreaData limit")
        rom.setFileByName("a/0/1/3", bytes(areas))
        field_script, field_text = sinnoh_travel.field_moves(archive)
    text = pak.load_narc(rom, "a/0/0/2")
    place = struct.unpack_from("<H", text[109], 2)[0]
    data["names"][data["names"].index("Pokétch Co.")] = "Jubilife Quiz Club"
    if place + len(data["names"]) > 1024:
        raise ValueError("Sinnoh place names exceed 10-bit limit")
    text[109] = patch_gen5_dialogue_table(
        text[109], dict(enumerate(data["names"], place))
    )
    pak.save_narc(rom, "a/0/0/2", text)
    sinnoh_badge_bank = patch_gen5_dialogue_table(
        text[379],
        {
            65: "Oreburgh City Gym Leader Roark",
            66: "Call Me Roark the Rock!",
            67: "My love for Rock-type Pokémon is as solid as bedrock!",
            68: "Eterna City Gym Leader Gardenia",
            69: "Master of Vivid Plant Pokémon!",
            70: "Your Grass-type Pokémon are radiating such bright energy!",
            71: "Hearthome City Gym Leader Fantina",
            72: "The Alluring, Soulful Dancer!",
            73: "Oui! Let us dance together with our Ghost-type Pokémon!",
            74: "Veilstone City Gym Leader Maylene",
            75: "The Barefoot, Fighting Genius!",
            76: "I still have a lot to learn, so let's keep training together!",
            77: "Pastoria City Gym Leader Crasher Wake",
            78: "The Torrential Masked Master!",
            79: "Wahaha! Let the crashing waves test your fighting spirit!",
            80: "Canalave City Gym Leader Byron",
            81: "The Man with the Steel Body!",
            82: "Hmph! A steadfast defense forged like tempered steel!",
            83: "Snowpoint City Gym Leader Candice",
            84: "The Diamond Dust Girl!",
            85: "Focus is everything! Keep your cool in any blizzard!",
            86: "Sunyshore City Gym Leader Volkner",
            87: "The Shining, Shocking Star!",
            88: "Now that's the spark I've been waiting for!",
            89: "Coal Badge\nReceived: \uf000\u0201\u0001\u0001/\uf000\u0201\u0001\u0002/\uf000\u0203\u0001\u0000",
            90: "Allows use of HM06 Rock Smash outside battle.",
            91: "Oreburgh City Gym Badge.",
            92: "Forest Badge\nReceived: \uf000\u0201\u0001\u0001/\uf000\u0201\u0001\u0002/\uf000\u0203\u0001\u0000",
            93: "Allows use of HM01 Cut. Traded Pokémon up to Lv. 30 obey.",
            94: "Eterna City Gym Badge.",
            95: "Relic Badge\nReceived: \uf000\u0201\u0001\u0001/\uf000\u0201\u0001\u0002/\uf000\u0203\u0001\u0000",
            96: "Allows use of HM05 Defog outside battle.",
            97: "Hearthome City Gym Badge.",
            98: "Cobble Badge\nReceived: \uf000\u0201\u0001\u0001/\uf000\u0201\u0001\u0002/\uf000\u0203\u0001\u0000",
            99: "Allows use of HM02 Fly. Traded Pokémon up to Lv. 50 obey.",
            100: "Veilstone City Gym Badge.",
            101: "Fen Badge\nReceived: \uf000\u0201\u0001\u0001/\uf000\u0201\u0001\u0002/\uf000\u0203\u0001\u0000",
            102: "Allows use of HM03 Surf outside battle.",
            103: "Pastoria City Gym Badge.",
            104: "Mine Badge\nReceived: \uf000\u0201\u0001\u0001/\uf000\u0201\u0001\u0002/\uf000\u0203\u0001\u0000",
            105: "Allows use of HM04 Strength. Traded Pokémon up to Lv. 70 obey.",
            106: "Canalave City Gym Badge.",
            107: "Icicle Badge\nReceived: \uf000\u0201\u0001\u0001/\uf000\u0201\u0001\u0002/\uf000\u0203\u0001\u0000",
            108: "Allows use of HM08 Rock Climb outside battle.",
            109: "Snowpoint City Gym Badge.",
            110: "Beacon Badge\nReceived: \uf000\u0201\u0001\u0001/\uf000\u0201\u0001\u0002/\uf000\u0203\u0001\u0000",
            111: "Allows use of HM07 Waterfall. All traded Pokémon obey.",
            112: "Sunyshore City Gym Badge.",
        },
    )
    if len(text) != 505:
        raise ValueError(f"Expected 505 system text banks before Sinnoh badges, got {len(text)}")
    text.append(sinnoh_badge_bank)
    pak.save_narc(rom, "a/0/0/2", text)
    if len(data["zones"]) != VOL3_SINNOH_ZONE_COUNT:
        raise ValueError(f"Unexpected Sinnoh zone allocation: {len(data['zones'])}")
    arrivals = sinnoh_travel.landings(data, locations, lands, len(existing))
    script = extend("a/0/5/6", [field_script, *scripts]) + 1
    text_base = extend("a/0/0/3", [field_text, *texts]) + 1
    for i, zone in enumerate(data["zones"]):
        indoor = zone["kind"] == 4
        header = list(
            pak.ZONE_STRUCT.unpack_from(
                headers, (3 if indoor else 16) * pak.ZONE_STRUCT.size
            )
        )
        header[1:7] = [
            24,
            area_ids[zone["area"], indoor],
            matrix_base + zone["matrix"],
            script + 2 * i,
            script + 2 * i + 1,
            text_base + i,
        ]
        def map_bgm(src_bgm, fallback):
            if src_bgm == 3000:
                return 1080  # BW2 Hidden Grotto (SEQ_BGM_D_06)
            if src_bgm in (1001, 1002):
                return src_bgm
            return pt_bgm_map.get(src_bgm, fallback)
        day_bgm = map_bgm(zone.get("bgm_day", 1000), header[7])
        night_bgm = map_bgm(zone.get("bgm_night", 1000), day_bgm)
        header[7:11] = [day_bgm, night_bgm, day_bgm, night_bgm]
        wild = 0x1FFF if zone["wild"] == EMPTY else wild_base + zone["wild"]
        header[11:15] = [
            wild,
            entity_base + i,
            ZONE_BASE + i,
            (0 if indoor else 1024) | (place + zone["label"]),
        ]
        header[15] = (header[15] & ~63) | FIELD_WEATHER.get(zone["weather"], 0)
        bg = battle_background(i, zone["kind"], data["names"][zone["label"]])
        header[16] = (header[16] & ~(0x3800 | (31 << 5))) | (bg << 5)
        header[16] |= (zone["escape"] << 12) | (zone["fly"] << 13)
        if i in (galactic.NORTH_GATE, galactic.SOUTH_GATE):
            header[16] |= 1 << 10
        header[17] = cameras.get(i, EMPTY)
        header[19:] = arrivals.get(i, (0, 0, 0))
        headers.extend(pak.ZONE_STRUCT.pack(*header))
    pak.save_narc(rom, "a/0/1/2", [bytes(headers)])
    sinnoh_town_map.install_areas(
        rom, headers, ZONE_BASE, garden, data["honey_trees"], honey
    )
    hidden_blob = stats.pop("hidden_table")
    habitats = pak.load_narc(rom, "a/2/9/6")
    if len(habitats) != 239:
        raise ValueError(f"Expected 239 habitat files before Sinnoh hidden table, got {len(habitats)}")
    habitats.append(hidden_blob)
    pak.save_narc(rom, "a/2/9/6", habitats)
    return dict(
        zone_base=ZONE_BASE,
        land=len(lands),
        matrices=len(matrices),
        entities=len(entities),
        actor_sheets=len(data["actors"]),
        room_cameras=len(cameras),
        bgm_tracks=len(pt_tracks),
        source=SOURCE_SHA256,
        **stats,
    )


def spawn(
    path: Path, zone: int, x: int, z: int, y: int, *, opening=0, statue=0, defeated=None
):
    from tools.vol3 import smoke_vol3_story as story

    variables = {OPENING: opening} if opening else {}
    if defeated is not None:
        variables[VOL3_SINNOH_WIN_WORK + defeated // 16] = 1 << (defeated % 16)
    if statue:
        variables[sinnoh_eterna.STATUE] = statue
    if opening >= 9:
        variables[PARTNER] = CHOICES[0][0]
    flags = {floaroma.GUARD_GONE: 1} if opening >= 35 else {}
    if zone == distortion.PITS:
        flags.update({distortion.FALLEN + i: 1 for i in range(3)})
    story.build_vol3_story_save(
        path,
        zone_id=ZONE_BASE + zone,
        base_save="milestone-postgame-champion"
        if zone == mountain.PILLAR and opening == mountain.FLUTE
        else story.DEFAULT_BASE_SAVE,
        tile_x=x + 0.5,
        tile_z=z + 0.5,
        world_y=y * 4096,
        campaign_stage=STAGE_TRUE_ENDING,
        chapter=story.CHAPTER_SHRINE_LIT,
        rgnv_vars=variables or None,
        rgnv_flags=flags or None,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--local-3d-bgs",
        action="store_true",
        help="Use the matching local Vol. II ROM and Vol. III debug ELF",
    )
    args = parser.parse_args()
    result = pak.build_vol3_pak(
        pak.vol2_rom(local_3d_bgs=args.local_3d_bgs),
        pak.find_bw1_rom(),
        DEBUG_DIR / "pak",
        local_3d_bgs=args.local_3d_bgs,
        sinnoh_debug=True,
    )
    from tools.vol3 import smoke_vol3_story as story

    story.build_vol3_story_save(
        DEBUG_DIR / "sinjoh.sav",
        zone_id=sinnoh_travel.SINJOH,
        tile_x=sinnoh_travel.RUINS_X + 0.5,
        tile_z=sinnoh_travel.RUINS_Z + 1.5,
        world_y=-16 * 4096,
        campaign_stage=STAGE_ACT3_JOHTO,
        chapter=story.CHAPTER_SHRINE_LIT,
    )
    for name, room, x, z, height, progress in (
        ("outbreak", DAWN_HOUSE, 5, 8, 0, league.CHAMP + 1),
        ("honeytree", 200, 245, 658, 80, 38),
        ("manaphybook", special.OFFICE, 16, 5, 0, 38),
        ("backlot", special.OFFICE, 16, 9, 0, league.CHAMP),
        ("return-portal", mountain.RIFT, 31, 35, 48, distortion.ROWAN),
        ("pc-locked", 420, 12, 4, 0, 16),
        ("pc-open", 420, 12, 4, 0, league.CHAMP),
        ("national", LAB, 7, 15, 0, league.CHAMP),
        (
            "battle-zone",
            sinnoh_frontier.SNOWPOINT,
            356,
            246,
            16,
            sinnoh_frontier.NATIONAL,
        ),
        ("stark", stark.FOYER, 20, 28, 112, stark.RAID),
        ("buck", stark.CAVE, 42, 70, 184, stark.JOIN),
        ("arrest", stark.CHAMBER, 15, 22, 16, stark.STONE),
        ("heatran", stark.CHAMBER, 15, 13, 16, stark.HEATRAN),
        ("courier", 34, 4, 8, 0, sinnoh_frontier.NATIONAL),
        ("dialga", special.DIALGA, 29, 18, 48, sinnoh_frontier.NATIONAL),
        ("palkia", special.PALKIA, 33, 18, 48, sinnoh_frontier.NATIONAL),
        ("snowpoint-regis", ruins.TEMPLE, 11, 13, 16, league.CHAMP),
        ("iron-diancie", ruins.IRON_CHAMBER, 9, 10, 144, league.CHAMP),
        ("sendoff-enamorus", distortion.SPRING, 33, 20, 32, league.CHAMP),
        ("arceus", special.HALL, 31, 28, 256, sinnoh_frontier.NATIONAL),
    ):
        spawn(DEBUG_DIR / f"{name}.sav", room, x, z, height, opening=progress)
    spawn(DEBUG_DIR / "twinleaf.sav", TWINLEAF, 112, 880, 16)
    spawn(DEBUG_DIR / "home.sav", TWINLEAF, 116, 886, 16)
    spawn(DEBUG_DIR / "talk.sav", TWINLEAF, 108, 890, 16)
    spawn(DEBUG_DIR / "bedroom.sav", BEDROOM, 4, 6, 0)
    spawn(DEBUG_DIR / "mom.sav", BEDROOM, 8, 5, 0, opening=2)
    spawn(DEBUG_DIR / "shoes.sav", DOWNSTAIRS, 7, 9, 0, opening=9)
    spawn(DEBUG_DIR / "stairs.sav", DOWNSTAIRS, 10, 3, 0, opening=10)
    spawn(DEBUG_DIR / "rival.sav", TWINLEAF, 105, 878, 16, opening=4)
    spawn(DEBUG_DIR / "rival-stairs.sav", RIVAL_HOME, 2, 5, 0, opening=5)
    spawn(DEBUG_DIR / "rival-gate.sav", TWINLEAF, 112, 870, 16, opening=5)
    spawn(DEBUG_DIR / "rowan.sav", ROUTE_201, 112, 859, 16, opening=6)
    spawn(DEBUG_DIR / "barry-walk.sav", ROUTE_201, 112, 859, 16, opening=10)
    spawn(DEBUG_DIR / "lakefront.sav", LAKEFRONT, 80, 846, 16, opening=11)
    spawn(DEBUG_DIR / "verity.sav", LAKE_VERITY, 46, 54, 16, opening=12)
    spawn(DEBUG_DIR / "sandgem.sav", SANDGEM, 162, 845, 16, opening=13)
    spawn(DEBUG_DIR / "lab.sav", LAB, 7, 15, 0, opening=14)
    spawn(DEBUG_DIR / "tour.sav", SANDGEM, 168, 843, 16, opening=15)
    spawn(DEBUG_DIR / "parcel.sav", DOWNSTAIRS, 7, 9, 0, opening=16)
    spawn(DEBUG_DIR / "lesson.sav", ROUTE_202, 182, 827, 16, opening=17)
    spawn(DEBUG_DIR / "center.sav", 420, 8, 6, 0, opening=16)
    spawn(DEBUG_DIR / "mart.sav", 419, 5, 5, 0, opening=16)
    spawn(DEBUG_DIR / "jubilife.sav", JUBILIFE, 174, 798, 32, opening=18)
    spawn(DEBUG_DIR / "looker.sav", JUBILIFE, 186, 758, 32, opening=19)
    spawn(DEBUG_DIR / "campaign.sav", JUBILIFE, 174, 778, 32, opening=20)
    spawn(DEBUG_DIR / "coupon.sav", JUBILIFE, 183, 770, 32, opening=21)
    spawn(DEBUG_DIR / "terminal.sav", JUBILIFE, 157, 780, 32, opening=22)
    spawn(DEBUG_DIR / "investigation.sav", floaroma.WINDWORKS, 243, 655, 80, opening=37)
    spawn(DEBUG_DIR / "bridge.sav", floaroma.ROUTE, 217, 655, 80, opening=33)
    for name, zone, x, z, height, stage in (
        ("storagekey", veilstone.CITY, 721, 594, 80, lakes.HEADQUARTERS),
        ("unlock", veilstone.WAREHOUSE, 8, 9, 0, hq.MEET),
        ("galactickey", 310, 14, 9, 0, hq.INFILTRATE),
        ("speech", hq.HALL, 20, 14, 0, hq.INFILTRATE),
        ("boss", hq.OFFICE, 8, 12, 0, hq.SPEECH),
        ("button", hq.CHAMBER, 8, 6, 0, hq.BUTTON),
        ("labraid", hq.CHAMBER, 8, 7, 0, hq.LAB),
        ("blizzard", snowpoint.ROUTE, 302, 377, 32, lakes.ACUITY),
        ("cliff", snowpoint.FRONT, 310, 245, 32, lakes.ACUITY),
        ("mural", 208, 12, 25, 32, hq.FREE),
        ("rift", 221, 31, 31, 48, mountain.RITUAL),
        ("portal", 221, 31, 31, 48, mountain.PORTAL),
        ("distortion", 573, 34, 30, 16, mountain.ARRIVAL),
        ("lastcyrus", 581, 11, 45, 16, distortion.RELEASED),
        ("tunnel", 581, 15, 26, 16, distortion.DEFEATED),
        ("giratina", 582, 15, 19, 16, distortion.DEFEATED),
        ("spring", 582, 15, 17, 16, distortion.PORTAL),
        ("clue1", 89, 6, 6, 0, hearthome.CHALLENGE),
        ("clue2", 90, 14, 14, 0, hearthome.CHALLENGE),
        ("mespritrelease", lakes.VERITY_CAVERN, 12, 14, 16, sun.ARRIVAL),
        ("azelf", 316, 16, 15, 16, sun.ARRIVAL),
        ("uxie", 319, 14, 11, 16, sun.ARRIVAL),
        ("restored", 336, 718, 760, 16, sun.ARRIVAL),
        ("pushroad", 245, 17, 29, 16, sun.WATERFALL),
        ("league", 175, 11, 5, 0, sun.WATERFALL),
        ("admit", 175, 11, 4, 0, league.GUARD),
        ("riselift", 176, 4, 12, 0, league.AARON),
        ("aaron", 177, 8, 8, 0, league.AARON),
        ("bertha", 179, 8, 8, 0, league.BERTHA),
        ("fire", 181, 8, 8, 0, league.FLINT),
        ("lucian", 183, 8, 8, 0, league.LUCIAN),
        ("champion", 185, 8, 17, 0, league.CYNTHIA),
        ("corridor", 186, 5, 22, 0, league.RECORD),
        ("hall", 187, 8, 15, 0, league.INDUCT),
        ("flint", 150, 832, 790, 16, sun.ARRIVAL),
        ("lighthouse", 164, 6, 5, 0, sun.LIGHTHOUSE),
        ("gymdoor", 150, 845, 749, 80, sun.RETURN),
        ("jasmine", 150, 855, 744, 16, sun.BEACON),
        ("gear1", 154, 12, 8, 16, sun.CHALLENGE),
        ("gear2", 155, 6, 14, 16, sun.CHALLENGE),
        ("gear3", 156, 16, 19, 16, sun.CHALLENGE),
        ("volkner", 624, 11, 4, 112, sun.CHALLENGE),
        ("returnlab", LAB, 7, 15, 0, distortion.ROWAN),
        ("sendoff", 267, 32, 17, 32, distortion.RETURN),
        ("westrock", 579, 17, 34, 16, mountain.GENES),
        ("pit", 580, 20, 30, 16, mountain.GENES),
        ("northpit", 580, 30, 17, 16, mountain.GENES),
        ("puzzle", 580, 29, 43, 16, mountain.GENES),
        ("genes", 576, 18, 19, 16, mountain.ABYSS),
        ("moving", 575, 18, 37, 16, mountain.WALL),
        ("westwall", 575, 16, 23, 16, mountain.WALL),
        ("drop", mountain.HIGH_ISLANDS, 34, 37, 144, mountain.WALL),
        ("islands", 574, 38, 19, 16, mountain.ISLANDS),
        ("mesprit", 574, 16, 23, 16, mountain.ISLANDS),
        ("wallride", 574, 33, 11, 16, mountain.MESPRIT),
        ("gap", 573, 19, 39, 16, mountain.PLATFORM),
        ("slab", 573, 19, 44, 16, mountain.PLATFORM),
        ("guards", 220, 31, 49, 40, mountain.FLUTE),
        ("commanders", 220, 31, 33, 48, mountain.COMMANDERS),
        ("coronetclimb", 207, 27, 10, 16, hq.FREE),
        ("sideclimb", 210, 39, 22, 208, hq.FREE),
        ("climb", snowpoint.FRONT, 310, 242, 32, snowpoint.REWARD),
        ("summit", snowpoint.FRONT, 308, 230, 96, snowpoint.REWARD),
        ("jupiterlake", snowpoint.LAKE, 14, 50, 16, snowpoint.REWARD),
        ("snowpoint", snowpoint.GYM, 11, 27, 48, lakes.ACUITY),
        ("candice", snowpoint.GYM, 11, 4, 64, lakes.ACUITY),
        ("ice", snowpoint.GYM, 1, 8, 48, lakes.ACUITY),
        ("saturn", lakes.CAVERN, 14, 20, 16, canalave.VALOR),
        ("drained", lakes.DRAINED, 32, 33, 48, canalave.VALOR),
        ("quiet", LAKEFRONT, 80, 844, 16, canalave.VALOR),
        ("rescue", LAKEFRONT, 80, 844, 16, lakes.RESCUE),
        ("rescue2", LAKEFRONT, 81, 844, 16, lakes.RESCUE),
        ("marslake", lakes.RAID, 55, 39, 16, lakes.MARS),
        ("acuity", lakes.RAID, 53, 40, 16, lakes.ACUITY),
        ("upgrade", canalave.GATE, 8, 7, 0, celestic.LIBRARY),
        ("canalave", canalave.CITY, 48, 724, 16, canalave.BRIDGE),
        ("steel", canalave.GYM, 16, 26, 0, canalave.CHALLENGE),
        ("lift", canalave.GYM, 24, 14, 0, canalave.CHALLENGE),
        ("rail", 615, 9, 4, 320, canalave.CHALLENGE),
        ("byron", 616, 16, 4, 480, canalave.CHALLENGE),
        ("ferry", canalave.CITY, 45, 751, 16, canalave.INVITED),
        ("riley", canalave.IRON_ISLAND, 117, 491, 160, canalave.INVITED),
        ("meeting", canalave.READING_ROOM, 4, 3, 0, canalave.MEETING),
        ("tremor", canalave.CITY, 37, 719, 16, canalave.TREMOR),
        ("invite", canalave.CITY, 39, 732, 16, canalave.REWARD),
        ("celestic", celestic.TOWN, 463, 539, 112, chase.CHARM),
        ("spaceman", celestic.TOWN, 463, 523, 80, celestic.GRUNT),
        ("painting", celestic.RUINS, 10, 3, 32, celestic.PAINTING),
        ("shore", 388, 108, 755, 16, celestic.LIBRARY),
        ("shore-before", 388, 108, 755, 16, celestic.PAINTING),
        ("surf", celestic.RUINS, 9, 3, 32, celestic.REWARD),
        ("library", celestic.TOWN, 463, 522, 80, celestic.SURF),
        ("east", pastoria.CITY, 637, 813, 16, chase.CHASE),
        ("gatehouse", chase.ROUTE, 654, 813, 16, chase.GATE),
        ("beach", chase.ROUTE, 683, 834, 16, chase.BEACH),
        ("hotel", chase.HOTEL, 9, 5, 0, chase.LAKE),
        ("valor", chase.VALOR, 719, 791, 96, chase.LAKE),
        ("bomb", chase.VALOR, 723, 770, 16, chase.BATTLE),
        ("medicine", chase.VALOR, 723, 769, 16, chase.POTION),
        ("cure", solaceon.ROUTE_210, 560, 588, 32, chase.DUCKS),
    ):
        spawn(DEBUG_DIR / f"{name}.sav", zone, x, z, height, opening=stage, statue=2)
    spawn(
        DEBUG_DIR / "marsh.sav",
        pastoria.CITY,
        610,
        811,
        16,
        opening=pastoria.MARSH,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "warning.sav",
        pastoria.CITY,
        589,
        828,
        16,
        opening=pastoria.REWARD,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "pastoria.sav",
        pastoria.CITY,
        589,
        829,
        16,
        opening=pastoria.ARRIVAL,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "drain.sav",
        pastoria.GYM,
        4,
        34,
        64,
        opening=pastoria.CHALLENGE,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "raise.sav",
        pastoria.LOW,
        4,
        6,
        64,
        opening=pastoria.CHALLENGE,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "lower.sav",
        pastoria.HIGH,
        20,
        13,
        64,
        opening=pastoria.CHALLENGE,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "fill.sav",
        pastoria.HIGH,
        13,
        5,
        64,
        opening=pastoria.CHALLENGE,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "water.sav",
        pastoria.GYM,
        13,
        41,
        64,
        opening=pastoria.CHALLENGE,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "fen.sav",
        pastoria.GYM,
        13,
        5,
        64,
        opening=pastoria.CHALLENGE,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "storage.sav",
        veilstone.WAREHOUSE,
        8,
        11,
        0,
        opening=veilstone.INSIDE,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "fly.sav",
        veilstone.WAREHOUSE,
        13,
        9,
        0,
        opening=veilstone.INSIDE + 1,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "pokedex.sav",
        veilstone.CITY,
        684,
        612,
        32,
        opening=veilstone.REWARD,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "tag.sav",
        veilstone.CITY,
        696,
        598,
        16,
        opening=veilstone.TAG,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "wake.sav",
        veilstone.CITY,
        682,
        617,
        32,
        opening=veilstone.ARRIVAL,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "warehouse.sav",
        veilstone.CITY,
        696,
        596,
        16,
        opening=veilstone.ARRIVAL,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "maylene.sav",
        veilstone.GYM,
        16,
        7,
        16,
        opening=veilstone.CHALLENGE,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "cobble.sav",
        veilstone.GYM,
        16,
        7,
        16,
        opening=veilstone.COBBLE,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "underpass.sav",
        solaceon.ROUTE_215,
        590,
        591,
        32,
        opening=55,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "bridge-deck.sav",
        solaceon.ROUTE_215,
        592,
        588,
        64,
        opening=55,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "fisherman.sav",
        solaceon.ROUTE_209,
        532,
        726,
        32,
        opening=54,
        statue=2,
    )
    spawn(DEBUG_DIR / "old-rod.sav", solaceon.ROUTE_218_GATE, 4, 7, 0, opening=22)
    spawn(DEBUG_DIR / "solaceon.sav", solaceon.TOWN, 560, 670, 32, opening=54, statue=2)
    spawn(
        DEBUG_DIR / "psyduck.sav",
        solaceon.ROUTE_210,
        561,
        589,
        32,
        opening=55,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "roost.sav", solaceon.ROUTE_210, 566, 613, 48, opening=55, statue=2
    )
    spawn(
        DEBUG_DIR / "payback.sav",
        solaceon.ROUTE_215,
        611,
        599,
        64,
        opening=55,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "route209.sav",
        hearthome.GATE,
        4,
        7,
        0,
        opening=hearthome.EXIT,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "hearthome.sav",
        hearthome.CITY,
        460,
        727,
        32,
        opening=hearthome.ARRIVAL,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "contest.sav",
        hearthome.HALL,
        16,
        13,
        0,
        opening=hearthome.CONTEST,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "invitation.sav",
        hearthome.HALL,
        22,
        10,
        0,
        opening=hearthome.INVITATION,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "relic.sav",
        hearthome.GYM,
        16,
        10,
        0,
        opening=hearthome.RELIC,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "fantina.sav",
        hearthome.GYM,
        16,
        10,
        0,
        opening=hearthome.CHALLENGE,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "coronet.sav",
        sinnoh_route207.CORONET,
        13,
        23,
        16,
        opening=sinnoh_route207.HANDOFF,
        statue=2,
    )
    spawn(DEBUG_DIR / "aide.sav", galactic.NORTH_GATE, 6, 5, 0, opening=46, statue=2)
    spawn(
        DEBUG_DIR / "route207.sav",
        sinnoh_route207.ROUTE,
        339,
        713,
        80,
        opening=46,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "cycling.sav",
        galactic.NORTH_GATE,
        7,
        7,
        0,
        opening=galactic.BIKING,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "cycling-south.sav",
        galactic.SOUTH_GATE,
        7,
        7,
        0,
        opening=galactic.BIKING,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "raid.sav",
        galactic.LOBBY,
        14,
        9,
        0,
        opening=galactic.RAID,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "rescued.sav",
        galactic.LOBBY,
        14,
        9,
        0,
        opening=galactic.RESCUED,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "disguise.sav",
        galactic.LOBBY,
        11,
        15,
        0,
        opening=galactic.ARRIVAL,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "jupiter.sav",
        galactic.OFFICE,
        14,
        7,
        0,
        opening=galactic.RAID,
        statue=2,
    )
    spawn(
        DEBUG_DIR / "bicycle.sav",
        galactic.SHOP,
        3,
        6,
        0,
        opening=galactic.RESCUED,
        statue=2,
    )
    spawn(DEBUG_DIR / "statue.sav", 65, 302, 524, 112, opening=41)
    spawn(DEBUG_DIR / "cynthia.sav", 65, 305, 523, 112, opening=41, statue=1)
    spawn(DEBUG_DIR / "cut.sav", 65, 305, 522, 112, opening=43, statue=2)
    spawn(DEBUG_DIR / "gardenia.sav", oreburgh.ETERNA_GYM, 16, 4, 24, opening=41)
    spawn(DEBUG_DIR / "forest-badge.sav", oreburgh.ETERNA_GYM, 16, 4, 24, opening=42)
    spawn(DEBUG_DIR / "forest-grass.sav", sinnoh_forest.FOREST, 22, 82, 16, opening=40)
    spawn(DEBUG_DIR / "forest-pair.sav", sinnoh_forest.FOREST, 38, 68, 16, opening=40)
    spawn(DEBUG_DIR / "forest.sav", sinnoh_forest.FOREST, 28, 86, 16, opening=38)
    spawn(DEBUG_DIR / "forest-east.sav", sinnoh_forest.FOREST, 81, 36, 16, opening=40)
    spawn(DEBUG_DIR / "factory.sav", floaroma.FACTORY, 12, 15, 0, opening=35)
    spawn(DEBUG_DIR / "mars.sav", floaroma.FACTORY, 18, 7, 0, opening=36)
    spawn(DEBUG_DIR / "daughter.sav", floaroma.ROUTE, 209, 660, 80, opening=32)
    spawn(DEBUG_DIR / "meadow.sav", floaroma.MEADOW, 12, 50, 32, opening=33)
    spawn(DEBUG_DIR / "drifloon.sav", floaroma.WINDWORKS, 241, 662, 80, opening=38)
    spawn(DEBUG_DIR / "hallowed.sav", solaceon.ROUTE_209, 566, 715, 32, opening=54)
    spawn(DEBUG_DIR / "windworks.sav", floaroma.WINDWORKS, 243, 656, 80, opening=34)
    spawn(DEBUG_DIR / "pal-pad.sav", JUBILIFE, 190, 758, 32, opening=30)
    spawn(DEBUG_DIR / "galactic.sav", JUBILIFE, 174, 745, 32, opening=31)
    spawn(DEBUG_DIR / "watch.sav", JUBILIFE, 174, 772, 32, opening=21)
    spawn(DEBUG_DIR / "route203.sav", ROUTE_203, 194, 758, 16, opening=22)
    spawn(DEBUG_DIR / "student.sav", SCHOOL, 12, 5, 0, opening=20)
    spawn(DEBUG_DIR / "school.sav", SCHOOL, 6, 4, 0, opening=19)
    spawn(DEBUG_DIR / "gate.sav", oreburgh.GATE, 5, 22, 16, opening=23)
    spawn(DEBUG_DIR / "oreburgh.sav", oreburgh.CITY, 264, 749, 48, opening=24)
    spawn(DEBUG_DIR / "museum.sav", oreburgh.MUSEUM, 6, 5, 0, opening=45)
    spawn(DEBUG_DIR / "explorer.sav", TWINLEAF, 112, 880, 16, opening=45)
    spawn(DEBUG_DIR / "mine.sav", oreburgh.MINE, 18, 29, 16, opening=26)
    spawn(DEBUG_DIR / "roark.sav", oreburgh.GYM, 9, 7, 32, opening=27)
    spawn(DEBUG_DIR / "depart.sav", oreburgh.CITY, 264, 749, 48, opening=29)
    spawn(DEBUG_DIR / "coal.sav", oreburgh.GYM, 9, 7, 32, opening=28)
    spawn(DEBUG_DIR / "grass.sav", 342, 115, 854, 16)
    spawn(DEBUG_DIR / "pickup.sav", ROUTE_202, 162, 808, 16, opening=18)
    spawn(DEBUG_DIR / "rematch.sav", 343, 166, 815, 16, opening=47, defeated=0)
    spawn(DEBUG_DIR / "trainer.sav", 343, 165, 817, 16)
    subprocess.run(
        [
            sys.executable,
            "tools/vol3/build_vol3_cia.py",
            "--debug",
            "--stage-only",
            *(["--local-3d-bgs"] if args.local_3d_bgs else []),
            "--pak",
            result["pak_path"],
            "--output-dir",
            DEBUG_DIR / "stage",
        ],
        cwd=ROOT,
        check=True,
    )


if __name__ == "__main__":
    main()
