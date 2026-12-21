"""Trainer Profile, 3DS C-Gear LiveSync, Save File Reader, Team Coverage, 40-Box PC Inspector,
Gen 5 Damage Calculator, Shiny Hunt Tracker, Companion Tools & Reference Parity module
for the Boundless Black 2 Vol. II Official Strategy Guide.
"""
from __future__ import annotations

import html
import re
import struct
from collections import defaultdict

from tools.guide.guide_constants import js_str_attr


# Exact National Dex Special Pokémon categories (Gen 1–9)
LEGENDARY_IDS = {
    144, 145, 146, 150,
    243, 244, 245, 249, 250,
    377, 378, 379, 380, 381, 382, 383, 384,
    480, 481, 482, 483, 484, 485, 486, 487, 488,
    638, 639, 640, 641, 642, 643, 644, 645, 646,
    716, 717, 718, 772, 773, 785, 786, 787, 788, 789, 790, 791, 792, 800,
    888, 889, 890, 891, 892, 894, 895, 896, 897, 898, 905,
    1001, 1002, 1003, 1004, 1007, 1008, 1014, 1015, 1016, 1017, 1024,
}
MYTHICAL_IDS = {
    151, 251, 385, 386,
    489, 490, 491, 492, 493, 494,
    647, 648, 649,
    719, 720, 721, 801, 802, 807, 808, 809,
    893, 1025,
}
ULTRA_BEAST_IDS = {
    793, 794, 795, 796, 797, 798, 799, 803, 804, 805, 806,
}
PARADOX_IDS = {
    984, 985, 986, 987, 988, 989, 990, 991, 992, 993, 994, 995,
    1005, 1006, 1009, 1010, 1020, 1021, 1022, 1023,
}

# BB2 ORAS DexNav + Shiny Charm verified table (matching ARM9 & reference documentation)
SHINY_RATE_ROWS = [
    ('Standard Wild / Grass', '—', 512, 171, 0, '0%', '0%', '0', '0.20%', '0.58%', '1 / 512', '1 / 171', '1,535', '513'),
    ('DexNav Search 0–4', 'Any', 512, 171, 0, '10%', '0%', '0', '0.20%', '0.58%', '1 / 512', '1 / 171', '1,535', '513'),
    ('DexNav Search 5–9', 'Any', 456, 164, 1, '20%', '10%', '0', '0.22%', '0.61%', '1 / 455', '1 / 164', '1,365', '492'),
    ('DexNav Search 10–24', 'Any', 410, 158, 2, '30%', '15%', '1 (100%)', '0.24%', '0.63%', '1 / 410', '1 / 158', '1,229', '473'),
    ('DexNav Search 25–49', 'Any', 373, 152, 3, '40%', '20%', '1–2 (50/50)', '0.27%', '0.66%', '1 / 373', '1 / 152', '1,117', '456'),
    ('DexNav Search 50–99', '0–49', 342, 147, 4, '50%', '25%', '2 (100%)', '0.29%', '0.68%', '1 / 342', '1 / 147', '1,024', '440'),
    ('DexNav Search 50–99', '50–99', 256, 128, 8, '50%', '25%', '2 (100%)', '0.39%', '0.78%', '1 / 256', '1 / 128', '768', '385'),
    ('DexNav Search 100+', '0–49', 293, 137, 6, '60%', '30%', '2–3 (50/50)', '0.34%', '0.73%', '1 / 293', '1 / 137', '878', '411'),
    ('DexNav Search 100+', '50–99', 228, 121, 10, '60%', '30%', '3 (100%)', '0.44%', '0.83%', '1 / 228', '1 / 121', '683', '362'),
    ('DexNav Search 100+', '100+', 158, 98, 18, '60%', '30%', '3–4 (50/50)', '0.63%', '1.02%', '1 / 158', '1 / 98', '473', '294'),
]

# 25 Natures matrix: rows = +Stat [Atk, Def, SpA, SpD, Spe], cols = -Stat [Atk, Def, SpA, SpD, Spe]
NATURES_5X5 = [
    ['Hardy', 'Lonely', 'Adamant', 'Naughty', 'Brave'],
    ['Bold', 'Docile', 'Impish', 'Lax', 'Relaxed'],
    ['Modest', 'Mild', 'Bashful', 'Rash', 'Quiet'],
    ['Calm', 'Gentle', 'Careful', 'Quirky', 'Sassy'],
    ['Timid', 'Hasty', 'Jolly', 'Naive', 'Serious'],
]
NATURE_STAT_HDRS = ['Attack', 'Defense', 'Sp. Atk', 'Sp. Def', 'Speed']


def _dec_item_scr(blob: bytes, s_idx_1: int, is_hid: bool = False) -> tuple[int, int, int] | None:
    idx = s_idx_1 - 1 if not is_hid else s_idx_1
    if idx < 0 or (idx + 1) * 4 > len(blob):
        return None
    rel = struct.unpack_from('<i', blob, idx * 4)[0]
    off = idx * 4 + 4 + rel
    if off < 0 or off + 14 > len(blob):
        return None
    ch = blob[off : off + 96]
    p1 = ch.find(b'\x28\x00\x0c\x80')
    if p1 != -1 and p1 + 6 <= len(ch):
        iid_d = struct.unpack_from('<H', ch, p1 + 4)[0]
        p2 = ch.find(b'\x28\x00\x0d\x80')
        qty_d = struct.unpack_from('<H', ch, p2 + 4)[0] if (p2 != -1 and p2 + 6 <= len(ch)) else 1
        return (iid_d, qty_d, 0)
    for op_b in (b'\x2a\x00', b'\x28\x00'):
        h1 = ch.find(op_b + b'\x00\x80')
        if h1 != -1 and h1 + 6 <= len(ch):
            iid_d = struct.unpack_from('<H', ch, h1 + 4)[0]
            h2 = ch.find(op_b + b'\x01\x80')
            qty_d = struct.unpack_from('<H', ch, h2 + 4)[0] if (h2 != -1 and h2 + 6 <= len(ch)) else 1
            h3 = ch.find(op_b + b'\x02\x80')
            fl_d = struct.unpack_from('<H', ch, h3 + 4)[0] if (h3 != -1 and h3 + 6 <= len(ch)) else 0
            if fl_d > 0:
                return (iid_d, qty_d, fl_d)
    return None

def scan_pickups(zh_blob, n126, n056):
    nz = len(zh_blob) // 48
    f1240, f1241 = n056.files[1240:1242]
    _BG_STRUCT = struct.Struct('<HHHH12s')
    _NPC_STRUCT = struct.Struct('<HHHHHHHHHHHHH12s')
    pickups = []
    grotto_ids_by_real_zid: dict[int, list[int]] = defaultdict(list)
    for z_all in range(nz):
        rec_a = zh_blob[z_all * 48 : (z_all + 1) * 48]
        ent_a = struct.unpack_from('<H', rec_a, 0x16)[0]
        scr_a = struct.unpack_from('<H', rec_a, 0x06)[0]
        zscr_a = bytes(n056.files[scr_a]) if scr_a < len(n056.files) else b''
        if ent_a >= len(n126.files):
            continue
        ed_a = bytes(n126.files[ent_a])
        if len(ed_a) < 8:
            continue
        nb_a, nn_a = ed_a[4], ed_a[5]
        pos_a = 8
        for _ in range(nb_a):
            if pos_a + 20 > len(ed_a):
                break
            scr_ba, cond_ba, _d_ba, is_r_ba, _u_ba = _BG_STRUCT.unpack_from(ed_a, pos_a)
            pos_a += 20
            if is_r_ba:
                continue
            if 10795 <= scr_ba <= 10814:
                gid_a = scr_ba - 10795
                if gid_a not in grotto_ids_by_real_zid[z_all]:
                    grotto_ids_by_real_zid[z_all].append(gid_a)
            dec_ha = None
            if cond_ba == 2 and scr_ba >= 8000:
                dec_ha = _dec_item_scr(f1241, scr_ba - 8000, is_hid=True)
            elif cond_ba == 2 and 1 <= scr_ba < 2000 and zscr_a:
                dec_ha = _dec_item_scr(zscr_a, scr_ba, is_hid=False)
            if dec_ha and dec_ha[2] > 0:
                iid_ha, _q_ha, fl_ha = dec_ha
                pickups.append((z_all, iid_ha, fl_ha, True))
        for _ in range(nn_a):
            if pos_a + 36 > len(ed_a):
                break
            _uid_na, mdl_na, _mv_na, _k_na, fl_na, scr_na, _dr_na, _p0_na, _p1_na, _p2_na, _w_na, _h_na, is_r_na, _u_na = _NPC_STRUCT.unpack_from(ed_a, pos_a)
            pos_a += 36
            if is_r_na or fl_na == 0:
                continue
            if mdl_na == 110:
                dec_ba = None
                if 7000 <= scr_na < 8000:
                    dec_ba = _dec_item_scr(f1240, scr_na - 7000 + 1, is_hid=False)
                elif 1 <= scr_na < 2000 and zscr_a:
                    dec_ba = _dec_item_scr(zscr_a, scr_na, is_hid=False)
                if dec_ba:
                    iid_ba = dec_ba[0]
                    pickups.append((z_all, iid_ba, fl_na, False))
    return pickups, grotto_ids_by_real_zid


