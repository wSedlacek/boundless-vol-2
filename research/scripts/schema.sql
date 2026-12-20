-- SQLite schema for isolated Pokemon ROM-hack balance, encounter, and trainer analysis
-- Supports Legacy series, Cascade White 2, BB2 Vol. II, Radical Red, Inclement Emerald,
-- Emerald Imperium, Unbound, Elite Redux, Run & Bun, Renegade Platinum, Vintage White,
-- and our own Boundless Black 2 v1.0.10 + Definitive Moves sandbox baseline.

PRAGMA foreign_keys = ON;

-- Reproducible external research imports. Source records retain conditions and
-- upstream fields that do not fit the shared cross-hack analysis tables.
CREATE TABLE IF NOT EXISTS research_import_sources (
    id INTEGER PRIMARY KEY,
    dataset_slug TEXT NOT NULL,
    source_path TEXT NOT NULL,
    source_url TEXT NOT NULL,
    revision TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    version TEXT NOT NULL,
    authority TEXT NOT NULL,
    UNIQUE(dataset_slug, source_path)
);
CREATE TABLE IF NOT EXISTS research_source_records (
    source_id INTEGER NOT NULL REFERENCES research_import_sources(id) ON DELETE CASCADE,
    record_kind TEXT NOT NULL,
    record_key TEXT NOT NULL,
    payload TEXT NOT NULL,
    PRIMARY KEY(source_id, record_kind, record_key)
);

CREATE TABLE IF NOT EXISTS item_availability (
    id INTEGER PRIMARY KEY,
    hack_id INTEGER NOT NULL REFERENCES hacks(id) ON DELETE CASCADE,
    source_id INTEGER NOT NULL REFERENCES research_import_sources(id),
    source_key TEXT NOT NULL,
    item_name TEXT NOT NULL,
    location TEXT NOT NULL,
    obtain_method TEXT NOT NULL,
    cost_amount INTEGER,
    cost_currency TEXT,
    badge_requirement INTEGER,
    condition_note TEXT,
    evidence_status TEXT NOT NULL,
    UNIQUE(hack_id, source_id, source_key)
);
CREATE INDEX IF NOT EXISTS idx_item_availability_hack ON item_availability(hack_id, item_name);

CREATE TABLE IF NOT EXISTS progression_caps (
    id INTEGER PRIMARY KEY,
    hack_id INTEGER NOT NULL REFERENCES hacks(id) ON DELETE CASCADE,
    trainer_id INTEGER REFERENCES trainers(id) ON DELETE CASCADE,
    source_id INTEGER NOT NULL REFERENCES research_import_sources(id),
    event_key TEXT NOT NULL,
    event_name TEXT NOT NULL,
    cap_after_victory INTEGER NOT NULL,
    condition_note TEXT,
    UNIQUE(hack_id, event_key)
);

