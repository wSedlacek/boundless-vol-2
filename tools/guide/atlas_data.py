"""Prepare the walkthrough atlas, pin layout, and ROM warp targets."""
from __future__ import annotations

import base64
import json
import math
import re
import shutil
import struct
import subprocess
import zlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import ndspy.narc

from tools.guide.route_landings import adjust_split_dest
from tools.guide.guide_content import CHAPTER_STORY_DOSSIERS, SCRIPTED_ENCOUNTERS
from tools.guide.map_story_events import DROP_DUPLICATE_EVENT_PINS, MAP_EVENT_SPECS
from tools.unwritten.base_lib import TR3D_CHALLENGE_BOSS_TIDS

ASSETS_DIR = Path(__file__).resolve().parents[2] / 'build' / 'guide_assets'
MAPS_DIR = ASSETS_DIR / 'maps'
MAPS_OPT_DIR = ASSETS_DIR / 'maps_opt'
MAPS_MANIFEST = MAPS_DIR / 'maps_manifest.json'


def png_bytes(w: int, h: int, rgba: bytes) -> bytes:
    raw = b''.join(b'\x00' + rgba[y * w * 4:(y + 1) * w * 4] for y in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)

    return (
        b'\x89PNG\r\n\x1a\n'
        + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
        + chunk(b'IDAT', zlib.compress(raw, 9))
        + chunk(b'IEND', b'')
    )


def _mark_gated_pins(mm, raw_pins):
    # 0. Relocate story-gated static/gift pins on early-chapter maps into clean 'Return Later (Postgame / Climax)' badges
    #    so players never mistake a Postgame Lv 75 Legendary or Champion-gated Gift for an active early-chapter encounter!
    _CH_CAP_MAP = {
        'ch-1': 13, 'ch-2': 18, 'ch-3': 24, 'ch-4': 30, 'ch-5': 35,
        'ch-6': 41, 'ch-7': 47, 'ch-8': 52, 'ch-9': 62,
        'ch-10': 78, 'ch-11': 70, 'ch-12': 76, 'ch-13': 95,
    }
    ch_cur = mm.get('ch', '')
    ch_cap = _CH_CAP_MAP.get(ch_cur, 99)
    ch_num = int(ch_cur.split('-')[1]) if ch_cur.startswith('ch-') and ch_cur.split('-')[1].isdigit() else 10
    zid_cur = mm.get('zid')
    # Deduplicate Aspertia City's idle Rival NPC battle (same Rival #1 fight as Lookout stairs trigger E2)
    if zid_cur == 427:
        raw_pins = [
            p for p in raw_pins
            if not (p.get('k') == 'event' and str(p.get('l', '')).startswith('Battle:') and 'rival' in str(p.get('l', '')).lower())
        ]
    # Challenge Mode gym / E4 / Champion TIDs share the same NPC tile as the Normal roster —
    # keep one pin; Challenge teams live on the boss card's difficulty panes.
    raw_pins = [
        p for p in raw_pins
        if not (p.get('k') == 'trainer' and int(p.get('id') or 0) in TR3D_CHALLENGE_BOSS_TIDS)
    ]
    _POSTGAME_UNOVA_ITEMS = {
        "oak's letter": 'Chapter 10 · Postgame (Unova Champion — Professor Oak spawns at Lookout)',
        "oak’s letter": 'Chapter 10 · Postgame (Unova Champion — Professor Oak spawns at Lookout)',
        'prison bottle': 'Chapter 10 · Postgame (Unova Champion — spawns beside Hoopa)',
        'reins of unity': 'Chapter 10 · Postgame (Unova Champion — spawns beside Calyrex)',
        'rusted sword': 'Chapter 10 · Postgame (Unova Champion — beside Zacian in Pledge Grove)',
    }
    for p in raw_pins:
        pk_cur = p.get('k')
        lbl_l = str(p.get('l', '')).lower()
        it_l = str(p.get('it', '')).lower()
        if pk_cur in ('static', 'gift'):
            m_lv = re.search(r'lv\s*(\d+)', lbl_l)
            plv = int(m_lv.group(1)) if m_lv else 0
            is_pg_unova = (ch_num <= 9) and (
                plv >= 70
                or any(w in lbl_l for w in ('manaphy', 'poipole', 'solgaleo', 'lunala', 'kubfu', 'amanita', 'keldeo', 'zacian'))
            )
            is_late_johto = (ch_num in (11, 12)) and (
                'floette' in lbl_l or (ch_num == 11 and plv >= 85)
            )
            if is_pg_unova:
                p['k'] = 'postgame'
                p['unlock'] = 'Chapter 10 · Postgame (Unova Champion)'
            elif is_late_johto:
                p['k'] = 'postgame'
                p['unlock'] = 'Chapter 13 · Johto Endgame / Bell Tower Climax'
        elif pk_cur in ('item', 'hidden') and ch_num <= 9:
            if it_l in _POSTGAME_UNOVA_ITEMS:
                p['k'] = 'postgame'
                p['unlock'] = _POSTGAME_UNOVA_ITEMS[it_l]
            elif zid_cur == 412 and it_l == 'hm06':
                p['k'] = 'postgame'
                p['unlock'] = 'Chapter 10 · Postgame (Unova Champion — Hugh Rematch in Undella Town)'
            elif zid_cur == 412 and it_l == 'big pearl' and '(npc)' in lbl_l:
                p['k'] = 'postgame'
                p['unlock'] = 'Chapter 10 · Postgame (Unova Champion — Swimmer after HM06 Dive scene)'
            elif zid_cur == 120 and it_l == 'charizardite g':
                p['k'] = 'postgame'
                p['unlock'] = 'Chapter 9 · After 8 Badges (Marlon) & Opelucid City Thaws (Leon Lv 60)'
        elif pk_cur == 'event' and ch_num <= 9:
            ev_txt = f"{p.get('l', '')} {p.get('s', '')}"
            ev_lvs = [int(x) for x in re.findall(r'Lv\s*(\d+)', ev_txt)]
            if ev_lvs and max(ev_lvs) > ch_cap + 10:
                p['k'] = 'postgame'
                p['unlock'] = 'Chapter 10 · Postgame (Unova Champion)'
    return raw_pins


def _group_map_pins(raw_pins):
    # 1. Collapse connected chains of same-label event triggers (e.g. 13-tile Eusine strip -> 1 centroid pin)
    ev_indices = [i for i, p in enumerate(raw_pins) if p.get('k') == 'event' or (p.get('k') == 'postgame' and 'battle:' in str(p.get('l', '')).lower())]
    parent = {i: i for i in ev_indices}
    def _find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for idx_a in range(len(ev_indices)):
        i = ev_indices[idx_a]
        pi = raw_pins[i]
        li = str(pi.get('l', '')).strip().lower()
        for idx_b in range(idx_a + 1, len(ev_indices)):
            j = ev_indices[idx_b]
            pj = raw_pins[j]
            if str(pj.get('l', '')).strip().lower() == li:
                if math.hypot(pi['x'] - pj['x'], pi['y'] - pj['y']) <= 7.0:
                    ra, rb = _find(i), _find(j)
                    if ra != rb:
                        parent[rb] = ra
    ev_groups: dict[int, list[int]] = defaultdict(list)
    for i in ev_indices:
        ev_groups[_find(i)].append(i)
    collapsed_ev_rep: dict[int, dict] = {}
    drop_ev: set[int] = set()
    for grp in ev_groups.values():
        rep_i = grp[0]
        if len(grp) > 1:
            cx = round(sum(raw_pins[g]['x'] for g in grp) / len(grp), 2)
            cy = round(sum(raw_pins[g]['y'] for g in grp) / len(grp), 2)
            merged = dict(raw_pins[rep_i])
            merged['x'] = cx
            merged['y'] = cy
            collapsed_ev_rep[rep_i] = merged
            for g in grp[1:]:
                drop_ev.add(g)

    # 2. Bundle multiple item pickups sitting on the exact same tile (e.g. Route 5 6x Berries NPC, Route 13 5x Flutes)
    it_indices = [i for i, p in enumerate(raw_pins) if p.get('k') == 'item']
    it_parent = {i: i for i in it_indices}
    def _ifind(a: int) -> int:
        while it_parent[a] != a:
            it_parent[a] = it_parent[it_parent[a]]
            a = it_parent[a]
        return a
    for idx_a in range(len(it_indices)):
        i = it_indices[idx_a]
        pi = raw_pins[i]
        for idx_b in range(idx_a + 1, len(it_indices)):
            j = it_indices[idx_b]
            pj = raw_pins[j]
            if math.hypot(pi['x'] - pj['x'], pi['y'] - pj['y']) <= 0.85:
                ra, rb = _ifind(i), _ifind(j)
                if ra != rb:
                    it_parent[rb] = ra
    it_groups: dict[int, list[int]] = defaultdict(list)
    for i in it_indices:
        it_groups[_ifind(i)].append(i)
    bundled_it_rep: dict[int, dict] = {}
    drop_it: set[int] = set()
    for grp in it_groups.values():
        if len(grp) > 1:
            rep_i = grp[0]
            merged = dict(raw_pins[rep_i])
            items_list = []
            seen_lbls = set()
            for g in grp:
                pg = raw_pins[g]
                lbl_g = str(pg.get('l', '')).strip()
                it_g = str(pg.get('it', '')).strip()
                if (lbl_g, it_g) not in seen_lbls:
                    seen_lbls.add((lbl_g, it_g))
                    items_list.append([lbl_g, it_g])
            merged['its'] = items_list
            clean_names = [x[0].replace(' (NPC)', '') for x in items_list]
            suf = ' (NPC)' if any('(NPC)' in x[0] for x in items_list) else ''
            merged['l'] = ', '.join(clean_names) + suf
            if not merged.get('s'):
                merged['s'] = f'Multi-item spot ({len(items_list)} items)'
            bundled_it_rep[rep_i] = merged
            for g in grp[1:]:
                drop_it.add(g)

    # Rebuild deduplicated pin list & renumber Event / Item / Static / Postgame / Trainer codes sequentially
    pins: list[dict] = []
    ev_n = 0
    it_n = 0
    sp_n = 0
    pg_n = 0
    tr_n = 0
    for i, p in enumerate(raw_pins):
        if i in drop_ev or i in drop_it:
            continue
        np = dict(collapsed_ev_rep.get(i, bundled_it_rep.get(i, p)))
        if np.get('k') == 'event':
            ev_n += 1
            np['c'] = f'E{ev_n}'
        elif np.get('k') == 'item':
            it_n += 1
            np['c'] = str(it_n)
        elif np.get('k') in ('static', 'gift'):
            sp_n += 1
            np['c'] = f'★{sp_n}'
        elif np.get('k') == 'postgame':
            pg_n += 1
            np['c'] = f'🔒{pg_n}'
        elif np.get('k') == 'trainer':
            tr_n += 1
            np['c'] = f'T{tr_n}'
        pins.append(np)
    return pins


