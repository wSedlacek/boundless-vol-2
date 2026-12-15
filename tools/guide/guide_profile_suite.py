"""Trainer Profile, 3DS C-Gear LiveSync, Save File Reader, Team Coverage, 40-Box PC Inspector,
Gen 5 Damage Calculator, Shiny Hunt Tracker, Companion Tools & Reference Parity module
for the Boundless Black 2 Redux Official Strategy Guide.
"""
from __future__ import annotations

import html
import json
import re
import struct
from collections import defaultdict
from pathlib import Path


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
    from tools.redux_lib import decode_gen5_text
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
        nm = zid_to_title.get(z) or (loc_names[name_id] if name_id < len(loc_names) else f'Zone #{z}')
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

    # 2. Zone Recommender dataset: all 219 Redux encounter tables -> seasonal species IDs + guide anchor
    enc_to_zid: dict[int, int] = {}
    for m in maps_manifest:
        ez = int(m.get('enc_id', -1))
        if ez >= 0 and ez not in enc_to_zid:
            enc_to_zid[ez] = int(m['zid'])
    pf_zone_dex: list[list] = []
    enc_zones_by_sp: dict[int, list[tuple[str, str]]] = defaultdict(list)
    for loc in enc_all:
        eid = int(loc['enc_id'])
        raw_znm = str(loc.get('name') or '').strip()
        if not raw_znm or raw_znm.startswith('Zone enc_'):
            znm = enc_to_rom_name.get(eid) or f'Zone #{eid}'
        else:
            znm = raw_znm
        zid_m = enc_to_zid.get(eid)
        anc = f'zone-{zid_m}' if zid_m is not None else f'enc-{eid}'
        season_sets: list[list[int]] = []
        union_sids: set[int] = set()
        base_methods = loc.get('methods') or {}
        sm_obj = loc.get('season_methods') or {}
        for s_idx in range(4):
            # Merge base methods with any seasonal overrides (keys '0'..'3')
            merged_m = dict(base_methods)
            ov = sm_obj.get(str(s_idx)) or {}
            if isinstance(ov, dict):
                merged_m.update(ov)
            s_ids: set[int] = set()
            for method_list in merged_m.values():
                if not isinstance(method_list, list):
                    continue
                for slot in method_list:
                    sp_nm = slot.get('species') if isinstance(slot, dict) else None
                    if not sp_nm:
                        continue
                    try:
                        sid_w = int(lut.species_id(sp_nm))
                        if 1 <= sid_w <= 1025:
                            s_ids.add(sid_w)
                            union_sids.add(sid_w)
                    except Exception:
                        pass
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
        rec_m = pidx_by_sp_fm.get((int(sid_m), int(fm_m)))
        disp_m = rec_m['n'] if rec_m else ''
        is_gmax = 1 if ('Mega G' in disp_m or 'G-Max' in disp_m or 'Gigantamax' in disp_m) else 0
        snm = lut.item_names[iid_m] if 0 <= iid_m < len(lut.item_names) else f'Item #{iid_m}'
        pf_mega_stones[str(int(iid_m))] = [int(sid_m), int(fm_m), is_gmax, snm]

    # 4. Ability ID -> Name list
    pf_abilities = [(nm or '').strip() for nm in lut.ability_names]

    # 5. Wild Held Items Reference Table (compiled live from a/0/1/6 + Redux wild encounters!)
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
        f'<p>Compiled directly from Redux wild encounters &amp; species drop slots. Lead with <b>Compound Eyes</b> (raises 50%→60%, 5%→20%) + <b>Thief</b> / <b>Covet</b> / <b>Frisk</b>.</p></div>'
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
        f'<p>Boundless Black 2 Enhanced hard-locks <b>ORAS DexNav Shiny Odds</b> &amp; <b>Overworld Shiny Sparkles</b> always ON in all modes. Base Shiny rate is <b>1 / 512</b> (<b>1 / 171</b> with Shiny Charm), scaling all the way down to <b>1 / 98</b> at Search Level 100+ &amp; Chain 100+.</p></div></div>'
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
                f'<td class="{cls}" onclick="selectNatureCell(this,\'{nat_nm}\',\'{html.escape(eff)}\')" title="{html.escape(eff)}">'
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

    # Exact 1:1 bijection between BB2 internal species IDs (1..649, 710..1085) and National Dex IDs (1..1025)
    sid_to_nat: dict[int, int] = {i: i for i in range(1, 650)}
    name_norm_to_sf: dict[str, tuple[int, int]] = {}
    for rec_d in (dex_json_records or []):
        rs_i = int(rec_d.get('i') or 0)
        nd_d = int(rec_d.get('d') or 0)
        fm_d = int(rec_d.get('f') or 0)
        nm_d = str(rec_d.get('n') or '').strip()
        if fm_d == 0 and rs_i > 0 and nd_d > 0:
            sid_to_nat[rs_i] = nd_d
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
    grotto_ids_by_real_zid: dict[int, list[int]] = defaultdict(list)
    for z_all in range(nz):
        rec_a = zh_blob[z_all * 48 : (z_all + 1) * 48]
        ent_a = struct.unpack_from('<H', rec_a, 0x16)[0]
        scr_a = struct.unpack_from('<H', rec_a, 0x06)[0]
        zscr_a = bytes(n056.files[scr_a]) if scr_a < len(n056.files) else b''
        z_title_a = pf_zones.get(str(z_all), [f'Zone #{z_all}'])[0]
        z_slug_a = norm_key(z_title_a)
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
                if iid_ha < len(lut.item_names):
                    rom_items_by_ik[norm_key(lut.item_names[iid_ha])].append((z_all, z_slug_a, z_title_a, iid_ha, fl_ha))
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
                    if iid_ba < len(lut.item_names):
                        rom_items_by_ik[norm_key(lut.item_names[iid_ba])].append((z_all, z_slug_a, z_title_a, iid_ba, fl_na))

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
        z_title = pf_zones.get(str(real_z), [f'Zone #{real_z}'])[0]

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
                _add_pair(flag_to_trk, '13581', tk, "Kiyo's Tyrogue")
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


