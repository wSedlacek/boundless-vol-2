# Split multi-part routes: warps must land on the physically adjacent half, not the
# unsplit base zid (or the wrong chapter crop). Keys are destination base → {src: half}.
_SPLIT_ROUTE_LANDINGS: dict[int, dict[int, int]] = {
    446: {  # Route 20
        448: 44602,   # Virbank City → East
        447: 44602,   # Virbank Gate → East
        439: 446,     # Floccesy Town → West
        445: 446,     # Floccesy Ranch → West
        517: 44603,   # Cave of Being → South riverbank
        44602: 446,   # East ↔ West cross-link
        44603: 446,   # South → West bridge
    },
    326: {  # Route 4
        32: 32601,    # Castelia City → South
        51: 32601,    # Castelia Gate → South
        495: 32601,   # Castelia Sewers → South
        490: 326,     # Join Avenue → North
        157: 326,     # Desert Resort entrance → North
        32601: 326,   # South ↔ North cross-link
    },
    374: {  # Route 14
        376: 37402,   # Abundant Shrine → Waterfall plateau
        412: 374,     # Undella Town → Lower bridges
        375: 37402,   # Black Gate lies on the upper map
        0: 374,       # Black City via gate
        37402: 374,   # Plateau ↔ Lower cross-link
    },
    331: {  # Route 6
        96: 331,      # Driftveil City → East river
        195: 331,     # Chargestone Cave → East river
        33102: 331,   # NW trail ↔ East cross-link
    },
}

def adjust_split_dest(src_zid: int, dest_zid: int, parent_zid: int | None = None) -> int:
    """Ensure warps into split routes land on the physically adjacent half."""
    landings = _SPLIT_ROUTE_LANDINGS.get(int(dest_zid))
    if not landings:
        return int(dest_zid)
    src = int(src_zid)
    if src in landings:
        return landings[src]
    if parent_zid is not None and int(parent_zid) in landings:
        return landings[int(parent_zid)]
    return int(dest_zid)
