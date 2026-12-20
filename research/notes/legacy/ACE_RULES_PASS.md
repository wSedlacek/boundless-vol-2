# Ace rules pass — Unova gyms

Research date: 2026-12-15. Documentary checklist against [TEAM_DESIGN_CASE_STUDIES.md](../TEAM_DESIGN_CASE_STUDIES.md) §9 (**Five Rules of an Unforgettable Signature Pokémon**), applied to `data/redux/trainers_unova.json` + `curriculum.json`. Addresses backlog **#30**.

**Legend:** ✅ meets intent · ⚠️ partial / watch · ❌ misses rule (proposal only — no JSON edits here).

Canonical Unova aces (Cascade White / Gen 5 identity): Cheren **Herdier-line**, Roxie **Whirlipede**, Burgh **Leavanny**, Elesa **Zebstrika**, Clay **Excadrill**, Skyla **Swanna**, Drayden **Haxorus**, Marlon **Jellicent**.

---

## Checklist definitions

| # | Rule | Pass criteria (this pass) |
| ---: | --- | --- |
| 1 | **Canonical ace** | Final slot is the iconic species (or mid-stage of that line). Supporting Mega OK in slots 1–5; Mega *on* ace only if that ace has a signature Mega (Clay Excadrill, etc.). |
| 2 | **Level spotlight** | Ace level ≥ every teammate; prefer **+1** vs prior max. |
| 3 | **Anti-KO twist** | Ace held item or ability that prevents free OHKO / status delete (Sash, Lum, resist berry, Eviolite, Mega stone, Scrappy, Speed Boost, etc.). |
| 4 | **Engine payoff** | Ace cashes the team gimmick (Web → cleaner; Sand → Sand Rush; Rain → Water Absorb closer; Volt Switch chain → Zebstrika; etc.). |
| 5 | **Climax slot** | Ace is **last** party member (Gen 5 final-mon music / dialogue beat). |

---

## Per-gym results

### Cheren (Aspertia) — cap 13 — IDs 156 / 764

| Rule | Normal | Challenge | Notes |
| ---: | --- | --- | --- |
| 1 Canonical | ✅ Lillipup (Herdier-line) | ✅ Lillipup | Mid-stage intentional at cap 13 |
| 2 Level +1 | ✅ 13 vs 12 | ✅ 13 vs 12 | |
| 3 Anti-KO | ⚠️ Oran | ✅ Sitrus + Intimidate | Normal Oran is weak sustain; Scrappy is the coverage twist |
| 4 Engine | ✅ Work Up payoff | ✅ Work Up + Retaliate | Matches gimmick |
| 5 Last slot | ✅ | ✅ | |

**Verdict:** Pass. Optional later polish: Normal ace berry → Sitrus if early economy allows.

---

### Roxie (Virbank) — cap 18 — IDs 157 / 765

| Rule | Normal | Challenge | Notes |
| ---: | --- | --- | --- |
| 1 Canonical | ✅ Whirlipede | ✅ Whirlipede | |
| 2 Level +1 | ✅ | ✅ | |
| 3 Anti-KO | ✅ Sitrus + Speed Boost | ✅ **Eviolite** + Speed Boost | Challenge stronger twist |
| 4 Engine | ✅ Venoshock after TSpikes | ✅ Venoshock / Poison Fang | Challenge drops Toxic Spikes on ace — engine lives on leads |
| 5 Last slot | ✅ | ✅ | |

**Verdict:** Pass. Challenge ace is the textbook Eviolite mid-stage closer.

---

### Burgh (Castelia) — cap 24 — IDs 154 / 766

| Rule | Normal | Challenge | Notes |
| ---: | --- | --- | --- |
| 1 Canonical | ✅ **Leavanny** last; Mega Scizor **support** | ✅ same | Correct “elevate canonical, Mega in 4–5” pattern |
| 2 Level +1 | ✅ | ✅ | |
| 3 Anti-KO | ✅ Sitrus + Sharpness | ⚠️ Life Orb (glass) + SD | Challenge trades bulk for lethality — watch playtest |
| 4 Engine | ✅ Sticky Web → cleaner | ✅ Web + SD Leavanny | |
| 5 Last slot | ✅ | ✅ | |

**Verdict:** Pass on Rule 1 (historical BB2 Mega-as-ace mistake is **fixed**). Challenge Life Orb ace is intentional glass cannon — flag for fairness, not identity.

---

### Elesa (Nimbasa) — cap 30 — IDs 153 / 767

| Rule | Normal | Challenge | Notes |
| ---: | --- | --- | --- |
| 1 Canonical | ✅ Zebstrika; Mega Eelektross support | ✅ same | |
| 2 Level +1 | ✅ | ✅ | |
| 3 Anti-KO | ⚠️ Magnet (offense) | ⚠️ Life Orb | Coverage via Flame Charge / Flare Blitz is the “twist,” not a sash |
| 4 Engine | ✅ Volt Switch chain → ace | ✅ same + Toxtricity | |
| 5 Last slot | ✅ | ✅ | |

