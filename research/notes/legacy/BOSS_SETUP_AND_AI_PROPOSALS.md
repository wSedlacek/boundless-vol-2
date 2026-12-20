# Boss setup density & Cascade White AI proposals

Research date: 2026-12-15. **Proposals only** — do **not** treat this file as authorization to edit `trainers_*.json` without a separate balance pass. Addresses backlog **#26–#28, #31, #33, #34**.

Baselines: [TRACKED_HACKS_FULL_REPORT.md](TRACKED_HACKS_FULL_REPORT.md), [ECONOMY_STATUS_AND_SETUP_AUDIT.md](ECONOMY_STATUS_AND_SETUP_AUDIT.md) (0 trainer Power Herbs), [TEAM_DESIGN_CASE_STUDIES.md](../TEAM_DESIGN_CASE_STUDIES.md) §8–9, [DESIGN_DECISION_LOG.md](DESIGN_DECISION_LOG.md), [DIFFICULTY_MODE_COPY.md](../redux/DIFFICULTY_MODE_COPY.md).

---

## 1. Setup density today vs Heartfelt (#26)

| Cohort | Setup-mon % (milestone / documented) |
| --- | ---: |
| Heartfelt Gold (ingested) | **~55.9%** (`tracked_hacks_stats.json`) |
| Boundless Unova gyms Normal | **~18.9%** of party slots (7/37) — 6/8 gyms have ≥1 setup mon |
| Boundless Unova gyms Challenge | **~22.7%** (10/44) — still 6/8 gyms |

**Read:** Redux already puts Work Up / Rock Polish / Nasty Plot / Swords Dance / Dragon Dance / Shell Smash on gyms, but density is **~⅓ of Heartfelt**. Goal is selective density toward Heartfelt *feel* **without Kaizo** (no heal spam, no BrightPowder/OHKO — Law 3).

### Proposed density lifts (docs only)

| Boss | Mode | Proposal | Why (non-Kaizo) |
| --- | --- | --- | --- |
| Roxie | Challenge | Keep Speed Boost Whirlipede; add **one** clear setup sponsor on Glimmet/Koffing (Rock Polish or Acid Armor) so Toxic Spikes engine has a visible turn | Challenge already drops setup vs Normal Glimmet — restore telegraph |
| Burgh | Normal | Optional **Swords Dance** on Leavanny *or* Quiver on Ribombee only if playtest finds Sticky Web alone too static | Challenge already denser |
| Skyla | Both | Tailwind lead is engine; add **Dragon Dance** on Mega Altaria (Challenge note already implies DD) consistently on Normal support slot | Matches CW setup scripts |
| Marlon | Both | Shell Smash Carracosta already present — keep; avoid stacking second Shell Smash | Density OK; prefer Power Herb elsewhere |

Target: **~30–35%** setup-mon on Unova gyms (still well under Heartfelt 56%) via **2–3** intentional adds, not blanket SD spam.

---

## 2. Hazards + pivots stay; add setup sponsors (#27)

**Keep (already strong):**

- Burgh Sticky Web, Roxie Toxic Spikes / Toxic Debris
- Elesa Volt Switch chains, Clay/Skyla/Drayden/Marlon U-turn / Flip Turn pivots

**Add (sponsor items, not more hazards):**

| Item / move | Mart gate | Proposed boss use |
| --- | --- | --- |
| **Power Herb** | Mistralton specialty **Split 5** | Post-Skyla bosses only (see §3) |
| White / Mental Herb | Driftveil Split 4 | Already on some parties; prefer Drayden Overheat / Marlon rain specials |
| Light Clay | Mall Nine Split 7 | Optional E4 screens partner — not gym spam |

Do **not** pile dual hazards + dual setup on the same early gym.

---

## 3. Cascade White AI engines (#28) — concrete proposals

CW scripts already reward BP, smart U-turn/Volt Switch, Power Herb two-turn KOs, Pursuit, and doubles ally combos ([TEAM_DESIGN_CASE_STUDIES.md](../TEAM_DESIGN_CASE_STUDIES.md) §8). Redux gym scan (structural):

| Engine | Unova gyms today | Gap |
| --- | --- | --- |
| Volt Switch / U-turn | Elesa heavy; Clay/Skyla/Drayden/Marlon present | Good |
| Baton Pass | **0** on Unova gyms | Intentional hole |
| Power Herb charge nukes | **0** held Power Herbs in all trainer specs | Mart ready, bosses absent |
| Pursuit | **0** on Unova gyms | Hole vs fragile pivots |
| Flip Turn | Marlon Barraskewda | Good rain synergy |

### Proposed engines (example kits — **not** shipped)

#### A. Power Herb Solar Blade / Phantom Force (Heartfelt Morty port — #34)

| Field | Proposal |
| --- | --- |
| **Milestone** | **Skyla rematch** *or* post-Mistralton rival / Plasma midboss (first fight **after** Split 5 mart) |
| **Primary** | Grass/Ghost or Ghost/Dragon `@ Power Herb` with **Solar Blade** and/or **Phantom Force** (+ optional Swords Dance) |
| **Support** | Drought or Grassy Terrain partner so AI weather/terrain + Power Herb KO bonus fires cleanly |
| **Player fairness** | Power Herb sold at Mistralton **before** Skyla — player can mirror the puzzle; Challenge can run Life Orb Swanna ace unchanged |
| **Anti-Kaizo** | One Power Herb mon, not three; no Focus Sash + Power Herb + priority stack |