CREATE TABLE IF NOT EXISTS hacks (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    slug                TEXT NOT NULL UNIQUE,   -- e.g. 'crystal_legacy', 'cascade_white_2', 'bb2_v10_definitive'
    name                TEXT NOT NULL,
    base_game           TEXT NOT NULL,          -- e.g. 'Crystal', 'White 2', 'Black 2', 'Emerald', 'FireRed'
    base_gen            INTEGER NOT NULL,       -- Engine generation (1..5)
    dex_gen_max         INTEGER NOT NULL,       -- Highest Pokemon gen included (1..9)
    category            TEXT NOT NULL,          -- 'legacy', 'difficulty', 'enhancement', 'sandbox_baseline'
    difficulty_modes    TEXT,                   -- JSON array e.g. '["Easy","Normal","Challenge"]'
    level_cap_style     TEXT,                   -- 'none', 'hard_cap', 'edge_exp', 'soft_cap', 'mode_dependent'
    battle_style_rule   TEXT,                   -- 'player_choice', 'forced_set', 'mode_dependent'
    ai_tier             TEXT,                   -- Summary of battle AI capabilities
    source_url          TEXT,
    docs_url            TEXT,
    philosophy_summary  TEXT,
    version             TEXT,
    ingested_at         TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Online research & creator design-intent notes (interviews, changelogs, docs, philosophy writeups)
CREATE TABLE IF NOT EXISTS design_notes (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    hack_id             INTEGER REFERENCES hacks(id) ON DELETE CASCADE, -- NULL for cross-hack general principles
    topic               TEXT NOT NULL,          -- 'encounters', 'trainers', 'moves', 'abilities', 'species', 'difficulty', 'level_curve'
    title               TEXT NOT NULL,
    summary             TEXT NOT NULL,
    source_url          TEXT,
    source_type         TEXT                    -- 'official_doc', 'readme', 'changelog', 'video_essay', 'reddit_post', 'source_comment'
);

-- Species balance changes relative to vanilla (or baseline stats for sandbox_baseline)
CREATE TABLE IF NOT EXISTS species_changes (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    hack_id             INTEGER NOT NULL REFERENCES hacks(id) ON DELETE CASCADE,
    dex_number          INTEGER,
    species_name        TEXT NOT NULL,
    form_name           TEXT DEFAULT '',
    type1_old           TEXT,
    type1_new           TEXT,
    type2_old           TEXT,
    type2_new           TEXT,
    hp_old              INTEGER, hp_new  INTEGER,
    atk_old             INTEGER, atk_new INTEGER,
    def_old             INTEGER, def_new INTEGER,
    spa_old             INTEGER, spa_new INTEGER,
    spd_old             INTEGER, spd_new INTEGER,
    spe_old             INTEGER, spe_new INTEGER,
    bst_old             INTEGER, bst_new INTEGER,
    ability1_old        TEXT,    ability1_new TEXT,
    ability2_old        TEXT,    ability2_new TEXT,
    hidden_abil_old     TEXT,    hidden_abil_new TEXT,
    evo_change          TEXT,                   -- e.g. 'Lv 36 (was Trade)', 'Link Cable'
    change_tags         TEXT,                   -- JSON array e.g. '["bst_buff","retype","new_ability","early_evo"]'
    notes               TEXT,
    UNIQUE(hack_id, species_name, form_name)
);

-- Move balance changes relative to vanilla (or full move definitions for sandbox_baseline)
CREATE TABLE IF NOT EXISTS move_changes (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    hack_id             INTEGER NOT NULL REFERENCES hacks(id) ON DELETE CASCADE,
    move_name           TEXT NOT NULL,
    is_custom_or_new    INTEGER DEFAULT 0,
    type_old            TEXT,    type_new TEXT,
    category_old        TEXT,    category_new TEXT,  -- 'Physical', 'Special', 'Status'
    power_old           INTEGER, power_new INTEGER,
    accuracy_old        INTEGER, accuracy_new INTEGER,
    pp_old              INTEGER, pp_new INTEGER,
    priority_old        INTEGER, priority_new INTEGER,
    effect_old          TEXT,
    effect_new          TEXT,
    change_tags         TEXT,                   -- JSON array e.g. '["power_buff","acc_100","retype","secondary_effect"]'
    notes               TEXT,
    UNIQUE(hack_id, move_name)
);

-- Ability reworks, buffs, nerfs, and custom additions
CREATE TABLE IF NOT EXISTS ability_changes (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    hack_id             INTEGER NOT NULL REFERENCES hacks(id) ON DELETE CASCADE,
    ability_name        TEXT NOT NULL,
    is_custom_or_new    INTEGER DEFAULT 0,
    effect_old          TEXT,
    effect_new          TEXT NOT NULL,
    change_tags         TEXT,                   -- JSON array e.g. '["rework","buff","nerf","backport","custom"]'
    notes               TEXT,
    UNIQUE(hack_id, ability_name)
);

-- Learnset changes (level-up, TM/HM, tutor, egg)
CREATE TABLE IF NOT EXISTS learnset_changes (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    hack_id             INTEGER NOT NULL REFERENCES hacks(id) ON DELETE CASCADE,
    species_name        TEXT NOT NULL,
    form_name           TEXT DEFAULT '',
    move_name           TEXT NOT NULL,
    learn_method        TEXT NOT NULL,          -- 'level_up', 'tm', 'tutor', 'egg', 'evo'
    level_old           INTEGER,
    level_new           INTEGER,
    change_type         TEXT NOT NULL,          -- 'added', 'removed', 'earlier_level', 'later_level', 'baseline'
    notes               TEXT
);

-- Progression locations & badge splits
CREATE TABLE IF NOT EXISTS locations (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    hack_id             INTEGER NOT NULL REFERENCES hacks(id) ON DELETE CASCADE,
    name                TEXT NOT NULL,          -- e.g. 'Route 20', 'Virbank Complex', 'Castelia Sewers'
    region              TEXT,                   -- e.g. 'Unova', 'Johto', 'Kanto', 'Hoenn', 'Sinnoh'
    location_type       TEXT,                   -- 'route', 'city', 'cave', 'water', 'gym', 'league', 'grotto', 'special'
    split_index         INTEGER,                -- 0=Pre-Gym1, 1=Gym1..Gym2, ..., 8=League, 9+=Postgame/Johto
    badge_count         INTEGER,                -- Badges held when first normally accessed
    level_cap           INTEGER,                -- Active level cap for this split (if applicable)
    progression_order   INTEGER,                -- Fine-grained linear order through the game
    notes               TEXT,
    UNIQUE(hack_id, name)
);

-- Encounter tables per location & method
CREATE TABLE IF NOT EXISTS encounters (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    hack_id             INTEGER NOT NULL REFERENCES hacks(id) ON DELETE CASCADE,
    location_id         INTEGER NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    method              TEXT NOT NULL,          -- 'grass', 'dark_grass', 'shimmering_grass', 'surf', 'old_rod', 'good_rod', 'super_rod', 'cave', 'dust_cloud', 'gift', 'static', 'grotto', 'headbutt', 'morning', 'day', 'night'
    slot_index          INTEGER,
    species_name        TEXT NOT NULL,
    form_name           TEXT DEFAULT '',
    min_level           INTEGER,
    max_level           INTEGER,
    encounter_rate      REAL,                   -- Percentage (0..100)
    is_hidden_ability   INTEGER DEFAULT 0,
    condition_note      TEXT                    -- e.g. 'Season: Winter', 'After Surf', 'DexNav'
);

-- All trainers (regular + milestone bosses) with location & tactical context
CREATE TABLE IF NOT EXISTS trainers (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    hack_id             INTEGER NOT NULL REFERENCES hacks(id) ON DELETE CASCADE,
    location_id         INTEGER REFERENCES locations(id) ON DELETE SET NULL,
    trainer_key         TEXT NOT NULL,          -- Unique stable ID within hack (e.g. 'gym1_cheren_challenge', 'tr_0042')
    trainer_class       TEXT,                   -- e.g. 'Gym Leader', 'Rival', 'Team Plasma', 'Ace Trainer', 'Youngster'
    trainer_name        TEXT NOT NULL,
    difficulty_mode     TEXT DEFAULT 'Normal',  -- 'Easy', 'Normal', 'Challenge', 'Hardcore', 'Insane', etc.
    split_index         INTEGER,
    level_cap           INTEGER,
    is_milestone        INTEGER DEFAULT 0,      -- 1 = Gym Leader, Rival, Evil Team Boss/Admin, E4, Champion, Superboss
    milestone_type      TEXT,                   -- 'gym', 'rival', 'evil_boss', 'evil_admin', 'e4', 'champion', 'gauntlet', 'miniboss', 'superboss'
    battle_format       TEXT DEFAULT 'Single',  -- 'Single', 'Double', 'Triple', 'Rotation', 'Tag', 'Gauntlet'
    is_mandatory        INTEGER DEFAULT 1,
    ai_flags            TEXT,                   -- Raw AI bitmask or descriptor
    team_archetype      TEXT,                   -- e.g. 'rain', 'sand', 'trick_room', 'hazard_pivot', 'screens_setup', 'hyper_offense', 'mono_poison'
    field_effect        TEXT,                   -- Special gym/arena rule if any
    context_notes       TEXT,                   -- Story/gauntlet context (e.g. 'Back-to-back with Grunt', 'No heal before fight')
    UNIQUE(hack_id, trainer_key, difficulty_mode)
);

-- Every Pokemon on every trainer's team
CREATE TABLE IF NOT EXISTS trainer_pokemon (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    trainer_id          INTEGER NOT NULL REFERENCES trainers(id) ON DELETE CASCADE,
    slot_index          INTEGER NOT NULL,       -- 1..6
    species_name        TEXT NOT NULL,
    form_name           TEXT DEFAULT '',
    level               INTEGER NOT NULL,
    held_item           TEXT,
    ability             TEXT,
    nature              TEXT,
    ivs                 TEXT,                   -- e.g. '31/31/31/31/31/31' or single scalar '25'
    evs                 TEXT,                   -- e.g. '252/0/0/0/4/252'
    move1               TEXT,
    move2               TEXT,
    move3               TEXT,
    move4               TEXT,
    role_tags           TEXT,                   -- JSON array e.g. '["lead","weather_setter","pivot","wincon","ace","mega"]'
    notes               TEXT,
    UNIQUE(trainer_id, slot_index)
);

-- Backward-design curriculum linking milestones -> lessons -> foreshadowing trainers -> route counterplay tools
CREATE TABLE IF NOT EXISTS milestone_curriculum (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    hack_id             INTEGER NOT NULL REFERENCES hacks(id) ON DELETE CASCADE,
    trainer_id          INTEGER REFERENCES trainers(id) ON DELETE CASCADE,
    split_index         INTEGER NOT NULL,
    core_lesson         TEXT NOT NULL,          -- e.g. 'Phazing/disrupting Baton Pass chains', 'Weather control'
    signature_aspect    TEXT,                   -- Gimmick, signature Pokemon, or arena mechanic
    foreshadowing_notes TEXT,                   -- Which leading trainers / dialogue introduce this mechanic
    intended_solutions  TEXT,                   -- JSON array of multiple viable counterplay strategies
    route_tools         TEXT,                   -- JSON array of encounters, TMs, items, or moves placed in the split
    obscurity_tier      INTEGER DEFAULT 1       -- 1=explicit tutorial, 2=signposted, 3=player-discovered, 4=deep mastery
);

-- Full Pokemon movepools (level-up, evo, TM/HM, tutor, egg) per hack
CREATE TABLE IF NOT EXISTS pokemon_learnsets (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    hack_id                 INTEGER NOT NULL REFERENCES hacks(id) ON DELETE CASCADE,
    species_name            TEXT NOT NULL,
    form_name               TEXT DEFAULT '',
    move_name               TEXT NOT NULL,
    learn_method            TEXT NOT NULL,          -- 'level_up', 'evo', 'tm', 'hm', 'tutor', 'egg'
    learn_level             INTEGER,                -- Level for 'level_up', 0 for 'evo', NULL otherwise
    source_code             TEXT DEFAULT '',        -- e.g. 'TM26', 'HM03', 'Driftveil City', 'Egg'
    is_changed_from_vanilla INTEGER DEFAULT 0       -- 1 if added/moved vs vanilla base game
);

-- Species evolution graph (enables pre-evo movepool & late-evolution analysis)
CREATE TABLE IF NOT EXISTS pokemon_evolutions (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    hack_id             INTEGER NOT NULL REFERENCES hacks(id) ON DELETE CASCADE,
    from_species        TEXT NOT NULL,
    from_form           TEXT DEFAULT '',
    to_species          TEXT NOT NULL,
    to_form             TEXT DEFAULT '',
    evo_method          TEXT,                       -- e.g. 'level', 'item', 'friendship', 'trade', 'move'
    evo_param           TEXT                        -- e.g. '36', 'Water Stone', 'Ancient Power'
);

-- TM, HM, and Move Tutor availability, progression gating, and player investment
CREATE TABLE IF NOT EXISTS tm_availability (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    hack_id             INTEGER NOT NULL REFERENCES hacks(id) ON DELETE CASCADE,
    machine_type        TEXT NOT NULL,              -- 'TM', 'HM', 'Tutor'
    code                TEXT NOT NULL,              -- e.g. 'TM01', 'TM120', 'HM03', 'Tutor:Driftveil'
    move_name           TEXT NOT NULL,
    is_reusable         INTEGER DEFAULT 1,          -- 1=reusable (Gen 5+/XY/RR) or repeatable purchase, 0=single-use
    location            TEXT NOT NULL,              -- e.g. 'Aspertia Gym', 'Nimbasa City Mart', 'PWT', 'Goldenrod Dept. Store 5F'
    split_index         INTEGER,                    -- 0=Pre-Gym1, 1=After Gym1..Pre-Gym2, ..., 8=Pre-League, 9=Postgame/Johto
    badge_requirement   TEXT,                       -- e.g. '0 badges', '3 badges (after Burgh)', 'After Champion'
    obtain_method       TEXT NOT NULL,              -- 'gym_reward','story_gift','field_pickup','npc_gift','mart_purchase','game_corner','bp_shop','shard_tutor','daily_lottery','hidden_or_sidequest'
    cost_amount         INTEGER DEFAULT 0,          -- Numeric cost (0 if free)
    cost_currency       TEXT DEFAULT 'free',        -- 'free','pokedollars','coins','bp','red_shard','blue_shard','yellow_shard','green_shard','heart_scale'
    investment_tier     INTEGER NOT NULL,           -- 0=Unclassified documentary import, 1=Free/Main-path, 2=Light detour/Cheap Mart, 3=Moderate cost/Shards/HM backtrack, 4=High grind (BP/Game Corner/RNG/High Shards), 5=Postgame
    prereq_notes        TEXT,                       -- e.g. 'Requires Surf', 'Winter only', 'Defeat Valerie outside Elesa Gym'
    UNIQUE(hack_id, machine_type, code, move_name, location)
);

-- Multi-game official Pokedex flavor entries (extracted from Gen 1-5 ROMs + Gen 6-9 PokeAPI + BB2 forms)
CREATE TABLE IF NOT EXISTS pokedex_entries (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    dex_number      INTEGER NOT NULL,
    species_name    TEXT NOT NULL,
    form_name       TEXT DEFAULT '',
    game_slug       TEXT NOT NULL,              -- e.g. 'red', 'gold', 'emerald', 'platinum', 'black_2', 'moon', 'legends_arceus', 'violet'
    game_name       TEXT NOT NULL,              -- e.g. 'Red', 'Gold', 'Emerald', 'Platinum', 'Black 2', 'Moon', 'Legends: Arceus', 'Violet'
    gen             INTEGER NOT NULL,           -- 1..9
    entry_text      TEXT NOT NULL,
    source          TEXT NOT NULL,              -- 'rom_gb', 'rom_gbc', 'rom_gba', 'rom_nds', 'pokeapi_csv', 'bb2_rom'
    UNIQUE(dex_number, form_name, game_slug)
);

-- Indexes for fast cross-hack mass analysis
CREATE INDEX IF NOT EXISTS idx_pokedex_entries_dex  ON pokedex_entries(dex_number, form_name);
CREATE INDEX IF NOT EXISTS idx_pokedex_entries_game ON pokedex_entries(game_slug);
CREATE INDEX IF NOT EXISTS idx_species_changes_name ON species_changes(species_name);
CREATE INDEX IF NOT EXISTS idx_move_changes_name    ON move_changes(move_name);
CREATE INDEX IF NOT EXISTS idx_ability_changes_name ON ability_changes(ability_name);
CREATE INDEX IF NOT EXISTS idx_learnset_species     ON learnset_changes(species_name, move_name);
CREATE INDEX IF NOT EXISTS idx_poke_learnset_sp     ON pokemon_learnsets(hack_id, species_name, learn_method);
CREATE INDEX IF NOT EXISTS idx_poke_learnset_mv     ON pokemon_learnsets(hack_id, move_name, learn_method);
CREATE INDEX IF NOT EXISTS idx_poke_evos_from       ON pokemon_evolutions(hack_id, from_species);
CREATE INDEX IF NOT EXISTS idx_poke_evos_to         ON pokemon_evolutions(hack_id, to_species);
CREATE INDEX IF NOT EXISTS idx_tm_avail_hack_split  ON tm_availability(hack_id, split_index, investment_tier);
CREATE INDEX IF NOT EXISTS idx_tm_avail_move        ON tm_availability(move_name, hack_id);
CREATE INDEX IF NOT EXISTS idx_locations_split      ON locations(hack_id, split_index);
CREATE INDEX IF NOT EXISTS idx_encounters_loc       ON encounters(hack_id, location_id);
CREATE INDEX IF NOT EXISTS idx_encounters_species   ON encounters(species_name);
CREATE INDEX IF NOT EXISTS idx_trainers_split       ON trainers(hack_id, split_index, is_milestone);
CREATE INDEX IF NOT EXISTS idx_trainer_pokemon_tr   ON trainer_pokemon(trainer_id);
CREATE INDEX IF NOT EXISTS idx_trainer_pokemon_sp   ON trainer_pokemon(species_name);

-- Useful analytical views
CREATE VIEW IF NOT EXISTS v_tm_investment_by_hack AS
SELECT
    h.slug AS hack,
    ta.machine_type,
    ta.investment_tier,
    ta.obtain_method,
    COUNT(*) AS count_entries,
    ROUND(AVG(ta.split_index), 1) AS avg_split,
    MIN(ta.cost_amount) AS min_cost,
    MAX(ta.cost_amount) AS max_cost,
    ta.cost_currency
FROM tm_availability ta
JOIN hacks h ON h.id = ta.hack_id
GROUP BY h.slug, ta.machine_type, ta.investment_tier, ta.obtain_method, ta.cost_currency;

CREATE VIEW IF NOT EXISTS v_milestone_teams AS
SELECT
    h.slug AS hack,
    t.difficulty_mode,
    t.split_index,
    t.level_cap,
    l.name AS location,
    t.milestone_type,
    t.trainer_class,
    t.trainer_name,
    t.battle_format,
    t.team_archetype,
    COUNT(tp.id) AS team_size,
    MIN(tp.level) AS min_lvl,
    MAX(tp.level) AS max_lvl,
    ROUND(AVG(tp.level), 1) AS avg_lvl,
    SUM(CASE WHEN tp.held_item IS NOT NULL AND tp.held_item != '' THEN 1 ELSE 0 END) AS mons_with_items
FROM trainers t
JOIN hacks h ON h.id = t.hack_id
LEFT JOIN locations l ON l.id = t.location_id
LEFT JOIN trainer_pokemon tp ON tp.trainer_id = t.id
WHERE t.is_milestone = 1
GROUP BY t.id;

CREATE VIEW IF NOT EXISTS v_move_buff_consensus AS
SELECT
    move_name,
    COUNT(DISTINCT hack_id) AS hack_count,
    GROUP_CONCAT(DISTINCT (SELECT slug FROM hacks WHERE id = move_changes.hack_id)) AS hacks,
    MIN(power_new) AS min_power,
    MAX(power_new) AS max_power,
    MIN(accuracy_new) AS min_acc,
    MAX(accuracy_new) AS max_acc
FROM move_changes
WHERE is_custom_or_new = 0
  AND (power_old IS NOT power_new OR accuracy_old IS NOT accuracy_new OR type_old IS NOT type_new OR effect_old IS NOT effect_new)
GROUP BY move_name
ORDER BY hack_count DESC, move_name;