def build_profile_datasets(
    *,
    rom_rx,
    n016_rx,
    lut,
    enc_all: list[dict],
    maps_manifest: list[dict],
    dex_json_records: list[dict],
    mega_form_by_sp_item: dict,
    read_personal,
    get_personal_entry_idx,
    norm_key,
    item_img_tag,
    mon_img_tag,
    referenced_items_norm: set[str],
    zid_to_title: dict[int, str],
    total_trainers: int,
    tm_entries: list[dict] | None = None,
    boss_spec_by_slug: dict | None = None,
    rival_milestone_slugs: dict[int, str] | None = None,
    starter_groups: dict | None = None,
    trainer_db: dict | None = None,
    map_event_specs: dict | None = None,
    all_trk_keys: set[str] | None = None,
) -> dict:
    """Compile compact ROM-exact datasets + Reference Parity HTML tables for Profile & Companion Suite."""
    import ndspy.narc

    # 1. Zone ID -> [name, anchor] from a/0/1/2 + maps_manifest (including interior -> parent map anchor!)
    n012 = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/1/2')])
    zh_blob = bytes(n012.files[0])
    nz = len(zh_blob) // 48
    n002 = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/0/2')])
    from tools.vol2.vol2_lib import decode_gen5_text
    loc_names = decode_gen5_text(n002.files[109])

    map_zids = {int(m['zid']) for m in maps_manifest}
    # Map normalized location name -> exterior guide anchor for interior fallback!
    loc_name_to_anchor: dict[str, str] = {}
    for m in maps_manifest:
        mz = int(m['zid'])
        if mz >= 10000:
            continue
        t_key = norm_key(m.get('title') or '')
        if t_key and t_key not in loc_name_to_anchor:
            loc_name_to_anchor[t_key] = f'zone-{mz}'
    pf_zones: dict[str, list] = {}
    enc_to_rom_name: dict[int, str] = {}
    for z in range(nz):
        rec = zh_blob[z * 48 : (z + 1) * 48]
        name_id = rec[0x1A] | ((rec[0x1B] & 0x3) << 8)
        nm = zid_to_title.get(z) or (loc_names[name_id] if name_id < len(loc_names) else 'Unknown Area')
        anc = f'zone-{z}' if z in map_zids else loc_name_to_anchor.get(norm_key(nm), '')
        pf_zones[str(z)] = [nm, anc]
        ez_b = rec[0x14]
        if ez_b < 250 and nm and ez_b not in enc_to_rom_name:
            enc_to_rom_name[ez_b] = nm
    for m in maps_manifest:
        mz = int(m['zid'])
        if mz < 10000:
            pf_zones[str(mz)] = [m['title'], f'zone-{mz}']
        ez_m = int(m.get('enc_id', -1))
        if ez_m >= 0 and m.get('title'):
            enc_to_rom_name[ez_m] = m['title']

    # Build exact 1:1 bijection between BB2 internal species IDs (1..649, 710..1085) and National Dex IDs (1..1025)
    # up front so zoneDex, enc_zones_by_sp (wild held items), megaStones, and save-sync all share National Dex IDs.
    sid_to_nat: dict[int, int] = {i: i for i in range(1, 650)}
    for rec_d in (dex_json_records or []):
        rs_i = int(rec_d.get('i') or 0)
        nd_d = int(rec_d.get('d') or 0)
        fm_d = int(rec_d.get('f') or 0)
        if fm_d == 0 and rs_i > 0 and nd_d > 0:
            sid_to_nat[rs_i] = nd_d

    # 2. Zone Recommender dataset: decode directly from compiled a/1/2/7 using active rate bytes & real season count
    n127 = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/1/2/7')])
    _ENC_METHODS_BIN = (
        (0,   8, 12),  # grass
        (1,  56, 12),  # dark_grass
        (2, 104, 12),  # shimmering_grass
        (3, 152,  5),  # surf
        (4, 172,  5),  # rippling_surf
        (5, 192,  5),  # super_rod
        (6, 212,  5),  # rippling_rod
    )
    enc_to_zid: dict[int, int] = {}
    for m in maps_manifest:
        ez = int(m.get('enc_id', -1))
        if ez >= 0 and ez not in enc_to_zid:
            enc_to_zid[ez] = int(m['zid'])
    pf_zone_dex: list[list] = []
    enc_zones_by_sp: dict[int, list[tuple[str, str]]] = defaultdict(list)
    n_sp_max = len(lut.species_names)
    for loc in enc_all:
        eid = int(loc['enc_id'])
        if eid >= len(n127.files):
            continue
        raw_e = bytes(n127.files[eid])
        n_s = len(raw_e) // 232
        if n_s < 1:
            continue
        raw_znm = str(loc.get('name') or '').strip()
        if not raw_znm or raw_znm.startswith('Zone enc_'):
            znm = enc_to_rom_name.get(eid) or 'Unknown Area'
        else:
            znm = raw_znm
        zid_m = enc_to_zid.get(eid)
        anc = f'zone-{zid_m}' if zid_m is not None else f'enc-card-{eid}'
        season_sets: list[list[int]] = []
        union_sids: set[int] = set()
        for s_idx in range(4):
            b = min(s_idx, n_s - 1) * 232
            s_ids: set[int] = set()
            for r_off, sl_off, sl_cnt in _ENC_METHODS_BIN:
                if raw_e[b + r_off] == 0:
                    continue
                for k in range(sl_cnt):
                    sp_raw = struct.unpack_from('<H', raw_e, b + sl_off + k * 4)[0]
                    sid_w = sp_raw & 0x7FF
                    nat_w = sid_to_nat.get(sid_w, 0) if 1 <= sid_w < n_sp_max else 0
                    if 1 <= nat_w <= 1025:
                        s_ids.add(nat_w)
                        union_sids.add(nat_w)
            season_sets.append(sorted(s_ids))
        if union_sids:
            pf_zone_dex.append([eid, znm, anc, season_sets])
            for sw in union_sids:
                if len(enc_zones_by_sp[sw]) < 6:
                    enc_zones_by_sp[sw].append((znm, anc))

    # 3. Item ID -> [name, norm_key] & Mega/G-Max Stone ID -> [speciesId, formIdx, isGmax, stoneName]
    pf_items_by_id: dict[str, list[str]] = {}
    for iid in range(1, len(lut.item_names)):
        inm = (lut.item_names[iid] or '').strip()
        if inm and inm not in ('???', '-----', '-'):
            pf_items_by_id[str(iid)] = [inm, norm_key(inm)]

    pidx_by_sp_fm = {(r['d'], r['f']): r for r in dex_json_records}
    pf_mega_stones: dict[str, list] = {}
    for (sid_m, iid_m), fm_m in mega_form_by_sp_item.items():
        nat_m = sid_to_nat.get(int(sid_m), 0)
        assert 1 <= nat_m <= 1025, f'Mega stone {iid_m} internal sid {sid_m} missing National Dex mapping'
        rec_m = pidx_by_sp_fm.get((nat_m, int(fm_m)))
        disp_m = rec_m['n'] if rec_m else ''
        snm = lut.item_names[iid_m] if 0 <= iid_m < len(lut.item_names) else f'Item #{iid_m}'
        is_gmax = 1 if (snm.endswith(' G') or disp_m.endswith(' G') or 'G-Max' in disp_m or 'Gigantamax' in disp_m) else 0
        pf_mega_stones[str(int(iid_m))] = [nat_m, int(fm_m), is_gmax, snm]

    # 4. Ability ID -> Name list
    pf_abilities = [(nm or '').strip() for nm in lut.ability_names]

    # 5. Wild Held Items Reference Table (compiled live from a/0/1/6 + Vol. II wild encounters!)
    wh_by_item: dict[int, list[tuple[int, int, str, int, list[tuple[str, str]]]]] = defaultdict(list)
    for r in dex_json_records:
        if r['f'] != 0 or r['m']:
            continue
        sid_h = int(r['d'])
        zones_h = enc_zones_by_sp.get(sid_h)
        if not zones_h:
            continue
        pidx_h = int(r['i'])
        if pidx_h >= len(n016_rx.files):
            continue
        raw_p_h = bytes(n016_rx.files[pidx_h])
        if len(raw_p_h) < 18:
            continue
        i1, i2, i3 = struct.unpack_from('<HHH', raw_p_h, 12)
        slots_found: dict[int, int] = {}
        if i1 > 0 and i1 == i2:
            slots_found[i1] = 100
        else:
            if i1 > 0:
                slots_found[i1] = max(slots_found.get(i1, 0), 50)
            if i2 > 0:
                slots_found[i2] = max(slots_found.get(i2, 0), 5)
            if i3 > 0:
                slots_found[i3] = max(slots_found.get(i3, 0), 1)
        for item_id_h, pct_h in slots_found.items():
            wh_by_item[item_id_h].append((pidx_h, sid_h, r['n'], pct_h, zones_h))

    wh_rows_html: list[str] = []
    for item_id_h in sorted(wh_by_item.keys(), key=lambda k: (lut.item_names[k] if k < len(lut.item_names) else '').lower()):
        inm_h = (lut.item_names[item_id_h] if item_id_h < len(lut.item_names) else '').strip()
        if not inm_h or inm_h in ('???', '-----', '-'):
            continue
        ik_h = norm_key(inm_h)
        referenced_items_norm.add(ik_h)
        holders = sorted(wh_by_item[item_id_h], key=lambda x: (-x[3], x[1]))
        holder_chips = []
        for pidx_h, sid_h, mnm_h, pct_h, zones_h in holders[:8]:
            ce_txt = '60%' if pct_h == 50 else ('20%' if pct_h == 5 else ('5%' if pct_h == 1 else '100%'))
            z_links = ', '.join(
                f'<a class="wh-zlink" href="#{html.escape(za)}">{html.escape(zn)}</a>'
                for zn, za in zones_h[:2]
            )
            holder_chips.append(
                f'<span class="wh-mon-chip" data-dex="{pidx_h}">'
                f'<b>{html.escape(mnm_h)}</b> <span class="wh-pct" title="With Compound Eyes: {ce_txt}">{pct_h}%</span>'
                f'<span class="wh-zwrap"> ({z_links})</span></span>'
            )
        extra_n = f' <span class="wh-more">+{len(holders) - 8} more</span>' if len(holders) > 8 else ''
        q_str = f'{inm_h} ' + ' '.join(h[2] for h in holders)
        wh_rows_html.append(
            f'<tr data-whq="{html.escape(q_str.lower())}">'
            f'<td><span class="clk-inline wh-it-cell" data-item-link="{html.escape(ik_h)}">{item_img_tag(inm_h, "ak-ic")}<b>{html.escape(inm_h)}</b></span></td>'
            f'<td><div class="wh-holders">{"".join(holder_chips)}{extra_n}</div></td>'
            f'</tr>'
        )

    wild_held_html = (
        f'<div class="ref-parity-card" id="app-wild-held">'
        f'<div class="rp-hdr"><div><h3>🎒 Farmable Wild Held Items ({len(wh_rows_html)} Items)</h3>'
        f'<p>Compiled directly from Vol. II wild encounters &amp; species drop slots. Lead with <b>Compound Eyes</b> (raises 50%→60%, 5%→20%) + <b>Thief</b> / <b>Covet</b> / <b>Frisk</b>.</p></div>'
        f'<input type="search" class="rp-search" placeholder="Filter item or Pokémon..." oninput="filterWildHeld(this.value)"></div>'
        f'<div class="tbl-scroll"><table class="data-tbl wh-tbl"><thead><tr><th>Item</th><th>Wild Holders, Drop Rate &amp; Sample Routes</th></tr></thead>'
        f'<tbody id="wh-tbody">{"".join(wh_rows_html)}</tbody></table></div></div>'
    )

    # 6. Shiny Rates & ORAS DexNav Reference Table
    sr_rows = []
    for sit, chn, n_wo, n_w, rolls, egg_p, it_p, iv_p, pr_wo, pr_w, o_wo, o_w, s95_wo, s95_w in SHINY_RATE_ROWS:
        sr_rows.append(
            f'<tr>'
            f'<td><b>{html.escape(sit)}</b></td>'
            f'<td class="num">{html.escape(chn)}</td>'
            f'<td class="num"><b>{html.escape(o_wo)}</b> <span class="sr-sub">({pr_wo})</span></td>'
            f'<td class="num sr-charm"><b>{html.escape(o_w)}</b> <span class="sr-sub">({pr_w})</span></td>'
            f'<td class="num">+{rolls}</td>'
            f'<td class="num">{html.escape(egg_p)}</td>'
            f'<td class="num">{html.escape(it_p)}</td>'
            f'<td class="num">{html.escape(iv_p)}</td>'
            f'<td class="num">{html.escape(s95_wo)} / <b>{html.escape(s95_w)}</b></td>'
            f'</tr>'
        )
    shiny_rates_html = (
        f'<div class="ref-parity-card" id="app-shiny-rates">'
        f'<div class="rp-hdr"><div><h3>✨ Shiny Odds &amp; ORAS DexNav Bonus Table</h3>'
        f'<p>Boundless Black 2 Vol. I hard-locks <b>ORAS DexNav Shiny Odds</b> &amp; <b>Overworld Shiny Sparkles</b> always ON in all modes. Base Shiny rate is <b>1 / 512</b> (<b>1 / 171</b> with Shiny Charm), scaling all the way down to <b>1 / 98</b> at Search Level 100+ &amp; Chain 100+.</p></div></div>'
        f'<div class="tbl-scroll"><table class="data-tbl sr-tbl"><thead><tr>'
        f'<th>Method / Search Level</th><th class="num">Chain</th><th class="num">Base Odds</th><th class="num">With Charm</th>'
        f'<th class="num">Extra Rolls</th><th class="num">Egg Move</th><th class="num">Held Item</th><th class="num">31 IVs</th><th class="num">95% Enc. (Base / Charm)</th>'
        f'</tr></thead><tbody>{"".join(sr_rows)}</tbody></table></div></div>'
    )

    # 7. Interactive 25-Nature Matrix
    _NAT_SHORT = ('Atk', 'Def', 'SpA', 'SpD', 'Spe')
    _NAT_POPULAR = {'Adamant', 'Jolly', 'Modest', 'Timid', 'Bold', 'Impish', 'Calm', 'Careful', 'Brave', 'Quiet', 'Relaxed', 'Sassy', 'Hasty', 'Naive'}
    nat_rows = []
    for ri, row in enumerate(NATURES_5X5):
        cells = []
        for ci, nat_nm in enumerate(row):
            is_neu = (ri == ci)
            is_pop = nat_nm in _NAT_POPULAR
            cls = 'nat-mcell nat-neutral' if is_neu else ('nat-mcell nat-pop' if is_pop else 'nat-mcell')
            eff = 'Neutral (±0%)' if is_neu else f'+10% {NATURE_STAT_HDRS[ri]} / −10% {NATURE_STAT_HDRS[ci]}'
            sub_h = (
                '<span class="nat-sub nat-sub-neu">±0%</span>'
                if is_neu else
                f'<span class="nat-sub"><span class="nat-up">+{_NAT_SHORT[ri]}</span> <span class="nat-dn">−{_NAT_SHORT[ci]}</span></span>'
            )
            cells.append(
                f'<td class="{cls}" onclick="selectNatureCell(this,{js_str_attr(nat_nm)},{js_str_attr(eff)})" title="{html.escape(eff)}">'
                f'<span class="nat-mname">{nat_nm}</span>{sub_h}</td>'
            )
        nat_rows.append(f'<tr><th class="nat-plus-hdr">▲ +10% {NATURE_STAT_HDRS[ri]}</th>{"".join(cells)}</tr>')
    natures_matrix_html = (
        f'<div class="ref-parity-card" id="app-natures">'
        f'<div class="rp-hdr"><div><h3>🧭 Complete 25-Nature Matrix</h3>'
        f'<p>Rows raise a stat by <b class="nat-up">+10%</b>; columns lower a stat by <b class="nat-dn">−10%</b>. Click any Nature to inspect it.</p></div>'
        f'<div class="nat-readout" id="nat-readout">Click any Nature to inspect its stat modifiers</div></div>'
        f'<div class="tbl-scroll"><table class="data-tbl nat-tbl"><thead><tr>'
        f'<th class="nat-corner">+Stat \\ −Stat</th>' + ''.join(f'<th class="nat-minus-hdr">▼ −10% {s}</th>' for s in NATURE_STAT_HDRS) +
        f'</tr></thead><tbody>{"".join(nat_rows)}</tbody></table></div></div>'
    )

    # 8. Deep LiveSync & Save Auto-Checkoff Mapping (ROM-exact flags, vars, items, bosses, events, grottos, trades, gifts, secrets)
    valid_trks = set(all_trk_keys) if all_trk_keys else set()
    item_norm_to_id: dict[str, int] = {}
    for iid in range(1, len(lut.item_names)):
        inm_s = (lut.item_names[iid] or '').strip()
        if inm_s and inm_s not in ('???', '-----', '-'):
            nk_i = norm_key(inm_s)
            if nk_i and nk_i not in item_norm_to_id:
                item_norm_to_id[nk_i] = iid

    # Map normalized species display names -> (natDexId, formIdx) using the already-built sid_to_nat bijection
    name_norm_to_sf: dict[str, tuple[int, int]] = {}
    for rec_d in (dex_json_records or []):
        nd_d = int(rec_d.get('d') or 0)
        fm_d = int(rec_d.get('f') or 0)
        nm_d = str(rec_d.get('n') or '').strip()
        if nm_d and nd_d > 0:
            nk_d = norm_key(nm_d)
            if nk_d and nk_d not in name_norm_to_sf:
                name_norm_to_sf[nk_d] = (nd_d, fm_d)
    # Also register 10-char ROM truncated species names & display aliases for static/gift map pins
    for _alias_nm, _alias_sf in (
        ('fezandipti', (1016, 0)),
        ('blacphalon', (806, 0)),
        ('walkngwake', (1009, 0)),
        ('gougngfire', (1020, 0)),
        ('ironbouldr', (1022, 0)),
        ('ragingbolt', (1021, 0)),
        ('ironleaves', (1010, 0)),
        ('galarianzapdos', (145, 1)),
        ('galarianmoltres', (146, 1)),
        ('galarianarticuno', (144, 1)),
        ('eternalflowerfloette', (670, 5)),
        ('hisuianzorua', (570, 1)),
    ):
        name_norm_to_sf[_alias_nm] = _alias_sf
    for rsid_s in range(710, min(1086, len(lut.species_names))):
        if rsid_s in sid_to_nat:
            nk_r = norm_key(lut.species_names[rsid_s])
            if nk_r and nk_r not in name_norm_to_sf:
                name_norm_to_sf[nk_r] = (sid_to_nat[rsid_s], 0)
    sid_to_nat_arr = [int(sid_to_nat.get(710 + k, 0)) for k in range(376)]

    flag_to_trk: dict[str, list[list[str]]] = defaultdict(list)
    var_to_trk: dict[str, list[list]] = defaultdict(list)  # varId -> [[minVal, trk, label], ...]
    item_to_trk: dict[str, list[list[str]]] = defaultdict(list)
    zone_item_to_trk: dict[str, list[list[str]]] = defaultdict(list)
    tid_to_boss: dict[str, list[str]] = {}
    tid_to_ev: dict[str, list[list[str]]] = defaultdict(list)
    ev_meta: list[list] = []  # [trkKey, realZid, chNum, title]
    sp_to_trk: dict[str, list[list[str]]] = defaultdict(list)
    shiny_to_trk: dict[str, list[list[str]]] = defaultdict(list)
    grotto_to_trk: dict[str, list[list[str]]] = defaultdict(list)
    trade_id_to_trk: dict[str, list[list[str]]] = defaultdict(list)
    starter_trk: list[list[str]] = []

    def _add_pair(bucket: dict, key: str, trk: str, lbl: str) -> None:
        if valid_trks and trk not in valid_trks:
            return
        lst = bucket[key]
        if not any(x[0] == trk for x in lst):
            lst.append([trk, lbl])

    def _add_var(var_id: int, min_val: int, trk: str, lbl: str) -> None:
        if valid_trks and trk not in valid_trks:
            return
        lst = var_to_trk[str(int(var_id))]
        if not any(x[1] == trk and x[0] == int(min_val) for x in lst):
            lst.append([int(min_val), trk, lbl])

    # 8a. All 125 TMs -> itemToTrk
    for te in (tm_entries or []):
        _add_pair(item_to_trk, str(int(te['iid'])), f'tm:{int(te["num"])}', f'TM{int(te["num"]):02d} {te.get("move", "")}'.strip())

    # 8b. All Reference Key Items / Mega Stones / Battle Items / Tools (ki_app:...) -> itemToTrk
    _COMPOUND_KI_APP_ITEMS: dict[str, list[str]] = {
        'hm01cut': ['hm01'],
        'hm03surf': ['hm03'],
        'hm04strength': ['hm04'],
        'hm07waterfallrockclimb': ['hm07', 'hm08'],
        'townmaphm02': ['hm02', 'townmap'],
        'clearbellsilverwing': ['clearbell', 'silverwing'],
    }
    for tk in sorted(valid_trks):
        if tk.startswith('ki_app:'):
            parts = tk.split(':', 2)
            if len(parts) == 3:
                sub_k = parts[2]
                iid_k = item_norm_to_id.get(sub_k)
                if iid_k:
                    _add_pair(item_to_trk, str(iid_k), tk, lut.item_names[iid_k])
                elif sub_k in _COMPOUND_KI_APP_ITEMS:
                    for c_nm in _COMPOUND_KI_APP_ITEMS[sub_k]:
                        c_iid = item_norm_to_id.get(c_nm)
                        if c_iid:
                            _add_pair(item_to_trk, str(c_iid), tk, lut.item_names[c_iid])

    # 8c. Overworld Item Balls, Hidden Items & Hidden Grottos (a/1/2/6 + a/0/5/6[1240,1241] + zone scripts)
    n126 = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/1/2/6')])
    n056 = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/5/6')])
    f1240 = bytes(n056.files[1240])
    f1241 = bytes(n056.files[1241])
    _BG_STRUCT = struct.Struct('<HHHH12s')
    _NPC_STRUCT = struct.Struct('<HHHHHHHHHHHHH12s')

    # Index chapter ki:... keys by (item_norm, zone_norm) so picking up a map item checks both mp: and ki:!
    ki_by_ik_zk: dict[tuple[str, str], list[str]] = defaultdict(list)
    ki_by_ik: dict[str, list[str]] = defaultdict(list)
    all_ki_trks: list[tuple[str, str, str]] = []
    for tk in sorted(valid_trks):
        if tk.startswith('ki:'):
            parts = tk.split(':')
            if len(parts) >= 5:
                ki_by_ik_zk[(parts[3], parts[4])].append(tk)
                ki_by_ik[parts[3]].append(tk)
                all_ki_trks.append((tk, parts[3], parts[4]))

    # Non-consumable / unique items safe to auto-check globally on item_obtained / bag snapshot
    _UNIQUE_ITEM_RE = re.compile(
        r'^(TM\d+|HM\d+)|ite($|\s+[XYG]$)|Orb$|Bell$|Band$|Specs$|Scarf$|Belt$|Helmet$|Vest$|Goggles$|'
        r'Eviolite|Leftovers|Black Sludge|Life Orb|Focus Sash|Air Balloon|Weakness Policy|Assault Vest|'
        r'Heavy-Duty Boots|Booster Energy|Loaded Dice|Clear Amulet|Covert Cloak|Mirror Herb|Punching Glove|'
        r'Throat Spray|Blunder Policy|Room Service|Eject Pack|Eject Button|Red Card|Light Clay|Damp Rock|'
        r'Heat Rock|Smooth Rock|Icy Rock|Terrain Extender|Metronome|Wide Lens|Zoom Lens|Scope Lens|Razor Claw|'
        r'Razor Fang|King\'s Rock|Bright Powder|Quick Claw|Shell Bell|Soothe Bell|Amulet Coin|Lucky Egg|'
        r'Exp\. Share|Macho Brace|Power |Flame Orb|Toxic Orb|Sticky Barb|Iron Ball|Lagging Tail|Grip Claw|'
        r'Binding Band|Big Root|Muscle Band|Wise Glasses|Expert Belt|Shed Shell|Smoke Ball|Cleanse Tag|'
        r'Light Ball|Thick Club|Stick|Leek|Soul Dew|Deep Sea|Dragon Scale|Electirizer|Magmarizer|Protector|'
        r'Reaper Cloth|Dubious Disc|Up-Grade|Upgrade|Prism Scale|Whipped Dream|Sachet|Oval Stone|Linking Cord|'
        r'Black Augurite|Peat Block|Auspicious Armor|Malicious Armor|Masterpiece Teacup|Unremarkable Teacup|'
        r'Syrupy Apple|Metal Alloy|Galarica|Chipped Pot|Cracked Pot|Sweet Apple|Tart Apple|Scroll of|DNA Splicers|'
        r'Gracidea|Reveal Glass|Prison Bottle|N-Solarizer|N-Lunarizer|Reins of Unity|Adamant Crystal|'
        r'Lustrous Globe|Griseous Core|Rusted Sword|Rusted Shield|Teal Mask|Wellspring Mask|Hearthflame Mask|'
        r'Cornerstone Mask|Shiny Charm|Oval Charm|Super Rod|Old Rod|Good Rod|Dowsing|Bicycle|Town Map|Permit|'
        r'Colress Mchn|Plasma Card|Liberty Pass|Oak\'s Letter|Member Card|Azure Flute|Lunar Wing|Rainbow Wing|'
        r'Silver Wing|Clear Bell|Tidal Bell|GS Ball|MysticTicket|AuroraTicket|Old Sea Map|Eon Ticket|Costume$',
        re.I,
    )
    for ik_u, tks_u in ki_by_ik.items():
        iid_u = item_norm_to_id.get(ik_u)
        if not iid_u:
            continue
        inm_u = lut.item_names[iid_u]
        if _UNIQUE_ITEM_RE.search(inm_u) or str(iid_u) in pf_mega_stones:
            for tk_u in tks_u:
                _add_pair(item_to_trk, str(iid_u), tk_u, inm_u)

    # Group maps_manifest pins by real ROM zone ID (handles split & postgame 90xxx maps cleanly)
    pins_by_real_zid: dict[int, list[tuple[int, int, dict, str]]] = defaultdict(list)
    grotto_pins_by_real_zid: dict[int, list[tuple[str, str]]] = defaultdict(list)
    for m in maps_manifest:
        mz = int(m['zid'])
        if 90000 <= mz < 100000:
            real_z = mz - 90000
        elif mz >= 10000:
            real_z = int(m.get('orig_zid') or (mz // 100))
        else:
            real_z = int(m.get('orig_zid') or mz)
        z_slug = norm_key(m.get('title') or '')
        for pi, p in enumerate(m.get('pins') or []):
            pins_by_real_zid[real_z].append((mz, pi, p, z_slug))
            pk_m = p.get('k', '')
            if pk_m == 'grotto' or (pk_m == 'later' and p.get('ok') == 'grotto'):
                grotto_pins_by_real_zid[real_z].append((f'mp:{mz}:{pi}', f'Hidden Grotto ({m.get("title") or ""})'))

    # Pre-scan ALL ROM zones 0..nz-1 for item balls, hidden items (incl. Johto 0x0028) and Hidden Grotto BG entrances (10795..10814)
    rom_items_by_ik: dict[str, list[tuple[int, str, str, int, int]]] = defaultdict(list)
    pickups, grotto_ids_by_real_zid = scan_pickups(zh_blob, n126, n056)
    for zone, item, flag, _hidden in pickups:
        if item < len(lut.item_names):
            title = pf_zones.get(str(zone), ['Unknown Area'])[0]
            rom_items_by_ik[norm_key(lut.item_names[item])].append((zone, norm_key(title), title, item, flag))

    # Map ALL 20 Hidden Grottos (gr:0..19 + matching mp:* G1/G2 pins + EVENT_FLAG_EXAMINED_* flags 2640..2659!)
    for gid_g in range(20):
        g_lbl = f'Hidden Grotto #{gid_g}'
        _add_pair(grotto_to_trk, str(gid_g), f'gr:{gid_g}', g_lbl)
        _add_pair(flag_to_trk, str(2640 + gid_g), f'gr:{gid_g}', g_lbl)
    for real_zg, gids_z in grotto_ids_by_real_zid.items():
        gids_sorted = sorted(gids_z)
        mp_g_list = grotto_pins_by_real_zid.get(real_zg, [])
        for gi_idx, gid_g in enumerate(gids_sorted):
            if gi_idx < len(mp_g_list):
                mp_g_trk, mp_g_lbl = mp_g_list[gi_idx]
                _add_pair(grotto_to_trk, str(gid_g), mp_g_trk, mp_g_lbl)
                _add_pair(flag_to_trk, str(2640 + gid_g), mp_g_trk, mp_g_lbl)

    # Link EVERY chapter ki:... key to its exact ROM pickup flag & zoneItemToTrk across ALL ROM zones
    for tk_ki, ik_ki, zk_ki in all_ki_trks:
        cands_ki = rom_items_by_ik.get(ik_ki, [])
        hits_ki = [
            c for c in cands_ki
            if zk_ki == c[1] or zk_ki in c[1] or c[1].startswith(zk_ki)
            or (zk_ki == 'nimbasacity' and 'nimbasa' in c[1])
        ]
        for z_c, _zsl_c, znm_c, iid_c, fl_c in hits_ki:
            inm_c = lut.item_names[iid_c] if iid_c < len(lut.item_names) else ik_ki
            lbl_c = f'{inm_c} ({znm_c})'
            _add_pair(flag_to_trk, str(fl_c), tk_ki, lbl_c)
            _add_pair(zone_item_to_trk, f'{z_c}:{iid_c}', tk_ki, lbl_c)

    # Flag-backed static/gift/Foongus map pins verified directly from a/1/2/6 & a/0/5/6
    _STATIC_MP_FLAGS: dict[str, list[int]] = {
        'mp:337:11': [932],            # Route 7 Foongus / Amoonguss Ambush #1
        'mp:337:12': [933],            # Route 7 Foongus / Amoonguss Ambush #2
        'mp:326:12': [902],            # Route 4 Static Mandibuzz
        'mp:96:6': [12484, 12485],     # Driftveil Hisuian Zorua
        'mp:461:8': [12621],           # Reversal Mountain Snorlax
        'mp:240:10': [903],            # Undella Bay Jellicent
        'mp:515:11': [868],            # Seaside Cave Crustle
        'mp:263:0': [862],             # Marvelous Bridge Gift Magikarp
        'mp:584:0': [946],             # Nature Preserve Shiny Haxorus
        'mp:1042:1': [13762],          # Route 36 Sudowoodo
        'mp:1053:6': [13795],          # Lake of Rage Shiny Gyarados
        'mp:90465:0': [12664, 12665],  # Humilau City Manaphy Egg
        'mp:1044:2': [16354, 16355],   # Ecruteak AZ's Eternal Flower Floette
    }
    _NON_LEG_FLAG_ONLY_MPS = {
        'mp:337:11', 'mp:337:12', 'mp:326:12', 'mp:461:8', 'mp:240:10',
        'mp:515:11', 'mp:263:0', 'mp:1042:1',
    }
    _SHINY_MP_SPECIES: dict[str, tuple[int, str]] = {
        'mp:584:0': (612, 'Shiny Haxorus (Nature Preserve)'),
        'mp:1053:6': (130, 'Shiny Gyarados (Lake of Rage)'),
    }

    for real_z, pin_entries in pins_by_real_zid.items():
        if not (0 <= real_z < nz):
            continue
        rec_z = zh_blob[real_z * 48 : (real_z + 1) * 48]
        ent_id = struct.unpack_from('<H', rec_z, 0x16)[0]
        scr_id = struct.unpack_from('<H', rec_z, 0x06)[0]
        zone_scr = bytes(n056.files[scr_id]) if scr_id < len(n056.files) else b''
        z_title = pf_zones.get(str(real_z), ['Unknown Area'])[0]

        # Build queues of map pins by (is_hidden, item_norm) for exact ROM flag assignment
        hid_q: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
        ball_q: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
        for mz, pi, p, z_slug in pin_entries:
            pk = p.get('k', '')
            trk_mp = f'mp:{mz}:{pi}'
            raw_lbl = (p.get('l') or '').strip()

            # Static / Gift / Postgame Pokémon pins (and Foongus ambushes)
            is_static_or_gift = (
                pk in ('static', 'gift')
                or (pk == 'later' and p.get('ok') in ('static', 'gift'))
                or (pk == 'postgame' and (raw_lbl.startswith('Static:') or raw_lbl.startswith('Gift:')))
            )
            if is_static_or_gift:
                if trk_mp == 'mp:427:0':
                    if not valid_trks or trk_mp in valid_trks:
                        starter_trk.append([trk_mp, 'Aspertia Starter Gift'])
                    continue
                if trk_mp in _STATIC_MP_FLAGS:
                    for fl_s in _STATIC_MP_FLAGS[trk_mp]:
                        _add_pair(flag_to_trk, str(fl_s), trk_mp, f'{raw_lbl} ({z_title})')
                if trk_mp in _SHINY_MP_SPECIES:
                    sh_id, sh_lbl = _SHINY_MP_SPECIES[trk_mp]
                    _add_pair(shiny_to_trk, str(sh_id), trk_mp, sh_lbl)
                if trk_mp == 'mp:90232:2':
                    _add_var(20601, 2, trk_mp, 'Poipole Gift (Giant Chasm)')
                if trk_mp not in _NON_LEG_FLAG_ONLY_MPS and trk_mp not in _SHINY_MP_SPECIES:
                    # Resolve species name(s) inside "Static: Cobalion (Lv 50) / ..." or "Gift: Manaphy Egg"
                    clean_s = re.sub(r'^(Static|Gift):\s*', '', raw_lbl)
                    for part_s in clean_s.split('/'):
                        nm_s = re.sub(r'\s*\(.*?\)', '', part_s).replace(' Egg', '').strip()
                        nk_s = norm_key(nm_s)
                        if trk_mp == 'mp:96:6':
                            nk_s = 'hisuianzorua'
                        sf_s = name_norm_to_sf.get(nk_s)
                        if sf_s:
                            nd_s, fm_s = sf_s
                            _add_pair(sp_to_trk, f'{nd_s}-{fm_s}' if fm_s else str(nd_s), trk_mp, f'{nm_s} ({z_title})')
                continue

            if pk not in ('item', 'hidden', 'later', 'postgame'):
                continue
            it_nm = (p.get('it') or p.get('l') or '').strip()
            it_nm_clean = re.sub(r'^\d+[×x]\s*', '', it_nm).replace(' (NPC)', '').strip()
            ik_p = norm_key(it_nm_clean)
            if not ik_p:
                continue
            lbl_mp = f'{it_nm_clean} ({z_title})'
            iid_p = item_norm_to_id.get(ik_p)
            if iid_p:
                _add_pair(zone_item_to_trk, f'{real_z}:{iid_p}', trk_mp, lbl_mp)
                if _UNIQUE_ITEM_RE.search(lut.item_names[iid_p]) or str(iid_p) in pf_mega_stones:
                    _add_pair(item_to_trk, str(iid_p), trk_mp, lbl_mp)
                # Link matching chapter ki:... on same zone
                for tk_ki in ki_by_ik_zk.get((ik_p, z_slug), []):
                    _add_pair(zone_item_to_trk, f'{real_z}:{iid_p}', tk_ki, lbl_mp)
            is_hid_pin = (pk == 'hidden') or (pk == 'later' and p.get('ok') == 'hidden')
            if is_hid_pin:
                hid_q[ik_p].append((trk_mp, lbl_mp, z_slug))
            else:
                ball_q[ik_p].append((trk_mp, lbl_mp, z_slug))

        if ent_id >= len(n126.files):
            continue
        ed = bytes(n126.files[ent_id])
        if len(ed) < 8:
            continue
        nb, nn = ed[4], ed[5]
        pos = 8
        for _ in range(nb):
            if pos + 20 > len(ed):
                break
            scr_b, cond_b, _d_b, is_r_b, _u_b = _BG_STRUCT.unpack_from(ed, pos)
            pos += 20
            if is_r_b:
                continue
            dec_h = None
            if cond_b == 2 and scr_b >= 8000:
                dec_h = _dec_item_scr(f1241, scr_b - 8000, is_hid=True)
            elif cond_b == 2 and 1 <= scr_b < 2000 and zone_scr:
                dec_h = _dec_item_scr(zone_scr, scr_b, is_hid=False)
            if dec_h and dec_h[2] > 0:
                iid_h, _qty_h, fl_h = dec_h
                inm_h = lut.item_names[iid_h] if iid_h < len(lut.item_names) else ''
                ik_h = norm_key(inm_h)
                if hid_q.get(ik_h):
                    trk_mp, lbl_mp, z_slug = hid_q[ik_h].pop(0)
                    _add_pair(flag_to_trk, str(fl_h), trk_mp, lbl_mp)
                    for tk_ki in ki_by_ik_zk.get((ik_h, z_slug), []):
                        _add_pair(flag_to_trk, str(fl_h), tk_ki, lbl_mp)
        for _ in range(nn):
            if pos + 36 > len(ed):
                break
            _uid_n, model_n, _mv_n, _k_n, fl_n, scr_n, _dr_n, _p0_n, _p1_n, _p2_n, _w_n, _h_n, is_r_n, _u_n = _NPC_STRUCT.unpack_from(ed, pos)
            pos += 36
            if is_r_n or fl_n == 0:
                continue
            if model_n == 110:
                dec_b = None
                if 7000 <= scr_n < 8000:
                    dec_b = _dec_item_scr(f1240, scr_n - 7000 + 1, is_hid=False)
                elif 1 <= scr_n < 2000 and zone_scr:
                    dec_b = _dec_item_scr(zone_scr, scr_n, is_hid=False)
                if dec_b:
                    iid_b = dec_b[0]
                    inm_b = lut.item_names[iid_b] if iid_b < len(lut.item_names) else ''
                    ik_b = norm_key(inm_b)
                    if ball_q.get(ik_b):
                        trk_mp, lbl_mp, z_slug = ball_q[ik_b].pop(0)
                        _add_pair(flag_to_trk, str(fl_n), trk_mp, lbl_mp)
                        for tk_ki in ki_by_ik_zk.get((ik_b, z_slug), []):
                            _add_pair(flag_to_trk, str(fl_n), tk_ki, lbl_mp)

    # 8d. Milestone Bosses & Rivals (all Normal, Challenge & Starter-Variant TIDs -> boss:{slug} + anchor)
    for slug_b, spec_b in (boss_spec_by_slug or {}).items():
        b_anc = f'boss-{slug_b}'
        for tk_tid in (spec_b.get('normal_tid'), spec_b.get('challenge_tid')):
            if tk_tid:
                tr_meta_b = (trainer_db or {}).get(str(int(tk_tid)), {})
                raw_t = str(spec_b.get('title') or slug_b.title())
                short_t = raw_t.split('—')[-1].strip() if '—' in raw_t else raw_t
                b_title = str(tr_meta_b.get('n') or short_t)
                tid_to_boss[str(int(tk_tid))] = [slug_b, b_title, b_anc]
    # Also attach all 3 starter variants for Rival Milestone battles (hugh-1..6, silver-1..3)
    starter_grp_by_first = {int(g[0]): g for g in (starter_groups or {}).keys()}
    for first_tid, r_slug in (rival_milestone_slugs or {}).items():
        tids_r = starter_grp_by_first.get(int(first_tid), (int(first_tid),))
        tr_meta_r = (trainer_db or {}).get(str(first_tid), {})
        r_anc = str(tr_meta_r.get('a') or f'sd-tr-{first_tid}')
        r_nm = str(tr_meta_r.get('n') or r_slug.replace('-', ' ').title())
        for r_tid in tids_r:
            tid_to_boss[str(int(r_tid))] = [r_slug, r_nm, r_anc]

    # 8e. Story Events (ev:{zid}:{code}) -> linked trainer wins + chapter progression
    ch_by_zid: dict[int, int] = {}
    for m in maps_manifest:
        mch_s = str(m.get('ch') or '')
        m_num = re.search(r'ch-(\d+)', mch_s)
        if m_num:
            ch_by_zid[int(m['zid'])] = int(m_num.group(1))
    for ev_z, specs_e in (map_event_specs or {}).items():
        ev_z_i = int(ev_z)
        real_ev_z = ev_z_i // 100 if ev_z_i >= 10000 else ev_z_i
        ch_n = ch_by_zid.get(ev_z_i) or ch_by_zid.get(real_ev_z) or 0
        for idx_e, sp_e in enumerate(specs_e):
            code_e = f'E{idx_e + 1}'
            trk_e = f'ev:{ev_z_i}:{code_e}'
            if valid_trks and trk_e not in valid_trks:
                continue
            ttl_e = str(sp_e.get('title') or f'Story Event {code_e}')
            ev_meta.append([trk_e, real_ev_z, ch_n, ttl_e])
            for t_ev in (sp_e.get('tids') or []):
                _add_pair(tid_to_ev, str(int(t_ev)), trk_e, ttl_e)

    # 8f. ALL 146 Legendary / Static Appendix Entries (leg:*), ALL 14 Gift Pokémon (gift:*),
    #     ALL 6 Secret Cards (secret:*) & ALL 35 NPC/Xtransceiver Trades (trade:0..34)
    for tk in sorted(valid_trks):
        if tk.startswith('leg:'):
            m_leg = re.match(r'^leg:(\d+)_(\d+)_', tk)
            if m_leg:
                rsid_l, lfm = int(m_leg.group(1)), int(m_leg.group(2))
                nat_l = sid_to_nat.get(rsid_l, rsid_l if 1 <= rsid_l <= 1025 else 0)
                if nat_l > 0:
                    sp_nm_l = lut.species_names[rsid_l] if rsid_l < len(lut.species_names) else f'#{nat_l}'
                    _add_pair(sp_to_trk, f'{nat_l}-{lfm}' if lfm else str(nat_l), tk, sp_nm_l)
        elif tk.startswith('gift:'):
            if tk == 'gift:choice:unova-starter':
                starter_trk.append([tk, 'Unova Starter Gift'])
            elif tk.startswith('gift:25_1_'):
                _add_pair(flag_to_trk, '12563', tk, 'Cosplay Pikachu')
                for cf in range(1, 7):
                    _add_pair(sp_to_trk, f'25-{cf}', tk, 'Cosplay Pikachu')
            elif tk.startswith('gift:25_7_'):
                for cfl in range(12766, 12774):
                    _add_pair(flag_to_trk, str(cfl), tk, 'Cap Pikachu')
                for cf in range(7, 16):
                    _add_pair(sp_to_trk, f'25-{cf}', tk, 'Cap Pikachu')
            elif tk.startswith('gift:585_0_'):
                _add_pair(flag_to_trk, '426', tk, 'Seasonal Deerling Gift')
            elif tk.startswith('gift:133_0_postgame'):
                _add_pair(flag_to_trk, '394', tk, "Amanita's Eevee")
            elif tk.startswith('gift:443_0_'):
                _add_pair(flag_to_trk, '428', tk, "Benga's Shiny Gift")
                _add_pair(flag_to_trk, '750', tk, "Benga's Shiny Gift")
            elif tk.startswith('gift:490_0_'):
                _add_pair(flag_to_trk, '12664', tk, 'Manaphy Egg Gift')
                _add_pair(flag_to_trk, '12665', tk, 'Manaphy Egg Gift')
                _add_pair(sp_to_trk, '490', tk, 'Manaphy Egg Gift')
            elif tk.startswith('gift:1052_0_'):
                _add_var(20610, 2, tk, 'Cosmog Gift')
                _add_pair(sp_to_trk, '789', tk, 'Cosmog Gift')
            elif tk.startswith('gift:1041_0_'):
                _add_var(20601, 2, tk, 'Poipole Gift')
                _add_pair(sp_to_trk, '803', tk, 'Poipole Gift')
            elif tk.startswith('gift:1069_0_'):
                _add_var(20570, 2, tk, 'Kubfu Gift')
                _add_pair(sp_to_trk, '891', tk, 'Kubfu Gift')
            elif tk.startswith('gift:133_0_johto'):
                _add_pair(flag_to_trk, '13461', tk, "Bill's Eevee")
            elif tk.startswith('gift:717_5_'):
                _add_pair(flag_to_trk, '16354', tk, "AZ's Eternal Flower Floette")
                _add_pair(flag_to_trk, '16355', tk, "AZ's Eternal Flower Floette")
                _add_pair(sp_to_trk, '670-5', tk, "AZ's Eternal Flower Floette")
            elif tk.startswith('gift:236_0_'):
                _add_pair(flag_to_trk, '13580', tk, "Kiyo's Tyrogue")
                _add_pair(flag_to_trk, '13581', 'tr:1259', 'Black Belt Kiyo')
            elif tk.startswith('gift:147_0_'):
                _add_var(20853, 4, tk, 'Extreme Speed Dratini')
        elif tk.startswith('secret:'):
            if 'hisuianzorua' in tk:
                _add_pair(flag_to_trk, '12484', tk, 'Hisuian Zorua')
                _add_pair(flag_to_trk, '12485', tk, 'Hisuian Zorua')
                _add_pair(sp_to_trk, '570-1', tk, 'Hisuian Zorua')
            elif 'shinytyranitar' in tk:
                _add_pair(flag_to_trk, '12541', tk, 'Shiny Tyranitar Lv 95')
                _add_var(20548, 2, tk, 'Shiny Tyranitar Lv 95')
                _add_pair(shiny_to_trk, '248', tk, 'Shiny Tyranitar Lv 95')
            elif 'shinymusharna' in tk:
                _add_pair(flag_to_trk, '12606', tk, 'Shiny Musharna Lv 75')
                _add_var(20553, 2, tk, 'Shiny Musharna Lv 75')
                _add_pair(shiny_to_trk, '518', tk, 'Shiny Musharna Lv 75')
            elif 'cosplaypikachu' in tk:
                _add_pair(flag_to_trk, '12563', tk, 'Cosplay Pikachu')
                for cf in range(1, 7):
                    _add_pair(sp_to_trk, f'25-{cf}', tk, 'Cosplay Pikachu')
            elif 'originalcappikachu' in tk:
                for cfl in range(12766, 12774):
                    _add_pair(flag_to_trk, str(cfl), tk, 'Cap Pikachu')
                for cf in range(7, 16):
                    _add_pair(sp_to_trk, f'25-{cf}', tk, 'Cap Pikachu')
            elif 'shinyjohtostarter' in tk:
                _add_pair(flag_to_trk, '13555', tk, 'Shiny Johto Starter')
                for jsid in ('152', '155', '158'):
                    _add_pair(shiny_to_trk, jsid, tk, 'Shiny Johto Starter')
        elif tk.startswith('trade:'):
            tr_idx_s = tk.split(':', 1)[1]
            if tr_idx_s.isdigit():
                tr_i = int(tr_idx_s)
                if tr_i < 12:
                    t_lbl = f'Yancy Xtransceiver Trade #{tr_i + 1}'
                elif tr_i < 24:
                    t_lbl = f'Curtis Xtransceiver Trade #{tr_i - 11}'
                else:
                    t_lbl = f'In-Game Trade #{tr_i - 23}'
                _add_pair(trade_id_to_trk, str(tr_i), tk, t_lbl)

    # Exact ROM flags for all 11 Overworld NPC Trades (trade:24..34) verified from DoNpcTrade (0x01B4)
    for _tr_fl, _tr_ids, _tr_lbl in (
        (412, (24, 25), 'Route 4 NPC Trade (Cottonee / Petilil)'),
        (256, (26,), 'Route 7 NPC Trade (Gigalith)'),
        (405, (27,), 'Humilau NPC Trade (Tangrowth)'),
        (259, (28,), 'Route 15 NPC Trade (Rotom)'),
        (431, (29,), 'Accumula NPC Trade (Ambipom)'),
        (432, (30,), 'Accumula NPC Trade (Alakazam)'),
        (13502, (31,), 'Olivine NPC Trade (Electrode)'),
        (13425, (32,), 'Violet NPC Trade (Onix)'),
        (13453, (33,), 'Goldenrod NPC Trade (Machoke)'),
        (13520, (34,), 'Blackthorn NPC Trade (Dodrio)'),
    ):
        for _ti in _tr_ids:
            _add_pair(flag_to_trk, str(_tr_fl), f'trade:{_ti}', _tr_lbl)

    # BB2-verified extended item reward workvars & pickup flags (persist even if item is moved/sold)
    for _ev_vid, _ev_min, _ev_trk, _ev_lbl in (
        (20483, 1, 'ki_app:tools:keystone', 'Key Stone'),
        (20533, 3, 'ki_app:megastones:lopunnite', 'Lopunnite'),
        (20546, 1, 'ki_app:tools:oaksletter', "Oak's Letter"),
        (20572, 1, 'ki_app:megastones:crabominite', 'Crabominite'),
        (20888, 1, 'ki_app:tools:clearbellsilverwing', 'Clear Bell + Silver Wing'),
    ):
        _add_var(_ev_vid, _ev_min, _ev_trk, _ev_lbl)

    for _ef_id, _ef_trk, _ef_lbl in (
        (12468, 'tm:184', 'TM184 (Iono Reward)'),
        (14388, 'tm:171', 'TM171'),
        (14585, 'tm:99', 'TM99'),
        (14600, 'tm:103', 'TM103'),
        (14591, 'tm:111', 'TM111'),
        (14422, 'tm:114', 'TM114'),
        (14438, 'tm:117', 'TM117'),
        (12680, 'ki_app:formitems:rustedshield', 'Rusted Shield'),
        (12682, 'ki_app:formitems:rustedsword', 'Rusted Sword'),
        (12702, 'ki_app:formitems:prisonbottle', 'Prison Bottle'),
        (12774, 'ki_app:formitems:adamantcrystal', 'Adamant Crystal'),
        (12775, 'ki_app:formitems:lustrousglobe', 'Lustrous Globe'),
        (12779, 'ki_app:formitems:tealmask', 'Teal Mask'),
        (16353, 'ki_app:megastones:floettite', 'Floettite'),
        (16373, 'ki_app:megastones:zygardite', 'Zygardite'),
        (16378, 'ki_app:formitems:cornerstonemask', 'Cornerstone Mask'),
        (16380, 'ki_app:formitems:wellspringmask', 'Wellspring Mask'),
        (16382, 'ki_app:formitems:hearthflamemask', 'Hearthflame Mask'),
    ):
        _add_pair(flag_to_trk, str(_ef_id), _ef_trk, _ef_lbl)

    # Map Gym interior zones to their boss spread anchor too!
    _GYM_INTERIOR_ANCHORS = {
        'aspertia gym': 'boss-cheren', 'virbank gym': 'boss-roxie', 'castelia gym': 'boss-burgh',
        'nimbasa gym': 'boss-elesa', 'driftveil gym': 'boss-clay', 'mistralton gym': 'boss-skyla',
        'opelucid gym': 'boss-drayden', 'humilau gym': 'boss-marlon',
        'violet gym': 'boss-falkner', 'azalea gym': 'boss-bugsy', 'goldenrod gym': 'boss-whitney',
        'ecruteak gym': 'boss-morty', 'cianwood gym': 'boss-chuck', 'olivine gym': 'boss-jasmine',
        'mahogany gym': 'boss-pryce', 'blackthorn gym': 'boss-clair',
    }
    for zs_k, zv in pf_zones.items():
        if not zv[1]:
            g_anc = _GYM_INTERIOR_ANCHORS.get((zv[0] or '').strip().lower())
            if g_anc:
                zv[1] = g_anc

    pf_data = {
        'zones': pf_zones,
        'zoneDex': pf_zone_dex,
        'itemsById': pf_items_by_id,
        'megaStones': pf_mega_stones,
        'abilities': pf_abilities,
        'sidToNat': sid_to_nat_arr,
        'special': {
            'legend': sorted(LEGENDARY_IDS),
            'mythical': sorted(MYTHICAL_IDS),
            'ub': sorted(ULTRA_BEAST_IDS),
            'paradox': sorted(PARADOX_IDS),
        },
        'totalTrainers': int(total_trainers),
        'unovaBadgeSlugs': ['cheren', 'roxie', 'burgh', 'elesa', 'clay', 'skyla', 'drayden', 'marlon'],
        'johtoBadgeSlugs': ['falkner', 'bugsy', 'whitney', 'morty', 'chuck', 'jasmine', 'pryce', 'clair'],
        'sync': {
            'flagToTrk': dict(flag_to_trk),
            'varToTrk': dict(var_to_trk),
            'itemToTrk': dict(item_to_trk),
            'zoneItemToTrk': dict(zone_item_to_trk),
            'tidToBoss': tid_to_boss,
            'tidToEv': dict(tid_to_ev),
            'evMeta': ev_meta,
            'spToTrk': dict(sp_to_trk),
            'shinyToTrk': dict(shiny_to_trk),
            'grottoToTrk': dict(grotto_to_trk),
            'tradeIdToTrk': dict(trade_id_to_trk),
            'starterTrk': starter_trk,
        },
    }
    return {
        'pf_data': pf_data,
        'wild_held_html': wild_held_html,
        'shiny_rates_html': shiny_rates_html,
        'natures_matrix_html': natures_matrix_html,
    }