def _seed_clusters(ax, ay, dx, dy, hh, hw, n, rh, rw):
    # Detect tight anchor clusters (pins whose natural boxes overlap)
    cp = list(range(n))
    def _cfind(a: int) -> int:
        while cp[a] != a:
            cp[a] = cp[cp[a]]
            a = cp[a]
        return a
    for i in range(n):
        for j in range(i + 1, n):
            if abs(ax[i] - ax[j]) < (hw[i] + hw[j] + 4.0) and abs(ay[i] - ay[j]) < (hh[i] + hh[j] + 4.0):
                ra, rb = _cfind(i), _cfind(j)
                if ra != rb:
                    cp[rb] = ra
    cgroups: dict[int, list[int]] = defaultdict(list)
    for i in range(n):
        cgroups[_cfind(i)].append(i)

    # Pre-seed tight clusters with crisp V-fans (2 pins) or open-sector radial fans (3+ pins)
    # so badges lift cleanly off their circular anchor dots instead of forming cramped barbells!
    in_cluster = set()
    for grp in cgroups.values():
        if len(grp) < 2:
            continue
        in_cluster.update(grp)
        cx = sum(ax[i] for i in grp) / len(grp)
        cy = sum(ay[i] for i in grp) / len(grp)
        if len(grp) == 2:
            i, j = grp[0], grp[1]
            # Order left-to-right (or top-to-bottom) for deterministic non-crossing fan
            if (ax[i], ay[i]) > (ax[j], ay[j]):
                i, j = j, i
            vx, vy = ax[j] - ax[i], ay[j] - ay[i]
            dist = math.hypot(vx, vy)
            if dist < 2.0:
                # Coincident anchors (e.g. Aspertia Starter + Oak's Letter): fan into open interior quadrant
                sx = 1.0 if cx < rw * 0.5 else -1.0
                sy = 1.0 if cy < rh * 0.5 else -1.0
                rad = max(hw[i], hw[j], hh[i], hh[j]) + 17.0
                # Fan at ~20° and ~72° into the open quadrant
                a1 = math.atan2(sy * 0.35, sx * 0.94)
                a2 = math.atan2(sy * 0.94, sx * 0.35)
                dx[i], dy[i] = cx + math.cos(a1) * rad, cy + math.sin(a1) * rad
                dx[j], dy[j] = cx + math.cos(a2) * rad, cy + math.sin(a2) * rad
            else:
                ux, uy = vx / dist, vy / dist
                # Choose perpendicular pointing away from nearest map border (prefer UP for horizontal pairs)
                px_n, py_n = -uy, ux
                if abs(ux) >= abs(uy):
                    # Horizontal pair (e.g. Route 19 E3 & E2): prefer lifting UP unless too close to top edge
                    if py_n > 0:
                        px_n, py_n = -px_n, -py_n
                    if cy < 48.0:
                        px_n, py_n = -px_n, -py_n
                else:
                    # Vertical pair: prefer fanning toward interior horizontally
                    if (cx > rw * 0.5 and px_n > 0) or (cx <= rw * 0.5 and px_n < 0):
                        px_n, py_n = -px_n, -py_n
                # If very close to right/left edge, bias V-fan centroid inward so badges don't squish back onto dots
                bias_x = 0.0
                if cx > rw - 68.0:
                    bias_x = -(cx - (rw - 68.0)) * 0.65
                elif cx < 68.0:
                    bias_x = (68.0 - cx) * 0.65
                spread = max(hw[i] + hw[j] + 8.0, dist + 22.0) * 0.5
                lift = max(hh[i], hh[j], hw[i] * abs(px_n), hw[j] * abs(px_n)) + 16.0
                dx[i] = cx + bias_x - ux * spread + px_n * lift
                dy[i] = cy - uy * spread + py_n * lift
                dx[j] = cx + bias_x + ux * spread + px_n * lift
                dy[j] = cy + uy * spread + py_n * lift
        else:
            # 3+ pin cluster: fan around an open arc facing away from the closest map border
            m_l, m_r, m_t, m_b = cx, rw - cx, cy, rh - cy
            inward_x = (1.0 if m_l < 75.0 else 0.0) - (1.0 if m_r < 75.0 else 0.0)
            inward_y = (1.0 if m_t < 70.0 else 0.0) - (1.0 if m_b < 70.0 else 0.0)
            if inward_x == 0.0 and inward_y == 0.0:
                # Interior cluster: full 360° sorted by anchor angle around centroid
                base_ang = -math.pi * 0.5
                span = math.pi * 2.0 * (len(grp) - 1) / len(grp)
            else:
                base_ang = math.atan2(inward_y, inward_x)
                span = math.pi * (0.85 if (inward_x != 0.0 and inward_y != 0.0) else 1.25)
            # Sort by relative angle to base_ang so leader lines never cross
            def _rel_ang(idx_g: int) -> float:
                vx_g, vy_g = ax[idx_g] - cx, ay[idx_g] - cy
                if abs(vx_g) < 0.5 and abs(vy_g) < 0.5:
                    return float(idx_g) * 0.01
                a = math.atan2(vy_g, vx_g) - base_ang
                while a <= -math.pi: a += 2.0 * math.pi
                while a > math.pi: a -= 2.0 * math.pi
                return a
            grp_s = sorted(grp, key=_rel_ang)
            rad = max(32.0, len(grp_s) * 10.5)
            for k_idx, gi in enumerate(grp_s):
                t = (k_idx / max(1, len(grp_s) - 1)) - 0.5
                ang = base_ang + t * span
                dx[gi] = cx + math.cos(ang) * rad
                dy[gi] = cy + math.sin(ang) * rad
    return in_cluster


def _declutter_map_pins(mm: dict) -> None:
    """Deduplicate multi-tile identical event strips, bundle same-tile NPC gifts,
    and separate any remaining overlapping pins with deterministic collision repulsion
    while saving true tile anchor (ax, ay) for crisp SVG leader lines."""
    raw_pins = mm.get('pins', [])
    if not raw_pins:
        return

    raw_pins = _mark_gated_pins(mm, raw_pins)
    pins = _group_map_pins(raw_pins)
    # 3. True-Pixel Cartographic Pin Placement (V-fan / radial cluster pre-seed,
    #    pin-vs-pin + pin-vs-anchor-dot clearance, zero crossing leader lines!)
    w_px = max(1, int(mm.get('w', 512)))
    h_px = max(1, int(mm.get('h', 512)))
    if w_px >= h_px * 1.15:
        scale = min(820.0 / w_px, 480.0 / h_px)
    else:
        scale = min(420.0 / w_px, 660.0 / h_px)
    rw = max(220.0, w_px * scale)
    rh = max(180.0, h_px * scale)

    n = len(pins)
    ax_pct = [float(p['x']) for p in pins]
    ay_pct = [float(p['y']) for p in pins]
    ax = [v * rw / 100.0 for v in ax_pct]
    ay = [v * rh / 100.0 for v in ay_pct]
    dx = list(ax)
    dy = list(ay)
    hw = []
    hh = []
    for p in pins:
        k = p.get('k', '')
        code = str(p.get('c', ''))
        lbl = str(p.get('l', ''))
        if k == 'warp':
            pw = max(56.0, min(115.0, len(lbl) * 5.8 + 16.0))
            ph = 20.0
        elif k in ('later', 'postgame'):
            pw = max(34.0, len(code) * 7.4 + 14.0)
            ph = 20.0
        elif k in ('static', 'gift'):
            pw = max(30.0, len(code) * 7.4 + 12.0)
            ph = 22.0
        elif k == 'event':
            pw = max(28.0, len(code) * 7.4 + 12.0)
            ph = 20.0
        elif k in ('trainer', 'grotto'):
            pw = max(24.0, len(code) * 6.8 + 10.0)
            ph = 21.0
        else:
            pw = max(22.0, len(code) * 6.8 + 10.0)
            ph = 19.0
        # Include generous 8px inter-badge breathing margin (+4px per side)
        hw.append(pw * 0.5 + 4.0)
        hh.append(ph * 0.5 + 4.0)

    in_cluster = _seed_clusters(ax, ay, dx, dy, hh, hw, n, rh, rw)
    def _seg_cross(x1: float, y1: float, x2: float, y2: float, x3: float, y3: float, x4: float, y4: float) -> bool:
        def _ccw(ax0, ay0, bx0, by0, cx0, cy0):
            return (cy0 - ay0) * (bx0 - ax0) - (by0 - ay0) * (cx0 - ax0)
        d1 = _ccw(x1, y1, x2, y2, x3, y3)
        d2 = _ccw(x1, y1, x2, y2, x4, y4)
        d3 = _ccw(x3, y3, x4, y4, x1, y1)
        d4 = _ccw(x3, y3, x4, y4, x2, y2)
        return (d1 * d2 < -1e-3) and (d3 * d4 < -1e-3)

    def _relax(steps: int, do_pull: bool) -> None:
        DOT_CLEAR = 10.5
        for it_step in range(steps):
            moved = False
            # (a) Pin-vs-Pin bounding-box separation
            for i in range(n):
                for j in range(i + 1, n):
                    ox = (hw[i] + hw[j]) - abs(dx[i] - dx[j])
                    oy = (hh[i] + hh[j]) - abs(dy[i] - dy[j])
                    if ox > 0.0 and oy > 0.0:
                        moved = True
                        sx = -1.0 if dx[i] < dx[j] else 1.0
                        sy = -1.0 if dy[i] < dy[j] else 1.0
                        if abs(dx[i] - dx[j]) < 0.01:
                            sx = -1.0 if (i % 2 == 0) else 1.0
                        if abs(dy[i] - dy[j]) < 0.01:
                            sy = -1.0 if (i % 2 == 0) else 1.0
                        if ox < oy:
                            push = ox * 0.54
                            dx[i] += sx * push
                            dx[j] -= sx * push
                        else:
                            push = oy * 0.54
                            dy[i] += sy * push
                            dy[j] -= sy * push
            # (b) Pin-vs-Anchor-Dot clearance (prevent ANY badge from covering/touching a circular anchor dot!)
            displaced = [k for k in range(n) if (k in in_cluster) or math.hypot(dx[k] - ax[k], dy[k] - ay[k]) > 4.5]
            for i in range(n):
                for k in displaced:
                    if i != k and i not in in_cluster and math.hypot(dx[i] - ax[i], dy[i] - ay[i]) <= 1.0:
                        continue
                    ox = (hw[i] - 1.5 + DOT_CLEAR) - abs(dx[i] - ax[k])
                    oy = (hh[i] - 1.5 + DOT_CLEAR) - abs(dy[i] - ay[k])
                    if ox > 0.0 and oy > 0.0:
                        moved = True
                        vx_d, vy_d = dx[i] - ax[k], dy[i] - ay[k]
                        d_d = math.hypot(vx_d, vy_d)
                        if d_d < 0.5:
                            vx_d = 1.0 if ax[k] < rw * 0.5 else -1.0
                            vy_d = -1.0 if ay[k] > rh * 0.35 else 1.0
                            d_d = math.hypot(vx_d, vy_d)
                        push_d = min(ox, oy) * 0.65 + 1.2
                        dx[i] += (vx_d / d_d) * push_d
                        dy[i] += (vy_d / d_d) * push_d
            # (c) Mild spring pull toward true anchor so pins stay nearby without collapsing onto dots
            if do_pull and it_step < 55:
                for i in range(n):
                    dx[i] += (ax[i] - dx[i]) * 0.025
                    dy[i] += (ay[i] - dy[i]) * 0.025
            # (d) Clamp cleanly inside viewport bounds
            for i in range(n):
                mx = min(rw * 0.25, hw[i] + 3.0)
                my = min(rh * 0.25, hh[i] + 3.0)
                dx[i] = max(mx, min(rw - mx, dx[i]))
                dy[i] = max(my, min(rh - my, dy[i]))
            if not moved and it_step > 18:
                break

    _relax(120, do_pull=True)

    # (e) 2-Opt Euclidean uncrossing & leader-length minimization:
    #     Guarantees zero crossing leader lines AND prevents any leader from cutting across a neighbor's dot!
    swapped = False
    for _ in range(8):
        found_imp = False
        for i in range(n):
            li = math.hypot(dx[i] - ax[i], dy[i] - ay[i])
            if li < 5.0:
                continue
            is_wi = (pins[i].get('k') == 'warp')
            for j in range(i + 1, n):
                lj = math.hypot(dx[j] - ax[j], dy[j] - ay[j])
                if lj < 5.0 or (pins[j].get('k') == 'warp') != is_wi:
                    continue
                crosses = _seg_cross(ax[i], ay[i], dx[i], dy[i], ax[j], ay[j], dx[j], dy[j])
                alt_len = math.hypot(dx[j] - ax[i], dy[j] - ay[i]) + math.hypot(dx[i] - ax[j], dy[i] - ay[j])
                if crosses or (alt_len + 2.0 < li + lj):
                    dx[i], dx[j] = dx[j], dx[i]
                    dy[i], dy[j] = dy[j], dy[i]
                    li = math.hypot(dx[i] - ax[i], dy[i] - ay[i])
                    found_imp = True
                    swapped = True
        if not found_imp:
            break
    if swapped:
        _relax(55, do_pull=False)

    for i, p in enumerate(pins):
        dist_px = math.hypot(dx[i] - ax[i], dy[i] - ay[i])
        p['ax'] = round(ax_pct[i], 2)
        p['ay'] = round(ay_pct[i], 2)
        if dist_px < 5.0:
            p['x'] = round(ax_pct[i], 2)
            p['y'] = round(ay_pct[i], 2)
            p['ld'] = 0
        else:
            p['x'] = round(dx[i] / rw * 100.0, 2)
            p['y'] = round(dy[i] / rh * 100.0, 2)
            p['ld'] = 1
    mm['pins'] = pins

