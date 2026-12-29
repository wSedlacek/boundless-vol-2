"""BW1 Town Map parts, in native pixels of a/0/8/5 NSCR 17."""
import json
import re
from pathlib import Path

from tools.guide.build_town_map_hit import EXTRAS, ROUTES, build, versioned

# Location, guide map keys and marker centre or road polyline. Only the
# ownership grid is traced here. Visible pixels always come from the DS layer.
PLACES = {
    "Nuvema Town": ("uw-lm-nuvema", (232, 158)),
    "Route 1": ("317", [(232, 158), (232, 138)]),
    "Accumula Town": ("uw-lm-accumula", (232, 138)),
    "Route 2": ("319", [(232, 138), (228, 118)]),
    "Striaton City": ("6 uw-lm-striaton-gym", (228, 118)),
    "Dreamyard": ("152", (239, 118)),
    "Route 3": ("321", [(228, 118), (203, 118)]),
    "Wellspring Cave": ("324 325", (215, 110)),
    "Nacrene City": ("uw-lm-nacrene uw-lm-nacrene-gym", (203, 118)),
    "Pinwheel Forest": ("154 155", (194, 125)),
    "Skyarrow Bridge": ("uw-lm-skyarrow", ROUTES["striaton"][0]),
    "Castelia City": ("uw-lm-castelia-park uw-lm-castelia-gym uw-lm-liberty-garden", (132, 130)),
    "Route 4": ("326", ROUTES["r4"][0]),
    "Desert Resort": ("157 158 160 bw1_zone_190 bw1_zone_162 bw1_zone_184 bw1_zone_166 bw1_zone_175", (115, 104)),
    "Nimbasa City": ("uw-lm-nimbasa uw-lm-nimbasa-park uw-lm-nimbasa-gym", (132, 91)),
    "Route 16": ("383", [(132, 91), (150, 91)]),
    "Lostlorn Forest": ("385", (146, 84)),
    "Route 5": ("329", [(74, 91), (95, 91)]),
    "Driftveil Drawbridge": ("uw-lm-driftveil-bridge 253", [(95, 91), (96, 89), (112, 89), (114, 91), (132, 91)]),
    "Driftveil City": ("96 uw-lm-driftveil-gym", (74, 91)),
    "Cold Storage": ("bw1_cold_storage uw-lm-cold-freezer", (74, 103)),
    "Route 6": ("331", ROUTES["r6"][0]),
    "Chargestone Cave": ("195 196 197", (42, 80)),
    "Mistralton City": ("uw-lm-mistralton uw-lm-mistralton-gym", (40, 67)),
    "Route 7": ("337", ROUTES["r7"][0]),
    "Celestial Tower": ("338 bw1_zone_341", (54, 50)),
    "Mistralton Cave": ("333", (69, 74)),
    "Twist Mountain": ("bw1_zone_202 bw1_zone_199", (72, 55)),
    "Icirrus City": ("113 uw-lm-icirrus-gym", (74, 43)),
    "Dragonspiral Tower": ("bw1_zone_205 207", (66, 31)),
    "Moor of Icirrus": ("346", (88, 36)),
    "Route 8": ("345", ROUTES["r8"][0]),
    "Tubeline Bridge": ("uw-lm-tubeline", ROUTES["tubeline"][0]),
    "Route 9": ("348", ROUTES["r9"][0]),
    "Opelucid City": ("uw-lm-opelucid uw-lm-opelucid-gym", (132, 43)),
    "Route 10": ("bw1_zone_355", [(132, 43), (135, 31), (158, 31), (163, 24)]),
    "Victory Road": ("bw1_victory_road bw1_zone_218 bw1_zone_222 bw1_zone_226", (163, 24)),
    "Pokémon League": ("uw-lm-league uw-lm-ns-castle", (170, 15)),
    "Route 11": ("365", ROUTES["r11"][0]),
    "Village Bridge": ("255", ROUTES["village-bridge"][0]),
    "Route 12": ("368", ROUTES["r12"][0]),
    "Lacunosa Town": ("uw-lm-lacunosa", (190, 43)),
    "Route 13": ("370", ROUTES["r13"][0]),
    "Undella Town": ("412", (224, 67)),
    "Undella Bay": ("uw-lm-undella-bay", (248, 68)),
    "Route 14": ("374", ROUTES["r14"][0]),
    "Abundant Shrine": ("376", (197, 77)),
    "Black City": ("uw-lm-black-city", (190, 91)),
    "Route 15": ("378", [(168, 91), (190, 91)]),
    "Marvelous Bridge": ("uw-lm-marvelous-bridge", [(150, 91), (152, 89), (166, 89), (168, 91)]),
    "Challenger's Cave": ("bw1_zone_352", (117, 49)),
    "Giant Chasm": ("bw1_zone_230 232 uw-lm-kyurem-cave", (198, 31)),
    "Route 17": ("423", [(232, 158), (214, 158)]),
    "Route 18": ("387", [(214, 158), (202, 158)]),
}


def build_bw1_hit(extras: Path = EXTRAS) -> None:
    markers = {}
    routes = {}
    nodes = []
    for name, (keys, shape) in PLACES.items():
        key = keys.split()[0]
        if isinstance(shape, tuple):
            kind = "small" if name == "Victory Road" else (
                "city" if name.endswith((" City", " Town", " League")) else "square")
            markers[key] = [(*shape, kind)]
            x, y = shape
        else:
            kind = "route"
            routes[key] = [shape]
            x, y = (round((a + b) / 2) for a, b in zip(shape[0], shape[-1]))
        # Keep keyboard focus and centre taps on exposed road between adjacent landmark targets.
        x, y = {"Route 8": (84, 43), "Route 17": (220, 158), "Route 7": (61, 52),
                "Skyarrow Bridge": (169, 121), "Route 10": (148, 31)}.get(name, (x, y))
        nodes.append(dict(name=name, keys=keys.split(), mark=kind, x=x, y=y))
    routes["157"] = ROUTES["desert-resort"]
    routes["bw1_victory_road"] = [[(163, 24), (170, 15)]]
    # P2 Laboratory, Poké Transfer Lab, Anville Town and Entralink share their access area's guide.
    markers["387"] = [(222, 151, "square")]
    markers["378"] = [(177, 84, "square")]
    markers["uw-lm-nimbasa"] += [(7, 30, "square"), (132, 67, "square")]
    overlay = extras / "bw1_town_map_overlay.png"
    data = build(overlay, [n["keys"][0] for n in nodes], markers=markers, routes=routes, solo=set(), bw1=True)
    hit = extras / "bw1_town_map_hit.json"
    hit.write_text(json.dumps(data, separators=(",", ":")))
    manifest = {k: versioned(extras, "extras/" + f.name) for k, f in {
        "bg": extras / "bw1_town_map.png", "overlay": overlay, "hit": hit}.items()}
    manifest["nodes"] = nodes
    rendered = json.dumps(manifest, ensure_ascii=False, indent=2)
    rendered = re.sub(r'"keys": (\[[^\]]*\])', lambda m: '"keys": ' + json.dumps(json.loads(m[1])), rendered)
    (extras.parent.parent / "src/lib/unwritten-town-map.json").write_text(rendered + "\n", encoding="utf-8")


if __name__ == "__main__":
    build_bw1_hit()