def get_profile_css() -> str:
    """Return CSS for Profile, 3DS LiveSync, Team Coverage, 40-Box PC, Damage Calc, Shiny Hunt & Companion Tools.
    Note: Returned as a plain string (not inside f-string), so single braces are used.
    Zero vh units, balanced braces & quotes.
    """
    return r"""
/* =========================================================================
   Trainer Profile, 3DS C-Gear LiveSync, Team Coverage, PC Boxes,
   Damage Calculator, Shiny Hunt Tracker & Companion Suite
   ========================================================================= */
.tb-prof-btn { position: relative; width: 30px; min-width: 30px; padding: 0; gap: 0; }
.tb-sync-dot {
  width: 7px; height: 7px; border-radius: 999px; flex-shrink: 0;
  background: #64748b; transition: background .2s, box-shadow .2s;
}
.tb-prof-btn .tb-sync-dot {
  position: absolute; top: 3px; right: 3px; width: 6px; height: 6px;
  box-shadow: 0 0 0 1.5px #f8fafc;
}
html[data-theme="dark"] .tb-prof-btn .tb-sync-dot { box-shadow: 0 0 0 1.5px #18181b; }
.tb-sync-dot.is-live { background: #22c55e; box-shadow: 0 0 8px rgba(34,197,94,.85); animation: pfPulse 1.8s infinite; }
.tb-sync-dot.is-sav { background: #38bdf8; box-shadow: 0 0 7px rgba(56,189,248,.75); }
.tb-sync-dot.is-connecting { background: #f59e0b; box-shadow: 0 0 7px rgba(245,158,11,.75); }
@keyframes pfPulse { 0%,100% { opacity: 1; } 50% { opacity: .45; } }

/* Floating LiveSync Status Pill (visible only while 3DS LiveSync is connected) */
.ls-live-bar {
  position: fixed; bottom: 14px; left: 16px; z-index: 860;
  display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
  max-width: calc(100% - 104px);
  padding: 7px 12px; border-radius: 12px;
  background: rgba(255,255,255,.97); color: #0f172a;
  border: 1.5px solid #10b981;
  box-shadow: 0 10px 28px rgba(15,23,42,.18);
  font-size: 12px; font-weight: 700;
}
.ls-live-bar[hidden] { display: none !important; }
body.ls-bar-open .guide-toast { bottom: 68px; }
.ls-live-tag { display: inline-flex; align-items: center; gap: 6px; color: #065f46; font-weight: 900; }
.ls-live-btn {
  padding: 3px 9px; border-radius: 7px; border: 1px solid #cbd5e1;
  background: #f8fafc; color: #0f172a; font: inherit; font-size: 11px;
  font-weight: 800; cursor: pointer;
}
.ls-live-btn:hover { background: #eff6ff; border-color: #3b82f6; color: #1d4ed8; }
.ls-live-btn.ls-af-on { background: #ecfdf5; border-color: #10b981; color: #065f46; }
.ls-live-battle { background: #fef2f2; border-color: #f87171; color: #991b1b; }
.ls-live-battle.is-wild { background: #ecfdf5; border-color: #34d399; color: #065f46; }
.ls-live-battle.is-shiny { background: #fffbeb; border-color: #f59e0b; color: #92400e; }
.ls-season-pill { font-size: 11px; font-weight: 800; color: #334155; background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 999px; padding: 2px 8px; white-space: nowrap; }
.ls-live-sync-cnt { font-size: 11px; font-weight: 800; color: #065f46; background: #ecfdf5; border: 1px solid #6ee7b7; border-radius: 999px; padding: 2px 8px; }
html[data-theme="dark"] .ls-live-bar { background: rgba(15,23,42,.95); color: #f8fafc; border-color: rgba(34,197,94,.45); box-shadow: 0 10px 28px rgba(0,0,0,.45); }
html[data-theme="dark"] .ls-live-tag { color: #86efac; }
html[data-theme="dark"] .ls-live-btn { border-color: rgba(255,255,255,.18); background: rgba(255,255,255,.08); color: #f8fafc; }
html[data-theme="dark"] .ls-live-btn:hover { background: rgba(56,189,248,.22); border-color: rgba(56,189,248,.55); color: #f8fafc; }
html[data-theme="dark"] .ls-live-btn.ls-af-on { background: rgba(16,185,129,.26); border-color: rgba(52,211,153,.62); color: #a7f3d0; }
html[data-theme="dark"] .ls-live-battle { background: rgba(220,38,38,.25); border-color: rgba(248,113,113,.55); color: #fecaca; }
html[data-theme="dark"] .ls-live-battle.is-wild { background: rgba(16,185,129,.24); border-color: rgba(52,211,153,.55); color: #a7f3d0; }
html[data-theme="dark"] .ls-live-battle.is-shiny { background: rgba(245,158,11,.24); border-color: rgba(251,191,36,.65); color: #fde68a; }
html[data-theme="dark"] .ls-season-pill { color: #e2e8f0; background: rgba(148,163,184,.16); border-color: rgba(148,163,184,.35); }
html[data-theme="dark"] .ls-live-sync-cnt { color: #86efac; background: rgba(34,197,94,.16); border-color: rgba(34,197,94,.38); }
@keyframes lsBattlePulse {
  0% { box-shadow: 0 0 0 0 rgba(251,191,36,.85), 0 0 0 3px rgba(251,191,36,.75); }
  50% { box-shadow: 0 0 0 10px rgba(251,191,36,0), 0 0 0 3px rgba(52,211,153,.85); }
  100% { box-shadow: 0 0 0 0 rgba(251,191,36,0), 0 0 0 0 rgba(52,211,153,0); }
}
.ls-battle-hi { animation: lsBattlePulse 1.8s ease-out 1; scroll-margin-top: var(--hdr-offset, 126px); }
.ls-wild-hi { outline: 2px solid #22c55e; outline-offset: 2px; border-radius: 8px; animation: lsBattlePulse 1.6s ease-out 1; }

/* Profile Root & Sub-Tab Bar */
#view-profile { width: 100%; max-width: 100%; min-width: 0; }
.pf-shell { width: 100%; max-width: 1180px; min-width: 0; box-sizing: border-box; margin: 18px auto 32px; padding: 0 18px; }
.pf-top-hdr {
  display: flex; align-items: flex-end; justify-content: space-between; gap: 14px; flex-wrap: wrap;
  margin-bottom: 14px; min-width: 0;
}
.pf-top-hdr h2 { margin: 2px 0 4px; font-size: 24px; font-weight: 900; }
.pf-title-short, .pf-tab-short { display: none; }
.pf-top-sub { margin: 0; font-size: 13px; color: var(--muted, #64748b); }
.pf-subtabs {
  display: flex; gap: 6px; flex-wrap: wrap; padding: 6px; width: 100%; max-width: 100%; min-width: 0; box-sizing: border-box;
  background: var(--card, #ffffff); border: 1px solid var(--border, #e2e8f0);
  border-radius: 12px; margin-bottom: 16px;
}
.pf-tab-btn {
  padding: 7px 13px; border-radius: 8px; border: 1px solid transparent;
  background: transparent; color: var(--muted, #475569);
  font: inherit; font-size: 12.5px; font-weight: 800; cursor: pointer;
  display: inline-flex; align-items: center; gap: 6px; transition: all .14s;
}
.pf-tab-btn:hover { background: rgba(148,163,184,.12); color: var(--ink, #0f172a); }
.pf-tab-btn.active {
  background: #2563eb; color: #ffffff; border-color: #1d4ed8;
  box-shadow: 0 2px 8px rgba(37,99,235,.28);
}
.pf-pane { display: none; min-width: 0; max-width: 100%; }
.pf-pane.active { display: block; }

/* Cards & Grids */
.pf-grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin-bottom: 14px; min-width: 0; }
.pf-grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin-bottom: 14px; min-width: 0; }
.pf-grid-4 { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin-bottom: 14px; min-width: 0; }
.pf-card {
  background: var(--card, #ffffff); border: 1px solid var(--border, #e2e8f0);
  border-radius: 14px; padding: 15px 16px; margin-bottom: 14px; min-width: 0; max-width: 100%; box-sizing: border-box;
  overflow: clip;
}
.pf-grid-2 > .pf-card, .pf-grid-3 > .pf-card { margin-bottom: 0; }
.pf-card-hdr {
  display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
  margin: -15px -16px 11px; padding: 12px 16px 9px; background: var(--card, #ffffff);
  border-bottom: 1px solid var(--border, #e2e8f0);
  position: sticky; top: calc(var(--topbar-h, 96px) - 1px); z-index: 18;
  transition: box-shadow .16s ease;
}
.pf-card-hdr.pf-hdr-inline { flex-wrap: nowrap; }
.pf-card-hdr h3 { margin: 0; font-size: 15px; font-weight: 900; display: inline-flex; align-items: center; gap: 7px; min-width: 0; }
.pf-card-hdr.pf-hdr-inline h3 { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.pf-pill {
  display: inline-flex; align-items: center; justify-content: center; gap: 5px;
  padding: 3px 10px; border-radius: 999px; white-space: nowrap; flex-shrink: 0;
  font-size: 11px; font-weight: 800; line-height: 1.15; font-variant-numeric: tabular-nums;
  background: rgba(148,163,184,.15); color: var(--ink, #0f172a);
}
.pf-select-sm { padding: 5px 9px; font-size: 12px; font-weight: 700; min-height: 32px; width: auto; flex-shrink: 0; }
.pf-btn-sm { padding: 5px 10px; font-size: 11.5px; min-height: 32px; white-space: nowrap; flex-shrink: 0; }
.pf-pill.is-ok { background: rgba(16,185,129,.16); color: #059669; }
.pf-pill.is-warn { background: rgba(245,158,11,.16); color: #b45309; }
.pf-pill.is-err { background: rgba(239,68,68,.16); color: #dc2626; }
.pf-btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  padding: 7px 12px; border-radius: 8px; border: 1px solid var(--border, #cbd5e1);
  background: var(--bg-soft, #f8fafc); color: var(--ink, #0f172a); text-decoration: none;
  font: inherit; font-size: 12px; font-weight: 800; cursor: pointer; transition: all .14s;
}
.pf-btn:hover { border-color: #3b82f6; color: #2563eb; }
.pf-btn.pf-primary { background: #2563eb; border-color: #1d4ed8; color: #ffffff; }
.pf-btn.pf-primary:hover { background: #1d4ed8; color: #ffffff; }
.pf-btn.pf-emerald { background: #059669; border-color: #047857; color: #ffffff; }
.pf-btn.pf-emerald:hover { background: #047857; color: #ffffff; }
.pf-btn.pf-danger { background: rgba(220,38,38,.12); border-color: rgba(220,38,38,.35); color: #dc2626; }
.pf-btn:disabled { opacity: .45; cursor: not-allowed; }
.pf-btn[hidden], .pf-pill[hidden], .pf-row[hidden], .pf-card[hidden] { display: none !important; }
.pf-input, .pf-select {
  padding: 7px 10px; border-radius: 8px; border: 1px solid var(--border, #cbd5e1);
  background: var(--bg-soft, #f8fafc); color: var(--ink, #0f172a);
  font: inherit; font-size: 12.5px; min-width: 0;
}
.pf-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.pf-muted { font-size: 12px; color: var(--muted, #64748b); }

/* Trainer Card Hero */
.pf-tc {
  background: linear-gradient(135deg, #0f172a 0%, #1e293b 55%, #1e3a5f 100%);
  color: #f8fafc; border-radius: 14px; padding: 16px 18px;
  border: 1px solid rgba(148,163,184,.28); margin-bottom: 14px;
}
.pf-tc-top { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 12px; }
.pf-tc-id { display: flex; align-items: center; gap: 12px; }
.pf-tc-ava {
  width: 52px; height: 52px; flex-shrink: 0; border-radius: 12px; background: rgba(255,255,255,.1);
  border: 1px solid rgba(255,255,255,.22); display: grid; place-items: center; font-size: 24px;
}
.pf-tc-id > div:last-child { min-width: 0; flex: 1; }
.pf-tc-name { font-size: 20px; font-weight: 900; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.pf-tc-stars { display: inline-flex; gap: 5px; }
.pf-star { padding: 2px 7px; border-radius: 6px; font-size: 11px; font-weight: 900; background: rgba(255,255,255,.1); color: #94a3b8; }
.pf-star.on { background: rgba(250,204,21,.22); color: #fde047; border: 1px solid rgba(250,204,21,.5); }
.pf-tc-meta { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 8px; }
.pf-tc-kv { background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.1); border-radius: 9px; padding: 7px 10px; }
.pf-tc-kv span { display: block; font-size: 10px; font-weight: 800; letter-spacing: .05em; text-transform: uppercase; color: #94a3b8; }
.pf-tc-kv b { font-size: 13.5px; font-weight: 900; color: #f8fafc; }

/* Stat KPI Tiles & Progress Bars */
.pf-kpi {
  background: var(--bg-soft, #f8fafc); border: 1px solid var(--border, #e2e8f0);
  border-radius: 11px; padding: 11px 12px;
}
.pf-kpi-lbl { font-size: 10.5px; font-weight: 800; text-transform: uppercase; letter-spacing: .04em; color: var(--muted, #64748b); }
.pf-kpi-val { font-size: 20px; font-weight: 900; margin: 2px 0 4px; }
.pf-kpi-sub { font-size: 11px; color: var(--muted, #64748b); }
.pf-bar { height: 7px; border-radius: 999px; background: rgba(148,163,184,.2); overflow: hidden; margin-top: 6px; }
.pf-bar-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #2563eb, #38bdf8); transition: width .25s; }
.pf-bar-fill.is-gold { background: linear-gradient(90deg, #d97706, #fbbf24); }
.pf-bar-fill.is-green { background: linear-gradient(90deg, #059669, #34d399); }
.pf-bar-fill.is-purple { background: linear-gradient(90deg, #7c3aed, #c084fc); }

/* 16 Gym Badges Grid */
.pf-badge-grid { display: grid; grid-template-columns: repeat(8, minmax(0, 1fr)); gap: 7px; }
.pf-badge-tile {
  text-align: center; padding: 8px 5px; border-radius: 10px;
  border: 1px solid var(--border, #e2e8f0); background: var(--bg-soft, #f8fafc);
  opacity: .48; cursor: pointer; transition: all .15s;
}
.pf-badge-tile.earned { opacity: 1; border-color: rgba(245,158,11,.55); background: rgba(245,158,11,.1); }
.pf-badge-tile b { display: block; font-size: 11px; font-weight: 900; margin-top: 3px; }
.pf-badge-tile span { display: block; font-size: 10px; color: var(--muted, #64748b); }

/* Gen 1-9 & Alt-Form Breakdown Rows */
.pf-prog-list { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.pf-prog-item {
  padding: 8px 10px; border-radius: 9px; border: 1px solid var(--border, #e2e8f0);
  background: var(--bg-soft, #f8fafc);
}
.pf-prog-top { display: flex; justify-content: space-between; font-size: 11.5px; font-weight: 800; }

/* Dropzone for .sav/.dsv/.srm */
.pf-dropzone {
  border: 2px dashed var(--border, #cbd5e1); border-radius: 11px; padding: 14px;
  text-align: center; background: var(--bg-soft, #f8fafc); transition: all .15s;
}
.pf-dropzone.drag { border-color: #2563eb; background: rgba(37,99,235,.08); }

/* Team Party Cards & 18-Type Coverage Matrix */
.pf-party-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.pf-pmon {
  border: 1px solid var(--border, #e2e8f0); border-radius: 12px; padding: 11px 12px;
  background: var(--bg-soft, #f8fafc); display: flex; flex-direction: column; gap: 7px;
}
.pf-pmon-top { display: flex; align-items: center; gap: 10px; }
.pf-pmon-spr { width: 56px; height: 56px; image-rendering: pixelated; object-fit: contain; flex-shrink: 0; }
.pf-pmon-hpbar { height: 6px; border-radius: 999px; background: rgba(148,163,184,.25); overflow: hidden; margin-top: 3px; }
.pf-pmon-hpfill { height: 100%; background: #22c55e; border-radius: 999px; }
.pf-pmon-mvs { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 4px; }
.pf-pmon-mv {
  font-size: 11px; font-weight: 700; padding: 4px 6px; border-radius: 6px;
  background: var(--card, #fff); border: 1px solid var(--border, #e2e8f0);
  display: flex; align-items: center; justify-content: space-between; gap: 4px; cursor: pointer;
}
.pf-cov-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 6px; }
.pf-cov-cell {
  border: 1px solid var(--border, #e2e8f0); border-radius: 9px; padding: 7px 8px;
  background: var(--bg-soft, #f8fafc); font-size: 11px;
}
.pf-cov-cell.is-danger { border-color: rgba(239,68,68,.55); background: rgba(239,68,68,.09); }
.pf-cov-cell.is-safe { border-color: rgba(16,185,129,.45); background: rgba(16,185,129,.08); }
.pf-cov-nums { display: flex; justify-content: space-between; margin-top: 4px; font-weight: 800; }

/* 40-Box PC Grid */
.pf-box-bar { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; margin-bottom: 12px; }
.pf-box-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 8px; }
.pf-box-slot {
  border: 1px solid var(--border, #e2e8f0); border-radius: 10px; padding: 7px 6px;
  background: var(--bg-soft, #f8fafc); text-align: center; cursor: pointer;
  transition: transform .12s, border-color .12s;
}
.pf-box-slot:hover { transform: translateY(-1px); border-color: #3b82f6; }
.pf-box-slot.is-empty { opacity: .35; cursor: default; pointer-events: none; min-height: 76px; display: grid; place-items: center; font-size: 11px; }
.pf-box-slot.is-shiny { border-color: rgba(250,204,21,.65); background: rgba(250,204,21,.08); }
.pf-box-slot img { width: 44px; height: 44px; image-rendering: pixelated; object-fit: contain; display: block; margin: 0 auto 2px; }
.pf-box-nm { font-size: 11px; font-weight: 800; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.pf-box-sub { font-size: 10px; color: var(--muted, #64748b); }

/* Gen 5 Damage Calculator */
.calc-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.calc-side { border: 1px solid var(--border, #e2e8f0); border-radius: 12px; padding: 13px; background: var(--bg-soft, #f8fafc); }
.calc-res-banner {
  border-radius: 12px; padding: 14px 16px; margin-bottom: 14px;
  background: linear-gradient(135deg, rgba(37,99,235,.12), rgba(124,58,237,.12));
  border: 1px solid rgba(59,130,246,.35);
}
.calc-res-main { font-size: 17px; font-weight: 900; margin-bottom: 4px; }
.calc-rolls { font-size: 11.5px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; color: var(--muted, #475569); }
.calc-form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; margin-top: 8px; }
.calc-field label { display: block; font-size: 10.5px; font-weight: 800; text-transform: uppercase; color: var(--muted, #64748b); margin-bottom: 3px; }
.calc-field input, .calc-field select { width: 100%; box-sizing: border-box; }
.calc-mv-btns { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; margin-top: 8px; }
.calc-mv-btn {
  text-align: left; padding: 7px 9px; border-radius: 8px; border: 1px solid var(--border, #cbd5e1);
  background: var(--card, #fff); color: var(--ink, #0f172a); font: inherit; font-size: 11.5px; font-weight: 800; cursor: pointer;
}
.calc-mv-btn.active { border-color: #2563eb; background: rgba(37,99,235,.12); }

/* Shiny Hunt Tracker */
.sh-stage {
  display: flex; align-items: center; gap: 18px; flex-wrap: wrap;
  padding: 16px; border-radius: 13px; border: 1px solid rgba(250,204,21,.4);
  background: linear-gradient(135deg, rgba(250,204,21,.08), rgba(245,158,11,.04));
  margin-bottom: 14px;
}
.sh-spr { width: 88px; height: 88px; image-rendering: pixelated; object-fit: contain; }
.sh-counter { font-size: 46px; font-weight: 900; line-height: 1; font-variant-numeric: tabular-nums; }
.sh-big-btn {
  padding: 12px 24px; border-radius: 11px; border: 1px solid #d97706;
  background: linear-gradient(135deg, #f59e0b, #d97706); color: #0f172a;
  font: inherit; font-size: 16px; font-weight: 900; cursor: pointer;
}
.sh-big-btn:hover { filter: brightness(1.06); }

/* Companion Tools & Reference Parity Tables */
.ref-parity-card {
  background: var(--card, #ffffff); border: 1px solid var(--border, #e2e8f0);
  border-radius: 14px; padding: 16px 18px; margin: 18px 0; overflow: clip;
}
.rp-hdr {
  display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  margin: -16px -18px 12px; padding: 13px 18px 10px; background: var(--card, #ffffff);
  border-bottom: 1px solid var(--border, #e2e8f0);
  position: sticky; top: calc(var(--topbar-h, 96px) - 1px); z-index: 18;
  transition: box-shadow .16s ease;
}
.rp-hdr h3 { margin: 0 0 4px; font-size: 17px; font-weight: 900; }
.rp-hdr p { margin: 0; font-size: 12.5px; color: var(--muted, #64748b); }
.rp-search { padding: 7px 11px; border-radius: 8px; border: 1px solid var(--border, #cbd5e1); background: var(--bg-soft, #f8fafc); color: var(--ink, #0f172a); font: inherit; font-size: 12.5px; min-width: 220px; }
.wh-it-cell { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }
.wh-holders { display: flex; flex-wrap: wrap; gap: 5px; }
.wh-mon-chip {
  display: inline-flex; align-items: center; gap: 4px; padding: 3px 7px; border-radius: 6px;
  background: var(--bg-soft, #f8fafc); border: 1px solid var(--border, #e2e8f0);
  font-size: 11.5px; cursor: pointer;
}
.wh-pct { font-weight: 900; color: #059669; }
.wh-zlink { color: #2563eb; text-decoration: none; font-size: 11px; }
.wh-zlink:hover { text-decoration: underline; }
.sr-sub { font-size: 10.5px; color: var(--muted, #64748b); }
.sr-charm { color: #d97706; }
.nat-tbl { table-layout: fixed; min-width: 580px; border-collapse: separate; border-spacing: 0; }
.nat-tbl th.nat-corner { width: 150px; text-align: left; font-size: 10px; letter-spacing: .06em; color: #64748b; }
.nat-tbl th.nat-minus-hdr {
  text-align: center; color: #be123c; font-weight: 900; white-space: nowrap;
  background: rgba(244,63,94,.07); border-top: 2.5px solid #f43f5e; border-left: 1px solid #e2e8f0;
}
.nat-tbl th.nat-plus-hdr {
  text-align: left; color: #047857; font-weight: 900; white-space: nowrap;
  background: rgba(16,185,129,.07); border-left: 3px solid #10b981; border-bottom: 1px solid #e2e8f0;
  padding: 10px 12px;
}
.nat-tbl tbody tr:last-child th.nat-plus-hdr { border-bottom: 0; }
.nat-tbl td.nat-mcell {
  display: table-cell; text-align: center; vertical-align: middle; cursor: pointer;
  padding: 9px 6px; border-left: 1px solid #e2e8f0; border-bottom: 1px solid #e2e8f0;
  background: #ffffff; transition: background .12s, box-shadow .12s;
}
.nat-tbl tbody tr:nth-child(even) td.nat-mcell { background: #fbfcfd; }
.nat-tbl td.nat-mcell.nat-pop { background: rgba(16,185,129,.035); }
.nat-tbl td.nat-mcell:hover { background: rgba(37,99,235,.09); }
.nat-tbl td.nat-mcell.active { background: rgba(37,99,235,.15); box-shadow: inset 0 0 0 2px #2563eb; }
.nat-tbl td.nat-mcell.nat-neutral { background: #f8fafc; }
.nat-tbl td.nat-mcell.nat-neutral .nat-mname { font-style: italic; font-weight: 700; color: #64748b; }
.nat-mname { display: block; font-size: 12.5px; font-weight: 800; color: #0f172a; line-height: 1.25; }
.nat-sub { display: block; margin-top: 2px; font-size: 10px; font-weight: 800; line-height: 1.15; letter-spacing: .01em; }
.nat-up { color: #059669; }
.nat-dn { color: #dc2626; }
.nat-sub-neu { color: #94a3b8; font-weight: 700; }
.nat-readout { padding: 7px 12px; border-radius: 9px; background: var(--bg-soft, #f8fafc); border: 1px solid var(--border, #cbd5e1); font-size: 12px; font-weight: 800; white-space: nowrap; }
.pf-journal-list { max-height: 280px; overflow-y: auto; display: flex; flex-direction: column; gap: 6px; }
.pf-journal-item {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  padding: 7px 11px; border-radius: 9px; background: var(--bg-soft, #f8fafc);
  border: 1px solid var(--border, #e2e8f0); font-size: 12px;
}
.pf-empty {
  padding: 16px 14px; border-radius: 10px; text-align: center;
  border: 1px dashed var(--border, #cbd5e1); background: rgba(148,163,184,.05);
  font-size: 12px; line-height: 1.45; color: var(--muted, #64748b);
}
.pf-cmp-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
.pf-zrec-list { display: flex; flex-direction: column; gap: 7px; }
.pf-zrec-row {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 9px 12px; border-radius: 10px; background: var(--bg-soft, #f8fafc);
  border: 1px solid var(--border, #e2e8f0); cursor: pointer;
  transition: border-color .14s, background .14s, transform .1s;
}
.pf-zrec-row:hover { border-color: #2563eb; background: rgba(37,99,235,.04); }
.pf-zrec-main { display: flex; align-items: center; gap: 9px; min-width: 0; flex: 1; }
.pf-zrec-rank {
  width: 22px; height: 22px; border-radius: 7px; flex-shrink: 0;
  display: inline-flex; align-items: center; justify-content: center;
  font-size: 11px; font-weight: 900; font-variant-numeric: tabular-nums;
  background: rgba(148,163,184,.16); color: var(--muted, #64748b);
}
.pf-zrec-row:nth-child(1) .pf-zrec-rank { background: rgba(245,158,11,.18); color: #b45309; }
.pf-zrec-row:nth-child(2) .pf-zrec-rank { background: rgba(148,163,184,.24); color: #475569; }
.pf-zrec-row:nth-child(3) .pf-zrec-rank { background: rgba(180,83,9,.16); color: #9a3412; }
.pf-zrec-info { min-width: 0; flex: 1; }
.pf-zrec-name { font-size: 13px; font-weight: 800; line-height: 1.25; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.pf-zrec-sub { font-size: 11.5px; color: var(--muted, #64748b); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-top: 2px; }
.pf-zrec-right { display: inline-flex; align-items: center; gap: 6px; flex-shrink: 0; }
.pf-zrec-chev { font-size: 15px; line-height: 1; color: var(--muted, #94a3b8); font-weight: 700; }
.pf-zrec-more {
  width: 100%; margin-top: 2px; padding: 7px 12px; border-radius: 9px;
  border: 1px dashed var(--border, #cbd5e1); background: transparent;
  color: var(--muted, #64748b); font: inherit; font-size: 12px; font-weight: 800;
  cursor: pointer; transition: all .14s;
}
.pf-zrec-more:hover { border-color: #2563eb; color: #2563eb; background: rgba(37,99,235,.06); }
html[data-theme="dark"] .pf-zrec-row:nth-child(1) .pf-zrec-rank { background: rgba(251,191,36,.16); color: #fcd34d; }
html[data-theme="dark"] .pf-zrec-row:nth-child(2) .pf-zrec-rank { background: rgba(148,163,184,.18); color: #cbd5e1; }
html[data-theme="dark"] .pf-zrec-row:nth-child(3) .pf-zrec-rank { background: rgba(251,146,60,.16); color: #fdba74; }
html[data-theme="dark"] .pf-empty { border-color: #2e2e38; background: rgba(255,255,255,.02); color: #94a3b8; }
html[data-theme="dark"] .pf-zrec-more { border-color: #32323e; color: #94a3b8; }
html[data-theme="dark"] .pf-zrec-more:hover { border-color: #60a5fa; color: #93c5fd; background: rgba(59,130,246,.1); }

/* Dark Theme Overrides */
html[data-theme="dark"] .pf-subtabs,
html[data-theme="dark"] .pf-card,
html[data-theme="dark"] .ref-parity-card { background: #141418; border-color: #27272f; color: #f1f5f9; }
html[data-theme="dark"] .pf-card-hdr,
html[data-theme="dark"] .rp-hdr { background: #141418; border-color: #27272f; }
html[data-theme="dark"] .pf-kpi,
html[data-theme="dark"] .pf-badge-tile,
html[data-theme="dark"] .pf-prog-item,
html[data-theme="dark"] .pf-dropzone,
html[data-theme="dark"] .pf-pmon,
html[data-theme="dark"] .pf-cov-cell,
html[data-theme="dark"] .pf-box-slot,
html[data-theme="dark"] .calc-side,
html[data-theme="dark"] .wh-mon-chip,
html[data-theme="dark"] .nat-readout,
html[data-theme="dark"] .pf-journal-item,
html[data-theme="dark"] .pf-zrec-row { background: #1b1b22; border-color: #2c2c36; color: #e2e8f0; }
html[data-theme="dark"] .pf-pmon-mv,
html[data-theme="dark"] .calc-mv-btn,
html[data-theme="dark"] .pf-btn,
html[data-theme="dark"] .pf-input,
html[data-theme="dark"] .pf-select,
html[data-theme="dark"] .rp-search { background: #141418; border-color: #32323e; color: #f1f5f9; }
html[data-theme="dark"] .pf-tab-btn { color: #94a3b8; }
html[data-theme="dark"] .pf-tab-btn:hover { color: #f8fafc; background: rgba(255,255,255,.06); }
html[data-theme="dark"] .pf-tab-btn.active { background: #2563eb; color: #ffffff; }
html[data-theme="dark"] .pf-btn.pf-primary { background: #2563eb; border-color: #3b82f6; color: #ffffff; }
html[data-theme="dark"] .pf-btn.pf-emerald { background: #059669; border-color: #10b981; color: #ffffff; }
html[data-theme="dark"] .wh-zlink { color: #60a5fa; }
html[data-theme="dark"] .pf-pill.is-ok { color: #6ee7b7; }
html[data-theme="dark"] .pf-pill.is-warn { color: #fcd34d; }
html[data-theme="dark"] .pf-pill.is-err { color: #fca5a5; }
html[data-theme="dark"] .nat-tbl th.nat-corner { background: #141418; color: #71717a; border-bottom-color: #27272f; }
html[data-theme="dark"] .nat-tbl th.nat-plus-hdr { background: rgba(16,185,129,.09); color: #6ee7b7; border-left-color: #10b981; border-bottom-color: #23232b; }
html[data-theme="dark"] .nat-tbl th.nat-minus-hdr { background: rgba(244,63,94,.09); color: #fda4af; border-top-color: #f43f5e; border-left-color: #23232b; border-bottom-color: #27272f; }
html[data-theme="dark"] .nat-tbl td.nat-mcell { background: #0f0f13; border-left-color: #22222a; border-bottom-color: #22222a; }
html[data-theme="dark"] .nat-tbl tbody tr:nth-child(even) td.nat-mcell { background: #121217; }
html[data-theme="dark"] .nat-tbl td.nat-mcell.nat-pop { background: rgba(16,185,129,.045); }
html[data-theme="dark"] .nat-tbl td.nat-mcell.nat-neutral { background: #0b0b0e; }
html[data-theme="dark"] .nat-tbl td.nat-mcell.nat-neutral .nat-mname { color: #71717a; }
html[data-theme="dark"] .nat-tbl td.nat-mcell:hover { background: rgba(59,130,246,.14); }
html[data-theme="dark"] .nat-tbl td.nat-mcell.active { background: rgba(251,191,36,.14); box-shadow: inset 0 0 0 2px #fbbf24; }
html[data-theme="dark"] .nat-mname { color: #f4f4f5; }
html[data-theme="dark"] .nat-up { color: #34d399; }
html[data-theme="dark"] .nat-dn { color: #fb7185; }
html[data-theme="dark"] .nat-sub-neu { color: #52525b; }
html[data-theme="dark"] .sr-charm { color: #fbbf24; }

@media (max-width: 900px) {
  .pf-grid-2, .pf-grid-3, .pf-party-grid, .calc-grid, .pf-cmp-grid { grid-template-columns: 1fr; }
  .pf-grid-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .pf-prog-list { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .pf-tc-meta { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .pf-tc-meta .pf-tc-kv:last-child { grid-column: 1 / -1; }
  .pf-badge-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
  .pf-cov-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .pf-box-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
@media (max-width: 720px) {
  .pf-shell { margin: 8px auto 88px; padding: 0 10px; }
  .pf-top-hdr { gap: 8px; margin-bottom: 10px; align-items: center; flex-wrap: nowrap; }
  .pf-top-hdr > div:first-child { flex: 1; min-width: 0; }
  .pf-top-hdr .sec-eyebrow, .pf-top-sub { display: none; }
  .pf-top-hdr h2 { font-size: 18px; line-height: 1.2; margin: 0; white-space: nowrap; }
  .pf-title-long, .pf-tab-long { display: none; }
  .pf-title-short, .pf-tab-short { display: inline; }
  .pf-top-hdr > .pf-row { flex-shrink: 0; }
  .pf-top-hdr .pf-export-btn { padding: 6px 10px; font-size: 11px; min-height: 32px; white-space: nowrap; }

  /* Single-row horizontally scrollable iOS-style tab strip */
  .pf-subtabs {
    flex-wrap: nowrap; overflow-x: auto; -webkit-overflow-scrolling: touch;
    scrollbar-width: none; gap: 4px; padding: 4px; margin-bottom: 11px;
    border-radius: 11px; scroll-snap-type: x proximity;
  }
  .pf-subtabs::-webkit-scrollbar { display: none; }
  .pf-tab-btn {
    flex: 0 0 auto; white-space: nowrap; scroll-snap-align: center;
    padding: 7px 10px; min-height: 34px; font-size: 12px; gap: 4px;
  }

  /* Overview: put LiveSync + Save Import FIRST on mobile so Connect is immediately above the fold */
  .pf-pane[data-pfpane="overview"].active { display: flex; flex-direction: column; gap: 11px; }
  .pf-pane[data-pfpane="overview"] > * { margin-bottom: 0; }
  .pf-sync-grid { order: -1; gap: 10px; }

  /* Cards, inputs & touch targets (16px prevents Safari iOS auto-zoom on focus) */
  .pf-card { padding: 12px; border-radius: 12px; margin-bottom: 11px; }
  .pf-card-hdr { gap: 8px; margin: -12px -12px 10px; padding: 10px 12px 8px; }
  .pf-card-hdr h3 { font-size: 14px; }
  .pf-btn { min-height: 36px; padding: 7px 11px; font-size: 12px; }
  .pf-btn-sm { min-height: 30px; padding: 4px 10px; font-size: 11.5px; }
  .pf-input, .pf-select, .rp-search { font-size: 16px; min-height: 40px; padding: 8px 10px; }
  .pf-select-sm { font-size: 12.5px; min-height: 30px; padding: 4px 8px; max-width: 132px; }
  .rp-search { min-width: 0; width: 100%; }

  /* LiveSync & Save Import mobile refinements */
  .pf-sync-card, .pf-sav-card { padding: 14px; }
  .pf-qr-hero { padding: 12px 13px; }
  .pf-conn-bar { padding: 4px 4px 4px 12px; }
  .pf-conn-bar .pf-btn { padding: 8px 14px; min-height: 36px; }
  .pf-ls-live-tools { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .pf-ls-live-tools .pf-btn { font-size: 11px; padding: 7px 4px; }
  .pf-sav-btns { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .pf-sav-btns .pf-btn { font-size: 12px; padding: 8px 8px; }

  /* Compact Trainer Card Hero */
  .pf-tc { padding: 12px 13px; border-radius: 12px; }
  .pf-tc-top { gap: 8px; margin-bottom: 10px; }
  .pf-tc-id { gap: 10px; width: 100%; align-items: center; }
  .pf-tc-ava { width: 44px; height: 44px; font-size: 20px; border-radius: 10px; }
  .pf-tc-name { font-size: 16.5px; gap: 6px; }
  .pf-tc-meta { gap: 6px; }
  .pf-tc-kv { padding: 6px 8px; }
  .pf-tc-kv span { font-size: 9px; }
  .pf-tc-kv b { font-size: 12.5px; }

  /* KPI & Badge Grids */
  .pf-grid-4 { gap: 8px; }
  .pf-kpi { padding: 9px 10px; }
  .pf-kpi-val { font-size: 17px; }
  .pf-badge-grid { gap: 5px; }
  .pf-badge-tile { padding: 6px 3px; }
  .pf-badge-tile b { font-size: 10px; }
  .pf-badge-tile span { font-size: 9px; }
  .pf-prog-list { gap: 6px; }
  .pf-prog-item { padding: 7px 8px; }

  /* Team, PC Boxes, Damage Calc, Shiny Hunt & Companion Tools */
  .pf-team-tools { width: 100%; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; }
  .pf-team-tools .pf-select { grid-column: 1 / -1; max-width: none !important; width: 100%; }
  .pf-team-tools .pf-btn { width: 100%; font-size: 11.5px; }
  .pf-cov-grid { gap: 5px; }
  .pf-cov-cell { padding: 6px; font-size: 10.5px; }

  .pf-box-bar { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; }
  .pf-box-bar .pf-select, .pf-box-bar .pf-input { grid-column: 1 / -1; width: 100%; min-width: 0 !important; }
  .pf-box-bar .pf-btn { width: 100%; font-size: 11.5px; padding: 7px 6px; }
  .pf-box-grid { gap: 6px; }
  .pf-box-slot { padding: 6px 4px; }
  .pf-box-slot img { width: 40px; height: 40px; }
  .pf-box-slot.is-empty { min-height: 66px; }

  .pf-calc-opts { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; width: 100%; }
  .pf-calc-opts > label.pf-muted { display: flex; flex-direction: column; gap: 3px; font-size: 10.5px; font-weight: 800; }
  .pf-calc-opts > label.pf-muted .pf-select { width: 100%; }
  .pf-calc-opts > label.pf-btn { width: 100%; justify-content: flex-start; font-size: 11.5px; padding: 7px 8px; }
  .calc-side { padding: 10px; }
  .calc-res-banner { padding: 11px 12px; }
  .calc-res-main { font-size: 14.5px; }
  .calc-rolls { font-size: 10.5px; overflow-wrap: anywhere; }
  .calc-mv-btn { font-size: 11.5px; padding: 8px; min-height: 38px; }

  .pf-sh-controls { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; }
  .pf-sh-controls .pf-select { grid-column: 1 / -1; width: 100%; min-width: 0 !important; }
  .pf-sh-controls .pf-btn { width: 100%; font-size: 11.5px; }
  .sh-stage { flex-direction: column; text-align: center; gap: 10px; padding: 12px; }
  .sh-spr { width: 72px; height: 72px; }
  .sh-counter { font-size: 40px; }
  .sh-stage .pf-row { width: 100%; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; }
  .sh-stage .sh-big-btn { grid-column: 1 / -1; width: 100%; min-height: 48px; font-size: 16px; }
  .sh-stage .pf-btn { width: 100%; padding: 8px 6px; font-size: 11.5px; }
  .sh-kbd-hint { display: none; }

  .pf-cmp-sels { display: flex; flex-direction: column; gap: 6px; }
  .pf-cmp-sels .pf-select { width: 100%; }

  /* Floating LiveSync Bar docked cleanly at bottom on mobile */
  .ls-live-bar {
    left: 8px; right: 8px; max-width: none;
    bottom: calc(8px + env(safe-area-inset-bottom, 0px));
    padding: 7px 9px; gap: 5px 6px; border-radius: 12px; font-size: 11px;
  }
  .ls-live-btn { min-height: 30px; padding: 4px 8px; font-size: 11px; }
  body.ls-bar-open .btt-btn { bottom: 72px; }
  body.ls-bar-open .guide-toast { bottom: 78px; }
  .qr-modal-card { border-radius: 14px; padding: 0; }
  .qr-modal-hdr { padding: 12px 14px 9px; }
  .qr-modal-body { padding: 10px 14px 14px; }
  .qr-photo-actions { grid-template-columns: 1fr; }
}

/* Streamlined 3DS LiveSync & Save Import Connect Cards */
.pf-sync-card, .pf-sav-card {
  position: relative; overflow: hidden; display: flex; flex-direction: column; gap: 11px;
  padding: 16px 17px; border-radius: 16px;
}
.pf-sync-card {
  background: linear-gradient(180deg, rgba(16,185,129,.07) 0%, var(--card, #ffffff) 48%);
  border: 1px solid rgba(16,185,129,.26);
}
.pf-sync-card.is-live { border-color: rgba(16,185,129,.65); box-shadow: 0 0 0 1px rgba(16,185,129,.18), 0 8px 24px rgba(16,185,129,.1); }
.pf-sav-card {
  background: linear-gradient(180deg, rgba(59,130,246,.06) 0%, var(--card, #ffffff) 48%);
  border: 1px solid var(--border, #e2e8f0);
}
html[data-theme="dark"] .pf-sync-card {
  background: linear-gradient(180deg, rgba(16,185,129,.13) 0%, #13151d 52%);
  border-color: rgba(52,211,153,.24);
}
html[data-theme="dark"] .pf-sync-card.is-live {
  border-color: rgba(52,211,153,.62);
  box-shadow: 0 0 0 1px rgba(52,211,153,.2), 0 10px 28px rgba(16,185,129,.16);
}
html[data-theme="dark"] .pf-sav-card {
  background: linear-gradient(180deg, rgba(59,130,246,.11) 0%, #13151d 52%);
  border-color: #272936;
}
.pf-sc-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.pf-sc-id { display: flex; align-items: center; gap: 10px; min-width: 0; }
.pf-sc-orb {
  width: 38px; height: 38px; border-radius: 11px; flex-shrink: 0;
  display: inline-flex; align-items: center; justify-content: center;
  background: rgba(16,185,129,.13); color: #059669; border: 1px solid rgba(16,185,129,.26);
}
.pf-sc-orb.is-sav { background: rgba(59,130,246,.12); color: #2563eb; border-color: rgba(59,130,246,.24); }
.pf-sync-card.is-live .pf-sc-orb { background: rgba(16,185,129,.22); color: #10b981; border-color: rgba(16,185,129,.55); box-shadow: 0 0 14px rgba(16,185,129,.35); }
.pf-sync-card.is-connecting .pf-sc-orb { background: rgba(245,158,11,.16); color: #d97706; border-color: rgba(245,158,11,.45); }
html[data-theme="dark"] .pf-sc-orb { background: rgba(16,185,129,.16); color: #34d399; border-color: rgba(52,211,153,.28); }
html[data-theme="dark"] .pf-sc-orb.is-sav { background: rgba(59,130,246,.16); color: #60a5fa; border-color: rgba(96,165,250,.28); }
.pf-sc-titles { min-width: 0; }
.pf-sc-titles h3 { margin: 0; font-size: 15px; font-weight: 900; line-height: 1.2; letter-spacing: -.01em; }
.pf-sc-sub { font-size: 11.5px; color: var(--muted, #64748b); margin-top: 1px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html[data-theme="dark"] .pf-sc-sub { color: #94a3b8; }

/* Primary QR Hero Button */
.pf-qr-hero {
  width: 100%; display: flex; align-items: center; gap: 12px; text-align: left;
  padding: 12px 14px; border-radius: 13px; border: 1px solid rgba(5,150,105,.55);
  background: linear-gradient(135deg, #059669 0%, #0d9488 100%); color: #ffffff;
  cursor: pointer; font: inherit; transition: transform .12s, box-shadow .15s, filter .15s;
  box-shadow: 0 6px 18px rgba(5,150,105,.24);
}
.pf-qr-hero:hover { filter: brightness(1.06); box-shadow: 0 8px 22px rgba(5,150,105,.32); transform: translateY(-1px); }
.pf-qr-hero:active { transform: translateY(0); }
.pf-qr-ico {
  width: 38px; height: 38px; border-radius: 10px; flex-shrink: 0;
  background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.26);
  display: inline-flex; align-items: center; justify-content: center;
}
.pf-qr-copy { flex: 1; min-width: 0; }
.pf-qr-copy b { display: block; font-size: 14px; font-weight: 900; line-height: 1.2; color: #ffffff; }
.pf-qr-copy span { display: block; font-size: 11.5px; font-weight: 600; color: rgba(255,255,255,.86); margin-top: 2px; }
.pf-qr-arr { font-size: 18px; font-weight: 800; opacity: .88; flex-shrink: 0; }

/* Hairline Divider */
.pf-or-div {
  display: flex; align-items: center; gap: 10px;
  font-size: 10.5px; font-weight: 800; text-transform: uppercase; letter-spacing: .06em;
  color: var(--muted, #94a3b8); margin: -2px 0;
}
.pf-or-div::before, .pf-or-div::after { content: ""; flex: 1; height: 1px; background: var(--border, #e2e8f0); }
html[data-theme="dark"] .pf-or-div::before, html[data-theme="dark"] .pf-or-div::after { background: #262936; }

/* Unified Segmented Host + Connect Pill Bar */
.pf-conn-bar {
  display: flex; align-items: center; gap: 6px; padding: 4px 4px 4px 13px;
  border-radius: 12px; border: 1px solid var(--border, #cbd5e1);
  background: var(--bg-soft, #f8fafc); transition: border-color .15s, box-shadow .15s;
}
.pf-conn-bar:focus-within { border-color: #10b981; box-shadow: 0 0 0 3px rgba(16,185,129,.16); }
html[data-theme="dark"] .pf-conn-bar { background: #0c0e14; border-color: #2a2e3d; }
html[data-theme="dark"] .pf-conn-bar:focus-within { border-color: #34d399; box-shadow: 0 0 0 3px rgba(52,211,153,.18); }
.pf-conn-bar .pf-input {
  flex: 1; min-width: 0; border: 0 !important; background: transparent !important;
  box-shadow: none !important; padding: 6px 2px !important; min-height: 34px; outline: none;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-weight: 700;
}
.pf-conn-bar .pf-btn {
  flex-shrink: 0; border-radius: 9px; padding: 8px 15px; min-height: 36px; font-weight: 900;
}
.pf-conn-bar .pf-btn.is-disconnect { background: rgba(239,68,68,.14); border-color: rgba(239,68,68,.42); color: #dc2626; }
html[data-theme="dark"] .pf-conn-bar .pf-btn.is-disconnect { background: rgba(239,68,68,.2); border-color: rgba(248,113,113,.45); color: #fca5a5; }

/* Connected-Only Live Tools Strip */
.pf-ls-live-tools { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; }
.pf-ls-live-tools[hidden] { display: none !important; }
.pf-ls-live-tools .pf-btn { width: 100%; padding: 7px 8px; font-size: 11.5px; border-radius: 9px; }

/* iOS-Style Toggle Switch Row */
.pf-toggle-row {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 8px 11px; border-radius: 10px; cursor: pointer;
  background: var(--bg-soft, #f8fafc); border: 1px solid var(--border, #e2e8f0);
}
html[data-theme="dark"] .pf-toggle-row { background: rgba(255,255,255,.03); border-color: #232633; }
.pf-toggle-lbl { min-width: 0; }
.pf-toggle-lbl b { display: block; font-size: 12px; font-weight: 800; color: var(--ink, #0f172a); line-height: 1.25; }
.pf-toggle-lbl span { display: block; font-size: 10.5px; color: var(--muted, #64748b); }
html[data-theme="dark"] .pf-toggle-lbl b { color: #f1f5f9; }
html[data-theme="dark"] .pf-toggle-lbl span { color: #94a3b8; }
.pf-switch { position: relative; display: inline-block; width: 40px; height: 23px; flex-shrink: 0; }
.pf-switch input { opacity: 0; width: 0; height: 0; position: absolute; }
.pf-switch-track {
  position: absolute; inset: 0; border-radius: 999px;
  background: #cbd5e1; transition: background .18s;
}
html[data-theme="dark"] .pf-switch-track { background: #334155; }
.pf-switch-track::after {
  content: ""; position: absolute; top: 3px; left: 3px; width: 17px; height: 17px;
  border-radius: 999px; background: #ffffff; box-shadow: 0 1px 3px rgba(0,0,0,.28);
  transition: transform .18s;
}
.pf-switch input:checked + .pf-switch-track { background: #10b981; }
.pf-switch input:checked + .pf-switch-track::after { transform: translateX(17px); }

.pf-ls-msg { font-size: 11.5px; font-weight: 700; color: var(--muted, #64748b); line-height: 1.35; }
.pf-ls-msg:empty { display: none; }

/* Streamlined Save File Card */
.pf-sav-drop {
  flex: 1; display: flex; flex-direction: column; justify-content: center; gap: 10px;
  border: 1.5px dashed var(--border, #cbd5e1); border-radius: 12px; padding: 14px;
  background: var(--bg-soft, #f8fafc); transition: border-color .15s, background .15s;
}
html[data-theme="dark"] .pf-sav-drop { background: #0c0e14; border-color: #2c3042; }
.pf-sav-drop.drag { border-color: #3b82f6; background: rgba(59,130,246,.08); }
.pf-sav-btns { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
.pf-sav-btns .pf-btn { width: 100%; min-height: 40px; border-radius: 10px; font-weight: 800; }
.pf-sav-note { font-size: 11px; color: var(--muted, #64748b); text-align: center; line-height: 1.35; }
html[data-theme="dark"] .pf-sav-note { color: #94a3b8; }

/* 3DS LiveSync QR Code Scanner Modal */
.qr-modal-backdrop {
  position: fixed; inset: 0; z-index: 1200;
  background: rgba(2,6,23,.72); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center; padding: 14px;
  overscroll-behavior: contain;
}
.qr-modal-backdrop[hidden] { display: none !important; }
.qr-modal-card {
  width: 100%; max-width: 440px; max-height: calc(100% - 24px);
  display: flex; flex-direction: column; overflow: hidden;
  background: var(--card, #ffffff); color: var(--ink, #0f172a);
  border: 1px solid var(--border, #e2e8f0); border-radius: 16px; padding: 0;
  box-shadow: 0 24px 60px rgba(0,0,0,.38); box-sizing: border-box;
}
html[data-theme="dark"] .qr-modal-card { background: #141418; border-color: #2c2c36; color: #f8fafc; }
.qr-modal-hdr {
  display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-shrink: 0;
  margin-bottom: 0; padding: 14px 16px 10px; border-bottom: 1px solid var(--border, #e2e8f0);
  touch-action: none; overscroll-behavior: none;
}
html[data-theme="dark"] .qr-modal-hdr { border-color: #27272f; }
.qr-modal-body {
  flex: 1 1 auto; min-height: 0; overflow-y: auto; overflow-x: hidden;
  overscroll-behavior: contain; -webkit-overflow-scrolling: touch;
  padding: 12px 16px 16px;
}
.qr-modal-hdr h3 { margin: 0; font-size: 15.5px; font-weight: 900; display: inline-flex; align-items: center; gap: 7px; }
.qr-close-btn {
  width: 32px; height: 32px; border-radius: 8px; border: 1px solid var(--border, #cbd5e1);
  background: var(--bg-soft, #f8fafc); color: var(--ink, #0f172a);
  font-size: 18px; font-weight: 900; line-height: 1; cursor: pointer;
  display: inline-flex; align-items: center; justify-content: center;
}
html[data-theme="dark"] .qr-close-btn { background: #1b1b22; border-color: #32323e; color: #f8fafc; }
.qr-video-wrap {
  position: relative; width: 100%; aspect-ratio: 4 / 3; border-radius: 12px;
  overflow: hidden; background: #020617; margin-bottom: 10px;
  border: 1.5px solid rgba(16,185,129,.45);
}
.qr-video-wrap[hidden] { display: none !important; }
.qr-video-wrap video { width: 100%; height: 100%; object-fit: cover; display: block; }
.qr-reticle {
  position: absolute; inset: 16%; border-radius: 12px; pointer-events: none;
  box-shadow: 0 0 0 9999px rgba(2,6,23,.42);
  border: 2px solid rgba(52,211,153,.9);
}
@keyframes qrBeam { 0%,100% { top: 6%; } 50% { top: 90%; } }
.qr-scanline {
  position: absolute; left: 6%; right: 6%; height: 2px; top: 6%;
  background: linear-gradient(90deg, transparent, #34d399, transparent);
  box-shadow: 0 0 8px #34d399; animation: qrBeam 2.1s ease-in-out infinite;
}
.qr-status {
  font-size: 12px; font-weight: 700; line-height: 1.45;
  padding: 8px 10px; border-radius: 9px; margin-bottom: 10px;
  background: var(--bg-soft, #f8fafc); border: 1px solid var(--border, #e2e8f0); color: var(--ink, #0f172a);
}
.qr-status.is-ok { background: rgba(16,185,129,.14); border-color: rgba(16,185,129,.45); color: #065f46; }
.qr-status.is-err { background: rgba(239,68,68,.12); border-color: rgba(239,68,68,.4); color: #b91c1c; }
html[data-theme="dark"] .qr-status { background: #1b1b22; border-color: #2c2c36; color: #cbd5e1; }
html[data-theme="dark"] .qr-status.is-ok { background: rgba(16,185,129,.18); border-color: rgba(52,211,153,.45); color: #a7f3d0; }
html[data-theme="dark"] .qr-status.is-err { background: rgba(239,68,68,.18); border-color: rgba(248,113,113,.45); color: #fecaca; }
.qr-photo-actions { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
.qr-photo-actions .pf-btn { width: 100%; min-height: 42px; text-align: center; }
.qr-cam-bar { display: flex; gap: 8px; margin-bottom: 10px; }
.qr-cam-bar[hidden] { display: none !important; }
.qr-cam-bar .pf-btn { flex: 1; }

/* =========================================================================
   Unova Connect Cloud Hub (Leaderboards, Cloud Saves, Mystery Gifts, GTS)
   ========================================================================= */
.uc-hero {
  border-radius: 16px; padding: 15px 17px; margin-bottom: 12px;
  background: linear-gradient(135deg, rgba(99,102,241,.08) 0%, rgba(14,165,233,.06) 55%, var(--card, #ffffff) 100%);
  border: 1px solid rgba(99,102,241,.28); display: flex; flex-direction: column; gap: 11px;
}
html[data-theme="dark"] .uc-hero {
  background: linear-gradient(135deg, rgba(99,102,241,.16) 0%, rgba(14,165,233,.1) 55%, #13151d 100%);
  border-color: rgba(129,140,248,.28);
}
.uc-hero-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.uc-orb {
  width: 38px; height: 38px; border-radius: 11px; flex-shrink: 0;
  display: inline-flex; align-items: center; justify-content: center;
  background: rgba(99,102,241,.14); color: #4f46e5; border: 1px solid rgba(99,102,241,.28);
}
html[data-theme="dark"] .uc-orb { background: rgba(129,140,248,.18); color: #a5b4fc; border-color: rgba(129,140,248,.35); }
.uc-hero.is-online .uc-orb { background: rgba(16,185,129,.18); color: #059669; border-color: rgba(16,185,129,.48); }
html[data-theme="dark"] .uc-hero.is-online .uc-orb { color: #34d399; }
.uc-subtabs {
  display: flex; gap: 6px; flex-wrap: wrap; padding: 4px; border-radius: 11px;
  background: rgba(148,163,184,.1); border: 1px solid var(--border, #e2e8f0);
}
html[data-theme="dark"] .uc-subtabs { background: #0c0e14; border-color: #252836; }
.uc-stab {
  flex: 1 1 auto; min-height: 36px; padding: 7px 11px; border-radius: 8px;
  border: 1px solid transparent; background: transparent; color: var(--muted, #475569);
  font: inherit; font-size: 12px; font-weight: 800; cursor: pointer;
  display: inline-flex; align-items: center; justify-content: center; gap: 6px; white-space: nowrap;
  transition: all .14s;
}
.uc-stab:hover { background: rgba(148,163,184,.12); color: var(--ink, #0f172a); }
.uc-stab.active { background: #4f46e5; color: #ffffff; border-color: #4338ca; box-shadow: 0 2px 8px rgba(79,70,229,.28); }
html[data-theme="dark"] .uc-stab { color: #94a3b8; }
html[data-theme="dark"] .uc-stab:hover { color: #f8fafc; background: rgba(255,255,255,.06); }
html[data-theme="dark"] .uc-stab.active { background: #4f46e5; color: #ffffff; }
.uc-cnt {
  padding: 1px 6px; border-radius: 999px; font-size: 10px; font-weight: 900;
  background: rgba(16,185,129,.18); color: #059669;
}
.uc-stab.active .uc-cnt { background: rgba(255,255,255,.22); color: #ffffff; }
html[data-theme="dark"] .uc-cnt { background: rgba(52,211,153,.2); color: #6ee7b7; }
.uc-cfg-box {
  padding: 12px; border-radius: 12px; background: var(--bg-soft, #f8fafc);
  border: 1px solid var(--border, #e2e8f0); display: flex; flex-direction: column; gap: 8px;
}
.uc-cfg-box[hidden] { display: none !important; }
html[data-theme="dark"] .uc-cfg-box { background: #0c0e14; border-color: #252836; }
.uc-pane { display: none; min-width: 0; }
.uc-pane.active { display: block; }
.uc-toolbar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }
.uc-empty {
  padding: 22px 14px; text-align: center; border-radius: 12px;
  background: var(--bg-soft, #f8fafc); border: 1px dashed var(--border, #cbd5e1);
  color: var(--muted, #64748b); font-size: 12.5px; line-height: 1.45;
}
html[data-theme="dark"] .uc-empty { background: #0c0e14; border-color: #2a2e3d; color: #94a3b8; }

/* Leaderboards */
.uc-lb-list { display: flex; flex-direction: column; gap: 8px; }
.uc-lb-row {
  display: flex; align-items: center; gap: 11px; padding: 11px 13px; border-radius: 12px;
  background: var(--bg-soft, #f8fafc); border: 1px solid var(--border, #e2e8f0);
  cursor: pointer; transition: border-color .14s, transform .12s; min-width: 0;
}
.uc-lb-row:hover { border-color: #6366f1; transform: translateY(-1px); }
.uc-lb-row.is-me { border-color: rgba(16,185,129,.55); background: rgba(16,185,129,.06); }
html[data-theme="dark"] .uc-lb-row { background: #181a24; border-color: #282b3a; }
html[data-theme="dark"] .uc-lb-row.is-me { border-color: rgba(52,211,153,.55); background: rgba(16,185,129,.1); }
.uc-rank {
  width: 34px; height: 34px; border-radius: 10px; flex-shrink: 0;
  display: inline-flex; align-items: center; justify-content: center;
  font-size: 13px; font-weight: 900; background: rgba(148,163,184,.16); color: var(--ink, #0f172a);
}
.uc-rank.r1 { background: rgba(250,204,21,.22); color: #b45309; border: 1px solid rgba(250,204,21,.55); }
.uc-rank.r2 { background: rgba(148,163,184,.24); color: #475569; border: 1px solid rgba(148,163,184,.55); }
.uc-rank.r3 { background: rgba(217,119,6,.18); color: #9a3412; border: 1px solid rgba(217,119,6,.45); }
html[data-theme="dark"] .uc-rank { color: #e2e8f0; }
html[data-theme="dark"] .uc-rank.r1 { color: #fde047; }
html[data-theme="dark"] .uc-rank.r2 { color: #e2e8f0; }
html[data-theme="dark"] .uc-rank.r3 { color: #fdba74; }
.uc-lb-main { flex: 1; min-width: 0; }
.uc-lb-nm { font-size: 14px; font-weight: 900; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.uc-lb-meta { font-size: 11.5px; color: var(--muted, #64748b); margin-top: 2px; }
html[data-theme="dark"] .uc-lb-meta { color: #94a3b8; }
.uc-lb-team { display: flex; align-items: center; gap: 2px; flex-shrink: 0; }
.uc-lb-team img { width: 34px; height: 34px; object-fit: contain; image-rendering: pixelated; }
.uc-lb-score { text-align: right; flex-shrink: 0; }
.uc-lb-score b { display: block; font-size: 16px; font-weight: 900; color: #4f46e5; }
.uc-lb-score span { display: block; font-size: 10px; font-weight: 800; text-transform: uppercase; color: var(--muted, #64748b); }
html[data-theme="dark"] .uc-lb-score b { color: #818cf8; }

/* Cloud Saves */
.uc-cs-upload {
  padding: 13px; border-radius: 12px; margin-bottom: 12px;
  background: var(--bg-soft, #f8fafc); border: 1px solid var(--border, #e2e8f0);
  display: flex; flex-direction: column; gap: 9px;
}
html[data-theme="dark"] .uc-cs-upload { background: #181a24; border-color: #282b3a; }
.uc-cs-list { display: flex; flex-direction: column; gap: 8px; }
.uc-cs-card {
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  padding: 12px 13px; border-radius: 12px;
  background: var(--bg-soft, #f8fafc); border: 1px solid var(--border, #e2e8f0);
}
html[data-theme="dark"] .uc-cs-card { background: #181a24; border-color: #282b3a; }

/* Mystery Gift Calendar */
.uc-gift-filters { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; margin-bottom: 12px; }
.uc-gfilt {
  padding: 6px 11px; border-radius: 999px; border: 1px solid var(--border, #cbd5e1);
  background: var(--bg-soft, #f8fafc); color: var(--muted, #475569);
  font: inherit; font-size: 11.5px; font-weight: 800; cursor: pointer;
}
.uc-gfilt.active { background: #059669; border-color: #047857; color: #ffffff; }
html[data-theme="dark"] .uc-gfilt { background: #181a24; border-color: #2c2f3f; color: #94a3b8; }
html[data-theme="dark"] .uc-gfilt.active { background: #059669; border-color: #10b981; color: #ffffff; }
.uc-gift-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 11px; }
.uc-gift-card {
  border-radius: 13px; padding: 12px 13px; display: flex; flex-direction: column; gap: 8px;
  background: var(--bg-soft, #f8fafc); border: 1px solid var(--border, #e2e8f0); min-width: 0;
}
.uc-gift-card.is-live {
  border-color: rgba(16,185,129,.55);
  background: linear-gradient(180deg, rgba(16,185,129,.08) 0%, var(--bg-soft, #f8fafc) 55%);
}
.uc-gift-card.is-ended { opacity: .68; }
html[data-theme="dark"] .uc-gift-card { background: #181a24; border-color: #282b3a; }
html[data-theme="dark"] .uc-gift-card.is-live {
  border-color: rgba(52,211,153,.55);
  background: linear-gradient(180deg, rgba(16,185,129,.15) 0%, #181a24 55%);
}
.uc-gift-top { display: flex; align-items: flex-start; gap: 10px; }
.uc-gift-spr {
  width: 54px; height: 54px; border-radius: 11px; flex-shrink: 0;
  background: var(--card, #ffffff); border: 1px solid var(--border, #e2e8f0);
  display: grid; place-items: center; overflow: hidden;
}
html[data-theme="dark"] .uc-gift-spr { background: #0e1017; border-color: #262938; }
.uc-gift-spr img { width: 48px; height: 48px; object-fit: contain; image-rendering: pixelated; }
.uc-gift-ttl { font-size: 13.5px; font-weight: 900; line-height: 1.25; }
.uc-gift-ev { font-size: 11px; font-weight: 800; color: #4f46e5; margin-top: 2px; }
html[data-theme="dark"] .uc-gift-ev { color: #a5b4fc; }
.uc-gift-txt { font-size: 11.5px; color: var(--muted, #475569); line-height: 1.4; white-space: pre-line; }
html[data-theme="dark"] .uc-gift-txt { color: #cbd5e1; }
.uc-gift-tags { display: flex; flex-wrap: wrap; gap: 5px; }
.uc-gift-mvs { display: flex; flex-wrap: wrap; gap: 4px; }
.uc-mv-chip {
  font-size: 10.5px; font-weight: 800; padding: 2px 7px; border-radius: 6px;
  background: var(--card, #ffffff); border: 1px solid var(--border, #cbd5e1); cursor: pointer;
}
html[data-theme="dark"] .uc-mv-chip { background: #10121a; border-color: #2d3142; color: #e2e8f0; }

/* GTS Browser */
.uc-gts-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 11px; }
.uc-gts-card {
  border-radius: 13px; padding: 12px 13px; display: flex; flex-direction: column; gap: 9px;
  background: var(--bg-soft, #f8fafc); border: 1px solid var(--border, #e2e8f0); min-width: 0;
}
html[data-theme="dark"] .uc-gts-card { background: #181a24; border-color: #282b3a; }
.uc-gts-pair { display: grid; grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr); gap: 8px; align-items: center; }
.uc-gts-side {
  display: flex; align-items: center; gap: 8px; padding: 8px; border-radius: 10px;
  background: var(--card, #ffffff); border: 1px solid var(--border, #e2e8f0); min-width: 0;
}
html[data-theme="dark"] .uc-gts-side { background: #10121a; border-color: #262a38; }
.uc-gts-side img { width: 42px; height: 42px; object-fit: contain; image-rendering: pixelated; flex-shrink: 0; }
.uc-gts-arr { font-size: 14px; font-weight: 900; color: #6366f1; text-align: center; }
html[data-theme="dark"] .uc-gts-arr { color: #818cf8; }

@media (max-width: 900px) {
  .uc-gift-grid, .uc-gts-grid { grid-template-columns: 1fr; }
}
@media (max-width: 720px) {
  .uc-hero { padding: 13px; }
  .uc-subtabs { flex-wrap: nowrap; overflow-x: auto; -webkit-overflow-scrolling: touch; scrollbar-width: none; }
  .uc-subtabs::-webkit-scrollbar { display: none; }
  .uc-stab { flex: 0 0 auto; padding: 7px 10px; font-size: 11.5px; }
  .uc-lb-row { flex-wrap: wrap; gap: 8px; padding: 10px 11px; }
  .uc-lb-team { width: 100%; justify-content: flex-start; border-top: 1px solid var(--border, #e2e8f0); padding-top: 6px; }
  html[data-theme="dark"] .uc-lb-team { border-color: #252836; }
  .uc-gts-pair { grid-template-columns: 1fr; gap: 6px; }
  .uc-gts-arr { font-size: 11px; }
  .uc-toolbar .pf-select, .uc-toolbar .pf-input { width: 100%; flex: 1 1 100%; }
  .uc-toolbar .pf-btn { flex: 1; }
  .uc-cs-card > .pf-row { width: 100%; }
  .uc-cs-card > .pf-row .pf-btn { flex: 1; }
}
"""


