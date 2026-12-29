"""Normalize and deduplicate item locations for the guide."""
import re


def _short_req_tag(req: str) -> str:
    r = (req or '').strip()
    if not r or r.lower() == 'anytime':
        return ''
    if re.search(r'after the champion', r, re.I):
        return 'Post-Game'
    m_b = re.search(r'(\d+)\s*badges?', r, re.I)
    if m_b:
        return f'{m_b.group(1)} Badges'
    r = re.sub(r'\s*\([^)]*\)', '', r).strip()
    return r[:20]

def condense_key_item_sources(cat_icon: str, where: str, req: str) -> list[str]:
    """Turn verbose prose item locations into crisp, short clickable chips with full details in tooltip."""
    w = ' '.join((where or '').split()).strip().rstrip('.')
    req_tag = _short_req_tag(req)
    full_tip = w + (f' ({req})' if req else '')
    out: list[str] = []

    # Special high-frequency multi-venue patterns
    if 'The doctor, World Tournament grounds: vitamins' in w:
        for lbl in ['🛒 PWT Grounds — Doctor', '🏛 BP Exchange', '🛒 Mall Nine', '🛒 Goldenrod Dept. 4F']:
            out.append(f'{lbl}||{full_tip}')
        return out

    m_vet = re.match(r'^The Veteran, World Tournament grounds, or Goldenrod Dept\. Store 3F, (₽[\d,]+)', w, re.I)
    if m_vet:
        pr = m_vet.group(1)
        out.append(f'🛒 PWT Grounds ({pr})||{full_tip}')
        out.append(f'🛒 Goldenrod Dept. 3F ({pr})||{full_tip}')
        return out

    m_rem = re.match(r'^From the reminder girl, World Tournament grounds, (₽[\d,]+)', w, re.I)
    if m_rem:
        return [f'🛒 PWT Grounds ({m_rem.group(1)})||{full_tip}']

    m_evo = re.match(r"^Driftveil's market, the independent clerk, or Goldenrod Dept\. Store 5F, (₽[\d,]+)", w, re.I)
    if m_evo:
        pr = m_evo.group(1)
        out.append(f'🛒 Driftveil Market ({pr})||{full_tip}')
        out.append(f'🛒 Goldenrod Dept. 5F ({pr})||{full_tip}')
        return out

    m_bpevo = re.match(r"^BP exchange, (\d+ BP) \(World Tournament lobby or Battle Subway\); or Driftveil's market or Goldenrod Dept\. Store 5F, (₽[\d,]+)", w, re.I)
    if m_bpevo:
        bp, pr = m_bpevo.group(1), m_bpevo.group(2)
        return [
            f'🏛 PWT / Subway ({bp})||{full_tip}',
            f'🛒 Driftveil Market ({pr})||{full_tip}',
            f'🛒 Goldenrod Dept. 5F ({pr})||{full_tip}',
        ]

    m_bp = re.match(r'^BP exchange, (\d+ BP) \(World Tournament lobby or Battle Subway\)', w, re.I)
    if m_bp:
        return [f'🏛 PWT / Subway ({m_bp.group(1)})||{full_tip}']

    m_sonia = re.match(r'^Sonia, in Shopping Mall Nine, (₽[\d,]+)', w, re.I)
    if m_sonia:
        return [f'{cat_icon} Mall Nine — Sonia ({m_sonia.group(1)})||{full_tip}']

    m_m9 = re.match(r'^Shopping Mall Nine, (₽[\d,]+)', w, re.I)
    if m_m9:
        return [f'{cat_icon} Mall Nine ({m_m9.group(1)})||{full_tip}']

    m_skull = re.match(r"^Driftveil City's market, (?:a former Team Skull Grunt|the Kalos Veteran), (₽[\d,]+)", w, re.I)
    if m_skull:
        return [f'{cat_icon} Driftveil Market ({m_skull.group(1)})||{full_tip}']

    if w.startswith('Abyssal Ruins 1F'):
        return [f'{cat_icon} Abyssal Ruins 1F (Dive · Post-Game)||{full_tip}']

    if w.startswith('The flying shadows on Driftveil Drawbridge'):
        return [
            f'{cat_icon} Driftveil Drawbridge (Shadows)||{full_tip}',
            f'{cat_icon} Marvelous Bridge (Post-Game)||{full_tip}',
        ]

    if w.startswith('Unova PokéMarts (3+ Badges'):
        return [
            f'🛒 Unova PokéMarts (3+ Badges · ₽10k)||{full_tip}',
            f'🛒 PWT Grounds — Reminder Girl||{full_tip}',
        ]

    if w.startswith('Flower Paradise, where Shaymin rested'):
        return [
            f'{cat_icon} Flower Paradise (Post-Game)||{full_tip}',
            f'{cat_icon} Striaton / Goldenrod Flower Shop||{full_tip}',
        ]

    # Generic concise condenser for all remaining single-source key items / Mega Stones / Form Items
    s = w
    # Strip secondary instructional sentences without splitting on abbreviations like Mt., St., Dept., Prof.
    s = re.split(r'(?<!\bMt)(?<!\bSt)(?<!\bMr)(?<!\bDr)(?<!\bDept)(?<!\bProf)\.\s+', s, maxsplit=1)[0].strip()
    # Clean common verbose phrasing into crisp map/NPC references
    _repls = [
        (r"World Tournament grounds", "PWT Grounds"),
        (r"World Tournament lobby", "PWT Lobby"),
        (r"Goldenrod Dept\. Store", "Goldenrod Dept."),
        (r"Shopping Mall Nine", "Mall Nine"),
        (r"Driftveil City's market", "Driftveil Market"),
        (r"Driftveil's market", "Driftveil Market"),
        (r"Castelia's secret Game Corner\s*\([^)]*\)", "Castelia Game Corner"),
        (r",?\s*once it thaws", ""),
        (r",?\s*on your first visit", ""),
        (r",?\s*at the hero's homecoming in ", " — "),
        (r",?\s*after (?:his|her|their) battle in ", " — "),
        (r",?\s*while an? ([^,]+?) follows you", r" (\1)"),
        (r",?\s*with ([^,]+?) (?:in your party|following you)", r" (\1)"),
        (r"^A Pokémon Breeder in ", "Breeder — "),
        (r"^The doorman of ", ""),
        (r"^The ", ""),
        (r", by Surf$", " (Surf)"),
        (r", lower floor$", " B1F"),
        (r"\(Surf and Waterfall\)", "(Surf/Waterfall)"),
        (r"in Juniper's lab", "Juniper's Lab"),
        (r"at the Aspertia lookout", "Aspertia Lookout"),
        (r", in ", " — "),
        (r", at ", " — "),
    ]
    for pat, rep in _repls:
        s = re.sub(pat, rep, s, flags=re.I)
    s = re.sub(r'\s+', ' ', s).strip(' ,;—')
    # Append short badge tag only if concise & adds context
    if req_tag and req_tag.lower() not in s.lower() and len(s) + len(req_tag) + 3 <= 46:
        s = f'{s} ({req_tag})'
    if len(s) > 48:
        # Trim cleanly at a natural boundary
        cut = s[:46].rsplit(' ', 1)[0].rstrip(' ,;—(')
        s = cut + '…'
    return [f'{cat_icon} {s}||{full_tip}']