def _crop_png_file(src_path: Path, dst_path: Path, x0_pct: float, y0_pct: float, x1_pct: float, y1_pct: float, scale_up: int = 1) -> tuple[int, int]:
    """Pure-Python exact PNG decoder + pixel cropper (supports all 5 PNG scanline filters, RGB/RGBA)."""
    raw = src_path.read_bytes()
    assert raw[:8] == b'\x89PNG\r\n\x1a\n'
    pos = 8
    w = h = ct = 0
    idat_chunks = []
    while pos + 8 <= len(raw):
        clen, ctype = struct.unpack_from('>I4s', raw, pos)
        cdata = raw[pos + 8:pos + 8 + clen]
        pos += 12 + clen
        if ctype == b'IHDR':
            w, h, _bd, ct = struct.unpack_from('>IIBB', cdata, 0)
        elif ctype == b'IDAT':
            idat_chunks.append(cdata)
        elif ctype == b'IEND':
            break
    bpp = 4 if ct == 6 else 3
    stride = w * bpp
    decomp = zlib.decompress(b''.join(idat_chunks))
    rows = []
    prev = bytearray(stride)
    for ry in range(h):
        ft = decomp[ry * (stride + 1)]
        cur = bytearray(decomp[ry * (stride + 1) + 1:(ry + 1) * (stride + 1)])
        if ft == 1:
            for i in range(bpp, stride):
                cur[i] = (cur[i] + cur[i - bpp]) & 0xFF
        elif ft == 2:
            for i in range(stride):
                cur[i] = (cur[i] + prev[i]) & 0xFF
        elif ft == 3:
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                cur[i] = (cur[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ft == 4:
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                cur[i] = (cur[i] + pr) & 0xFF
        rows.append(cur)
        prev = cur
    px0 = max(0, min(w - 1, int(round(w * x0_pct / 100.0))))
    px1 = max(px0 + 1, min(w, int(round(w * x1_pct / 100.0))))
    py0 = max(0, min(h - 1, int(round(h * y0_pct / 100.0))))
    py1 = max(py0 + 1, min(h, int(round(h * y1_pct / 100.0))))
    cw, ch = px1 - px0, py1 - py0
    ow, oh = cw * scale_up, ch * scale_up
    out = bytearray(ow * oh * 4)
    for y in range(ch):
        src_row = rows[py0 + y]
        for x in range(cw):
            si = (px0 + x) * bpp
            r, g, b_v = src_row[si], src_row[si + 1], src_row[si + 2]
            a = src_row[si + 3] if bpp == 4 else 255
            for dy in range(scale_up):
                oy = y * scale_up + dy
                for dx in range(scale_up):
                    ox = x * scale_up + dx
                    di = (oy * ow + ox) * 4
                    out[di:di + 4] = bytes((r, g, b_v, a))
    dst_path.write_bytes(png_bytes(ow, oh, bytes(out)))
    return ow, oh

def _remap_split_pins(src_pins: list[dict], x0: float, y0: float, x1: float, y1: float, keep_fn, transform_fn=None) -> list[dict]:
    out_p = []
    for p in src_pins:
        if not keep_fn(p):
            continue
        np = dict(p)
        if transform_fn:
            np = transform_fn(np)
            if not np:
                continue
        nx = (float(np['x']) - x0) / (x1 - x0) * 100.0
        ny = (float(np['y']) - y0) / (y1 - y0) * 100.0
        np['x'] = round(max(2.0, min(98.0, nx)), 2)
        np['y'] = round(max(2.5, min(97.5, ny)), 2)
        if 'ax' in np and 'ay' in np:
            nax = (float(np['ax']) - x0) / (x1 - x0) * 100.0
            nay = (float(np['ay']) - y0) / (y1 - y0) * 100.0
            np['ax'] = round(max(1.0, min(99.0, nax)), 2)
            np['ay'] = round(max(1.0, min(99.0, nay)), 2)
        if 'w' in np and isinstance(np['w'], (int, float)):
            np['w'] = round(min(70.0, float(np['w']) * 100.0 / (x1 - x0)), 2)
        if 'h' in np and isinstance(np['h'], (int, float)):
            np['h'] = round(min(70.0, float(np['h']) * 100.0 / (y1 - y0)), 2)
        out_p.append(np)
    # Re-number pin codes cleanly for this split section
    cnts: dict[str, int] = defaultdict(int)
    for np in out_p:
        k = np.get('k', '')
        if k == 'item':
            cnts['i'] += 1; np['c'] = str(cnts['i'])
        elif k == 'hidden':
            cnts['h'] += 1; np['c'] = f'H{cnts["h"]}'
        elif k == 'trainer':
            cnts['t'] += 1; np['c'] = f'T{cnts["t"]}'
        elif k == 'event':
            cnts['e'] += 1; np['c'] = f'E{cnts["e"]}'
        elif k in ('static', 'gift'):
            cnts['s'] += 1; np['c'] = f'★{cnts["s"]}'
        elif k == 'postgame':
            cnts['pg'] += 1; np['c'] = f'🔒{cnts["pg"]}'
        elif k == 'later':
            hm = np.get('hm', 'Surf')
            ic = '💧' if 'Waterfall' in hm else ('🌊' if 'Surf' in hm else ('💪' if 'Strength' in hm else '✂'))
            ok = np.get('ok', 'item')
            lk = f'l_{ic}_{ok}'
            cnts[lk] += 1
            np['c'] = f'{ic}H{cnts[lk]}' if ok == 'hidden' else f'{ic}{cnts[lk]}'
    return out_p


def clean_pin_text(s: str) -> str:
    return (
        (s or '')
        .replace('\u2486\u2487', 'Pokémon')
        .replace('⒆⒇', 'Pokémon')
        .replace('\u246d', '♂')
        .replace('\u246e', '♀')
    )

# Resolve 100% of map warp pins to exact guide targets (zone spreads, encounter cards, or story/boss sections)
# using both the compiled ROM's a/0/1/2 + a/1/2/6 warp graph (2-hop through Gates) and split-route awareness!
def _warp_lookup(mapped_zids, rom_rx):
    # Parse compiled ROM warps (a/0/1/2[0] + a/1/2/6 + a/0/0/2[109]) for automatic 1/2/3-hop Gate tracing
    zdata_w = bytes(ndspy.narc.NARC(rom_rx.getFileByName('a/0/1/2')).files[0])
    ent_narc_w = ndspy.narc.NARC(rom_rx.getFileByName('a/1/2/6'))
    t2_narc_w = ndspy.narc.NARC(rom_rx.getFileByName('a/0/0/2'))
    n_zones_w = len(zdata_w) // 48
    w_struct = struct.Struct('<HHBBH12s')
    from tools.guide.render_all_maps import decode_text_file as _dec_txt_w
    places_w = _dec_txt_w(bytes(t2_narc_w.files[109]))

    warp_cache: dict[int, list[tuple[int, str]]] = {}
    def _zone_warps(z: int) -> list[tuple[int, str]]:
        if z in warp_cache:
            return warp_cache[z]
        out: list[tuple[int, str]] = []
        if 0 <= z < n_zones_w:
            ent_id = struct.unpack_from('<H', zdata_w, z * 48 + 22)[0]
            if ent_id < len(ent_narc_w.files):
                ed = bytes(ent_narc_w.files[ent_id])
                if len(ed) >= 8:
                    nb, nn, nw, _nt = ed[4:8]
                    pos = 8 + nb * 20 + nn * 36
                    for _ in range(nw):
                        if pos + 20 > len(ed):
                            break
                        dzn, _dwp, _u4, _tr, is_r, _u = w_struct.unpack_from(ed, pos)
                        pos += 20
                        # Marine Tube (464) only has rail warps to the Undella and Humilau gates.
                        # Keep those hops so each Bridge Gate exit can land on the far city map.
                        if dzn == 0xFFFF or dzn >= n_zones_w:
                            continue
                        if is_r and z != 464:
                            continue
                        dpid = struct.unpack_from('<H', zdata_w, dzn * 48 + 26)[0] & 0x3FF
                        dpname = places_w[dpid] if dpid < len(places_w) else ''
                        out.append((dzn, dpname))
        warp_cache[z] = out
        return out

    def _trace_mapped(src_orig: int, dzn: int, visited: frozenset[int] | None = None, depth: int = 0) -> list[int]:
        if visited is None:
            visited = frozenset({src_orig})
        if dzn in mapped_zids and dzn != src_orig:
            return [dzn]
        if depth >= 2 or dzn in visited:
            return []
        nv = visited | {dzn}
        found: list[int] = []
        for d2, _ in _zone_warps(dzn):
            if d2 == src_orig or d2 in nv:
                continue
            if d2 in mapped_zids:
                if d2 not in found:
                    found.append(d2)
            else:
                for r in _trace_mapped(src_orig, d2, nv, depth + 1):
                    if r not in found:
                        found.append(r)
        return found
    return _zone_warps, _trace_mapped


def _index_zone_titles(maps_manifest):
    norm_title_to_zid: dict[str, int] = {}
    for mm in maps_manifest:
        t_low = mm['title'].lower().replace('’', "'")
        norm_title_to_zid[t_low] = int(mm['zid'])
        # Also register base name without trailing parenthetical (first appearance wins, e.g. "(1F)" / "(Main)")
        base_t = re.sub(r'\s*\([^)]*\)\s*$', '', t_low).strip()
        if base_t and base_t not in norm_title_to_zid:
            norm_title_to_zid[base_t] = int(mm['zid'])
    return norm_title_to_zid


def resolve_warp_targets(zid_to_title, maps_manifest, rom_rx, interior_manifest) -> None:
    all_zone_titles = dict(zid_to_title)
    all_zone_titles[32] = 'Castelia City'  # Schematic architectural map rendered at #zone-32
    mapped_zids = set(all_zone_titles.keys())
    norm_title_to_zid = _index_zone_titles(maps_manifest)
    _zone_warps, _trace_mapped = _warp_lookup(mapped_zids, rom_rx)
    def _apply_split_half_label(pin: dict, dest_zid: int) -> None:
        """Rename plain Route N exit/warp labels to the split half's full title."""
        half_ttl = all_zone_titles.get(int(dest_zid))
        if not half_ttl:
            return
        raw = clean_pin_text(pin.get('l', ''))
        low = raw.lower()
        if not any(k in low for k in ('route 20', 'route 4', 'route 14', 'route 6')):
            return
        if low.startswith('← exit') or 'exit (' in low or low.startswith('exit →'):
            pin['l'] = f'Exit → {half_ttl}'
        elif raw[:1] in '→←↑↓➜':
            pin['l'] = f'{raw[0]} {half_ttl}'

    for room in interior_manifest:
        for pin in room['pins']:
            if pin.get('k') == 'warp' and pin.get('tz'):
                pin['tz'] = adjust_split_dest(room['zid'], pin['tz'])

    # All major interiors/sanctuaries now have genuine rendered 3D maps in CHAPTER_MAP_SPECS!
    INTERIOR_TARGETS: dict[str, tuple[str, str]] = {}

    _warp_maps = list(maps_manifest) + list(interior_manifest)
    for mm in _warp_maps:
        zid = int(mm['zid'])
        orig_z = int(mm.get('orig_zid', zid))
        parent_z = int(mm['parent_zid']) if mm.get('parent_zid') not in (None, '') else None
        # Build ROM 2-hop lookup for this zone (exteriors + gate interiors)
        by_dp: dict[str, list[int]] = defaultdict(list)
        warp_src = orig_z if not mm.get('interior') else zid
        for dzn, dpname in _zone_warps(warp_src):
            k_dp = dpname.lower().replace('’', "'")
            for dst in _trace_mapped(warp_src, dzn):
                dst_adj = adjust_split_dest(zid, dst, parent_z)
                if dst_adj != zid and dst_adj not in by_dp[k_dp]:
                    by_dp[k_dp].append(dst_adj)

        for p in mm.get('pins', []):
            if p.get('k') != 'warp':
                continue
            if p.get('iz'):
                continue  # A gate shortcut opens an interior, not a chapter anchor.
            lbl = clean_pin_text(p.get('l', ''))
            clean = re.sub(r'^[→➜←↑↓\s]+', '', lbl)
            clean = re.sub(r'^exit\s*\((.+)\)$', r'\1', clean, flags=re.I)
            clean = clean.strip().lower().replace('’', "'")
            px, py = float(p.get('x', 50.0)), float(p.get('y', 50.0))

            # 1. Explicit tz / th already attached — still re-home split-route bases!
            tz: int | None = int(p['tz']) if p.get('tz') else None
            th: str = str(p.get('th') or '')
            tl: str = str(p.get('tl') or '')
            if tz is not None:
                tz = adjust_split_dest(zid, tz, parent_z)
                # zone-NNN th may still point at the unsplit base
                if th.startswith('zone-'):
                    try:
                        th_z = int(th.split('-', 1)[1])
                        th_adj = adjust_split_dest(zid, th_z, parent_z)
                        if th_adj != th_z:
                            th = f'zone-{th_adj}'
                            tl = all_zone_titles.get(th_adj, tl)
                    except ValueError:
                        pass
            if th and tz is not None and tz in all_zone_titles:
                p['tz'] = tz
                p['th'] = f'zone-{tz}'
                p['tl'] = all_zone_titles.get(tz, tl)
                _apply_split_half_label(p, tz)
                continue
            if th and tz is None:
                if not tl:
                    tl = 'Join Avenue' if th == 'join-avenue' else ('Gym Leader Guide' if th.startswith('boss-') else '')
                p['th'] = th
                if tl:
                    p['tl'] = tl
                continue

            # 2. Directional / multi-gate & special connector disambiguation (uses orig_z so split/postgame revisits match too!)
            if tz is None:
                if zid == 252 and clean == 'skyarrow bridge':
                    # Skyarrow has no guide spread. Only the far door leads across it.
                    tz = 155
                elif orig_z == 62 and clean == 'nimbasa gate':
                    tz = 329 if px < 50.0 else 383
                elif orig_z == 255 and clean == 'bridge gate':
                    tz = 365 if px < 50.0 else 368
                elif orig_z == 120 and clean == 'opelucid gate':
                    tz = 635 if py < 30.0 else (348 if px < 50.0 else 365)
                elif orig_z == 263 and clean == 'bridge gate':
                    tz = 383 if px < 50.0 else 378
                elif orig_z == 1120 and clean == 'ilex forest gate':
                    tz = 1039 if py < 50.0 else 1038
                elif orig_z == 1042 and clean == 'route 36 gate':
                    tz = 1034 if px > 85.0 else 1049
                elif orig_z == 448 and clean == 'virbank gate':
                    tz = 566 if py < 25.0 else 44602
                elif orig_z == 495 and clean in ('castelia city (pier)', 'castelia back alley'):
                    tz = 32
                elif zid == 32601 and clean == 'castelia gate':
                    tz = 32
                elif orig_z == 158 and clean == 'route gate':
                    tz = 326
                elif (zid == 51 or orig_z == 51) and clean.startswith('route 4'):
                    tz = 32601  # Castelia Gate always opens onto Route 4 South
                elif orig_z == 504 and clean == 'relic castle':
                    tz = 160
                elif orig_z == 505 and clean == 'pwt':
                    tz = 191
                elif orig_z == 337 and clean == 'celestial tower':
                    tz = 338
                elif orig_z == 348 and clean == 'bridge gate':
                    tz = 345
                elif orig_z == 345 and clean == 'bridge gate':
                    tz = 348
                elif orig_z == 155 and clean == 'bridge gate':
                    tz = 32
                elif orig_z == 475 and clean == 'victory road':
                    tz = 573
                elif orig_z == 1180 and clean == 'victory road':
                    tz = 1219
                elif orig_z == 378 and clean == 'black gate':
                    tz = 374
                elif orig_z == 376 and clean == 'route 14':
                    tz = 37402
                elif orig_z == 617 and clean == 'mt. silver 1f':
                    tz = 622
                elif orig_z == 622 and clean == 'mt. silver':
                    tz = 617
                elif orig_z == 618 and clean == 'mt. silver cave':
                    tz = 619
                elif clean == 'olivine lighthouse':
                    tz = 1062
                elif clean == 'shopping mall':
                    tz = 350
                elif clean == 'embedded tower':
                    tz = 1248
                elif clean == 'cave of being':
                    tz = 517
                elif clean == 'rumination field':
                    tz = 156
                elif clean == 'join avenue':
                    tz = 490
                elif clean == 'pokéstar studios':
                    tz = 566
                elif clean == 'safari zone gate':
                    tz = 1229
                elif clean == 'lacunosa town':
                    tz = 406
                elif clean == 'plasma frigate':
                    tz = 552
                elif clean == 'pwt':
                    tz = 191
                elif clean == 'gear station':
                    tz = 66
                elif clean == 'musical theater':
                    tz = 77
                elif clean == 'poké transfer lab':
                    tz = 381
                elif clean == 'kyurem\'s cave':
                    tz = 234

            # 3. Non-map interior landmark targets (encounter cards / boss / appendix sections)
            if tz is None and clean in INTERIOR_TARGETS:
                th, tl = INTERIOR_TARGETS[clean]

            # 4. Exact or base title match in rendered maps
            if tz is None and not th and clean in norm_title_to_zid:
                cand = adjust_split_dest(zid, norm_title_to_zid[clean], parent_z)
                if cand != zid:
                    tz = cand

            # 5. Compiled ROM 1/2/3-hop Gate tracer
            if tz is None and not th:
                rom_dests = by_dp.get(clean, [])
                if len(rom_dests) == 1:
                    tz = rom_dests[0]

            if tz is not None:
                tz = adjust_split_dest(zid, tz, parent_z)
            if tz is not None and tz in all_zone_titles:
                p['tz'] = tz
                p['th'] = f'zone-{tz}'
                p['tl'] = all_zone_titles[tz]
                _apply_split_half_label(p, tz)
            elif th:
                p['th'] = th
                p['tl'] = tl


@dataclass
class Atlas:
    maps: list[dict]
    events: dict[str, list[dict]]
    returns: list[dict]
    chapters: dict[str, list[dict]]
    images: dict[str, str]
    interiors: list[dict]
    buildings: dict[int, list[dict]]
    return_order: list[tuple[int, str, str]]
    return_zones: dict[int, dict]
    expected_events: list[tuple[int, str, str, str, str]]


def _split_route_four(expanded_manifest, extra_inserts, mm):
    src_p = MAPS_DIR / mm['file']
    src_pins = mm.get('pins', [])
    # Part 1: Route 4 — South (Ch. 3, Before Burgh / Crustle Roadblock)
    sx0, sy0, sx1, sy1 = 0.0, 79.0, 100.0, 100.0
    sw, sh = _crop_png_file(src_p, MAPS_DIR / 'z_32601.png', sx0, sy0, sx1, sy1, scale_up=1)
    def _r4s_xform(np):
        if np.get('k') == 'event' and 'Colress' in np.get('l', ''):
            np['l'] = 'Crustle Roadblock (Route 4 North Unlocks in Ch. 4)'
            np['s'] = 'Sleeping Crustle block the northern highway! Defeat Burgh in Castelia Gym, then meet Colress here in Chapter 4 to wake them.'
        return np
    s_pins = _remap_split_pins(src_pins, sx0, sy0, sx1, sy1, lambda p: float(p['y']) >= 82.0, _r4s_xform)
    s_pins.append({'k': 'warp', 'c': '→', 'x': 77.3, 'y': 6.0, 'l': '→ Route 4 — North (Ch. 4)', 'tz': 326})
    extra_inserts.append(('ch-3', 99, {
        'ch': 'ch-3', 'zid': 32601, 'orig_zid': 326,
        'title': 'Route 4 — South (Before Crustle Roadblock)',
        'subtitle': 'Pre-Burgh Desert Beach · 4 Lv 19 Trainers & Mystic Water (North Highway Unlocks in Ch. 4)',
        'enc_id': 104, 'enc_methods': ['grass'], 'enc_title': 'Route 4 — South Sand Grass (Pre-Burgh)',
        'region': 'Unova', 'file': 'z_32601.png', 'w': sw, 'h': sh, 'pins': s_pins,
        'split_note': '🚧 <b>Part 1 of 2 (Pre-Burgh):</b> You can explore South Route 4 immediately from Castelia City’s North Gate to battle 4 Lv 19 Trainers, catch early Ground/Dark/Fire counters, and grab <b>Mystic Water</b>. Sleeping Crustle block the road north at <code>E1</code> until you win Burgh’s Insect Badge and return to meet Colress in <a href="#zone-326" style="color:#fde68a;font-weight:800">Chapter 4 (Route 4 — North) →</a>.',
    }))
    # Part 2: Route 4 — North (Ch. 4, Past Crustle Roadblock via Colress)
    nx0, ny0, nx1, ny1 = 0.0, 0.0, 100.0, 87.0
    nw, nh = _crop_png_file(src_p, MAPS_DIR / 'z_326_n.png', nx0, ny0, nx1, ny1, scale_up=1)
    n_pins = _remap_split_pins(src_pins, nx0, ny0, nx1, ny1, lambda p: float(p['y']) <= 85.0)
    # The matrix seam crosses the road well before the visible trail
    # leaves the cropped map. Put the shortcut on the west path mouth.
    for pin in n_pins:
        if pin['k'] == 'warp' and pin.get('tz') == 157:
            pin.pop('tz')
            pin.update(x=3.0, y=100 * 96 / nh, l='← Desert Resort Gate', iz=159)
    n_pins.append({'k': 'warp', 'c': '→', 'x': 77.3, 'y': 96.5, 'l': '→ Route 4 — South (Ch. 3)', 'tz': 32601})
    mm_n = dict(mm)
    mm_n.update({
        'title': 'Route 4 — North (Past Crustle Roadblock)',
        'subtitle': 'Colress Awakening Battle · Mandibuzz · Pyroarite & Road to Desert Resort / Nimbasa',
        'file': 'z_326_n.png', 'w': nw, 'h': nh, 'pins': n_pins,
        'enc_title': 'Route 4 — North & Desert Road',
        'split_note': '⚡ <b>Part 2 of 2 (Post-Burgh):</b> After earning the Insect Badge, meet Colress at <code>E1</code> to awaken the sleeping Crustle and unlock the entire northern boulevard, Desert Resort, and Join Avenue! Looking for the southern Castelia Gate beach? See <a href="#zone-32601" style="color:#fde68a;font-weight:800">Chapter 3 (Route 4 — South) →</a>.',
    })
    expanded_manifest.append(mm_n)


def _split_route_twenty(expanded_manifest, extra_inserts, mm):
    src_p = MAPS_DIR / mm['file']
    src_pins = mm.get('pins', [])
    # Part 1: Route 20 — West (Ch. 1, Floccesy Town -> Floccesy Ranch, Pre-Cheren)
    wx0, wy0, wx1, wy1 = 0.0, 0.0, 54.0, 48.0
    ww, wh = _crop_png_file(src_p, MAPS_DIR / 'z_446_w.png', wx0, wy0, wx1, wy1, scale_up=1)
    def _r20w_keep(p):
        if float(p['x']) > 51.0 or float(p['y']) > 46.0:
            return False
        if p.get('k') == 'event' and ('Team Plasma' in p.get('l', '') or 'Hiker Jerome' in p.get('l', '')):
            return False
        if p.get('k') == 'later':
            return False
        return True
    def _r20w_xform(np):
        if np.get('k') == 'event' and 'without a single' in np.get('s', '').lower():
            np['l'] = 'Hiker Jerome Roadblock (Route 20 East Unlocks in Ch. 2)'
            np['s'] = 'Refuses passage east until you win Cheren’s Basic Badge in Aspertia City Gym!'
        return np
    w_pins = _remap_split_pins(src_pins, wx0, wy0, wx1, wy1, _r20w_keep, _r20w_xform)
    w_pins.append({'k': 'warp', 'c': '→', 'x': 94.0, 'y': 27.0, 'l': '→ Route 20 — East (Ch. 2)', 'tz': 44602})
    mm_w = dict(mm)
    mm_w.update({
        'title': 'Route 20 — West (Floccesy Town to Floccesy Ranch)',
        'subtitle': 'Pre-Cheren Tall Grass & Lv 4–6 Trainers (East Bridge Unlocks After Basic Badge)',
        'file': 'z_446_w.png', 'w': ww, 'h': wh, 'pins': w_pins,
        'enc_methods': ['grass', 'shimmering_grass'], 'enc_title': 'Route 20 — West Tall Grass (Pre-Cheren)',
        'split_note': '🚧 <b>Part 1 of 3 (Pre-Cheren):</b> Explorable before your first Gym Badge—cross the west bridge north to Floccesy Ranch! Hiker Jerome blocks the eastern staircase at <code>E1</code> until you win Cheren’s Basic Badge (<a href="#zone-44602" style="color:#fde68a;font-weight:800">Ch. 2: Route 20 — East →</a>). The southern riverbank opens with Surf in <a href="#zone-44603" style="color:#fde68a;font-weight:800">Ch. 6 →</a>.',
    })
    expanded_manifest.append(mm_w)

    # Part 2: Route 20 — East (Ch. 2, Past Hiker Jerome to Virbank City)
    ex0, ey0, ex1, ey1 = 42.0, 0.0, 100.0, 56.0
    ew, eh = _crop_png_file(src_p, MAPS_DIR / 'z_44602.png', ex0, ey0, ex1, ey1, scale_up=1)
    def _r20e_keep(p):
        if float(p['x']) < 43.0 or float(p['y']) > 46.0:
            return False
        if p.get('k') == 'later':
            return False
        if p.get('l') in ('3× Oran Berry', 'Wise Glasses', 'Lass Isabel', 'Youngster Petey'):
            return False
        if p.get('k') == 'event' and 'without a single' in p.get('s', '').lower():
            return False
        return True
    e_pins = _remap_split_pins(src_pins, ex0, ey0, ex1, ey1, _r20e_keep)
    e_pins.append({'k': 'warp', 'c': '→', 'x': 6.0, 'y': 23.0, 'l': '→ Route 20 — West (Ch. 1)', 'tz': 446})
    extra_inserts.append(('ch-2', 0, {
        'ch': 'ch-2', 'zid': 44602, 'orig_zid': 446,
        'title': 'Route 20 — East (Past Hiker Jerome to Virbank City)',
        'subtitle': 'Opens After Basic Badge · Dark Grass Tutorial, Muscle Band & Virbank Road',
        'enc_id': 129, 'enc_methods': ['dark_grass', 'shimmering_grass'], 'enc_title': 'Route 20 — East Dark Grass (Post-Cheren)',
        'region': 'Unova', 'file': 'z_44602.png', 'w': ew, 'h': eh, 'pins': e_pins,
        'split_note': '⚡ <b>Part 2 of 3 (Post-Cheren):</b> With the Basic Badge in hand, defeat Hiker Jerome at the eastern stairs to reach Cheren’s Dark Grass tutorial (<code>Pecha Berry</code>), grab <b>Muscle Band</b>, watch for Lin’s Volt Switch, and face the twins in a Double Battle. Turn north to challenge Kimya for a <b>Red Card</b> before heading east to Virbank City. (You also chase a Team Plasma Grunt back here after beating Roxie!)',
    }))

    # Part 3: Route 20 — South Riverbank & Cave of Being (Ch. 6, Requires HM03 Surf)
    rx0, ry0, rx1, ry1 = 0.0, 42.0, 100.0, 100.0
    rw, rh = _crop_png_file(src_p, MAPS_DIR / 'z_44603.png', rx0, ry0, rx1, ry1, scale_up=1)
    def _r20s_keep(p):
        if float(p['y']) < 44.0:
            return False
        if p.get('k') == 'event' and 'Team Plasma' in p.get('l', ''):
            return False
        return True
    def _r20s_xform(np):
        # In Ch. 6 you have Surf! Upgrade Surf-only items to claimable item/hidden pins (keep Waterfall gated!)
        if np.get('k') == 'later' and 'Waterfall' not in np.get('hm', ''):
            ok = np.get('ok', 'item')
            hm = np.get('hm', 'Surf')
            np['k'] = 'hidden' if ok == 'hidden' else 'item'
            np['s'] = 'Autumn only (use SELECT → Season)' if 'Autumn' in hm else 'Reached via Surf'
            np.pop('hm', None); np.pop('hc', None); np.pop('ok', None)
        return np
    r_pins = _remap_split_pins(src_pins, rx0, ry0, rx1, ry1, _r20s_keep, _r20s_xform)
    r_pins.append({'k': 'warp', 'c': '→', 'x': 27.0, 'y': 7.0, 'l': '→ Route 20 — West Bridge (Ch. 1)', 'tz': 446})
    extra_inserts.append(('ch-6', 1, {
        'ch': 'ch-6', 'zid': 44603, 'orig_zid': 446,
        'title': 'Route 20 — South Riverbank & Cave of Being (Surf Detour)',
        'subtitle': 'Unlocks w/ HM03 Surf · 4 Lv 38 Pokémon Rangers, Blastoisinite & Autumn Leaf Pickups',
        'enc_id': 129, 'enc_methods': ['surf', 'rippling_surf', 'super_rod', 'rippling_rod'], 'enc_title': 'Route 20 — South Riverbank Waters (Surf & Rod)',
        'region': 'Unova', 'file': 'z_44603.png', 'w': rw, 'h': rh, 'pins': r_pins,
        'split_note': '🌊 <b>Part 3 of 3 (Surf Unlocked in Ch. 6):</b> Once Cheren gifts you <b>HM03 Surf</b> on Route 6, Fly back to Floccesy Town and Surf down Route 20’s river to claim <b>Blastoisinite</b>, battle 4 Lv 38 Pokémon Rangers, switch to Autumn (<code>SELECT → Season</code>) for Rare Candy / Max Revive / Sticky Barb, and visit the Cave of Being!',
    }))


def _split_route_fourteen(expanded_manifest, extra_inserts, mm):
    src_p = MAPS_DIR / mm['file']
    src_pins = mm.get('pins', [])
    # Part 1: Route 14 — Lower Bridges & Trails (Ch. 7, Undella -> Opelucid)
    lx0, ly0, lx1, ly1 = 34.0, 0.0, 100.0, 100.0
    lw, lh = _crop_png_file(src_p, MAPS_DIR / 'z_374_e.png', lx0, ly0, lx1, ly1, scale_up=1)
    def _r14l_keep(p):
        if p.get('k') == 'later' and 'Waterfall' in p.get('hm', ''):
            return False
        if p.get('l') in ('Black Belt Jay', 'Static: Enamorus (Lv 66)', '→ Abundant Shrine'):
            return False
        return float(p['x']) >= 34.0
    l_pins = _remap_split_pins(src_pins, lx0, ly0, lx1, ly1, _r14l_keep)
    l_pins.append({'k': 'warp', 'c': '→', 'x': 6.0, 'y': 56.0, 'l': '→ Route 14 — Waterfall Plateau (Ch. 10)', 'tz': 37402})
    mm_l = dict(mm)
    mm_l.update({
        'title': 'Route 14 — Lower Bridges & Trails',
        'subtitle': 'Undella to Black City Gate · 7 Lv 41–42 Trainers (Upper Waterfall Plateau Unlocks in Ch. 10)',
        'file': 'z_374_e.png', 'w': lw, 'h': lh, 'pins': l_pins,
        'enc_title': 'Route 14 — Lower Trails & River',
        'split_note': '🌊 <b>Part 1 of 2 (Ch. 7):</b> Explore the eastern bridges and coastal paths between Undella Town and Black City’s gate. The western waterfall cliffs (Lv 58 Black Belt Jay, <b>Hawluchanite</b>, <b>Enamorus</b> &amp; Abundant Shrine) require <b>HM05 Waterfall</b> and are covered in <a href="#zone-37402" style="color:#fde68a;font-weight:800">Chapter 10 (Route 14 — Waterfall Plateau) →</a>.',
    })
    expanded_manifest.append(mm_l)

    # Part 2: Route 14 — Upper Waterfall Plateau & Abundant Shrine Entrance (Ch. 10, Requires HM05 Waterfall)
    ux0, uy0, ux1, uy1 = 0.0, 26.0, 58.0, 92.0
    uw, uh = _crop_png_file(src_p, MAPS_DIR / 'z_37402.png', ux0, uy0, ux1, uy1, scale_up=1)
    def _r14u_keep(p):
        if p.get('iz') == 375:  # Black Gate lies outside the lower map crop.
            return True
        if p.get('k') == 'later' and 'Waterfall' in p.get('hm', ''):
            return True
        if p.get('l') in ('Black Belt Jay', 'Static: Enamorus (Lv 66)', '→ Abundant Shrine'):
            return True
        return False
    def _r14u_xform(np):
        if np.get('k') == 'later':
            ok = np.get('ok', 'item')
            np['k'] = 'hidden' if ok == 'hidden' else 'item'
            np['s'] = 'Reached via HM05 Waterfall'
            np.pop('hm', None); np.pop('hc', None); np.pop('ok', None)
        return np
    u_pins = _remap_split_pins(src_pins, ux0, uy0, ux1, uy1, _r14u_keep, _r14u_xform)
    u_pins.append({'k': 'warp', 'c': '→', 'x': 94.0, 'y': 50.0, 'l': '→ Route 14 — Lower Bridges (Ch. 7)', 'tz': 374})
    extra_inserts.append(('ch-10', 13, {
        'ch': 'ch-10', 'zid': 37402, 'orig_zid': 374,
        'title': 'Route 14 — Upper Waterfall Plateau & Shrine Approach',
        'subtitle': 'Requires HM05 Waterfall · Black Belt Jay (Lv 58), Hawluchanite & Enamorus (Lv 66)',
        'enc_id': 122, 'enc_methods': ['dark_grass', 'shimmering_grass'], 'enc_title': 'Route 14 — Upper Plateau Dark Grass',
        'region': 'Unova', 'file': 'z_37402.png', 'w': uw, 'h': uh, 'pins': u_pins,
        'split_note': '💧 <b>Part 2 of 2 (HM05 Waterfall Unlocked):</b> Climb Route 14’s western waterfalls to battle Black Belt Jay (Lv 58), claim <b>Hawluchanite</b>, confront static <b>Enamorus (Lv 66)</b>, and step straight west into <b>Abundant Shrine</b> below!',
    }))


def _split_large_route(expanded_manifest, mm, zid_raw):
    # Split Super-Tall (ar <= 0.36) & Super-Wide (ar >= 3.0) Routes into 2 Crisp Readable Sections (Part 1 -> Part 2 in travel order)!
    _LONG_ROUTE_SPLITS: dict[int, tuple] = {
        # zid: (axis, first_side, split_pct, p1_label, p1_sub, p2_label, p2_sub)
        1036: ('v', 'N', 50.5, 'North', 'Violet Gate to Magnet Train Overpass', 'South', 'Fishing Piers, PokéCenter & Union Cave'),
        1168: ('v', 'N', 50.0, 'North', 'Blackthorn Exit & Upper Ledges', 'South', 'Lower Ledges & Dark Cave'),
        1179: ('v', 'S', 50.0, 'South', 'Tohjo Bridge & Healing House', 'North', 'Cliff Trail & Victory Road Gate'),
        1032: ('v', 'S', 50.0, 'South', 'Cherrygrove Trail & Berry House', 'North', 'Forked Trail & Mr. Pokémon’s House'),
        1039: ('v', 'S', 50.0, 'South', 'Ilex Forest Gate & Surf Cove', 'North', 'Day-Care & Goldenrod Approach'),
        1178: ('h', 'W', 50.0, 'West', 'New Bark Surf Landing & Tohjo Falls', 'East', 'Boardwalk, Whirlpools & Route 26 Bridge'),
        263:  ('h', 'W', 50.0, 'West Span', 'Route 16 Gate Approach', 'East Span', 'Route 15 Gate Approach'),
        1050: ('h', 'W', 50.0, 'West', 'Ecruteak Gate & Mt. Mortar West', 'East', 'Mt. Mortar East & Mahogany Trail'),
        253:  ('h', 'E', 50.0, 'East Span', 'Route 5 / Nimbasa Approach', 'West Span', 'Driftveil City Entry'),
        589:  ('h', 'W', 50.0, 'West', 'Ruins & Waterfall Basin', 'East', 'Cliff Bridge & League Ascent'),
    }
    if zid_raw in _LONG_ROUTE_SPLITS and (MAPS_DIR / mm['file']).exists():
        axis, first_side, sp_t, p1_lbl, p1_sub, p2_lbl, p2_sub = _LONG_ROUTE_SPLITS[zid_raw]
        src_p = MAPS_DIR / mm['file']
        src_pins = mm.get('pins', [])
        ov = 1.5
        p2_zid = zid_raw * 100 + 2
        base_title = mm['title']
        if axis == 'v':
            box_n = (0.0, 0.0, 100.0, min(100.0, sp_t + ov))
            box_s = (0.0, max(0.0, sp_t - ov), 100.0, 100.0)
            keep_n = lambda p, _t=sp_t: float(p['y']) < _t
            keep_s = lambda p, _t=sp_t: float(p['y']) >= _t
            if first_side == 'N':
                b1, k1, seam1 = box_n, keep_n, (50.0, 96.5)
                b2, k2, seam2 = box_s, keep_s, (50.0, 3.5)
            else:
                b1, k1, seam1 = box_s, keep_s, (50.0, 3.5)
                b2, k2, seam2 = box_n, keep_n, (50.0, 96.5)
        else:
            box_w = (0.0, 0.0, min(100.0, sp_t + ov), 100.0)
            box_e = (max(0.0, sp_t - ov), 0.0, 100.0, 100.0)
            keep_w = lambda p, _t=sp_t: float(p['x']) < _t
            keep_e = lambda p, _t=sp_t: float(p['x']) >= _t
            if first_side == 'W':
                b1, k1, seam1 = box_w, keep_w, (96.0, 50.0)
                b2, k2, seam2 = box_e, keep_e, (4.0, 50.0)
            else:
                b1, k1, seam1 = box_e, keep_e, (4.0, 50.0)
                b2, k2, seam2 = box_w, keep_w, (96.0, 50.0)

        f1 = f'z_{zid_raw}_p1.png'
        f2 = f'z_{zid_raw}_p2.png'
        w1, h1 = _crop_png_file(src_p, MAPS_DIR / f1, *b1, scale_up=1)
        w2, h2 = _crop_png_file(src_p, MAPS_DIR / f2, *b2, scale_up=1)
        pins1 = _remap_split_pins(src_pins, *b1, k1)
        pins2 = _remap_split_pins(src_pins, *b2, k2)
        pins1.append({'k': 'warp', 'c': '→', 'x': seam1[0], 'y': seam1[1], 'l': f'→ {p2_lbl}', 's': f'{base_title} — {p2_lbl}', 'tz': p2_zid})
        pins2.append({'k': 'warp', 'c': '→', 'x': seam2[0], 'y': seam2[1], 'l': f'→ {p1_lbl}', 's': f'{base_title} — {p1_lbl}', 'tz': zid_raw})

        mm1 = dict(mm)
        mm1.update({
            'title': f'{base_title} — {p1_lbl}',
            'subtitle': p1_sub,
            'file': f1, 'w': w1, 'h': h1, 'pins': pins1,
            'split_note': f'🗺 <b>Part 1 of 2 ({p1_lbl}):</b> <a href="#zone-{p2_zid}" style="color:#fde68a;font-weight:800">{base_title} — {p2_lbl} →</a>',
        })
        mm2 = dict(mm)
        mm2.update({
            'zid': p2_zid, 'orig_zid': zid_raw,
            'title': f'{base_title} — {p2_lbl}',
            'subtitle': p2_sub,
            'enc_id': -1,
            'file': f2, 'w': w2, 'h': h2, 'pins': pins2,
            'split_note': f'🗺 <b>Part 2 of 2 ({p2_lbl}):</b> <a href="#zone-{zid_raw}" style="color:#fde68a;font-weight:800">{base_title} — {p1_lbl} ↑</a>',
        })
        expanded_manifest.append(mm1)
        expanded_manifest.append(mm2)
        return

    # Split Massive L-Shaped / Dense Routes (huge unreachable forest corners + 20-34 pins) into 2 Zoomed Halves!
    _L_ROUTE_SPLITS: dict[int, tuple] = {
        # zid: (b1, k1, seam1, p1_lbl, p1_sub, b2, k2, seam2, p2_lbl, p2_sub)
        475: (
            (68.0, 0.0, 100.0, 100.0), lambda p: float(p.get('ax', p['x'])) >= 72.0, (12.0, 16.0),
            'East River Canyon', 'Giant Chasm Exit North to Waterfall Bridge & Hidden Grotto',
            (0.0, 0.0, 75.0, 46.0), lambda p: float(p.get('ax', p['x'])) < 72.0, (94.0, 42.0),
            'North Highland Plateau', 'Strength Puzzles, Azelf Cavern & Victory Road Badge Gate',
        ),
        370: (
            (22.0, 48.0, 100.0, 100.0), lambda p: (float(p.get('ay', p['y'])) >= 50.0 and float(p.get('ax', p['x'])) >= 25.0), (26.0, 6.0),
            'South Coast & Coves', 'Undella Beach, Flute NPC, Coves & TM29 Psychic',
            (0.0, 0.0, 56.0, 62.0), lambda p: not (float(p.get('ay', p['y'])) >= 50.0 and float(p.get('ax', p['x'])) >= 25.0), (66.0, 94.0),
            'North Cliffs & Lacunosa Trail', 'Cobalion, 2 Hidden Grottos, Charizardite X/Y & Giant Chasm Path',
        ),
        331: (
            (45.0, 0.0, 100.0, 100.0), lambda p: (float(p.get('ax', p['x'])) >= 70.0 or float(p.get('ay', p['y'])) >= 44.0), (14.0, 32.0),
            'East River Bridges', 'Driftveil Entry North Past Wooden Bridges & Mistralton Cave',
            (0.0, 0.0, 70.0, 46.0), lambda p: not (float(p.get('ax', p['x'])) >= 70.0 or float(p.get('ay', p['y'])) >= 44.0), (92.0, 76.0),
            'North-West Trail & Lab', 'Season Research Lab, Sceptilite / Victreebelite & Chargestone Approach',
        ),
        337: (
            (0.0, 0.0, 50.0, 100.0), lambda p: float(p.get('ax', p['x'])) <= 48.0, (92.0, 32.0),
            'West Trail & Celestial Tower', 'Mistralton Entry North to Hidden Grotto, Absolite & Celestial Tower',
            (36.0, 0.0, 100.0, 44.0), lambda p: float(p.get('ax', p['x'])) > 48.0, (8.0, 74.0),
            'North-East Beams & Marsh', 'Elevated Beams, TM81 X-Scissor & Twist Mountain Approach',
        ),
        155: (
            (50.0, 4.0, 100.0, 88.0), lambda p: float(p.get('ax', p['x'])) >= 53.0, (8.0, 48.0),
            'East Highway & River', 'Outer Forest Entry, Highway Overpass, TM22 & Rumination Field',
            (4.0, 6.0, 60.0, 96.0), lambda p: float(p.get('ax', p['x'])) < 53.0, (92.0, 46.0),
            'West Woods & Moss Rock', 'Moss Rock, Hidden Grotto, TM86 Grass Knot & Static Zarude',
        ),
    }
    if zid_raw in _L_ROUTE_SPLITS and (MAPS_DIR / mm['file']).exists():
        b1, k1, seam1, p1_lbl, p1_sub, b2, k2, seam2, p2_lbl, p2_sub = _L_ROUTE_SPLITS[zid_raw]
        src_p = MAPS_DIR / mm['file']
        src_pins = mm.get('pins', [])
        p2_zid = zid_raw * 100 + 2
        base_title = mm['title']
        f1 = f'z_{zid_raw}_p1.png'
        f2 = f'z_{zid_raw}_p2.png'
        w1, h1 = _crop_png_file(src_p, MAPS_DIR / f1, *b1, scale_up=1)
        w2, h2 = _crop_png_file(src_p, MAPS_DIR / f2, *b2, scale_up=1)
        pins1 = _remap_split_pins(src_pins, *b1, k1)
        pins2 = _remap_split_pins(src_pins, *b2, k2)
        pins1.append({'k': 'warp', 'c': '→', 'x': seam1[0], 'y': seam1[1], 'l': f'→ {p2_lbl}', 's': f'{base_title} — {p2_lbl}', 'tz': p2_zid})
        pins2.append({'k': 'warp', 'c': '→', 'x': seam2[0], 'y': seam2[1], 'l': f'→ {p1_lbl}', 's': f'{base_title} — {p1_lbl}', 'tz': zid_raw})
        mm1 = dict(mm)
        mm1.update({
            'title': f'{base_title} — {p1_lbl}',
            'subtitle': p1_sub,
            'file': f1, 'w': w1, 'h': h1, 'pins': pins1,
            'split_note': f'🗺 <b>Part 1 of 2 ({p1_lbl}):</b> <a href="#zone-{p2_zid}" style="color:#fde68a;font-weight:800">{base_title} — {p2_lbl} →</a>',
        })
        mm2 = dict(mm)
        mm2.update({
            'zid': p2_zid, 'orig_zid': zid_raw,
            'title': f'{base_title} — {p2_lbl}',
            'subtitle': p2_sub,
            'enc_id': -1,
            'file': f2, 'w': w2, 'h': h2, 'pins': pins2,
            'split_note': f'🗺 <b>Part 2 of 2 ({p2_lbl}):</b> <a href="#zone-{zid_raw}" style="color:#fde68a;font-weight:800">{base_title} — {p1_lbl} ↑</a>',
        })
        expanded_manifest.append(mm1)
        expanded_manifest.append(mm2)
        return

    expanded_manifest.append(mm)


def _expand_routes(_MAP_CHAPTER_RELOCATE, interior_manifest):
    raw_manifest = json.loads(MAPS_MANIFEST.read_text(encoding='utf-8'))
    expanded_manifest: list[dict] = []
    extra_inserts: list[tuple[str, int, dict]] = []  # (target_ch, position_idx_hint, mm_dict)

    for mm in raw_manifest:
        zid_raw = int(mm['zid'])
        if mm.get('interior'):
            interior_manifest.append(mm)
            continue
        if zid_raw in _MAP_CHAPTER_RELOCATE:
            mm['ch'] = _MAP_CHAPTER_RELOCATE[zid_raw]
        if zid_raw == 614:
            # Early-chapter framing (postgame Keldeo hunt moves to the Ch. 10 return atlas).
            mm['subtitle'] = 'After training at Alder’s house · Wild Grass & Seasonal Pond'
            mm['enc_title'] = 'Pledge Grove (Early Forest)'

        # Split Multi-Part Gated Routes into Literally Cropped Maps, Pins, Trainers & Encounters!
        if zid_raw == 326 and (MAPS_DIR / mm['file']).exists():
            _split_route_four(expanded_manifest, extra_inserts, mm)
            continue

        if zid_raw == 446 and (MAPS_DIR / mm['file']).exists():
            _split_route_twenty(expanded_manifest, extra_inserts, mm)
            continue

        if zid_raw == 374 and (MAPS_DIR / mm['file']).exists():
            _split_route_fourteen(expanded_manifest, extra_inserts, mm)
            continue

        _split_large_route(expanded_manifest, mm, zid_raw)
    return expanded_manifest, extra_inserts


def _order_routes(expanded_manifest, extra_inserts):
    # Add clickable Ferry / Cargo Plane / Gate transit warps that aren't plain door-to-exterior warps in a/1/2/6
    for mm in expanded_manifest:
        _mz = int(mm['zid'])
        _mp = mm.get('pins', [])
        if _mz == 448:  # Virbank City: Ferry boat -> Castelia City + Gate links!
            for p in _mp:
                if p.get('k') == 'warp' and 'Virbank Gate' in p.get('l', ''):
                    if float(p['x']) < 20.0:
                        p['l'] = '← Route 20 — East'
                        p['tz'] = 44602
                    else:
                        p['l'] = '↑ Pokéstar Studios'
                        p['tz'] = 566
            _mp.append({'k': 'warp', 'c': '→', 'x': 88.0, 'y': 68.0, 'l': '⛵ Castelia City (Ferry)', 's': 'Board Roxie’s dad’s boat after beating Roxie & Team Plasma to sail to Castelia City!', 'tz': 32})
        elif _mz == 107:  # Mistralton City: Cargo Plane -> Lentimas Town
            _mp.append({'k': 'warp', 'c': '→', 'x': 43.0, 'y': 40.0, 'l': '✈ Lentimas Town (Plane)', 's': 'Talk to Skyla & Prof. Juniper in the Cargo Terminal after Badge #6 to fly to Lentimas Town!', 'tz': 458})
        elif _mz == 1024:  # Olivine City: S.S. Aqua Harbor -> Unova Ferry
            _mp.append({'k': 'warp', 'c': '→', 'x': 39.5, 'y': 90.5, 'l': '⛵ Unova Ferry (Castelia)', 's': 'Return ferry to Unova (Castelia City Harbor)', 'tz': 32})
        elif _mz == 62:  # Nimbasa City: Join Avenue + Route 5 / Route 16 gate links
            for p in _mp:
                if p.get('k') != 'warp':
                    continue
                if 'Join Avenue' in p.get('l', ''):
                    p['tz'] = 490
                    p.pop('th', None)
                elif 'Nimbasa Gate' in p.get('l', ''):
                    if float(p['x']) < 25.0:
                        p['l'] = '← Route 5 (Gate)'
                        p['tz'] = 329
                    else:
                        p['l'] = '→ Route 16 (Gate)'
                        p['tz'] = 383
        elif _mz == 427:  # Aspertia City -> Route 19 via Gate
            for p in _mp:
                if p.get('k') == 'warp' and 'Aspertia Gate' in p.get('l', ''):
                    p['l'] = '↑ Route 19 (Gate)'
                    p['tz'] = 437
        elif _mz == 437:  # Route 19 -> Aspertia City via Gate
            for p in _mp:
                if p.get('k') == 'warp' and 'Aspertia Gate' in p.get('l', ''):
                    p['l'] = '↓ Aspertia City (Gate)'
                    p['tz'] = 427
        elif _mz == 445:  # Floccesy Ranch -> Route 20 — West (seamless south bridge exit)
            if not any(p.get('k') == 'warp' and p.get('tz') == 446 for p in _mp):
                _mp.append({'k': 'warp', 'c': '→', 'x': 71.3, 'y': 95.5, 'l': '↓ Route 20 — West', 'tz': 446})

    # Build final ordered maps_manifest & maps_by_ch with split parts placed in exact chronological slots!
    by_ch_tmp: dict[str, list[dict]] = defaultdict(list)
    for mm in expanded_manifest:
        by_ch_tmp[mm['ch']].append(mm)
    for tch, pos_hint, smm in extra_inserts:
        lst = by_ch_tmp[tch]
        if tch == 'ch-10':
            # Place Route 14 Waterfall Plateau right before Abundant Shrine (z376)!
            idx_sh = next((i for i, x in enumerate(lst) if int(x['zid']) == 376), len(lst))
            lst.insert(idx_sh, smm)
        elif pos_hint <= 0:
            lst.insert(0, smm)
        elif pos_hint < len(lst):
            lst.insert(pos_hint, smm)
        else:
            lst.append(smm)
    return by_ch_tmp


def _register_maps(by_ch_tmp, get_item_icon, interior_manifest, interiors_by_parent, map_img_b64, maps_by_ch, maps_manifest):
    # Extract Chapter 10 Postgame-only pins out of Ch. 1-9 maps so early chapters stay 100% spoiler-free,
    # and build story-ordered Postgame Return Maps (reusing existing map images at 0 KB overhead!) for Ch. 10.
    pg_return_by_orig_zid: dict[int, dict] = {}
    _PG_RETURN_VISIT_ORDER: list[tuple[int, str, str]] = [
        (427, 'Wave 1 · Immediate Champion Return', 'Professor Oak spawns at Aspertia Lookout with Oak’s Letter (unlocks Flower Paradise / Shaymin)'),
        (329, 'Wave 1 · Immediate Champion Return', 'Postgame Rematch with Gym Leader Cheren (Lv 58) right outside Nimbasa/Driftveil'),
        (465, 'Wave 1 · Immediate Champion Return', 'Pokémon Ranger Kate spawns on the northeast boardwalk with the Mythical Manaphy Egg'),
        (412, 'Wave 1 · Immediate Champion Return', 'Hugh’s Postgame scene awards HM06 Dive (unlocks Abyssal Ruins / Kyogre) + Big Pearl'),
        (614, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Keldeo & Zacian (Lv 66) plus Rusted Sword in Pledge Grove (west of Floccesy)'),
        (158, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Ting-Lu (Lv 66) awakens in the desert sands'),
        (385, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Tapu Lele (Lv 66) appears deep inside Lostlorn Forest'),
        (504, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Hoopa (Lv 66) & Prison Bottle spawn in Relic Passage'),
        (195, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Zapdos (Lv 66) roosts on Chargestone Cave 1F'),
        (197, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Regieleki (Lv 66) sparks in Chargestone Cave B2F'),
        (458, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Chi-Yu (Lv 66) appears near Lentimas Town'),
        (461, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Moltres (Lv 66) perches on Reversal Mountain’s outer rim'),
        (255, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Calyrex (Lv 66) & Reins of Unity spawn at Village Bridge'),
        (475, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Azelf (Lv 66) awaits along Route 23'),
        (516, 'Wave 3 · Lv 66 Dimensional & Cosmic Climax', 'Static Palkia (Lv 66) & Postgame Plasma Frigate Colress Rematch (Lv 66)'),
        (232, 'Wave 3 · Lv 66 Dimensional & Cosmic Climax', 'Static Articuno (Lv 66), Solgaleo/Lunala (Lv 66) & Gift Poipole (Lv 40 after 5 Ultra Space runs)'),
    ]

    def _is_ch10_pg_pin(ch_str: str, pin_d: dict) -> bool:
        if not ch_str.startswith('ch-'):
            return False
        cnum = int(ch_str.split('-')[1]) if ch_str.split('-')[1].isdigit() else 99
        if cnum > 9 or pin_d.get('k') != 'postgame':
            return False
        ul = str(pin_d.get('unlock', '')).lower()
        return ('chapter 10' in ul) or ('postgame' in ul)

    def _promote_pg_pin(pin_d: dict, counters: dict[str, int]) -> dict:
        np = dict(pin_d)
        lbl_l = str(np.get('l', '')).lower()
        ul_raw = str(np.get('unlock', '')).strip()
        ul_clean = re.sub(r'^Chapter 10\s*·\s*Postgame\s*\(([^)]+)\)\s*$', r'\1', ul_raw).strip()
        if ul_clean.lower() in ('unova champion', 'chapter 10 · postgame', ''):
            ul_clean = 'Unlocked in Chapter 10 (Unova Champion)'
        np['s'] = ul_clean
        np.pop('unlock', None)
        if lbl_l.startswith('static:') or lbl_l.startswith('gift:'):
            np['k'] = 'gift' if lbl_l.startswith('gift:') else 'static'
            counters['sp'] += 1
            np['c'] = f'★{counters["sp"]}'
        elif 'battle:' in lbl_l:
            np['k'] = 'event'
            counters['ev'] += 1
            np['c'] = f'E{counters["ev"]}'
        else:
            np['k'] = 'item'
            counters['it'] += 1
            np['c'] = str(counters['it'])
        return np

    for ch_k, lst in by_ch_tmp.items():
        for mm in lst:
            _declutter_map_pins(mm)
            # Extract Chapter 10 postgame-only pins AFTER decluttering tags them, keeping Ch. 1-9 maps 100% spoiler-free!
            _extracted_pg = [dict(p) for p in mm.get('pins', []) if _is_ch10_pg_pin(ch_k, p)]
            if _extracted_pg:
                mm['pins'] = [p for p in mm.get('pins', []) if not _is_ch10_pg_pin(ch_k, p)]
                orig_z = int(mm.get('orig_zid') or mm['zid'])
                if orig_z not in pg_return_by_orig_zid:
                    # Deduplicate identical battle trigger tiles (e.g. Seaside Cave B1F Colress)
                    seen_lbls: set[str] = set()
                    dedup_pg: list[dict] = []
                    ctrs = {'sp': 0, 'ev': 0, 'it': 0}
                    for ep in _extracted_pg:
                        lk_d = str(ep.get('l', '')).strip().lower()
                        if lk_d in seen_lbls and 'battle:' in lk_d:
                            continue
                        seen_lbls.add(lk_d)
                        dedup_pg.append(_promote_pg_pin(ep, ctrs))
                    # Keep orientation warps on the return map
                    wp_copies = [dict(p) for p in mm.get('pins', []) if p.get('k') == 'warp']
                    pg_mm = {
                        'zid': 90000 + orig_z,
                        'orig_zid': orig_z,
                        'img_zid': orig_z,
                        'ch': 'ch-10',
                        'title': mm['title'],
                        'subtitle': f'Postgame Return Visit (Originally {ch_k.upper().replace("CH-", "Ch. ")})',
                        'file': mm['file'],
                        'w': mm['w'],
                        'h': mm['h'],
                        'enc_id': -1,
                        'pins': dedup_pg + wp_copies,
                        'is_pg_return': True,
                    }
                    _declutter_map_pins(pg_mm)
                    pg_return_by_orig_zid[orig_z] = pg_mm
            if int(mm['zid']) == 495 and mm.get('variants'):
                # Castelia Sewers: in the default Autumn/Winter (Drained) variant, the lower canals are dry
                # and all 9 canal pickups are reachable on foot without Surf; in Spring/Summer (Flooded),
                # those exact 9 lower-canal pickups require Surf! Keep 1:1 pin indices so tracker keys stay synced.
                next_it_n = sum(1 for p in mm.get('pins', []) if p.get('k') == 'item') + 1
                next_hi_n = sum(1 for p in mm.get('pins', []) if p.get('k') == 'hidden') + 1
                drained_pins: list[dict] = []
                flooded_pins: list[dict] = []
                for p in mm.get('pins', []):
                    if p.get('k') == 'later' and 'Autumn/Winter' in str(p.get('hm', '')):
                        pf = dict(p)
                        pf['hm'] = 'Surf'
                        pf['hc'] = 'Ch. 6 (Route 6) — or switch to Autumn/Winter (SELECT)'
                        flooded_pins.append(pf)
                        pd = dict(p)
                        pd.pop('hm', None)
                        pd.pop('hc', None)
                        orig_k = pd.pop('ok', 'item')
                        if orig_k == 'hidden':
                            pd['k'] = 'hidden'
                            pd['c'] = f'H{next_hi_n}'
                            pd['s'] = 'Dowsing Machine · Lower Canal (on foot in Autumn/Winter; Surf in Spring/Summer)'
                            next_hi_n += 1
                        else:
                            pd['k'] = 'item'
                            pd['c'] = str(next_it_n)
                            pd['s'] = 'Lower Canal (on foot in Autumn/Winter; Surf in Spring/Summer)'
                            next_it_n += 1
                        drained_pins.append(pd)
                    else:
                        drained_pins.append(dict(p))
                        flooded_pins.append(dict(p))
                mm['pins'] = drained_pins
                mm['var_pins'] = {'495': drained_pins, '495_v1': flooded_pins}
            p = MAPS_DIR / mm['file']
            if p.exists():
                maps_manifest.append(mm)
                maps_by_ch[mm['ch']].append(mm)
                map_img_b64[str(mm['zid'])] = str(p)
                for v in mm.get('variants', []):
                    vk = str(v['k'])
                    vp = MAPS_DIR / v['file']
                    if vk not in map_img_b64 and vp.exists():
                        map_img_b64[vk] = str(vp)
                for pin in mm.get('pins', []):
                    if pin.get('it'):
                        get_item_icon(pin['it'])
                    for _bl, bit in pin.get('its', []):
                        if bit:
                            get_item_icon(bit)

    # Register story-ordered Chapter 10 Postgame Return Maps (zero duplicate image encoding!)
    pg_return_maps_ordered: list[dict] = []
    _seen_pg_z: set[int] = set()
    for _pz, _pwave, _psub in _PG_RETURN_VISIT_ORDER:
        if _pz in pg_return_by_orig_zid:
            _pmm = pg_return_by_orig_zid[_pz]
            _pmm['pg_wave'] = _pwave
            _pmm['subtitle'] = _psub
            pg_return_maps_ordered.append(_pmm)
            _seen_pg_z.add(_pz)
    for _pz, _pmm in sorted(pg_return_by_orig_zid.items()):
        if _pz not in _seen_pg_z:
            _pmm['pg_wave'] = 'Postgame Return Visit'
            pg_return_maps_ordered.append(_pmm)
    for _pmm in pg_return_maps_ordered:
        maps_manifest.append(_pmm)
        for pin in _pmm.get('pins', []):
            if pin.get('it'):
                get_item_icon(pin['it'])

    # Register modal-only building interiors (images + item icons; decluttered like route maps)
    _int_kept: list[dict] = []
    for _imm in interior_manifest:
        _ip = MAPS_DIR / _imm['file']
        if not _ip.exists():
            continue
        _declutter_map_pins(_imm)
        map_img_b64[str(_imm['zid'])] = str(_ip)
        for pin in _imm.get('pins', []):
            if pin.get('it'):
                get_item_icon(pin['it'])
            for _bl, bit in pin.get('its', []):
                if bit:
                    get_item_icon(bit)
        _int_kept.append(_imm)
        interiors_by_parent[int(_imm.get('parent_zid', 0))].append(_imm)
    interior_manifest[:] = _int_kept
    return pg_return_by_orig_zid, _PG_RETURN_VISIT_ORDER, pg_return_maps_ordered


def _wire_events(interior_manifest, maps_manifest):
    # Normalize, deduplicate, chronologically order & wire EVERY map `k == 'event'` pin to its woven walkthrough beat!
    woven_events_by_ch: dict[str, list[dict]] = defaultdict(list)
    all_expected_event_pins: list[tuple[int, str, str, str, str]] = []  # (zid, code, label, anchor, ch)

    def _normalize_map_events(mm_obj: dict) -> None:
        zid_i = int(mm_obj['zid'])
        pins_orig = list(mm_obj.get('pins', []))
        raw_ev = [p for p in pins_orig if p.get('k') == 'event']
        if not raw_ev:
            return
        non_ev = [p for p in pins_orig if p.get('k') != 'event']
        specs = MAP_EVENT_SPECS.get(zid_i, [])
        drops = DROP_DUPLICATE_EVENT_PINS.get(zid_i, [])

        # Drop bogus duplicate trigger/NPC ghost pins first (keeping one copy when both share identical text)
        filtered_ev: list[dict] = []
        seen_drop_keep: set[tuple[str, str]] = set()
        for p in raw_ev:
            pl = str(p.get('l', ''))
            ps = str(p.get('s', ''))
            dropped = False
            for dl, ds in drops:
                if dl.lower() in pl.lower() and (not ds or ds.lower() in ps.lower()):
                    if zid_i == 324 and (dl, ds) not in seen_drop_keep:
                        seen_drop_keep.add((dl, ds))
                        break
                    dropped = True
                    break
            if not dropped:
                filtered_ev.append(p)

        used_idx: set[int] = set()
        ordered_ev: list[dict] = []
        for spec in specs:
            ml, ms = spec['match']
            match_i = -1
            for idx_e, p in enumerate(filtered_ev):
                if idx_e in used_idx:
                    continue
                pl = str(p.get('l', ''))
                ps = str(p.get('s', ''))
                if (not ml or ml.lower() in pl.lower()) and (not ms or ms.lower() in ps.lower()):
                    match_i = idx_e
                    break
            if match_i < 0:
                continue
            used_idx.add(match_i)
            ep = dict(filtered_ev[match_i])
            code_num = len(ordered_ev) + 1
            code_s = f'E{code_num}'
            ep['c'] = code_s
            ep['l'] = spec['label']
            ep['s'] = spec['sub']
            if spec.get('link_to'):
                anchor_id = str(spec['link_to'])
                ep['ea'] = anchor_id
            else:
                anchor_id = f'ev-{zid_i}-{code_s.lower()}'
                ep['ea'] = anchor_id
                beat_d = dict(spec['beat'])
                beat_d['ev_id'] = anchor_id
                beat_d['ev_zid'] = zid_i
                beat_d['ev_code'] = code_s
                beat_d['ev_zone_title'] = mm_obj.get('title', '')
                woven_events_by_ch[beat_d['ch']].append(beat_d)
            ordered_ev.append(ep)
            all_expected_event_pins.append((zid_i, code_s, ep['l'], anchor_id, mm_obj.get('ch', '')))

        # Keep any unmatched event pins so the build-time gate immediately reports any forgotten pin
        for idx_e, p in enumerate(filtered_ev):
            if idx_e not in used_idx:
                ep = dict(p)
                ep['c'] = f'E{len(ordered_ev) + 1}'
                ordered_ev.append(ep)
                all_expected_event_pins.append((zid_i, ep['c'], ep.get('l', ''), ep.get('ea', ''), mm_obj.get('ch', '')))

        mm_obj['pins'] = ordered_ev + non_ev
        if mm_obj.get('var_pins'):
            for _vk, _vlist in list(mm_obj['var_pins'].items()):
                _v_nonev = [vp for vp in _vlist if vp.get('k') != 'event']
                mm_obj['var_pins'][_vk] = [dict(x) for x in ordered_ev] + _v_nonev

    for _mm_ev in maps_manifest:
        _normalize_map_events(_mm_ev)

    # Wire `ea` / curated labels onto modal interior event pins that have MAP_EVENT_SPECS
    # (client-side interior keys are JS-built, so these stay out of Gate 4's static-HTML checks).
    def _wire_interior_event_links(mm_obj: dict) -> None:
        zid_i = int(mm_obj['zid'])
        specs = MAP_EVENT_SPECS.get(zid_i)
        if not specs:
            return
        pins = list(mm_obj.get('pins', []))
        used_idx: set[int] = set()
        for spec in specs:
            ml, ms = spec['match']
            for idx_e, p in enumerate(pins):
                if idx_e in used_idx or p.get('k') != 'event':
                    continue
                pl = str(p.get('l', ''))
                ps = str(p.get('s', ''))
                if (not ml or ml.lower() in pl.lower()) and (not ms or ms.lower() in ps.lower()):
                    used_idx.add(idx_e)
                    ep = dict(p)
                    ep['l'] = spec['label']
                    ep['s'] = spec['sub']
                    if spec.get('link_to'):
                        ep['ea'] = str(spec['link_to'])
                    pins[idx_e] = ep
                    break
        mm_obj['pins'] = pins

    for _imm_ev in interior_manifest:
        _wire_interior_event_links(_imm_ev)

    # Sanitize any remaining modal interior event pins whose ROM-scraped subtitle is a
    # bare 1-word NPC greeting ("Hey!", "Ow...", "Wait! Wait!") or truncated dialogue line.
    _STORY_ITEM_EV_RE = re.compile(r'^Story Event\s*\((.+)\)\s*$', re.IGNORECASE)
    _BARE_NPC_SUB_RE = re.compile(
        r'^(?:[A-Za-z]+:\s*)?(?:hey!?|hee+y!?|ow\.+|wait!?\s*wait!?|hello!?|whoa!?|hi!?|um\.+|hm+\.+)$',
        re.IGNORECASE,
    )

    def _sanitize_interior_event_pins(mm_obj: dict) -> None:
        room_ttl = str(mm_obj.get('title') or '').strip()
        room_low = room_ttl.lower()
        for p in mm_obj.get('pins', []):
            if p.get('k') != 'event':
                continue
            lbl = str(p.get('l') or '').strip()
            sub = str(p.get('s') or '').strip()
            m_item = _STORY_ITEM_EV_RE.match(lbl)
            is_truncated = sub.endswith((',', '...')) or (len(sub) > 20 and sub.endswith((' you', ' the', ' which', ' your')))
            is_unhelpful = (not sub) or len(sub) < 16 or bool(_BARE_NPC_SUB_RE.match(sub)) or is_truncated
            if m_item:
                it_nm = m_item.group(1).strip()
                if is_unhelpful or it_nm.lower() not in sub.lower():
                    if 'gate' in room_low:
                        p['s'] = f'Gate attendant gifts a free {it_nm}.'
                    elif 'gym' in room_low and it_nm.lower() == 'fresh water':
                        p['s'] = 'Gym guide welcomes you with a free Fresh Water.'
                    elif 'gym' in room_low:
                        p['s'] = f'Gym NPC gifts a free {it_nm}.'
                    else:
                        p['s'] = f'Talk to the NPC here to receive a free {it_nm}.'
            elif lbl == 'Full Party Healer':
                if is_unhelpful or 'heal' not in sub.lower() and 'rest' not in sub.lower():
                    p['s'] = 'Talk to the NPC here for a free full party HP & PP heal.'
            elif lbl == 'Story Event' and (not sub or len(sub) < 16 or bool(_BARE_NPC_SUB_RE.match(sub))):
                p['s'] = f'Scripted NPC event inside {room_ttl}.' if room_ttl else 'Scripted NPC event.'

    for _imm_ev in interior_manifest:
        _sanitize_interior_event_pins(_imm_ev)
    return woven_events_by_ch, all_expected_event_pins


def _classify_story_pins(interior_manifest, maps_manifest):
    # Story / scripted battles must not appear as Route Trainer T-pins (Hugh #1 empty-team bug class).
    # Drop those trainer pins; if the map has no covering Event pin yet, promote one Event Battle
    # marker that jumps to the dossier / mini-boss card.
    _story_tr_meta: dict[int, tuple[str, str, str]] = {}  # tid -> (anchor, title, group_key)
    for _scl in CHAPTER_STORY_DOSSIERS.values():
        for _d in _scl:
            _tids = [int(_t) for _t in (_d.get('trainer_ids') or _d.get('tids') or [])]
            if not _tids:
                continue
            _anchor = str(_d.get('anchor') or f'sd-tr-{_tids[0]}')
            _title = str(_d.get('title') or 'Story Battle')
            for _t in _tids:
                _story_tr_meta[_t] = (_anchor, _title, _anchor)
    for _scl in SCRIPTED_ENCOUNTERS.values():
        for _sc in _scl:
            _tids = [int(_t) for _t in (_sc.get('tids') or _sc.get('trainer_ids') or [])]
            if not _tids:
                continue
            _anchor = str(_sc.get('anchor') or f'mb-tr-{_tids[0]}')
            _title = str(_sc.get('title') or 'Event Battle')
            for _t in _tids:
                _story_tr_meta.setdefault(_t, (_anchor, _title, _anchor))

    def _event_covers_story(pins: list[dict], anchor: str, title: str, name_hint: str) -> bool:
        title_l = title.lower()
        hint_l = name_hint.lower()
        for _p in pins:
            if _p.get('k') != 'event':
                continue
            if str(_p.get('ea') or '') == anchor:
                return True
            lbl = str(_p.get('l') or '').lower()
            if title_l and title_l in lbl:
                return True
            if hint_l and len(hint_l) >= 3 and hint_l in lbl:
                return True
        return False

    def _reclassify_story_trainer_pins(mm_obj: dict) -> None:
        pins = list(mm_obj.get('pins') or [])
        if not pins or not _story_tr_meta:
            return
        groups: dict[str, list[int]] = defaultdict(list)
        for _i, _p in enumerate(pins):
            if _p.get('k') != 'trainer':
                continue
            _tid = int(_p.get('id') or 0)
            _meta = _story_tr_meta.get(_tid)
            if not _meta:
                continue
            groups[_meta[2]].append(_i)
        if not groups:
            return
        drop: set[int] = set()
        promoted: list[dict] = []
        next_e = sum(1 for _p in pins if _p.get('k') == 'event') + 1
        for _gkey, _idxs in groups.items():
            _anchor, _title, _ = _story_tr_meta[int(pins[_idxs[0]].get('id') or 0)]
            _label_hint = str(pins[_idxs[0]].get('l') or '')
            # Prefer a meaningful proper name token from the NPC label (e.g. Hugh, Rood, Nessa)
            _hint = re.sub(
                r'^(?:pokémon trainer|pokemon trainer|leader|champion|team\s+\w+\s+)?',
                '',
                _label_hint,
                flags=re.I,
            ).strip() or _title
            _hint = re.split(r'[/·]', _hint)[0].strip()
            drop.update(_idxs)
            if _event_covers_story(pins, _anchor, _title, _hint):
                continue
            _src = pins[_idxs[0]]
            _team = str(_src.get('t') or '')
            promoted.append({
                'k': 'event',
                'c': f'E{next_e}',
                'x': _src.get('x', 50.0),
                'y': _src.get('y', 50.0),
                'l': f'Event Battle: {_title}',
                's': _team or _title,
                'ea': _anchor,
                **({'ax': _src['ax'], 'ay': _src['ay'], 'ld': _src.get('ld', 0)} if 'ax' in _src else {}),
            })
            next_e += 1
        if not drop and not promoted:
            return
        kept = [p for i, p in enumerate(pins) if i not in drop] + promoted
        # Re-number trainer codes only — leave existing Event E# codes stable for Gate 4 / specs
        _tn = 0
        for _p in kept:
            if _p.get('k') == 'trainer':
                _tn += 1
                _p['c'] = f'T{_tn}'
        mm_obj['pins'] = kept
        if mm_obj.get('var_pins'):
            for _vk, _vlist in list(mm_obj['var_pins'].items()):
                _v_drop_tids = {
                    int(pins[i].get('id') or 0) for i in drop
                }
                _v_kept = [
                    vp for vp in _vlist
                    if not (vp.get('k') == 'trainer' and int(vp.get('id') or 0) in _v_drop_tids)
                ]
                # Mirror newly promoted events onto variants at the same indices family
                if promoted:
                    _v_ev_n = sum(1 for vp in _v_kept if vp.get('k') == 'event')
                    for _pe in promoted:
                        _v_ev_n += 1
                        _vp = dict(_pe)
                        _vp['c'] = f'E{_v_ev_n}'
                        _v_kept.append(_vp)
                _vtn = 0
                for _vp in _v_kept:
                    if _vp.get('k') == 'trainer':
                        _vtn += 1
                        _vp['c'] = f'T{_vtn}'
                mm_obj['var_pins'][_vk] = _v_kept

    for _mm_story in maps_manifest:
        _reclassify_story_trainer_pins(_mm_story)
    for _imm_story in interior_manifest:
        _reclassify_story_trainer_pins(_imm_story)


def _encode_maps(map_img_b64):
    # Optimize map PNGs to cached crisp 256-color indexed PNG8 (cuts MAP_IMG ~53% with zero pixel blur!)
    _ffmpeg_bin = shutil.which('ffmpeg') or 'ffmpeg'
    MAPS_OPT_DIR.mkdir(parents=True, exist_ok=True)
    def _encode_opt_map(kv):
        k_m, src_str = kv
        sp_m = Path(src_str)
        op_m = MAPS_OPT_DIR / sp_m.name
        if _ffmpeg_bin and (not op_m.exists() or op_m.stat().st_mtime < sp_m.stat().st_mtime):
            try:
                subprocess.run(
                    [_ffmpeg_bin, '-y', '-loglevel', 'error', '-i', str(sp_m),
                     '-vf', 'split[s0][s1];[s0]palettegen=max_colors=256:stats_mode=single[p];[s1][p]paletteuse=dither=sierra2_4a',
                     '-compression_level', '100', str(op_m)],
                    check=True,
                )
            except (OSError, subprocess.CalledProcessError):
                return k_m, 'data:image/png;base64,' + base64.b64encode(sp_m.read_bytes()).decode('ascii')
        use_p = op_m if (op_m.exists() and op_m.stat().st_size > 0 and op_m.stat().st_size < sp_m.stat().st_size) else sp_m
        return k_m, 'data:image/png;base64,' + base64.b64encode(use_p.read_bytes()).decode('ascii')

    with ThreadPoolExecutor(max_workers=8) as _ex:
        for _km, _uri in _ex.map(_encode_opt_map, list(map_img_b64.items())):
            map_img_b64[_km] = _uri


def load_atlas(bw1_gifts, get_item_icon) -> Atlas:
    _PG_RETURN_VISIT_ORDER = []
    pg_return_by_orig_zid = {}
    all_expected_event_pins = []
    maps_manifest: list[dict] = []
    woven_events_by_ch: dict[str, list[dict]] = defaultdict(list)
    pg_return_maps_ordered: list[dict] = []
    maps_by_ch: dict[str, list[dict]] = defaultdict(list)
    map_img_b64: dict[str, str] = {}
    # Building interior maps (modal-only: never rendered as chapter spreads)
    interior_manifest: list[dict] = []
    interiors_by_parent: dict[int, list[dict]] = defaultdict(list)
    # Relocate zones whose chapter in maps_manifest differs from walkthrough chronology.
    # Pledge Grove: Early Forest wilds belong in Ch. 1 (after training at Alder’s house); Keldeo/Zacian/Rusted Sword
    # are tagged postgame by _declutter_map_pins and surface on the Ch. 10 return atlas.
    _MAP_CHAPTER_RELOCATE = {
        614: 'ch-1',
    }

    if not bw1_gifts and MAPS_MANIFEST.exists():
        expanded_manifest, extra_inserts = _expand_routes(_MAP_CHAPTER_RELOCATE, interior_manifest)

        by_ch_tmp = _order_routes(expanded_manifest, extra_inserts)
        pg_return_by_orig_zid, _PG_RETURN_VISIT_ORDER, pg_return_maps_ordered = _register_maps(by_ch_tmp, get_item_icon, interior_manifest, interiors_by_parent, map_img_b64, maps_by_ch, maps_manifest)
        woven_events_by_ch, all_expected_event_pins = _wire_events(interior_manifest, maps_manifest)
        _classify_story_pins(interior_manifest, maps_manifest)
        _encode_maps(map_img_b64)

    return Atlas(maps_manifest, woven_events_by_ch, pg_return_maps_ordered, maps_by_ch,
                 map_img_b64, interior_manifest, interiors_by_parent, _PG_RETURN_VISIT_ORDER,
                 pg_return_by_orig_zid, all_expected_event_pins)
