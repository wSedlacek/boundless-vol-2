#!/usr/bin/env python3
"""
Seed creator design-intent notes (design_notes) and representative milestone curriculum
examples (milestone_curriculum) gathered from official docs, changelogs, and design essays.
"""
import json
import sqlite3

from research.scripts.init_db import init_db, DEFAULT_DB_PATH

DESIGN_NOTES = [
    # Legacy Series
    ('crystal_legacy', 'level_curve', 'Fix Johto flat level curve & late Johto-mon gating',
     'Vanilla GSC flattens between Badges 4-7 and hides native Johto mons (Houndour, Larvitar, Murkrow, Sneasel, Misdreavus) in post-game Kanto. Crystal Legacy moves native Johto lines into early/mid Johto routes and smooths trainer levels so a core team progresses without grinding.',
     'https://github.com/cRz-Shadows/Pokemon_Crystal_Legacy', 'official_doc'),
    ('emerald_legacy', 'encounters', 'Consistent route trainers & balanced late-game water pacing',
     'Route trainers use cohesive, predictable move pools rather than cheap RNG cheese (like random OHKO moves), and late-game Hoenn water routes are diversified so encounter and trainer fatigue does not set in.',
     'https://github.com/cRz-Shadows/Pokemon_Emerald_Legacy', 'official_doc'),
    ('yellow_legacy', 'moves', 'Fix weak types via targeted move buffs instead of engine bloat',
     'Rather than adding modern mechanics, Yellow Legacy fixes broken Gen 1 types (Bug, Ghost, Dragon, Fighting) by adjusting move base power, accuracy, and early learnset timing so weak lines earn real STAB before mid-game.',
     'https://github.com/cRz-Shadows/Pokemon_Yellow_Legacy', 'official_doc'),
    ('xy_legacy', 'level_curve', 'Rebalance the entire curve so EXP. All feels intentional, not broken',
     'X & Y Legacy reworks Kalos progression, trainer levels, and team rosters from top to bottom so always-on EXP. All becomes an intentional, rewarding progression system rather than trivializing the game.',
     'https://github.com/cRz-Shadows/Pokemon_XY_Legacy', 'readme'),
    ('xy_legacy', 'trainers', 'Cohesive signature-mechanic Gyms + town counterplay trades/gifts',
     'Every Kalos Gym Leader owns a distinct mechanical identity (Grant Smooth Rock Sand + Reflect, Korrina Regenerator Baton Pass + Power-Up Punch + Unburden Hawlucha, Valerie Aroma Veil Trick Room + White Herb Azumarill + Mega Mawile, Wulfric Hail + Custap Sturdy Avalugg) while placing targeted trades (e.g. Bergmite before Viola, Rotom before Wulfric) in nearby towns.',
     'https://pokemonlegacy.com/xy-legacy/battles', 'official_doc'),
    ('xy_legacy', 'abilities', 'Prefer surgical ability/movepool upgrades over heavy retyping',
     'Unlike Drayano/Buffel Saft (54-60% retypes on changed mons), X & Y Legacy preserves vanilla typings while lifting weak mons via smart ability upgrades (e.g. Avalugg Filter/Sturdy, Gogoat Reckless, Wigglytuff Competitive, Drifblim Unburden) and early-game move power fixes.',
     'https://pokemonlegacy.com/xy-legacy/pokedex', 'official_doc'),
    ('eternal_x_wilting_y', 'trainers', 'Competitive weather/terrain/screens/resist-berry boss puzzles',
     'Buffel Saft builds full 6-mon milestone rosters where leads set field conditions (Smooth Rock, Light Clay screens, Electric Terrain), middle slots carry type-resist berries (Rindo/Shuca/Occa) to punish mono-sweeps, and aces anchor with Mega Evolution or speed control.',
     'https://github.com/hzla/Dynamic-Calc/blob/master/backups/exwy.js', 'official_doc'),
    (None, 'encounters', 'Curate encounters over National Dex bloat (Run & Bun / Dekzeh lesson)',
     'Dekzeh deliberately curates encounter tables rather than dumping every species randomly onto routes: every slot should earn its place by contributing a distinct tactical niche or counterplay tool for upcoming splits.',
     None, 'design_principle'),
    (None, 'trainers', 'Mechanically distinct boss identities over passive monotype walls (Unbound / Skeli lesson)',
     'Skeli designs gyms around distinct battle identities (weather, speed control, field hazards, status/terrain) so brute-forcing a single super-effective type never solves the whole fight; multiple creative counter-strategies remain viable.',
     None, 'design_principle'),

    # Cascade White 2
    ('cascade_white_2', 'trainers', 'Synergistic boss puzzles with full transparency via Battle Scan',
     'Cascade White 2 treats milestone battles as tactical team-building exams (weather, pivoting, setup/baiting, real held items, upgraded AI damage & switch-in calc) while pairing that difficulty with Battle Scan so players can read opponent sets in-game instead of alt-tabbing to spreadsheets.',
     'https://github.com/GabrielGroenendaal/CascadeWhite2CodeInjection', 'source_comment'),
    ('cascade_white_2', 'abilities', 'Buff underperforming abilities & standardize contact/weather counters',
     'Weak or niche abilities are upgraded or swapped onto struggling lines so every encounter has a distinct tactical niche (e.g. defensive pivots, weather counters, contact punishers) rather than purely higher BST.',
     'https://github.com/GabrielGroenendaal/CascadeWhite2CodeInjection', 'source_comment'),

    # Blaze Black 2 / Volt White 2 Redux
    ('bb2_redux_1_4', 'difficulty', 'Distinct Easy / Normal / Challenge tuning in the B2W2 engine',
     'Drayano & AphexCubed differentiate Challenge Mode not just by level bumps, but by adding extra team members, competitive held items, synergy leads, and smarter movesets while keeping Normal accessible and Easy forgiving.',
     'https://github.com/hzla/Dynamic-Calc/blob/master/backups/bb2redux1-4.js', 'official_doc'),
    ('bb2_redux_1_4', 'species', 'Targeted retyping & BST lifts for forgotten lines',
     'Struggling lines receive clean identity upgrades (e.g. Serperior Grass/Dragon, Samurott Water/Fighting, Emboar Reckless, Cut -> 60 BP Grass, Strength -> Rock) that immediately expand team-building options without power-creeping pseudos.',
     'https://github.com/hzla/Dynamic-Calc/blob/master/backups/bb2redux1-4.js', 'official_doc'),

    # Renegade Platinum
    ('renegade_platinum', 'encounters', 'Rich early encounter toolboxes before milestone walls',
     'Gives players multiple tactical answers before every early spike (e.g. gifts, early Fairy/Steel/Water/Grass coverage before Roark, Mars Purugly, and Gardenia) so even restrictive Nuzlocke boxes can solve bosses through planning.',
     'https://github.com/hzla/Dynamic-Calc/blob/master/backups/rp.js', 'official_doc'),

    # Radical Red
    ('radical_red_4_1', 'species', 'Make every Gen 1-9 final evolution viable without breaking tiers',
     'Systematically lifts low-BST final evolutions into ~480-525 BST or gives them signature abilities/typings/moves so players can draft creative counters to each boss rather than defaulting to the same 6 top-tier OU staples.',
     'https://github.com/JwowSquared/Radical-Red-Pokedex', 'official_doc'),
    ('radical_red_4_1', 'difficulty', 'Modular roster swapping & anti-cheese enforcement on Hardcore',
     'Higher difficulty modes enforce Set style, level caps, and no bag items so boss puzzles test defensive pivoting, immunities, speed control, and counterplay rather than Potion/X-Item/over-leveling brute force.',
     'https://github.com/JwowSquared/Radical-Red-Pokedex', 'official_doc'),

    # X & Y Legacy (Legacy Team / SmithPlays)
    ('xy_legacy', 'trainers', 'Cohesive single-mechanic Gyms + Mega Evolution from Gym 4 onward',
     'Every Kalos Gym runs one readable strategy (Grant: Smooth Rock Sandstorm + Reflect; Korrina: Fake Out + Power-Up Punch + Baton Pass -> Unburden Hawlucha; Clemont: Levitate Rotom + Dry Skin Heliolisk plugging Ground weakness; Valerie: Aroma Veil Trick Room -> White Herb Azumarill + Mega Mawile; Wulfric: Snow Warning + Sturdy Custap Avalugg), with Gym Trainers directly previewing the mechanics (e.g. Snowbelle Ace Trainers running Hail+Blizzard & Freeze-Dry before Wulfric).',
     'https://pokemonlegacy.com/xy-legacy/', 'official_doc'),
    ('xy_legacy', 'species', 'Buff late-evolving pre-evolutions & fix lines via abilities rather than reckless retypes',
     '0.0% retypes across 313 changed Legacy species, relying instead on 50.5% ability swaps and targeted +40..+85 BST buffs to late-evolving pre-evolutions (Noibat +85, Slugma +80, Vibrava +70, Golett +60, Snorunt +60) so players can actually use them in the split where they are caught.',
     'https://pokemonlegacy.com/data/xy-legacy/game-data.json', 'official_doc'),
    ('xy_legacy', 'encounters', 'Explicit town trades and early Mega Stones as milestone counterplay anchors',
     'Places intentional counterplay trades right before tough splits (Bergmite in Santalune before Viola; Rotom in Snowbelle before Wulfric) and unlocks Mega Stones earlier so players are not funneled only into Kanto starters + Lucario.',
     'https://pokemonlegacy.com/xy-legacy/', 'official_doc'),

    # Cascade White 2 — Narrative & Conceptual Gym Building + TM Overhaul
    ('cascade_white_2', 'trainers', 'Conceptual/aesthetic storytelling over rigid mono-type helplessness',
     'Cheren (Trainers School teacher) runs all 3 Unova starters with type-resist berries (Oshawott@Rindo, Snivy@Occa, Tepig@Passho) to teach the type triangle; Roxie (punk rock bassist) fuses rock-concert flavor (Loudred@Metronome amp, Rotom electric guitar, Koffing smoke machine) with a Toxic Spikes -> Red Card -> Venoshock/Hex/Barb Barrage engine; Elesa runs a Doubles Plusle/Minun Pledge runway show.',
     'https://github.com/GabrielGroenendaal/CascadeWhite2CodeInjection', 'rom_analysis'),
    ('cascade_white_2', 'moves', '48/95 TM overhaul eliminating setup/stall cheese in favor of tempo & coverage',
     'Replaced Hone Claws, Calm Mind, Bulk Up, Swords Dance, Work Up, Protect, Substitute, Toxic, Double Team, and Rest TMs with tactical attacks (Psychic Fangs, Knock Off, Drain Punch, Scorching Sands, Dazzling Gleam, Mystical Fire, Aura Sphere, Power Whip, Lunge, Play Rough) so battles reward switching and tempo over boosting-sweep cheese.',
     'https://github.com/GabrielGroenendaal/CascadeWhite2CodeInjection', 'rom_analysis'),

    # Crystal Legacy — Narrative Storytelling Through Evolution
    ('crystal_legacy', 'trainers', 'Silver redemption arc told through Golbat -> Crobat friendship evolution',
     'Silver keeps Golbat all the way through Victory Road (Lv45) because he views Pokemon purely as tools; only in his post-redemption Mt. Moon rematch (Lv64) does it evolve into Crobat@Leftovers, encoding character growth directly in his roster alongside Giovanni-echoing Larvitar -> Tyranitar.',
     'https://github.com/cRz-Shadows/Pokemon_Crystal_Legacy', 'rom_analysis'),

    # BB2 Vol. II & RenPlat — Signature Synergy & Character Identity
    ('bb2_redux_1_4', 'trainers', 'Elesa 5x Volt Switch runway strut & Colress artificial/tech roster',
     'Elesa equips all 5 mons with Volt Switch (Emolga@Flying Gem, Ampharos@Shuca, Lanturn@Air Balloon, Electabuzz@Life Orb, Zebstrika@White Herb Overheat) turning her fashion runway into a literal tag-out momentum exam; Colress uses strictly cybernetic/magnetic/alien-tech mons (Magnezone, Rotom, Metagross, Porygon-Z, Klinklang, Beheeyem).',
     'https://github.com/hzla/Dynamic-Calc/blob/master/backups/bb2redux1-4.json', 'rom_analysis'),
    ('renegade_platinum', 'trainers', 'Fantina Unburden Baton Pass exam & Cyrus emotional irony arc',
     'Fantina leads Starf Berry Unburden Drifblim (Calm Mind + Baton Pass) testing early-mid anti-setup tools (Taunt/Roar/Haze/Encore); Cyrus progresses from Crobat/Honchkrow/Magnezone/Weavile to Houndoom/Gyarados (and Dialga+Palkia), keeping friendship-evolved Crobat as narrative irony.',
     'https://github.com/hzla/Dynamic-Calc/blob/master/backups/rp.js', 'rom_analysis'),

    # Radical Red — Layered Terrain + Trick Room Bosses
    ('radical_red_4_1', 'trainers', 'Sabrina Psychic Terrain + Trick Room multi-layer puzzle',
     'Combines Psychic Surge Indeedee (blocking Fake Out/Sucker Punch priority while turning Expanding Force into a spread nuke) with Trick Room Hatterene/Porygon2 and Flame Orb Guts Ursaluna, forcing players to either deny Trick Room, overwrite Terrain, or draft slow TR counters.',
     'https://github.com/JwowSquared/Radical-Red-Pokedex', 'rom_analysis'),

    # Unbound (Skeli) & Run and Bun (Dekzeh)
    (None, 'trainers', 'Pokemon Unbound (Skeli): Environmental rules & dynamic team rotation',
     'Uses active arena/field mechanics (weather, inverse types, Tailwind, fog) integrated with gym puzzles to discourage stagnant 6-mon auto-piloting and reward drafting situational counters.',
     'https://www.pokecommunity.com/', 'design_principle'),
    (None, 'encounters', 'Pokemon Run & Bun (Dekzeh): Curated encounter economy + cohesive trainer puzzles',
     'Eliminates encounter bloat so every route slot has tactical value, and crafts every route/boss trainer as a synergistic unit with purpose-built coverage movesets that compensate for AI switch-prediction limits.',
     'https://www.pokecommunity.com/', 'design_principle'),

    # Run & Bun (dekzeh) & Radical Red Hardcore quantitative difficulty notes
    ('run_and_bun', 'difficulty', 'Zero-EV flat math, 38.6% survival/denial items, and deterministic AI chess',
     'Run & Bun removes EVs completely, equips 99.6% of route trainers (4.31 avg mons) and 100% of bosses with held items (38.6% survival/denial items like Sash/Lum/Resist Berries/Eviolite/Custap+Sturdy vs only 11% Choice/LO), compresses early boss BST to 457 avg at Lv19-25, uses in-team anti-cheese (Defiant, Lum, Knock Off) rather than bans, and publishes a full deterministic scoring & switch-in AI spec.',
     'https://github.com/dekzeh/calc', 'rom_analysis'),
    ('radical_red_4_1', 'difficulty', 'Normal (symmetrical chess) vs Hardcore (asymmetric bans & permanent fields)',
     'Radical Red Normal builds fair chess difficulty via 37.8% survival items, 25.4% priority, 18.3% pivots, and symmetric rules. Hardcore escalates by adding +1-2 early boss mons, permanent un-clearable weather/terrain/Tailwind/Trick Room, Paradox/Legendary spikes (avgBST 543-577), and asymmetric player bans (no setup, Protect, weather control, Light Clay, Weakness Policy, Air Balloon).',
     'https://github.com/JwowSquared/Radical-Red-Pokedex', 'rom_analysis'),

    # Cross-hack Mega / G-Max-as-Mega / Regional Form design intent
    (None, 'species', 'Convert G-Max to Mega Evolution & pace first Megas at Badges 3-4 (Lv 30-37)',
     'Top modern hacks (Radical Red, Inclement Emerald, Run & Bun, Boundless Black 2) convert Gigantamax forms into +100 BST Mega Evolutions with bespoke abilities rather than broken 3-turn 2x-HP Dynamax. Boss Megas begin at Lv 30-37 (74-92% as Ace closers, 9-17% as weather/terrain leads like Mega Charizard Y / Mega Abomasnow); BB2 already contains 98 Megas/Primals (37 Z-A/custom) + 31 G-Max-as-Mega + 58 Regionals.',
     None, 'design_principle'),

    # Cross-hack general principles
    (None, 'trainers', 'Backward-design from milestones: teach -> equip -> test',
     'Best-in-class hacks treat each milestone as an exam on a specific battle concept; preceding route trainers introduce the mechanic in miniature, and route encounters/TMs seed multiple viable counterplay tools before the boss.',
     None, 'design_principle'),
    (None, 'encounters', 'Avoid early-route stat-stick inflation while preserving type breadth',
     'Over-packing early routes with late-blooming pseudos or high-BST single-stage mons trivializes early milestones; the strongest encounter tables mix low/mid-BST utility mons (status, pivoting, weather, phazing, immunities) with thematic regional picks.',
     None, 'design_principle'),
    (None, 'moves', 'TM/Tutor Investment Economy & Egg Move Accessibility',
     'Legacy hacks keep 70-87% of TMs in Tier 1-2 (Free/Cheap Mart) with near-zero BP grind. Never lock a milestone counterplay TM behind BP/8-10 Shard grind (Tier 4) or Postgame (Tier 5), and note that BW2 Route 3 Day Care is postgame so Egg Moves do not count toward story counterplay unless surfaced via level-up/tutor/Mirror Herb.',
     None, 'design_principle'),
]


def main():
    conn = init_db(DEFAULT_DB_PATH, reset=False)
    conn.execute('DELETE FROM design_notes')
    inserted = 0
    for slug, topic, title, summary, url, stype in DESIGN_NOTES:
        hid = None
        if slug:
            row = conn.execute('SELECT id FROM hacks WHERE slug = ?', (slug,)).fetchone()
            hid = row[0] if row else None
        conn.execute(
            '''INSERT INTO design_notes (hack_id, topic, title, summary, source_url, source_type)
               VALUES (?, ?, ?, ?, ?, ?)''',
            (hid, topic, title, summary, url, stype),
        )
        inserted += 1
    conn.commit()
    print(f'Inserted {inserted} creator design-intent notes into design_notes.')
    conn.close()


if __name__ == '__main__':
    main()