_CURATED_ICONS = ('💎', '🔮', '🗝', '👗', '🧬', '⚔', '💊')
def _norm_zone_text(s: str) -> str:
    t = (s or '').split('||', 1)[0].strip().lower()
    t = t.replace('’', "'").replace('‘', "'")
    t = re.sub(r'^[^\w]+', '', t)
    t = re.sub(r'^(?:pickup|hidden|mart|pokémarts?)\s*:\s*', '', t)
    t = re.sub(r'\s*\[(?:hidden|later:[^\]]*)\]', '', t)
    t = re.sub(r'\s*\(visible\s*&\s*hidden\)', '', t)
    t = re.sub(r'\s*[×x]\s*\d+\s*$', '', t)
    t = re.split(r'\s*[—–(,:·]', t, maxsplit=1)[0].strip()
    t = re.sub(r"'s\b", '', t)
    t = re.sub(r'\s+(?:b?\d+f|inner|outer|grounds|lobby|ruins|beach|runway)\s*$', '', t)
    return re.sub(r'\s+', ' ', t).strip()

def _zone_mentioned(base_z: str, chip: str) -> bool:
    if len(base_z) < 4:
        return False
    hay = (chip or '').lower().replace('’', "'").replace('‘', "'")
    hay = re.sub(r"'s\b", '', hay)
    hay = re.sub(r'\s+', ' ', hay)
    return bool(re.search(rf'(?<![a-z0-9]){re.escape(base_z)}(?![a-z0-9])', hay))

