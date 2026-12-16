# Per-boss AI checklist — Cheren / Roxie / Elesa / Skyla (#41)

Research date: 2026-12-15. Filled template from curriculum **gimmicks** + [ECONOMY_STATUS_AND_SETUP_AUDIT.md](ECONOMY_STATUS_AND_SETUP_AUDIT.md). AI product rules: [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md). Guide surface: [BOSS_DOSSIER_AI_NOTES.md](BOSS_DOSSIER_AI_NOTES.md).

**Template fields:** gimmick · AI will actually fire · shop answers before fight · Hard/Challenge = rules+roster only? · Illusion/Choice/switch relevance · open gaps.

---

## Cheren (Aspertia) — Cap 13

| Field | Notes |
| --- | --- |
| **Gimmick** | Work Up tempo + STAB Normal burst (Lillipup-line ace + Bite coverage) |
| **AI fires** | Setup (Work Up) then STABs; Cascade scores setup when it enables KOs |
| **Shops** | Early Pecha/Chesto (Aspertia/Floccesy); **no Lum yet** — status light |
| **Challenge** | Alternate trainer ID; same AI brain; harder spreads / levels — **not** silent AI buff |
| **Illusion / Choice** | Unlikely on Gym 1; switch AI still runs for pivots if present |
| **Gaps** | `ai_preferences` / `status_berry_answers` empty in prep JSON — fill when expanding dossiers |

---

## Roxie (Virbank) — Cap 18

| Field | Notes |
| --- | --- |
| **Gimmick** | Toxic Spikes + Venoshock payoff (Glimmet/Koffing → Whirlipede ace) |
| **AI fires** | Hazard set + status; Venoshock payoff after poison |
| **Shops** | Virbank/Castelia specialty brings **Sitrus + Lum** in this band — status answers online |
| **Challenge** | Roster/ID swap; rules identical to Normal (Set, no bag, Edge) |
| **Illusion / Choice** | Low; watch Toxic Spikes + switch-in poison interactions |
| **Gaps** | Playtest affordability of Lum before status spike (#21 follow-up) |

---

## Elesa (Nimbasa) — Cap 30

| Field | Notes |
| --- | --- |
| **Gimmick** | Volt Switch pivot chains + Electric Terrain → Zebstrika ace (Flame Charge coverage) |
| **AI fires** | Pivot moves score highly under Cascade; terrain burst when set |
| **Shops** | Lum available since Castelia specialty; Ground answers from wild/trades; BP Power items unlock ~3 badges |
| **Challenge** | Same AI; heavier pivots / spreads |
| **Illusion / Choice** | Choice items possible on Electric attackers — validate choiced lock switches ([VALIDATION_AI_HOOKS.md](VALIDATION_AI_HOOKS.md)) |
| **Gaps** | Document intended Ground / thick-skin counters in guide without full roster dump |

---

## Skyla (Mistralton) — Cap 41

| Field | Notes |
| --- | --- |
| **Gimmick** | Tailwind hyper-offense + Skarmory/Talonflame pivots → Swanna / Mega Altaria ace |
| **AI fires** | Tailwind + priority/HO; pivots; Mega if stone timing met |
| **Shops** | **Mistralton specialty: Power Herb** — stocked, but **0** trainer Power Herb held items in JSON (economy audit gap vs CW engines) |
| **Challenge** | Same AI; Expect Tailwind/HO to be sharper |
| **Illusion / Choice** | Scarf / Band flyers — Choice switch hooks matter; Illusion rare |
| **Gaps** | Intentional Power Herb boss engines still open (#26–#28 / #34); guide should not imply enemies use Power Herb today |

---

## Shared checklist (all four)

- [ ] Guide dossier shows **gimmick + 2–3 answers**, not full roster spoilers ([GYM_GUIDE_TIPS_PROPOSAL.md](GYM_GUIDE_TIPS_PROPOSAL.md)).
- [ ] Difficulty callout: Challenge = **harder teams/levels**, same Cascade brain ([DIFFICULTY_MODE_COPY.md](../redux/DIFFICULTY_MODE_COPY.md)).
- [ ] Mart answers listed match ECONOMY audit timing.
- [ ] Optional: fill `ai_preferences` / `status_berry_answers` / `held_items_marts` in prep JSON.