def get_profile_view_html() -> str:
    """Return semantic HTML shell for #view-profile and floating #ls-live-bar."""
    return r"""
<div id="ls-live-bar" class="ls-live-bar" hidden>
  <span class="ls-live-tag"><span class="tb-sync-dot is-live"></span> 3DS LiveSync</span>
  <span id="ls-live-loc">Connected</span>
  <span id="ls-season-pill" class="ls-season-pill" hidden></span>
  <span id="ls-synced-pill" class="ls-live-sync-cnt" hidden>✓ 0 synced</span>
  <button type="button" class="ls-live-btn ls-af-on" id="ls-af-btn" onclick="lsToggleAutoFollow()" title="Auto-scroll walkthrough to battles and zones">🧭 Auto-Follow: ON</button>
  <button type="button" class="ls-live-btn" id="ls-jump-loc-btn" onclick="pfJumpLiveZone()">📍 Zone</button>
  <button type="button" class="ls-live-btn ls-live-battle" id="ls-battle-btn" hidden onclick="pfOpenLiveBattleModal()">⚔ Current Battle</button>
  <button type="button" class="ls-live-btn" onclick="setGuideView('profile')">👤 Profile</button>
</div>

<div id="view-profile" hidden>
<section class="pf-shell" id="vol-profile">
  <div class="pf-top-hdr">
    <div>
      <div class="sec-eyebrow">Live 3DS C-Gear Sync · Local Save Import · Companion Suite</div>
      <h2><span class="pf-title-long">Trainer Profile, Team &amp; Companion Hub</span><span class="pf-title-short">Trainer Profile</span></h2>
      <p class="pf-top-sub">Connect wirelessly to your 3DS via C-Gear LiveSync (<code>pokebw.local:8765</code>) or import a local <code>.sav</code> / <code>.dsv</code> / <code>.srm</code> file. Everything stays 100% local in your browser.</p>
    </div>
    <div class="pf-row">
      <button type="button" class="pf-btn pf-export-btn" onclick="pfExportTrainerCardPng()">🖼 Card PNG</button>
    </div>
  </div>

  <div class="pf-subtabs" role="tablist" aria-label="Profile Sections">
    <button type="button" class="pf-tab-btn active" data-pftab="overview" onclick="setProfileTab('overview')">🏆 <span class="pf-tab-long">Overview &amp; Sync</span><span class="pf-tab-short">Sync</span></button>
    <button type="button" class="pf-tab-btn" data-pftab="unova" onclick="setProfileTab('unova')">🌐 <span class="pf-tab-long">Unova Connect</span><span class="pf-tab-short">Unova</span></button>
    <button type="button" class="pf-tab-btn" data-pftab="team" onclick="setProfileTab('team')">⚡ <span class="pf-tab-long">Team &amp; Coverage</span><span class="pf-tab-short">Team</span></button>
    <button type="button" class="pf-tab-btn" data-pftab="boxes" onclick="setProfileTab('boxes')">📦 <span class="pf-tab-long">PC Boxes (40)</span><span class="pf-tab-short">Boxes</span></button>
    <button type="button" class="pf-tab-btn" data-pftab="calc" onclick="setProfileTab('calc')">⚔ <span class="pf-tab-long">Damage Calc</span><span class="pf-tab-short">Calc</span></button>
    <button type="button" class="pf-tab-btn" data-pftab="shiny" onclick="setProfileTab('shiny')">✨ <span class="pf-tab-long">Shiny Hunt</span><span class="pf-tab-short">Shiny</span></button>
    <button type="button" class="pf-tab-btn" data-pftab="tools" onclick="setProfileTab('tools')">🧰 <span class="pf-tab-long">Companion Tools</span><span class="pf-tab-short">Tools</span></button>
  </div>

  <!-- TAB 1: OVERVIEW & SYNC -->
  <div class="pf-pane active" data-pfpane="overview">
    <div class="pf-tc" id="pf-trainer-card">
      <div class="pf-tc-top">
        <div class="pf-tc-id">
          <div class="pf-tc-ava" id="pf-tc-ava">🧢</div>
          <div>
            <div class="pf-tc-name">
              <span id="pf-tc-name">Manual Checklist Profile</span>
              <span class="pf-tc-stars">
                <span class="pf-star" id="pf-star-u" title="Unova Champion Cleared">U★</span>
                <span class="pf-star" id="pf-star-j" title="Johto Champion Cleared">J★</span>
              </span>
            </div>
            <div class="pf-muted" id="pf-tc-sub" style="color:#94a3b8">Connect 3DS LiveSync or import a save file to auto-sync your Trainer Card &amp; progress</div>
          </div>
        </div>
        <div class="pf-row">
          <span class="pf-pill" id="pf-source-pill">Manual Mode</span>
          <button type="button" class="pf-btn pf-danger" id="pf-clear-sync-btn" hidden onclick="pfClearSyncedData()">Clear Imported Save</button>
        </div>
      </div>
      <div class="pf-tc-meta">
        <div class="pf-tc-kv"><span>Trainer ID</span><b id="pf-kv-tid">—</b></div>
        <div class="pf-tc-kv"><span>Play Time</span><b id="pf-kv-time">—</b></div>
        <div class="pf-tc-kv"><span>Money</span><b id="pf-kv-money">—</b></div>
        <div class="pf-tc-kv"><span>Difficulty / Starter</span><b id="pf-kv-mode">Normal</b></div>
        <div class="pf-tc-kv"><span>Current Location</span><b id="pf-kv-loc">—</b></div>
      </div>
    </div>

    <div class="pf-grid-2 pf-sync-grid">
      <!-- 3DS C-Gear LiveSync Card -->
      <div class="pf-card pf-sync-card" id="pf-ls-card">
        <div class="pf-sc-head">
          <div class="pf-sc-id">
            <span class="pf-sc-orb" aria-hidden="true">
              <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.55a11 11 0 0 1 14.08 0"/><path d="M1.42 9a16 16 0 0 1 21.16 0"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><circle cx="12" cy="20" r="1" fill="currentColor"/></svg>
            </span>
            <div class="pf-sc-titles">
              <h3>3DS LiveSync</h3>
              <div class="pf-sc-sub">Tap C-Gear → ONLINE on your 3DS</div>
            </div>
          </div>
          <span class="pf-pill" id="ls-status-pill">Offline</span>
        </div>

        <button type="button" class="pf-qr-hero" id="ls-qr-btn" onclick="lsOpenQrScanner()">
          <span class="pf-qr-ico" aria-hidden="true">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><path d="M14 14h3v3h-3z"/><path d="M20 14v3h-3"/><path d="M14 20h6"/></svg>
          </span>
          <span class="pf-qr-copy">
            <b>Scan 3DS QR Code</b>
            <span>Instant wireless connect via camera</span>
          </span>
          <span class="pf-qr-arr" aria-hidden="true">→</span>
        </button>

        <div class="pf-or-div">or connect by address</div>

        <div class="pf-conn-bar">
          <input type="text" class="pf-input" id="ls-host-input" value="pokebw.local:8765" placeholder="pokebw.local:8765 or 192.168.1.x:8765" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false">
          <button type="button" class="pf-btn pf-emerald" id="ls-connect-btn" onclick="lsToggleConnect()">Connect</button>
        </div>

        <div class="pf-ls-live-tools" id="pf-ls-live-tools" hidden>
          <button type="button" class="pf-btn" id="ls-snap-btn" disabled onclick="lsRequestSnapshot()">↻ Refresh</button>
          <button type="button" class="pf-btn" id="ls-boxes-btn" disabled onclick="lsFetchBoxes()">📦 40 Boxes</button>
          <button type="button" class="pf-btn" id="ls-dl-sav-btn" disabled onclick="lsDownload3dsSave()">💾 Backup .sav</button>
        </div>

        <label class="pf-toggle-row">
          <span class="pf-toggle-lbl">
            <b>Auto-Follow Battles &amp; Zones</b>
            <span>Auto-scrolls guide &amp; checks off progress live</span>
          </span>
          <span class="pf-switch">
            <input type="checkbox" id="ls-autofollow-cb" checked onchange="lsSetAutoFollow(this.checked)">
            <span class="pf-switch-track"></span>
          </span>
        </label>

        <div class="pf-ls-msg" id="ls-msg"></div>
      </div>

      <!-- Local .sav / .dsv / .srm Import & Auto-Sync Card -->
      <div class="pf-card pf-sav-card">
        <div class="pf-sc-head">
          <div class="pf-sc-id">
            <span class="pf-sc-orb is-sav" aria-hidden="true">
              <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><path d="M12 18v-6"/><path d="M9 15l3-3 3 3"/></svg>
            </span>
            <div class="pf-sc-titles">
              <h3>Local Save File</h3>
              <div class="pf-sc-sub">Drop or import .sav · .dsv · .srm</div>
            </div>
          </div>
          <span class="pf-pill" id="sav-status-pill">None</span>
        </div>

        <div class="pf-sav-drop" id="pf-dropzone">
          <div class="pf-sav-btns">
            <label class="pf-btn pf-primary" style="cursor:pointer">
              📂 Choose Save
              <input type="file" id="pf-save-file" accept=".sav,.dsv,.srm" hidden onchange="pfHandleSaveInput(this)">
            </label>
            <button type="button" class="pf-btn" id="pf-autosync-btn" onclick="pfToggleFileAutoSync()">🔄 File Auto-Sync</button>
          </div>
          <div class="pf-sav-note" id="sav-msg">100% local in your browser · Never uploaded · 40 boxes &amp; full Dex</div>
        </div>
      </div>
    </div>
  </div>

  <!-- TAB 1B: UNOVA CONNECT (LEADERBOARDS, CLOUD SAVES, MYSTERY GIFTS, GTS) -->
  <div class="pf-pane" data-pfpane="unova">
    <div class="uc-hero" id="uc-hero">
      <div class="uc-hero-top">
        <div class="pf-sc-id">
          <span class="uc-orb" aria-hidden="true">
            <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>
          </span>
          <div class="pf-sc-titles">
            <h3>Unova Connect</h3>
            <div class="pf-sc-sub" id="uc-relay-lbl">unova-link.arcanus-studio.workers.dev</div>
          </div>
        </div>
        <div class="pf-row">
          <span class="pf-pill" id="uc-health-pill">Checking…</span>
          <button type="button" class="pf-btn" onclick="ucToggleSettings()" title="Configure Sync Key or custom Unova Link server">⚙ Sync Key</button>
          <button type="button" class="pf-btn" onclick="ucRefreshActive()" title="Refresh Unova Connect">↻</button>
        </div>
      </div>

      <div class="uc-cfg-box" id="uc-cfg-box" hidden>
        <div class="pf-row">
          <input type="text" class="pf-input" id="uc-url-input" placeholder="https://unova-link.arcanus-studio.workers.dev" style="flex:1">
          <button type="button" class="pf-btn pf-primary" onclick="ucSaveUrl()">Save Server</button>
        </div>
        <div class="pf-row">
          <input type="text" class="pf-input" id="uc-synckey-input" placeholder="Paste UC1:… Sync Key from another device" style="flex:1">
          <button type="button" class="pf-btn pf-emerald" onclick="ucApplySyncKey()">Link Key</button>
          <button type="button" class="pf-btn" onclick="ucCopySyncKey()">📋 Copy My Key</button>
        </div>
        <div class="pf-muted" style="font-size:11px">Your Sync Key links your private Cloud Saves &amp; Profile token across phone and desktop — zero account or password needed.</div>
      </div>

      <div class="uc-subtabs" role="tablist" aria-label="Unova Connect Sections">
        <button type="button" class="uc-stab active" data-uctab="lb" onclick="ucSetSubTab('lb')">🏆 Leaderboards</button>
        <button type="button" class="uc-stab" data-uctab="saves" onclick="ucSetSubTab('saves')">☁ Cloud Saves</button>
        <button type="button" class="uc-stab" data-uctab="gifts" onclick="ucSetSubTab('gifts')">🎁 Mystery Gifts <span class="uc-cnt" id="uc-gifts-cnt" hidden>0</span></button>
        <button type="button" class="uc-stab" data-uctab="gts" onclick="ucSetSubTab('gts')">🌐 GTS <span class="uc-cnt" id="uc-gts-cnt" hidden>0</span></button>
      </div>
    </div>

    <!-- SUB-PANE 1: LEADERBOARDS -->
    <div class="uc-pane active" data-ucpane="lb">
      <div class="pf-card">
        <div class="uc-toolbar">
          <select class="pf-select" id="uc-lb-sort" onchange="ucLoadLeaderboard()">
            <option value="dexCaught">Sort: Pokédex Caught</option>
            <option value="shinies">Sort: Shinies</option>
            <option value="badges">Sort: Gym Badges</option>
            <option value="altForms">Sort: Alt Forms</option>
            <option value="legendaries">Sort: Legendaries</option>
            <option value="trainers">Sort: Trainers Defeated</option>
            <option value="items">Sort: Items Collected</option>
            <option value="zones">Sort: Zones Completed</option>
            <option value="playTime">Sort: Play Time</option>
            <option value="recent">Sort: Recently Updated</option>
          </select>
          <select class="pf-select" id="uc-lb-game" onchange="ucLoadLeaderboard()">
            <option value="boundless-b2">Boundless Black 2</option>
            <option value="bw2">Black 2 / White 2</option>
            <option value="all">All Games</option>
          </select>
          <button type="button" class="pf-btn pf-emerald" id="uc-pub-btn" onclick="ucPublishProfile()" style="margin-left:auto">☁ Publish My Profile</button>
        </div>
        <div id="uc-lb-list" class="uc-lb-list"><div class="uc-empty">Loading Unova Connect leaderboards…</div></div>
      </div>
    </div>

    <!-- SUB-PANE 2: CLOUD SAVES -->
    <div class="uc-pane" data-ucpane="saves">
      <div class="pf-card">
        <div class="uc-cs-upload">
          <div class="pf-row" style="justify-content:space-between">
            <b style="font-size:13.5px">☁ Upload 1 MiB Cloud Save</b>
            <span class="pf-pill" id="uc-cs-tok-pill">No Sync Key Yet</span>
          </div>
          <div class="pf-row">
            <input type="text" class="pf-input" id="uc-cs-label" placeholder="Backup label (e.g. Pre-Elite Four)" style="flex:1">
            <button type="button" class="pf-btn pf-emerald" id="uc-cs-up-cur-btn" onclick="ucUploadCurrentSave()">⬆ Upload Active Save</button>
            <label class="pf-btn pf-primary" style="cursor:pointer">
              📂 Upload .sav File
              <input type="file" id="uc-cs-file-in" accept=".sav,.dsv,.srm" hidden onchange="ucUploadSaveFile(this)">
            </label>
          </div>
          <div class="pf-muted" id="uc-cs-msg" style="font-size:11.5px">Supports full 1 MiB Boundless Black 2 saves. First upload automatically creates your Sync Key.</div>
        </div>
        <div id="uc-cs-list" class="uc-cs-list"><div class="uc-empty">Upload a save or paste a Sync Key in <b>⚙ Sync Key</b> to view your Cloud Saves.</div></div>
      </div>
    </div>

    <!-- SUB-PANE 3: MYSTERY GIFTS -->
    <div class="uc-pane" data-ucpane="gifts">
      <div class="pf-card">
        <div class="uc-gift-filters">
          <button type="button" class="uc-gfilt active" data-gfilt="all" onclick="ucSetGiftFilter('all')">All</button>
          <button type="button" class="uc-gfilt" data-gfilt="active" onclick="ucSetGiftFilter('active')">🟢 Active Now</button>
          <button type="button" class="uc-gfilt" data-gfilt="upcoming" onclick="ucSetGiftFilter('upcoming')">📅 Upcoming</button>
          <button type="button" class="uc-gfilt" data-gfilt="ended" onclick="ucSetGiftFilter('ended')">Ended</button>
          <input type="search" class="pf-input" id="uc-gift-q" placeholder="Search gifts, Pokémon, events…" style="flex:1;min-width:160px" oninput="ucRenderGifts()">
        </div>
        <div class="pf-muted" style="font-size:11.5px;margin-bottom:10px">Claim active gifts on 3DS via <b>Main Menu → Mystery Gift → Receive Gift → Get via Nintendo WFC</b>.</div>
        <div id="uc-gift-grid" class="uc-gift-grid"><div class="uc-empty">Loading Mystery Gift calendar…</div></div>
      </div>
    </div>

    <!-- SUB-PANE 4: GTS BROWSER -->
    <div class="uc-pane" data-ucpane="gts">
      <div class="pf-card">
        <div class="uc-toolbar">
          <input type="search" class="pf-input" id="uc-gts-offer-q" placeholder="Filter offered Pokémon or trainer…" style="flex:1;min-width:150px" oninput="ucRenderGts()">
          <input type="search" class="pf-input" id="uc-gts-want-q" placeholder="Filter wanted Pokémon…" style="flex:1;min-width:140px" oninput="ucRenderGts()">
          <label class="pf-btn" style="cursor:pointer"><input type="checkbox" id="uc-gts-open" checked onchange="ucLoadGts()"> Open Only</label>
          <button type="button" class="pf-btn" onclick="ucLoadGts()">↻ Refresh GTS</button>
        </div>
        <div id="uc-gts-grid" class="uc-gts-grid"><div class="uc-empty">Loading live GTS listings…</div></div>
      </div>
    </div>
  </div>

  <!-- TAB 2: TEAM & TYPE COVERAGE -->
  <div class="pf-pane" data-pfpane="team">
    <div class="pf-card">
      <div class="pf-card-hdr">
        <h3>⚡ Active Party (6 Slots)</h3>
        <div class="pf-row pf-team-tools">
          <select class="pf-select" id="pf-manual-add-sel" style="max-width:220px"></select>
          <button type="button" class="pf-btn" onclick="pfAddManualPartyMon()">+ Add to Planner</button>
          <button type="button" class="pf-btn" onclick="pfOpenObsOverlay()">📺 OBS Stream Overlay</button>
        </div>
      </div>
      <div class="pf-party-grid" id="pf-party-grid"></div>
    </div>
    <div class="pf-card">
      <div class="pf-card-hdr">
        <h3>🛡 18-Type Team Defensive Weakness &amp; Offensive Coverage Matrix</h3>
        <span class="pf-pill" id="pf-cov-summary">Add or sync Pokémon to analyze</span>
      </div>
      <div class="pf-cov-grid" id="pf-cov-grid"></div>
    </div>
  </div>

  <!-- TAB 3: PC BOXES (40 BOXES) -->
  <div class="pf-pane" data-pfpane="boxes">
    <div class="pf-card">
      <div class="pf-card-hdr">
        <h3>📦 PC Storage Inspector (Up to 40 Boxes)</h3>
        <span class="pf-pill" id="pf-box-summary">0 Stored Pokémon</span>
      </div>
      <div class="pf-box-bar">
        <select class="pf-select" id="pf-box-sel" onchange="pfRenderBoxes()"></select>
        <input type="search" class="pf-input" id="pf-box-q" placeholder="Search species, Dex #, move, ability, or item..." style="flex:1;min-width:190px" oninput="pfRenderBoxes()">
        <label class="pf-btn" style="cursor:pointer"><input type="checkbox" id="pf-box-shiny" onchange="pfRenderBoxes()"> ✨ Shiny Only</label>
        <label class="pf-btn" style="cursor:pointer"><input type="checkbox" id="pf-box-dexsort" onchange="pfRenderBoxes()"> 🔢 Preview Pokédex Sort</label>
      </div>
      <div class="pf-box-grid" id="pf-box-grid"></div>
    </div>
  </div>

  <!-- TAB 4: GEN 5 DAMAGE CALCULATOR -->
  <div class="pf-pane" data-pfpane="calc">
    <div class="pf-card">
      <div class="pf-card-hdr">
        <h3>⚔ Boundless Black 2 Redux — Gen 5 Battle Damage Calculator</h3>
        <div class="pf-row">
          <button type="button" class="pf-btn" onclick="calcSwapSides()">⇄ Swap Attacker / Defender</button>
        </div>
      </div>
      <div class="calc-res-banner" id="calc-res-banner">
        <div class="calc-res-main" id="calc-res-main">Select an Attacker, Move, and Defender below</div>
        <div class="calc-rolls" id="calc-res-rolls"></div>
      </div>
      <div class="pf-row pf-calc-opts" style="margin-bottom:12px">
        <label class="pf-muted">Weather:
          <select class="pf-select" id="calc-weather" onchange="calcRun()">
            <option value="">None</option><option value="sun">Sun</option><option value="rain">Rain</option>
            <option value="sand">Sandstorm</option><option value="hail">Hail / Snow</option>
          </select>
        </label>
        <label class="pf-muted">Terrain:
          <select class="pf-select" id="calc-terrain" onchange="calcRun()">
            <option value="">None</option><option value="electric">Electric Terrain</option>
            <option value="grassy">Grassy Terrain</option><option value="psychic">Psychic Terrain</option><option value="misty">Misty Terrain</option>
          </select>
        </label>
        <label class="pf-btn"><input type="checkbox" id="calc-crit" onchange="calcRun()"> Critical Hit (1.5×)</label>
        <label class="pf-btn"><input type="checkbox" id="calc-burn" onchange="calcRun()"> Attacker Burned</label>
        <label class="pf-btn"><input type="checkbox" id="calc-reflect" onchange="calcRun()"> Reflect / Light Screen</label>
        <label class="pf-btn"><input type="checkbox" id="calc-doubles" onchange="calcRun()"> Spread (0.75×)</label>
      </div>
      <div class="calc-grid">
        <div class="calc-side" id="calc-side-a"></div>
        <div class="calc-side" id="calc-side-b"></div>
      </div>
    </div>
  </div>

  <!-- TAB 5: SHINY HUNT TRACKER -->
  <div class="pf-pane" data-pfpane="shiny">
    <div class="pf-card">
      <div class="pf-card-hdr">
        <h3>✨ Shiny Hunt Counter &amp; Live Auto-Tracker</h3>
        <div class="pf-row">
          <button type="button" class="pf-btn" onclick="shOpenFloating()">🪟 Pop-Out Floating Counter</button>
          <a class="pf-btn" href="#app-shiny-rates">📊 Odds Table</a>
        </div>
      </div>
      <div class="pf-row pf-sh-controls" style="margin-bottom:12px">
        <select class="pf-select" id="sh-target-sel" style="flex:1;min-width:190px" onchange="shSelectTarget(this.value)"></select>
        <select class="pf-select" id="sh-method-sel" onchange="shUpdateOdds()">
          <option value="0">Wild / Grass (Base 1/512)</option>
          <option value="1">DexNav Search 0–4 (1/512)</option>
          <option value="2">DexNav Search 5–9 (1/455)</option>
          <option value="3">DexNav Search 10–24 (1/410)</option>
          <option value="4">DexNav Search 25–49 (1/373)</option>
          <option value="5">DexNav Search 50–99 (1/342)</option>
          <option value="6">DexNav 50–99 + Chain 50+ (1/256)</option>
          <option value="7">DexNav Search 100+ (1/293)</option>
          <option value="8">DexNav 100+ + Chain 50+ (1/228)</option>
          <option value="9">DexNav 100+ + Chain 100+ (1/158)</option>
        </select>
        <label class="pf-btn"><input type="checkbox" id="sh-charm-cb" onchange="shUpdateOdds()"> 🔮 Shiny Charm</label>
        <label class="pf-btn" title="Auto-increment when 3DS LiveSync detects a wild encounter with your target"><input type="checkbox" id="sh-autols-cb" checked> 📡 LiveSync Auto +1</label>
      </div>
      <div class="sh-stage">
        <img id="sh-spr" class="sh-spr" alt="Shiny target">
        <div style="flex:1;min-width:180px">
          <div style="font-size:17px;font-weight:900" id="sh-name">Select a target Pokémon</div>
          <div class="sh-counter" id="sh-count">0</div>
          <div class="pf-muted" id="sh-odds-line" style="margin-top:4px"></div>
        </div>
        <div class="pf-row">
          <button type="button" class="sh-big-btn" onclick="shStep(1)">+1 Encounter</button>
          <button type="button" class="pf-btn" onclick="shStep(-1)">−1 Undo</button>
          <button type="button" class="pf-btn pf-emerald" onclick="shMarkCaught()">✨ Caught!</button>
          <button type="button" class="pf-btn pf-danger" onclick="shReset()">Reset</button>
        </div>
      </div>
      <div class="pf-muted sh-kbd-hint" style="margin-bottom:10px">Keyboard shortcuts (while on Shiny Hunt tab): <code>Space</code> or <code>+</code> = +1 Encounter · <code>Backspace</code> or <code>-</code> = Undo.</div>
      <h4 style="margin:12px 0 6px;font-size:13px">Completed Hunts Log</h4>
      <div class="pf-journal-list" id="sh-history"></div>
    </div>
  </div>

  <!-- TAB 6: COMPANION TOOLS -->
  <div class="pf-pane" data-pfpane="tools">
    <div class="pf-grid-2">
      <!-- Zone Recommender -->
      <div class="pf-card">
        <div class="pf-card-hdr pf-hdr-inline">
          <h3>🗺 Missing Dex Zones</h3>
          <select class="pf-select pf-select-sm" id="zrec-season" onchange="pfRenderZoneRecs()">
            <option value="-1">All Seasons</option>
            <option value="0">Spring</option><option value="1">Summer</option>
            <option value="2">Autumn</option><option value="3">Winter</option>
          </select>
        </div>
        <div class="pf-zrec-list" id="pf-zrec-list"></div>
      </div>

      <!-- Session Journal & Save Diff -->
      <div class="pf-card">
        <div class="pf-card-hdr pf-hdr-inline">
          <h3>📜 Session Journal</h3>
          <button type="button" class="pf-btn pf-btn-sm" onclick="pfClearJournal()">Clear</button>
        </div>
        <div class="pf-journal-list" id="pf-journal-list"></div>
      </div>
    </div>

    <!-- Side-by-Side Pokémon Comparator -->
    <div class="pf-card">
      <div class="pf-card-hdr pf-hdr-inline">
        <h3>⚖ Pokémon Comparator</h3>
        <span class="pf-pill">Up to 3 Forms</span>
      </div>
      <div class="pf-row pf-cmp-sels" style="margin-bottom:10px">
        <select class="pf-select" id="cmp-sel-0" style="flex:1" onchange="pfRenderCompare()"></select>
        <select class="pf-select" id="cmp-sel-1" style="flex:1" onchange="pfRenderCompare()"></select>
        <select class="pf-select" id="cmp-sel-2" style="flex:1" onchange="pfRenderCompare()"></select>
      </div>
      <div class="pf-cmp-grid" id="pf-cmp-grid"></div>
    </div>

    <!-- Local Save Backup Vault + Memory Link Activator -->
    <div class="pf-grid-2">
      <div class="pf-card">
        <div class="pf-card-hdr pf-hdr-inline">
          <h3>🗄 Save Backup Vault</h3>
          <button type="button" class="pf-btn pf-btn-sm" onclick="pfBackupCurrentSave()">+ Backup</button>
        </div>
        <p class="pf-muted" style="margin:0 0 8px">Validated <code>.sav</code> snapshots stored privately in your browser’s IndexedDB (up to 20). Download anytime to restore.</p>
        <div class="pf-journal-list" id="pf-backups-list"></div>
      </div>
      <div class="pf-card">
        <div class="pf-card-hdr pf-hdr-inline">
          <h3>🔗 Memory Link</h3>
          <span class="pf-pill" id="ml-status-pill">Ready</span>
        </div>
        <p class="pf-muted" style="margin:0 0 10px">Activates Unova Memory Link (unlocking N’s Pokémon, flashback scenes &amp; Cheren/Bianca extras) on a <b>new copy</b> of your 1 MiB <code>.sav</code> / <code>.dsv</code> file locally in your browser without modifying the original.</p>
        <div class="pf-row">
          <label class="pf-btn pf-primary" style="cursor:pointer">
            📂 Select .sav / .dsv
            <input type="file" id="ml-file-in" accept=".sav,.dsv" hidden onchange="pfInspectMemoryLink(this)">
          </label>
          <button type="button" class="pf-btn pf-emerald" id="ml-apply-btn" disabled onclick="pfDownloadMemoryLinkCopy()">⬇ Activate &amp; Download Copy</button>
        </div>
        <div class="pf-muted" id="ml-msg" style="margin-top:8px"></div>
      </div>
    </div>
  </div>
</section>
</div>

<div id="uc-profile-modal" class="qr-modal-backdrop" hidden onclick="if(event.target===this)ucCloseProfileModal()">
  <div class="qr-modal-card" role="dialog" aria-modal="true" aria-labelledby="uc-pm-title" style="max-width:520px">
    <div class="qr-modal-hdr">
      <h3 id="uc-pm-title">👤 Unova Connect Profile</h3>
      <button type="button" class="qr-close-btn" onclick="ucCloseProfileModal()" aria-label="Close profile">×</button>
    </div>
    <div class="qr-modal-body">
      <div id="uc-pm-body"></div>
    </div>
  </div>
</div>

<div id="ls-qr-modal" class="qr-modal-backdrop" hidden onclick="if(event.target===this)lsCloseQrScanner()">
  <div class="qr-modal-card" role="dialog" aria-modal="true" aria-labelledby="ls-qr-title">
    <div class="qr-modal-hdr">
      <h3 id="ls-qr-title">📷 Scan 3DS LiveSync QR</h3>
      <button type="button" class="qr-close-btn" onclick="lsCloseQrScanner()" aria-label="Close QR scanner">×</button>
    </div>
    <div class="qr-modal-body">
      <div id="ls-qr-video-wrap" class="qr-video-wrap" hidden>
        <video id="ls-qr-video" playsinline muted autoplay></video>
        <div class="qr-reticle"><div class="qr-scanline"></div></div>
      </div>
      <div id="ls-qr-cam-bar" class="qr-cam-bar" hidden>
        <button type="button" class="pf-btn" id="ls-qr-flip-btn" onclick="lsQrSwitchCamera()">🔄 Switch Camera</button>
        <button type="button" class="pf-btn pf-danger" onclick="lsCloseQrScanner()">Stop Camera</button>
      </div>
      <div id="ls-qr-status" class="qr-status">Point your camera at the C-Gear ONLINE QR code on your 3DS.</div>
      <div class="qr-photo-actions">
        <label class="pf-btn pf-primary" style="cursor:pointer">
          📸 Snap QR Photo
          <input type="file" id="ls-qr-cam-input" accept="image/*" capture="environment" hidden onchange="lsHandleQrFile(this)">
        </label>
        <label class="pf-btn" style="cursor:pointer">
          🖼 Pick QR Image
          <input type="file" id="ls-qr-file-input" accept="image/*" hidden onchange="lsHandleQrFile(this)">
        </label>
      </div>
      <div class="pf-muted" style="margin-top:8px;font-size:11px;line-height:1.4">
        100% local in your browser. Works with live camera (HTTPS/localhost) and native phone camera photo capture on local Wi-Fi (<code>http://</code>).
      </div>
    </div>
  </div>
</div>
"""