**Verdict:** Pass identity/engine. Anti-KO is **coverage/tempo** rather than sash — acceptable if Gym Guide telegraphs pivots; optional White Herb / Wacan later if playtests show free Ice deletes.

---

### Clay (Driftveil) — cap 35 — IDs 158 / 768

| Rule | Normal | Challenge | Notes |
| ---: | --- | --- | --- |
| 1 Canonical | ✅ Mega **Excadrill** ace | ✅ Mega Excadrill ace | Signature Mega *on* canonical ace — rule allows |
| 2 Level +1 | ✅ | ✅ | |
| 3 Anti-KO | ✅ Mega + Sand Rush | ✅ same | |
| 4 Engine | ✅ Sand Stream → Sand Rush SD | ✅ same (+ Gliscor/Donphan pressure) | |
| 5 Last slot | ✅ | ✅ | |

**Verdict:** Strong pass — reference implementation of rules 1–5.

---

### Skyla (Mistralton) — cap 41 — IDs 155 / 769

| Rule | Normal | Challenge | Notes |
| ---: | --- | --- | --- |
| 1 Canonical | ✅ Swanna; Mega Altaria support | ✅ same | |
| 2 Level +1 | ✅ | ✅ | |
| 3 Anti-KO | ⚠️ Expert Belt | ⚠️ Life Orb | No Guard Hurricane is the fairness twist (accuracy), not bulk |
| 4 Engine | ✅ Tailwind / Gale Wings stage | ✅ Scarf Defiant Braviary + Swanna | |
| 5 Last slot | ✅ | ✅ | |

**Verdict:** Pass identity. Consider resist berry or Sitrus on Normal if Hurricane/Hydro Pump glass feels swingy in #71.

---

### Drayden (Opelucid) — cap 47 — IDs 159 / 770

| Rule | Normal | Challenge | Notes |
| ---: | --- | --- | --- |
| 1 Canonical | ✅ Haxorus; Mega Drampa support | ✅ same | |
| 2 Level +1 | ✅ | ✅ | |
| 3 Anti-KO | ✅ **Lum** + Mold Breaker | ✅ **Focus Sash** + Mold Breaker | Textbook rule 3 |
| 4 Engine | ✅ DD payoff after Dragon pressure | ✅ DD + Scarf Flygon stage | |
| 5 Last slot | ✅ | ✅ | |

**Verdict:** Strong pass.

---

### Marlon (Humilau) — cap 52 — IDs 160 / 771

| Rule | Normal | Challenge | Notes |
| ---: | --- | --- | --- |
| 1 Canonical | ✅ Jellicent; Mega Starmie support | ✅ same | |
| 2 Level +1 | ✅ 52 vs 51 | ✅ | |
| 3 Anti-KO | ✅ Sitrus + Water Absorb | ✅ Leftovers + Water Absorb | |
| 4 Engine | ✅ Rain → Water Absorb / Spout closer | ✅ Rain + Hex/WoW Jellicent | Challenge Hex package = status engine payoff |
| 5 Last slot | ✅ | ✅ | |

**Verdict:** Strong pass.

---

## Summary scoreboard

| Gym | Canonical | +1 Lv | Anti-KO | Engine | Last slot | Overall |
| --- | :---: | :---: | :---: | :---: | :---: | --- |
| Cheren | ✅ | ✅ | ⚠️/✅ | ✅ | ✅ | Pass |
| Roxie | ✅ | ✅ | ✅ | ✅ | ✅ | Pass |
| Burgh | ✅ | ✅ | ✅/⚠️ | ✅ | ✅ | Pass |
| Elesa | ✅ | ✅ | ⚠️ | ✅ | ✅ | Pass (watch anti-KO) |
| Clay | ✅ | ✅ | ✅ | ✅ | ✅ | Pass |
| Skyla | ✅ | ✅ | ⚠️ | ✅ | ✅ | Pass (watch bulk) |
| Drayden | ✅ | ✅ | ✅ | ✅ | ✅ | Pass |
| Marlon | ✅ | ✅ | ✅ | ✅ | ✅ | Pass |

**Headline:** Unova gyms **preserve canonical final aces** with supporting Megas — the old “Mega displaced Leavanny/Zebstrika/Swanna” failure mode is **not** present in current `trainers_unova.json`. Remaining gaps are mostly **Normal anti-KO item strength** (Cheren Oran, Elesa/Skyla offense items), not identity.

**Follow-ups:** Blind feel on Burgh Challenge Life Orb Leavanny and Skyla No Guard glass (#71); optional berry pass — proposals in [BOSS_SETUP_AND_AI_PROPOSALS.md](BOSS_SETUP_AND_AI_PROPOSALS.md), not auto-applied here.
