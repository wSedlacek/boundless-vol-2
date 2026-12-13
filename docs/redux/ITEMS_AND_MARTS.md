# Boundless Black 2 Redux — PokéMarts & Overworld Items Guide

> Auto-generated from `data/redux/economy_marts.json` (22 PokéMarts) and `data/redux/economy_items.json` (131 ground/hidden/Johto items).
> **Law 9 Player Item Preservation:** All unique held items (`BrightPowder`, `Sticky Barb`, `Grip Claw`, `Smoke Ball`), all 9 Driftveil Breeding Incenses, all 8 Shopping Mall Nine X-Items, all Mega Stones, Evolution Items, Key Items, and HMs are 100% preserved.

## 1. Curated PokéMarts (22)

| Mart ID | Location / Clerk | Mode | Inventory / Additions |
|---:|---|---|---|
| 0 | **Standard PokéMart (0 Badges — Aspertia / Floccesy)** | Expanded (`add_items`) | + TM83, TM17, Oran Berry, Pecha Berry |
| 1 | **Standard PokéMart (1 Badge — Virbank / Castelia)** | Expanded (`add_items`) | + TM83, TM17, TM12, TM39, TM76, TM99, Sitrus Berry, Heart Scale |
| 2 | **Standard PokéMart (3 Badges — Nimbasa / Driftveil)** | Expanded (`add_items`) | + TM83, TM17, TM12, TM39, TM31, TM05, TM47, TM78, TM40, TM115, TM100, TM111, Heart Scale, Ability Capsule, Red Shard, Blue Shard, Yellow Shard, Green Shard |
| 3 | **Standard PokéMart (5 Badges — Mistralton / Lentimas / Undella)** | Expanded (`add_items`) | + TM83, TM17, TM12, TM39, TM31, TM05, TM115, TM61, TM89, TM72, TM80, TM42, TM107, TM117, Heart Scale, Ability Capsule, Red Shard, Blue Shard, Yellow Shard, Green Shard |
| 4 | **Standard PokéMart (7 Badges — Opelucid / Humilau)** | Expanded (`add_items`) | + TM83, TM17, TM12, TM31, TM05, TM115, TM61, TM89, TM72, TM75, TM90, TM06, TM92, TM110, TM107, TM117, Heart Scale, Ability Capsule, Red Shard, Blue Shard, Yellow Shard, Green Shard |
| 5 | **Standard PokéMart (8 Badges — Victory Road / Pokémon League)** | Expanded (`add_items`) | + TM83, TM17, TM12, TM31, TM05, TM115, TM61, TM89, TM72, TM75, TM90, TM06, TM92, TM26, TM13, TM24, TM35, TM36, TM30, TM29, TM53, TM91, TM122, Heart Scale, Ability Capsule, Red Shard, Blue Shard, Yellow Shard, Green Shard |
| 6 | **Early Town Specialty Clerk (Aspertia / Floccesy)** | Curated Stock | Quick Ball, Nest Ball, Repeat Ball, Berry Juice, Oran Berry, Pecha Berry, Cheri Berry, Chesto Berry, Chople Berry, Soothe Bell |
| 9 | **Virbank / Castelia Specialty Clerk** | Curated Stock | Heal Ball, Net Ball, Nest Ball, Sitrus Berry, Lum Berry, Kebia Berry, Tanga Berry, Occa Berry, Black Sludge, SilverPowder |
| 28 | **Nimbasa City Specialty Clerk** | Curated Stock | Heal Ball, Net Ball, Wacan Berry, Shuca Berry, Air Balloon, Light Clay, Terrain Extender, Electric Seed, Wide Lens |
| 11 | **Driftveil City Specialty Clerk** | Curated Stock | Net Ball, Nest Ball, Dusk Ball, Rindo Berry, Passho Berry, Smooth Rock, Damp Rock, White Herb, Mental Herb, Rocky Helmet |
| 13 | **Mistralton City Specialty Clerk** | Curated Stock | Dusk Ball, Timer Ball, Quick Ball, Coba Berry, Charti Berry, Heavy-Duty Boots, Safety Goggles, Power Herb, Red Card |
| 29 | **Undella Town Specialty Clerk** | Curated Stock | Luxury Ball, Dive Ball, Net Ball, Yache Berry, Haban Berry, Heat Rock, Icy Rock, Eject Button, Shed Shell |
| 18 | **Lacunosa Town Specialty Clerk** | Curated Stock | Luxury Ball, Dive Ball, Kasib Berry, Colbur Berry, Payapa Berry, Babiri Berry, Grassy Seed, Psychic Seed, Misty Seed |
| 31 | **Opelucid / League Specialty Clerk** | Curated Stock | Heal Ball, Nest Ball, Dusk Ball, Focus Sash, Weakness Policy, Assault Vest, Choice Band, Choice Specs, Choice Scarf, Life Orb |
| 14 | **Icirrus / Postgame Specialty Clerk** | Curated Stock | Dusk Ball, Timer Ball, Quick Ball, Leftovers, Black Sludge, Rocky Helmet, Eviolite, Flame Orb, Toxic Orb, Booster Energy |
| 22 | **Driftveil Market Stall (Incenses + Mid-Game Held Items)** | Expanded (`add_items`) | + Muscle Band, Wise Glasses, Expert Belt, Leftovers, Black Sludge, Shell Bell, Scope Lens, Eviolite, Metronome |
| 20 | **Shopping Mall Nine Battle Clerk (X-Items + Tactical Gear)** | Expanded (`add_items`) | + Heavy-Duty Boots, Assault Vest, Safety Goggles, Weakness Policy, Focus Sash, Air Balloon, Light Clay, Life Orb, Terrain Extender, Shed Shell |
| 7 | **Setup TM Clerk (Calm Mind / Bulk Up)** | Expanded (`add_items`) | + TM75, TM01, TM69, TM90, TM92 |
| 10 | **Nimbasa City Utility TM Clerk** | Expanded (`add_items`) | + TM12, TM31, TM05, TM20, TM115, TM100, TM111 |
| 12 | **Mistralton City Weather & Flying TM Clerk** | Expanded (`add_items`) | + TM61, TM80, TM40, TM62, TM107, TM104 |
| 17 | **Shopping Mall Nine Power TM Clerk** | Expanded (`add_items`) | + TM52, TM71, TM50, TM34, TM36, TM53, TM91, TM117, TM110 |
| 24 | **Shopping Mall Nine Modern Gen 8/9 TM Clerk** | Expanded (`add_items`) | + TM107, TM111, TM115, TM117, TM110, TM99, TM100 |

