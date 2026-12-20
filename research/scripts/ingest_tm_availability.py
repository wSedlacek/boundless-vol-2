#!/usr/bin/env python3
"""
Ingest TM, HM, and Move Tutor acquisition locations, progression splits, obtain methods,
costs/currencies, reusability, and investment tiers (1..5) into `tm_availability` in
research/romhack_analysis.sqlite across 6 flagship multi-gen games:
  1. bb2_v10_definitive (TM01-TM125 + HM01-HM06 + 67 Move Tutors = 198 entries)
  2. cascade_white_2    (Overhauled TM01-TM95 read directly from ARM9 + HM01-HM06 + 67 Tutors)
  3. yellow_legacy      (Parsed directly from Pokemon_Yellow_Legacy disassembly)
  4. crystal_legacy     (Parsed directly from Pokemon_Crystal_Legacy disassembly)
  5. emerald_legacy     (Parsed directly from Pokemon_Emerald_Legacy disassembly)
  6. xy_legacy          (All 100 TMs + 5 HMs from xy_legacy_game_data.json + Kalos locations)
"""
import json
import os
import re
import sqlite3
import struct
import ndspy.narc
import ndspy.rom

from research.scripts.init_db import DEFAULT_DB_PATH, init_db
from research.scripts.ingest_movepools import get_gen5_tm_move_names, get_hack_id
from research.scripts.ingest_nds_roms import CW2_PATH, decode_gen5_text