*Documented Heartfelt reference:* Morty Dhelmise/Drakloak Power Herb kits in [UNBOUND_HEARTFELT_STATS.md](UNBOUND_HEARTFELT_STATS.md).

#### B. Baton Pass sponsor (Script 2)

| Field | Proposal |
| --- | --- |
| **Milestone** | **Drayden** support slot *or* Opelucid Plasma grunt foreshadow |
| **Kit** | Speed/bulk setup mon with **Baton Pass** into Haxorus / Kommo-o |
| **Note** | AI refuses setup into Unaware — curriculum Fairy answers (Clefable) remain valid |

#### C. Pursuit trap (Script 1)

| Field | Proposal |
| --- | --- |
| **Milestone** | **Grimsley** (already Dark pivot fantasy) or late **Hugh** |
| **Kit** | Tyranitar / Weavile / Absol line with **Pursuit** + pivot partner |
| **Fairness** | Telegraph with gym trainer foreshadow; no surprise Choice Scarf Pursuit on Gym 1 |

#### D. Elesa / Roxie CW polish (#34)

| Boss | Proposal |
| --- | --- |
| **Elesa** | Keep Volt Switch brain; Challenge Toxtricity already helps. Optional: one **Parting Shot** Liepard-style pivot on a *Plasma* fight, not Elesa herself |
| **Roxie** | Preserve Toxic Spikes → Venoshock; Challenge Eviolite Whirlipede is the anti-KO twist — do not replace with Power Herb |

---

## 4. Challenge vs Normal documentation (#31)

**Decision (already logged):** Challenge uses **documented alternate trainer IDs** + zone offsets + `TR3D` tier — **not** a silent smarter AI brain. Same Cascade White evaluator on both modes ([DESIGN_DECISION_LOG.md](DESIGN_DECISION_LOG.md), [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md)).

### Unova gym roster delta table (structural)

| Gym | Normal ID | Challenge ID | N size → C size | Challenge-only species (examples) | Ace item delta (N → C) |
| --- | ---: | ---: | --- | --- | --- |
| Cheren | 156 | 764 | 3 → 4 | Aipom | Oran → Sitrus |
| Roxie | 157 | 765 | 4 → 5 | Koffing, Sneasel (vs Normal Toxel) | Sitrus → Eviolite |
| Burgh | 154 | 766 | 4 → 5 | Vivillon | Sitrus → Life Orb |
| Elesa | 153 | 767 | 5 → 6 | Toxtricity | Magnet → Life Orb |
| Clay | 158 | 768 | 5 → 6 | Donphan, Mudsdale (vs Krokorok) | Excadrite → Excadrite |
| Skyla | 155 | 769 | 5 → 6 | Braviary | Expert Belt → Life Orb |
| Drayden | 159 | 770 | 5 → 6 | Kommo-o | Lum → Focus Sash |
| Marlon | 160 | 771 | 6 → 6 | Kingdra (vs Wailord) | Sitrus → Leftovers |

**Also Challenge-only:** Unova **+1…+4** native zone level offsets; late splits prefer **508 EV** competitive spreads. Johto often **shares** trainer IDs and differentiates via **+4** caps/levels ([DIFFICULTY_MODE_COPY.md](../redux/DIFFICULTY_MODE_COPY.md)).

**Copy rule:** Never describe Challenge as “the AI gets meaner.” Say **harder teams + levels + spreads, same rules and AI**.

---

## 5. Doubles ally-synergy bosses (#33)

CW **Script 7** rewards spread + ally immunity, Weakness Policy / Justified self-procs, and ally Gastro Acid / Skill Swap / Entrainment.

| Existing doubles-ish touchpoint | Proposal |
| --- | --- |
| **Ingo & Emmet tag** (curriculum Split 3) | Add one explicit ally synergy: e.g. partner with **Lightning Rod / Motor Drive** beside Discharge, or WP proc on ally | 
| **Hugh tag Plasma plank** | Skill Swap / Entrainment tutorial beat (optional, low stakes) |
| **E4 / postgame doubles rematch** | Best home for full Script 7 showcase (Weakness Policy Lucario + ally Fighting move) — keep story gyms singles-clean |

**Do not** convert main Unova gyms to doubles solely for Script 7.

---

## 6. Case-study ports checklist (#34)

| Port | Source | Boundless proposal status |
| --- | --- | --- |
| Heartfelt Morty Power Herb | HG Morty Dhelmise/Drakloak | **§3A** — post–Mistralton boss; **proposals only** |
| Unbound Inverse | Unbound gimmick fight | **Defer** unless HUD + AI agree (#29); no silent type-chart swap |
| CW Roxie / Elesa | Cascade White 2 | Roxie hazards + Elesa Volt Switch **already**; polish only |

---

## 7. Suggested implementation order (when balance work is approved)

1. Pick **one** Power Herb showcase (Skyla rematch or Plasma midboss) — single documented example.
2. Add **Pursuit** to Grimsley Challenge support (low story risk).
3. Optional **Baton Pass** foreshadow into Drayden.
4. Re-measure setup-mon %; stop at ~30–35% Unova gym slots.
5. Update Strategy Guide boss pages + this file’s “shipped” column.

Until then, keep trainer JSON unchanged; economy already sells Power Herb at Split 5 for *player* prep.