## 2. Overworld, Hidden & Johto Item Upgrades (131)

| Kind | Location / Script | Replaced Item | New Redux Reward |
|---|---|---|---|
| `overworld_ball` | Route 19 | ~~Potion~~ | **Oran Berry** ×3 |
| `overworld_ball` | Floccesy Town | ~~X Speed~~ | **Soothe Bell** |
| `overworld_ball` | Route 20 | ~~Dire Hit~~ | **Muscle Band** |
| `overworld_ball` | Floccesy Ranch | ~~X Attack~~ | **Berry Juice** |
| `overworld_ball` | Floccesy Ranch | ~~Potion~~ | **Chople Berry** ×2 |
| `overworld_ball` | Virbank City | ~~Poké Toy~~ | **Pecha Berry** ×3 |
| `overworld_ball` | Virbank Complex | ~~X Accuracy~~ | **Kebia Berry** ×2 |
| `overworld_ball` | Virbank Complex | ~~Super Potion~~ | **TM111** |
| `overworld_ball` | Castelia City | ~~Guard Spec.~~ | **Heavy-Duty Boots** |
| `overworld_ball` | Castelia City | ~~Repel~~ | **Occa Berry** ×2 |
| `overworld_ball` | Castelia Sewers | ~~X Special~~ | **Safety Goggles** |
| `overworld_ball` | Castelia Sewers | ~~X Sp. Def~~ | **Lum Berry** ×2 |
| `overworld_ball` | Castelia Sewers | ~~Pearl~~ | **Eject Button** |
| `overworld_ball` | Route 4 | ~~Stardust~~ | **Terrain Extender** |
| `overworld_ball` | Desert Resort | ~~Stardust~~ | **Smooth Rock** |
| `overworld_ball` | Desert Resort | ~~Nugget~~ | **Focus Sash** |
| `overworld_ball` | Relic Castle | ~~Ultra Ball~~ | **TM115** |
| `overworld_ball` | Nimbasa City | ~~Parlyz Heal~~ | **Shuca Berry** ×2 |
| `overworld_ball` | Route 16 | ~~Heal Ball~~ | **White Herb** |
| `overworld_ball` | Lostlorn Forest | ~~Ultra Ball~~ | **TM100** |
| `overworld_ball` | Route 5 | ~~Super Repel~~ | **Damp Rock** |
| `overworld_ball` | Route 5 | ~~Hyper Potion~~ | **Rindo Berry** ×2 |
| `overworld_ball` | Relic Passage | ~~Big Pearl~~ | **Weakness Policy** |
| `overworld_ball` | Relic Passage | ~~Escape Rope~~ | **Assault Vest** |
| `overworld_ball` | Route 6 | ~~Ultra Ball~~ | **TM107** |
| `overworld_ball` | Chargestone Cave | ~~Full Heal~~ | **Electric Seed** |
| `overworld_ball` | Chargestone Cave | ~~Max Repel~~ | **Choice Scarf** |
| `overworld_ball` | Chargestone Cave | ~~Escape Rope~~ | **Charti Berry** ×2 |
| `overworld_ball` | Mistralton Cave | ~~Hyper Potion~~ | **Coba Berry** ×2 |
| `overworld_ball` | Mistralton City | ~~Max Repel~~ | **Heavy-Duty Boots** |
| `overworld_ball` | Celestial Tower | ~~Hyper Potion~~ | **Kasib Berry** ×2 |
| `overworld_ball` | Reversal Mountain | ~~Max Repel~~ | **Life Orb** |
| `overworld_ball` | Reversal Mountain | ~~Hyper Potion~~ | **Mental Herb** |
| `overworld_ball` | Strange House | ~~Full Heal~~ | **TM117** |
| `overworld_ball` | Route 13 | ~~Max Repel~~ | **Choice Band** |
| `overworld_ball` | Route 13 | ~~Hyper Potion~~ | **Yache Berry** ×2 |
| `overworld_ball` | Route 14 | ~~Big Pearl~~ | **Weakness Policy** |
| `overworld_ball` | Route 12 | ~~Max Potion~~ | **Choice Specs** |
| `overworld_ball` | Village Bridge | ~~Ultra Ball~~ | **Leftovers** |
| `overworld_ball` | Route 11 | ~~Full Heal~~ | **TM110** |
| `overworld_ball` | Route 9 | ~~Quick Ball~~ | **Haban Berry** ×2 |
| `overworld_ball` | Route 21 | ~~Big Pearl~~ | **Heavy-Duty Boots** |
| `overworld_ball` | Seaside Cave | ~~Max Repel~~ | **Passho Berry** ×2 |
| `overworld_ball` | Route 22 | ~~Max Potion~~ | **Assault Vest** |
| `overworld_ball` | Giant Chasm | ~~Max Repel~~ | **TM122** |
| `overworld_ball` | Giant Chasm | ~~Star Piece~~ | **Icy Rock** |
| `overworld_ball` | Route 23 | ~~Star Piece~~ | **Choice Band** |
| `overworld_ball` | Route 23 | ~~TM05~~ | **TM26** |
| `overworld_ball` | Route 23 | ~~TM12~~ | **TM75** |
| `overworld_ball` | Victory Road | ~~Max Repel~~ | **Life Orb** |
| `overworld_ball` | Victory Road | ~~Escape Rope~~ | **Focus Sash** |
| `overworld_ball` | Victory Road | ~~Max Repel~~ | **Choice Specs** |
| `overworld_ball` | Twist Mountain | ~~Full Restore~~ | **Booster Energy** |
| `hidden_item` | Route 20 | ~~Big Mushroom~~ | **Oran Berry** ×3 |
| `hidden_item` | Virbank City | ~~Antidote~~ | **Pecha Berry** ×3 |
| `hidden_item` | Virbank Complex | ~~Pearl~~ | **Metal Coat** |
| `hidden_item` | Virbank Complex | ~~TinyMushroom~~ | **Ability Capsule** |
| `hidden_item` | Route 16 | ~~TinyMushroom~~ | **Big Root** |
| `hidden_item` | Route 6 | ~~Big Mushroom~~ | **Red Card** |
| `hidden_item` | Route 7 | ~~TinyMushroom~~ | **Colbur Berry** ×2 |
| `hidden_item` | Undella Town | ~~Pearl~~ | **Heart Scale** ×2 |
| `hidden_item` | Abundant Shrine | ~~Big Mushroom~~ | **Grassy Seed** |
| `hidden_item` | Abundant Shrine | ~~TinyMushroom~~ | **Ability Patch** |
| `hidden_item` | Village Bridge | ~~Big Mushroom~~ | **Bottle Cap** |
| `hidden_item` | Nimbasa City | ~~Pass Orb~~ | **Ability Capsule** |
| `hidden_item` | Driftveil City | ~~Pass Orb~~ | **White Herb** |
| `hidden_item` | Mistralton City | ~~Pass Orb~~ | **Mental Herb** |
| `hidden_item` | Icirrus City | ~~Pass Orb~~ | **Sitrus Berry** ×2 |
| `hidden_item` | Opelucid City | ~~Pass Orb~~ | **Ability Patch** |
| `hidden_item` | Lacunosa Town | ~~Pass Orb~~ | **Shed Shell** |
| `hidden_item` | Undella Town | ~~Pass Orb~~ | **Wacan Berry** ×2 |
| `hidden_item` | Black City | ~~Pass Orb~~ | **Red Card** |
| `hidden_item` | White Forest | ~~Pass Orb~~ | **Ability Capsule** |
| `hidden_item` | Nimbasa City | ~~Pass Orb~~ | **Yache Berry** ×2 |
| `hidden_item` | Driftveil City | ~~Pass Orb~~ | **Choice Band** |
| `hidden_item` | Mistralton City | ~~Pass Orb~~ | **Choice Specs** |
| `hidden_item` | Icirrus City | ~~Pass Orb~~ | **Ability Patch** |
| `hidden_item` | Opelucid City | ~~Pass Orb~~ | **Haban Berry** ×2 |
| `hidden_item` | Opelucid City | ~~Pass Orb~~ | **Weakness Policy** |
| `hidden_item` | Lacunosa Town | ~~Pass Orb~~ | **Focus Sash** |
| `hidden_item` | Undella Town | ~~Pass Orb~~ | **Assault Vest** |
| `hidden_item` | Black City | ~~Pass Orb~~ | **Leftovers** |
| `hidden_item` | White Forest | ~~Pass Orb~~ | **Choice Scarf** |
| `hidden_item` | Route 5 | ~~Pass Orb~~ | **Ability Patch** |
| `hidden_item` | Route 6 | ~~Pass Orb~~ | **Eviolite** |
| `hidden_item` | Route 7 | ~~Pass Orb~~ | **Heavy-Duty Boots** |
| `hidden_item` | Route 8 | ~~Pass Orb~~ | **Life Orb** |
| `hidden_item` | Route 9 | ~~Pass Orb~~ | **Gold Bottle Cap** |
| `hidden_item` | Route 11 | ~~Pass Orb~~ | **Rocky Helmet** |
| `hidden_item` | Route 12 | ~~Pass Orb~~ | **Bottle Cap** |
| `hidden_item` | Route 13 | ~~Pass Orb~~ | **Ability Capsule** |
| `hidden_item` | Route 14 | ~~Pass Orb~~ | **Lum Berry** ×2 |
| `hidden_item` | Route 15 | ~~Pass Orb~~ | **Power Herb** |
| `hidden_item` | Route 15 | ~~Pass Orb~~ | **Safety Goggles** |
| `hidden_item` | Route 16 | ~~Pass Orb~~ | **Booster Energy** |
| `script_gift_28` | Route 10 | ~~Max Potion~~ | **Heavy-Duty Boots** |
| `script_gift_28` | Olivine City | ~~Full Heal~~ | **Choice Scarf** |
| `script_gift_28` | Olivine City | ~~Pearl~~ | **Choice Band** |
| `script_gift_28` | New Bark Town | ~~Max Potion~~ | **Choice Specs** |
| `script_gift_28` | Route 30 | ~~Max Potion~~ | **Life Orb** |
| `script_gift_28` | Violet City | ~~Max Potion~~ | **Assault Vest** |
| `script_gift_28` | Route 32 | ~~Max Potion~~ | **Leftovers** |
| `script_gift_28` | Azalea Town | ~~Full Heal~~ | **Focus Sash** |
| `script_gift_28` | Route 34 | ~~Max Potion~~ | **Weakness Policy** |
| `script_gift_28` | Goldenrod City | ~~Max Potion~~ | **Rocky Helmet** |
| `script_gift_28` | Route 36 | ~~Full Heal~~ | **Ability Patch** |
| `script_gift_28` | Route 36 | ~~TM94~~ | **Gold Bottle Cap** |
| `script_gift_28` | Ecruteak City | ~~Max Potion~~ | **Booster Energy** |
| `script_gift_28` | Route 39 | ~~X Attack~~ | **Eviolite** |
| `script_gift_28` | Ruins of Alph | ~~Great Ball~~ | **Safety Goggles** |
| `script_gift_28` | Route 42 | ~~Max Potion~~ | **Terrain Extender** |
| `script_gift_28` | Lake of Rage | ~~Max Potion~~ | **Ability Capsule** |
| `script_gift_28` | Route 40 | ~~Max Potion~~ | **Bottle Cap** |
| `script_gift_28` | Olivine Lighthouse | ~~Max Potion~~ | **Air Balloon** |
| `script_gift_28` | Burned Tower | ~~Full Heal~~ | **White Herb** |
| `script_gift_28` | Union Cave | ~~Full Heal~~ | **TM120** |
| `script_gift_28` | Union Cave | ~~X Speed~~ | **TM121** |
| `script_gift_28` | Ilex Forest | ~~Full Heal~~ | **TM122** |
| `script_gift_28` | Ilex Forest | ~~Max Potion~~ | **TM123** |
| `script_gift_28` | Ilex Forest | ~~Full Heal~~ | **TM124** |
| `script_gift_28` | Slowpoke Well | ~~Great Ball~~ | **TM125** |
| `script_gift_28` | Slowpoke Well | ~~Max Potion~~ | **Heavy-Duty Boots** |
| `script_gift_28` | Slowpoke Well | ~~Full Heal~~ | **Choice Scarf** |
| `script_gift_28` | National Park | ~~Full Heal~~ | **Choice Band** |
| `script_gift_28` | National Park | ~~Full Heal~~ | **Choice Specs** |
| `script_gift_28` | Mahogany Town | ~~Full Heal~~ | **Life Orb** |
| `script_gift_28` | Dragon's Den | ~~Max Potion~~ | **Assault Vest** |
| `overworld_ball` | Route 20 | ~~Parlyz Heal~~ | **Wise Glasses** |
| `hidden_item` | Route 4 | ~~Hyper Potion~~ | **Air Balloon** |
| `hidden_item` | Route 4 | ~~Stardust~~ | **Wacan Berry** ×2 |
| `overworld_ball` | Reversal Mountain | ~~Nugget~~ | **Heat Rock** |
