# Unwritten Verified BGM Track Catalog

Curated track IDs verified against `boundless_black2.nds`, Pokémon Black (`3020..3046`), Heartfelt Gold (`3047..3225`), and Pokémon Platinum (`3368..3586`, see `compat/unwritten/src/unwritten_jukebox.h` and `shared/jukebox_catalog.h`).

---

## Tier 1 — Always Available in Every Unwritten Build (`0..3046`)

### Character Motifs
| ID | SDAT Symbol | Character / Role | Notes |
| ---: | --- | --- | --- |
| `1087` | `SEQ_BGM_E_CHEREN` | Cheren (BW2) | Steady, grounded; BW1 version is `3027` |
| `1088` | `SEQ_BGM_E_BERU` | Bianca (BW2) | Warm, upbeat; BW1 version is `3028` |
| `1091` | `SEQ_BGM_E_N_SWAN` | N (BW2, without Hilbert) | Contemplative, older N |
| `3029` | `SEQ_BGM_E_N` | N + Hilbert (BW1) | Reserve for N and Hilbert sharing a scene |
| `3046` | `SEQ_BGM_N_ROOM` | N's Room (BW1) | Intimate, haunting; quieter alternative to `1091`/`3029` |
| `1092` / `1240` | `SEQ_BGM_E_SAGE` / `SEQ_BGM_E_7_SAGE` | Seven Sages / Old Plasma | Measured ideological exposition |
| `1093` | `SEQ_BGM_E_NEW_G_CIS` | Ghetsis (BW2) | Ghetsis in person only; BW1 version is `3030` |
| `1101` | `SEQ_BGM_E_CHAMPION` | Champion / Iris / Alder | Confident leadership & mentorship |
| `1160` | `SEQ_BGM_E_SHIRONA` | Cynthia | Calm authority |
| `1237` | `SEQ_BGM_E_HUE` | Hugh | Fierce personal drive |
| `1238` | `SEQ_BGM_E_ACHROMA` | Colress | Curious, clinical, unsettling |
| `1239` | `SEQ_BGM_DARK_TRINITY` | Shadow Triad | Sudden stealth appearance / abduction |
| `2432` | `SEQ_MUSIC_EUSINE` | Eusine | Eccentric investigator / Johto lore |
| `2477` | `SEQ_MUSIC_SILVER_MEETS` | Silver (antagonistic) | Use for hostile Johto clashes only; do not reuse after his turn |
| `3034` | `SEQ_BGM_E_HANDSOME` | Looker / Investigation | Tracking clues, stakeouts, infiltration |
| `3042` | `SEQ_BGM_E_FRIEND` | Friends (Cheren & Bianca) | Warm reunion / quiet camaraderie |

### Villain Tension, Ambush & Crisis
| ID | SDAT Symbol | Best Used For | Avoid Using For |
| ---: | --- | --- | --- |
| `3032` | `SEQ_BGM_E_TROUBLE` | **Full-length crisis / ambush / siege escalation** (great replacement for `2460` spam!) | Quiet talks |
| `1266` | `SEQ_BGM_E_PLASMA` | Neo Team Plasma operations & confrontations | Team Rocket scenes |
| `2461` | `SEQ_MUSIC_ROCKET_HIDEOUT` | Giovanni in person & Silph/Rocket HQ core | Stretching across 4+ consecutive zones |
| `1235` / `1236` | `SEQ_BGM_SW_DEMO_AJITO_SHIP` / `FRIGATE` | Industrial stronghold / Power Plant / raid build-up | Quiet towns |
| `3036` | `SEQ_BGM_E_N_CASTLE` | High-stakes castle / portal / climax rise | Routine patrols |
| `2460` | `SEQ_MUSIC_ROCKET_EYE` | **Brief eye-contact sting ONLY** | Multi-beat cutscenes or post-battle dialogue |
| `1127` / `3037` | `SEQ_BGM_EYE_NEO_PLASMA` / `EYE_PLASMA` | **Brief Plasma eye-contact sting ONLY** | Multi-beat cutscenes |

### Emotional, Farewell & Rallying Beats
| ID | SDAT Symbol | Best Used For | Budget |
| ---: | --- | --- | --- |
| `1095` | `SEQ_BGM_E_EMOTION` | Peak act goodbye / major sacrifice | **Max 1 per act** |
| `3033` | `SEQ_BGM_E_LAST` | BW1 Farewell / bittersweet parting / carrying on | Great alternative to `1095` |
| `1242` | `SEQ_BGM_E_EPILOGUE` | Quiet aftermath / resolution / coming home | Epilogue & denouement beats |
| `1103` | `SEQ_BGM_E_KANRANSYA` | Quiet two-person reflection | Intimate talks |
| `3031` | `SEQ_BGM_E_GL_UNION` | **Gym Leaders uniting / Kanto waking up / rallying allies** | Heroic turnarounds |
| `3023` | `SEQ_BGM_N_CASTLE_BRIDGE` | Solemn resolve / walking toward a final confrontation | Pre-climax marches |
| `1001` | `SEQ_BGM_SILENCE_FIELD` | Power-down, shock, held breath before reveal | **Max 1 per scene** (2 in rituals) |

