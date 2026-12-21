"""BW1 physical floors. Encounter table labels can span several unrelated zones."""

FLOORS = {
    "Dreamyard (BW1)": [152, 153],
    "Relic Castle Entrance (1F-B1F)": [160, 161],
    "Relic Castle Upper Gallery": [190, 189],
    "Relic Castle Mid Halls (A)": list(range(162, 166)),
    "Relic Castle Mid Halls (B)": list(range(184, 189)),
    "Relic Castle Deep Sanctum (North)": list(range(166, 175)),
    "Relic Castle Deep Sanctum (Volcarona Vault)": list(range(175, 184)),
    "Mistralton Cave (BW1 Cobalion Den)": [333, 334, 335],
    "Celestial Tower 2F-3F (BW1)": [338, 339, 340],
    "Celestial Tower 4F-5F (BW1)": [341, 342],
    "Twist Mountain Upper (BW1)": [199, 200, 201, 198],
    "Twist Mountain Lower Mines (BW1)": [202, 203, 204],
    "Dragonspiral Tower Exterior (BW1)": [205, 206],
    "Dragonspiral Tower Interior (BW1)": list(range(207, 214)),
    "Route 10 (BW1 Exclusive Badge Gate Road)": list(range(355, 365)),
    "BW1 Victory Road Lower Caverns": list(range(214, 218)),
    "BW1 Victory Road Mid Terraces": list(range(218, 222)),
    "BW1 Victory Road Upper Cliffs": list(range(222, 226)),
    "BW1 Victory Road Summit": list(range(226, 230)),
    "Undella Town & Undella Bay Waters (BW1)": [412],
    "Bridges & Route 17 Waters (BW1)": [423],
    "Route 18 & P2 Laboratory (BW1)": [387, 238],
    "Giant Chasm Exterior & Caves (BW1)": [230, 231],
    "Giant Chasm Crater & Kyurem Cave (BW1)": [232, 233],
    "Challenger's Cave (BW1 Exclusive)": [352, 353, 354],
    "v3-lm-liberty-garden": [235, 236, 237],
    "v3-lm-cold-freezer": [193, 192],
    "v3-lm-castelia-park": [30, 32, 49, 58, 60],
    "v3-lm-ns-castle": list(range(264, 279)),
    "v3-lm-black-city": list(range(6)),
    "v3-lm-nacrene-gym": [18, 19],
}

# Reuse the guide atlas where the floor geometry is shared.
SHARED = {152, 153, 160, 161, 333, 334, 335, 338, 339, 206, 207, 208, 209, 210, 211, 212, 213,
          387, 238, 231, 232, 412, 423}
EXCLUSIVE = {0: "bw1_black_city", 264: "bw1_ns_castle", 214: "bw1_victory_road", 353: "bw1_challengers_cave", 235: "bw1_liberty_garden",
             193: "bw1_cold_storage_freezer", 18: "bw1_nacrene_gym"}
NEW_FLOORS = sorted({z for zones in FLOORS.values() for z in zones} - SHARED - EXCLUSIVE.keys())


def map_key(zone: int) -> str:
    return EXCLUSIVE.get(zone, str(zone) if zone in SHARED else f"bw1_zone_{zone}")

BW1_GYMS = {'castelia': 29, 'nimbasa': 63, 'driftveil': 97, 'mistralton': 108, 'opelucid': 121}