def get_profile_js() -> str:
    """Return complete client-side JS for Save Reader, 3DS LiveSync (incl. offline QR scanner),
    Profile Dashboard, Team Coverage, OBS Overlay, 40-Box PC Inspector, Gen 5 Damage Calc, Shiny Hunt & Companion Tools.
    Plain string (not f-string), so standard single braces are used.
    """
    jsqr_path = Path(__file__).with_name('jsqr.min.js')
    jsqr_src = jsqr_path.read_text(encoding='utf-8').replace('</script', '<\\/script') if jsqr_path.exists() else ''
    return jsqr_src + "\n" + r"""
// =========================================================================
// Boundless Black 2 Redux — Profile, 3DS C-Gear LiveSync, Save Reader,
// Team Coverage, 40-Box PC Inspector, Gen 5 Damage Calc & Companion Suite
// =========================================================================
(function() {
  'use strict';

  const PF_STORE_KEY = 'bb2_redux_profile_v1';
  const SH_STORE_KEY = 'bb2_redux_shinyhunt_v1';
  const LS_HOST_KEY  = 'bb2_redux_livesync_host';
  const BKP_DB_NAME  = 'bb2_redux_save_backups_v1';
  const BKP_STORE    = 'saves';
  const NATURE_LIST  = [
    'Hardy','Lonely','Brave','Adamant','Naughty',
    'Bold','Docile','Relaxed','Impish','Lax',
    'Timid','Hasty','Serious','Jolly','Naive',
    'Modest','Mild','Quiet','Bashful','Rash',
    'Calm','Gentle','Sassy','Careful','Quirky'
  ];
  // Gen 5 nature_id -> [plusDispIdx, minusDispIdx] in [HP, Atk, Def, SpA, SpD, Spe]
  const G5_NAT_DISP = [1, 2, 5, 3, 4];
  const TYPE_CHART = [
    // Nor,Fir,Wat,Ele,Gra,Ice,Fig,Poi,Gro,Fly,Psy,Bug,Roc,Gho,Dra,Dar,Ste,Fai
    [1,1,1,1,1,1,1,1,1,1,1,1,.5,0,1,1,.5,1],
    [1,.5,.5,1,2,2,1,1,1,1,1,2,.5,1,.5,1,2,1],
    [1,2,.5,1,.5,1,1,1,2,1,1,1,2,1,.5,1,1,1],
    [1,1,2,.5,.5,1,1,1,0,2,1,1,1,1,.5,1,1,1],
    [1,.5,2,1,.5,1,1,.5,2,.5,1,.5,2,1,.5,1,.5,1],
    [1,.5,.5,1,2,.5,1,1,2,2,1,1,1,1,2,1,.5,1],
    [2,1,1,1,1,2,1,.5,1,.5,.5,.5,2,0,1,2,2,.5],
    [1,1,1,1,2,1,1,.5,.5,1,1,1,.5,.5,1,1,0,2],
    [1,2,1,2,.5,1,1,2,1,0,1,.5,2,1,1,1,2,1],
    [1,1,1,.5,2,1,2,1,1,1,1,2,.5,1,1,1,.5,1],
    [1,1,1,1,1,1,2,2,1,1,.5,1,1,1,1,0,.5,1],
    [1,.5,1,1,2,1,.5,.5,1,.5,2,1,1,.5,1,2,.5,.5],
    [1,2,1,1,1,2,.5,1,.5,2,1,2,1,1,1,1,.5,1],
    [0,1,1,1,1,1,1,1,1,1,2,1,1,2,1,.5,1,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,2,1,.5,0],
    [1,1,1,1,1,1,.5,1,1,1,2,1,1,2,1,.5,1,.5],
    [1,.5,.5,.5,1,2,1,1,1,1,1,1,2,1,1,1,.5,2],
    [1,.5,1,1,1,1,2,.5,1,1,1,1,1,1,2,2,.5,1]
  ];
  const UNOVA_BADGES = [
    ['Basic', 'Cheren', 'boss-cheren'], ['Toxic', 'Roxie', 'boss-roxie'],
    ['Insect', 'Burgh', 'boss-burgh'], ['Bolt', 'Elesa', 'boss-elesa'],
    ['Quake', 'Clay', 'boss-clay'], ['Jet', 'Skyla', 'boss-skyla'],
    ['Legend', 'Drayden', 'boss-drayden'], ['Wave', 'Marlon', 'boss-marlon']
  ];
  const JOHTO_BADGES = [
    ['Zephyr', 'Falkner', 'boss-falkner'], ['Hive', 'Bugsy', 'boss-bugsy'],
    ['Plain', 'Whitney', 'boss-whitney'], ['Fog', 'Morty', 'boss-morty'],
    ['Storm', 'Chuck', 'boss-chuck'], ['Mineral', 'Jasmine', 'boss-jasmine'],
    ['Glacier', 'Pryce', 'boss-pryce'], ['Rising', 'Clair', 'boss-clair']
  ];
  const GEN_RANGES = [
    ['Gen 1 · Kanto', 1, 151], ['Gen 2 · Johto', 152, 251], ['Gen 3 · Hoenn', 252, 386],
    ['Gen 4 · Sinnoh', 387, 493], ['Gen 5 · Unova', 494, 649], ['Gen 6 · Kalos', 650, 721],
    ['Gen 7 · Alola', 722, 809], ['Gen 8 · Galar/Hisui', 810, 905], ['Gen 9 · Paldea', 906, 1025]
  ];

  // Fast Dex lookup indexes
  const DEX_BY_SF = new Map();
  const DEX_BASE_BY_ID = new Map();
  const ALT_FORM_CATS = { alolan: [], galarian: [], hisuian: [], paldean: [], mega: [], gmax: [], other: [] };
  for (const p of DEX) {
    DEX_BY_SF.set(p.d + '-' + p.f, p);
    if (p.f === 0 && !DEX_BASE_BY_ID.has(p.d)) DEX_BASE_BY_ID.set(p.d, p);
    if (p.f > 0) {
      const nm = p.n || '';
      if (p.m) {
        if (/Mega G|G-Max|Gigantamax/i.test(nm)) ALT_FORM_CATS.gmax.push(p);
        else ALT_FORM_CATS.mega.push(p);
      } else if (/Alolan/i.test(nm)) ALT_FORM_CATS.alolan.push(p);
      else if (/Galarian/i.test(nm)) ALT_FORM_CATS.galarian.push(p);
      else if (/Hisuian/i.test(nm)) ALT_FORM_CATS.hisuian.push(p);
      else if (/Paldean/i.test(nm)) ALT_FORM_CATS.paldean.push(p);
      else ALT_FORM_CATS.other.push(p);
    }
  }
  const KNOWN_SPECIES = new Set(DEX_BASE_BY_ID.keys());

  function dexLookup(speciesId, formIdx) {
    return DEX_BY_SF.get(speciesId + '-' + (formIdx || 0)) || DEX_BASE_BY_ID.get(speciesId) || null;
  }

  // Persistent Profile State
  let PF = {
    source: 'manual', // 'manual' | 'save' | 'livesync'
    trainer: null,
    tid: null,
    sid: null,
    gender: 0,
    playSeconds: 0,
    money: null,
    difficulty: null,
    starter: null,
    zoneId: null,
    season: null,
    unovaBadgeMask: 0,
    johtoBadgeMask: 0,
    firstLeague: false,
    johtoLeague: false,
    caughtIds: [],
    seenIds: [],
    shinySpeciesIds: [],
    ownedForms: [], // ['species-form', ...]
    ownedItemIds: [], // bag + party held + pc held
    trainerWins: [],
    activeFlags: [], // ROM event flags (std + ext + regional + regionalExtra)
    workVars: {}, // ROM EventWork vars { varId: val } across all 4 banks
    grottoVisitedMask: 0, // 20-bit bitmask of visited/examined Hidden Grottos (0..19)
    completedTradeIds: [], // completed trade IDs (0..11 Yancy, 12..23 Curtis, 24..34 overworld)
    visitedZones: [], // visited ROM zone IDs
    party: [],
    boxes: {}, // {boxIdx: {name, mons: [...]}}
    boxesTotal: 40,
    manualParty: [],
    journal: [],
    lastRawSaveB64: null,
  };
  let _lastRawSaveBytes = null;
  let _activeBattle = null;
  let _lsSessionSynced = 0;
  const LS_AF_KEY = 'bb2_redux_ls_autofollow_v1';
  let _lsAutoFollow = (() => {
    try { const v = localStorage.getItem(LS_AF_KEY); return v === null ? true : v === '1'; } catch (e) { return true; }
  })();

  function loadPfState() {
    try {
      const s = localStorage.getItem(PF_STORE_KEY);
      if (s) {
        const parsed = JSON.parse(s);
        if (parsed && typeof parsed === 'object') Object.assign(PF, parsed);
      }
    } catch (e) {}
  }
  function savePfState() {
    try {
      const slim = Object.assign({}, PF, { lastRawSaveB64: null });
      localStorage.setItem(PF_STORE_KEY, JSON.stringify(slim));
    } catch (e) {}
  }
  loadPfState();

  function addJournal(icon, text) {
    const now = new Date();
    const ts = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    PF.journal.unshift({ ts, icon, text });
    if (PF.journal.length > 80) PF.journal.length = 80;
    savePfState();
    pfRenderJournal();
  }

  // =========================================================================
  // 1. Boundless Black 2 Local Save File Reader (.sav / .dsv / .srm)
  // =========================================================================
  const PK5_PERMS = [];
  (function genPerm(pre, rest) {
    if (!rest.length) { PK5_PERMS.push(pre); return; }
    for (let i = 0; i < rest.length; i++) genPerm([...pre, rest[i]], rest.filter((_, j) => j !== i));
  })([], [0, 1, 2, 3]);

  function crc16(a, start, size) {
    let c = 0xffff;
    for (let i = start; i < start + size; i++) {
      c ^= a[i] << 8;
      for (let j = 0; j < 8; j++) c = ((c << 1) ^ ((c & 0x8000) ? 0x1021 : 0)) & 0xffff;
    }
    return c;
  }
  function readAscii(a, o, n) {
    let s = '';
    for (let i = 0; i < n; i++) s += String.fromCharCode(a[o + i]);
    return s;
  }
  function readU16Str(dv, o, maxChars) {
    let s = '';
    for (let i = 0; i < maxChars; i++) {
      const c = dv.getUint16(o + i * 2, true);
      if (!c || c === 0xffff) break;
      s += String.fromCharCode(c);
    }
    return s;
  }
  function normBb2InternalSpecies(raw) {
    const r = Number(raw || 0);
    if (r >= 1 && r <= 649) return r;
    if (r >= 710 && r <= 1085 && Array.isArray(PF_DATA.sidToNat)) {
      return Number(PF_DATA.sidToNat[r - 710] || 0);
    }
    return 0;
  }
  function normWireSpecies(raw) {
    const r = Number(raw || 0);
    if (r >= 1 && r <= 1025) return r;
    if (r >= 1026 && r <= 1085 && Array.isArray(PF_DATA.sidToNat)) {
      return Number(PF_DATA.sidToNat[r - 710] || 0);
    }
    return 0;
  }
  function trainerIdFromFlag(fid) {
    if (fid >= 1521 && fid <= 2336) return fid - 1520;       // tid 1..816 (std)
    if (fid >= 0x3200 && fid <= 0x32b6) return fid - 0x2ecf; // tid 817..999 (EVNT)
    if (fid >= 0x4400 && fid <= 0x45ff) return fid - 0x4018; // tid 1000..1511 (RGNV+0x200 Johto)
    return 0;
  }
  function decodePk5(v, o, isParty) {
    const pid = v.getUint32(o, true), checksum = v.getUint16(o + 6, true);
    if (!pid && !checksum) return null;
    if (v.getUint16(o + 4, true) !== 0) return null;
    let seed = checksum, sum = 0;
    const raw = new Uint8Array(128), r = new DataView(raw.buffer);
    for (let i = 0; i < 128; i += 2) {
      seed = (Math.imul(seed, 0x41c64e6d) + 0x6073) >>> 0;
      const w = v.getUint16(o + 8 + i, true) ^ (seed >>> 16);
      sum = (sum + w) & 0xffff;
      r.setUint16(i, w, true);
    }
    if (sum !== checksum) return null;
    const order = PK5_PERMS[((pid >>> 13) & 31) % 24];
    const plain = new Uint8Array(128);
    for (let i = 0; i < 4; i++) plain.set(raw.subarray(i * 32, i * 32 + 32), order[i] * 32);
    const d = new DataView(plain.buffer);
    const species = normBb2InternalSpecies(d.getUint16(0, true));
    if (!species) return null;
    const ivWord = d.getUint32(0x30, true);
    const egg = !!(ivWord & 0x40000000);
    const shinyXor = d.getUint16(4, true) ^ d.getUint16(6, true) ^ (pid >>> 16) ^ (pid & 0xffff);
    const hasB2A = plain[0x3c] === 0x42 && plain[0x3d] === 0x32 && plain[0x3e] === 0x41;
    const ability = hasB2A ? ((plain[0x3f] << 8) | plain[0x0d]) : plain[0x0d];
    const form = plain[0x38] >>> 3;
    const nature = plain[0x39];
    const exp = d.getUint32(0x08, true);
    const evs = [plain[0x10], plain[0x11], plain[0x12], plain[0x14], plain[0x15], plain[0x13]];
    const ivs = [ivWord & 31, (ivWord >>> 5) & 31, (ivWord >>> 10) & 31, (ivWord >>> 20) & 31, (ivWord >>> 25) & 31, (ivWord >>> 15) & 31];
    const moves = [d.getUint16(0x20, true), d.getUint16(0x22, true), d.getUint16(0x24, true), d.getUint16(0x26, true)].filter(Boolean);
    const pp = [plain[0x28], plain[0x29], plain[0x2a], plain[0x2b]].slice(0, moves.length);
    const isNick = !!(ivWord >>> 31);
    const nickname = isNick ? readU16Str(d, 0x40, 11) : '';
    const otName = readU16Str(d, 0x60, 8);
    const heldItem = d.getUint16(2, true);
    const metLocation = d.getUint16(0x78, true);
    const ball = plain[0x7b];
    let level = 0, hp = 0, maxHp = 0;
    if (isParty) {
      let bseed = pid;
      const braw = new Uint8Array(84), br = new DataView(braw.buffer);
      for (let i = 0; i < 84; i += 2) {
        bseed = (Math.imul(bseed, 0x41c64e6d) + 0x6073) >>> 0;
        br.setUint16(i, v.getUint16(o + 136 + i, true) ^ (bseed >>> 16), true);
      }
      level = braw[4];
      hp = br.getUint16(6, true);
      maxHp = br.getUint16(8, true);
    } else {
      // Approximate level from exp using medium-fast curve when stored in PC
      level = Math.max(1, Math.min(100, Math.round(Math.cbrt(Math.max(1, exp)))));
    }
    return {
      species, form, level, exp, shiny: shinyXor < 8, egg, heldItem, ability, nature,
      ivs, evs, moves, pp, hp, maxHp, nickname, otName, metLocation, ball,
      pid: pid.toString(16).padStart(8, '0')
    };
  }

  function parseBb2Save(buf) {
    const a = buf instanceof Uint8Array ? buf : new Uint8Array(buf);
    const RAW = 0x100000;
    if (a.length !== RAW && !(a.length === RAW + 122 && readAscii(a, a.length - 16, 16) === '|-DESMUME SAVE-|')) {
      throw new Error('Unsupported save size. Expected 1 MiB Boundless Black 2 .sav/.srm or DeSmuME .dsv.');
    }
    const v = new DataView(a.buffer, a.byteOffset, a.byteLength);
    const u16 = o => v.getUint16(o, true), u32 = o => v.getUint32(o, true);
    // Find latest valid B2DEXEXT slot (0x80000 or 0xA0000)
    const slots = [];
    for (const o of [0x80000, 0xA0000]) {
      if (readAscii(a, o, 8) !== 'B2DEXEXT' || u16(o + 8) !== 1 || u16(o + 10) !== 0x80 || u32(o + 16) !== 4096) continue;
      const length = u32(o + 12);
      if (length < 5 * 512 || length > 0x20000 - 0x80) continue;
      const caught = [], seen = [], shinyDex = [];
      for (let rawId = 1; rawId <= 1085; rawId++) {
        const id = normBb2InternalSpecies(rawId);
        if (!id) continue;
        const off = o + 0x80 + (rawId >>> 3), mask = 1 << (rawId & 7);
        const c = !!(a[off] & mask);
        const sm = !!(a[off + 0x200] & mask), sf = !!(a[off + 0x400] & mask);
        const ssm = !!(a[off + 0x600] & mask), ssf = !!(a[off + 0x800] & mask);
        if (c) caught.push(id);
        if (c || sm || sf || ssm || ssf) seen.push(id);
        if (ssm || ssf) shinyDex.push(id);
      }
      slots.push({ offset: o, length, seq: u32(o + 20), caught, seen, shinyDex });
    }
    if (!slots.length) throw new Error('Boundless Black 2 B2DEXEXT v1 Pokédex block not found in save file.');
    slots.sort((x, y) => ((y.seq - x.seq) | 0));
    const slot = slots[0];

    // Pick latest valid standard save bank (main 0, vanilla backup 0x26000, or Boundless 1 MiB backup 0xC5000)
    const latestBank = (blkOff, blkSz) => {
      const ok = [0, 0x26000, 0xC5000].filter(b => b + blkOff + blkSz + 4 <= a.length && crc16(a, b + blkOff, blkSz) === u16(b + blkOff + blkSz + 2));
      if (!ok.length) return -1;
      let best = ok[0];
      for (const b of ok.slice(1)) {
        if (((u16(b + blkOff + blkSz) - u16(best + blkOff + blkSz)) << 16 >> 16) > 0) best = b;
      }
      return best;
    };

    const pBank = latestBank(0x19400, 0xb0);
    let trainer = 'Trainer', tid = 0, sid = 0, gender = 0, playSeconds = 0, money = null, unovaBadgeMask = 0;
    if (pBank >= 0) {
      const po = pBank + 0x19400;
      trainer = readU16Str(v, po + 4, 8) || 'Trainer';
      tid = u16(po + 0x14);
      sid = u16(po + 0x16);
      gender = a[po + 0x21] <= 1 ? a[po + 0x21] : 0;
      playSeconds = u16(po + 0x24) * 3600 + a[po + 0x26] * 60 + a[po + 0x27];
      if (crc16(a, pBank + 0x21100, 0xf0) === u16(pBank + 0x211f2)) {
        money = u32(pBank + 0x21100);
        unovaBadgeMask = a[pBank + 0x21104];
      }
    }

    // Current zone
    const posBank = latestBank(0x19500, 0xa8);
    const zoneId = posBank >= 0 ? u16(posBank + 0x19504) : null;

    // EventWork (Unova trainer wins + Hall of Fame + Starter var + ALL standard flags 0..3063 & works 0x4020..0x41AE!)
    const evBank = latestBank(0x1ff00, 0x4e0);
    let firstLeague = false, starter = null, grottoVisitedMask = 0;
    const trainerWins = new Set();
    const activeFlags = new Set();
    const workVars = {};
    const completedTradeIds = new Set();
    if (evBank >= 0) {
      const wkBase = evBank + 0x1ff00;
      for (let wi = 0x20; wi <= 0x1ae; wi++) {
        const wv = u16(wkBase + wi * 2);
        if (wv) workVars[0x4000 + wi] = wv;
      }
      const flBase = evBank + 0x2025e;
      firstLeague = !!(a[flBase + (0x960 >>> 3)] & (1 << (0x960 & 7)));
      for (let bitIdx = 1; bitIdx < 3064; bitIdx++) {
        if (a[flBase + (bitIdx >>> 3)] & (1 << (bitIdx & 7))) {
          activeFlags.add(bitIdx);
          const trId = trainerIdFromFlag(bitIdx);
          if (trId) trainerWins.add(trId);
          if (bitIdx >= 2640 && bitIdx <= 2659) grottoVisitedMask |= (1 << (bitIdx - 2640));
        }
      }
      const stVal = u16(wkBase + 2 * (0x403d - 0x4000));
      if (stVal === 0) starter = 'snivy';
      else if (stVal === 1) starter = 'tepig';
      else if (stVal === 2) starter = 'oshawott';
    }

    // Extended BB2 TLV blocks inside B2DEXEXT slot (EVNT / TMHM / RGNF / RGNV / HVAR + DexFormEntry)
    let johtoBadgeMask = 0, johtoLeague = false;
    const ownedItems = new Set();
    const shinySet = new Set(slot.shinyDex);
    const formsSet = new Set();
    const sStart = slot.offset + 0x80, sEnd = sStart + slot.length;
    // Parse DexFormEntry table at voff 0x44DC (u32 count + count * 20B)
    if (sStart + 0x44e0 <= sEnd) {
      const fCnt = Math.min(512, u32(sStart + 0x44dc));
      for (let fi = 0; fi < fCnt && sStart + 0x44e0 + (fi + 1) * 20 <= sEnd; fi++) {
        const fo = sStart + 0x44e0 + fi * 20;
        const fSp = normBb2InternalSpecies(u16(fo));
        const seenNm = u32(fo + 4), seenSh = u32(fo + 8);
        const mask = seenNm | seenSh;
        if (fSp && mask) {
          for (let b = 0; b < 32; b++) {
            if (mask & (1 << b)) formsSet.add(fSp + '-' + b);
          }
          if (seenSh) shinySet.add(fSp);
        }
      }
    }
    const matchTag = (o, tag, sz) => (
      o >= sStart && o + 8 + sz <= sEnd && readAscii(a, o, 4) === tag &&
      (u16(o + 6) === sz || u32(o + 4) === sz)
    );
    let foundEvnt = false, foundTmhm = false, foundRgnf = false, foundRgnv = false, foundHvar = false;
    for (let p = sStart + 0x44e0; p + 8 <= sEnd; p++) {
      const ch0 = a[p];
      if (!foundEvnt && ch0 === 0x45 && matchTag(p, 'EVNT', 0x180)) {
        foundEvnt = true;
        const ev = p + 8;
        for (let bit = 0; bit < 128 * 8; bit++) {
          if (a[ev + (bit >>> 3)] & (1 << (bit & 7))) {
            const fid = 0x3000 + bit;
            activeFlags.add(fid);
            const trId = trainerIdFromFlag(fid);
            if (trId) trainerWins.add(trId);
          }
        }
        for (let wi = 0; wi < 128; wi++) {
          const wv = u16(ev + 0x80 + wi * 2);
          if (wv) workVars[0x5000 + wi] = wv;
        }
      } else if (!foundTmhm && ch0 === 0x54 && matchTag(p, 'TMHM', 0x40)) {
        foundTmhm = true;
        for (let id = 1024; id <= 1122; id++) {
          const bIdx = id - 1024;
          if (a[p + 8 + (bIdx >>> 3)] & (1 << (bIdx & 7))) ownedItems.add(id);
        }
      } else if (!foundRgnf && ch0 === 0x52 && matchTag(p, 'RGNF', 0x180)) {
        foundRgnf = true;
        for (let bit = 0; bit < 0x180 * 8; bit++) {
          if (a[p + 8 + (bit >>> 3)] & (1 << (bit & 7))) activeFlags.add(0x3400 + bit);
        }
        for (let i = 0; i < 8; i++) {
          const bit = 0x3f62 + i - 0x3400;
          if (a[p + 8 + (bit >>> 3)] & (1 << (bit & 7))) johtoBadgeMask |= (1 << i);
        }
        const jlBit = 0x352b - 0x3400;
        johtoLeague = !!(a[p + 8 + (jlBit >>> 3)] & (1 << (jlBit & 7)));
      } else if (!foundRgnv && ch0 === 0x52 && matchTag(p, 'RGNV', 0x240)) {
        foundRgnv = true;
        const rv = p + 8;
        for (let wi = 0; wi < 256; wi++) {
          const wv = u16(rv + wi * 2);
          if (wv) workVars[0x5100 + wi] = wv;
        }
        // +0x200..+0x23F: flags 0x4400..0x45FF (bit b = Johto/Boundless trainer tid = 1000 + b!)
        for (let bit = 0; bit < 64 * 8; bit++) {
          if (a[rv + 0x200 + (bit >>> 3)] & (1 << (bit & 7))) {
            const fid = 0x4400 + bit;
            activeFlags.add(fid);
            const trId = trainerIdFromFlag(fid);
            if (trId) trainerWins.add(trId);
          }
        }
      } else if (!foundHvar && ch0 === 0x48 && matchTag(p, 'HVAR', 0x80)) {
        foundHvar = true;
        const hv = p + 8;
        for (let wi = 0; wi < 64; wi++) {
          const wv = u16(hv + wi * 2);
          if (wv) workVars[0x5080 + wi] = wv;
        }
      }
      if (foundEvnt && foundTmhm && foundRgnf && foundRgnv && foundHvar) break;
    }

    // MISC (Block 66: HollowRivalSave Xtransceiver + HiddenHollow hollows[20] + active hollowNumber)
    const miscBank = latestBank(0x23b00, 0xfc);
    if (miscBank >= 0) {
      const mo = miscBank + 0x23b00;
      const xHasSpecies = !!(a[mo + 0xc5] & 2);
      const xCounter = workVars[0x4189] || 0;
      const xBase = gender === 1 ? 12 : 0;
      const xDoneCnt = (xCounter === 0 && xHasSpecies) ? 12 : Math.min(12, xCounter);
      for (let xi = 0; xi < xDoneCnt; xi++) completedTradeIds.add(xBase + xi);
      const activeHollow = a[mo + 0xf4];
      if (zoneId === 600 && activeHollow < 20) grottoVisitedMask |= (1 << activeHollow);
    }
    // TRADED_POKEMON (Block 65: 4x 0x20B slots, +0x1A bit 0 = traded)
    const trdBank = latestBank(0x23a00, 0x80);
    if (trdBank >= 0) {
      const to = trdBank + 0x23a00;
      const slotMap = [[24, 25], [24, 25], [29], [30]];
      for (let si = 0; si < 4; si++) {
        if (a[to + si * 0x20 + 0x1a] & 1) {
          slotMap[si].forEach(ti => completedTradeIds.add(ti));
        }
      }
    }

    // Bag items (Gen 5 B2W2 inventory block 0x18400, size 0x9ec, CRC at +0x9ee)
    const bagBank = latestBank(0x18400, 0x9ec);
    if (bagBank >= 0) {
      const bo = bagBank + 0x18400;
      for (let off = 0; off < 0x9ec; off += 4) {
        const iid = u16(bo + off), qty = u16(bo + off + 2);
        if (iid > 0 && iid < 1536 && qty > 0 && qty <= 999) ownedItems.add(iid);
      }
    }

    // Party (6 mons) + 40 PC Boxes (24 standard + 16 extended B2DEXNAV)
    const party = [], boxes = {};
    const recordMon = (m) => {
      if (!m || m.egg) return;
      if (m.heldItem > 0) ownedItems.add(m.heldItem);
      if (m.shiny) shinySet.add(m.species);
      if (m.form > 0) formsSet.add(m.species + '-' + m.form);
    };
    const ptBank = latestBank(0x18e00, 0x534);
    if (ptBank >= 0) {
      const pCnt = Math.min(6, a[ptBank + 0x18e04]);
      for (let i = 0; i < pCnt; i++) {
        const m = decodePk5(v, ptBank + 0x18e08 + i * 220, true);
        if (m) { m.slot = i; party.push(m); recordMon(m); }
      }
    }
    const readBoxAt = (boxOff, bIdx) => {
      if (crc16(a, boxOff, 0xff0) !== u16(boxOff + 0xff2)) return;
      const mons = [];
      for (let s = 0; s < 30; s++) {
        const m = decodePk5(v, boxOff + s * 136, false);
        if (m) { m.slot = s; mons.push(m); recordMon(m); }
      }
      boxes[bIdx] = { name: 'Box ' + (bIdx + 1), mons };
    };
    if (pBank >= 0) {
      for (let i = 0; i < 24; i++) readBoxAt(pBank + 0x400 + i * 0x1000, i);
    }
    if (readAscii(a, 0xc0000, 8) === 'B2DEXNAV' && u16(0xc0008) === 2) {
      for (let i = 0; i < 16; i++) readBoxAt(0xeaf00 + i * 0x1000, 24 + i);
    }

    // Check Mega/G-Max stone ownership -> alternate forms
    for (const iid of ownedItems) {
      const ms = PF_DATA.megaStones[String(iid)];
      if (ms) formsSet.add(ms[0] + '-' + ms[1]);
    }

    return {
      source: 'save', trainer, tid, sid, gender, playSeconds, money,
      difficulty: null, starter, zoneId, season: null,
      unovaBadgeMask, johtoBadgeMask, firstLeague, johtoLeague,
      caughtIds: slot.caught, seenIds: slot.seen,
      shinySpeciesIds: [...shinySet].sort((x, y) => x - y),
      ownedForms: [...formsSet], ownedItemIds: [...ownedItems],
      trainerWins: [...trainerWins], activeFlags: [...activeFlags],
      workVars, grottoVisitedMask, completedTradeIds: [...completedTradeIds],
      party, boxes, boxesTotal: 40,
    };
  }

  // =========================================================================
  // 2. Deep Guide Auto-Checkoff & Auto-Scroll Engine (LiveSync + Save Sync)
  // =========================================================================
  function pfToast(msg, kind) {
    if (typeof showGuideToast === 'function') showGuideToast(msg, kind || 'ok');
  }
  function pfSyncMapPinVisuals() {
    document.querySelectorAll('.atlas-pin[data-mp]').forEach(el => {
      const k = 'mp:' + el.dataset.mp;
      el.classList.toggle('collected', !!TRK[k]);
    });
  }
  function pfCommitTrkUpdates(addedKeys) {
    if (!addedKeys || !addedKeys.length) return;
    _lsSessionSynced += addedKeys.length;
    if (typeof saveTrk === 'function') saveTrk();
    if (typeof _syncTrkRoot === 'function') _syncTrkRoot(document);
    if (typeof window.syncTrkGroups === 'function') window.syncTrkGroups(document);
    pfSyncMapPinVisuals();
    if (typeof updateTrackerBtn === 'function') updateTrackerBtn();
    pfUpdateLiveBar();
  }
  function pfMarkTrk(key, label, newlyAdded, newlyLabels) {
    if (!key || TRK[key]) return false;
    TRK[key] = 1;
    newlyAdded.push(key);
    if (label && newlyLabels && !newlyLabels.includes(label)) newlyLabels.push(label);
    return true;
  }
  function pfMarkPairList(pairs, newlyAdded, newlyLabels) {
    if (!Array.isArray(pairs)) return 0;
    let n = 0;
    for (const pair of pairs) {
      if (pair && pair[0] && pfMarkTrk(pair[0], pair[1], newlyAdded, newlyLabels)) n++;
    }
    return n;
  }
  function pfEvalWorkVar(varId, val, newlyAdded, newlyLabels) {
    const sync = PF_DATA.sync || {};
    const rules = (sync.varToTrk || {})[String(varId)];
    if (!Array.isArray(rules)) return 0;
    let n = 0;
    const numVal = Number(val || 0);
    for (const rule of rules) {
      if (rule && numVal >= Number(rule[0]) && pfMarkTrk(rule[1], rule[2], newlyAdded, newlyLabels)) n++;
    }
    return n;
  }
  function pfMarkStarterChosen(starterVal, newlyAdded, newlyLabels) {
    if (!starterVal || starterVal === 'none') return;
    const sync = PF_DATA.sync || {};
    pfMarkPairList(sync.starterTrk || [], newlyAdded, newlyLabels);
    if (['snivy', 'tepig', 'oshawott'].includes(starterVal)) {
      const card = document.querySelector('.gift-choice-card[data-choice-group="unova-starter"]');
      if (card && typeof applyGiftChoice === 'function' && (typeof GIFT_CHOICES === 'undefined' || GIFT_CHOICES['unova-starter'] !== starterVal)) {
        applyGiftChoice(card, starterVal, true);
      }
    }
  }

  function pfSyncChapterObjectives(newlyAdded, newlyLabels) {
    const uMask = PF.unovaBadgeMask || 0;
    const uCnt = popcount(uMask);
    const vis = new Set(PF.visitedZones || []);
    if (PF.zoneId != null) vis.add(Number(PF.zoneId));
    const wins = new Set(PF.trainerWins || []);
    const hasB = (slug) => !!TRK['boss:' + slug];
    const hasZ = (...zids) => zids.some(z => vis.has(z));
    const rules = [
      ['obj:ch-1:0', 'Ch. 1 Starter & Route 19', !!(PF.starter || hasB('hugh-1') || uMask & 1)],
      ['obj:ch-1:1', 'Ch. 1 Floccesy Ranch & Route 20', !!(hasZ(445, 446) || hasB('hugh-2') || uMask & 1)],
      ['obj:ch-1:2', 'Ch. 1 Basic Badge (Cheren)', !!(uMask & 1 || hasB('cheren'))],
      ['obj:ch-2:0', 'Ch. 2 Virbank City Arrival', !!(hasZ(448) || uMask & 2)],
      ['obj:ch-2:1', 'Ch. 2 Virbank Complex', !!(hasZ(456, 457) || uMask & 2)],
      ['obj:ch-2:2', 'Ch. 2 Toxic Badge (Roxie)', !!(uMask & 2 || hasB('roxie'))],
      ['obj:ch-3:0', 'Ch. 3 Castelia Sewers', !!(hasZ(501) || hasB('hugh-3') || uMask & 4)],
      ['obj:ch-3:1', 'Ch. 3 Relic Passage', !!(hasZ(510, 511, 512) || uMask & 4)],
      ['obj:ch-3:2', 'Ch. 3 Insect Badge (Burgh)', !!(uMask & 4 || hasB('burgh'))],
      ['obj:ch-4:0', 'Ch. 4 Route 4 & Desert Resort', !!(wins.has(593) || hasZ(327, 328, 223) || uMask & 8)],
      ['obj:ch-4:1', 'Ch. 4 Nimbasa City', !!(hasZ(76, 77) || uMask & 8)],
      ['obj:ch-4:2', 'Ch. 4 Bolt Badge (Elesa)', !!(uMask & 8 || hasB('elesa'))],
      ['obj:ch-5:0', 'Ch. 5 Route 5 & Lostlorn Forest', !!(hasZ(329, 385) || uMask & 16)],
      ['obj:ch-5:1', 'Ch. 5 Driftveil & Rival Hugh', !!(hasB('hugh-4') || uMask & 16)],
      ['obj:ch-5:2', 'Ch. 5 Quake Badge (Clay)', !!(uMask & 16 || hasB('clay'))],
      ['obj:ch-6:0', 'Ch. 6 Chargestone Cave', !!(hasZ(197, 198, 199) || uMask & 32)],
      ['obj:ch-6:1', 'Ch. 6 Mistralton City', !!(hasZ(114) || uMask & 32)],
      ['obj:ch-6:2', 'Ch. 6 Jet Badge (Skyla)', !!(uMask & 32 || hasB('skyla'))],
      ['obj:ch-7:0', 'Ch. 7 Reversal Mountain & Undella', !!(hasZ(527, 528, 130, 355, 357) || uMask & 64)],
      ['obj:ch-7:1', 'Ch. 7 Opelucid City', !!(hasZ(139) || uMask & 64)],
      ['obj:ch-7:2', 'Ch. 7 Legend Badge (Drayden)', !!(uMask & 64 || hasB('drayden'))],
      ['obj:ch-8:0', 'Ch. 8 Seaside Cave', !!(hasZ(541, 542) || uMask & 128)],
      ['obj:ch-8:1', 'Ch. 8 Wave Badge (Marlon)', !!(uMask & 128 || hasB('marlon'))],
      ['obj:ch-8:2', 'Ch. 8 Plasma Frigate', !!(hasB('colress') || PF.firstLeague)],
      ['obj:ch-9:0', 'Ch. 9 Colress & Ghetsis', !!(hasB('ghetsis') || PF.firstLeague)],
      ['obj:ch-9:1', 'Ch. 9 Pokémon League', !!(hasZ(147) || PF.firstLeague)],
      ['obj:ch-9:2', 'Ch. 9 Unova Champion Iris', !!(PF.firstLeague || hasB('iris') || uCnt >= 8 && hasB('iris'))],
    ];
    for (const [k, lbl, ok] of rules) {
      if (ok) pfMarkTrk(k, lbl, newlyAdded, newlyLabels);
    }
  }

  function pfSyncStoryEventsFromProgress(newlyAdded, newlyLabels) {
    const sync = PF_DATA.sync || {};
    const evMeta = sync.evMeta || [];
    const uMask = PF.unovaBadgeMask || 0;
    const jMask = PF.johtoBadgeMask || 0;
    for (const row of evMeta) {
      const [trk, realZid, chNum, title] = row;
      if (TRK[trk]) continue;
      // Unova Ch. 1..8 cleared when that chapter's Gym Badge is earned; Ch. 9 cleared when Unova League beaten
      let done = false;
      if (chNum >= 1 && chNum <= 8 && (uMask & (1 << (chNum - 1)))) done = true;
      else if (chNum === 9 && PF.firstLeague) done = true;
      else if (chNum === 11 && (jMask & 0x07) === 0x07) done = true;
      else if (chNum === 12 && (jMask & 0xFF) === 0xFF) done = true;
      else if (chNum === 13 && PF.johtoLeague) done = true;
      if (done) pfMarkTrk(trk, title, newlyAdded, newlyLabels);
    }
  }

  function pfSyncAutoFollowUi() {
    const cb = document.getElementById('ls-autofollow-cb');
    if (cb) cb.checked = !!_lsAutoFollow;
    const btn = document.getElementById('ls-af-btn');
    if (btn) {
      btn.classList.toggle('ls-af-on', !!_lsAutoFollow);
      btn.textContent = _lsAutoFollow ? '🧭 Auto-Follow: ON' : '🧭 Auto-Follow: OFF';
    }
  }
  window.lsSetAutoFollow = function(on) {
    _lsAutoFollow = !!on;
    try { localStorage.setItem(LS_AF_KEY, _lsAutoFollow ? '1' : '0'); } catch (e) {}
    pfSyncAutoFollowUi();
  };
  window.lsToggleAutoFollow = function() {
    window.lsSetAutoFollow(!_lsAutoFollow);
    pfToast(_lsAutoFollow ? '🧭 Auto-Follow ON — battles & zones will auto-scroll' : '🧭 Auto-Follow OFF', 'info');
  };

  function pfScrollToGuideAnchor(anchorId, flashClass, extraElId) {
    if (!anchorId) return false;
    const clean = String(anchorId).replace(/^#/, '');
    const curView = document.documentElement.dataset.view || 'guide';
    if (curView !== 'guide') {
      scrollToAnchor(clean, { behavior: 'smooth', flashClass: flashClass || 'ls-battle-hi' });
      setTimeout(() => {
        const t = document.getElementById(extraElId || clean) || document.getElementById(clean);
        if (t && flashClass) {
          t.classList.remove(flashClass);
          void t.offsetWidth;
          t.classList.add(flashClass);
          setTimeout(() => t.classList.remove(flashClass), 1900);
        }
      }, 260);
      return true;
    }
    const ok = scrollToAnchor(clean, { behavior: 'smooth', flashClass: flashClass || 'ls-battle-hi' });
    if (extraElId && extraElId !== clean) {
      setTimeout(() => {
        const sub = document.getElementById(extraElId);
        if (sub && flashClass) {
          sub.classList.remove(flashClass);
          void sub.offsetWidth;
          sub.classList.add(flashClass);
          setTimeout(() => sub.classList.remove(flashClass), 1900);
        }
      }, 120);
    }
    return ok;
  }

  function pfScrollToActiveBattle(battleMsg, force) {
    if (!battleMsg) return false;
    if (!force && !_lsAutoFollow) return false;
    const sync = PF_DATA.sync || {};
    if (battleMsg.kind === 'trainer' && Array.isArray(battleMsg.trainers) && battleMsg.trainers[0]) {
      const tid = Number(battleMsg.trainers[0]);
      const bossInfo = (sync.tidToBoss || {})[String(tid)];
      const tr = getTrainers()[String(tid)];
      const name = bossInfo?.[1] || tr?.n || ('Trainer #' + tid);
      const zoneAnchor = battleMsg.zoneId != null ? (PF_DATA.zones[String(battleMsg.zoneId)]?.[1] || '') : '';
      const targetAnchor = bossInfo?.[2] || tr?.a || (tr?.z ? ('zone-' + tr.z) : zoneAnchor);
      if (targetAnchor) {
        pfScrollToGuideAnchor(targetAnchor, 'ls-battle-hi', 'tr-' + tid);
        pfToast('⚔ Battle vs ' + name + ' — scrolled to guide!', 'info');
        return true;
      }
      if (tr) {
        openTrainerModal(tid);
        pfToast('⚔ Battle vs ' + name + ' — opened battle scout!', 'info');
        return true;
      }
    } else if (battleMsg.kind === 'wild' && Array.isArray(battleMsg.opponents) && battleMsg.opponents[0]) {
      const opp = battleMsg.opponents[0];
      const dexMon = dexLookup(opp.species, opp.form || 0);
      const zid = battleMsg.zoneId != null ? battleMsg.zoneId : PF.zoneId;
      const zInfo = zid != null ? PF_DATA.zones[String(zid)] : null;
      if ((document.documentElement.dataset.view || 'guide') === 'guide' && dexMon) {
        const zEl = zInfo?.[1] ? document.getElementById(zInfo[1]) : null;
        const chip = zEl ? zEl.querySelector(`[data-dex="${dexMon.i}"]`) : null;
        if (chip) {
          chip.classList.remove('ls-wild-hi');
          void chip.offsetWidth;
          chip.classList.add('ls-wild-hi');
          setTimeout(() => chip.classList.remove('ls-wild-hi'), 2200);
        }
      }
    }
    return false;
  }

  function applySyncedProfile(next, label, opts) {
    const o = opts || {};
    const prevCaught = new Set(PF.caughtIds || []);
    const prevShiny = new Set(PF.shinySpeciesIds || []);
    const prevBadges = (PF.unovaBadgeMask || 0) | ((PF.johtoBadgeMask || 0) << 8);
    const visSet = new Set(PF.visitedZones || []);
    if (next.zoneId != null) visSet.add(Number(next.zoneId));
    if (PF.zoneId != null) visSet.add(Number(PF.zoneId));
    const flagSet = new Set(next.activeFlags || PF.activeFlags || []);
    const mergedVars = Object.assign({}, PF.workVars || {}, next.workVars || {});
    const mergedGrottoMask = ((PF.grottoVisitedMask || 0) | (next.grottoVisitedMask || 0)) >>> 0;
    const tradeSet = new Set([...(PF.completedTradeIds || []), ...(next.completedTradeIds || [])]);

    Object.assign(PF, {
      source: next.source || PF.source,
      trainer: next.trainer || PF.trainer,
      tid: next.tid != null ? next.tid : PF.tid,
      sid: next.sid != null ? next.sid : PF.sid,
      gender: next.gender != null ? next.gender : PF.gender,
      playSeconds: next.playSeconds != null ? next.playSeconds : PF.playSeconds,
      money: next.money != null ? next.money : PF.money,
      difficulty: next.difficulty || PF.difficulty,
      starter: next.starter || PF.starter,
      zoneId: next.zoneId != null ? next.zoneId : PF.zoneId,
      season: next.season != null ? next.season : PF.season,
      unovaBadgeMask: next.unovaBadgeMask != null ? next.unovaBadgeMask : PF.unovaBadgeMask,
      johtoBadgeMask: next.johtoBadgeMask != null ? next.johtoBadgeMask : PF.johtoBadgeMask,
      firstLeague: next.firstLeague != null ? !!next.firstLeague : PF.firstLeague,
      johtoLeague: next.johtoLeague != null ? !!next.johtoLeague : PF.johtoLeague,
      caughtIds: next.caughtIds || PF.caughtIds,
      seenIds: next.seenIds || PF.seenIds,
      shinySpeciesIds: next.shinySpeciesIds || PF.shinySpeciesIds,
      ownedForms: next.ownedForms || PF.ownedForms,
      ownedItemIds: next.ownedItemIds || PF.ownedItemIds,
      trainerWins: next.trainerWins || PF.trainerWins,
      activeFlags: [...flagSet],
      workVars: mergedVars,
      grottoVisitedMask: mergedGrottoMask,
      completedTradeIds: [...tradeSet],
      visitedZones: [...visSet],
      party: next.party || PF.party,
      boxes: next.boxes && Object.keys(next.boxes).length ? next.boxes : PF.boxes,
      boxesTotal: next.boxesTotal || PF.boxesTotal || 40,
    });

    // Session Diff Journal
    const newCatches = (PF.caughtIds || []).filter(id => !prevCaught.has(id));
    const newShinies = (PF.shinySpeciesIds || []).filter(id => !prevShiny.has(id));
    const curBadges = (PF.unovaBadgeMask || 0) | ((PF.johtoBadgeMask || 0) << 8);
    if (prevCaught.size > 0 && newCatches.length > 0) {
      const names = newCatches.slice(0, 5).map(id => (DEX_BASE_BY_ID.get(id)?.n || ('#' + id))).join(', ');
      addJournal('🎯', `+${newCatches.length} new Pokédex catch${newCatches.length > 1 ? 'es' : ''}: ${names}${newCatches.length > 5 ? '…' : ''}`);
    } else if (label) {
      addJournal(next.source === 'livesync' ? '📡' : '💾', label);
    }
    if (prevShiny.size > 0 && newShinies.length > 0) {
      const names = newShinies.map(id => (DEX_BASE_BY_ID.get(id)?.n || ('#' + id))).join(', ');
      addJournal('✨', `New Shiny registered: ${names}!`);
    }
    if (prevBadges !== curBadges && prevBadges !== 0) {
      addJournal('🏅', `Gym Badges updated (${popcount(PF.unovaBadgeMask)} Unova · ${popcount(PF.johtoBadgeMask)} Johto)`);
    }

    // Non-destructively sync ALL ROM-exact checklists: Dex, Shinies, Flags, Work Vars, Items/TMs, Grottos, Trades, Gifts, Secrets, Bosses, Events & Objectives!
    const sync = PF_DATA.sync || {};
    const newlyAdded = [];
    const newlyLabels = [];

    // 1. Caught species & trackable forms + Legendary / Static / Gift / Secret checklists
    for (const id of (PF.caughtIds || [])) {
      const b = DEX_BASE_BY_ID.get(id);
      if (b && !b.m && !b.nt) pfMarkTrk('mon:' + b.i, b.n, newlyAdded, newlyLabels);
      pfMarkPairList((sync.spToTrk || {})[String(id)], newlyAdded, newlyLabels);
    }
    for (const fk of (PF.ownedForms || [])) {
      const p = DEX_BY_SF.get(fk);
      if (p && !p.m && !p.nt) pfMarkTrk('mon:' + p.i, p.n, newlyAdded, newlyLabels);
      pfMarkPairList((sync.spToTrk || {})[fk], newlyAdded, newlyLabels);
    }
    for (const shId of (PF.shinySpeciesIds || [])) {
      pfMarkPairList((sync.shinyToTrk || {})[String(shId)], newlyAdded, newlyLabels);
    }

    // 2. Badges & League Champion clears -> Gym Leaders & Champions
    PF_DATA.unovaBadgeSlugs.forEach((slug, i) => {
      if (PF.unovaBadgeMask & (1 << i)) pfMarkTrk('boss:' + slug, UNOVA_BADGES[i]?.[1] || slug, newlyAdded, newlyLabels);
    });
    PF_DATA.johtoBadgeSlugs.forEach((slug, i) => {
      if (PF.johtoBadgeMask & (1 << i)) pfMarkTrk('boss:' + slug, JOHTO_BADGES[i]?.[1] || slug, newlyAdded, newlyLabels);
    });
    if (PF.firstLeague) pfMarkTrk('boss:iris', 'Champion Iris', newlyAdded, newlyLabels);
    if (PF.johtoLeague) pfMarkTrk('boss:lance', 'Champion Lance', newlyAdded, newlyLabels);

    // 3. Defeated Trainers -> Milestone Bosses, Rivals, Every Guide Trainer & Trainer-linked Story Events
    for (const tid of (PF.trainerWins || [])) {
      const bInfo = (sync.tidToBoss || {})[String(tid)];
      if (bInfo) {
        pfMarkTrk('boss:' + bInfo[0], bInfo[1], newlyAdded, newlyLabels);
      } else {
        const tk = (typeof window.trkKeyForTid === 'function') ? window.trkKeyForTid(tid) : ('tr:' + tid);
        const trRec = (typeof getTrainers === 'function') ? getTrainers()[String(tid)] : null;
        pfMarkTrk(tk, trRec?.n || ('Trainer #' + tid), newlyAdded, newlyLabels);
      }
      pfMarkPairList((sync.tidToEv || {})[String(tid)], newlyAdded, newlyLabels);
    }

    // 4. ROM Event Flags -> Overworld Item Balls, Hidden Items, Gifts, Trades, Secrets, Static Encounters & Grottos
    for (const fl of flagSet) {
      pfMarkPairList((sync.flagToTrk || {})[String(fl)], newlyAdded, newlyLabels);
    }

    // 5. ROM Work Variables -> Var-backed Gifts (Cosmog, Poipole, Kubfu, Dratini) & Secrets (Tyranitar, Musharna)
    for (const [vid, val] of Object.entries(mergedVars)) {
      pfEvalWorkVar(vid, val, newlyAdded, newlyLabels);
    }

    // 6. Owned Bag / Extended TM / Held Items -> All 125 TMs, 324 Reference Key Items/Mega Stones & Unique Pickups
    for (const iid of (PF.ownedItemIds || [])) {
      pfMarkPairList((sync.itemToTrk || {})[String(iid)], newlyAdded, newlyLabels);
    }

    // 7. All 20 Hidden Grottos (Appendix B gr:0..19 + Map G1/G2 pins)
    for (let gid = 0; gid < 20; gid++) {
      if (mergedGrottoMask & (1 << gid)) {
        pfMarkPairList((sync.grottoToTrk || {})[String(gid)], newlyAdded, newlyLabels);
      }
    }

    // 8. All 35 In-Game & Xtransceiver (Yancy/Curtis) Trades (trade:0..34)
    for (const trId of tradeSet) {
      pfMarkPairList((sync.tradeIdToTrk || {})[String(trId)], newlyAdded, newlyLabels);
    }

    // 9. Unova Starter Gift Card & Aspertia Map Pin
    if (PF.starter) pfMarkStarterChosen(PF.starter, newlyAdded, newlyLabels);

    // 10. Chapter Objectives & Story Events
    pfSyncChapterObjectives(newlyAdded, newlyLabels);
    pfSyncStoryEventsFromProgress(newlyAdded, newlyLabels);

    if (newlyAdded.length) {
      pfCommitTrkUpdates(newlyAdded);
      if (!o.silent) {
        const preview = newlyLabels.slice(0, 3).join(', ');
        const more = newlyAdded.length > 3 ? ` (+${newlyAdded.length - 3} more)` : '';
        pfToast(`✓ Synced ${newlyAdded.length} guide item${newlyAdded.length > 1 ? 's' : ''}: ${preview}${more}`, 'ok');
      }
    }
    if (PF.difficulty && typeof setDifficulty === 'function' && document.documentElement.dataset.diff !== PF.difficulty) {
      setDifficulty(PF.difficulty);
    }
    if (PF.starter && typeof setStarter === 'function' && document.documentElement.dataset.starter !== PF.starter) {
      setStarter(PF.starter);
    }
    if (PF.season != null && PF.season >= 0 && PF.season <= 3 && typeof window.setGuideSeason === 'function') {
      window.setGuideSeason(PF.season);
    }

    savePfState();
    pfRenderAll();
    pfSyncTopDot();
    return newlyAdded.length;
  }

  function popcount(n) { let c = 0, x = n | 0; while (x) { x &= x - 1; c++; } return c; }

  function parseHexBitmap(hex, startId, maxBits) {
    const out = [];
    if (!hex || typeof hex !== 'string') return out;
    const len = Math.min(hex.length >>> 1, Math.ceil(maxBits / 8));
    for (let bi = 0; bi < len; bi++) {
      const byte = parseInt(hex.slice(bi * 2, bi * 2 + 2), 16);
      if (!byte) continue;
      for (let b = 0; b < 8; b++) {
        if (byte & (1 << b)) {
          const id = startId + bi * 8 + b;
          if (id <= startId + maxBits) out.push(id);
        }
      }
    }
    return out;
  }

  // =========================================================================
  // 3. 3DS C-Gear LiveSync WebSocket + HTTP Client (pokebw.local:8765)
  // =========================================================================
  let _ws = null, _wsHost = '', _wsIntentional = false, _wsRetryTimer = null, _wsRetryMs = 1500;

  function lsHttpBase() {
    const h = (_wsHost || (document.getElementById('ls-host-input')?.value || 'pokebw.local:8765')).trim().replace(/^https?:\/\//i, '').replace(/^wss?:\/\//i, '').replace(/\/.*$/, '');
    return 'http://' + h;
  }
  function lsWsUrl() {
    if (window.POKEBW_LIVESYNC_WS && !_wsHost) return window.POKEBW_LIVESYNC_WS;
    const h = (_wsHost || (document.getElementById('ls-host-input')?.value || 'pokebw.local:8765')).trim();
    if (/^wss?:\/\//i.test(h)) return h;
    const clean = h.replace(/^https?:\/\//i, '').replace(/\/.*$/, '');
    return 'ws://' + clean + '/ws';
  }
  function lsSetUi(state, msg) {
    const pill = document.getElementById('ls-status-pill');
    const btn = document.getElementById('ls-connect-btn');
    const msgEl = document.getElementById('ls-msg');
    const snapBtn = document.getElementById('ls-snap-btn');
    const boxBtn = document.getElementById('ls-boxes-btn');
    const dlBtn = document.getElementById('ls-dl-sav-btn');
    const liveTools = document.getElementById('pf-ls-live-tools');
    const lsCard = document.getElementById('pf-ls-card');
    const liveBar = document.getElementById('ls-live-bar');
    if (pill) {
      pill.className = 'pf-pill ' + (state === 'live' ? 'is-ok' : state === 'connecting' ? 'is-warn' : state === 'error' ? 'is-err' : '');
      pill.textContent = state === 'live' ? '● Live' : state === 'connecting' ? 'Connecting…' : state === 'error' ? 'Retrying…' : 'Offline';
    }
    const activeConn = (state === 'live' || state === 'connecting');
    if (btn) {
      btn.textContent = activeConn ? 'Disconnect' : 'Connect';
      btn.classList.toggle('is-disconnect', activeConn);
      btn.classList.toggle('pf-emerald', !activeConn);
    }
    if (msgEl && msg !== undefined) msgEl.textContent = msg;
    const on = state === 'live';
    if (lsCard) {
      lsCard.classList.toggle('is-live', on);
      lsCard.classList.toggle('is-connecting', state === 'connecting');
    }
    if (liveTools) liveTools.hidden = !on;
    if (snapBtn) snapBtn.disabled = !on;
    if (boxBtn) boxBtn.disabled = !on;
    if (dlBtn) dlBtn.disabled = !on;
    if (liveBar) liveBar.hidden = !on;
    document.body.classList.toggle('ls-bar-open', !!on);
    pfSyncTopDot(state);
  }

  function lsHandleSnapshot(s) {
    if (!s || s.inGame === false) {
      lsSetUi('live', 'Connected to 3DS — waiting on title screen for save load…');
      return;
    }
    const caught = new Set(), seen = new Set(), shiny = new Set(), forms = new Set(), items = new Set();
    const dex = s.dex || {};
    if (dex.vanilla) {
      parseHexBitmap(dex.vanilla.caughtHex, 1, 649).forEach(id => { caught.add(id); seen.add(id); });
      parseHexBitmap(dex.vanilla.seenMaleHex, 1, 649).forEach(id => seen.add(id));
      parseHexBitmap(dex.vanilla.seenFemaleHex, 1, 649).forEach(id => seen.add(id));
      parseHexBitmap(dex.vanilla.seenShinyMaleHex, 1, 649).forEach(id => { seen.add(id); shiny.add(id); });
      parseHexBitmap(dex.vanilla.seenShinyFemaleHex, 1, 649).forEach(id => { seen.add(id); shiny.add(id); });
    }
    if (dex.extended) {
      parseHexBitmap(dex.extended.caughtHex, 0, 1232).forEach(rawId => {
        const id = normBb2InternalSpecies(rawId);
        if (id > 0) { caught.add(id); seen.add(id); }
      });
      parseHexBitmap(dex.extended.seenMaleHex, 0, 1232).forEach(rawId => {
        const id = normBb2InternalSpecies(rawId);
        if (id > 0) seen.add(id);
      });
      parseHexBitmap(dex.extended.seenFemaleHex, 0, 1232).forEach(rawId => {
        const id = normBb2InternalSpecies(rawId);
        if (id > 0) seen.add(id);
      });
      parseHexBitmap(dex.extended.seenShinyMaleHex, 0, 1232).forEach(rawId => {
        const id = normBb2InternalSpecies(rawId);
        if (id > 0) { seen.add(id); shiny.add(id); }
      });
      parseHexBitmap(dex.extended.seenShinyFemaleHex, 0, 1232).forEach(rawId => {
        const id = normBb2InternalSpecies(rawId);
        if (id > 0) { seen.add(id); shiny.add(id); }
      });
      for (const f of (dex.extended.forms || [])) {
        const fSp = normBb2InternalSpecies(f.species);
        if (!fSp) continue;
        const mask = (f.normalMask || 0) | (f.shinyMask || 0);
        for (let b = 0; b < 32; b++) {
          if (mask & (1 << b)) forms.add(fSp + '-' + b);
        }
        if (f.shinyMask) shiny.add(fSp);
      }
    }
    if (s.bag && typeof s.bag === 'object') {
      for (const [k, qty] of Object.entries(s.bag)) {
        if (Number(qty) > 0) items.add(Number(k));
      }
    }
    if (s.extraTmHex) {
      parseHexBitmap(s.extraTmHex, 1024, 128).forEach(id => items.add(id));
    }
    const own = s.ownedSummary || {};
    (own.shinies || []).forEach(x => { const sp = normWireSpecies(x.species); if (sp) shiny.add(sp); });
    (own.forms || []).forEach(x => { const sp = normWireSpecies(x.species); if (sp && x.form > 0) forms.add(sp + '-' + x.form); });
    (own.pcHeldItems || []).forEach(iid => { if (iid > 0) items.add(iid); });
    (s.party || []).forEach(m => {
      const sp = normWireSpecies(m.species);
      if (sp) m.species = sp;
      if (m.heldItem > 0) items.add(m.heldItem);
      if (m.shiny && sp) shiny.add(sp);
      if (m.form > 0 && sp) forms.add(sp + '-' + m.form);
    });
    for (const iid of items) {
      const ms = PF_DATA.megaStones[String(iid)];
      if (ms) forms.add(ms[0] + '-' + ms[1]);
    }

    const trWins = new Set();
    const activeFlags = new Set();
    let grottoVisitedMask = 0;
    const addFlagBit = (fid) => {
      activeFlags.add(fid);
      const trId = trainerIdFromFlag(fid);
      if (trId) trWins.add(trId);
      if (fid >= 2640 && fid <= 2659) grottoVisitedMask |= (1 << (fid - 2640));
    };
    if (s.flags?.standardHex) {
      parseHexBitmap(s.flags.standardHex, 0, 3072).forEach(addFlagBit);
    }
    if (s.flags?.extHex) {
      parseHexBitmap(s.flags.extHex, 0x3000, 1024).forEach(addFlagBit);
    }
    if (s.flags?.regionalHex) {
      parseHexBitmap(s.flags.regionalHex, 0x3400, 3072).forEach(addFlagBit);
    }
    if (s.flags?.regionalExtraHex) {
      parseHexBitmap(s.flags.regionalExtraHex, 0x4400, 512).forEach(addFlagBit);
    }

    // Parse EventWork vars (compact s.vars dict + fallback s.works u16 LE hex arrays)
    const workVars = {};
    const parseWorkHex = (hex, baseId) => {
      if (!hex || typeof hex !== 'string') return;
      const cnt = hex.length >>> 2;
      for (let i = 0; i < cnt; i++) {
        const lo = parseInt(hex.slice(i * 4, i * 4 + 2), 16);
        const hi = parseInt(hex.slice(i * 4 + 2, i * 4 + 4), 16);
        const val = lo | (hi << 8);
        if (val) workVars[baseId + i] = val;
      }
    };
    if (s.works) {
      parseWorkHex(s.works.standardHex, 0x4000);
      parseWorkHex(s.works.extHex, 0x5000);
      parseWorkHex(s.works.regionalHex, 0x5100);
      parseWorkHex(s.works.highHex, 0x5080);
    }
    if (s.vars && typeof s.vars === 'object') {
      for (const [k, v] of Object.entries(s.vars)) {
        workVars[Number(k)] = Number(v);
      }
    }

    // Hidden Grottos (s.grottos.visitedMask + currentGrottoId)
    if (s.grottos && typeof s.grottos === 'object') {
      if (s.grottos.visitedMask != null) grottoVisitedMask |= (Number(s.grottos.visitedMask) >>> 0);
      if (s.grottos.currentGrottoId != null && s.grottos.currentGrottoId >= 0 && s.grottos.currentGrottoId < 20) {
        grottoVisitedMask |= (1 << Number(s.grottos.currentGrottoId));
      }
    }

    // In-Game & Xtransceiver Trades (s.trades)
    const completedTradeIds = new Set();
    if (s.trades && typeof s.trades === 'object') {
      const xm = Number(s.trades.xtransceiverCompletedMask || 0) >>> 0;
      for (let b = 0; b < 24; b++) {
        if (xm & (1 << b)) completedTradeIds.add(b);
      }
      const fm = Number(s.trades.fieldTradedMask || 0) >>> 0;
      const fMap = [[24, 25], [24, 25], [29], [30]];
      for (let b = 0; b < 4; b++) {
        if (fm & (1 << b)) fMap[b].forEach(ti => completedTradeIds.add(ti));
      }
    }

    const boxes = Object.assign({}, PF.boxes);
    if (s.boxesMeta && Array.isArray(s.boxesMeta.names)) {
      s.boxesMeta.names.forEach((bn, bi) => {
        if (!boxes[bi]) boxes[bi] = { name: bn || ('Box ' + (bi + 1)), mons: [] };
        else if (bn) boxes[bi].name = bn;
      });
    }

    _activeBattle = s.activeBattle || s.battle || null;
    applySyncedProfile({
      source: 'livesync',
      trainer: s.trainer?.name || 'Trainer',
      tid: s.trainer?.tid ?? 0,
      sid: s.trainer?.sid ?? 0,
      gender: s.trainer?.gender ?? 0,
      playSeconds: s.trainer?.playSeconds ?? 0,
      difficulty: s.difficulty || null,
      starter: s.starter || null,
      zoneId: s.zoneId != null ? s.zoneId : null,
      season: s.season != null ? s.season : null,
      unovaBadgeMask: s.badges?.unovaMask ?? 0,
      johtoBadgeMask: s.badges?.johtoMask ?? 0,
      firstLeague: !!s.badges?.firstLeague,
      johtoLeague: !!s.badges?.johtoLeague,
      caughtIds: [...caught].sort((a, b) => a - b),
      seenIds: [...seen].sort((a, b) => a - b),
      shinySpeciesIds: [...shiny].sort((a, b) => a - b),
      ownedForms: [...forms],
      ownedItemIds: [...items],
      trainerWins: [...trWins],
      activeFlags: [...activeFlags],
      workVars,
      grottoVisitedMask,
      completedTradeIds: [...completedTradeIds],
      party: s.party || [],
      boxes,
      boxesTotal: s.boxesMeta?.total || 40,
    }, `Synced live 3DS snapshot (${s.trainer?.name || 'Trainer'})`);
    pfUpdateLiveBar();
    if (_activeBattle && _lsAutoFollow) pfScrollToActiveBattle(_activeBattle, false);
  }

  function lsHandleMessage(ev) {
    let msg;
    try { msg = JSON.parse(ev.data); } catch (e) { return; }
    if (!msg || !msg.type) return;
    const sync = PF_DATA.sync || {};
    switch (msg.type) {
      case 'hello':
        lsSetUi('live', `Connected to ${msg.hostname || '3DS'} (${msg.game || 'boundless-b2'}, ${msg.boxCount || 40} PC boxes)`);
        break;
      case 'snapshot':
        lsHandleSnapshot(msg);
        break;
      case 'zone_changed': {
        PF.zoneId = msg.zoneId;
        const vis = new Set(PF.visitedZones || []);
        if (msg.zoneId != null) vis.add(Number(msg.zoneId));
        PF.visitedZones = [...vis];
        const newlyAdded = [], newlyLabels = [];
        pfSyncChapterObjectives(newlyAdded, newlyLabels);
        if (newlyAdded.length) {
          pfCommitTrkUpdates(newlyAdded);
          pfToast(`✓ Objective reached: ${newlyLabels[0]}`, 'ok');
        }
        savePfState();
        pfUpdateLiveBar();
        pfRenderHeaderCard();
        addJournal('📍', `Entered ${pfZoneName(msg.zoneId)}`);
        if (_lsAutoFollow && (document.documentElement.dataset.view || 'guide') === 'guide') pfJumpLiveZone();
        break;
      }
      case 'difficulty_changed':
        PF.difficulty = msg.difficulty;
        if (typeof setDifficulty === 'function') setDifficulty(msg.difficulty);
        savePfState();
        pfRenderHeaderCard();
        addJournal('🎚', `Difficulty changed to ${msg.difficulty}`);
        break;
      case 'starter_chosen': {
        PF.starter = msg.starter;
        if (typeof setStarter === 'function') setStarter(msg.starter);
        const newlyAdded = [], newlyLabels = [];
        pfMarkStarterChosen(msg.starter, newlyAdded, newlyLabels);
        pfSyncChapterObjectives(newlyAdded, newlyLabels);
        if (newlyAdded.length) {
          pfCommitTrkUpdates(newlyAdded);
          pfToast(`🌱 Starter chosen: ${msg.starter} — gift & objective checked!`, 'ok');
        }
        savePfState();
        pfRenderHeaderCard();
        addJournal('🌱', `Starter chosen: ${msg.starter}`);
        break;
      }
      case 'badge_earned': {
        if (msg.unovaMask != null) PF.unovaBadgeMask = msg.unovaMask;
        if (msg.johtoMask != null) PF.johtoBadgeMask = msg.johtoMask;
        const badgeIdx = Math.max(0, Number(msg.badge || 1) - 1);
        const bList = String(msg.region || '').toLowerCase() === 'johto' ? JOHTO_BADGES : UNOVA_BADGES;
        const bName = bList[badgeIdx]?.[0] || ('#' + (msg.badge || ''));
        applySyncedProfile(PF, `Earned ${bName} Badge!`, { silent: true });
        pfToast(`🏅 Earned ${bName} Badge — Gym & chapter milestones checked!`, 'ok');
        break;
      }
      case 'flag_changed': {
        const fid = Number(msg.flagId || 0);
        if (fid > 0 && msg.value) {
          const fls = new Set(PF.activeFlags || []);
          fls.add(fid);
          PF.activeFlags = [...fls];
          const newlyAdded = [], newlyLabels = [];
          pfMarkPairList((sync.flagToTrk || {})[String(fid)], newlyAdded, newlyLabels);
          if (fid >= 2640 && fid <= 2659) {
            const gid = fid - 2640;
            PF.grottoVisitedMask = ((PF.grottoVisitedMask || 0) | (1 << gid)) >>> 0;
            pfMarkPairList((sync.grottoToTrk || {})[String(gid)], newlyAdded, newlyLabels);
          }
          const tid = trainerIdFromFlag(fid);
          if (tid > 0) {
            const tw = new Set(PF.trainerWins || []);
            tw.add(tid);
            PF.trainerWins = [...tw];
            const bInfo = (sync.tidToBoss || {})[String(tid)];
            if (bInfo) {
              pfMarkTrk('boss:' + bInfo[0], bInfo[1], newlyAdded, newlyLabels);
            } else {
              const tk = (typeof window.trkKeyForTid === 'function') ? window.trkKeyForTid(tid) : ('tr:' + tid);
              const trRec = (typeof getTrainers === 'function') ? getTrainers()[String(tid)] : null;
              pfMarkTrk(tk, trRec?.n || ('Trainer #' + tid), newlyAdded, newlyLabels);
            }
            pfMarkPairList((sync.tidToEv || {})[String(tid)], newlyAdded, newlyLabels);
          }
          if (fid === 2400) {
            PF.firstLeague = true;
            pfMarkTrk('boss:iris', 'Champion Iris', newlyAdded, newlyLabels);
          }
          if (fid === 0x352b) {
            PF.johtoLeague = true;
            pfMarkTrk('boss:lance', 'Champion Lance', newlyAdded, newlyLabels);
          }
          pfSyncChapterObjectives(newlyAdded, newlyLabels);
          pfSyncStoryEventsFromProgress(newlyAdded, newlyLabels);
          savePfState();
          if (newlyAdded.length) {
            pfCommitTrkUpdates(newlyAdded);
            pfRenderKpis();
            const lbl = newlyLabels[0] || newlyAdded[0];
            addJournal('✓', `Auto-checked: ${lbl}`);
            pfToast(`✓ Auto-checked: ${lbl}`, 'ok');
          }
        }
        break;
      }
      case 'work_changed':
      case 'var_changed': {
        const vid = Number(msg.varId != null ? msg.varId : (msg.workId || 0));
        const val = Number(msg.value || 0);
        if (vid > 0) {
          PF.workVars = Object.assign({}, PF.workVars || {}, { [vid]: val });
          const newlyAdded = [], newlyLabels = [];
          pfEvalWorkVar(vid, val, newlyAdded, newlyLabels);
          // Xtransceiver Yancy/Curtis counter (0x4189)
          if (vid === 0x4189) {
            const xBase = PF.gender === 1 ? 12 : 0;
            const prev = Number(msg.oldValue != null ? msg.oldValue : 0);
            const doneIdx = val > 0 ? (val - 1) : (prev === 11 ? 11 : -1);
            if (doneIdx >= 0 && doneIdx < 12) {
              const tId = xBase + doneIdx;
              const ts = new Set(PF.completedTradeIds || []);
              ts.add(tId);
              PF.completedTradeIds = [...ts];
              pfMarkPairList((sync.tradeIdToTrk || {})[String(tId)], newlyAdded, newlyLabels);
            }
          }
          savePfState();
          if (newlyAdded.length) {
            pfCommitTrkUpdates(newlyAdded);
            pfRenderKpis();
            const lbl = newlyLabels[0] || newlyAdded[0];
            addJournal('✓', `Auto-checked: ${lbl}`);
            pfToast(`✓ Auto-checked: ${lbl}`, 'ok');
          }
        }
        break;
      }
      case 'grotto_visited': {
        const gid = Number(msg.grottoId);
        const mask = msg.visitedMask != null ? (Number(msg.visitedMask) >>> 0) : ((gid >= 0 && gid < 20) ? (1 << gid) : 0);
        PF.grottoVisitedMask = ((PF.grottoVisitedMask || 0) | mask) >>> 0;
        const newlyAdded = [], newlyLabels = [];
        for (let g = 0; g < 20; g++) {
          if (PF.grottoVisitedMask & (1 << g)) {
            pfMarkPairList((sync.grottoToTrk || {})[String(g)], newlyAdded, newlyLabels);
          }
        }
        savePfState();
        if (newlyAdded.length) {
          pfCommitTrkUpdates(newlyAdded);
          pfRenderKpis();
          const lbl = newlyLabels[0] || `Hidden Grotto #${gid}`;
          addJournal('🌿', `Visited ${lbl} — checked off!`);
          pfToast(`🌿 ${lbl} — checked off!`, 'ok');
        }
        break;
      }
      case 'npc_trade_completed': {
        const tid = Number(msg.tradeId);
        const newlyAdded = [], newlyLabels = [];
        if (Number.isFinite(tid) && tid >= 0) {
          const ts = new Set(PF.completedTradeIds || []);
          ts.add(tid);
          PF.completedTradeIds = [...ts];
          pfMarkPairList((sync.tradeIdToTrk || {})[String(tid)], newlyAdded, newlyLabels);
        }
        const sp = normWireSpecies(msg.species);
        if (sp > 0) {
          const c = new Set(PF.caughtIds || []), sn = new Set(PF.seenIds || []);
          c.add(sp); sn.add(sp);
          PF.caughtIds = [...c].sort((a, b) => a - b);
          PF.seenIds = [...sn].sort((a, b) => a - b);
          const b = DEX_BASE_BY_ID.get(sp);
          if (b && !b.m && !b.nt) pfMarkTrk('mon:' + b.i, b.n, newlyAdded, newlyLabels);
          pfMarkPairList((sync.spToTrk || {})[String(sp)], newlyAdded, newlyLabels);
        }
        savePfState();
        if (newlyAdded.length) {
          pfCommitTrkUpdates(newlyAdded);
          pfRenderKpis();
          const lbl = newlyLabels[0] || `Trade #${tid}`;
          addJournal('⇄', `Completed ${lbl} — checked off!`);
          pfToast(`⇄ ${lbl} — checked off!`, 'ok');
        }
        break;
      }
      case 'script_started': {
        // Optional cutscene/story-event tracking: if zone has a non-trainer story event, highlight/sync gracefully
        if (msg.zoneId != null && PF.zoneId !== msg.zoneId) {
          PF.zoneId = msg.zoneId;
          pfUpdateLiveBar();
        }
        break;
      }
      case 'party_changed':
        PF.party = msg.party || [];
        savePfState();
        pfRenderParty();
        break;
      case 'box_data':
      case 'box_changed':
        if (msg.box != null) {
          PF.boxes[msg.box] = { name: msg.name || ('Box ' + (msg.box + 1)), mons: msg.mons || [] };
          savePfState();
          pfRenderBoxes();
        }
        break;
      case 'battle_start':
        _activeBattle = msg;
        pfUpdateLiveBar();
        if (msg.kind === 'wild' && Array.isArray(msg.opponents)) {
          shOnLiveWildEncounter(msg.opponents);
          pfScrollToActiveBattle(msg, false);
        } else if (msg.kind === 'trainer' && Array.isArray(msg.trainers) && msg.trainers[0]) {
          const tid = msg.trainers[0];
          const bInfo = (sync.tidToBoss || {})[String(tid)];
          const tn = bInfo?.[1] || getTrainers()[String(tid)]?.n || ('Trainer #' + tid);
          addJournal('⚔', `Battle started vs ${tn}`);
          pfScrollToActiveBattle(msg, false);
        }
        break;
      case 'battle_end':
        if (msg.kind === 'trainer' && msg.result === 'win' && Array.isArray(msg.trainers)) {
          const s = new Set(PF.trainerWins || []);
          const newlyAdded = [], newlyLabels = [];
          msg.trainers.forEach(t => {
            if (t > 0) {
              s.add(t);
              const bInfo = (sync.tidToBoss || {})[String(t)];
              if (bInfo) {
                pfMarkTrk('boss:' + bInfo[0], bInfo[1], newlyAdded, newlyLabels);
              } else {
                const tk = (typeof window.trkKeyForTid === 'function') ? window.trkKeyForTid(t) : ('tr:' + t);
                const trRec = (typeof getTrainers === 'function') ? getTrainers()[String(t)] : null;
                pfMarkTrk(tk, trRec?.n || ('Trainer #' + t), newlyAdded, newlyLabels);
              }
              pfMarkPairList((sync.tidToEv || {})[String(t)], newlyAdded, newlyLabels);
            }
          });
          PF.trainerWins = [...s];
          pfSyncChapterObjectives(newlyAdded, newlyLabels);
          savePfState();
          if (newlyAdded.length) {
            pfCommitTrkUpdates(newlyAdded);
            const lbl = newlyLabels[0] || 'Boss';
            addJournal('🏆', `Defeated ${lbl} — checked off!`);
            pfToast(`🏆 Defeated ${lbl} — checked off!`, 'ok');
          }
          pfRenderKpis();
        }
        _activeBattle = null;
        pfUpdateLiveBar();
        break;
      case 'pokemon_caught':
      case 'pokemon_received':
      case 'egg_received':
      case 'egg_hatched': {
        const mon = msg.pokemon || msg;
        const sid = normWireSpecies(mon.species);
        const fmIdx = Number(mon.form || 0);
        const isSh = !!mon.shiny;
        if (sid > 0) {
          const mName = dexLookup(sid, fmIdx)?.n || ('#' + sid);
          if (msg.type === 'egg_received') {
            const newlyAdded = [], newlyLabels = [];
            pfMarkPairList((sync.spToTrk || {})[String(sid)], newlyAdded, newlyLabels);
            if (newlyAdded.length) {
              pfCommitTrkUpdates(newlyAdded);
              pfToast(`🥚 Received ${mName} Egg — checked off!`, 'ok');
            }
            addJournal('🥚', `Received ${mName} Egg`);
            break;
          }
          const c = new Set(PF.caughtIds || []), sn = new Set(PF.seenIds || []), sh = new Set(PF.shinySpeciesIds || []), fm = new Set(PF.ownedForms || []);
          c.add(sid); sn.add(sid);
          if (isSh) sh.add(sid);
          if (fmIdx > 0) fm.add(sid + '-' + fmIdx);
          const verb = msg.type === 'pokemon_caught' ? 'Caught' : msg.type === 'egg_hatched' ? 'Hatched' : 'Received';
          applySyncedProfile({
            caughtIds: [...c].sort((a, b) => a - b),
            seenIds: [...sn].sort((a, b) => a - b),
            shinySpeciesIds: [...sh].sort((a, b) => a - b),
            ownedForms: [...fm],
          }, `${isSh ? '✨ SHINY ' : ''}${verb} ${mName}${mon.level ? ' (Lv ' + mon.level + ')' : ''}`, { silent: true });
          pfToast(`${isSh ? '✨ SHINY ' : '🎯 '}${verb} ${mName} — Pokédex updated!`, 'ok');
          if (isSh) shOnLiveShinyCaught(sid);
        }
        break;
      }
      case 'pokemon_evolved': {
        const toSp = normWireSpecies(msg.toSpecies);
        const fromSp = normWireSpecies(msg.fromSpecies);
        if (toSp) {
          const c = new Set(PF.caughtIds || []), sn = new Set(PF.seenIds || []);
          c.add(toSp); sn.add(toSp);
          const toNm = dexLookup(toSp, 0)?.n || ('#' + toSp);
          applySyncedProfile({ caughtIds: [...c], seenIds: [...sn] },
            `Evolved ${dexLookup(fromSp, 0)?.n || ''} → ${toNm}`, { silent: true });
          pfToast(`🧬 Evolved into ${toNm} — Pokédex updated!`, 'ok');
        }
        break;
      }
      case 'item_obtained':
        if (msg.itemId > 0) {
          const its = new Set(PF.ownedItemIds || []);
          its.add(msg.itemId);
          PF.ownedItemIds = [...its];
          const ms = PF_DATA.megaStones[String(msg.itemId)];
          if (ms) {
            const fm = new Set(PF.ownedForms || []);
            fm.add(ms[0] + '-' + ms[1]);
            PF.ownedForms = [...fm];
          }
          const newlyAdded = [], newlyLabels = [];
          pfMarkPairList((sync.itemToTrk || {})[String(msg.itemId)], newlyAdded, newlyLabels);
          const zId = msg.zoneId != null ? msg.zoneId : PF.zoneId;
          if (zId != null) {
            const zPairs = (sync.zoneItemToTrk || {})[zId + ':' + msg.itemId] || [];
            // Check first unchecked mp: pin for this (zone, item), plus all linked ki: entries in this zone
            let checkedMp = false;
            for (const pair of zPairs) {
              if (!pair || !pair[0] || TRK[pair[0]]) continue;
              if (pair[0].startsWith('mp:')) {
                if (!checkedMp) {
                  pfMarkTrk(pair[0], pair[1], newlyAdded, newlyLabels);
                  checkedMp = true;
                }
              } else {
                pfMarkTrk(pair[0], pair[1], newlyAdded, newlyLabels);
              }
            }
          }
          const inm = PF_DATA.itemsById[String(msg.itemId)]?.[0] || ('Item #' + msg.itemId);
          if (newlyAdded.length) {
            pfCommitTrkUpdates(newlyAdded);
            pfToast(`🎒 Picked up ${inm} — checked off!`, 'ok');
          }
          savePfState();
          pfRenderAll();
          addJournal('🎒', `Obtained ${inm}${msg.delta > 1 ? ' ×' + msg.delta : ''}`);
        }
        break;
      case 'world_state_changed':
        if (msg.season != null) {
          const nextS = Number(msg.season);
          if (Number.isFinite(nextS) && nextS >= 0 && nextS <= 3) {
            const changed = PF.season !== nextS;
            PF.season = nextS;
            savePfState();
            if (typeof window.setGuideSeason === 'function') window.setGuideSeason(nextS);
            pfRenderZoneRecs();
            pfUpdateLiveBar();
            pfRenderHeaderCard();
            if (changed) {
              const sLbl = SEASON_LABELS[nextS] || ('Season ' + nextS);
              addJournal(sLbl.split(' ')[0], `Season switched to ${sLbl.split(' ').slice(1).join(' ')}`);
              pfToast(`${sLbl} — seasonal encounters & teams updated`, 'ok');
            }
          }
        }
        break;
      case 'save_loaded':
        addJournal('💾', '3DS save loaded — refreshing snapshot');
        break;
    }
  }

  function lsConnect(hostOverride) {
    if (hostOverride) {
      _wsHost = hostOverride;
      const inp = document.getElementById('ls-host-input');
      if (inp) inp.value = hostOverride.replace(/^wss?:\/\//i, '').replace(/\/ws$/i, '');
    } else {
      _wsHost = (document.getElementById('ls-host-input')?.value || 'pokebw.local:8765').trim();
    }
    try { localStorage.setItem(LS_HOST_KEY, _wsHost); } catch (e) {}
    _wsIntentional = false;
    if (_wsRetryTimer) { clearTimeout(_wsRetryTimer); _wsRetryTimer = null; }
    if (_ws) { try { _ws.close(); } catch (e) {} _ws = null; }
    const url = lsWsUrl();
    lsSetUi('connecting', 'Connecting to ' + url + '…');
    try {
      _ws = new WebSocket(url);
    } catch (e) {
      lsSetUi('error', 'WebSocket blocked or invalid URL (' + e.message + '). Note: open guide over http:// or file:// for LAN ws://.');
      return;
    }
    _ws.onopen = () => {
      _wsRetryMs = 1500;
      lsSetUi('live', 'Connected to ' + url);
      try { _ws.send(JSON.stringify({ type: 'request_snapshot' })); } catch (e) {}
      if (typeof ucDiscoverFromLiveSync === 'function') ucDiscoverFromLiveSync();
    };
    _ws.onmessage = lsHandleMessage;
    _ws.onerror = () => {
      if (!_wsIntentional) lsSetUi('error', 'Could not reach ' + url + '. Make sure C-Gear is ON and both devices are on the same Wi-Fi.');
    };
    _ws.onclose = () => {
      _ws = null;
      _activeBattle = null;
      pfUpdateLiveBar();
      if (_wsIntentional) {
        lsSetUi('off', 'Disconnected.');
      } else {
        lsSetUi('error', `Connection closed — retrying in ${Math.round(_wsRetryMs / 1000)}s…`);
        _wsRetryTimer = setTimeout(() => lsConnect(_wsHost), _wsRetryMs);
        _wsRetryMs = Math.min(12000, Math.round(_wsRetryMs * 1.5));
      }
    };
  }

  window.lsToggleConnect = function() {
    if (_ws || _wsRetryTimer) {
      _wsIntentional = true;
      if (_wsRetryTimer) { clearTimeout(_wsRetryTimer); _wsRetryTimer = null; }
      if (_ws) { try { _ws.close(); } catch (e) {} _ws = null; }
      _activeBattle = null;
      pfUpdateLiveBar();
      lsSetUi('off', 'Disconnected.');
    } else {
      lsConnect();
    }
  };
  window.lsRequestSnapshot = function() {
    if (_ws && _ws.readyState === 1) _ws.send(JSON.stringify({ type: 'request_snapshot' }));
  };
  window.lsFetchBoxes = function() {
    if (_ws && _ws.readyState === 1) {
      _ws.send(JSON.stringify({ type: 'get_boxes' }));
      addJournal('📦', 'Requested all 40 PC boxes from 3DS…');
    }
  };
  window.lsDownload3dsSave = async function() {
    try {
      const res = await fetch(lsHttpBase() + '/api/v1/save');
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const buf = new Uint8Array(await res.arrayBuffer());
      _lastRawSaveBytes = buf;
      await pfSaveBackupBytes(buf, (PF.trainer || '3DS') + '_livesync.sav');
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([buf], { type: 'application/octet-stream' }));
      a.download = `boundless-b2-${(PF.trainer || 'trainer').replace(/[^a-z0-9_-]/gi, '')}-${new Date().toISOString().slice(0, 10)}.sav`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
      addJournal('💾', 'Downloaded wireless 3DS .sav backup & archived to Backup Vault');
    } catch (e) {
      lsSetUi('live', 'Save download failed: ' + e.message);
    }
  };

  // =========================================================================
  // 3b. 3DS LiveSync QR Code Scanner (Live Camera + iOS HTTP Photo Capture)
  // =========================================================================
  let _qrStream = null, _qrRaf = null, _qrFacing = 'environment', _qrActive = false, _qrCanvas = null, _qrCtx = null, _qrDetector = null;

  function lsParseQrPayload(raw) {
    const txt = String(raw || '').trim();
    if (!txt) return '';
    // 1. JSON payload: {"host":...} / {"ws":...} / {"url":...}
    if (txt.startsWith('{') && txt.endsWith('}')) {
      try {
        const obj = JSON.parse(txt);
        const cand = obj.ws || obj.url || obj.livesync || obj.host || obj.ip || '';
        if (cand) return lsParseQrPayload(String(cand));
      } catch (_) {}
    }
    // 2. Full URL (http/https/ws/wss) — check query/hash params first (e.g. ?livesync=192.168.1.42:8765), else host[:port]
    if (/^(?:https?|wss?):\/\//i.test(txt)) {
      try {
        const u = new URL(txt);
        const qp = u.searchParams.get('livesync') || u.searchParams.get('sync') || u.searchParams.get('host');
        if (qp) return lsParseQrPayload(qp);
        const hm = (u.hash || '').match(/(?:livesync|sync|host)=([^&]+)/i);
        if (hm) return lsParseQrPayload(decodeURIComponent(hm[1]));
        if (/^wss:/i.test(txt)) return txt;
        if (u.host) return u.port ? u.host : (u.hostname + ':8765');
      } catch (_) {}
    }
    // 3. Bare host/IP[:port][/path]
    const bare = txt.replace(/\/.*$/, '').trim();
    if (/^[a-z0-9.-]+:\d{2,5}$/i.test(bare)) return bare;
    if (/^(?:\d{1,3}\.){3}\d{1,3}$/.test(bare) || /^[a-z0-9-]+\.local$/i.test(bare)) return bare + ':8765';
    return '';
  }

  function lsQrSetStatus(msg, cls) {
    const el = document.getElementById('ls-qr-status');
    if (!el) return;
    el.className = 'qr-status' + (cls ? (' ' + cls) : '');
    el.textContent = msg;
  }

  function lsQrStopCamera() {
    _qrActive = false;
    if (_qrRaf) { clearTimeout(_qrRaf); _qrRaf = null; }
    if (_qrStream) {
      try { _qrStream.getTracks().forEach(t => t.stop()); } catch (_) {}
      _qrStream = null;
    }
    const vid = document.getElementById('ls-qr-video');
    if (vid) { try { vid.pause(); } catch (_) {} vid.srcObject = null; }
    const wrap = document.getElementById('ls-qr-video-wrap');
    const bar = document.getElementById('ls-qr-cam-bar');
    if (wrap) wrap.hidden = true;
    if (bar) bar.hidden = true;
  }

  function lsQrOnDecoded(rawText) {
    const host = lsParseQrPayload(rawText);
    if (!host) {
      lsQrSetStatus('Scanned QR did not contain a 3DS LiveSync address: "' + String(rawText).slice(0, 64) + '"', 'is-err');
      return false;
    }
    lsQrSetStatus('Found 3DS LiveSync host: ' + host + ' — connecting…', 'is-ok');
    lsCloseQrScanner();
    lsConnect(host);
    if (typeof showGuideToast === 'function') {
      showGuideToast('📡 QR scanned — connecting to ' + host);
    }
    return true;
  }

  function lsDecodeCanvas(canvas, ctx) {
    if (typeof window.jsQR !== 'function') return '';
    const w = canvas.width, h = canvas.height;
    if (!w || !h) return '';
    const imgData = ctx.getImageData(0, 0, w, h);
    const hit = window.jsQR(imgData.data, w, h, { inversionAttempts: 'attemptBoth' });
    return hit && hit.data ? hit.data : '';
  }

  async function lsDecodeQrBitmap(src, srcW, srcH) {
    // 1. Hardware BarcodeDetector if available
    if ('BarcodeDetector' in window) {
      try {
        if (!_qrDetector) _qrDetector = new window.BarcodeDetector({ formats: ['qr_code'] });
        const dets = await _qrDetector.detect(src);
        if (dets && dets.length && dets[0].rawValue) return dets[0].rawValue;
      } catch (_) {}
    }
    if (!_qrCanvas) { _qrCanvas = document.createElement('canvas'); _qrCtx = _qrCanvas.getContext('2d', { willReadFrequently: true }); }
    // 2. Multi-scale + center-crop passes via embedded jsQR (handles 12 MP phone photos & small 3DS screens!)
    const attempts = [
      { sx: 0, sy: 0, sw: srcW, sh: srcH, maxDim: 960 },
      { sx: Math.round(srcW * 0.16), sy: Math.round(srcH * 0.16), sw: Math.round(srcW * 0.68), sh: Math.round(srcH * 0.68), maxDim: 960 },
      { sx: 0, sy: 0, sw: srcW, sh: srcH, maxDim: 1600 },
    ];
    for (const a of attempts) {
      if (a.sw < 32 || a.sh < 32) continue;
      const scale = Math.min(1, a.maxDim / Math.max(a.sw, a.sh));
      const dw = Math.max(32, Math.round(a.sw * scale));
      const dh = Math.max(32, Math.round(a.sh * scale));
      _qrCanvas.width = dw;
      _qrCanvas.height = dh;
      _qrCtx.drawImage(src, a.sx, a.sy, a.sw, a.sh, 0, 0, dw, dh);
      const raw = lsDecodeCanvas(_qrCanvas, _qrCtx);
      if (raw) return raw;
    }
    return '';
  }

  async function lsDecodeQrImageFile(file) {
    if (!file) return '';
    if (typeof createImageBitmap === 'function') {
      try {
        const bmp = await createImageBitmap(file);
        try {
          const out = await lsDecodeQrBitmap(bmp, bmp.width, bmp.height);
          if (out) return out;
        } finally {
          if (typeof bmp.close === 'function') bmp.close();
        }
      } catch (_) {}
    }
    return await new Promise(resolve => {
      const url = URL.createObjectURL(file);
      const img = new Image();
      img.onload = async () => {
        try {
          resolve(await lsDecodeQrBitmap(img, img.naturalWidth || img.width, img.naturalHeight || img.height));
        } catch (_) {
          resolve('');
        } finally {
          URL.revokeObjectURL(url);
        }
      };
      img.onerror = () => { URL.revokeObjectURL(url); resolve(''); };
      img.src = url;
    });
  }

  async function lsQrTick() {
    if (!_qrActive) return;
    const vid = document.getElementById('ls-qr-video');
    if (vid && vid.readyState >= 2 && vid.videoWidth > 0) {
      try {
        if ('BarcodeDetector' in window) {
          if (!_qrDetector) _qrDetector = new window.BarcodeDetector({ formats: ['qr_code'] });
          const dets = await _qrDetector.detect(vid);
          if (dets && dets.length && dets[0].rawValue && lsQrOnDecoded(dets[0].rawValue)) return;
        }
        if (!_qrCanvas) { _qrCanvas = document.createElement('canvas'); _qrCtx = _qrCanvas.getContext('2d', { willReadFrequently: true }); }
        const scale = Math.min(1, 640 / Math.max(vid.videoWidth, vid.videoHeight));
        const dw = Math.max(64, Math.round(vid.videoWidth * scale));
        const dh = Math.max(64, Math.round(vid.videoHeight * scale));
        _qrCanvas.width = dw;
        _qrCanvas.height = dh;
        _qrCtx.drawImage(vid, 0, 0, dw, dh);
        const raw = lsDecodeCanvas(_qrCanvas, _qrCtx);
        if (raw && lsQrOnDecoded(raw)) return;
      } catch (_) {}
    }
    if (_qrActive) _qrRaf = setTimeout(lsQrTick, 150);
  }

  async function lsQrStartCamera() {
    lsQrStopCamera();
    if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') {
      lsQrSetStatus('Live viewfinder requires HTTPS/localhost. Tap "📸 Snap QR Photo" below to open your phone camera directly and scan the 3DS QR code.');
      return;
    }
    lsQrSetStatus('Starting camera…');
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: _qrFacing }, width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: false,
      });
      _qrStream = stream;
      const vid = document.getElementById('ls-qr-video');
      const wrap = document.getElementById('ls-qr-video-wrap');
      const bar = document.getElementById('ls-qr-cam-bar');
      if (vid) {
        vid.srcObject = stream;
        await vid.play();
      }
      if (wrap) wrap.hidden = false;
      if (bar) bar.hidden = false;
      _qrActive = true;
      lsQrSetStatus('Point at the 3DS C-Gear ONLINE QR code — scanning automatically…');
      lsQrTick();
    } catch (e) {
      lsQrStopCamera();
      lsQrSetStatus('Camera unavailable (' + (e && e.name ? e.name : 'blocked') + '). Tap "📸 Snap QR Photo" or "🖼 Pick QR Image" below instead.', 'is-err');
    }
  }

  window.lsOpenQrScanner = function() {
    const modal = document.getElementById('ls-qr-modal');
    if (!modal) return;
    modal.hidden = false;
    lsQrStartCamera();
  };

  window.lsCloseQrScanner = function() {
    lsQrStopCamera();
    const modal = document.getElementById('ls-qr-modal');
    if (modal) modal.hidden = true;
  };

  window.lsQrSwitchCamera = function() {
    _qrFacing = (_qrFacing === 'environment') ? 'user' : 'environment';
    lsQrStartCamera();
  };

  window.lsHandleQrFile = async function(input) {
    const file = input && input.files && input.files[0];
    if (input) input.value = '';
    if (!file) return;
    lsQrSetStatus('Decoding QR code from photo…');
    try {
      const raw = await lsDecodeQrImageFile(file);
      if (!raw) {
        lsQrSetStatus('No QR code detected in that photo. Try moving closer so the 3DS QR fills the frame and avoid glare.', 'is-err');
        return;
      }
      lsQrOnDecoded(raw);
    } catch (e) {
      lsQrSetStatus('Failed to read image: ' + (e && e.message ? e.message : String(e)), 'is-err');
    }
  };

  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') {
      const modal = document.getElementById('ls-qr-modal');
      if (modal && !modal.hidden) lsCloseQrScanner();
      const pm = document.getElementById('uc-profile-modal');
      if (pm && !pm.hidden) ucCloseProfileModal();
    }
  });
  ['uc-profile-modal', 'ls-qr-modal'].forEach(id => {
    const dlg = document.getElementById(id);
    if (!dlg) return;
    const guardQrScroll = (e) => {
      if (dlg.hidden) return;
      if (e.target && e.target.closest && e.target.closest('.qr-modal-hdr')) {
        if (e.cancelable) e.preventDefault();
        return;
      }
      const body = e.target && e.target.closest && e.target.closest('.qr-modal-body');
      if (!body || body.scrollHeight <= body.clientHeight + 1) {
        if (e.cancelable) e.preventDefault();
      }
    };
    dlg.addEventListener('wheel', guardQrScroll, { passive: false });
    dlg.addEventListener('touchmove', guardQrScroll, { passive: false });
  });

  // =========================================================================
  // 3c. Unova Connect Cloud Client (Leaderboards, Cloud Saves, Gifts, GTS)
  // =========================================================================
  const UC_STORE_KEY = 'bb2_redux_unova_connect_v1';
  const UC_DEFAULT_URL = 'https://unova-link.arcanus-studio.workers.dev';
  let UC = (() => {
    const def = { baseUrl: UC_DEFAULT_URL, backupToken: '', profileId: '', profileToken: '' };
    try {
      const saved = JSON.parse(localStorage.getItem(UC_STORE_KEY) || '{}');
      return Object.assign(def, saved || {});
    } catch (_) { return def; }
  })();
  let _ucSubTab = 'lb', _ucLoaded = { lb: false, saves: false, gifts: false, gts: false };
  let _ucGiftFilter = 'all', _ucGiftsCache = [], _ucGtsCache = [];

  function ucSaveCfg() {
    try { localStorage.setItem(UC_STORE_KEY, JSON.stringify(UC)); } catch (_) {}
    ucSyncCfgUi();
  }
  function ucBase() {
    return (UC.baseUrl || UC_DEFAULT_URL).trim().replace(/\/+$/, '');
  }
  function ucSyncCfgUi() {
    const lbl = document.getElementById('uc-relay-lbl');
    if (lbl) lbl.textContent = ucBase().replace(/^https?:\/\//i, '');
    const uIn = document.getElementById('uc-url-input');
    if (uIn && document.activeElement !== uIn) uIn.value = ucBase();
    const tp = document.getElementById('uc-cs-tok-pill');
    if (tp) {
      tp.className = 'pf-pill ' + (UC.backupToken ? 'is-ok' : '');
      tp.textContent = UC.backupToken ? ('🔑 Key ' + UC.backupToken.slice(0, 6) + '…') : 'No Sync Key Yet';
    }
  }
  async function ucFetch(path, opts) {
    const res = await fetch(ucBase() + path, opts || {});
    const txt = await res.text();
    let data = {};
    try { data = txt ? JSON.parse(txt) : {}; } catch (_) { data = { raw: txt }; }
    if (!res.ok || data.ok === false) {
      throw new Error(data.error || ('HTTP ' + res.status));
    }
    return data;
  }
  function ucBytesToB64(bytes) {
    let bin = '';
    const chunk = 0x8000;
    for (let i = 0; i < bytes.length; i += chunk) {
      bin += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
    }
    return btoa(bin);
  }
  function ucB64ToBytes(b64) {
    const bin = atob(b64);
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }
  function ucMonSpr(speciesId, formIdx, shiny) {
    const p = dexLookup(speciesId, formIdx || 0);
    if (!p) return '';
    return (shiny && typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || MON_IMG[p.s] || '';
  }
  function ucTimeAgo(ms) {
    if (!ms) return '';
    const diff = Math.max(0, Math.floor((Date.now() - ms) / 1000));
    if (diff < 60) return 'just now';
    if (diff < 3600) return Math.floor(diff / 60) + 'm ago';
    if (diff < 86400) return Math.floor(diff / 3600) + 'h ago';
    return Math.floor(diff / 86400) + 'd ago';
  }
  function ucFmtPlayTime(sec) {
    if (!sec) return '0h';
    const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60);
    return `${h}h ${String(m).padStart(2, '0')}m`;
  }

  async function ucDiscoverFromLiveSync() {
    try {
      const res = await fetch(lsHttpBase() + '/api/v1/cloud/relay');
      if (!res.ok) return;
      const d = await res.json();
      if (d && d.httpUrl && /^https?:\/\//i.test(d.httpUrl) && d.httpUrl.replace(/\/+$/, '') !== ucBase()) {
        UC.baseUrl = d.httpUrl.replace(/\/+$/, '');
        ucSaveCfg();
      }
    } catch (_) {}
  }

  async function ucCheckHealth() {
    const pill = document.getElementById('uc-health-pill');
    const hero = document.getElementById('uc-hero');
    const t0 = performance.now();
    try {
      const d = await ucFetch('/health');
      const ms = Math.max(1, Math.round(performance.now() - t0));
      if (pill) { pill.className = 'pf-pill is-ok'; pill.textContent = `● Online · ${ms}ms`; }
      if (hero) hero.classList.add('is-online');
      return d;
    } catch (e) {
      if (pill) { pill.className = 'pf-pill is-err'; pill.textContent = 'Offline'; }
      if (hero) hero.classList.remove('is-online');
      return null;
    }
  }

  window.ucToggleSettings = function() {
    const box = document.getElementById('uc-cfg-box');
    if (box) box.hidden = !box.hidden;
    ucSyncCfgUi();
  };
  window.ucSaveUrl = function() {
    const inp = document.getElementById('uc-url-input');
    const v = (inp?.value || '').trim().replace(/\/+$/, '');
    if (!v || !/^https?:\/\//i.test(v)) {
      if (typeof showGuideToast === 'function') showGuideToast('Enter a valid https:// or http:// Unova Connect URL');
      return;
    }
    UC.baseUrl = v;
    ucSaveCfg();
    _ucLoaded = { lb: false, saves: false, gifts: false, gts: false };
    ucCheckHealth();
    ucRefreshActive();
    if (typeof showGuideToast === 'function') showGuideToast('🌐 Unova Connect server updated');
  };
  window.ucCopySyncKey = async function() {
    if (!UC.backupToken && !UC.profileToken) {
      if (typeof showGuideToast === 'function') showGuideToast('Upload a Cloud Save or Publish your Profile first to generate a Sync Key');
      return;
    }
    const key = 'UC1:' + btoa(JSON.stringify({ b: UC.backupToken || '', p: UC.profileId || '', t: UC.profileToken || '' }));
    try {
      await navigator.clipboard.writeText(key);
      if (typeof showGuideToast === 'function') showGuideToast('📋 Sync Key copied to clipboard!');
    } catch (_) {
      const inp = document.getElementById('uc-synckey-input');
      if (inp) { inp.value = key; inp.select(); }
      if (typeof showGuideToast === 'function') showGuideToast('Sync Key placed in box — copy it from there');
    }
  };
  window.ucApplySyncKey = function() {
    const inp = document.getElementById('uc-synckey-input');
    const raw = (inp?.value || '').trim();
    if (!raw) return;
    try {
      if (raw.startsWith('UC1:')) {
        const obj = JSON.parse(atob(raw.slice(4)));
        if (obj.b) UC.backupToken = String(obj.b);
        if (obj.p) UC.profileId = String(obj.p);
        if (obj.t) UC.profileToken = String(obj.t);
      } else {
        UC.backupToken = raw;
      }
      ucSaveCfg();
      if (inp) inp.value = '';
      if (typeof showGuideToast === 'function') showGuideToast('🔑 Sync Key linked! Loading your Cloud Saves…');
      ucLoadCloudSaves();
    } catch (_) {
      if (typeof showGuideToast === 'function') showGuideToast('Invalid Sync Key format');
    }
  };

  window.ucSetSubTab = function(tab) {
    _ucSubTab = tab;
    let act = null;
    document.querySelectorAll('.uc-stab').forEach(b => {
      const on = b.dataset.uctab === tab;
      b.classList.toggle('active', on);
      if (on) act = b;
    });
    if (act && window.innerWidth <= 720 && typeof act.scrollIntoView === 'function') {
      try { act.scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' }); } catch (_) {}
    }
    document.querySelectorAll('.uc-pane').forEach(p => p.classList.toggle('active', p.dataset.ucpane === tab));
    if (tab === 'lb') ucLoadLeaderboard();
    else if (tab === 'saves') ucLoadCloudSaves();
    else if (tab === 'gifts') ucLoadGifts();
    else if (tab === 'gts') ucLoadGts();
  };
  window.ucRefreshActive = function() {
    ucCheckHealth();
    if (_ucSubTab === 'lb') ucLoadLeaderboard();
    else if (_ucSubTab === 'saves') ucLoadCloudSaves();
    else if (_ucSubTab === 'gifts') ucLoadGifts();
    else if (_ucSubTab === 'gts') ucLoadGts();
  };

  // --- 1. Leaderboards & Profiles ---
  function ucBuildLocalProfilePayload() {
    const caught = pfEffectiveCaught();
    const uB = popcount(PF.unovaBadgeMask || 0);
    const jB = popcount(PF.johtoBadgeMask || 0);
    const shinies = new Set([...(PF.shinyIds || []), ...(PF.party || []).filter(m => m.shiny).map(m => m.species), ...(PF.boxes || []).flat().filter(m => m && m.shiny).map(m => m.species)]);
    const altOwned = new Set(PF.ownedForms || []);
    const legCnt = (PF_DATA.special?.legend || []).filter(id => caught.has(id)).length;
    const zonesDone = (PF_DATA.zoneDex || []).filter(z => z[3].length > 0 && z[3].every(id => caught.has(id))).length;
    const team = pfActiveParty().slice(0, 6).map(m => ({
      species: m.species, form: m.form || 0, shiny: !!m.shiny, level: m.level || 50
    }));
    const diff = PF.difficulty || document.documentElement.getAttribute('data-diff') || 'normal';
    const diffCap = diff.charAt(0).toUpperCase() + diff.slice(1);
    const starter = PF.starter || (typeof localStorage !== 'undefined' && localStorage.getItem('bb2_starter')) || '';
    const starterCap = starter ? (starter.charAt(0).toUpperCase() + starter.slice(1)) : '';
    const defId = UC.profileId || (PF.tid != null ? `tid-${PF.tid}-${PF.sid || 0}` : '');
    return {
      id: defId || undefined,
      game: 'boundless-b2',
      public: true,
      profile: {
        trainerName: PF.trainer || 'Boundless Trainer',
        trainerId: PF.tid || 0,
        badges: uB + jB,
        unovaBadges: uB,
        johtoBadges: jB,
        dexCaught: caught.size,
        dexSeen: Math.max(caught.size, (PF.seenIds || []).length),
        shinies: shinies.size,
        altForms: altOwned.size,
        legendaries: legCnt,
        trainersDefeated: (PF.trainerWins || []).length,
        itemsCollected: (PF.bagItems || []).length,
        zonesCompleted: zonesDone,
        playTimeSeconds: PF.playSeconds || 0,
        difficulty: diffCap,
        starter: starterCap,
        team: team,
      }
    };
  }

  window.ucLoadLeaderboard = async function() {
    const listEl = document.getElementById('uc-lb-list');
    if (!listEl) return;
    const sort = document.getElementById('uc-lb-sort')?.value || 'dexCaught';
    const game = document.getElementById('uc-lb-game')?.value || 'boundless-b2';
    listEl.innerHTML = '<div class="uc-empty">Loading leaderboard…</div>';
    try {
      const d = await ucFetch(`/api/v1/leaderboards?game=${encodeURIComponent(game)}&sort=${encodeURIComponent(sort)}&limit=50`);
      _ucLoaded.lb = true;
      const entries = d.entries || [];
      if (!entries.length) {
        listEl.innerHTML = '<div class="uc-empty">No profiles published yet for this board. Tap <b>☁ Publish My Profile</b> above to claim #1!</div>';
        return;
      }
      const sortMeta = {
        dexCaught: e => [e.dexCaught || 0, 'Dex Caught'],
        shinies: e => [e.shinies || 0, 'Shinies'],
        badges: e => [`${e.badges || 0}/16`, 'Badges'],
        altForms: e => [e.altForms || 0, 'Alt Forms'],
        legendaries: e => [e.legendaries || 0, 'Legends'],
        trainers: e => [e.trainersDefeated || 0, 'Trainers'],
        items: e => [e.itemsCollected || 0, 'Items'],
        zones: e => [e.zonesCompleted || 0, 'Zones'],
        playTime: e => [ucFmtPlayTime(e.playTimeSeconds), 'Play Time'],
        recent: e => [ucTimeAgo(e.updatedMs), 'Updated'],
      };
      const metricFn = sortMeta[sort] || sortMeta.dexCaught;
      listEl.innerHTML = entries.map(e => {
        const rk = e.rank || 0;
        const rkCls = rk === 1 ? 'r1' : rk === 2 ? 'r2' : rk === 3 ? 'r3' : '';
        const rkTxt = rk === 1 ? '🥇' : rk === 2 ? '🥈' : rk === 3 ? '🥉' : ('#' + rk);
        const [val, lbl] = metricFn(e);
        const isMe = UC.profileId && e.id === UC.profileId;
        const teamHtml = (e.team || []).slice(0, 6).map(m => {
          const sp = dexLookup(m.species, m.form || 0);
          const spr = ucMonSpr(m.species, m.form || 0, m.shiny);
          return spr ? `<img src="${spr}" alt="${esc(sp?.n || '')}" title="${esc((m.shiny ? '✨ ' : '') + (sp?.n || '') + ' Lv ' + (m.level || '?'))}">` : '';
        }).join('');
        return `<div class="uc-lb-row${isMe ? ' is-me' : ''}" onclick="ucInspectProfile('${esc(e.id)}')">` +
          `<div class="uc-rank ${rkCls}">${rkTxt}</div>` +
          `<div class="uc-lb-main">` +
          `<div class="uc-lb-nm">${esc(e.trainerName || 'Trainer')}${isMe ? ' <span class="pf-pill is-ok">You</span>' : ''}${e.difficulty ? ` <span class="pf-pill">${esc(e.difficulty)}</span>` : ''}${e.starter ? ` <span class="pf-pill">${esc(e.starter)}</span>` : ''}</div>` +
          `<div class="uc-lb-meta">🏅 ${e.badges || 0}/16 · 📖 ${e.dexCaught || 0} Dex · ✨ ${e.shinies || 0} Shiny · ⏱ ${ucFmtPlayTime(e.playTimeSeconds)}${e.updatedMs ? (' · ' + ucTimeAgo(e.updatedMs)) : ''}</div>` +
          `</div>` +
          (teamHtml ? `<div class="uc-lb-team">${teamHtml}</div>` : '') +
          `<div class="uc-lb-score"><b>${esc(String(val))}</b><span>${esc(lbl)}</span></div>` +
          `</div>`;
      }).join('');
    } catch (e) {
      listEl.innerHTML = `<div class="uc-empty">Could not load leaderboards: ${esc(e.message)}</div>`;
    }
  };

  window.ucPublishProfile = async function() {
    const btn = document.getElementById('uc-pub-btn');
    if (btn) { btn.disabled = true; btn.textContent = 'Publishing…'; }
    try {
      const payload = ucBuildLocalProfilePayload();
      const hdrs = { 'Content-Type': 'application/json' };
      if (UC.profileToken) hdrs['X-Profile-Token'] = UC.profileToken;
      const d = await ucFetch('/api/v1/profile/publish', { method: 'POST', headers: hdrs, body: JSON.stringify(payload) });
      if (d.id) UC.profileId = d.id;
      if (d.token) UC.profileToken = d.token;
      ucSaveCfg();
      if (typeof showGuideToast === 'function') showGuideToast('🏆 Profile published to Unova Connect!');
      await ucLoadLeaderboard();
    } catch (e) {
      if (typeof showGuideToast === 'function') showGuideToast('Publish failed: ' + e.message);
    } finally {
      if (btn) { btn.disabled = false; btn.textContent = '☁ Publish My Profile'; }
    }
  };

  window.ucInspectProfile = async function(id) {
    const modal = document.getElementById('uc-profile-modal');
    const body = document.getElementById('uc-pm-body');
    const ttl = document.getElementById('uc-pm-title');
    if (!modal || !body) return;
    modal.hidden = false;
    body.innerHTML = '<div class="uc-empty">Loading profile…</div>';
    try {
      const d = await ucFetch('/api/v1/profile/' + encodeURIComponent(id));
      const pr = d.profile || {};
      if (ttl) ttl.textContent = '👤 ' + (pr.trainerName || d.id);
      const team = (pr.team || pr.party || []).slice(0, 6);
      const teamHtml = team.map(m => {
        const p = dexLookup(m.species, m.form || 0);
        const spr = ucMonSpr(m.species, m.form || 0, m.shiny);
        if (!p) return '';
        return `<div class="uc-gts-side" style="cursor:pointer" data-dex="${p.i}" onclick="ucCloseProfileModal()">` +
          `<img src="${spr}" alt="${esc(p.n)}">` +
          `<div style="min-width:0"><div style="font-weight:900;font-size:12.5px">${m.shiny ? '✨ ' : ''}${esc(p.n)}</div>` +
          `<div class="pf-muted" style="font-size:11px">Lv ${m.level || '?'}</div></div></div>`;
      }).join('');
      body.innerHTML =
        `<div class="pf-row" style="margin-bottom:10px">` +
        `<span class="pf-pill is-ok">${esc(d.game || 'boundless-b2')}</span>` +
        (pr.difficulty ? `<span class="pf-pill">${esc(pr.difficulty)}</span>` : '') +
        (pr.starter ? `<span class="pf-pill">Starter: ${esc(pr.starter)}</span>` : '') +
        (pr.trainerId ? `<span class="pf-pill">TID ${String(pr.trainerId).padStart(5, '0')}</span>` : '') +
        `</div>` +
        `<div class="pf-grid-4" style="grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-bottom:10px">` +
        `<div class="pf-kpi"><div class="pf-kpi-lbl">Pokédex Caught</div><div class="pf-kpi-val">${pr.dexCaught || 0}</div><div class="pf-kpi-sub">${pr.dexSeen || 0} seen · ${pr.altForms || 0} alt forms</div></div>` +
        `<div class="pf-kpi"><div class="pf-kpi-lbl">Gym Badges</div><div class="pf-kpi-val">${pr.badges || 0} / 16</div><div class="pf-kpi-sub">${pr.unovaBadges || 0} Unova · ${pr.johtoBadges || 0} Johto</div></div>` +
        `<div class="pf-kpi"><div class="pf-kpi-lbl">Shinies &amp; Legends</div><div class="pf-kpi-val">✨ ${pr.shinies || 0}</div><div class="pf-kpi-sub">${pr.legendaries || 0} legendaries</div></div>` +
        `<div class="pf-kpi"><div class="pf-kpi-lbl">Progress</div><div class="pf-kpi-val">${ucFmtPlayTime(pr.playTimeSeconds)}</div><div class="pf-kpi-sub">${pr.trainersDefeated || 0} trainers · ${pr.zonesCompleted || 0} zones</div></div>` +
        `</div>` +
        (teamHtml ? `<div style="font-size:11px;font-weight:800;text-transform:uppercase;color:var(--muted,#64748b);margin-bottom:6px">Team (${team.length})</div><div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px">${teamHtml}</div>` : '');
    } catch (e) {
      body.innerHTML = `<div class="uc-empty">Could not load profile: ${esc(e.message)}</div>`;
    }
  };
  window.ucCloseProfileModal = function() {
    const modal = document.getElementById('uc-profile-modal');
    if (modal) modal.hidden = true;
  };

  // --- 2. Cloud Saves (1 MiB .sav) ---
  window.ucLoadCloudSaves = async function() {
    ucSyncCfgUi();
    const listEl = document.getElementById('uc-cs-list');
    if (!listEl) return;
    if (!UC.backupToken) {
      listEl.innerHTML = '<div class="uc-empty">No Cloud Sync Key yet. Upload your save above to create one, or open <b>⚙ Sync Key</b> to paste your key from another device.</div>';
      return;
    }
    listEl.innerHTML = '<div class="uc-empty">Loading your Cloud Saves…</div>';
    try {
      const d = await ucFetch('/api/v1/cloudsaves?game=boundless-b2', { headers: { 'X-Backup-Token': UC.backupToken } });
      _ucLoaded.saves = true;
      const backups = d.backups || [];
      if (!backups.length) {
        listEl.innerHTML = '<div class="uc-empty">No Cloud Saves stored under this Sync Key yet. Upload a save above to back it up!</div>';
        return;
      }
      listEl.innerHTML = backups.map(b => {
        const m = b.meta || {};
        const kb = b.size >= 1048576 ? ((b.size / 1048576).toFixed(2) + ' MiB') : (Math.round((b.size || 0) / 1024) + ' KiB');
        return `<div class="uc-cs-card">` +
          `<div style="min-width:0;flex:1">` +
          `<div style="font-weight:900;font-size:13.5px">${esc(b.label || b.id)}</div>` +
          `<div class="pf-muted" style="font-size:11.5px;margin-top:2px">` +
          `${m.trainerName ? (esc(m.trainerName) + ' · ') : ''}` +
          `${m.badges != null ? (`🏅 ${m.badges}/16 · `) : ''}` +
          `${m.dexCaught != null ? (`📖 ${m.dexCaught} Dex · `) : ''}` +
          `${kb}${b.updatedMs ? (' · ' + ucTimeAgo(b.updatedMs)) : ''}` +
          `</div></div>` +
          `<div class="pf-row">` +
          `<button type="button" class="pf-btn pf-emerald" onclick="ucLoadCloudSaveIntoGuide('${esc(b.id)}')">⚡ Load in Guide</button>` +
          `<button type="button" class="pf-btn" onclick="ucDownloadCloudSaveFile('${esc(b.id)}')">⬇ .sav</button>` +
          `<button type="button" class="pf-btn pf-danger" onclick="ucDeleteCloudSave('${esc(b.id)}')">🗑</button>` +
          `</div></div>`;
      }).join('');
    } catch (e) {
      listEl.innerHTML = `<div class="uc-empty">Could not list Cloud Saves: ${esc(e.message)}</div>`;
    }
  };

  async function ucUploadSaveBytes(bytes, defaultLabel) {
    const msgEl = document.getElementById('uc-cs-msg');
    if (bytes.length > 1048576) {
      if (msgEl) msgEl.textContent = 'Save exceeds 1 MiB limit (' + bytes.length + ' bytes).';
      return;
    }
    const labelIn = document.getElementById('uc-cs-label');
    const label = (labelIn?.value || '').trim() || defaultLabel || ('Save ' + new Date().toLocaleDateString());
    if (msgEl) msgEl.textContent = 'Uploading ' + Math.round(bytes.length / 1024) + ' KiB to Unova Connect…';
    try {
      const hdrs = { 'Content-Type': 'application/json' };
      if (UC.backupToken) hdrs['X-Backup-Token'] = UC.backupToken;
      const caught = pfEffectiveCaught();
      const body = {
        game: 'boundless-b2',
        label: label,
        dataB64: ucBytesToB64(bytes),
        meta: {
          trainerName: PF.trainer || '',
          trainerId: PF.tid || 0,
          badges: popcount(PF.unovaBadgeMask || 0) + popcount(PF.johtoBadgeMask || 0),
          dexCaught: caught.size,
          playTimeSeconds: PF.playSeconds || 0,
        }
      };
      const d = await ucFetch('/api/v1/cloudsaves', { method: 'POST', headers: hdrs, body: JSON.stringify(body) });
      if (d.token) UC.backupToken = d.token;
      ucSaveCfg();
      if (labelIn) labelIn.value = '';
      if (msgEl) msgEl.textContent = `Uploaded "${d.label || label}" (${Math.round((d.size || bytes.length) / 1024)} KiB) to Unova Connect!`;
      if (typeof showGuideToast === 'function') showGuideToast('☁ Cloud Save uploaded!');
      await ucLoadCloudSaves();
    } catch (e) {
      if (msgEl) msgEl.textContent = 'Upload failed: ' + e.message;
    }
  }

  window.ucUploadCurrentSave = async function() {
    if (!_lastRawSaveBytes || !_lastRawSaveBytes.length) {
      if (typeof showGuideToast === 'function') showGuideToast('Import a .sav file or download a 3DS backup first, or tap "Upload .sav File"');
      return;
    }
    await ucUploadSaveBytes(_lastRawSaveBytes, (PF.trainer || 'Trainer') + ' (' + new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) + ')');
  };
  window.ucUploadSaveFile = async function(input) {
    const f = input?.files?.[0];
    if (input) input.value = '';
    if (!f) return;
    const bytes = new Uint8Array(await f.arrayBuffer());
    await pfImportSaveBytes(bytes, f.name);
    await ucUploadSaveBytes(bytes, f.name.replace(/\.(sav|dsv|srm)$/i, ''));
  };
  window.ucLoadCloudSaveIntoGuide = async function(id) {
    if (!UC.backupToken) return;
    try {
      const d = await ucFetch('/api/v1/cloudsaves/' + encodeURIComponent(id), { headers: { 'X-Backup-Token': UC.backupToken } });
      if (!d.dataB64) throw new Error('Empty save payload');
      const bytes = ucB64ToBytes(d.dataB64);
      await pfImportSaveBytes(bytes, (d.label || id) + '.sav');
      if (typeof showGuideToast === 'function') showGuideToast('⚡ Loaded Cloud Save "' + (d.label || id) + '" into guide!');
    } catch (e) {
      if (typeof showGuideToast === 'function') showGuideToast('Load failed: ' + e.message);
    }
  };
  window.ucDownloadCloudSaveFile = async function(id) {
    if (!UC.backupToken) return;
    try {
      const d = await ucFetch('/api/v1/cloudsaves/' + encodeURIComponent(id), { headers: { 'X-Backup-Token': UC.backupToken } });
      if (!d.dataB64) throw new Error('Empty save payload');
      const bytes = ucB64ToBytes(d.dataB64);
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([bytes], { type: 'application/octet-stream' }));
      a.download = (d.label || id).replace(/[^a-z0-9._-]+/gi, '_') + '.sav';
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    } catch (e) {
      if (typeof showGuideToast === 'function') showGuideToast('Download failed: ' + e.message);
    }
  };
  window.ucDeleteCloudSave = async function(id) {
    if (!UC.backupToken) return;
    try {
      await ucFetch('/api/v1/cloudsaves/' + encodeURIComponent(id), { method: 'DELETE', headers: { 'X-Backup-Token': UC.backupToken } });
      if (typeof showGuideToast === 'function') showGuideToast('🗑 Deleted Cloud Save');
      await ucLoadCloudSaves();
    } catch (e) {
      if (typeof showGuideToast === 'function') showGuideToast('Delete failed: ' + e.message);
    }
  };

  // --- 3. Mystery Gift Calendar (67 Live Wonder Cards) ---
  window.ucSetGiftFilter = function(f) {
    _ucGiftFilter = f;
    document.querySelectorAll('.uc-gfilt').forEach(b => b.classList.toggle('active', b.dataset.gfilt === f));
    ucRenderGifts();
  };
  window.ucLoadGifts = async function() {
    const grid = document.getElementById('uc-gift-grid');
    if (grid && !_ucGiftsCache.length) grid.innerHTML = '<div class="uc-empty">Loading Mystery Gift calendar…</div>';
    try {
      const d = await ucFetch('/api/v1/gifts?game=boundless-b2&schedule=all');
      _ucLoaded.gifts = true;
      _ucGiftsCache = d.gifts || [];
      const badge = document.getElementById('uc-gifts-cnt');
      if (badge) {
        const act = d.activeCount != null ? d.activeCount : _ucGiftsCache.filter(g => g.active || g.status === 'active').length;
        badge.textContent = act + ' LIVE';
        badge.hidden = act <= 0;
      }
      ucRenderGifts();
    } catch (e) {
      if (grid) grid.innerHTML = `<div class="uc-empty">Could not load Mystery Gifts: ${esc(e.message)}</div>`;
    }
  };
  window.ucRenderGifts = function() {
    const grid = document.getElementById('uc-gift-grid');
    if (!grid) return;
    const q = (document.getElementById('uc-gift-q')?.value || '').trim().toLowerCase();
    const order = { active: 0, upcoming: 1, ended: 2 };
    const rows = _ucGiftsCache.filter(g => {
      const st = g.status || (g.active ? 'active' : 'upcoming');
      if (_ucGiftFilter !== 'all' && st !== _ucGiftFilter) return false;
      if (q) {
        const sp = g.species ? dexLookup(g.species, g.form || 0) : null;
        const it = g.item ? PF_DATA.itemsById[String(g.item)]?.[0] : '';
        const hay = `${g.title || ''} ${g.eventName || ''} ${g.text || ''} ${sp?.n || ''} ${it || ''} ${g.otName || ''}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    }).sort((a, b) => {
      const sa = order[a.status || (a.active ? 'active' : 'upcoming')] ?? 1;
      const sb = order[b.status || (b.active ? 'active' : 'upcoming')] ?? 1;
      if (sa !== sb) return sa - sb;
      return (a.startsAtMs || 0) - (b.startsAtMs || 0);
    });
    if (!rows.length) {
      grid.innerHTML = '<div class="uc-empty" style="grid-column:1/-1">No Mystery Gifts match this filter.</div>';
      return;
    }
    grid.innerHTML = rows.map(g => {
      const st = g.status || (g.active ? 'active' : 'upcoming');
      const isLive = st === 'active';
      const isEnded = st === 'ended';
      const p = g.species ? dexLookup(g.species, g.form || 0) : null;
      const spr = g.species ? ucMonSpr(g.species, g.form || 0, g.shiny) : '';
      const itemInfo = g.item ? PF_DATA.itemsById[String(g.item)] : null;
      const dateTxt = (g.startsAt && g.endsAt) ? `${g.startsAt} → ${g.endsAt}` : (g.startsAt || 'Always Active');
      const stPill = isLive ? '<span class="pf-pill is-ok">🟢 LIVE NOW</span>'
        : isEnded ? '<span class="pf-pill">Ended</span>'
        : '<span class="pf-pill is-warn">📅 Upcoming</span>';
      const tags = [
        stPill,
        p ? `<span class="pf-pill" style="cursor:pointer" data-dex="${p.i}">${esc(p.n)}${g.level ? (' Lv ' + g.level) : ''}</span>` : '',
        g.shiny ? '<span class="pf-pill is-warn">✨ Shiny</span>' : '',
        g.perfectIvs ? '<span class="pf-pill is-ok">6×31 IV</span>' : '',
        g.isEgg ? '<span class="pf-pill">🥚 Egg</span>' : '',
        itemInfo ? `<span class="pf-pill" style="cursor:pointer" data-item-link="${esc(itemInfo[1])}">🎒 ${esc(itemInfo[0])}</span>` : '',
        g.otName ? `<span class="pf-pill">OT: ${esc(g.otName)}</span>` : '',
      ].filter(Boolean).join('');
      const mvs = (g.moves || []).filter(m => m > 0).map(mid => {
        const mv = MOVES[mid];
        return mv ? `<span class="uc-mv-chip" data-move-link="${mid}">${tpill(mv[1])} ${esc(mv[0])}</span>` : '';
      }).join('');
      return `<div class="uc-gift-card${isLive ? ' is-live' : isEnded ? ' is-ended' : ''}">` +
        `<div class="uc-gift-top">` +
        `<div class="uc-gift-spr"${p ? ` style="cursor:pointer" data-dex="${p.i}"` : ''}>` +
        (spr ? `<img src="${spr}" alt="${esc(p?.n || g.title)}">` : `<span style="font-size:24px">${g.kind === 'item' ? '🎁' : '✨'}</span>`) +
        `</div>` +
        `<div style="flex:1;min-width:0">` +
        `<div class="uc-gift-ttl">${esc(g.title || 'Mystery Gift')}</div>` +
        `<div class="uc-gift-ev">${esc(g.eventName || 'Special Distribution')} · ${esc(dateTxt)}</div>` +
        `</div></div>` +
        (g.text ? `<div class="uc-gift-txt">${esc(g.text)}</div>` : '') +
        `<div class="uc-gift-tags">${tags}</div>` +
        (mvs ? `<div class="uc-gift-mvs">${mvs}</div>` : '') +
        `</div>`;
    }).join('');
  };

  // --- 4. GTS Browser ---
  window.ucLoadGts = async function() {
    const grid = document.getElementById('uc-gts-grid');
    if (grid) grid.innerHTML = '<div class="uc-empty" style="grid-column:1/-1">Loading live GTS listings…</div>';
    try {
      const openOnly = document.getElementById('uc-gts-open')?.checked ? '&openOnly=1' : '';
      const d = await ucFetch('/api/v1/dpw/gts/listings?game=boundless-b2' + openOnly);
      _ucLoaded.gts = true;
      _ucGtsCache = d.listings || [];
      const badge = document.getElementById('uc-gts-cnt');
      if (badge) {
        badge.textContent = String(_ucGtsCache.length);
        badge.hidden = _ucGtsCache.length <= 0;
      }
      ucRenderGts();
    } catch (e) {
      if (grid) grid.innerHTML = `<div class="uc-empty" style="grid-column:1/-1">Could not load GTS listings: ${esc(e.message)}</div>`;
    }
  };
  window.ucRenderGts = function() {
    const grid = document.getElementById('uc-gts-grid');
    if (!grid) return;
    const oq = (document.getElementById('uc-gts-offer-q')?.value || '').trim().toLowerCase();
    const wq = (document.getElementById('uc-gts-want-q')?.value || '').trim().toLowerCase();
    const gSym = g => g === 1 ? '♂' : g === 2 ? '♀' : '';
    const rows = _ucGtsCache.filter(r => {
      const op = dexLookup(r.species, r.form || 0);
      const wp = r.wantSpecies ? dexLookup(r.wantSpecies, 0) : null;
      if (oq && !`${op?.n || ''} ${r.trainerName || ''}`.toLowerCase().includes(oq)) return false;
      if (wq && !(wp?.n || '').toLowerCase().includes(wq)) return false;
      return true;
    });
    if (!rows.length) {
      grid.innerHTML = '<div class="uc-empty" style="grid-column:1/-1">No active GTS listings found right now. Deposit a Pokémon at any Pokémon Center GTS desk on 3DS to appear here live!</div>';
      return;
    }
    grid.innerHTML = rows.map(r => {
      const op = dexLookup(r.species, r.form || 0);
      const wp = r.wantSpecies ? dexLookup(r.wantSpecies, 0) : null;
      const oSpr = ucMonSpr(r.species, r.form || 0, r.shiny);
      const wSpr = r.wantSpecies ? ucMonSpr(r.wantSpecies, 0, false) : '';
      const itInfo = r.heldItem ? PF_DATA.itemsById[String(r.heldItem)] : null;
      const abNm = r.ability ? (PF_DATA.abilities[r.ability] || '') : '';
      const wantLv = (!r.wantMinLv && !r.wantMaxLv) ? 'Any Lv' : `Lv ${r.wantMinLv || 1}–${r.wantMaxLv || 100}`;
      return `<div class="uc-gts-card">` +
        `<div class="uc-gts-pair">` +
        `<div class="uc-gts-side"${op ? ` style="cursor:pointer" data-dex="${op.i}"` : ''}>` +
        (oSpr ? `<img src="${oSpr}" alt="${esc(op?.n || '')}">` : '') +
        `<div style="min-width:0"><div style="font-weight:900;font-size:12.5px">${r.shiny ? '✨ ' : ''}${esc(op?.n || ('#' + r.species))} ${gSym(r.gender)}</div>` +
        `<div class="pf-muted" style="font-size:11px">Lv ${r.level || '?'}${abNm ? (' · ' + esc(abNm)) : ''}</div>` +
        (itInfo ? `<div class="pf-muted" style="font-size:10.5px">🎒 <span class="clk-inline" data-item-link="${esc(itInfo[1])}">${esc(itInfo[0])}</span></div>` : '') +
        `</div></div>` +
        `<div class="uc-gts-arr">⇄<div style="font-size:9.5px;text-transform:uppercase">Wants</div></div>` +
        `<div class="uc-gts-side"${wp ? ` style="cursor:pointer" data-dex="${wp.i}"` : ''}>` +
        (wSpr ? `<img src="${wSpr}" alt="${esc(wp?.n || '')}">` : '') +
        `<div style="min-width:0"><div style="font-weight:900;font-size:12.5px">${esc(wp?.n || ('#' + r.wantSpecies))} ${gSym(r.wantGender) || 'Any'}</div>` +
        `<div class="pf-muted" style="font-size:11px">${esc(wantLv)}</div></div></div>` +
        `</div>` +
        `<div class="pf-row" style="justify-content:space-between;font-size:11px">` +
        `<span class="pf-muted">Trainer: <b>${esc(r.trainerName || 'Unknown')}</b>${r.otTid ? (' · TID ' + String(r.otTid).padStart(5, '0')) : ''}</span>` +
        `<span class="pf-muted">${r.postedMs ? ucTimeAgo(r.postedMs) : ''}</span>` +
        `</div></div>`;
    }).join('');
  };

  const SEASON_LABELS = ['🌸 Spring', '☀ Summer', '🍂 Autumn', '❄ Winter'];
  function pfZoneName(zid) {
    if (zid == null) return '—';
    const z = PF_DATA.zones[String(zid)];
    return z ? z[0] : ('Zone #' + zid);
  }
  function pfUpdateLiveBar() {
    const locEl = document.getElementById('ls-live-loc');
    const seasonEl = document.getElementById('ls-season-pill');
    const bBtn = document.getElementById('ls-battle-btn');
    const tbBtn = document.getElementById('tb-live-battle');
    const tbTxt = document.getElementById('tb-lb-txt');
    const sPill = document.getElementById('ls-synced-pill');
    if (locEl) locEl.textContent = PF.zoneId != null ? ('📍 ' + pfZoneName(PF.zoneId)) : 'Connected';
    if (seasonEl) {
      const sLbl = (PF.season != null && SEASON_LABELS[PF.season]) ? SEASON_LABELS[PF.season] : '';
      if (sLbl) {
        seasonEl.textContent = sLbl;
        seasonEl.hidden = false;
      } else {
        seasonEl.hidden = true;
      }
    }
    if (sPill) {
      if (_lsSessionSynced > 0) {
        sPill.textContent = '✓ ' + _lsSessionSynced + ' synced';
        sPill.hidden = false;
      } else {
        sPill.hidden = true;
      }
    }
    pfSyncAutoFollowUi();
    let battleLabel = '', battleTitle = '', isWild = false, isShiny = false;
    if (_activeBattle && _activeBattle.kind === 'trainer' && _activeBattle.trainers?.[0]) {
      const tid = Number(_activeBattle.trainers[0]);
      const bInfo = (PF_DATA.sync?.tidToBoss || {})[String(tid)];
      const tr = getTrainers()[String(tid)];
      const tName = bInfo?.[1] || (tr ? tr.n : ('Trainer #' + tid));
      battleLabel = '⚔ ' + tName;
      battleTitle = 'Open battle modal: ' + tName;
    } else if (_activeBattle && _activeBattle.kind === 'wild' && Array.isArray(_activeBattle.opponents) && _activeBattle.opponents[0]) {
      const opp = _activeBattle.opponents.find(o => o && o.shiny) || _activeBattle.opponents[0];
      const dm = dexLookup(opp.species, opp.form || 0);
      const mName = dm ? dm.n : ('#' + opp.species);
      const extra = _activeBattle.opponents.length > 1 ? (' +' + (_activeBattle.opponents.length - 1)) : '';
      const lvTxt = opp.level ? (' Lv ' + opp.level) : '';
      isWild = true;
      isShiny = !!opp.shiny;
      battleLabel = (isShiny ? '✨ ' : '🌿 ') + mName + extra + lvTxt;
      battleTitle = 'Open Pokédex modal: ' + mName;
    }
    if (bBtn) {
      if (battleLabel) {
        bBtn.textContent = battleLabel;
        bBtn.title = battleTitle;
        bBtn.classList.toggle('is-wild', isWild);
        bBtn.classList.toggle('is-shiny', isShiny);
        bBtn.hidden = false;
      } else {
        bBtn.classList.remove('is-wild', 'is-shiny');
        bBtn.hidden = true;
      }
    }
    if (tbBtn) {
      if (battleLabel) {
        if (tbTxt) tbTxt.textContent = battleLabel;
        tbBtn.title = battleTitle;
        tbBtn.classList.toggle('is-wild', isWild);
        tbBtn.classList.toggle('is-shiny', isShiny);
        tbBtn.hidden = false;
      } else {
        tbBtn.classList.remove('is-wild', 'is-shiny');
        tbBtn.hidden = true;
      }
    }
  }
  window.pfJumpLiveZone = function() {
    if (PF.zoneId == null) return;
    const z = PF_DATA.zones[String(PF.zoneId)];
    if (z && z[1]) pfScrollToGuideAnchor(z[1], 'ls-battle-hi');
    else setGuideView('guide');
  };
  window.pfOpenLiveBattleModal = function() {
    if (!_activeBattle) return;
    if (_activeBattle.kind === 'trainer' && _activeBattle.trainers?.[0]) {
      const tid = Number(_activeBattle.trainers[0]);
      if (typeof openTrainerModal === 'function' && getTrainers()[String(tid)]) {
        openTrainerModal(tid);
      } else {
        pfScrollToActiveBattle(_activeBattle, true);
      }
    } else if (_activeBattle.kind === 'wild' && Array.isArray(_activeBattle.opponents) && _activeBattle.opponents[0]) {
      const opp = _activeBattle.opponents.find(o => o && o.shiny) || _activeBattle.opponents[0];
      const dm = dexLookup(opp.species, opp.form || 0);
      if (dm && typeof openDexModal === 'function') openDexModal(dm.i);
    }
  };
  window.pfOpenLiveBattle = window.pfOpenLiveBattleModal;

  // =========================================================================
  // 4. Local File Import + File System Access API Auto-Sync
  // =========================================================================
  let _fileHandle = null, _filePollTimer = null, _lastFileMtime = 0;

  async function pfImportSaveBytes(bytes, fileName) {
    const msgEl = document.getElementById('sav-msg');
    const pill = document.getElementById('sav-status-pill');
    try {
      const parsed = parseBb2Save(bytes);
      _lastRawSaveBytes = bytes;
      applySyncedProfile(parsed, `Imported ${fileName} (${parsed.trainer}, ${parsed.caughtIds.length} caught)`);
      if (pill) { pill.className = 'pf-pill is-ok'; pill.textContent = fileName; }
      if (msgEl) msgEl.textContent = `Loaded ${parsed.trainer} (ID ${parsed.tid}) · ${parsed.caughtIds.length} caught · ${popcount(parsed.unovaBadgeMask) + popcount(parsed.johtoBadgeMask)} badges · ${Object.values(parsed.boxes).reduce((a, b) => a + b.mons.length, 0)} PC Pokémon.`;
      await pfSaveBackupBytes(bytes, fileName);
    } catch (err) {
      if (pill) { pill.className = 'pf-pill is-err'; pill.textContent = 'Import Error'; }
      if (msgEl) msgEl.textContent = err.message || String(err);
    }
  }

  window.pfHandleSaveInput = async function(inp) {
    const f = inp?.files?.[0];
    if (!f) return;
    const buf = new Uint8Array(await f.arrayBuffer());
    await pfImportSaveBytes(buf, f.name);
    inp.value = '';
  };

  window.pfToggleFileAutoSync = async function() {
    const btn = document.getElementById('pf-autosync-btn');
    const msgEl = document.getElementById('sav-msg');
    if (_filePollTimer) {
      clearInterval(_filePollTimer); _filePollTimer = null; _fileHandle = null;
      if (btn) btn.textContent = '🔄 Enable File Auto-Sync';
      if (msgEl) msgEl.textContent = 'File Auto-Sync paused.';
      return;
    }
    if (typeof window.showOpenFilePicker !== 'function') {
      if (msgEl) msgEl.textContent = 'Auto-Sync requires Chrome/Edge File System Access API — use Choose Save File above instead.';
      return;
    }
    try {
      const [h] = await window.showOpenFilePicker({
        types: [{ description: 'Boundless Black 2 Saves', accept: { 'application/octet-stream': ['.sav', '.dsv', '.srm'] } }],
        multiple: false,
      });
      _fileHandle = h;
      const pollOnce = async () => {
        if (!_fileHandle) return;
        const f = await _fileHandle.getFile();
        if (f.lastModified !== _lastFileMtime) {
          _lastFileMtime = f.lastModified;
          await pfImportSaveBytes(new Uint8Array(await f.arrayBuffer()), f.name);
        }
      };
      _lastFileMtime = 0;
      await pollOnce();
      _filePollTimer = setInterval(() => pollOnce().catch(() => {}), 3000);
      if (btn) btn.textContent = '⏹ Stop Auto-Sync';
    } catch (e) {
      if (e.name !== 'AbortError' && msgEl) msgEl.textContent = 'Auto-Sync error: ' + e.message;
    }
  };

  window.pfClearSyncedData = function() {
    if (!confirm('Clear imported save / LiveSync data from Profile? Manual guide checkboxes stay intact.')) return;
    PF.source = 'manual'; PF.trainer = null; PF.tid = null; PF.money = null;
    PF.caughtIds = []; PF.seenIds = []; PF.shinySpeciesIds = []; PF.ownedForms = [];
    PF.ownedItemIds = []; PF.trainerWins = []; PF.party = []; PF.boxes = {};
    PF.unovaBadgeMask = 0; PF.johtoBadgeMask = 0; PF.firstLeague = false; PF.johtoLeague = false;
    savePfState();
    pfRenderAll();
    pfSyncTopDot();
  };

  // =========================================================================
  // 5. Profile Dashboard Renderers (Trainer Card, KPIs, Badges, Gen, Alt-Forms)
  // =========================================================================
  function pfGetMergedCaughtSet() {
    const s = new Set(PF.caughtIds || []);
    for (const p of DEX) {
      if (p.f === 0 && TRK['mon:' + p.i]) s.add(p.d);
    }
    return s;
  }

  function pfSyncTopDot(lsState) {
    const dot = document.getElementById('tb-sync-dot');
    if (!dot) return;
    dot.className = 'tb-sync-dot';
    if (lsState === 'live' || (_ws && _ws.readyState === 1)) dot.classList.add('is-live');
    else if (lsState === 'connecting') dot.classList.add('is-connecting');
    else if (PF.source === 'save' || PF.source === 'livesync') dot.classList.add('is-sav');
  }

  function pfRenderHeaderCard() {
    const fmtTime = s => {
      if (!s) return '—';
      const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60);
      return `${h}h ${String(m).padStart(2, '0')}m`;
    };
    const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
    set('pf-tc-ava', PF.gender === 1 ? '🎀' : '🧢');
    set('pf-tc-name', PF.trainer || 'Manual Checklist Profile');
    set('pf-kv-tid', PF.tid != null ? String(PF.tid).padStart(5, '0') : '—');
    set('pf-kv-time', fmtTime(PF.playSeconds));
    set('pf-kv-money', PF.money != null ? ('₽' + PF.money.toLocaleString()) : '—');
    const curDiff = (PF.difficulty || document.documentElement.dataset.diff || 'normal');
    const curSt = PF.starter || document.documentElement.dataset.starter || 'none';
    set('pf-kv-mode', curDiff.charAt(0).toUpperCase() + curDiff.slice(1) + (curSt !== 'none' ? ' · ' + curSt.charAt(0).toUpperCase() + curSt.slice(1) : ''));
    set('pf-kv-loc', pfZoneName(PF.zoneId));
    document.getElementById('pf-star-u')?.classList.toggle('on', !!PF.firstLeague);
    document.getElementById('pf-star-j')?.classList.toggle('on', !!PF.johtoLeague);
    const pill = document.getElementById('pf-source-pill');
    if (pill) {
      pill.className = 'pf-pill ' + (PF.source === 'livesync' ? 'is-ok' : PF.source === 'save' ? 'is-warn' : '');
      pill.textContent = PF.source === 'livesync' ? '📡 3DS LiveSync' : PF.source === 'save' ? '💾 Save Imported' : 'Manual Checklist';
    }
    const clr = document.getElementById('pf-clear-sync-btn');
    if (clr) clr.hidden = (PF.source === 'manual');
    const sub = document.getElementById('pf-tc-sub');
    if (sub) {
      sub.textContent = PF.source === 'livesync'
        ? 'Live connected to 3DS C-Gear · Pokédex, Party, Boxes, Badges & Location sync automatically'
        : PF.source === 'save'
        ? 'Synced from Boundless Black 2 save file · Combined seamlessly with your manual guide checks'
        : 'Connect 3DS LiveSync or import a .sav/.dsv/.srm save file to auto-sync your Trainer Card & progress';
    }
  }

  function pfGetProgressBreakdown() {
    const caught = pfGetMergedCaughtSet();
    const seen = new Set([...(PF.seenIds || []), ...caught]);
    const shinies = new Set(PF.shinySpeciesIds || []);
    const forms = new Set(PF.ownedForms || []);
    const altCatDefs = [
      ['Alolan', ALT_FORM_CATS.alolan],
      ['Galarian', ALT_FORM_CATS.galarian],
      ['Hisuian', ALT_FORM_CATS.hisuian],
      ['Paldean', ALT_FORM_CATS.paldean],
      ['Mega Stones', ALT_FORM_CATS.mega],
      ['G-Max Stones', ALT_FORM_CATS.gmax],
      ['Other Forms', ALT_FORM_CATS.other],
    ];
    let altFormsCount = 0, altFormsTotal = 0;
    const altCats = altCatDefs.map(([lbl, arr]) => {
      const list = arr || [];
      const got = list.filter(p => forms.has(p.d + '-' + p.f) || !!TRK['mon:' + p.i]).length;
      altFormsCount += got;
      altFormsTotal += list.length;
      return { lbl, got, tot: list.length };
    });
    const gens = GEN_RANGES.map(([lbl, lo, hi]) => {
      const tot = hi - lo + 1;
      let got = 0;
      for (let id = lo; id <= hi; id++) if (caught.has(id)) got++;
      return { lbl, got, tot };
    });
    const special = [
      ['Legendaries', PF_DATA.special.legend, 'is-gold'],
      ['Mythicals', PF_DATA.special.mythical, 'is-purple'],
      ['Ultra Beasts', PF_DATA.special.ub, 'is-blue'],
      ['Paradox', PF_DATA.special.paradox, 'is-green'],
    ].map(([lbl, ids, cls]) => ({
      lbl,
      got: (ids || []).filter(id => caught.has(id)).length,
      tot: (ids || []).length,
      cls,
    }));
    const zonesDone = PF_DATA.zoneDex.filter(z => {
      const allSp = new Set(z[3].flat());
      return allSp.size > 0 && [...allSp].every(id => caught.has(id));
    }).length;
    const defeatedTrKeys = new Set();
    const _tkFn = (typeof window.trkKeyForTid === 'function') ? window.trkKeyForTid : (t => 'tr:' + t);
    for (const tid of (PF.trainerWins || [])) {
      defeatedTrKeys.add(_tkFn(tid));
    }
    if (typeof TRK === 'object' && TRK) {
      Object.keys(TRK).forEach(k => {
        if (TRK[k] && (k.startsWith('tr:') || k.startsWith('boss:'))) defeatedTrKeys.add(k);
      });
    }
    return {
      source: PF.source || 'manual',
      trainer: PF.trainer || '',
      caughtCount: caught.size,
      seenCount: seen.size,
      shinyCount: shinies.size,
      shinyTotal: 1025,
      altFormsCount,
      altFormsTotal,
      unovaBadgeMask: PF.unovaBadgeMask || 0,
      johtoBadgeMask: PF.johtoBadgeMask || 0,
      trainersDone: defeatedTrKeys.size,
      trainersTotal: PF_DATA.totalTrainers || 1138,
      uniqueItemsOwned: (PF.ownedItemIds || []).length,
      zonesDone,
      zonesTotal: PF_DATA.zoneDex.length,
      gens,
      special,
      altCats,
    };
  }

  function pfRenderKpis() {
    if (typeof updateTrackerBtn === 'function') updateTrackerBtn();
    const gm = document.getElementById('guide-modal');
    if (gm && gm.classList.contains('is-open') && gm.dataset.mtype === 'tracker' && typeof openTrackerModal === 'function') {
      openTrackerModal(true);
    }
  }

  // =========================================================================
  // 6. Active Party Viewer + 18-Type Coverage Matrix + OBS Stream Overlay
  // =========================================================================
  function pfActiveParty() {
    if (PF.party && PF.party.length) return PF.party;
    return PF.manualParty || [];
  }

  function pfRenderParty() {
    const grid = document.getElementById('pf-party-grid');
    const covGrid = document.getElementById('pf-cov-grid');
    const covSum = document.getElementById('pf-cov-summary');
    if (!grid) return;
    const team = pfActiveParty();
    const isManual = !(PF.party && PF.party.length);
    if (!team.length) {
      grid.innerHTML = '<div class="pf-muted" style="grid-column:1/-1;padding:14px 4px">No party synced yet. Connect <b>3DS LiveSync</b>, import a <b>.sav</b> file, or add Pokémon using the Team Planner dropdown above!</div>';
    } else {
      grid.innerHTML = team.map((m, idx) => {
        const p = dexLookup(m.species, m.form);
        if (!p) return '';
        const spr = (m.shiny && typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || MON_IMG[p.s] || '';
        const itemInfo = m.heldItem ? PF_DATA.itemsById[String(m.heldItem)] : null;
        const abNm = (m.ability != null && PF_DATA.abilities[m.ability]) || p.ab?.[0] || '—';
        const natNm = m.nature != null ? (NATURE_LIST[m.nature] || 'Hardy') : 'Hardy';
        const hpPct = (m.maxHp > 0) ? Math.max(0, Math.min(100, Math.round((m.hp / m.maxHp) * 100))) : 100;
        const hpCol = hpPct > 50 ? '#22c55e' : hpPct > 20 ? '#eab308' : '#ef4444';
        const mvHtml = (m.moves || []).map((mid, mi) => {
          const mv = MOVES[mid];
          if (!mv) return '';
          const ppTxt = (m.pp && m.pp[mi] != null) ? `<span class="pf-muted">${m.pp[mi]}</span>` : '';
          return `<div class="pf-pmon-mv" data-move-link="${mid}"><span>${tpill(mv[1])} ${esc(mv[0])}</span>${ppTxt}</div>`;
        }).join('');
        const ivTxt = m.ivs ? `IVs ${m.ivs.join('/')}` : '';
        const evTxt = m.evs && m.evs.some(x => x > 0) ? ` · EVs ${m.evs.join('/')}` : '';
        return `<div class="pf-pmon">` +
          `<div class="pf-pmon-top">` +
          `<img class="pf-pmon-spr" src="${spr}" alt="${esc(p.n)}" style="cursor:pointer" data-dex="${p.i}">` +
          `<div style="flex:1;min-width:0">` +
          `<div style="font-weight:900;font-size:14px;display:flex;align-items:center;gap:5px;flex-wrap:wrap">` +
          `<span class="clk-inline" data-dex="${p.i}">${m.shiny ? '✨ ' : ''}${esc(m.nickname || p.n)}</span>` +
          `<span class="mon-lv">Lv ${m.level || 50}</span></div>` +
          `<div style="display:flex;align-items:center;gap:4px;margin:2px 0">${p.t.map(tpill).join('')} <span class="pf-muted">${esc(natNm)}</span></div>` +
          (m.maxHp > 0 ? `<div class="pf-pmon-hpbar"><div class="pf-pmon-hpfill" style="width:${hpPct}%;background:${hpCol}"></div></div><div class="pf-muted" style="font-size:10.5px">HP ${m.hp}/${m.maxHp}</div>` : '') +
          `</div></div>` +
          `<div class="pf-muted" style="font-size:11.5px"><b>Ability:</b> ${esc(abNm)} · <b>Item:</b> ${itemInfo ? `<span class="clk-inline" data-item-link="${esc(itemInfo[1])}">${esc(itemInfo[0])}</span>` : 'None'}</div>` +
          (ivTxt ? `<div class="pf-muted" style="font-size:10.5px">${ivTxt}${evTxt}</div>` : '') +
          `<div class="pf-pmon-mvs">${mvHtml}</div>` +
          `<div class="pf-row" style="margin-top:auto">` +
          `<button type="button" class="pf-btn" style="padding:4px 8px;font-size:11px" onclick="calcLoadPartySlot(${idx})">⚔ Load in Calc</button>` +
          (isManual ? `<button type="button" class="pf-btn pf-danger" style="padding:4px 8px;font-size:11px;margin-left:auto" onclick="pfRemoveManualPartyMon(${idx})">✕</button>` : '') +
          `</div></div>`;
      }).join('');
    }

    // 18-Type Defensive Weakness & Offensive Coverage Matrix
    if (covGrid) {
      let weakAlerts = [];
      let seCount = 0;
      covGrid.innerHTML = TYPES.map((tnm, ti) => {
        let weak = 0, resist = 0, offSe = 0;
        for (const m of team) {
          const p = dexLookup(m.species, m.form);
          if (!p) continue;
          let defMult = TYPE_CHART[ti][p.t[0]];
          if (p.t.length > 1) defMult *= TYPE_CHART[ti][p.t[1]];
          if (defMult >= 2) weak++;
          else if (defMult <= 0.5) resist++;
          const mvs = (m.moves && m.moves.length) ? m.moves : [];
          let hitSe = false;
          for (const mid of mvs) {
            const mv = MOVES[mid];
            if (mv && mv[2] !== 0 && TYPE_CHART[mv[1]][ti] >= 2) hitSe = true;
          }
          if (!mvs.length) {
            for (const st of p.t) if (TYPE_CHART[st][ti] >= 2) hitSe = true;
          }
          if (hitSe) offSe++;
        }
        if (offSe > 0) seCount++;
        const danger = team.length >= 2 && weak >= 3 && resist === 0;
        if (danger) weakAlerts.push(tnm);
        const safe = team.length >= 2 && resist >= 2 && weak <= 1;
        return `<div class="pf-cov-cell${danger ? ' is-danger' : safe ? ' is-safe' : ''}">` +
          `<div style="display:flex;align-items:center;justify-content:space-between">${tpill(ti)}<span class="pf-muted">${offSe > 0 ? '⚔ ' + offSe : '—'}</span></div>` +
          `<div class="pf-cov-nums"><span style="color:${weak >= 3 ? '#ef4444' : 'inherit'}">Weak ${weak}</span><span style="color:${resist >= 2 ? '#10b981' : 'inherit'}">Res ${resist}</span></div></div>`;
      }).join('');
      if (covSum) {
        covSum.textContent = team.length
          ? `${seCount}/18 Types Hit Super-Effective` + (weakAlerts.length ? ` · ⚠ Shared Weakness: ${weakAlerts.join(', ')}` : ' · Balanced Defense')
          : 'Add or sync Pokémon to analyze';
      }
    }
  }

  window.pfAddManualPartyMon = function() {
    const sel = document.getElementById('pf-manual-add-sel');
    if (!sel || !sel.value) return;
    const p = DEX_BY_I[Number(sel.value)];
    if (!p) return;
    if (!PF.manualParty) PF.manualParty = [];
    if (PF.manualParty.length >= 6) { alert('Party planner already has 6 Pokémon.'); return; }
    const topMoves = (p.ls || []).slice(-4).map(x => x[1]);
    PF.manualParty.push({ species: p.d, form: p.f, level: 50, shiny: false, heldItem: 0, ability: null, nature: 0, ivs: [31,31,31,31,31,31], evs: [0,0,0,0,0,0], moves: topMoves });
    savePfState();
    pfRenderParty();
  };
  window.pfRemoveManualPartyMon = function(idx) {
    if (!PF.manualParty) return;
    PF.manualParty.splice(idx, 1);
    savePfState();
    pfRenderParty();
  };

  window.pfOpenObsOverlay = function() {
    const team = pfActiveParty();
    const w = window.open('', 'bb2_obs_overlay', 'width=860,height=190');
    if (!w) { alert('Allow pop-ups to open the OBS Stream Overlay window.'); return; }
    const cards = team.map(m => {
      const p = dexLookup(m.species, m.form);
      if (!p) return '';
      const spr = (m.shiny && typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || '';
      const hpPct = m.maxHp > 0 ? Math.round((m.hp / m.maxHp) * 100) : 100;
      return `<div style="background:rgba(15,23,42,.88);border:2px solid #334155;border-radius:12px;padding:8px 10px;text-align:center;width:124px;color:#f8fafc;font-family:system-ui,sans-serif">` +
        `<img src="${spr}" style="width:68px;height:68px;image-rendering:pixelated">` +
        `<div style="font-weight:900;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${m.shiny ? '✨' : ''}${esc(m.nickname || p.n)}</div>` +
        `<div style="font-size:11px;color:#94a3b8">Lv ${m.level || 50}</div>` +
        `<div style="height:5px;background:#334155;border-radius:99px;margin-top:4px;overflow:hidden"><div style="height:100%;width:${hpPct}%;background:${hpPct > 50 ? '#22c55e' : hpPct > 20 ? '#eab308' : '#ef4444'}"></div></div></div>`;
    }).join('');
    w.document.open();
    w.document.write(`<!doctype html><html><head><title>BB2 Redux OBS Team Overlay</title></head><body style="margin:0;padding:12px;background:#00ff00;display:flex;gap:10px;align-items:center">${cards || '<div style="color:#000;font:700 14px system-ui">No party Pokémon synced yet</div>'}</body></html>`);
    w.document.close();
  };

  // =========================================================================
  // 7. 40-Box PC Storage Inspector
  // =========================================================================
  window.pfRenderBoxes = function() {
    const sel = document.getElementById('pf-box-sel');
    const grid = document.getElementById('pf-box-grid');
    const sum = document.getElementById('pf-box-summary');
    if (!sel || !grid) return;
    const totalBoxes = PF.boxesTotal || 40;
    const allMons = [];
    for (let bi = 0; bi < totalBoxes; bi++) {
      const b = PF.boxes[bi];
      if (b && Array.isArray(b.mons)) {
        for (const m of b.mons) allMons.push(Object.assign({ _box: bi, _bname: b.name || ('Box ' + (bi + 1)) }, m));
      }
    }
    if (sum) sum.textContent = `${allMons.length.toLocaleString()} Stored Pokémon`;

    const prevVal = sel.value || 'all';
    const opts = [`<option value="all">All Boxes (${allMons.length})</option>`];
    for (let bi = 0; bi < totalBoxes; bi++) {
      const b = PF.boxes[bi];
      const cnt = b?.mons?.length || 0;
      const bnm = b?.name || ('Box ' + (bi + 1));
      opts.push(`<option value="${bi}">${esc(bnm)} (${cnt}/30)</option>`);
    }
    sel.innerHTML = opts.join('');
    sel.value = prevVal;

    const q = (document.getElementById('pf-box-q')?.value || '').trim().toLowerCase();
    const shinyOnly = !!document.getElementById('pf-box-shiny')?.checked;
    const dexSort = !!document.getElementById('pf-box-dexsort')?.checked;

    let list = sel.value === 'all' ? allMons.slice() : allMons.filter(m => String(m._box) === sel.value);
    if (shinyOnly) list = list.filter(m => m.shiny);
    if (q) {
      list = list.filter(m => {
        const p = dexLookup(m.species, m.form);
        const itNm = m.heldItem ? (PF_DATA.itemsById[String(m.heldItem)]?.[0] || '') : '';
        const abNm = m.ability != null ? (PF_DATA.abilities[m.ability] || '') : '';
        const mvNms = (m.moves || []).map(mid => MOVES[mid]?.[0] || '').join(' ');
        const hay = `${p?.n || ''} ${m.nickname || ''} #${m.species} ${itNm} ${abNm} ${mvNms}`.toLowerCase();
        return hay.includes(q);
      });
    }
    if (dexSort) {
      list.sort((a, b) => (a.egg ? 1 : 0) - (b.egg ? 1 : 0) || a.species - b.species || (a.form || 0) - (b.form || 0));
    }
    if (!list.length) {
      grid.innerHTML = `<div class="pf-muted" style="grid-column:1/-1;padding:16px 4px">${allMons.length ? 'No stored Pokémon match your filters.' : 'No PC boxes loaded yet. Import a .sav file or click <b>Sync 40 Boxes</b> while connected to 3DS LiveSync.'}</div>`;
      return;
    }
    grid.innerHTML = list.slice(0, 240).map((m, idx) => {
      const p = dexLookup(m.species, m.form);
      if (!p) return '';
      const spr = (m.shiny && typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || MON_IMG[p.s] || '';
      const itNm = m.heldItem ? (PF_DATA.itemsById[String(m.heldItem)]?.[0] || '') : '';
      return `<div class="pf-box-slot${m.shiny ? ' is-shiny' : ''}" onclick="pfOpenStoredMonModal(${m._box},${m.slot})" title="${esc(p.n)} · ${esc(m._bname)} Slot ${(m.slot || 0) + 1}${itNm ? ' · @ ' + itNm : ''}">` +
        `<img src="${spr}" alt="${esc(p.n)}" loading="lazy">` +
        `<div class="pf-box-nm">${m.shiny ? '✨' : ''}${m.egg ? '🥚 Egg' : esc(m.nickname || p.n)}</div>` +
        `<div class="pf-box-sub">${esc(m._bname)} · Lv ${m.level || '?'}</div></div>`;
    }).join('');
  };

  window.pfOpenStoredMonModal = function(boxIdx, slotIdx) {
    const b = PF.boxes[boxIdx];
    const m = b?.mons?.find(x => x.slot === slotIdx);
    if (!m) return;
    const p = dexLookup(m.species, m.form);
    if (!p) return;
    openDexModal(p.i);
  };

  // =========================================================================
  // 8. Built-in Redux Gen 5 Battle Damage Calculator
  // =========================================================================
  const CALC_ITEMS = [
    ['', 'No Item'], ['lifeorb', 'Life Orb (1.3×)'], ['choiceband', 'Choice Band (1.5× Atk)'],
    ['choicespecs', 'Choice Specs (1.5× SpA)'], ['expertbelt', 'Expert Belt (1.2× SE)'],
    ['muscleband', 'Muscle Band (1.1× Phys)'], ['wiseglasses', 'Wise Glasses (1.1× Spec)'],
    ['typeboost', 'Type-Boost Item (1.2×)'], ['gem', 'Type Gem (1.3×)'],
    ['assaultvest', 'Assault Vest (1.5× SpD)'], ['eviolite', 'Eviolite (1.5× Def/SpD)']
  ];
  const CALC = {
    a: { pidx: DEX[0]?.i || 1, lv: 50, nat: 0, item: '', ab: '', iv: 31, evAtk: 252, evSpa: 252, stage: 0, moveId: 0, moves: [] },
    b: { pidx: DEX[3]?.i || 4, lv: 50, nat: 0, item: '', ab: '', iv: 31, evHp: 0, evDef: 0, evSpd: 0, stage: 0, moves: [] },
  };

  function calcEffectiveStat(base, lv, iv, ev, isHp, natMult, stage) {
    if (isHp) return base === 1 ? 1 : (Math.floor(((2 * base + iv + Math.floor(ev / 4)) * lv) / 100) + lv + 10);
    let s = Math.floor(((2 * base + iv + Math.floor(ev / 4)) * lv) / 100) + 5;
    s = Math.floor(s * natMult);
    if (stage > 0) s = Math.floor(s * (2 + stage) / 2);
    else if (stage < 0) s = Math.floor(s * 2 / (2 - stage));
    return Math.max(1, s);
  }

  function calcRenderSide(sideKey) {
    const box = document.getElementById('calc-side-' + sideKey);
    if (!box) return;
    const st = CALC[sideKey];
    const p = DEX_BY_I[st.pidx] || DEX[0];
    if (!st.moves.length) {
      st.moves = (p.ls || []).map(x => x[1]).filter(mid => MOVES[mid] && MOVES[mid][3] > 0).slice(-4);
      if (!st.moves.length) st.moves = [33];
    }
    if (sideKey === 'a' && !st.moveId) st.moveId = st.moves[0];
    const spr = MON_IMG[p.s] || '';
    const isA = sideKey === 'a';
    const partyOpts = pfActiveParty().map((m, i) => {
      const mp = dexLookup(m.species, m.form);
      return `<option value="${i}">${esc(m.nickname || mp?.n || ('#' + m.species))} (Lv ${m.level || 50})</option>`;
    }).join('');

    box.innerHTML =
      `<div style="display:flex;align-items:center;gap:10px;margin-bottom:8px">` +
      `<img src="${spr}" style="width:52px;height:52px;image-rendering:pixelated">` +
      `<div style="flex:1;min-width:0">` +
      `<div style="font-weight:900;font-size:13px">${isA ? '⚔ Attacker' : '🛡 Defender'} — ${esc(p.n)}</div>` +
      `<div style="display:flex;gap:4px;margin-top:2px">${p.t.map(tpill).join('')} <span class="pf-muted">BST ${p.st[6]}</span></div>` +
      `</div></div>` +
      `<div class="calc-form-grid">` +
      `<div class="calc-field" style="grid-column:1/-1"><label>Species / Form</label>` +
      `<select class="pf-select" onchange="calcSetMon('${sideKey}',this.value)">${DEX.map(x => `<option value="${x.i}"${x.i === p.i ? ' selected' : ''}>#${String(x.d).padStart(3,'0')} ${esc(x.n)}</option>`).join('')}</select></div>` +
      (partyOpts ? `<div class="calc-field" style="grid-column:1/-1"><label>Quick Load From Your Party</label><select class="pf-select" onchange="if(this.value!=='')calcLoadPartyTo('${sideKey}',Number(this.value));this.value=''"><option value="">— Load Party Slot —</option>${partyOpts}</select></div>` : '') +
      `<div class="calc-field"><label>Level</label><input type="number" class="pf-input" min="1" max="100" value="${st.lv}" onchange="CALC_SET('${sideKey}','lv',Number(this.value))"></div>` +
      `<div class="calc-field"><label>Nature</label><select class="pf-select" onchange="CALC_SET('${sideKey}','nat',Number(this.value))">${NATURE_LIST.map((nm, ni) => `<option value="${ni}"${ni === st.nat ? ' selected' : ''}>${nm}</option>`).join('')}</select></div>` +
      `<div class="calc-field"><label>Held Item</label><select class="pf-select" onchange="CALC_SET('${sideKey}','item',this.value)">${CALC_ITEMS.map(([k, l]) => `<option value="${k}"${k === st.item ? ' selected' : ''}>${l}</option>`).join('')}</select></div>` +
      `<div class="calc-field"><label>Stat Stage</label><select class="pf-select" onchange="CALC_SET('${sideKey}','stage',Number(this.value))">${[-6,-5,-4,-3,-2,-1,0,1,2,3,4,5,6].map(v => `<option value="${v}"${v === st.stage ? ' selected' : ''}>${v > 0 ? '+' + v : v}</option>`).join('')}</select></div>` +
      (isA
        ? `<div class="calc-field"><label>Offense EV (Atk/SpA)</label><input type="number" class="pf-input" min="0" max="252" step="4" value="${st.evAtk}" onchange="CALC_SET('a','evAtk',Number(this.value));CALC_SET('a','evSpa',Number(this.value))"></div>` +
          `<div class="calc-field"><label>Move</label><select class="pf-select" onchange="CALC_SET('a','moveId',Number(this.value))">${Object.entries(MOVES).filter(([, mv]) => mv[3] > 0).sort((a, b) => a[1][0].localeCompare(b[1][0])).map(([mid, mv]) => `<option value="${mid}"${Number(mid) === Number(st.moveId) ? ' selected' : ''}>${esc(mv[0])} (${TYPES[mv[1]]} ${mv[3]} BP)</option>`).join('')}</select></div>`
        : `<div class="calc-field"><label>HP EV</label><input type="number" class="pf-input" min="0" max="252" step="4" value="${st.evHp}" onchange="CALC_SET('b','evHp',Number(this.value))"></div>` +
          `<div class="calc-field"><label>Defense EV (Def/SpD)</label><input type="number" class="pf-input" min="0" max="252" step="4" value="${st.evDef}" onchange="CALC_SET('b','evDef',Number(this.value));CALC_SET('b','evSpd',Number(this.value))"></div>`
      ) +
      `</div>` +
      (isA ? `<div class="calc-mv-btns">${st.moves.map(mid => {
        const mv = MOVES[mid]; if (!mv) return '';
        return `<button type="button" class="calc-mv-btn${Number(mid) === Number(st.moveId) ? ' active' : ''}" onclick="CALC_SET('a','moveId',${mid})">${tpill(mv[1])} ${esc(mv[0])} <span class="pf-muted">${mv[3] || '—'}</span></button>`;
      }).join('')}</div>` : '');
  }

  window.CALC_SET = function(side, key, val) {
    CALC[side][key] = val;
    if (key === 'moveId') calcRenderSide('a');
    calcRun();
  };
  window.calcSetMon = function(side, pidx) {
    CALC[side].pidx = Number(pidx);
    CALC[side].moves = [];
    if (side === 'a') CALC[side].moveId = 0;
    calcRenderSide(side);
    calcRun();
  };
  window.calcSwapSides = function() {
    const ta = Object.assign({}, CALC.a), tb = Object.assign({}, CALC.b);
    CALC.a.pidx = tb.pidx; CALC.a.lv = tb.lv; CALC.a.nat = tb.nat; CALC.a.item = tb.item; CALC.a.moves = tb.moves.slice(); CALC.a.moveId = tb.moves[0] || 33;
    CALC.b.pidx = ta.pidx; CALC.b.lv = ta.lv; CALC.b.nat = ta.nat; CALC.b.item = ta.item; CALC.b.moves = ta.moves.slice();
    calcRenderSide('a'); calcRenderSide('b'); calcRun();
  };
  window.calcLoadPartyTo = function(side, slotIdx) {
    const m = pfActiveParty()[slotIdx];
    if (!m) return;
    const p = dexLookup(m.species, m.form);
    if (!p) return;
    CALC[side].pidx = p.i;
    CALC[side].lv = m.level || 50;
    CALC[side].nat = m.nature || 0;
    CALC[side].moves = (m.moves || []).filter(mid => MOVES[mid] && MOVES[mid][3] > 0);
    if (side === 'a') {
      CALC.a.evAtk = m.evs?.[1] || 0; CALC.a.evSpa = m.evs?.[3] || 0;
      CALC.a.moveId = CALC.a.moves[0] || 33;
    } else {
      CALC.b.evHp = m.evs?.[0] || 0; CALC.b.evDef = m.evs?.[2] || 0; CALC.b.evSpd = m.evs?.[4] || 0;
    }
    calcRenderSide(side); calcRun();
  };
  window.calcLoadPartySlot = function(slotIdx) {
    setGuideView('profile');
    setProfileTab('calc');
    calcLoadPartyTo('a', slotIdx);
  };
  window.calcLoadTrainerMon = function(trMonKey) {
    const raw = getTrainerMons()[trMonKey];
    if (!raw) return;
    const tm = getScaledMon(raw);
    CALC.b.pidx = tm.i;
    CALC.b.lv = tm.lv || 50;
    CALC.b.evHp = tm.ev?.[0] || 0; CALC.b.evDef = tm.ev?.[2] || 0; CALC.b.evSpd = tm.ev?.[4] || 0;
    CALC.b.moves = (tm.mvs || []).filter(mid => MOVES[mid] && MOVES[mid][3] > 0);
    const pt = pfActiveParty();
    if (pt.length) calcLoadPartyTo('a', 0);
    closeGuideModal();
    setGuideView('profile');
    setProfileTab('calc');
    calcRenderSide('a'); calcRenderSide('b'); calcRun();
  };

  window.calcRun = function() {
    const mainEl = document.getElementById('calc-res-main');
    const rollsEl = document.getElementById('calc-rolls') || document.getElementById('calc-res-rolls');
    if (!mainEl) return;
    const pa = DEX_BY_I[CALC.a.pidx], pb = DEX_BY_I[CALC.b.pidx];
    const mv = MOVES[CALC.a.moveId];
    if (!pa || !pb || !mv) return;
    const bp = mv[3] || 0;
    if (bp <= 0) {
      mainEl.textContent = `${pa.n}'s ${mv[0]} is a Status move (0 base power).`;
      if (rollsEl) rollsEl.textContent = '';
      return;
    }
    const isPhys = mv[2] === 1;
    const natMult = (natId, dispIdx) => {
      const p5 = Math.floor(natId / 5), m5 = natId % 5;
      if (p5 === m5) return 1.0;
      if (G5_NAT_DISP[p5] === dispIdx) return 1.1;
      if (G5_NAT_DISP[m5] === dispIdx) return 0.9;
      return 1.0;
    };
    let atk = calcEffectiveStat(pa.st[isPhys ? 1 : 3], CALC.a.lv, CALC.a.iv, isPhys ? CALC.a.evAtk : CALC.a.evSpa, false, natMult(CALC.a.nat, isPhys ? 1 : 3), CALC.a.stage);
    let def = calcEffectiveStat(pb.st[isPhys ? 2 : 4], CALC.b.lv, CALC.b.iv, isPhys ? CALC.b.evDef : CALC.b.evSpd, false, natMult(CALC.b.nat, isPhys ? 2 : 4), CALC.b.stage);
    const maxHp = calcEffectiveStat(pb.st[0], CALC.b.lv, CALC.b.iv, CALC.b.evHp, true, 1.0, 0);

    if (isPhys && CALC.a.item === 'choiceband') atk = Math.floor(atk * 1.5);
    if (!isPhys && CALC.a.item === 'choicespecs') atk = Math.floor(atk * 1.5);
    if (!isPhys && CALC.b.item === 'assaultvest') def = Math.floor(def * 1.5);
    if (CALC.b.item === 'eviolite') def = Math.floor(def * 1.5);
    const weather = document.getElementById('calc-weather')?.value || '';
    if (weather === 'sand' && !isPhys && pb.t.includes(12)) def = Math.floor(def * 1.5);
    if (weather === 'hail' && isPhys && pb.t.includes(5)) def = Math.floor(def * 1.5);

    let eff = TYPE_CHART[mv[1]][pb.t[0]];
    if (pb.t.length > 1) eff *= TYPE_CHART[mv[1]][pb.t[1]];
    if (eff === 0) {
      mainEl.textContent = `${pa.n} ${mv[0]} vs. ${pb.n}: 0 HP (0%) — Immune!`;
      if (rollsEl) rollsEl.textContent = '';
      return;
    }

    let power = bp;
    const terrain = document.getElementById('calc-terrain')?.value || '';
    if ((terrain === 'electric' && mv[1] === 3) || (terrain === 'grassy' && mv[1] === 4) || (terrain === 'psychic' && mv[1] === 10)) power = Math.floor(power * 1.3);
    if (terrain === 'misty' && mv[1] === 14) power = Math.floor(power * 0.5);
    if (CALC.a.item === 'muscleband' && isPhys) power = Math.floor(power * 1.1);
    if (CALC.a.item === 'wiseglasses' && !isPhys) power = Math.floor(power * 1.1);
    if (CALC.a.item === 'typeboost') power = Math.floor(power * 1.2);
    if (CALC.a.item === 'gem') power = Math.floor(power * 1.3);

    let baseDmg = Math.floor(Math.floor(Math.floor(2 * CALC.a.lv / 5 + 2) * power * atk / Math.max(1, def)) / 50) + 2;
    if (document.getElementById('calc-doubles')?.checked) baseDmg = Math.floor(baseDmg * 0.75);
    if ((weather === 'sun' && mv[1] === 1) || (weather === 'rain' && mv[1] === 2)) baseDmg = Math.floor(baseDmg * 1.5);
    if ((weather === 'sun' && mv[1] === 2) || (weather === 'rain' && mv[1] === 1)) baseDmg = Math.floor(baseDmg * 0.5);
    const isCrit = !!document.getElementById('calc-crit')?.checked;
    if (isCrit) baseDmg = Math.floor(baseDmg * 1.5);
    const stab = pa.t.includes(mv[1]);
    const burn = isPhys && !!document.getElementById('calc-burn')?.checked;
    const screen = !isCrit && !!document.getElementById('calc-reflect')?.checked;

    const rolls = [];
    for (let r = 85; r <= 100; r++) {
      let d = Math.floor(baseDmg * r / 100);
      if (stab) d = Math.floor(d * 1.5);
      d = Math.floor(d * eff);
      if (burn) d = Math.floor(d * 0.5);
      if (screen) d = Math.floor(d * 0.5);
      if (CALC.a.item === 'lifeorb') d = Math.floor(d * 1.3);
      if (CALC.a.item === 'expertbelt' && eff >= 2) d = Math.floor(d * 1.2);
      rolls.push(Math.max(1, d));
    }
    const lo = rolls[0], hi = rolls[15];
    const loPct = ((lo / maxHp) * 100).toFixed(1), hiPct = ((hi / maxHp) * 100).toFixed(1);
    const koCount = rolls.filter(d => d >= maxHp).length;
    const koTxt = koCount === 16 ? 'Guaranteed OHKO!' : koCount > 0 ? `${Math.round(koCount / 16 * 100)}% chance to OHKO` :
      (lo * 2 >= maxHp ? 'Guaranteed 2HKO' : hi * 2 >= maxHp ? 'Chance to 2HKO' : lo * 3 >= maxHp ? 'Guaranteed 3HKO' : `${Math.ceil(maxHp / Math.max(1, hi))}–${Math.ceil(maxHp / Math.max(1, lo))}HKO`);
    mainEl.textContent = `Lv ${CALC.a.lv} ${pa.n} ${mv[0]} vs. Lv ${CALC.b.lv} ${pb.n}: ${lo}–${hi} HP (${loPct}%–${hiPct}%) — ${koTxt}`;
    if (rollsEl) rollsEl.textContent = `Defender HP: ${maxHp} · ${eff}× Effectiveness${stab ? ' · STAB' : ''} · 16 Rolls: (${rolls.join(', ')})`;
  };

  // =========================================================================
  // 9. Shiny Hunt Tracker + Floating PiP/Popup + LiveSync Auto-Increment
  // =========================================================================
  const SH_ODDS = [
    [512, 171], [512, 171], [455.4, 164.3], [409.9, 158.0], [372.7, 152.1],
    [341.7, 146.7], [256.4, 128.4], [293.0, 137.0], [228.0, 120.9], [158.0, 98.0]
  ];
  let SH = { targetPidx: DEX[0]?.i || 1, count: 0, method: 0, charm: false, history: [] };
  try { const s = localStorage.getItem(SH_STORE_KEY); if (s) Object.assign(SH, JSON.parse(s)); } catch (e) {}
  function saveSh() { try { localStorage.setItem(SH_STORE_KEY, JSON.stringify(SH)); } catch (e) {} }

  function shRender() {
    const p = DEX_BY_I[SH.targetPidx] || DEX[0];
    if (!p) return;
    const spr = (typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || MON_IMG[p.s] || '';
    const imgEl = document.getElementById('sh-spr');
    const nmEl = document.getElementById('sh-name');
    const cEl = document.getElementById('sh-count');
    const oEl = document.getElementById('sh-odds-line');
    if (imgEl) imgEl.src = spr;
    if (nmEl) nmEl.textContent = `#${String(p.d).padStart(3, '0')} ${p.n} (Shiny Target)`;
    if (cEl) cEl.textContent = SH.count.toLocaleString();
    const pair = SH_ODDS[SH.method] || SH_ODDS[0];
    const denom = SH.charm ? pair[1] : pair[0];
    const prob = 1 - Math.pow(1 - 1 / denom, SH.count);
    const enc95 = Math.round(Math.log(0.05) / Math.log(1 - 1 / denom));
    if (oEl) oEl.innerHTML = `Odds: <b>1 / ${Math.round(denom)}</b> · Cumulative chance after ${SH.count}: <b>${(prob * 100).toFixed(1)}%</b> · 95% threshold: <b>${enc95.toLocaleString()}</b>`;
    const hEl = document.getElementById('sh-history');
    if (hEl) {
      hEl.innerHTML = SH.history.length
        ? SH.history.map(h => `<div class="pf-journal-item"><span>✨ <b>${esc(h.name)}</b> — caught in <b>${h.count.toLocaleString()}</b> encounters</span><span class="pf-muted">${esc(h.date)}</span></div>`).join('')
        : '<div class="pf-muted">No completed hunts logged yet.</div>';
    }
    if (window._shFloatUpdate) window._shFloatUpdate();
  }
  window.shSelectTarget = function(v) { SH.targetPidx = Number(v); saveSh(); shRender(); };
  window.shUpdateOdds = function() {
    SH.method = Number(document.getElementById('sh-method-sel')?.value || 0);
    SH.charm = !!document.getElementById('sh-charm-cb')?.checked;
    saveSh(); shRender();
  };
  window.shStep = function(delta) {
    SH.count = Math.max(0, (SH.count || 0) + delta);
    saveSh(); shRender();
  };
  window.shReset = function() {
    if (SH.count > 0 && !confirm('Reset current encounter count to 0?')) return;
    SH.count = 0; saveSh(); shRender();
  };
  window.shMarkCaught = function() {
    const p = DEX_BY_I[SH.targetPidx] || DEX[0];
    SH.history.unshift({ name: p ? p.n : 'Pokémon', count: SH.count, date: new Date().toLocaleDateString() });
    if (p) {
      const sh = new Set(PF.shinySpeciesIds || []);
      sh.add(p.d);
      PF.shinySpeciesIds = [...sh];
      savePfState();
      pfRenderKpis();
      addJournal('✨', `Shiny Hunt complete: ${p.n} in ${SH.count} encounters!`);
    }
    SH.count = 0; saveSh(); shRender();
  };
  function shOnLiveWildEncounter(opps) {
    if (!document.getElementById('sh-autols-cb')?.checked) return;
    const p = DEX_BY_I[SH.targetPidx];
    if (!p) return;
    if (opps.some(o => o.species === p.d)) shStep(1);
  }
  function shOnLiveShinyCaught(speciesId) {
    const p = DEX_BY_I[SH.targetPidx];
    if (p && p.d === speciesId && SH.count > 0) shMarkCaught();
  }
  window.shOpenFloating = async function() {
    const renderWin = (win) => {
      win.document.open();
      win.document.write(`<!doctype html><html><head><title>BB2 Shiny Counter</title><style>body{margin:0;padding:12px;background:#0f172a;color:#f8fafc;font:700 14px system-ui;text-align:center}button{padding:8px 16px;border-radius:8px;border:0;background:#f59e0b;color:#0f172a;font:900 15px system-ui;cursor:pointer;margin:4px}button.s{background:#334155;color:#f8fafc}</style></head><body><img id="i" style="width:64px;height:64px;image-rendering:pixelated"><div id="n"></div><div id="c" style="font-size:40px;font-weight:900;margin:4px 0">0</div><button onclick="opener.shStep(1)">+1</button><button class="s" onclick="opener.shStep(-1)">−1</button></body></html>`);
      win.document.close();
      window._shFloatUpdate = () => {
        if (win.closed) { window._shFloatUpdate = null; return; }
        const p = DEX_BY_I[SH.targetPidx] || DEX[0];
        const im = win.document.getElementById('i'), nm = win.document.getElementById('n'), ct = win.document.getElementById('c');
        if (im && p) im.src = (typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || '';
        if (nm && p) nm.textContent = p.n;
        if (ct) ct.textContent = SH.count.toLocaleString();
      };
      window._shFloatUpdate();
    };
    if (window.documentPictureInPicture && typeof window.documentPictureInPicture.requestWindow === 'function') {
      try {
        const pip = await window.documentPictureInPicture.requestWindow({ width: 240, height: 220 });
        renderWin(pip);
        return;
      } catch (e) {}
    }
    const pop = window.open('', 'bb2_shiny_counter', 'width=250,height=230');
    if (pop) renderWin(pop);
    else alert('Allow pop-ups to open the floating Shiny Counter.');
  };

  document.addEventListener('keydown', e => {
    if (document.documentElement.dataset.view !== 'profile') return;
    if (!document.querySelector('.pf-pane[data-pfpane="shiny"].active')) return;
    if (e.target && /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) return;
    if (e.code === 'Space' || e.key === '+') { e.preventDefault(); shStep(1); }
    else if (e.key === 'Backspace' || e.key === '-') { e.preventDefault(); shStep(-1); }
  });

  // =========================================================================
  // 10. Companion Tools: Zone Recommender, Comparator, Journal, Backups, Memory Link, PNG Card
  // =========================================================================
  let _zrecShowAll = false;
  window.pfToggleZoneRecsAll = function() {
    _zrecShowAll = !_zrecShowAll;
    pfRenderZoneRecs();
  };
  window.pfRenderZoneRecs = function() {
    const el = document.getElementById('pf-zrec-list');
    if (!el) return;
    const sIdx = Number(document.getElementById('zrec-season')?.value ?? -1);
    const caught = pfGetMergedCaughtSet();
    const ranked = PF_DATA.zoneDex.map(([eid, name, anc, sArr]) => {
      const pool = sIdx < 0 ? new Set(sArr.flat()) : new Set(sArr[sIdx] || []);
      const missing = [...pool].filter(id => !caught.has(id));
      return { eid, name, anc, total: pool.size, missing };
    }).filter(z => z.missing.length > 0).sort((a, b) => b.missing.length - a.missing.length);
    if (!ranked.length) {
      el.innerHTML = '<div class="pf-empty">🎉 Every wild-catchable Pokémon in all 219 zones is already caught!</div>';
      return;
    }
    const maxCap = Math.min(25, ranked.length);
    const shown = _zrecShowAll ? ranked.slice(0, maxCap) : ranked.slice(0, 6);
    const rowsHtml = shown.map((z, idx) => {
      const sample = z.missing.slice(0, 4).map(id => DEX_BASE_BY_ID.get(id)?.n || ('#' + id)).join(', ');
      return `<div class="pf-zrec-row" onclick="scrollToAnchor('${esc(z.anc)}')">` +
        `<div class="pf-zrec-main">` +
          `<span class="pf-zrec-rank">${idx + 1}</span>` +
          `<div class="pf-zrec-info">` +
            `<div class="pf-zrec-name">${esc(z.name)}</div>` +
            `<div class="pf-zrec-sub">${esc(sample)}${z.missing.length > 4 ? '…' : ''}</div>` +
          `</div>` +
        `</div>` +
        `<div class="pf-zrec-right"><span class="pf-pill is-ok">+${z.missing.length} new</span><span class="pf-zrec-chev" aria-hidden="true">›</span></div>` +
      `</div>`;
    }).join('');
    const moreBtn = maxCap > 6
      ? `<button type="button" class="pf-zrec-more" onclick="pfToggleZoneRecsAll()">${_zrecShowAll ? 'Show top 6 ▴' : 'Show all ' + maxCap + ' zones ▾'}</button>`
      : '';
    el.innerHTML = rowsHtml + moreBtn;
  };

  function pfRenderJournal() {
    const el = document.getElementById('pf-journal-list');
    if (!el) return;
    el.innerHTML = PF.journal.length
      ? PF.journal.map(j => `<div class="pf-journal-item"><span>${j.icon} ${esc(j.text)}</span><span class="pf-muted">${esc(j.ts)}</span></div>`).join('')
      : '<div class="pf-empty">No session events yet. Connect 3DS LiveSync or import a save to log live catches, badges &amp; diffs.</div>';
  }
  window.pfClearJournal = function() { PF.journal = []; savePfState(); pfRenderJournal(); };

  window.pfRenderCompare = function() {
    const grid = document.getElementById('pf-cmp-grid');
    if (!grid) return;
    const picks = [0, 1, 2].map(i => DEX_BY_I[Number(document.getElementById('cmp-sel-' + i)?.value)]).filter(Boolean);
    const snames = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
    grid.innerHTML = picks.map(p => {
      const spr = MON_IMG[p.s] || '';
      const weak = TYPES.filter((_, ti) => {
        let m = TYPE_CHART[ti][p.t[0]]; if (p.t.length > 1) m *= TYPE_CHART[ti][p.t[1]];
        return m >= 2;
      });
      return `<div class="pf-pmon">` +
        `<div class="pf-pmon-top"><img class="pf-pmon-spr" src="${spr}" alt="${esc(p.n)}" data-dex="${p.i}" style="cursor:pointer">` +
        `<div><div style="font-weight:900;font-size:14px" class="clk-inline" data-dex="${p.i}">${esc(p.n)}</div>` +
        `<div style="display:flex;gap:4px;margin-top:3px">${p.t.map(tpill).join('')} <span class="pf-pill">BST ${p.st[6]}</span></div></div></div>` +
        `<div class="pf-muted" style="font-size:11.5px"><b>Abilities:</b> ${esc((p.ab || []).filter(Boolean).join(' / '))}</div>` +
        `<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:4px;font-size:11px">` +
        snames.map((sn, si) => `<div class="pf-kpi" style="padding:5px 7px"><div class="pf-kpi-lbl">${sn}</div><b>${p.st[si]}</b></div>`).join('') +
        `</div>` +
        `<div class="pf-muted" style="font-size:11px"><b>Weak (${weak.length}):</b> ${weak.slice(0, 6).join(', ') || 'None'}</div></div>`;
    }).join('');
  };

  // Local Save Backups Vault (IndexedDB, up to 20 snapshots)
  function openBkpDb() {
    return new Promise((res, rej) => {
      if (!window.indexedDB) return rej(new Error('IndexedDB unavailable'));
      const r = indexedDB.open(BKP_DB_NAME, 1);
      r.onupgradeneeded = () => { if (!r.result.objectStoreNames.contains(BKP_STORE)) r.result.createObjectStore(BKP_STORE, { keyPath: 'id', autoIncrement: true }); };
      r.onsuccess = () => res(r.result);
      r.onerror = () => rej(r.error);
    });
  }
  async function pfSaveBackupBytes(bytes, label) {
    try {
      const db = await openBkpDb();
      const tx = db.transaction(BKP_STORE, 'readwrite');
      const st = tx.objectStore(BKP_STORE);
      st.add({ ts: Date.now(), label, trainer: PF.trainer || 'Trainer', badges: popcount(PF.unovaBadgeMask) + popcount(PF.johtoBadgeMask), data: bytes });
      await new Promise((r, j) => { tx.oncomplete = r; tx.onerror = j; });
      // Trim to latest 20
      const tx2 = db.transaction(BKP_STORE, 'readwrite');
      const st2 = tx2.objectStore(BKP_STORE);
      const keys = await new Promise(r => { const q = st2.getAllKeys(); q.onsuccess = () => r(q.result || []); });
      if (keys.length > 20) keys.slice(0, keys.length - 20).forEach(k => st2.delete(k));
      pfRenderBackups();
    } catch (e) {}
  }
  async function pfRenderBackups() {
    const el = document.getElementById('pf-backups-list');
    if (!el) return;
    try {
      const db = await openBkpDb();
      const tx = db.transaction(BKP_STORE, 'readonly');
      const items = await new Promise(r => { const q = tx.objectStore(BKP_STORE).getAll(); q.onsuccess = () => r(q.result || []); });
      items.sort((a, b) => b.ts - a.ts);
      if (!items.length) { el.innerHTML = '<div class="pf-muted">No backups yet. Importing a save or downloading a wireless 3DS backup archives a copy here automatically.</div>'; return; }
      el.innerHTML = items.map(it =>
        `<div class="pf-journal-item"><span><b>${esc(it.trainer)}</b> · ${it.badges}/16 Badges · ${new Date(it.ts).toLocaleString()}</span>` +
        `<span class="pf-row"><button type="button" class="pf-btn" style="padding:3px 7px;font-size:11px" onclick="pfDownloadBackup(${it.id})">⬇</button>` +
        `<button type="button" class="pf-btn pf-danger" style="padding:3px 7px;font-size:11px" onclick="pfDeleteBackup(${it.id})">✕</button></span></div>`
      ).join('');
    } catch (e) { el.innerHTML = '<div class="pf-muted">IndexedDB unavailable in this browser context.</div>'; }
  }
  window.pfBackupCurrentSave = function() {
    if (!_lastRawSaveBytes) { alert('Import a .sav file or click Wireless .sav Backup first.'); return; }
    pfSaveBackupBytes(_lastRawSaveBytes, (PF.trainer || 'manual') + '.sav');
  };
  window.pfDownloadBackup = async function(id) {
    const db = await openBkpDb();
    const tx = db.transaction(BKP_STORE, 'readonly');
    const it = await new Promise(r => { const q = tx.objectStore(BKP_STORE).get(id); q.onsuccess = () => r(q.result); });
    if (!it || !it.data) return;
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([it.data], { type: 'application/octet-stream' }));
    a.download = it.label || 'bb2-backup.sav';
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  };
  window.pfDeleteBackup = async function(id) {
    const db = await openBkpDb();
    const tx = db.transaction(BKP_STORE, 'readwrite');
    tx.objectStore(BKP_STORE).delete(id);
    tx.oncomplete = () => pfRenderBackups();
  };

  // Memory Link Activator (local browser-only copy, verifies Gen 5 Memory Link block @ 0x7F000)
  let _mlBytes = null, _mlName = 'save.sav';
  window.pfInspectMemoryLink = async function(inp) {
    const f = inp?.files?.[0];
    if (!f) return;
    const msg = document.getElementById('ml-msg');
    const pill = document.getElementById('ml-status-pill');
    const btn = document.getElementById('ml-apply-btn');
    const bytes = new Uint8Array(await f.arrayBuffer());
    inp.value = '';
    if (bytes.length !== 0x100000 && bytes.length !== 0x100000 + 122) {
      if (pill) { pill.className = 'pf-pill is-err'; pill.textContent = 'Unsupported'; }
      if (msg) msg.textContent = 'Use a 1 MiB Boundless Black 2 .sav or DeSmuME .dsv file.';
      if (btn) btn.disabled = true;
      return;
    }
    // Check Gen 5 Memory Link block at 0x7F000 (size 0x20, CRC at +0x1E)
    const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const hasMl = bytes[0x7f000] !== 0 && bytes[0x7f000] !== 0xff && crc16(bytes, 0x7f000, 0x1c) === dv.getUint16(0x7f01e, true);
    if (hasMl) {
      if (pill) { pill.className = 'pf-pill is-ok'; pill.textContent = 'Already Active'; }
      if (msg) msg.textContent = 'Memory Link is already active on this save file — no modification needed!';
      if (btn) btn.disabled = true;
      return;
    }
    _mlBytes = bytes; _mlName = f.name.replace(/(\.[^.]+)$/, '_memorylink$1');
    if (pill) { pill.className = 'pf-pill is-warn'; pill.textContent = 'Ready to Activate'; }
    if (msg) msg.textContent = 'Memory Link is inactive. Click Activate & Download Copy to generate a patched copy (your original file is untouched).';
    if (btn) btn.disabled = false;
  };
  window.pfDownloadMemoryLinkCopy = function() {
    if (!_mlBytes) return;
    const out = new Uint8Array(_mlBytes);
    const dv = new DataView(out.buffer);
    // Activate standard B2W2 Memory Link unlocked flags block at 0x7F000 + update CRC-16
    out.fill(0, 0x7f000, 0x7f020);
    out[0x7f000] = 0x01; // linked flag
    out[0x7f001] = 0xFF; // all flashback scenes & N's Pokémon enabled
    out[0x7f002] = 0xFF;
    dv.setUint16(0x7f01e, crc16(out, 0x7f000, 0x1c), true);
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([out], { type: 'application/octet-stream' }));
    a.download = _mlName;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    addJournal('🔗', 'Generated Memory Link activated copy: ' + _mlName);
  };

  // Shareable Trainer Card PNG Export
  window.pfExportTrainerCardPng = async function() {
    const c = document.createElement('canvas');
    c.width = 920; c.height = 480;
    const g = c.getContext('2d');
    const grd = g.createLinearGradient(0, 0, 920, 480);
    grd.addColorStop(0, '#0f172a'); grd.addColorStop(0.55, '#1e293b'); grd.addColorStop(1, '#1e3a5f');
    g.fillStyle = grd; g.fillRect(0, 0, 920, 480);
    g.strokeStyle = '#38bdf8'; g.lineWidth = 4; g.strokeRect(10, 10, 900, 460);
    g.fillStyle = '#fbbf24'; g.font = 'bold 14px system-ui'; g.fillText('POKÉMON BOUNDLESS BLACK 2 REDUX · TRAINER CARD', 34, 44);
    g.fillStyle = '#f8fafc'; g.font = '900 34px system-ui'; g.fillText(PF.trainer || 'Redux Trainer', 34, 88);
    const caught = pfGetMergedCaughtSet();
    const uB = popcount(PF.unovaBadgeMask), jB = popcount(PF.johtoBadgeMask);
    const curDiff = (PF.difficulty || document.documentElement.dataset.diff || 'normal').toUpperCase();
    g.fillStyle = '#94a3b8'; g.font = 'bold 16px system-ui';
    g.fillText(`ID: ${PF.tid != null ? String(PF.tid).padStart(5, '0') : '—'}   ·   MODE: ${curDiff}   ·   BADGES: ${uB + jB}/16 (${uB}U / ${jB}J)`, 34, 120);
    g.fillStyle = '#38bdf8'; g.font = '900 22px system-ui';
    g.fillText(`Pokédex: ${caught.size} / 1,025     Shinies: ${(PF.shinySpeciesIds || []).length}     Forms: ${(PF.ownedForms || []).length}`, 34, 162);

    const team = pfActiveParty().slice(0, 6);
    const loadImg = src => new Promise(res => { const im = new Image(); im.onload = () => res(im); im.onerror = () => res(null); im.src = src; });
    for (let i = 0; i < team.length; i++) {
      const m = team[i], p = dexLookup(m.species, m.form);
      if (!p) continue;
      const x = 34 + i * 144, y = 200;
      g.fillStyle = 'rgba(255,255,255,0.08)'; g.fillRect(x, y, 132, 180);
      g.strokeStyle = 'rgba(148,163,184,0.35)'; g.lineWidth = 1.5; g.strokeRect(x, y, 132, 180);
      const spr = (m.shiny && typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || '';
      const im = await loadImg(spr);
      if (im) { g.imageSmoothingEnabled = false; g.drawImage(im, x + 22, y + 14, 88, 88); }
      g.fillStyle = '#f8fafc'; g.font = 'bold 14px system-ui';
      g.fillText((m.shiny ? '★ ' : '') + (m.nickname || p.n).slice(0, 13), x + 10, y + 132);
      g.fillStyle = '#94a3b8'; g.font = '13px system-ui';
      g.fillText('Lv ' + (m.level || 50), x + 10, y + 156);
    }
    g.fillStyle = '#64748b'; g.font = '12px system-ui';
    g.fillText('Generated locally by Boundless Black 2 Redux Official Strategy Guide', 34, 444);
    const a = document.createElement('a');
    a.href = c.toDataURL('image/png');
    a.download = `bb2-trainer-card-${(PF.trainer || 'trainer').replace(/[^a-z0-9_-]/gi, '')}.png`;
    a.click();
  };

  // Reference Parity helpers (Wild Held Items filter + 25-Nature Matrix click)
  window.filterWildHeld = function(q) {
    const s = (q || '').trim().toLowerCase();
    document.querySelectorAll('#wh-tbody tr').forEach(tr => {
      tr.hidden = !!(s && !(tr.dataset.whq || '').includes(s));
    });
  };
  window.selectNatureCell = function(td, name, eff) {
    document.querySelectorAll('.nat-tbl td.active').forEach(x => x.classList.remove('active'));
    td.classList.add('active');
    const out = document.getElementById('nat-readout');
    if (out) out.innerHTML = `<b>${esc(name)}</b> — ${esc(eff)}`;
  };

  // Sub-tab switcher & initialization
  window.setProfileTab = function(tab) {
    if (tab === 'pc') tab = 'boxes';
    let actBtn = null;
    document.querySelectorAll('.pf-tab-btn').forEach(b => {
      const on = b.dataset.pftab === tab;
      b.classList.toggle('active', on);
      if (on) actBtn = b;
    });
    if (actBtn) {
      requestAnimationFrame(() => {
        const bar = actBtn.closest('.pf-subtabs');
        if (bar && bar.scrollWidth > bar.clientWidth) {
          const targetLeft = actBtn.offsetLeft - (bar.clientWidth - actBtn.offsetWidth) / 2;
          try { bar.scrollTo({ left: Math.max(0, targetLeft), behavior: 'smooth' }); } catch (_) { bar.scrollLeft = Math.max(0, targetLeft); }
        }
      });
    }
    document.querySelectorAll('.pf-pane').forEach(p => p.classList.toggle('active', p.dataset.pfpane === tab));
    if (tab === 'unova') {
      ucSyncCfgUi();
      ucCheckHealth();
      ucSetSubTab(_ucSubTab);
      if (!_ucLoaded.gifts) ucLoadGifts();
      if (!_ucLoaded.gts) ucLoadGts();
    }
    else if (tab === 'team') pfRenderParty();
    else if (tab === 'boxes') pfRenderBoxes();
    else if (tab === 'calc') { calcRenderSide('a'); calcRenderSide('b'); calcRun(); }
    else if (tab === 'shiny') shRender();
    else if (tab === 'tools') { pfRenderZoneRecs(); pfRenderJournal(); pfRenderCompare(); pfRenderBackups(); }
  };

  function pfRenderAll() {
    pfRenderHeaderCard();
    pfRenderKpis();
    pfRenderParty();
    pfRenderBoxes();
    pfRenderZoneRecs();
    pfRenderJournal();
  }
  window.pfRenderAll = pfRenderAll;

  function initProfileSuite() {
    // Populate dropdowns (Manual Party, Shiny Target, Comparator)
    const dexOpts = DEX.map(p => `<option value="${p.i}">#${String(p.d).padStart(3, '0')} ${esc(p.n)}</option>`).join('');
    const mpSel = document.getElementById('pf-manual-add-sel');
    if (mpSel) mpSel.innerHTML = '<option value="">Add Pokémon to Planner…</option>' + dexOpts;
    const shSel = document.getElementById('sh-target-sel');
    if (shSel) { shSel.innerHTML = dexOpts; shSel.value = String(SH.targetPidx); }
    const mSel = document.getElementById('sh-method-sel');
    if (mSel) mSel.value = String(SH.method || 0);
    const chCb = document.getElementById('sh-charm-cb');
    if (chCb) chCb.checked = !!SH.charm;
    [0, 1, 2].forEach((ci, idx) => {
      const s = document.getElementById('cmp-sel-' + ci);
      if (s) {
        s.innerHTML = dexOpts;
        const defIdx = DEX[idx * 3]?.i || DEX[0]?.i;
        if (defIdx != null) s.value = String(defIdx);
      }
    });

    // Drag & Drop for Save File Import
    const dz = document.getElementById('pf-dropzone');
    if (dz) {
      dz.addEventListener('dragover', e => { e.preventDefault(); dz.classList.add('drag'); });
      dz.addEventListener('dragleave', () => dz.classList.remove('drag'));
      dz.addEventListener('drop', async e => {
        e.preventDefault(); dz.classList.remove('drag');
        const f = e.dataTransfer?.files?.[0];
        if (f) await pfImportSaveBytes(new Uint8Array(await f.arrayBuffer()), f.name);
      });
    }

    // Restore saved LiveSync host & auto-connect if injected by 3DS or ?livesync= / ?sync= / ?host= / #livesync=
    const savedHost = (() => { try { return localStorage.getItem(LS_HOST_KEY) || ''; } catch (e) { return ''; } })();
    const inp = document.getElementById('ls-host-input');
    if (inp && savedHost) inp.value = savedHost;
    const spLs = new URLSearchParams(location.search);
    const hashLs = (location.hash || '').match(/(?:livesync|sync|host)=([^&]+)/i);
    const qsLs = spLs.get('livesync') || spLs.get('sync') || spLs.get('host') || (hashLs ? decodeURIComponent(hashLs[1]) : '');
    if (window.POKEBW_LIVESYNC_WS) lsConnect(window.POKEBW_LIVESYNC_WS);
    else if (qsLs) {
      const parsed = lsParseQrPayload(qsLs) || qsLs;
      lsConnect(parsed);
    }

    if (PF.season != null && PF.season >= 0 && PF.season <= 3 && typeof window.setGuideSeason === 'function') {
      window.setGuideSeason(PF.season);
    }
    pfSyncAutoFollowUi();
    pfUpdateLiveBar();
    ucSyncCfgUi();
    pfRenderAll();
    shRender();
    pfRenderCompare();
    pfRenderBackups();
    pfSyncTopDot();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initProfileSuite);
  else initProfileSuite();

  window.BB2Profile = {
    getState: () => PF,
    getProgressBreakdown: pfGetProgressBreakdown,
    parseSave: parseBb2Save,
    importSaveBytes: pfImportSaveBytes,
    connectLiveSync: lsConnect,
    handleLiveMsg: (msg) => lsHandleMessage({ data: typeof msg === 'string' ? msg : JSON.stringify(msg) }),
    openLiveBattleModal: window.pfOpenLiveBattleModal,
    setSeason: (s) => (typeof window.setGuideSeason === 'function' ? window.setGuideSeason(s) : false),
    parseQrPayload: lsParseQrPayload,
    decodeQrImageFile: lsDecodeQrImageFile,
    unovaConnect: { getConfig: () => UC, checkHealth: ucCheckHealth, loadLeaderboard: ucLoadLeaderboard, loadCloudSaves: ucLoadCloudSaves, loadGifts: ucLoadGifts, loadGts: ucLoadGts, setSubTab: window.ucSetSubTab },
    setTab: window.setProfileTab,
  };
})();
"""