### Mystery, Time Travel, Frozen Unova & Sacred Places
| ID | SDAT Symbol | Best Used For | Notes |
| ---: | --- | --- | --- |
| `1241` | `SEQ_BGM_E_C08_ICE` | Frozen Unova / Kyurem freeze aftermath | Better cutscene cue than cave loop `1079` |
| `1269` / `1270` / `1271` | `SEQ_BGM_EV_GIANTHOLE_01..03` | Giant Chasm / Kyurem / Fracture cutscenes | Native Gen 5 Giant Chasm event cues |
| `1079` | `SEQ_BGM_D_05` | Giant Chasm Cave zone ambiance | Keep primarily for Giant Chasm itself |
| `1094` | `SEQ_BGM_E_INISHIE` | Ancient dragon lore / sacred history | Calm, mythic exposition |
| `2478` | `SEQ_MUSIC_SINJOH_RUINS` | Celebi shrine / time anomaly / ancient mystery | Ideal for Ilex Shrine / time rifts |
| `2481` | `SEQ_MUSIC_ULTRA_SPACE` | Fracture / interdimensional rift | Surreal distortion beats |
| `2418` / `2419` | `SEQ_MUSIC_BELLCHIME_TRAIL` / `BELL_TOWER` | Bell Tower approach & roof ambiance | **Use `2419` for Bell Tower Roof, NOT `1095` or `2435`** |
| `2427` / `2448` | `SEQ_MUSIC_DANCE_THEATER` / `KIMONO_DANCE` | Ecruteak Dance Theater & Kimono ritual | Authentic Ecruteak ceremony |
| `2430` | `SEQ_MUSIC_DRAGONS_DEN` | Dragon's Den zone & shrine | Distinct from `2454` Mt. Mortar |
| `2438` | `SEQ_MUSIC_JOHTO_GYM` | Gen 2 / Kanto Gym interior fallback | **Use instead of `2462` Route 27 for Gyms** |

### Battle Themes (For `UNWRITTEN_ACT3_BATTLE_BGM`, Never Dialogue)
| ID | SDAT Symbol / Name | Use For |
| ---: | --- | --- |
| `2443` | `SEQ_MUSIC_JOHTO_TRAINER` | Standard Johto trainers |
| `2459` | `SEQ_MUSIC_ROCKET_BATTLE` | Team Rocket grunts / executives |
| `2476` | `SEQ_MUSIC_SILVER` | Silver battles |
| `1288` (`0x0508`) | `Kimono Girls (HGSS)` | **Ecruteak Dance Theater Kimono Girls (`1214..1218`)** |
| `1257` / `1267` | `SEQ_BGM_VS_NEO_PLASMA` / `VS_ELITE_PLASMA` | Neo Plasma grunts / veterans & Triad |
| `1245` / `1246` | `SEQ_BGM_VS_RG_LEADER` / `VS_RG_CHAMP` | Kanto Gym Leaders / Blue / Giovanni (Gym Leader) |
| `2435` | `SEQ_MUSIC_HO_OH` | **Ho-Oh battle ONLY** (never dialogue!) |

---

## Tier 2 — Heartfelt Gold Tracks (`3047..3225`, Optional ROM)

Only use when Heartfelt Gold audio is guaranteed (`connected=True`), or pair with a Tier 1 fallback:

| ID | SDAT Symbol | Name / Best Use |
| ---: | --- | --- |
| `3132` | `SEQ_GS_E_RIVAL2` | **Silver Returns** — calmer post-redemption Silver (Elm's Lab / Tohjo) |
| `3137` | `SEQ_GS_SENKYO` | **Radio Takeover** — occupied Radio Tower / Rocket Kanto stronghold |
| `3138` | `SEQ_GS_E_LINEAR` | **Magnet Train** — Saffron ↔ Goldenrod train sequence |
| `3208` | `SEQ_GS_E_HOUOU` | **Ho-Oh Appears** — Bell Tower Roof summon / relighting cutscene |
| `3206` / `3207` | `SEQ_GS_E_MAIKO_MAI` / `MAIKO_THEME` | Kimono Girls dance & theme |
| `3108` | `SEQ_GS_GYM` | Authentic HGSS Gym interior (Kanto Gyms) |
| `3109` | `SEQ_GS_UTSUGI_RABO` | Elm's Lab interior |
| `3148` / `3149` | `SEQ_GS_E_MINAKI` / `IBUKI` | Eusine / Clair event cues |
| `3211` | `SEQ_GS_D_SHINTO` | Sinjoh Ruins (HG arrangement) |

---

## Tier 3 — Platinum / Sinnoh Tracks (`3368..3586`, `sinnoh*.py`)

Runtime check: `sinnoh_audio_ready()` in `compat/unwritten/src/unwritten_campaign.c`.

| ID | Name | Best Use in Sinnoh Cutscenes |
| ---: | --- | --- |
| `3564` | Looker's Theme | Looker investigations (Jubilife, Veilstone, Stark Mountain) |
| `3431` | Galactic HQ | Team Galactic confrontation / HQ scenes |
| `3434` | Lake Trio | Uxie / Mesprit / Azelf lake events |
| `3435` / `3436` | Coronet Peak / Spear Pillar | Mt. Coronet climax & Cyrus summit |
| `3554` | Distortion World | Giratina / Distortion World events |
| `3444` | Old Chateau | Spooky / Rotom / Darkrai beats |
| `3452` | Rowan's Lab | Professor Rowan briefings |
| `3488` | Rival Barry (battle) | Barry battle (auto-mapped by class `103` in `unwritten_campaign.c`) |
| `3484` / `3498` / `3487` | Cyrus / Commander / Galactic (battle) | Auto-mapped by class in `unwritten_campaign.c` |
| `3486` | Cynthia (battle) | Auto-mapped by class `215` in `unwritten_campaign.c` |