def dedupe_item_sources(srcs: list[str]) -> list[str]:
    if len(srcs) <= 1:
        return list(srcs)
    # Pass A: Curated key-item/Mega Stone/Form Item/Costume chips absorb redundant bare 🗺 / 🎒 chips for the same zone
    cur_chips = [s for s in srcs if s and s[0] in _CURATED_ICONS]
    step1: list[str] = []
    for s in srcs:
        if cur_chips and s and s[0] in ('🗺', '🎒'):
            bz = _norm_zone_text(s)
            if any(_zone_mentioned(bz, c) for c in cur_chips):
                continue
        step1.append(s)

    # Pass B: Merge 🎒 Pickup:/Hidden: with matching 🗺 <map_title> for the same base zone & hidden-ness
    bag_entries: list[tuple[int, bool, str, str]] = []  # (idx, is_hidden, qty, base_zone)
    map_entries: list[tuple[int, bool, bool, str, str]] = []  # (idx, is_hidden, is_both, body, base_zone)
    for idx, s in enumerate(step1):
        if s.startswith('🎒 '):
            is_hid = s.startswith('🎒 Hidden:')
            qm = re.search(r'\s*(×\d+)\s*$', s)
            qty = qm.group(1) if qm else ''
            bag_entries.append((idx, is_hid, qty, _norm_zone_text(s)))
        elif s.startswith('🗺 '):
            is_both = '(Visible & Hidden)' in s
            is_hid = '[Hidden]' in s
            body = s[2:].strip()
            body = re.sub(r'\s*\[Hidden\]\s*$', '', body).strip()
            map_entries.append((idx, is_hid, is_both, body, _norm_zone_text(s)))

    drop_idx: set[int] = set()
    replace_map: dict[int, str] = {}
    for b_idx, b_hid, b_qty, b_zone in bag_entries:
        if len(b_zone) < 4:
            continue
        matches = [me for me in map_entries if me[4] == b_zone and (me[2] or me[1] == b_hid)]
        if not matches:
            continue
        # Prefer upgrading matching map chip(s) with Pickup/Hidden prefix & quantity, dropping generic 🎒 chip
        drop_idx.add(b_idx)
        for m_idx, m_hid, m_both, m_body, _ in matches:
            kind_lbl = 'Pickup & Hidden' if m_both else ('Hidden' if b_hid else 'Pickup')
            clean_body = re.sub(r'\s*\(Visible\s*&\s*Hidden\)\s*$', '', m_body).strip()
            hm_m = re.search(r'(\s*\[Later:[^\]]+\])\s*$', clean_body)
            hm_suf = hm_m.group(1) if hm_m else ''
            if hm_m:
                clean_body = clean_body[:hm_m.start()].strip()
            qty_suf = f' {b_qty}' if b_qty else ''
            replace_map[m_idx] = f'🎒 {kind_lbl}: {clean_body}{qty_suf}{hm_suf}'

    step2 = [replace_map.get(i, s) for i, s in enumerate(step1) if i not in drop_idx]

    # Pass B2: If an item has both 🎒 Pickup: <exact> and 🎒 Hidden: <exact> for the same map, combine them
    pickup_by_key: dict[str, tuple[int, str]] = {}
    drop2: set[int] = set()
    rep2: dict[int, str] = {}
    for i, s in enumerate(step2):
        if s.startswith('🎒 Pickup: '):
            rest = s[len('🎒 Pickup: '):].strip()
            pickup_by_key[_norm_zone_text(s)] = (i, rest)
    for i, s in enumerate(step2):
        if s.startswith('🎒 Hidden: '):
            zk = _norm_zone_text(s)
            if zk in pickup_by_key:
                p_idx, p_rest = pickup_by_key[zk]
                h_rest = s[len('🎒 Hidden: '):].strip()
                if p_rest == h_rest:
                    rep2[p_idx] = f'🎒 Pickup & Hidden: {p_rest}'
                    drop2.add(i)
    step3 = [rep2.get(i, s) for i, s in enumerate(step2) if i not in drop2]

    # Pass C: Curated 🛒 Unova PokéMarts absorbs redundant 🛒 PokéMarts / standard-tier 🛒 Mart: chips
    has_curated_unova_mart = any(s.startswith('🛒 Unova PokéMarts') for s in step3)
    out: list[str] = []
    seen: set[str] = set()
    for s in step3:
        if has_curated_unova_mart and (s.startswith('🛒 PokéMarts (') or s.startswith('🛒 Mart: Unlimited Evo Stones')):
            continue
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out