# ---------------------------------------------------------------------------
# 1. Vanilla Black 2 / White 2 TM01..TM95 + HM01..HM06 acquisition table
#    Format: code -> (move_name, location, split_index, badge_req, obtain_method,
#                     cost_amount, cost_currency, investment_tier, prereq_notes)
#    Splits:
#      0 = Pre-Cheren (Aspertia, Rt19, Rt20, Floccesy Ranch)
#      1 = Pre-Roxie (Virbank, Virbank Complex)
#      2 = Pre-Burgh (Castelia City, Sewers, Relic Passage, Rt4 south)
#      3 = Pre-Elesa (Rt4, Desert Resort, Relic Castle, Nimbasa, Rt5, Rt16, Lostlorn)
#      4 = Pre-Clay (Driftveil, PWT, Rt6 south, Relic Passage deep)
#      5 = Pre-Skyla (Chargestone Cave, Mistralton, Rt7, Celestial Tower)
#      6 = Pre-Drayden (Lentimas, Reversal Mtn, Undella, Rt13/14, Lacunosa, Rt12/11/9, Opelucid, Mall Nine)
#      7 = Pre-Marlon (Marine Tube, Humilau, Rt21/22, Seaside Cave, Plasma Frigate)
#      8 = Pre-League (Giant Chasm, Rt23, Victory Road, League)
#      9 = Postgame / Johto (Pinwheel, Rt1-3, Striaton, Nacrene, Twist Mtn, Dragonspiral, Johto)
# ---------------------------------------------------------------------------
BW2_TM_BASE = {
    'TM01': ('Hone Claws', 'Route 23', 8, '8 badges', 'field_pickup', 0, 'free', 2, 'Outside Victory Road behind trees'),
    'TM02': ('Dragon Claw', 'Dragonspiral Tower 2F', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Postgame Unova'),
    'TM03': ('Psyshock', 'Giant Chasm (Crater Forest)', 8, '8 badges', 'field_pickup', 0, 'free', 2, 'Strength/exploration in crater'),
    'TM04': ('Calm Mind', 'Floccesy Town / Striaton Mart (or Battle Subway)', 9, 'After Champion', 'mart_purchase', 80000, 'pokedollars', 5, 'Expensive postgame mart ($80,000) or 48 BP'),
    'TM05': ('Roar', 'Route 23', 8, '8 badges', 'field_pickup', 0, 'free', 2, 'Requires Strength; late Unova'),
    'TM06': ('Toxic', 'Seaside Cave B1F', 7, '7 badges', 'field_pickup', 0, 'free', 2, 'Requires Surf/Strength'),
    'TM07': ('Hail', 'Mistralton City Mart', 5, '5 badges', 'mart_purchase', 50000, 'pokedollars', 3, 'Weather TM ($50,000)'),
    'TM08': ('Bulk Up', 'Striaton City Mart', 9, 'After Champion', 'mart_purchase', 80000, 'pokedollars', 5, 'Postgame mart ($80,000)'),
    'TM09': ('Venoshock', 'Virbank Gym', 1, '2 badges (after Roxie)', 'gym_reward', 0, 'free', 1, 'Roxie Gym reward'),
    'TM10': ('Hidden Power', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 18, 'bp', 4, '18 BP grind at PWT/Subway'),
    'TM11': ('Sunny Day', 'Mistralton City Mart', 5, '5 badges', 'mart_purchase', 50000, 'pokedollars', 3, 'Weather TM ($50,000)'),
    'TM12': ('Taunt', 'Route 23', 8, '8 badges', 'field_pickup', 0, 'free', 2, 'Requires Cut/Surf on Route 23'),
    'TM13': ('Ice Beam', 'Giant Chasm (Cave)', 8, '8 badges', 'field_pickup', 0, 'free', 2, 'Deep cave pickup'),
    'TM14': ('Blizzard', 'Lacunosa Town Mart', 6, '6 badges', 'mart_purchase', 70000, 'pokedollars', 3, 'High-cost nuke TM ($70,000)'),
    'TM15': ('Hyper Beam', 'Shopping Mall Nine 3F', 6, '6 badges', 'mart_purchase', 90000, 'pokedollars', 3, 'High-cost TM ($90,000)'),
    'TM16': ('Light Screen', 'Nimbasa City Mart', 3, '3 badges', 'mart_purchase', 10000, 'pokedollars', 2, 'Cheap tactical screen ($10,000)'),
    'TM17': ('Protect', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 6, 'bp', 4, '6 BP at PWT/Subway'),
    'TM18': ('Rain Dance', 'Mistralton City Mart', 5, '5 badges', 'mart_purchase', 50000, 'pokedollars', 3, 'Weather TM ($50,000)'),
    'TM19': ('Telekinesis', 'Route 18', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Postgame'),
    'TM20': ('Safeguard', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 6, 'bp', 4, '6 BP at PWT/Subway'),
    'TM21': ('Frustration', 'Floccesy Ranch', 0, '0 badges', 'story_gift', 0, 'free', 1, 'Team Plasma grunt drops after Herdier rescue'),
    'TM22': ('SolarBeam', 'Pinwheel Forest (Inner)', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Postgame'),
    'TM23': ('Smack Down', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 12, 'bp', 4, '12 BP at PWT/Subway'),
    'TM24': ('Thunderbolt', 'Victory Road', 8, '8 badges', 'field_pickup', 0, 'free', 2, 'Victory Road pickup'),
    'TM25': ('Thunder', 'Lacunosa Town Mart', 6, '6 badges', 'mart_purchase', 70000, 'pokedollars', 3, 'High-cost nuke TM ($70,000)'),
    'TM26': ('Earthquake', 'Route 15', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Postgame Strength boulder puzzle'),
    'TM27': ('Return', 'Aspertia City (Bianca)', 0, '0 badges', 'story_gift', 0, 'free', 1, 'Given by Bianca on Route 19/Aspertia'),
    'TM28': ('Dig', 'Route 4', 3, '3 badges', 'npc_gift', 0, 'free', 1, 'Backpacker in Route 4 house'),
    'TM29': ('Psychic', 'Route 13', 6, '6 badges', 'field_pickup', 0, 'free', 2, 'Requires Cut/Surf on Route 13'),
    'TM30': ('Shadow Ball', 'Reversal Mountain (Interior)', 6, '6 badges', 'field_pickup', 0, 'free', 2, 'Inside Reversal Mountain'),
    'TM31': ('Brick Break', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 12, 'bp', 4, '12 BP at PWT/Subway'),
    'TM32': ('Double Team', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 6, 'bp', 4, '6 BP at PWT/Subway'),
    'TM33': ('Reflect', 'Nimbasa City Mart', 3, '3 badges', 'mart_purchase', 10000, 'pokedollars', 2, 'Cheap tactical screen ($10,000)'),
    'TM34': ('Sludge Wave', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 24, 'bp', 4, '24 BP at PWT/Subway'),
    'TM35': ('Flamethrower', 'Route 23', 8, '8 badges', 'field_pickup', 0, 'free', 2, 'Requires Strength on Route 23'),
    'TM36': ('Sludge Bomb', 'Route 8', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Postgame'),
    'TM37': ('Sandstorm', 'Mistralton City Mart', 5, '5 badges', 'mart_purchase', 50000, 'pokedollars', 3, 'Weather TM ($50,000)'),
    'TM38': ('Fire Blast', 'Lacunosa Town Mart', 6, '6 badges', 'mart_purchase', 70000, 'pokedollars', 3, 'High-cost nuke TM ($70,000)'),
    'TM39': ('Rock Tomb', 'Relic Castle', 3, '3 badges', 'field_pickup', 0, 'free', 2, 'Inside Relic Castle'),
    'TM40': ('Aerial Ace', 'Mistralton City Runway', 5, '5 badges', 'npc_gift', 0, 'free', 2, 'Hidden boy on Mistralton runway'),
    'TM41': ('Torment', 'Castelia Sewers', 2, '2 badges', 'field_pickup', 0, 'free', 2, 'Side path in Castelia Sewers'),
    'TM42': ('Facade', 'Humilau City', 7, '7 badges', 'npc_gift', 0, 'free', 1, 'House in north Humilau City'),
    'TM43': ('Flame Charge', 'Tubeline Bridge', 6, '6 badges', 'npc_gift', 0, 'free', 1, 'Girl on Tubeline Bridge'),
    'TM44': ('Rest', 'Castelia City (11F Studio)', 2, '2 badges', 'npc_gift', 0, 'free', 2, 'Optional building NPC'),
    'TM45': ('Attract', 'Castelia City (Game Freak/Building)', 2, '2 badges', 'npc_gift', 0, 'free', 2, 'Optional NPC after battle/talk'),
    'TM46': ('Thief', 'Virbank Complex', 1, '1 badge', 'field_pickup', 0, 'free', 1, 'Outer Virbank Complex'),
    'TM47': ('Low Sweep', 'Wellspring Cave B1F', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Postgame Surf/Flash'),
    'TM48': ('Round', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 12, 'bp', 4, '12 BP at PWT/Subway'),
    'TM49': ('Echoed Voice', 'Nimbasa City Musical Hall', 3, '3 badges', 'npc_gift', 0, 'free', 2, 'Man in Musical Theater'),
    'TM50': ('Overheat', 'N Castle / Victory Road', 8, '8 badges', 'field_pickup', 0, 'free', 2, 'Victory Road deep cliff'),
    'TM51': ('Ally Switch', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 12, 'bp', 4, '12 BP at PWT/Subway'),
    'TM52': ('Focus Blast', 'Wellspring Cave B1F', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Postgame'),
    'TM53': ('Energy Ball', 'Aspertia City (Surf)', 7, '7 badges', 'hidden_or_sidequest', 0, 'free', 3, 'Surf backtrack to Aspertia pond'),
    'TM54': ('False Swipe', 'Reversal Mountain (Bianca)', 6, '6 badges', 'story_gift', 0, 'free', 1, 'Given by Bianca / Juniper lab Dex reward'),
    'TM55': ('Scald', 'Humilau Gym', 7, '8 badges (after Marlon)', 'gym_reward', 0, 'free', 1, 'Marlon Gym reward'),
    'TM56': ('Fling', 'Route 9', 6, '6 badges', 'field_pickup', 0, 'free', 2, 'Behind trees on Route 9'),
    'TM57': ('Charge Beam', 'Lentimas Town', 6, '6 badges', 'field_pickup', 0, 'free', 2, 'North cliff of Lentimas'),
    'TM58': ('Sky Drop', 'Mistralton City Runway', 5, '5 badges', 'field_pickup', 0, 'free', 1, 'End of Mistralton Runway'),
    'TM59': ('Incinerate', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 12, 'bp', 4, '12 BP at PWT/Subway'),
    'TM60': ('Quash', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 12, 'bp', 4, '12 BP at PWT/Subway'),
    'TM61': ('Will-O-Wisp', 'Celestial Tower 4F', 5, '5 badges', 'field_pickup', 0, 'free', 2, '4th floor Celestial Tower'),
    'TM62': ('Acrobatics', 'Mistralton Gym', 5, '6 badges (after Skyla)', 'gym_reward', 0, 'free', 1, 'Skyla Gym reward'),
    'TM63': ('Embargo', 'Driftveil City Market', 4, '4 badges', 'npc_gift', 0, 'free', 2, 'Biker in Driftveil Market'),
    'TM64': ('Explosion', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 24, 'bp', 4, '24 BP at PWT/Subway'),
    'TM65': ('Shadow Claw', 'Celestial Tower 3F', 5, '5 badges', 'field_pickup', 0, 'free', 2, '3rd floor Celestial Tower'),
    'TM66': ('Payback', 'Route 16', 3, '3 badges', 'field_pickup', 0, 'free', 2, 'Requires Strength (actually Split 4+)'),
    'TM67': ('Retaliate', 'Plasma Frigate', 7, '7 badges', 'field_pickup', 0, 'free', 2, 'Inside Plasma Frigate'),
    'TM68': ('Giga Impact', 'Shopping Mall Nine 3F', 6, '6 badges', 'mart_purchase', 90000, 'pokedollars', 3, 'High-cost TM ($90,000)'),
    'TM69': ('Rock Polish', 'Reversal Mountain', 6, '6 badges', 'field_pickup', 0, 'free', 2, 'Reversal Mountain side room'),
    'TM70': ('Flash', 'Castelia City Alley', 2, '2 badges', 'npc_gift', 0, 'free', 1, 'Shady man in Narrow Street'),
    'TM71': ('Stone Edge', 'Twist Mountain', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Postgame Twist Mountain'),
    'TM72': ('Volt Switch', 'Nimbasa Gym', 3, '4 badges (after Elesa)', 'gym_reward', 0, 'free', 1, 'Elesa Gym reward'),
    'TM73': ('Thunder Wave', 'Nimbasa City Mart', 3, '3 badges', 'mart_purchase', 10000, 'pokedollars', 2, 'Cheap status TM ($10,000)'),
    'TM74': ('Gyro Ball', 'Nimbasa City Mart', 3, '3 badges', 'mart_purchase', 10000, 'pokedollars', 2, 'Cheap attack TM ($10,000)'),
    'TM75': ('Swords Dance', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 18, 'bp', 4, '18 BP at PWT/Subway'),
    'TM76': ('Struggle Bug', 'Castelia Gym', 2, '3 badges (after Burgh)', 'gym_reward', 0, 'free', 1, 'Burgh Gym reward'),
    'TM77': ('Psych Up', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 12, 'bp', 4, '12 BP at PWT/Subway'),
    'TM78': ('Bulldoze', 'Driftveil Gym', 4, '5 badges (after Clay)', 'gym_reward', 0, 'free', 1, 'Clay Gym reward'),
    'TM79': ('Frost Breath', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 12, 'bp', 4, '12 BP at PWT/Subway'),
    'TM80': ('Rock Slide', 'Mistralton Cave 2F', 5, '5 badges', 'hidden_or_sidequest', 0, 'free', 3, 'Requires Surf + Flash'),
    'TM81': ('X-Scissor', 'Route 7', 5, '5 badges', 'field_pickup', 0, 'free', 2, 'Hidden behind tall grass/beams'),
    'TM82': ('Dragon Tail', 'Opelucid Gym', 6, '7 badges (after Drayden)', 'gym_reward', 0, 'free', 1, 'Drayden Gym reward'),
    'TM83': ('Work Up', 'Aspertia Gym', 0, '1 badge (after Cheren)', 'gym_reward', 0, 'free', 1, 'Cheren Gym reward'),
    'TM84': ('Poison Jab', 'Moor of Icirrus', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Postgame'),
    'TM85': ('Dream Eater', 'Dreamyard', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Postgame'),
    'TM86': ('Grass Knot', 'Pinwheel Forest (Outer)', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Postgame'),
    'TM87': ('Swagger', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 12, 'bp', 4, '12 BP at PWT/Subway'),
    'TM88': ('Pluck', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 12, 'bp', 4, '12 BP at PWT/Subway'),
    'TM89': ('U-turn', 'PWT Exchange Service', 4, '4 badges', 'bp_shop', 18, 'bp', 4, '18 BP at PWT/Subway — high-value pivot locked behind BP!'),
    'TM90': ('Substitute', 'Twist Mountain (Winter) / PWT', 9, 'After Champion', 'hidden_or_sidequest', 0, 'free', 5, 'Postgame Twist Mountain'),
    'TM91': ('Flash Cannon', 'Twist Mountain', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Postgame Twist Mountain'),
    'TM92': ('Trick Room', 'Abundant Shrine', 6, '6 badges', 'hidden_or_sidequest', 0, 'free', 3, 'Requires Surf detour to Abundant Shrine'),
    'TM93': ('Wild Charge', 'Victory Road', 8, '8 badges', 'field_pickup', 0, 'free', 2, 'Victory Road pickup'),
    'TM94': ('Rock Smash', 'Virbank Complex', 1, '1 badge', 'npc_gift', 0, 'free', 1, 'Foreman after beating 3 workers'),
    'TM95': ('Snarl', 'Lostlorn Forest', 3, '3 badges', 'npc_gift', 0, 'free', 2, 'Backpacker (Zoroark) in Lostlorn Forest'),
    'HM01': ('Cut', 'Virbank City', 1, '1 badge', 'story_gift', 0, 'free', 1, 'Roxie dad / Virbank story'),
    'HM02': ('Fly', 'Route 5', 3, '3 badges', 'story_gift', 0, 'free', 1, 'Bianca on Route 5'),
    'HM03': ('Surf', 'Route 6', 4, '4 badges', 'story_gift', 0, 'free', 1, 'Cheren on Route 6 after Clay'),
    'HM04': ('Strength', 'Castelia Sewers / Nimbasa', 2, '2 badges', 'story_gift', 0, 'free', 1, 'Hugh in Castelia Sewers'),
    'HM05': ('Waterfall', 'Victory Road', 8, '8 badges', 'story_gift', 0, 'free', 1, 'N in Victory Road'),
    'HM06': ('Dive', 'Undella Town', 6, '6 badges', 'story_gift', 0, 'free', 1, 'Hugh in Undella Town'),
}

# BB2 TM96..TM119 (verified directly from bb2_official_docs.html) + Definitive TM120..TM125 (Mart[24] Mall Nine)
BB2_EXTRA_TM_AVAIL = [
    ('TM96',  'Misty Terrain',  'Nimbasa City (Outside Elesa Gym)', 3, '3 badges (after Burgh)', 'hidden_or_sidequest', 0, 'free', 2, 'Defeat Valerie outside Elesa Gym'),
    ('TM97',  'Focus Punch',    'Cianwood Gym (Johto)', 9, 'After Champion', 'gym_reward', 0, 'free', 5, 'Chuck Gym reward'),
    ('TM98',  'Water Pulse',    'Goldenrod Dept. Store 5F', 9, 'After Champion', 'mart_purchase', 10000, 'pokedollars', 5, 'Johto Dept Store'),
    ('TM99',  'Bullet Seed',    'Route 32 (Johto)', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'North end of Route 32'),
    ('TM100', 'Giga Drain',     'Goldenrod Dept. Store 5F', 9, 'After Champion', 'mart_purchase', 10000, 'pokedollars', 5, 'Johto Dept Store'),
    ('TM101', 'Iron Tail',      'Olivine Gym (Johto)', 9, 'After Champion', 'gym_reward', 0, 'free', 5, 'Jasmine Gym reward'),
    ('TM102', 'Shock Wave',     'Goldenrod Dept. Store 5F', 9, 'After Champion', 'mart_purchase', 10000, 'pokedollars', 5, 'Johto Dept Store'),
    ('TM103', 'Secret Power',   'Lake of Rage (Johto)', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Johto pickup'),
    ('TM104', 'Steel Wing',     'Route 28 (Johto)', 9, 'After Champion', 'npc_gift', 0, 'free', 5, 'Celebrity house on Route 28'),
    ('TM105', 'Skill Swap',     'Goldenrod Dept. Store 5F', 9, 'After Champion', 'mart_purchase', 10000, 'pokedollars', 5, 'Johto Dept Store'),
    ('TM106', 'Snatch',         'Team Flare Hideout B3F (Mahogany)', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Johto side dungeon'),
    ('TM107', 'Roost',          'Violet Gym (Johto)', 9, 'After Champion', 'gym_reward', 0, 'free', 5, 'Falkner Gym reward'),
    ('TM108', 'Brine',          'Goldenrod Dept. Store 5F', 9, 'After Champion', 'mart_purchase', 10000, 'pokedollars', 5, 'Johto Dept Store'),
    ('TM109', 'Endure',         'Castelia Secret Game Corner', 2, '2 badges', 'game_corner', 2000, 'coins', 4, '2,000 Coins at Castelia secret Game Corner'),
    ('TM110', 'Dragon Pulse',   'Blackthorn Gym (Johto)', 9, 'After Champion', 'gym_reward', 0, 'free', 5, 'Clair Gym reward'),
    ('TM111', 'Drain Punch',    'Route 39 / Goldenrod Daily Drawing', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Route 39 or Thursday Daily Drawing'),
    ('TM112', 'Silver Wind',    'Goldenrod Dept. Store Daily Drawing', 9, 'After Champion', 'daily_lottery', 0, 'free', 5, 'Saturday 1st prize RNG'),
    ('TM113', 'Recycle',        'Goldenrod Dept. Store 5F', 9, 'After Champion', 'mart_purchase', 10000, 'pokedollars', 5, 'Johto Dept Store'),
    ('TM114', 'Avalanche',      'Ice Path B2F (Johto)', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Johto dungeon'),
    ('TM115', 'Stealth Rock',   'Goldenrod Dept. Store 5F', 9, 'After Champion', 'mart_purchase', 10000, 'pokedollars', 5, 'Johto Dept Store'),
    ('TM116', 'Captivate',      'Goldenrod Dept. Store 5F', 9, 'After Champion', 'mart_purchase', 10000, 'pokedollars', 5, 'Johto Dept Store'),
    ('TM117', 'Dark Pulse',     'Victory Road 3F (Johto)', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Johto Victory Road'),
    ('TM118', 'Sleep Talk',     'Goldenrod Underground Warehouse', 9, 'After Champion', 'field_pickup', 0, 'free', 5, 'Johto warehouse'),
    ('TM119', 'Natural Gift',   'Goldenrod Dept. Store 5F / Moomoo Farm', 9, 'After Champion', 'mart_purchase', 10000, 'pokedollars', 5, 'Johto mart or NPC'),
    # Definitive Edition TM120..TM125 (verified in a/2/8/2[24] Shopping Mall Nine 3F)
    ('TM120', 'Expanding Force', 'Shopping Mall Nine 3F', 6, '6 badges', 'mart_purchase', 10000, 'pokedollars', 2, 'Definitive Edition TM ($10,000)'),
    ('TM121', 'Rising Voltage',  'Shopping Mall Nine 3F', 6, '6 badges', 'mart_purchase', 10000, 'pokedollars', 2, 'Definitive Edition TM ($10,000)'),
    ('TM122', 'Triple Axel',     'Shopping Mall Nine 3F', 6, '6 badges', 'mart_purchase', 10000, 'pokedollars', 2, 'Definitive Edition TM ($10,000)'),
    ('TM123', 'Psychic Noise',   'Shopping Mall Nine 3F', 6, '6 badges', 'mart_purchase', 10000, 'pokedollars', 2, 'Definitive Edition TM ($10,000)'),
    ('TM124', 'Terrain Pulse',   'Shopping Mall Nine 3F', 6, '6 badges', 'mart_purchase', 10000, 'pokedollars', 2, 'Definitive Edition TM ($10,000)'),
    ('TM125', 'Steel Roller',    'Shopping Mall Nine 3F', 6, '6 badges', 'mart_purchase', 10000, 'pokedollars', 2, 'Definitive Edition TM ($10,000)'),
]

# BW2 Move Tutors with exact official shard costs
BW2_TUTOR_COSTS = [
    # Driftveil City (Split 4 - Red Shards)
    ('Driftveil City', 4, '4 badges', 'red_shard', [
        ('Bug Bite', 2), ('Covet', 2), ('Super Fang', 6), ('Dual Chop', 6), ('Signal Beam', 6),
        ('Iron Head', 6), ('Seed Bomb', 6), ('Drill Run', 8), ('Bounce', 8), ('Low Kick', 4),
        ('Gunk Shot', 10), ('Uproar', 4), ('ThunderPunch', 10), ('Fire Punch', 10), ('Ice Punch', 10),
    ]),
    # Lentimas Town (Split 6 - Blue Shards)
    ('Lentimas Town', 6, '6 badges', 'blue_shard', [
        ('Magic Coat', 6), ('Block', 6), ('Earth Power', 10), ('Foul Play', 8), ('Gravity', 8),
        ('Magnet Rise', 6), ('Iron Defense', 4), ('Last Resort', 8), ('Superpower', 10),
        ('Electroweb', 4), ('Icy Wind', 6), ('Aqua Tail', 10), ('Dark Pulse', 10),
        ('Zen Headbutt', 8), ('Dragon Pulse', 10), ('Hyper Voice', 10), ('Iron Tail', 6),
    ]),
    # Humilau City (Split 7 - Yellow Shards)
    ('Humilau City', 7, '7 badges', 'yellow_shard', [
        ('Bind', 4), ('Snore', 4), ('Knock Off', 10), ('Synthesis', 8), ('Heat Wave', 10),
        ('Role Play', 8), ('Heal Bell', 8), ('Tailwind', 10), ('Sky Attack', 10),
        ('Pain Split', 6), ('Giga Drain', 10), ('Drain Punch', 10), ('Roost', 8),
    ]),
    # Nacrene City (Split 9 - Green Shards, Postgame)
    ('Nacrene City', 9, 'After Champion', 'green_shard', [
        ('Gastro Acid', 6), ('Worry Seed', 6), ('Spite', 4), ('After You', 6), ('Helping Hand', 4),
        ('Trick', 8), ('Magic Room', 8), ('Wonder Room', 8), ('Endeavor', 12), ('Outrage', 10),
        ('Recycle', 10), ('Snatch', 8), ('Stealth Rock', 10), ('Sleep Talk', 8), ('Skill Swap', 8),
    ]),
    # Free Friendship Tutors
    ('PWT', 4, '4 badges', 'free', [
        ('Grass Pledge', 0), ('Fire Pledge', 0), ('Water Pledge', 0),
        ('Frenzy Plant', 0), ('Blast Burn', 0), ('Hydro Cannon', 0),
    ]),
    ('Opelucid City', 6, '6 badges', 'free', [('Draco Meteor', 0)]),
]


def ingest_bb2_and_cascade_tms(conn: sqlite3.Connection):
    # --- Boundless Black 2 Definitive ---
    bb2_id = get_hack_id(conn, 'bb2_v10_definitive')
    conn.execute('DELETE FROM tm_availability WHERE hack_id = ?', (bb2_id,))
    rows = []
    for code, (mv, loc, sp, breq, om, cost, curr, tier, note) in BW2_TM_BASE.items():
        mtype = 'HM' if code.startswith('HM') else 'TM'
        rows.append((bb2_id, mtype, code, mv, 1, loc, sp, breq, om, cost, curr, tier, note))
    for code, mv, loc, sp, breq, om, cost, curr, tier, note in BB2_EXTRA_TM_AVAIL:
        rows.append((bb2_id, 'TM', code, mv, 1, loc, sp, breq, om, cost, curr, tier, note))
    for city, sp, breq, curr, mv_list in BW2_TUTOR_COSTS:
        for mv, cost in mv_list:
            om = 'npc_gift' if curr == 'free' else 'shard_tutor'
            if sp >= 9:
                tier = 5
            elif curr == 'free':
                tier = 2
            elif cost <= 6:
                tier = 3
            else:
                tier = 4  # 8-12 shards requires substantial dust-cloud / PWT shard farming!
            note = 'Max friendship required' if curr == 'free' else f'Costs {cost} {curr.replace("_", " ")}s'
            rows.append((bb2_id, 'Tutor', f'Tutor:{city}', mv, 1, city, sp, breq, om, cost, curr, tier, note))
    conn.executemany(
        '''INSERT OR REPLACE INTO tm_availability
           (hack_id, machine_type, code, move_name, is_reusable, location, split_index,
            badge_requirement, obtain_method, cost_amount, cost_currency, investment_tier, prereq_notes)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        rows,
    )
    print(f'[bb2_v10_definitive] tm_availability={len(rows)} entries')

    # --- Cascade White 2 (exact ARM9 TM01..TM95 move overrides + mart overrides) ---
    cw2_id = get_hack_id(conn, 'cascade_white_2')
    conn.execute('DELETE FROM tm_availability WHERE hack_id = ?', (cw2_id,))
    cw_rom = ndspy.rom.NintendoDSRom.fromFile(CW2_PATH)
    cw_moves = decode_gen5_text(ndspy.narc.NARC(cw_rom.getFileByName('a/0/0/2')).files[403])
    cw_tm_map = dict(get_gen5_tm_move_names(cw_rom, cw_moves))
    # Cascade Mart[10] Nimbasa sells TM94, TM50, TM27 ($10k); Mart[7] TM04, TM08 ($80k); Mart[17] TM14, TM25, TM38 ($70k); Mart[24] TM15, TM68 ($90k)
    cw_mart_override = {
        'TM50': ('Nimbasa City Mart', 3, '3 badges', 'mart_purchase', 10000, 'pokedollars', 2, 'Cascade Nimbasa Mart ($10,000)'),
        'TM94': ('Nimbasa City Mart / Virbank', 1, '1 badge', 'npc_gift', 0, 'free', 1, 'Free at Virbank + Nimbasa Mart'),
    }
    cw_rows = []
    for code, (_, loc, sp, breq, om, cost, curr, tier, note) in BW2_TM_BASE.items():
        mtype = 'HM' if code.startswith('HM') else 'TM'
        mv = cw_tm_map.get(code, _)
        if code in cw_mart_override:
            loc, sp, breq, om, cost, curr, tier, note = cw_mart_override[code]
        cw_rows.append((cw2_id, mtype, code, mv, 1, loc, sp, breq, om, cost, curr, tier, f'Cascade W2 TM ({note})'))
    for city, sp, breq, curr, mv_list in BW2_TUTOR_COSTS:
        for mv, cost in mv_list:
            om = 'npc_gift' if curr == 'free' else 'shard_tutor'
            tier = 5 if sp >= 9 else (2 if curr == 'free' else (3 if cost <= 6 else 4))
            cw_rows.append((cw2_id, 'Tutor', f'Tutor:{city}', mv, 1, city, sp, breq, om, cost, curr, tier, f'Cascade W2 Tutor'))
    conn.executemany(
        '''INSERT OR REPLACE INTO tm_availability
           (hack_id, machine_type, code, move_name, is_reusable, location, split_index,
            badge_requirement, obtain_method, cost_amount, cost_currency, investment_tier, prereq_notes)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        cw_rows,
    )
    print(f'[cascade_white_2] tm_availability={len(cw_rows)} entries')


# ---------------------------------------------------------------------------
# 2. Legacy Disassembly Parsers (Yellow Legacy, Crystal Legacy, Emerald Legacy)
# ---------------------------------------------------------------------------
def _norm_move(sym: str) -> str:
    s = re.sub(r'^(ITEM_)?(TM|HM)_', '', sym)
    return ' '.join(w.capitalize() for w in s.lower().split('_'))


def ingest_yellow_legacy_tms(conn: sqlite3.Connection):
    hack_id = get_hack_id(conn, 'yellow_legacy')
    conn.execute('DELETE FROM tm_availability WHERE hack_id = ?', (hack_id,))
    base = 'research/sources/Pokemon_Yellow_Legacy'

    # Load machines from game-data.json for exact TM01..TM50 -> move_name
    with open('research/sources/yellow_legacy_game_data.json') as f:
        yd = json.load(f)
    move_to_code = {}
    code_to_move = {}
    for m in yd['machines']:
        lbl = m['label']
        mv = m['move']['name']
        code_to_move[lbl] = mv
        move_to_code[re.sub(r'[^a-z0-9]', '', mv.lower())] = lbl

    # Parse TM prices from data/items/tm_prices.asm (each nibble * 1000)
    prices = {}
    price_file = os.path.join(base, 'data/items/tm_prices.asm')
    if os.path.exists(price_file):
        vals = re.findall(r'nybble\s+(\d+)', open(price_file).read())
        for idx, v in enumerate(vals, start=1):
            prices[f'TM{idx:02d}'] = int(v) * 1000

    # Parse marts (CeladonMart2F = Split 3, CeladonMart5F = Split 3, IndigoPlateau = Split 8)
    mart_tms = {}  # code -> (location, split, price)
    for mpath, loc, sp in [
        ('scripts/CeladonMart2F.asm', 'Celadon Dept. Store 2F', 3),
        ('scripts/CeladonMart5F.asm', 'Celadon Dept. Store 5F', 3),
        ('data/items/marts.asm', 'Indigo Plateau / Regional Mart', 8),
    ]:
        fp = os.path.join(base, mpath)
        if not os.path.exists(fp):
            continue
        txt = open(fp).read()
        for line in txt.splitlines():
            if 'TM_' not in line:
                continue
            cur_loc, cur_sp = loc, sp
            if 'CeladonMart2F' in mpath or 'DOUBLE_TEAM' in line:
                cur_loc, cur_sp = 'Celadon Dept. Store 2F', 3
            elif 'CeladonMart5F' in mpath or 'WATER_GUN' in line:
                cur_loc, cur_sp = 'Celadon Dept. Store 5F', 3
            elif 'BUBBLEBEAM' in line and 'DIG' in line:
                cur_loc, cur_sp = 'Fuchsia / Saffron Mart', 5
            elif 'ICE_BEAM' in line and 'THUNDERBOLT' in line:
                cur_loc, cur_sp = 'Indigo Plateau Mart', 8
            for sym in re.findall(r'\bTM_[A-Z0-9_]+\b', line):
                key = re.sub(r'[^a-z0-9]', '', _norm_move(sym).lower())
                code = move_to_code.get(key)
                if code and (code not in mart_tms or cur_sp < mart_tms[code][1]):
                    mart_tms[code] = (cur_loc, cur_sp, prices.get(code, 3000))

    # Parse scripts for gym/field/NPC pickups + Game Corner
    GYM_SPLITS = {
        'PewterGym': (0, '1 badge (after Brock)', 'gym_reward'),
        'CeruleanGym': (1, '2 badges (after Misty)', 'gym_reward'),
        'VermilionGym': (2, '3 badges (after Surge)', 'gym_reward'),
        'CeladonGym': (3, '4 badges (after Erika)', 'gym_reward'),
        'FuchsiaGym': (4, '5 badges (after Koga)', 'gym_reward'),
        'SaffronGym': (5, '6 badges (after Sabrina)', 'gym_reward'),
        'CinnabarGym': (6, '7 badges (after Blaine)', 'gym_reward'),
        'ViridianGym': (7, '8 badges (after Giovanni)', 'gym_reward'),
    }
    LOC_SPLITS = [
        ('MtMoon', 1), ('Route4', 1), ('Route24', 1), ('Route25', 1), ('Cerulean', 1),
        ('SSAnne', 2), ('Route11', 2), ('Route9', 2), ('RockTunnel', 2), ('Vermilion', 2),
        ('Celadon', 3), ('RocketHideout', 3), ('PokemonTower', 3), ('Route12', 3), ('GameCorner', 3),
        ('SafariZone', 4), ('Fuchsia', 4), ('Route15', 4),
        ('SilphCo', 5), ('Saffron', 5), ('PowerPlant', 5),
        ('Seafoam', 6), ('PokemonMansion', 6), ('Cinnabar', 6),
        ('Viridian', 7), ('VictoryRoad', 8),
    ]

    found_pickups = {}  # code -> list of (loc, split, om, cost, curr, tier, note)
    scripts_dir = os.path.join(base, 'scripts')
    for fn in sorted(os.listdir(scripts_dir)):
        if not fn.endswith('.asm') or 'Mart' in fn:
            continue
        loc = fn[:-4]
        txt = open(os.path.join(scripts_dir, fn)).read()
        for sym in set(re.findall(r'\b(TM_[A-Z0-9_]+|HM_[A-Z0-9_]+)\b', txt)):
            if sym.startswith('HM_'):
                continue
            key = re.sub(r'[^a-z0-9]', '', _norm_move(sym).lower())
            code = move_to_code.get(key)
            if not code:
                continue
            if loc in GYM_SPLITS:
                sp, breq, om = GYM_SPLITS[loc]
                found_pickups.setdefault(code, []).append((loc, sp, breq, om, 0, 'free', 1, 'Gym Leader reward'))
            else:
                sp = 3
                for pref, s in LOC_SPLITS:
                    if loc.startswith(pref):
                        sp = s
                        break
                om = 'npc_gift' if ('lb bc,' in txt and sym in txt) else 'field_pickup'
                tier = 1 if sp <= 2 else 2
                found_pickups.setdefault(code, []).append((loc, sp, f'{sp} badges', om, 0, 'free', tier, 'Single-use overworld/NPC pickup'))

    # Game Corner prizes (TM23 Dragon Rage 3300, TM15 Hyper Beam 5500, TM50 Substitute 7700)
    gc = [('TM23', 3300), ('TM15', 5500), ('TM50', 7700)]
    for code, coins in gc:
        found_pickups.setdefault(code, []).append(('Celadon Game Corner', 3, '3 badges', 'game_corner', coins, 'coins', 4, f'{coins} Coins'))

    rows = []
    for code, mv in code_to_move.items():
        mtype = 'HM' if code.startswith('HM') else 'TM'
        if mtype == 'HM':
            hm_map = {
                'HM01': ('S.S. Anne Captain', 2, '2 badges'),
                'HM02': ('Route 16 House', 3, '3 badges'),
                'HM03': ('Safari Zone Secret House', 4, '4 badges'),
                'HM04': ('Fuchsia Warden', 4, '4 badges'),
                'HM05': ('Route 2 Aide', 1, '1 badge'),
            }
            loc, sp, breq = hm_map.get(code, ('Kanto', 2, '2 badges'))
            rows.append((hack_id, 'HM', code, mv, 1, loc, sp, breq, 'story_gift', 0, 'free', 1, 'Reusable HM'))
            continue
        entries = found_pickups.get(code, [])
        if code in mart_tms:
            mloc, msp, mprice = mart_tms[code]
            tier = 2 if mprice <= 3000 else 3
            rows.append((hack_id, 'TM', code, mv, 1, mloc, msp, f'{msp} badges', 'mart_purchase', mprice, 'pokedollars', tier, 'Yellow Legacy Mart — repeatable purchase!'))
        if entries:
            # Take earliest pickup
            e = min(entries, key=lambda x: x[1])
            rows.append((hack_id, 'TM', code, mv, 0, e[0], e[1], e[2], e[3], e[4], e[5], e[6], e[7]))
        elif code not in mart_tms:
            rows.append((hack_id, 'TM', code, mv, 0, 'Kanto (Field/NPC)', 4, '4 badges', 'field_pickup', 0, 'free', 2, 'Single-use Kanto TM'))

    conn.executemany(
        '''INSERT OR REPLACE INTO tm_availability
           (hack_id, machine_type, code, move_name, is_reusable, location, split_index,
            badge_requirement, obtain_method, cost_amount, cost_currency, investment_tier, prereq_notes)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        rows,
    )
    print(f'[yellow_legacy] tm_availability={len(rows)} entries')


def ingest_crystal_legacy_tms(conn: sqlite3.Connection):
    hack_id = get_hack_id(conn, 'crystal_legacy')
    conn.execute('DELETE FROM tm_availability WHERE hack_id = ?', (hack_id,))
    base = 'research/sources/Pokemon_Crystal_Legacy'

    with open('research/sources/crystal_legacy_game_data.json') as f:
        cd = json.load(f)
    move_to_code = {}
    code_to_move = {}
    for m in cd['machines']:
        lbl = m['label']
        mv = m['move']['name']
        code_to_move[lbl] = mv
        move_to_code[re.sub(r'[^a-z0-9]', '', mv.lower())] = lbl

    # Parse mart stocks from data/items/marts.asm
    mart_txt = open(os.path.join(base, 'data/items/marts.asm')).read()
    mart_tms = {}
    cur_mart = ''
    MART_SPLIT = {
        'MartGoldenrod5F': ('Goldenrod Dept. Store 5F', 2, 3000),
        'MartCeladon3F': ('Celadon Dept. Store 3F (Kanto)', 9, 3000),
        'MartEcruteak': ('Ecruteak Mart', 3, 2000),
        'MartMahogany': ('Mahogany Mart', 6, 2000),
        'MartBlackthorn': ('Blackthorn Mart', 7, 3000),
        'MartOlivine': ('Olivine Mart', 5, 2000),
        'MartCianwood': ('Cianwood Mart', 4, 2000),
    }
    for line in mart_txt.splitlines():
        m = re.match(r'^(Mart\w+):', line)
        if m:
            cur_mart = m.group(1)
            continue
        tm_m = re.search(r'\bdb\s+(TM_[A-Z0-9_]+)', line)
        if tm_m:
            key = re.sub(r'[^a-z0-9]', '', _norm_move(tm_m.group(1)).lower())
            code = move_to_code.get(key)
            if code:
                loc, sp, pr = ('Johto/Kanto Mart', 5, 3000)
                for pref, info in MART_SPLIT.items():
                    if cur_mart.startswith(pref):
                        loc, sp, pr = info
                        break
                if code not in mart_tms or sp < mart_tms[code][1]:
                    mart_tms[code] = (loc, sp, pr)

    # Scan maps/*.asm for field/gym pickups
    GYM_SPLITS = {
        'VioletGym': (0, '1 badge (after Falkner)'),
        'AzaleaGym': (1, '2 badges (after Bugsy)'),
        'GoldenrodGym': (2, '3 badges (after Whitney)'),
        'EcruteakGym': (3, '4 badges (after Morty)'),
        'CianwoodGym': (4, '5 badges (after Chuck)'),
        'OlivineGym': (5, '6 badges (after Jasmine)'),
        'MahoganyGym': (6, '7 badges (after Pryce)'),
        'BlackthornGym': (7, '8 badges (after Clair)'),
    }
    LOC_SPLITS = [
        ('SproutTower', 0), ('Violet', 0), ('Route30', 0), ('Route31', 0), ('DarkCave', 0),
        ('UnionCave', 1), ('Route32', 1), ('Azalea', 1), ('SlowpokeWell', 1), ('IlexForest', 1),
        ('Route34', 2), ('Goldenrod', 2), ('NationalPark', 2), ('Route35', 2), ('Route36', 2),
        ('Ecruteak', 3), ('BurnedTower', 3), ('TinTower', 3), ('Route38', 3), ('Route39', 3),
        ('Olivine', 4), ('Cianwood', 4), ('WhirlIslands', 5), ('Lighthouse', 4),
        ('Mahogany', 6), ('LakeOfRage', 6), ('TeamRocketBase', 6), ('RadioTower', 6),
        ('IcePath', 7), ('Blackthorn', 7), ('DragonsDen', 7), ('Route44', 7), ('Route45', 7),
        ('VictoryRoad', 8), ('MtMortar', 6),
    ]
    pickups = {}
    maps_dir = os.path.join(base, 'maps')
    for fn in sorted(os.listdir(maps_dir)):
        if not fn.endswith('.asm'):
            continue
        loc = fn[:-4]
        txt = open(os.path.join(maps_dir, fn)).read()
        for sym in set(re.findall(r'\bTM_[A-Z0-9_]+\b', txt)):
            key = re.sub(r'[^a-z0-9]', '', _norm_move(sym).lower())
            code = move_to_code.get(key)
            if not code:
                continue
            if loc in GYM_SPLITS:
                sp, breq = GYM_SPLITS[loc]
                pickups.setdefault(code, []).append((loc, sp, breq, 'gym_reward', 0, 'free', 1, 'Gym reward'))
            elif 'GameCorner' in loc:
                sp = 2 if 'Goldenrod' in loc else 9
                pickups.setdefault(code, []).append((loc, sp, f'{sp} badges', 'game_corner', 4000, 'coins', 4, 'Game Corner prize'))
            else:
                sp = 9  # default Kanto postgame if not matched to Johto
                for pref, s in LOC_SPLITS:
                    if loc.startswith(pref):
                        sp = s
                        break
                om = 'npc_gift' if 'verbosegiveitem' in txt else 'field_pickup'
                tier = 5 if sp >= 9 else (1 if sp <= 2 else 2)
                pickups.setdefault(code, []).append((loc, sp, f'{sp} badges' if sp < 9 else 'Post-League (Kanto)', om, 0, 'free', tier, 'Crystal Legacy pickup'))

    rows = []
    for code, mv in code_to_move.items():
        if code.startswith('HM'):
            hm_map = {
                'HM01': ('Ilex Forest', 1), 'HM02': ('Cianwood City', 4), 'HM03': ('Ecruteak Dance Theater', 3),
                'HM04': ('Olivine Cafe', 4), 'HM05': ('Sprout Tower', 0), 'HM06': ('Lake of Rage (Lance)', 6),
                'HM07': ('Ice Path', 7),
            }
            loc, sp = hm_map.get(code, ('Johto', 3))
            rows.append((hack_id, 'HM', code, mv, 1, loc, sp, f'{sp} badges', 'story_gift', 0, 'free', 1, 'Reusable HM'))
            continue
        if code in mart_tms:
            mloc, msp, mpr = mart_tms[code]
            tier = 5 if msp >= 9 else (2 if mpr <= 3000 else 3)
            rows.append((hack_id, 'TM', code, mv, 1, mloc, msp, f'{msp} badges', 'mart_purchase', mpr, 'pokedollars', tier, 'Crystal Legacy repeatable Mart TM'))
        if code in pickups:
            e = min(pickups[code], key=lambda x: x[1])
            rows.append((hack_id, 'TM', code, mv, 0, e[0], e[1], e[2], e[3], e[4], e[5], e[6], e[7]))
        elif code not in mart_tms:
            rows.append((hack_id, 'TM', code, mv, 0, 'Johto/Kanto', 5, '5 badges', 'field_pickup', 0, 'free', 2, 'Single-use pickup'))

    # Goldenrod Move Tutor (Flamethrower, Ice Beam, Thunderbolt — 4,000 coins)
    for mv in ('Flamethrower', 'Ice Beam', 'Thunderbolt'):
        rows.append((hack_id, 'Tutor', 'Tutor:Goldenrod', mv, 1, 'Goldenrod Game Corner Outside', 8, 'Post-Radio Tower / League', 'game_corner', 4000, 'coins', 4, '4,000 Coins tutor'))

    conn.executemany(
        '''INSERT OR REPLACE INTO tm_availability
           (hack_id, machine_type, code, move_name, is_reusable, location, split_index,
            badge_requirement, obtain_method, cost_amount, cost_currency, investment_tier, prereq_notes)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        rows,
    )
    print(f'[crystal_legacy] tm_availability={len(rows)} entries')


def ingest_emerald_legacy_tms(conn: sqlite3.Connection):
    hack_id = get_hack_id(conn, 'emerald_legacy')
    conn.execute('DELETE FROM tm_availability WHERE hack_id = ?', (hack_id,))
    base = 'research/sources/Pokemon_Emerald_Legacy'

    with open('research/sources/emerald_legacy_game_data.json') as f:
        ed = json.load(f)
    move_to_code = {}
    code_to_move = {}
    for m in ed['machines']:
        lbl = m['label']
        mv = m['move']['name']
        code_to_move[lbl] = mv
        move_to_code[re.sub(r'[^a-z0-9]', '', mv.lower())] = lbl

    GYM_SPLITS = {
        'RustboroCity_Gym': (0, '1 badge (after Roxanne)'),
        'DewfordTown_Gym': (1, '2 badges (after Brawly)'),
        'MauvilleCity_Gym': (2, '3 badges (after Wattson)'),
        'LavaridgeTown_Gym_1F': (3, '4 badges (after Flannery)'),
        'PetalburgCity_Gym': (4, '5 badges (after Norman)'),
        'FortreeCity_Gym': (5, '6 badges (after Winona)'),
        'MossdeepCity_Gym': (6, '7 badges (after Tate & Liza)'),
        'SootopolisCity_Gym_1F': (7, '8 badges (after Juan)'),
    }
    LOC_SPLITS = [
        ('Route104', 0), ('Rustboro', 0), ('PetalburgWoods', 0), ('RusturfTunnel', 0),
        ('Dewford', 1), ('GraniteCave', 1), ('Slateport', 2), ('Route110', 2), ('Mauville', 2),
        ('Route111', 3), ('Route112', 3), ('FieryPath', 3), ('Route113', 3), ('Fallarbor', 3),
        ('Route114', 3), ('MeteorFalls', 3), ('MtChimney', 3), ('JaggedPass', 3), ('Lavaridge', 3), ('Desert', 3),
        ('Verdanturf', 2), ('Petalburg', 4), ('NewMauville', 4), ('Route118', 5), ('Route119', 5),
        ('WeatherInstitute', 5), ('Fortree', 5), ('Route120', 5), ('Route121', 6), ('SafariZone', 6),
        ('MtPyre', 6), ('Lilycove', 6), ('AquaHideout', 6), ('MagmaHideout', 6), ('Mossdeep', 6),
        ('ShoalCave', 6), ('SeafloorCavern', 7), ('Sootopolis', 7), ('AbandonedShip', 5), ('Pacifidlog', 7),
        ('Route124', 6), ('Route127', 7), ('Route132', 7), ('VictoryRoad', 8), ('EverGrande', 8),
        ('BattleFrontier', 9), ('ArtisanCave', 9), ('MirageTower', 3),
    ]

    found = {}  # code -> list of tuples
    maps_root = os.path.join(base, 'data/maps')
    for mdir in sorted(os.listdir(maps_root)):
        sp_path = os.path.join(maps_root, mdir, 'scripts.inc')
        if not os.path.exists(sp_path):
            continue
        txt = open(sp_path, errors='ignore').read()
        for sym in set(re.findall(r'\bITEM_TM_[A-Z0-9_]+\b', txt)):
            key = re.sub(r'[^a-z0-9]', '', _norm_move(sym).lower())
            code = move_to_code.get(key)
            if not code:
                continue
            if mdir in GYM_SPLITS:
                sp, breq = GYM_SPLITS[mdir]
                found.setdefault(code, []).append((mdir, sp, breq, 'gym_reward', 0, 'free', 1, 0, 'Gym reward'))
            elif 'GameCorner' in mdir:
                coins = 1500 if 'DOUBLE_TEAM' in sym else (3500 if 'PSYCHIC' in sym else 4000)
                found.setdefault(code, []).append(('Mauville Game Corner', 2, '2 badges', 'game_corner', coins, 'coins', 4, 1, f'{coins} Coins (repeatable)'))
            elif 'DepartmentStore' in mdir or 'Mart' in mdir:
                sp = 6 if 'Lilycove' in mdir else (7 if 'Sootopolis' in mdir else 4)
                pr = 5500 if any(x in sym for x in ('FIRE_BLAST', 'THUNDER', 'BLIZZARD', 'HYPER_BEAM')) else 3000
                found.setdefault(code, []).append((mdir.replace('_', ' '), sp, f'{sp} badges', 'mart_purchase', pr, 'pokedollars', 2 if pr <= 3000 else 3, 1, 'Repeatable Mart TM'))
            else:
                sp = 5
                for pref, s in LOC_SPLITS:
                    if mdir.startswith(pref):
                        sp = s
                        break
                om = 'field_pickup' if 'finditem' in txt else 'npc_gift'
                tier = 5 if sp >= 9 else (1 if sp <= 2 else 2)
                found.setdefault(code, []).append((mdir.replace('_', ' '), sp, f'{sp} badges', om, 0, 'free', tier, 0, 'Hoenn field/NPC TM'))

    rows = []
    for code, mv in code_to_move.items():
        if code.startswith('HM'):
            hm_map = {
                'HM01': ('Rustboro Cutter House', 0), 'HM02': ('Route 119 Rival', 5),
                'HM03': ('Petalburg Wally Dad', 4), 'HM04': ('Rusturf Tunnel', 2),
                'HM05': ('Granite Cave', 1), 'HM06': ('Mauville Rock Smash Guy', 2),
                'HM07': ('Sootopolis Wallace', 7), 'HM08': ('Mossdeep Steven', 6),
            }
            loc, sp = hm_map.get(code, ('Hoenn', 3))
            rows.append((hack_id, 'HM', code, mv, 1, loc, sp, f'{sp} badges', 'story_gift', 0, 'free', 1, 'Reusable HM'))
            continue
        entries = found.get(code, [])
        # Keep earliest free/field pickup AND earliest mart/game-corner purchase if both exist
        free_e = [e for e in entries if e[3] not in ('mart_purchase', 'game_corner')]
        shop_e = [e for e in entries if e[3] in ('mart_purchase', 'game_corner')]
        if free_e:
            e = min(free_e, key=lambda x: x[1])
            rows.append((hack_id, 'TM', code, mv, e[7], e[0], e[1], e[2], e[3], e[4], e[5], e[6], e[8]))
        if shop_e:
            e = min(shop_e, key=lambda x: x[1])
            rows.append((hack_id, 'TM', code, mv, e[7], e[0], e[1], e[2], e[3], e[4], e[5], e[6], e[8]))
        if not entries:
            rows.append((hack_id, 'TM', code, mv, 0, 'Hoenn (Field/NPC)', 5, '5 badges', 'field_pickup', 0, 'free', 2, 'Single-use Hoenn TM'))

    conn.executemany(
        '''INSERT OR REPLACE INTO tm_availability
           (hack_id, machine_type, code, move_name, is_reusable, location, split_index,
            badge_requirement, obtain_method, cost_amount, cost_currency, investment_tier, prereq_notes)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        rows,
    )
    print(f'[emerald_legacy] tm_availability={len(rows)} entries')


# ---------------------------------------------------------------------------
# 3. X & Y Legacy (Kalos TM01..TM100 + HM01..HM05 availability & costs)
#    Splits: 0=Pre-Viola, 1=Pre-Grant, 2=Pre-Korrina, 3=Pre-Ramos, 4=Pre-Clemont,
#            5=Pre-Valerie, 6=Pre-Olympia, 7=Pre-Wulfric, 8=Pre-League, 9=Postgame
# ---------------------------------------------------------------------------
KALOS_TM_AVAIL = {
    'TM01': ('Route 5', 1, 'field_pickup', 0, 'free', 1, 'Early route pickup'),
    'TM02': ('Victory Road', 8, 'field_pickup', 0, 'free', 2, 'Victory Road'),
    'TM03': ('Victory Road', 8, 'field_pickup', 0, 'free', 2, 'Victory Road'),
    'TM04': ('Anistar Gym', 6, 'gym_reward', 0, 'free', 1, 'Olympia Gym reward'),
    'TM05': ('Battle Maison', 9, 'bp_shop', 24, 'bp', 5, 'Postgame 24 BP'),
    'TM06': ('Route 14', 5, 'npc_gift', 0, 'free', 1, 'Hex Maniac on Route 14'),
    'TM07': ('Shalour City Mart', 2, 'mart_purchase', 50000, 'pokedollars', 3, 'Weather TM ($50,000)'),
    'TM08': ('Snowbelle City', 7, 'npc_gift', 0, 'free', 1, 'House in Snowbelle'),
    'TM09': ('Route 6', 1, 'field_pickup', 0, 'free', 1, 'Route 6 pickup'),
    'TM10': ('Anistar City', 6, 'npc_gift', 0, 'free', 1, 'Psychic in Anistar'),
    'TM11': ('Lumiose City Mart', 1, 'mart_purchase', 50000, 'pokedollars', 3, 'Weather TM ($50,000)'),
    'TM12': ('Lysandre Labs', 6, 'field_pickup', 0, 'free', 2, 'Team Flare hideout'),
    'TM13': ('Snowbelle Gym', 7, 'gym_reward', 0, 'free', 1, 'Wulfric Gym reward'),
    'TM14': ('Anistar City Mart', 6, 'mart_purchase', 70000, 'pokedollars', 3, 'High-cost nuke TM ($70,000)'),
    'TM15': ('Anistar City Mart', 6, 'mart_purchase', 90000, 'pokedollars', 3, 'High-cost TM ($90,000)'),
    'TM16': ('Kiloude City Mart', 9, 'mart_purchase', 10000, 'pokedollars', 5, 'Postgame mart ($10,000)'),
    'TM17': ('Parfum Palace', 1, 'story_gift', 0, 'free', 1, 'Furfrou quest — very early Protect!'),
    'TM18': ('Lumiose City Mart', 1, 'mart_purchase', 50000, 'pokedollars', 3, 'Weather TM ($50,000)'),
    'TM19': ('Route 8', 1, 'npc_gift', 0, 'free', 1, 'Girl on Route 8 — super early Roost!'),
    'TM20': ('Lumiose City Mart', 1, 'mart_purchase', 10000, 'pokedollars', 2, 'Early Lumiose Mart ($10,000)'),
    'TM21': ('Cyllage City', 1, 'npc_gift', 0, 'free', 1, 'NPC in Cyllage'),
    'TM22': ('Route 21', 7, 'field_pickup', 0, 'free', 2, 'Requires Cut/Strength'),
    'TM23': ('Battle Maison', 9, 'bp_shop', 32, 'bp', 5, 'Postgame 32 BP'),
    'TM24': ('Lumiose Gym', 4, 'gym_reward', 0, 'free', 1, 'Clemont Gym reward'),
    'TM25': ('Anistar City Mart', 6, 'mart_purchase', 70000, 'pokedollars', 3, 'High-cost nuke TM ($70,000)'),
    'TM26': ('Route 22', 7, 'hidden_or_sidequest', 0, 'free', 3, 'Requires Waterfall/Surf'),
    'TM27': ('Route 4', 1, 'story_gift', 0, 'free', 1, 'Prof. Sycamore aide'),
    'TM28': ('Shalour City Mart', 2, 'mart_purchase', 10000, 'pokedollars', 2, 'Cheap coverage TM ($10,000)'),
    'TM29': ('Pokemon Village', 7, 'field_pickup', 0, 'free', 2, 'Pokemon Village'),
    'TM30': ('Terminus Cave', 7, 'field_pickup', 0, 'free', 2, 'Terminus Cave'),
    'TM31': ('Terminus Cave', 7, 'field_pickup', 0, 'free', 2, 'Terminus Cave'),
    'TM32': ('Anistar City Mart', 6, 'mart_purchase', 10000, 'pokedollars', 2, 'Anistar Mart ($10,000)'),
    'TM33': ('Kiloude City Mart', 9, 'mart_purchase', 10000, 'pokedollars', 5, 'Postgame mart'),
    'TM34': ('Battle Maison', 9, 'bp_shop', 32, 'bp', 5, 'Postgame 32 BP'),
    'TM35': ('Anistar City', 6, 'npc_gift', 0, 'free', 1, 'Hex Maniac in Anistar Pokemon Center'),
    'TM36': ('Route 19', 7, 'field_pickup', 0, 'free', 2, 'Route 19 swamp'),
    'TM37': ('Lumiose City Mart', 1, 'mart_purchase', 50000, 'pokedollars', 3, 'Weather TM ($50,000)'),
    'TM38': ('Anistar City Mart', 6, 'mart_purchase', 70000, 'pokedollars', 3, 'High-cost nuke TM ($70,000)'),
    'TM39': ('Cyllage Gym', 1, 'gym_reward', 0, 'free', 1, 'Grant Gym reward'),
    'TM40': ('Connecting Cave', 1, 'field_pickup', 0, 'free', 2, 'Requires Strength/Surf'),
    'TM41': ('Laverre City', 5, 'npc_gift', 0, 'free', 1, 'Laverre NPC'),
    'TM42': ('Dendemille Town', 6, 'npc_gift', 0, 'free', 1, 'Dendemille NPC'),
    'TM43': ('Route 13', 4, 'field_pickup', 0, 'free', 2, 'Kalos Power Plant area'),
    'TM44': ('Cyllage City Hotel', 1, 'npc_gift', 0, 'free', 1, 'Early Rest pickup'),
    'TM45': ('Route 12', 3, 'npc_gift', 0, 'free', 1, 'Route 12 NPC'),
    'TM46': ('Camphrier Town', 1, 'npc_gift', 0, 'free', 1, 'Early Thief'),
    'TM47': ('Tower of Mastery', 2, 'npc_gift', 0, 'free', 1, 'Shalour NPC'),
    'TM48': ('Battle Maison', 9, 'bp_shop', 16, 'bp', 5, 'Postgame 16 BP'),
    'TM49': ('Lumiose City', 1, 'npc_gift', 0, 'free', 1, 'Lumiose Hotel'),
    'TM50': ('Kiloude City Mart', 9, 'mart_purchase', 50000, 'pokedollars', 5, 'Postgame mart'),
    'TM51': ('Battle Maison', 9, 'bp_shop', 32, 'bp', 5, 'Postgame 32 BP'),
    'TM52': ('Anistar City Mart', 6, 'mart_purchase', 70000, 'pokedollars', 3, 'High-cost TM ($70,000)'),
    'TM53': ('Route 20', 7, 'field_pickup', 0, 'free', 2, 'Winding Woods'),
    'TM54': ('Lumiose City Lab', 1, 'npc_gift', 0, 'free', 1, 'Sycamore Lab 1F'),
    'TM55': ('Coumarine City', 3, 'npc_gift', 0, 'free', 1, 'Coumarine Hotel — early Scald!'),
    'TM56': ('Lost Hotel', 6, 'field_pickup', 0, 'free', 2, 'Lost Hotel'),
    'TM57': ('Route 13', 4, 'field_pickup', 0, 'free', 2, 'Route 13'),
    'TM58': ('Kiloude City', 9, 'npc_gift', 0, 'free', 5, 'Postgame'),
    'TM59': ('Battle Maison', 9, 'bp_shop', 24, 'bp', 5, 'Postgame 24 BP'),
    'TM60': ('Battle Maison', 9, 'bp_shop', 16, 'bp', 5, 'Postgame 16 BP'),
    'TM61': ('Route 14', 5, 'field_pickup', 0, 'free', 2, 'Route 14 swamp'),
    'TM62': ('Coumarine City', 3, 'npc_gift', 0, 'free', 2, 'Quiz NPC'),
    'TM63': ('Coumarine City', 3, 'npc_gift', 0, 'free', 1, 'NPC near monorail'),
    'TM64': ('Battle Maison', 9, 'bp_shop', 48, 'bp', 5, 'Postgame 48 BP'),
    'TM65': ('Glittering Cave', 1, 'field_pickup', 0, 'free', 2, 'Early Shadow Claw!'),
    'TM66': ('Geosenge Town', 2, 'npc_gift', 0, 'free', 1, 'Geosenge NPC'),
    'TM67': ('Battle Maison', 9, 'bp_shop', 24, 'bp', 5, 'Postgame 24 BP'),
    'TM68': ('Kiloude City Mart', 9, 'mart_purchase', 90000, 'pokedollars', 5, 'Postgame mart'),
    'TM69': ('Route 11', 2, 'field_pickup', 0, 'free', 1, 'Route 11'),
    'TM70': ('Reflection Cave', 2, 'npc_gift', 0, 'free', 1, 'Tierno in Reflection Cave'),
    'TM71': ('Frost Cavern', 6, 'field_pickup', 0, 'free', 2, 'Frost Cavern'),
    'TM72': ('Battle Maison', 9, 'bp_shop', 48, 'bp', 5, 'Postgame 48 BP'),
    'TM73': ('Route 10', 2, 'field_pickup', 0, 'free', 1, 'Early Thunder Wave!'),
    'TM74': ('Reflection Cave', 2, 'field_pickup', 0, 'free', 2, 'Reflection Cave'),
    'TM75': ('Lumiose City Mart', 1, 'mart_purchase', 10000, 'pokedollars', 2, 'Early Swords Dance ($10,000)!'),
    'TM76': ('Lumiose City Mart', 1, 'mart_purchase', 10000, 'pokedollars', 2, 'Early Struggle Bug ($10,000)'),
    'TM77': ('Anistar City', 6, 'npc_gift', 0, 'free', 1, 'Anistar NPC'),
    'TM78': ('Lumiose City Mart', 1, 'mart_purchase', 10000, 'pokedollars', 2, 'Early Bulldoze ($10,000)!'),
    'TM79': ('Frost Cavern', 6, 'field_pickup', 0, 'free', 2, 'Frost Cavern'),
    'TM80': ('Coumarine City', 3, 'npc_gift', 0, 'free', 1, 'Coumarine Hotel — early Rock Slide!'),
    'TM81': ('Azure Bay', 3, 'field_pickup', 0, 'free', 2, 'Requires Surf'),
    'TM82': ('Lumiose Museum', 1, 'npc_gift', 0, 'free', 1, 'Early Dragon Tail!'),
    'TM83': ('Santalune Gym', 0, 'gym_reward', 0, 'free', 1, 'Viola Gym reward (Infestation)'),
    'TM84': ('Shalour City Mart', 2, 'mart_purchase', 10000, 'pokedollars', 2, 'Cheap early Poison Jab ($10,000)!'),
    'TM85': ('Battle Maison', 9, 'bp_shop', 24, 'bp', 5, 'Postgame 24 BP'),
    'TM86': ('Coumarine Gym', 3, 'gym_reward', 0, 'free', 1, 'Ramos Gym reward'),
    'TM87': ('Battle Maison', 9, 'bp_shop', 24, 'bp', 5, 'Postgame 24 BP'),
    'TM88': ('Cyllage City Hotel', 1, 'npc_gift', 0, 'free', 1, 'Early Sleep Talk'),
    'TM89': ('Coumarine City', 3, 'npc_gift', 0, 'free', 1, 'Free mid-game U-turn in Coumarine Station!'),
    'TM90': ('Anistar City', 6, 'npc_gift', 0, 'free', 1, 'Free Substitute in Anistar!'),
    'TM91': ('Kiloude City', 9, 'npc_gift', 0, 'free', 5, 'Postgame'),
    'TM92': ('Coumarine City', 3, 'npc_gift', 0, 'free', 1, 'Free mid-game Trick Room!'),
    'TM93': ('Kiloude City Mart', 9, 'mart_purchase', 10000, 'pokedollars', 5, 'Postgame mart'),
    'TM94': ('Ambrette Town', 1, 'npc_gift', 0, 'free', 1, 'Early Rock Smash'),
    'TM95': ('Lost Hotel', 6, 'field_pickup', 0, 'free', 2, 'Lost Hotel'),
    'TM96': ('Ambrette Hotel', 1, 'npc_gift', 0, 'free', 1, 'Early Nature Power'),
    'TM97': ('Route 15', 5, 'hidden_or_sidequest', 0, 'free', 3, 'Requires Waterfall/Surf'),
    'TM98': ('Shalour Gym', 2, 'gym_reward', 0, 'free', 1, 'Korrina Gym reward (Power-Up Punch)'),
    'TM99': ('Laverre Gym', 5, 'gym_reward', 0, 'free', 1, 'Valerie Gym reward (Dazzling Gleam)'),
    'TM100': ('Coumarine City', 3, 'npc_gift', 0, 'free', 1, 'Coumarine NPC'),
    'HM01': ('Parfum Palace', 1, 'field_pickup', 0, 'free', 1, 'Parfum Palace maze'),
    'HM02': ('Coumarine City', 3, 'story_gift', 0, 'free', 1, 'Prof. Sycamore'),
    'HM03': ('Shalour City', 2, 'story_gift', 0, 'free', 1, 'Calem/Serena'),
    'HM04': ('Cyllage City', 1, 'story_gift', 0, 'free', 1, 'Grant'),
    'HM05': ('Route 19', 7, 'story_gift', 0, 'free', 1, 'Shauna'),
}


def ingest_xy_legacy_tms(conn: sqlite3.Connection):
    hack_id = get_hack_id(conn, 'xy_legacy')
    conn.execute('DELETE FROM tm_availability WHERE hack_id = ?', (hack_id,))
    with open('research/sources/xy_legacy_game_data.json') as f:
        xy = json.load(f)
    rows = []
    for m in xy['machines']:
        lbl = m['label']
        mv = m['move']['name']
        mtype = 'HM' if lbl.startswith('HM') else 'TM'
        loc, sp, om, cost, curr, tier, note = KALOS_TM_AVAIL.get(
            lbl, ('Kalos', 5, 'field_pickup', 0, 'free', 2, '')
        )
        breq = 'After Champion' if sp >= 9 else f'{sp} badges'
        rows.append((hack_id, mtype, lbl, mv, 1, loc, sp, breq, om, cost, curr, tier, note))
    conn.executemany(
        '''INSERT OR REPLACE INTO tm_availability
           (hack_id, machine_type, code, move_name, is_reusable, location, split_index,
            badge_requirement, obtain_method, cost_amount, cost_currency, investment_tier, prereq_notes)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        rows,
    )
    print(f'[xy_legacy] tm_availability={len(rows)} entries')


def main():
    init_db()
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    try:
        ingest_bb2_and_cascade_tms(conn)
        ingest_yellow_legacy_tms(conn)
        ingest_crystal_legacy_tms(conn)
        ingest_emerald_legacy_tms(conn)
        ingest_xy_legacy_tms(conn)
        conn.commit()
        tot = conn.execute('SELECT COUNT(*) FROM tm_availability').fetchone()[0]
        print(f'\nTOTAL tm_availability rows = {tot:,}')
    finally:
        conn.close()


if __name__ == '__main__':
    main()
