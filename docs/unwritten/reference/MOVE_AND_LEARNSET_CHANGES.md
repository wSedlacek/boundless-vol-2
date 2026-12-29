# Pokémon Unwritten base — Move, Level-Up Learnset & TM Compatibility Changes

> Auto-generated from `data/unwritten/base/balance_moves.json` (301 moves) and `data/unwritten/base/balance_learnsets.json` (920 custom level-up learnsets, 435 TM01–TM95 compatibility additions, 200 TML1 TM96–TM199 compatibility additions, 171 retyped breedable egg-move lines in `a/1/2/4`).
> **Technician Note (`<= 60 BP`):** Because `Aerial Ace` is buffed to **70 BP** and `Pounce` to **65 BP**, both moves intentionally rise above Technician's `<= 60 BP` threshold—so Burgh's `Mega Scizor` receives Technician boosts strictly on `Bullet Punch` and `Dual Wingbeat`.
> **Egg Moves & Breeding (`a/1/2/4`):** All **171** retyped breedable families receive matching STAB egg moves in `a/1/2/4`; mid-game **`Ditto` (`5%`)** is catchable in Split 5 **Chargestone Cave B2F (`enc_22`)**, while BW2's Route 3 Day Care unlocks in the Postgame.

## 1. Move Buffs & Modernizations (252)

| Move | Type | Cat | Power | Acc | PP | Notes |
|---|---|---|---:|---:|---:|---|
| **Absorb** | Grass | Spec | 20 → **40** | 100 | 25 |  |
| **Acid** | Poison | Spec | 40 → **50** | 100 | 30 |  |
| **Aerial Ace** | Flying | Phys | 60 → **70** | — | 20 |  |
| **Aeroblast** | Flying | Spec | 100 | 95 → **100** | 5 | 3-hack consensus (CW2/RR/VW+): 95% -> 100% accuracy |
| **Air Cutter** | Flying | Spec | 55 → **70** | 95 → **100** | 25 |  |
| **Anchor Shot** | Steel | Phys | 80 → **90** | 100 | 20 |  |
| **AncientPower** | Rock | Spec | 60 → **80** | 100 | 5 |  |
| **Apple Acid** | Grass | Spec | 80 → **90** | 100 | 10 |  |
| **Aqua Tail** | Water | Phys | 90 → **100** | 90 → **100** | 10 | 3-hack consensus (RR/VW+/XYL): 95% -> 100% accuracy |
| **Arm Thrust** | Fighting | Phys | 15 → **20** | 100 | 20 | 50-100 BP multi-hit Fighting STAB |
| **Astonish** | Ghost | Phys | 30 → **45** | 100 | 15 | Usable early-game Ghost STAB |
| **Attack Order** | Bug | Phys | 90 → **100** | 100 | 15 |  |
| **Aura Sphere** | Fighting | Spec | 90 | — | 20 |  |
| **Aurora Beam** | Ice | Spec | 65 → **75** | 100 | 20 |  |
| **Baneful Bunker** | Poison | Status | 0 | 0 → **101** | 10 | Champions 2026 nerf (10->10 PP) |
| **Barrage** | Normal | Phys | 15 → **25** | 85 → **100** | 20 | Cascade W2 / X&Y Legacy: 15/85% -> 25/100% |
| **Beak Blast** | Flying | Phys | 100 → **120** | 100 | 15 |  |
| **Bind** | Normal | Phys | 15 → **35** | 85 → **100** | 20 | Binding move parity with Wrap: 15/85% -> 35/100% |
| **Blast Burn** | Fire | Spec | 150 | 90 → **100** | 5 | 3-hack consensus (CW2/RR/VW+): starter ultimate 90% -> 100% |
| **Blaze Kick** | Fire | Phys | 85 → **95** | 90 → **95** | 10 | Reliable high-crit Fire kick |
| **Bleakwind Storm** | Flying | Spec | 100 | 80 → **90** | 10 | Law 7a signature reliability floor (100 BP, 80% -> 90% acc) |
| **Blue Flare** | Fire | Spec | 130 | 85 → **90** | 5 | Law 7a signature reliability floor (130 BP, 85% -> 90% acc) |
| **Bolt Strike** | Electric | Phys | 130 | 85 → **90** | 5 | Law 7a signature reliability floor (130 BP, 85% -> 90% acc) |
| **Bone Club** | Ground | Phys | 65 → **75** | 85 → **100** | 20 |  |
| **Bone Rush** | Ground | Phys | 25 | 90 → **100** | 10 | Reliable multi-hit Ground STAB |
| **Bonemerang** | Ground | Phys | 50 → **55** | 90 → **100** | 10 |  |
| **Bounce** | Flying | Phys | 85 → **95** | 85 → **95** | 5 |  |
| **Breaking Swipe** | Dragon | Phys | 60 → **65** | 100 | 15 | Reliable physical Dragon Atk-drop TM178 (60 -> 65 BP) |
| **Brine** | Water | Spec | 65 → **75** | 100 | 10 |  |
| **BubbleBeam** | Water | Spec | 65 → **75** | 100 | 20 |  |
| **Bug Bite** | Bug | Phys | 60 → **65** | 100 | 20 | Clean physical Bug STAB |
| **Bulldoze** | Ground | Phys | 60 → **70** | 100 | 20 |  |
| **BurningJealousy** | Fire | Spec | 70 | 100 | 5 → **10** | Practical anti-setup Fire TM173 PP (5 -> 10 PP) |
| **Charge Beam** | Electric | Spec | 50 → **80** | 90 → **100** | 10 | Reliable Electric boost chip |
| **Chatter** | Flying | Spec | 60 → **85** | 100 | 20 | 9-hack consensus (CW2/IE/BB2R/Lumi): 65 -> 85 BP |
| **Chilling Water** | Water | Spec | 50 → **65** | 100 | 20 |  |
| **Circle Throw** | Fighting | Phys | 60 | 90 → **100** | 10 | 3-hack consensus (CW2/RR/VW+): 95% -> 100% accuracy |
| **Clamp** | Water | Phys | 35 → **50** | 85 → **100** | 15 | 4-hack consensus (CW2/XYL/VW+): 35/85% -> 50/100% |
| **Comet Punch** | Normal | Phys | 18 → **25** | 85 → **100** | 15 | 5-hack consensus (CW2/IE/XYL/VW+): 18/85% -> 25/100% |
| **Confusion** | Psychic | Spec | 50 → **55** | 100 | 25 |  |
| **Crabhammer** | Water | Phys | 90 → **100** | 90 → **100** | 10 | 3-hack consensus (CW2/VW+/XYL): 95% -> 100% accuracy |
| **Cross Chop** | Fighting | Phys | 100 → **105** | 80 → **90** | 5 |  |
| **Cross Poison** | Poison | Phys | 70 → **85** | 100 | 20 | Physical Poison slashing STAB |
| **Crush Claw** | Normal | Phys | 75 → **90** | 95 → **100** | 10 |  |
| **Dark Pulse** | Dark | Spec | 80 → **90** | 100 | 15 |  |
| **Dark Void** | Dark | Status | 0 | 80 | 10 | 4-hack consensus (CW2/RR/XYL/VW+): restores Darkrai signature 50% -> 80% |
| **Darkest Lariat** | Dark | Phys | 85 → **95** | 100 | 10 | Inclement / Photonic Sun: Incineroar signature 85 -> 95 BP |
| **Diamond Storm** | Rock | Phys | 100 | 95 → **100** | 5 | Cascade W2 / RR consensus: Diancie signature 95% -> 100% |
| **Dig** | Ground | Phys | 80 → **90** | 100 | 10 | VW+ / HM parity with Dive (95) & Fly (100): 80 -> 90 BP |
| **Disarming Voice** | Fairy | Spec | 40 → **55** | 0 → **101** | 15 | Reliable early-game Fairy STAB |
| **Dive** | Water | Phys | 80 → **95** | 100 | 10 | 4-hack consensus (CW2/BB2R/XYL/VW+): HM 80 -> 95 BP |
| **Double Hit** | Normal | Phys | 35 | 90 → **100** | 10 | 3-hack consensus (CW2/RR/VW+): 95% -> 100% accuracy |
| **DoubleSlap** | Normal | Phys | 15 → **25** | 85 → **100** | 10 | 4-hack consensus (CW2/RR/XYL/VW+): 15/85% -> 25/100% |
| **Dragon Claw** | Dragon | Phys | 80 → **90** | 100 | 15 | Physical Dragon STAB parity |
| **Dragon Hammer** | Dragon | Phys | 90 → **100** | 100 | 15 |  |
| **Dragon Pulse** | Dragon | Spec | 90 → **95** | 100 | 10 |  |
| **Dragon Rush** | Dragon | Phys | 100 | 75 → **90** | 10 | Viable heavy physical Dragon option |
| **Dragon Tail** | Dragon | Phys | 60 | 90 → **100** | 10 | 3-hack consensus (CW2/RR/VW+): 95% -> 100% accuracy |
| **DragonBreath** | Dragon | Spec | 60 → **70** | 100 | 20 | Cascade W2 / BB2R consensus: mid-game Dragon 60 -> 70 BP |
| **Drain Punch** | Fighting | Phys | 75 → **80** | 100 | 10 |  |
| **Draining Kiss** | Fairy | Spec | 50 → **65** | 100 | 10 |  |
| **Drill Run** | Ground | Phys | 80 → **90** | 95 → **100** | 10 |  |
| **Dual Chop** | Dragon | Phys | 40 → **45** | 90 → **100** | 15 | Reliable 90 BP Sash-breaking Dragon strike |
| **Dual Wingbeat** | Flying | Phys | 40 | 90 → **95** | 10 | Staple physical Flying STAB QoL: 90% -> 95% acc |
| **Eerie Spell** | Psychic | Spec | 80 → **85** | 100 | 5 → **10** | Usable Psychic PP-drain signature (80/5 PP -> 85/10 PP) |
| **Egg Bomb** | Normal | Phys | 100 | 75 → **100** | 10 | Restored intuitive Normal typing (was jarring retype) |
| **Electroweb** | Electric | Spec | 55 → **65** | 95 → **100** | 15 |  |
| **Ember** | Fire | Spec | 40 → **45** | 100 | 25 |  |
| **Energy Ball** | Grass | Spec | 80 → **95** | 100 | 10 |  |
| **Fairy Wind** | Fairy | Spec | 40 → **50** | 100 | 30 |  |
| **Fire Fang** | Fire | Phys | 65 → **75** | 95 → **100** | 15 | Reliable Strong Jaw Fire fang |
| **Fire Lash** | Fire | Phys | 80 → **90** | 100 | 15 |  |
| **Fire Pledge** | Fire | Spec | 50 → **100** | 100 | 10 | 6-hack consensus: 90 -> 100 BP starter payoff |
| **Fire Punch** | Fire | Phys | 75 → **85** | 100 | 15 |  |
| **Fire Spin** | Fire | Spec | 35 → **50** | 85 → **95** | 15 |  |
| **First Impression** | Bug | Phys | 90 → **100** | 100 | 10 |  |
| **Flame Charge** | Fire | Phys | 50 → **60** | 100 | 20 |  |
| **Flame Wheel** | Fire | Phys | 60 → **75** | 100 | 25 | Early physical Fire STAB |
| **Flash Cannon** | Steel | Spec | 80 → **90** | 100 | 10 |  |
| **Fly** | Flying | Phys | 90 → **95** | 95 → **100** | 15 | Reliable Flying HM |
| **Focus Blast** | Fighting | Spec | 120 | 70 → **80** | 5 | Less RNG frustration on special Fighting coverage |
| **Frenzy Plant** | Grass | Spec | 150 | 90 → **100** | 5 | 3-hack consensus (CW2/RR/VW+): starter ultimate 90% -> 100% |
| **Frost Breath** | Ice | Spec | 40 → **60** | 90 → **100** | 10 |  |
| **Fury Attack** | Normal | Phys | 15 → **22** | 85 → **100** | 20 | Multi-hit QoL parity: 15/85% -> 22/100% |
| **Fury Cutter** | Bug | Phys | 20 → **45** | 95 → **100** | 20 |  |
| **Fury Swipes** | Normal | Phys | 18 → **22** | 80 → **100** | 15 | 4-hack consensus (CW2/RR/XYL/VW+): 18/80% -> 22/100% |
| **Gear Grind** | Steel | Phys | 50 → **60** | 85 → **100** | 15 | 3-hack consensus (CW2/RR/VW+): 90% -> 100% accuracy |
| **Giga Impact** | Normal | Phys | 150 | 90 → **100** | 5 | Cascade W2 / RR consensus: 90% -> 100% |
| **Glaciate** | Ice | Spec | 65 → **80** | 95 → **100** | 10 | 4-hack consensus (CW2/BB2R/IE/RR): 65/95% -> 80/100% |
| **Grass Pledge** | Grass | Spec | 50 → **100** | 100 | 10 | 6-hack consensus: 90 -> 100 BP starter payoff |
| **Grassy Glide** | Grass | Phys | 55 → **65** | 100 | 20 | Balanced midpoint between Gen 8 (70) & Gen 9 (55): 55 -> 65 BP |
| **Grav Apple** | Grass | Phys | 80 → **90** | 100 | 10 |  |
| **Gunk Shot** | Poison | Phys | 120 | 70 → **90** | 5 | Anti-RNG mastery (CW2/VW+): 85% -> 90% accuracy |
| **Gust** | Flying | Spec | 40 → **45** | 100 | 35 |  |
| **Hammer Arm** | Fighting | Phys | 100 → **105** | 90 → **100** | 10 | 4-hack consensus (CW2/RR/VW+/XYL): 95% -> 100% accuracy |
| **Head Charge** | Normal | Phys | 120 → **130** | 100 | 15 | Cascade W2 / X&Y Legacy: Bouffalant signature 120 -> 130 BP |
| **Head Smash** | Rock | Phys | 150 | 80 → **85** | 5 | 4-hack consensus (RR/XYL): 80% -> 85% acc |
| **High Horsepower** | Ground | Phys | 95 | 95 → **100** | 10 |  |
| **Hydro Cannon** | Water | Spec | 150 | 90 → **100** | 5 | 3-hack consensus (CW2/RR/VW+): starter ultimate 90% -> 100% |
| **Hyper Beam** | Normal | Spec | 150 | 90 → **100** | 5 | Cascade W2 / RR consensus: 90% -> 100% |
| **Hyper Drill** | Normal | Phys | 100 → **120** | 100 | 5 |  |
| **Hyper Fang** | Normal | Phys | 80 → **85** | 90 → **100** | 15 | 3-hack consensus (CW2/RR/VW+): 80/90% -> 85/100% |
| **Ice Ball** | Ice | Phys | 30 → **35** | 90 → **95** | 20 |  |
| **Ice Fang** | Ice | Phys | 65 → **75** | 95 → **100** | 15 | Reliable Strong Jaw Ice fang |
| **Ice Hammer** | Ice | Phys | 100 → **105** | 90 → **95** | 10 |  |
| **Ice Punch** | Ice | Phys | 75 → **85** | 100 | 15 |  |
| **Icicle Crash** | Ice | Phys | 85 | 90 → **100** | 10 | 3-hack consensus (CW2/RR/VW+): 95% -> 100% accuracy |
| **Icy Wind** | Ice | Spec | 55 → **65** | 95 → **100** | 15 |  |
| **Infestation** | Bug | Spec | 20 → **35** | 100 | 20 | 3-hack consensus (BB2R/XYL/CW2): 20 -> 35 BP |
| **Iron Head** | Steel | Phys | 80 → **90** | 100 | 15 |  |
| **Iron Tail** | Steel | Phys | 100 → **110** | 75 → **90** | 15 | Anti-RNG mastery (VW+/XYL): 85% -> 90% accuracy |
| **Kinesis** | Psychic | Status | 0 | 80 → **100** | 15 | X&Y Legacy / VW+ consensus: 80% -> 100% |
| **King's Shield** | Steel | Status | 0 | 0 → **101** | 10 | Champions 2026 nerf (10->10 PP) |
| **Lash Out** | Dark | Phys | 75 | 100 | 5 → **10** | Practical Dark punishment TM148 PP (5 -> 10 PP) |
| **Leaf Blade** | Grass | Phys | 90 → **95** | 100 | 15 |  |
| **Leaf Tornado** | Grass | Spec | 65 → **75** | 90 → **100** | 10 | Reliable mid-game special Grass STAB |
| **Leech Seed** | Grass | Status | 0 | 90 → **95** | 10 | Grass utility reliability QoL: 90% -> 95% acc |
| **Lick** | Ghost | Phys | 20 → **45** | 100 | 30 |  |
| **Liquidation** | Water | Phys | 85 → **90** | 100 | 10 |  |
| **Low Sweep** | Fighting | Phys | 60 → **70** | 100 | 20 |  |
| **Magical Leaf** | Grass | Spec | 60 → **70** | — | 20 |  |
| **Magnet Bomb** | Steel | Phys | 60 → **75** | — | 20 | Cascade W2 / VW+ consensus: sure-hit Steel 60 -> 75 BP |
| **Mega Drain** | Grass | Spec | 40 → **60** | 100 | 15 |  |
| **Mega Kick** | Normal | Phys | 120 | 75 → **85** | 5 |  |
| **Mega Punch** | Normal | Phys | 80 → **85** | 85 → **95** | 20 | 3-hack consensus (CW2/XYL/VW+): 80/85% -> 85/95% |
| **Megahorn** | Bug | Phys | 120 | 85 → **90** | 10 | Viable heavy physical Bug option |
| **Metal Claw** | Steel | Phys | 50 → **65** | 95 → **100** | 35 |  |
| **Metal Sound** | Steel | Status | 0 | 85 → **100** | 40 | Champions 2026 + Cascade W2: 85% -> 100% reliable SpD drop |
| **Meteor Assault** | Fighting | Phys | 150 → **170** | 100 | 5 | Champions 2026 buff: 150 -> 170 BP |
| **Meteor Beam** | Rock | Spec | 120 | 90 → **95** | 10 | Cascade W2 / RR consensus: 90% -> 95% |
| **Meteor Mash** | Steel | Phys | 100 | 85 → **95** | 10 | Reliable Steel signature punch |
| **Mirror Shot** | Steel | Spec | 65 → **75** | 85 → **100** | 10 | 3-hack consensus (CW2/RR/VW+): 95% -> 100% accuracy |
| **Mountain Gale** | Ice | Phys | 100 | 85 → **90** | 10 | Reliable heavy Ice signature parity with Icicle Crash (85% -> 90%) |
| **Mud Bomb** | Ground | Spec | 65 → **75** | 85 → **100** | 10 | 3-hack consensus (CW2/RR/VW+): 95% -> 100% accuracy |
| **Mud Shot** | Ground | Spec | 55 → **65** | 95 → **100** | 15 |  |
| **Mud-Slap** | Ground | Spec | 20 → **40** | 100 | 10 |  |
| **Muddy Water** | Water | Spec | 95 | 85 → **90** | 10 | Stronger spread Water STAB |
| **Mystical Fire** | Fire | Spec | 75 → **80** | 100 | 10 | 4-hack consensus (XYL/IE/EXWY/PSPM): 75 -> 80 BP |
| **Needle Arm** | Grass | Phys | 60 → **90** | 100 | 15 | 13-hack consensus: 80 -> 90 BP Grass contact flinch |
| **Night Daze** | Dark | Spec | 85 → **90** | 95 → **100** | 10 | 4-hack consensus (CW2/RR/VW+/XYL): 95% -> 100% accuracy |
| **Night Slash** | Dark | Phys | 70 → **85** | 100 | 15 → **20** | Physical Dark slashing STAB |
| **Obstruct** | Dark | Status | 0 | 100 → **101** | 10 | Champions 2026 nerf (10->10 PP) |
| **Octazooka** | Water | Spec | 65 → **85** | 85 → **95** | 10 |  |
| **Ominous Wind** | Ghost | Spec | 60 → **80** | 100 | 5 |  |
| **Origin Pulse** | Water | Spec | 110 | 85 → **90** | 10 | Law 7a signature reliability floor (110 BP, 85% -> 90% acc) |
| **Pay Day** | Normal | Phys | 40 → **60** | 100 | 20 | X&Y Legacy / Cascade W2: early Normal utility 40 -> 60 BP |
| **Peck** | Flying | Phys | 35 → **45** | 100 | 35 |  |
| **Pin Missile** | Bug | Phys | 14 → **25** | 85 → **100** | 20 | Reliable multi-hit Bug STAB |
| **Play Rough** | Fairy | Phys | 90 → **95** | 90 → **95** | 10 | Reliable physical Fairy STAB |
| **Poison Fang** | Poison | Phys | 50 → **65** | 100 | 15 | Strong Jaw & early Poison physical option |
| **Poison Gas** | Poison | Status | 0 | 80 → **100** | 40 | Cascade W2 / VW+ consensus: 90% -> 100% |
| **Poison Jab** | Poison | Phys | 80 → **90** | 100 | 20 |  |
| **Poison Sting** | Poison | Phys | 15 → **30** | 100 | 35 | 3-hack consensus (CW2/BB2R/XYL): early Poison STAB 15 -> 30 BP |
| **PoisonPowder** | Poison | Status | 0 | 75 → **90** | 35 | 3-hack consensus (CW2/XYL/VW+): 75% -> 90% acc |
| **Poltergeist** | Ghost | Phys | 110 | 90 → **95** | 5 | Staple physical Ghost STAB QoL: 90% -> 95% acc |
| **Pounce** | Bug | Phys | 50 → **65** | 100 | 20 |  |
| **Powder Snow** | Ice | Spec | 40 → **45** | 100 | 25 |  |
| **Power Gem** | Rock | Spec | 70 → **90** | 100 | 20 | Crisp special Rock STAB |
| **Power Whip** | Grass | Phys | 120 | 85 → **90** | 10 | Viable heavy physical Grass option |
| **Power-Up Punch** | Fighting | Phys | 40 → **50** | 100 | 20 |  |
| **PrecipiceBlades** | Ground | Phys | 120 | 85 → **90** | 10 | Law 7a signature reliability floor (120 BP, 85% -> 90% acc) |
| **Protect** | Normal | Status | 0 | — | 10 | Champions 2026 nerf (10->10 PP, trims stall loops) |
| **Psybeam** | Psychic | Spec | 65 → **75** | 100 | 20 |  |
| **Psycho Boost** | Psychic | Spec | 140 | 90 → **100** | 5 | 3-hack consensus (CW2/RR/VW+): 95% -> 100% accuracy |
| **Psycho Cut** | Psychic | Phys | 70 → **85** | 100 | 20 | Physical Psychic slashing STAB |
| **Psyshield Bash** | Psychic | Phys | 70 → **90** | 90 → **95** | 10 |  |
| **Pursuit** | Dark | Phys | 40 → **50** | 100 | 20 |  |
| **Razor Leaf** | Grass | Phys | 55 → **65** | 95 → **100** | 25 |  |
| **Razor Shell** | Water | Phys | 75 → **85** | 95 → **100** | 10 | Reliable Sharpness physical Water STAB |
| **Relic Song** | Normal | Spec | 75 → **85** | 100 | 10 | Inclement / X&Y Legacy: Meloetta signature 75 -> 85 BP |
| **RevelationDance** | Normal | Spec | 90 → **100** | 100 | 15 |  |
| **Rock Blast** | Rock | Phys | 25 | 90 → **100** | 10 | 3-hack consensus (CW2/RR/VW+): 95% -> 100% accuracy |
| **Rock Climb** | Rock | Phys | 90 → **95** | 85 → **100** | 20 | 6-hack consensus: Rock-type reliable physical Rock attack |
| **Rock Slide** | Rock | Phys | 75 | 90 → **95** | 10 | Champions 2026: 90->95% Acc, 30->20% flinch |
| **Rock Smash** | Fighting | Phys | 40 → **60** | 100 | 15 → **20** | Viable early Fighting HM & Technician STAB |
| **Rock Throw** | Rock | Phys | 50 → **55** | 90 → **100** | 15 | 4-hack consensus (CW2/RR/XYL/VW+): 50/90% -> 55/100% |
| **Rock Tomb** | Rock | Phys | 50 → **65** | 80 → **100** | 10 → **15** |  |
| **Rock Wrecker** | Rock | Phys | 150 | 90 → **100** | 5 | 3-hack consensus (CW2/RR/VW+): 95% -> 100% accuracy |
| **Rolling Kick** | Fighting | Phys | 60 → **65** | 85 → **100** | 15 | X&Y Legacy / VW+ consensus: 60/85% -> 65/100% |
| **Rollout** | Rock | Phys | 30 → **35** | 90 → **95** | 20 |  |
| **Sand Tomb** | Ground | Phys | 35 → **50** | 85 → **95** | 15 |  |
| **Sandstorm** | Rock | Status | 0 | — | 10 | Champions 2026 nerf (10->10 PP, matches Sun/Rain) |
| **Scale Shot** | Dragon | Phys | 25 | 90 → **95** | 20 | Reliable multi-hit Dragon STAB |
| **Scorching Sands** | Ground | Spec | 70 → **75** | 100 | 10 | Reliable special Ground burn STAB TM163 (70 -> 75 BP) |
| **Screech** | Normal | Status | 0 | 85 → **100** | 40 | Champions 2026 + Cascade W2: 85% -> 100% reliable Def drop |
| **Seed Bomb** | Grass | Phys | 80 → **90** | 100 | 15 |  |
| **Seed Flare** | Grass | Spec | 120 | 85 → **90** | 5 |  |
| **Shadow Claw** | Ghost | Phys | 70 → **85** | 100 | 15 | Physical Ghost slashing STAB |
| **Shadow Punch** | Ghost | Phys | 60 → **75** | — | 20 | Bridges physical Ghost STAB gap (1.3x Iron Fist Golurk/Dusknoir) |
| **Shell Trap** | Fire | Spec | 150 | 100 | 5 → **10** | Champions 2026 buff: 5 -> 10 PP |
| **Shock Wave** | Electric | Spec | 60 → **70** | — | 20 |  |
| **Signal Beam** | Bug | Spec | 75 → **85** | 100 | 15 | Strong mid-game special Bug coverage |
| **Silver Wind** | Bug | Spec | 60 → **80** | 100 | 5 |  |
| **Skitter Smack** | Bug | Phys | 70 → **75** | 90 → **100** | 10 |  |
| **Sky Attack** | Flying | Phys | 140 | 90 → **95** | 5 | Charge-turn payoff reliability: 90% -> 95% |
| **Sky Uppercut** | Fighting | Phys | 85 → **95** | 90 → **100** | 15 | 3-hack consensus (CW2/RR/VW+): 95% -> 100% accuracy |
| **Slam** | Normal | Phys | 80 → **85** | 75 → **100** | 20 | 80/75% -> 85/100% |
| **Slash** | Normal | Phys | 70 → **80** | 100 | 20 |  |
| **Sludge** | Poison | Spec | 65 → **75** | 100 | 20 | 4-hack consensus (CW2/RenPlat/Lumi/BB2R): 65 -> 75 BP |
| **Smart Strike** | Steel | Phys | 70 → **80** | 0 → **101** | 10 | Never-miss physical Steel STAB |
| **Smog** | Poison | Spec | 20 → **50** | 70 → **100** | 20 |  |
| **Snarl** | Dark | Spec | 55 → **65** | 95 → **100** | 15 |  |
| **Snipe Shot** | Water | Spec | 80 → **85** | 100 | 15 |  |
| **Snore** | Normal | Spec | 40 → **75** | 100 | 15 | 4-hack consensus (CW2/BB2R/XYL): 50 -> 75 BP |
| **Snowscape** | Ice | Status | 0 | 0 → **101** | 10 | Champions 2026 nerf (10->10 PP, matches Sun/Rain) |
| **Spark** | Electric | Phys | 65 → **75** | 100 | 20 | Crisp early-mid physical Electric STAB |
| **Sparkling Aria** | Water | Spec | 90 → **95** | 100 | 10 | Inclement / Photonic Sun: Primarina signature 90 -> 95 BP |
| **Spike Cannon** | Steel | Phys | 20 → **25** | 100 | 15 | 4-hack consensus (CW2/XYL/EL/CL): Steel-type Skill Link multi-hit |
| **Spiky Shield** | Grass | Status | 0 | 0 → **101** | 10 | Champions 2026 nerf (10->10 PP) |
| **Spin Out** | Steel | Phys | 100 | 100 | 5 → **10** | Champions 2026 buff: 5 -> 10 PP |
| **Spirit Shackle** | Ghost | Phys | 80 → **90** | 100 | 10 |  |
| **SpringtideStorm** | Fairy | Spec | 100 | 80 → **90** | 5 | Law 7a signature reliability floor (100 BP, 80% -> 90% acc) |
| **Steamroller** | Bug | Phys | 65 → **85** | 100 | 20 | 3-hack consensus (CW2/BB2R/XYL): 65 -> 85 BP |
| **Steel Beam** | Steel | Spec | 140 | 95 → **100** | 5 | Cascade W2 / RR consensus: 95% -> 100% |
| **Steel Wing** | Steel | Phys | 70 → **90** | 90 → **100** | 25 | 6-hack consensus: 70 -> 90 BP Steel wing strike |
| **Stone Edge** | Rock | Phys | 100 | 80 → **90** | 5 | Anti-RNG mastery (RR/VW+): 85% -> 90% accuracy |
| **Strength** | Rock | Phys | 80 → **85** | 100 | 15 | 100% accurate physical Rock HM |
| **Strength Sap** | Grass | Status | 0 | 100 | 10 | Champions 2026 nerf (10->10 PP, matches Recover/Roost) |
| **String Shot** | Bug | Status | 0 | 95 → **100** | 40 | Cascade W2 / VW+ consensus: 95% -> 100% |
| **Struggle Bug** | Bug | Spec | 30 → **65** | 100 | 20 | Tactical Sp.Atk drop pivot tool |
| **Stun Spore** | Grass | Status | 0 | 75 → **85** | 30 | Cascade W2 / VW+ consensus: 75% -> 85% |
| **Substitute** | Normal | Status | 0 | — | 10 | Tactical PP discipline (10->10 PP) |
| **Super Fang** | Normal | Phys | 1 | 90 → **95** | 10 | Cascade W2 / VW+ utility QoL: 90% -> 95% |
| **Swift** | Normal | Spec | 60 → **70** | — | 20 |  |
| **Syrup Bomb** | Grass | Spec | 60 → **65** | 85 → **95** | 10 | Reliable Grass Speed-drop signature (60/85% -> 65/95%) |
| **Tail Slap** | Normal | Phys | 25 | 85 → **100** | 10 | 3-hack consensus (CW2/RR/VW+): 95% -> 100% accuracy |
| **Take Down** | Normal | Phys | 90 | 85 → **100** | 20 | 85% -> 100% acc |
| **Thunder Fang** | Electric | Phys | 65 → **75** | 95 → **100** | 15 | Reliable Strong Jaw Electric fang |
| **ThunderPunch** | Electric | Phys | 75 → **85** | 100 | 15 |  |
| **ThunderShock** | Electric | Spec | 40 → **45** | 100 | 30 |  |
| **Toxic** | Poison | Status | 0 | 90 → **95** | 10 | Tactical PP discipline (10->10 PP, curbs stall loops) |
| **Trailblaze** | Grass | Phys | 50 → **60** | 100 | 20 |  |
| **Tri Attack** | Normal | Spec | 80 → **90** | 100 | 10 | Clean special Normal STAB |
| **Triple Axel** | Ice | Phys | 20 | 90 → **95** | 10 | Staple physical Ice STAB QoL: 90% -> 95% acc |
| **Triple Dive** | Water | Phys | 30 → **35** | 95 | 10 | Crisp multi-hit Water signature (30->35 BP x3 = 105 BP, 95% acc) |
| **Triple Kick** | Fighting | Phys | 10 → **20** | 90 → **95** | 10 | 6-hack consensus (CW2/IE/RR/XYL): 10/90% -> 20/95% |
| **Trop Kick** | Grass | Phys | 70 → **85** | 100 | 15 |  |
| **Twineedle** | Bug | Phys | 25 → **40** | 100 | 20 | 6-hack consensus (CW2/IE/BB2R/XYL): 25 -> 40 BP/hit |
| **Twister** | Dragon | Spec | 40 → **55** | 100 | 20 |  |
| **Venoshock** | Poison | Spec | 65 → **75** | 100 | 10 |  |
| **Vine Whip** | Grass | Phys | 35 → **50** | 100 | 15 → **25** |  |
| **Water Gun** | Water | Spec | 40 → **45** | 100 | 25 |  |
| **Water Pledge** | Water | Spec | 50 → **100** | 100 | 10 | 6-hack consensus: 90 -> 100 BP starter payoff |
| **Water Pulse** | Water | Spec | 60 → **70** | 100 | 20 |  |
| **Waterfall** | Water | Phys | 80 → **90** | 100 | 15 |  |
| **Whirlpool** | Water | Spec | 35 → **50** | 85 → **95** | 15 |  |
| **Wild Charge** | Electric | Phys | 90 → **100** | 100 | 15 | Physical Electric finally matches Volt Tackle/Flare Blitz tempo |
| **Will-O-Wisp** | Fire | Status | 0 | 75 → **90** | 15 |  |
| **Wish** | Normal | Status | 0 | — | 10 | Champions 2026 nerf (10->10 PP, matches 50% recovery) |
| **Wrap** | Normal | Phys | 15 → **35** | 90 → **100** | 20 | 4-hack consensus (BB2R/XYL/VW+): 15/90% -> 35/100% |
| **X-Scissor** | Bug | Phys | 80 → **90** | 100 | 15 | Physical Bug slashing STAB |
| **Zen Headbutt** | Psychic | Phys | 80 → **90** | 90 → **100** | 15 | Reliable physical Psychic STAB |

## 2. Champions 2026 Nerfs & Tactical PP Discipline (49)

| Move | Type | Cat | Power | Acc | PP | Notes |
|---|---|---|---:|---:|---:|---|
| **Air Slash** | Flying | Spec | 75 → **85** | 95 → **100** | 20 → **15** | Accuracy QoL on special Flying STAB |
| **Amnesia** | Psychic | Status | 0 | — | 20 → **15** | Tactical PP discipline (20->15 PP) |
| **Astral Barrage** | Ghost | Spec | 120 → **110** | 100 | 5 | Champions 2026 nerf (120->110 BP) |
| **Belly Drum** | Normal | Status | 0 | — | 10 → **5** | Tactical PP discipline (10->5 PP) |
| **Blizzard** | Ice | Spec | 120 → **110** | 70 → **80** | 5 | Modest base accuracy QoL outside Snow |
| **Blood Moon** | Normal | Spec | 140 → **130** | 100 | 5 | Champions 2026 nerf (140->130 BP) |
| **Bolt Beak** | Electric | Phys | 85 → **80** | 100 | 10 |  |
| **Bulk Up** | Fighting | Status | 0 | — | 20 → **15** | Tactical PP discipline (20->15 PP) |
| **Calm Mind** | Psychic | Status | 0 | — | 20 → **15** | Tactical PP discipline (20->15 PP) |
| **Coil** | Poison | Status | 0 | — | 20 → **15** | Tactical PP discipline (20->15 PP) |
| **Covet** | Normal | Phys | 60 | 100 | 40 → **25** | Restored intuitive Normal typing (was jarring retype) |
| **Cut** | Grass | Phys | 50 → **65** | 95 → **100** | 30 → **25** | Grass slashing HM (Sharpness-boosted) |
| **Draco Meteor** | Dragon | Spec | 140 → **130** | 90 → **100** | 5 | 3-hack consensus (CW2/RR/VW+): 90% -> 100% accuracy |
| **Dragon Dance** | Dragon | Status | 0 | — | 20 → **10** | Tactical PP discipline (20->10 PP) |
| **Fishious Rend** | Water | Phys | 85 → **80** | 100 | 10 → **5** |  |
| **Flip Turn** | Water | Phys | 60 | 100 | 20 → **10** | Tactical PP discipline (20->10 PP) |
| **Heat Wave** | Fire | Spec | 100 → **95** | 90 → **95** | 10 |  |
| **Hurricane** | Flying | Spec | 120 → **110** | 70 → **80** | 10 | Modest base accuracy QoL outside Rain |
| **Hydro Pump** | Water | Spec | 120 → **110** | 80 → **85** | 5 |  |
| **Iron Defense** | Steel | Status | 0 | — | 15 → **10** | Tactical PP discipline (15->10 PP) |
| **Last Respects** | Ghost | Phys | 50 → **35** | 100 | 10 → **5** | Anti-snowball trim (50->35 BP, 10->5 PP) |
| **Leaf Storm** | Grass | Spec | 140 → **130** | 90 → **100** | 5 | 3-hack consensus (CW2/RR/VW+): 90% -> 100% accuracy |
| **Magma Storm** | Fire | Spec | 120 → **100** | 75 → **85** | 5 |  |
| **Make It Rain** | Steel | Spec | 120 | 100 → **95** | 5 | Champions 2026 nerf (100->95% acc) |
| **Matcha Gotcha** | Grass | Spec | 80 | 90 → **95** | 15 → **10** | Reliable Grass drain STAB with tactical PP discipline (90%/15 PP -> 95%/10 PP) |
| **Nasty Plot** | Dark | Status | 0 | — | 20 → **10** | Tactical PP discipline (20->10 PP) |
| **Overheat** | Fire | Spec | 140 → **130** | 90 → **100** | 5 | 3-hack consensus (CW2/RR/VW+): 90% -> 100% accuracy |
| **Parabolic Charge** | Electric | Spec | 65 → **75** | 100 | 20 → **15** | Draining Electric STAB parity with Giga Drain / Drain Punch (75 BP, 15 PP) |
| **Poison Tail** | Poison | Phys | 50 → **85** | 100 | 25 → **20** | 8-hack consensus: 75 -> 85 BP high-crit Poison tail |
| **Purify** | Poison | Status | 0 | 0 → **101** | 20 → **5** | Champions 2026 tactical recovery PP trim: 20 -> 5 PP |
| **Quiver Dance** | Bug | Status | 0 | — | 20 → **5** | Tactical PP discipline (20->5 PP) |
| **Rage Fist** | Ghost | Phys | 50 → **40** | 100 | 10 → **5** | Anti-snowball trim (50->40 BP, 10->5 PP) |
| **Scald** | Water | Spec | 80 | 100 | 15 | Burn-spam trim (30%->20% burn chance) |
| **Shell Smash** | Normal | Status | 0 | — | 15 → **5** | Tactical PP discipline (15->5 PP) |
| **Shift Gear** | Steel | Status | 0 | — | 10 → **5** | Tactical PP discipline (10->5 PP) |
| **Sleep Powder** | Grass | Status | 0 | 75 | 15 → **10** | Tactical PP discipline (15->10 PP) |
| **Spikes** | Ground | Status | 0 | — | 20 → **15** | Tactical PP discipline (20->15 PP) |
| **Spore** | Grass | Status | 0 | 100 | 15 → **5** | Tactical PP discipline (15->5 PP, zero sleep-spam) |
| **Stealth Rock** | Rock | Status | 0 | — | 20 → **10** | Tactical PP discipline (20->10 PP) |
| **Sticky Web** | Bug | Status | 0 | 0 → **101** | 20 → **10** | Tactical PP discipline (20->10 PP) |
| **Submission** | Fighting | Phys | 80 → **95** | 80 → **100** | 25 → **20** | 80/80% -> 95/100% |
| **Swords Dance** | Normal | Status | 0 | — | 30 → **10** | Tactical PP discipline (20->10 PP) |
| **Tail Glow** | Bug | Status | 0 | — | 20 → **5** | Tactical PP discipline (20->5 PP) |
| **Thunder** | Electric | Spec | 120 → **110** | 70 → **80** | 10 | Modest base accuracy QoL outside Rain |
| **Thunder Wave** | Electric | Status | 0 | 100 → **95** | 20 |  |
| **Toxic Spikes** | Poison | Status | 0 | — | 20 → **15** | Tactical PP discipline (20->15 PP) |
| **U-turn** | Bug | Phys | 70 | 100 | 20 → **10** | Tactical PP discipline (20->10 PP) |
| **Victory Dance** | Fighting | Status | 0 | 0 → **101** | 10 → **5** | Tactical PP discipline (10->5 PP) |
| **Volt Switch** | Electric | Spec | 70 | 100 | 20 → **10** | Tactical PP discipline (20->10 PP) |

## 3. Custom Level-Up Learnset Additions (920 Pokémon/Forms)

| Pokémon | Added Level-Up Moves | Trimmed Filler (25-Move Cap) | Rationale |
|---|---|---|---|
| **Bulbasaur** | Lv 15 Leaf Tornado, Lv 36 Earth Power, Lv 40 Weather Ball, Lv 54 Leaf Storm | — |  |
| **Ivysaur** | Lv 15 Leaf Tornado, Lv 36 Earth Power, Lv 40 Weather Ball, Lv 54 Leaf Storm | — |  |
| **Venusaur** | Lv 19 Leaf Tornado, Lv 38 Sludge Bomb, Lv 40 Earth Power, Lv 44 Weather Ball, Lv 58 Leaf Storm | — |  |
| **Charmander** | Lv 34 Weather Ball, Lv 44 Scorching Sands, Lv 54 Overheat | — |  |
| **Charmeleon** | Lv 16 DragonBreath, Lv 24 Dragon Claw, Lv 32 Dragon Pulse, Lv 34 Weather Ball, Lv 40 Scale Shot, Lv 44 Scorching Sands, Lv 46 Draco Meteor, Lv 54 Overheat | — |  |
| **Charizard** | Lv 1 DragonBreath, Lv 28 Dragon Claw, Lv 36 Dragon Pulse, Lv 38 Weather Ball, Lv 44 Scale Shot, Lv 48 Scorching Sands, Lv 50 Draco Meteor, Lv 58 Overheat | Lv 1 Growl, Lv 5 False Swipe, Lv 17 Dragon Rage, Lv 21 Scary Face, Lv 51 Fire Spin |  |
| **Squirtle** | Lv 13 Brine, Lv 18 BubbleBeam, Lv 32 Aura Sphere, Lv 38 Dark Pulse, Lv 44 Dragon Pulse, Lv 48 Flip Turn, ~~Detect~~ *(removed)*, ~~Water Gun~~ *(removed)* | — |  |
| **Wartortle** | Lv 12 Mirror Shot, Lv 13 Brine, Lv 18 BubbleBeam, Lv 30 Flash Cannon, Lv 32 Aura Sphere, Lv 38 Dark Pulse, Lv 44 Dragon Pulse, Lv 48 Flip Turn, Lv 54 Steel Beam | Lv 1 Tail Whip, Lv 1 Withdraw, Lv 1 False Swipe, Lv 16 Bite, Lv 22 Take Down |  |
| **Blastoise** | Lv 13 Brine, Lv 16 Mirror Shot, Lv 22 BubbleBeam, Lv 36 Aura Sphere, Lv 36 Flash Cannon, Lv 42 Dark Pulse, Lv 48 Dragon Pulse, Lv 48 Shell Smash, Lv 52 Flip Turn, Lv 58 Steel Beam | Lv 1 Tail Whip, Lv 1 Withdraw, Lv 1 False Swipe |  |
| **Butterfree** | Lv 25 Signal Beam, Lv 39 Pollen Puff, Lv 46 Hurricane | Lv 25 Safeguard, Lv 37 Captivate |  |
| **Beedrill** | Lv 25 Skitter Smack, Lv 31 Drill Run, Lv 32 Swords Dance, Lv 34 Knock Off, Lv 34 Pin Missile, Lv 38 Barb Barrage, Lv 38 X-Scissor, Lv 44 Poison Jab, Lv 49 Needle Arm | Lv 0 Twineedle, Lv 1 Fury Attack, Lv 1 String Shot, Lv 1 Harden, Lv 13 Focus Energy, Lv 17 Double Hit |  |
| **Pidgey** | Lv 17 Uproar, Lv 38 Heat Wave, Lv 48 Focus Blast, Lv 54 Blizzard, Lv 54 Thunder | — |  |
| **Pidgeotto** | Lv 17 Uproar, Lv 38 Heat Wave, Lv 48 Focus Blast, Lv 54 Blizzard, Lv 54 Thunder | Lv 1 Sand-Attack, Lv 1 Growl, Lv 5 FeatherDance |  |
| **Pidgeot** | Lv 21 Uproar, Lv 30 Roost, Lv 34 Air Slash, Lv 42 Heat Wave, Lv 48 Hurricane, Lv 52 Focus Blast, Lv 58 Blizzard, Lv 58 Thunder | — |  |
| **Rattata** | Lv 50 Facade, Lv 54 Skull Bash | — |  |
| **Raticate** | Lv 54 Facade, Lv 58 Skull Bash | — |  |
| **Spearow** | Lv 13 Pursuit, Lv 16 Aerial Ace, Lv 22 Assurance, Lv 34 Sucker Punch, Lv 36 Knock Off, Lv 54 Sky Attack | — |  |
| **Fearow** | Lv 13 Pursuit, Lv 20 Aerial Ace, Lv 24 Assurance, Lv 38 Sucker Punch, Lv 40 Knock Off, Lv 58 Sky Attack, Lv 68 Brave Bird | — |  |
| **Ekans** | Lv 48 Dragon Rush, Lv 54 Outrage | Lv 25 Stockpile |  |
| **Arbok** | Lv 52 Dragon Rush, Lv 58 Outrage | — |  |
| **Pikachu** | Lv 28 Volt Switch, Lv 32 Nasty Plot, Lv 36 Surf, Lv 40 Grass Knot, Lv 46 Volt Tackle, Lv 48 Zippy Zap | Lv 1 Charm |  |
| **Pikachu (F3)** | Lv 16 Ice Shard, Lv 26 Icicle Crash | — |  |
| **Raichu** | Lv 1 Thunder Wave, Lv 14 Spark, Lv 28 Volt Switch, Lv 31 Discharge, Lv 32 Nasty Plot, Lv 34 Extreme Speed, Lv 36 Light Screen, Lv 36 Surf, Lv 37 Iron Tail, Lv 40 Grass Knot, Lv 44 Thunder, Lv 46 Focus Blast, Lv 46 Volt Tackle, Lv 48 Zippy Zap, ~~Thunderclap~~ *(removed)* | Lv 1 Tail Whip, Lv 1 Growl, Lv 1 Charm |  |
| **Sandshrew** | Lv 31 Rock Climb, Lv 52 Gunk Shot, Lv 54 Stone Edge | — |  |
| **Sandshrew (F1)** | Lv 12 Ice Shard, Lv 16 Metal Claw, Lv 20 Rapid Spin, Lv 22 Avalanche, Lv 24 Icicle Spear, Lv 28 Iron Head, Lv 32 Icicle Crash, Lv 36 Steel Roller, Lv 38 Swords Dance, Lv 44 Earthquake, Lv 50 Triple Axel | Lv 3 Mist, Lv 17 Swift, Lv 20 Fury Swipes |  |
| **Sandslash** | Lv 35 Rock Climb, Lv 56 Gunk Shot, Lv 58 Stone Edge | Lv 20 Fury Swipes |  |
| **Sandslash (F1)** | Lv 10 Ice Shard, Lv 14 Metal Claw, Lv 15 Rapid Spin, Lv 20 Avalanche, Lv 22 Icicle Spear, Lv 26 Iron Head, Lv 26 Slash, Lv 30 Icicle Crash, Lv 34 Steel Roller, Lv 36 Swords Dance, Lv 42 Earthquake, Lv 48 Triple Axel | — |  |
| **Nidoran-F** | Lv 44 Sludge Wave, Lv 48 Ice Beam, Lv 50 Skull Bash, Lv 58 Gunk Shot | — |  |
| **Nidoran⑮** | Lv 40 Barb Barrage | — |  |
| **Nidorina** | Lv 42 Barb Barrage, Lv 44 Sludge Wave, Lv 48 Ice Beam, Lv 54 Skull Bash, Lv 58 Gunk Shot | — |  |
| **Nidoqueen** | Lv 26 Sludge Bomb, Lv 31 Scorching Sands, Lv 40 Earth Power, Lv 42 Barb Barrage, Lv 44 Sludge Wave, Lv 48 Ice Beam, Lv 50 Skull Bash, Lv 58 Gunk Shot | Lv 1 Tail Whip, Lv 1 Growl, Lv 5 Flatter, Lv 20 Captivate |  |
| **Nidoran-M** | Lv 44 Sludge Wave, Lv 48 Ice Beam, Lv 50 Skull Bash, Lv 58 Gunk Shot | — |  |
| **Nidoran⑭** | Lv 40 Barb Barrage | — |  |
| **Nidorino** | Lv 42 Barb Barrage, Lv 44 Sludge Wave, Lv 48 Ice Beam, Lv 54 Skull Bash, Lv 58 Gunk Shot | — |  |
| **Nidoking** | Lv 26 Poison Jab, Lv 38 Earth Power, Lv 42 Barb Barrage, Lv 44 Sludge Wave, Lv 48 Ice Beam, Lv 50 Skull Bash, Lv 52 Earthquake, Lv 58 Gunk Shot | Lv 12 Flatter, Lv 29 Captivate |  |
| **Clefairy** | Lv 36 Moonlight | Lv 58 After You |  |
| **Clefable** | Lv 1 Encore, Lv 21 Magical Leaf, Lv 26 Moonlight, Lv 38 Body Slam, Lv 44 Moonblast, Lv 48 Meteor Mash | — |  |
| **Vulpix** | Lv 12 Disarming Voice, Lv 22 Draining Kiss, Lv 32 Dazzling Gleam, Lv 36 Shadow Ball | Lv 47 Captivate |  |
| **Vulpix (F1)** | Lv 12 Icy Wind, Lv 16 Dazzling Gleam, Lv 18 Draining Kiss, Lv 20 Aurora Beam, Lv 24 Encore, Lv 26 Freeze-Dry, Lv 30 Moonblast, Lv 34 Ice Beam, Lv 36 Aurora Veil, Lv 42 Blizzard, Lv 42 Nasty Plot | Lv 47 Captivate |  |
| **Ninetales** | Lv 12 Disarming Voice, Lv 22 Draining Kiss, Lv 28 Dazzling Gleam, Lv 29 Extrasensory, Lv 36 Shadow Ball, Lv 37 Mystical Fire, Lv 38 Moonblast, Lv 40 Fire Blast, Lv 42 Nasty Plot, Lv 50 Inferno, Lv 58 Heat Wave | Lv 1 Tail Whip, Lv 1 Grudge, Lv 1 Captivate |  |
| **Ninetales (F1)** | Lv 10 Icy Wind, Lv 14 Dazzling Gleam, Lv 16 Draining Kiss, Lv 18 Aurora Beam, Lv 22 Encore, Lv 24 Freeze-Dry, Lv 28 Moonblast, Lv 32 Ice Beam, Lv 34 Aurora Veil, Lv 40 Blizzard, Lv 40 Nasty Plot | — |  |
| **Jigglypuff** | Lv 25 Draining Kiss, Lv 58 Boomburst, Lv 58 Heat Wave, ~~Lovely Kiss~~ *(removed)* | Lv 13 Disable |  |
| **Wigglytuff** | Lv 25 Draining Kiss, Lv 58 Boomburst, Lv 58 Heat Wave, ~~Lovely Kiss~~ *(removed)* | — |  |
| **Zubat** | Lv 25 Crunch, Lv 36 U-turn, Lv 42 Gunk Shot, Lv 46 Nasty Plot | — |  |
| **Golbat** | Lv 29 Crunch, Lv 40 U-turn, Lv 46 Gunk Shot, Lv 50 Nasty Plot | — |  |
| **Oddish** | Lv 38 Sludge Bomb, Lv 47 Sludge Wave | — |  |
| **Gloom** | Lv 19 Venoshock, Lv 42 Sludge Bomb, Lv 51 Sludge Wave | — |  |
| **Vileplume** | Lv 13 Sleep Powder, Lv 19 Venoshock, Lv 27 Moonlight, Lv 42 Sludge Bomb, Lv 48 Apple Acid, Lv 48 Strength Sap, Lv 51 Sludge Wave, ~~Sludge~~ *(removed)* | — |  |
| **Paras** | Lv 13 Leech Life, Lv 13 Shadow Sneak, Lv 18 Skitter Smack, Lv 21 Slash, Lv 22 Shadow Claw, Lv 26 Seed Bomb, Lv 34 Knock Off, Lv 36 Poltergeist | — |  |
| **Parasect** | Lv 13 Shadow Sneak, Lv 17 Leech Life, Lv 22 Skitter Smack, Lv 24 Shadow Claw, Lv 25 Slash, Lv 30 Seed Bomb, Lv 34 Knock Off, Lv 34 Spore, Lv 40 Poltergeist, Lv 42 Horn Leech | Lv 1 PoisonPowder |  |
| **Venonat** | Lv 22 Sludge Bomb, Lv 31 Psychic Noise, Lv 50 Dream Eater | — |  |
| **Venomoth** | Lv 26 Sludge Bomb, Lv 35 Psychic Noise, Lv 54 Dream Eater | Lv 13 PoisonPowder |  |
| **Diglett** | Lv 22 Rock Slide, Lv 32 Iron Head, Lv 48 Head Smash, Lv 53 Superpower | — |  |
| **Dugtrio** | Lv 26 Rock Slide, Lv 36 Iron Head, Lv 52 Head Smash, Lv 57 Superpower | — |  |
| **Meowth** | Lv 13 Metal Claw, Lv 31 Hyper Voice, Lv 54 Double-Edge, Lv 54 Meteor Beam, Lv 56 Dark Pulse | — |  |
| **Persian** | Lv 17 Metal Claw, Lv 35 Hyper Voice, Lv 58 Double-Edge, Lv 58 Meteor Beam, Lv 60 Dark Pulse | Lv 17 Screech, Lv 56 Captivate |  |
| **Psyduck** | Lv 13 Chilling Water, Lv 29 Psyshock, Lv 34 Psychic, Lv 40 Nasty Plot | — |  |
| **Golduck** | Lv 13 Chilling Water, Lv 33 Psyshock, Lv 38 Psychic, Lv 44 Nasty Plot | — |  |
| **Mankey** | Lv 12 Mach Punch, Lv 16 Power-Up Punch, Lv 24 Drain Punch, ~~Rock Throw~~ *(removed)* | Lv 21 Screech |  |
| **Primeape** | Lv 12 Mach Punch, Lv 16 Power-Up Punch, Lv 24 Drain Punch | Lv 21 Screech |  |
| **Growlithe** | Lv 28 Head Smash, Lv 58 Double-Edge, Lv 58 Overheat | — |  |
| **Growlithe (F1)** | Lv 14 Flame Wheel, Lv 18 Rock Blast, Lv 20 Flame Charge, Lv 24 Fire Fang, Lv 28 Accelerock, Lv 30 Rock Slide, Lv 34 Wild Charge, Lv 36 Crunch, Lv 42 Flare Blitz, Lv 46 Extreme Speed, Lv 50 Head Smash | Lv 1 Leer, Lv 10 Odor Sleuth, Lv 52 Reversal |  |
| **Arcanine** | Lv 0 Flame Wheel, Lv 12 Helping Hand, Lv 21 Take Down, Lv 28 Head Smash, Lv 32 Flamethrower, Lv 34 Extreme Speed, Lv 38 Heat Crash, Lv 39 Heat Wave, Lv 43 Outrage, Lv 45 Flare Blitz, Lv 58 Double-Edge, Lv 58 Overheat | — |  |
| **Arcanine (F1)** | Lv 12 Flame Wheel, Lv 16 Rock Blast, Lv 18 Flame Charge, Lv 21 Fire Fang, Lv 26 Accelerock, Lv 28 Rock Slide, Lv 32 Wild Charge, Lv 34 Crunch, Lv 40 Flare Blitz, Lv 44 Extreme Speed, Lv 48 Head Smash | — |  |
| **Poliwag** | Lv 38 Ice Beam | — |  |
| **Poliwhirl** | Lv 42 Ice Beam | — |  |
| **Poliwrath** | Lv 15 DoubleSlap, Lv 18 Rain Dance, Lv 31 Focus Punch, Lv 42 Ice Beam, Lv 46 Hydro Pump, Lv 50 Close Combat, Lv 50 Surging Strikes, Lv 58 Wave Crash | — |  |
| **Kadabra** | Lv 38 Aura Sphere, Lv 38 Nasty Plot, Lv 41 Thunderbolt, Lv 42 Psyshock, Lv 44 Dazzling Gleam, Lv 58 Psystrike | Lv 18 Disable, Lv 41 Role Play |  |
| **Alakazam** | Lv 38 Aura Sphere, Lv 38 Nasty Plot, Lv 41 Thunderbolt, Lv 42 Psyshock, Lv 44 Dazzling Gleam, Lv 46 Focus Blast, Lv 58 Psystrike | Lv 18 Disable, Lv 22 Miracle Eye, Lv 43 Role Play |  |
| **Machop** | Lv 32 Bullet Punch, Lv 38 Drain Punch, Lv 42 Stone Edge, ~~Wake-Up Slap~~ *(removed)* | — |  |
| **Machoke** | Lv 36 Bullet Punch, Lv 42 Drain Punch, Lv 46 Stone Edge, ~~Wake-Up Slap~~ *(removed)* | — |  |
| **Machamp** | Lv 28 Mach Punch, Lv 36 Bullet Punch, Lv 42 Drain Punch, Lv 46 Stone Edge, ~~Wake-Up Slap~~ *(removed)* | — |  |
| **Bellsprout** | Lv 10 Acid Spray, Lv 36 Sucker Punch, Lv 38 Poison Jab, Lv 54 Gunk Shot | — |  |
| **Weepinbell** | Lv 14 Acid Spray, Lv 40 Sucker Punch, Lv 42 Poison Jab, Lv 58 Gunk Shot | — |  |
| **Victreebel** | Lv 14 Acid Spray, Lv 30 Poison Jab, Lv 38 Sucker Punch, Lv 41 Slam, Lv 58 Gunk Shot | Lv 1 Sweet Scent |  |
| **Tentacool** | Lv 14 Venoshock, Lv 16 Brine, ~~Acid Armor~~ *(removed)* | — |  |
| **Tentacruel** | Lv 18 Venoshock, Lv 20 Brine, ~~Acid Armor~~ *(removed)* | — |  |
| **Geodude** | Lv 12 Bulldoze, Lv 38 Drill Run, Lv 50 Skull Bash, Lv 54 Rock Wrecker | — |  |
| **Graveler** | Lv 42 Drill Run, Lv 54 Skull Bash, Lv 58 Rock Wrecker | — |  |
| **Golem** | Lv 42 Drill Run, Lv 54 Skull Bash, Lv 58 Rock Wrecker, Lv 72 Double-Edge, Lv 73 Head Smash, Lv 74 Explosion | — |  |
| **Ponyta** | Lv 18 Disarming Voice, Lv 25 Blaze Kick, Lv 38 Dazzling Gleam, Lv 38 Double-Edge, Lv 48 Play Rough, Lv 54 High Jump Kick | — | Special Fairy STAB alongside Play Rough & TML1 TM96 Misty Terrain |
| **Rapidash** | Lv 18 Disarming Voice, Lv 29 Blaze Kick, Lv 38 Dazzling Gleam, Lv 42 Double-Edge, Lv 50 Play Rough, Lv 58 High Jump Kick | Lv 1 Tail Whip, Lv 1 Growl, Lv 25 Fire Spin | Special Fairy STAB alongside Play Rough & TML1 TM96 Misty Terrain |
| **Slowpoke** | Lv 30 Scald, Lv 30 Surf, Lv 41 Psychic Noise, Lv 58 Future Sight, ~~Water Gun~~ *(removed)*, ~~Confusion~~ *(removed)* | — |  |
| **Slowbro** | Lv 30 Scald, Lv 30 Surf, Lv 41 Psychic Noise, Lv 58 Future Sight, ~~Water Gun~~ *(removed)* | Lv 62 Psych Up |  |
| **Slowbro (F1)** | Lv 44 Psyshock | — |  |
| **Magnemite** | Lv 18 Spark, Lv 50 Overheat, Lv 54 Steel Beam, Lv 54 Thunder | — |  |
| **Magneton** | Lv 18 Spark, Lv 54 Overheat, Lv 58 Steel Beam, Lv 58 Thunder | — |  |
| **Farfetch'd** | Lv 12 Quick Attack, Lv 20 Brutal Swing, Lv 24 Leaf Blade, Lv 30 Sacred Sword, Lv 32 Low Kick, Lv 36 Night Slash, Lv 40 Brave Bird, Lv 58 Wood Hammer | Lv 1 Sand-Attack |  |
| **Farfetch'd (F1)** | Lv 18 First Impression, Lv 26 Night Slash, Lv 34 Psycho Cut | — |  |
| **Doduo** | Lv 10 Mud-Slap, Lv 18 Bulldoze, Lv 19 Aerial Ace, Lv 27 Drill Run, Lv 34 High Horsepower, Lv 36 Double-Edge, Lv 40 Brave Bird, Lv 42 Earthquake, Lv 54 Head Smash, Lv 54 High Jump Kick | Lv 1 Growl |  |
| **Dodrio** | Lv 14 Mud-Slap, Lv 22 Bulldoze, Lv 23 Aerial Ace, Lv 31 Drill Run, Lv 32 Jump Kick, Lv 36 Drill Peck, Lv 38 High Horsepower, Lv 40 Double-Edge, Lv 44 Brave Bird, Lv 46 Earthquake, Lv 48 Swords Dance, Lv 52 Headlong Rush, Lv 58 Head Smash, Lv 58 High Jump Kick | Lv 1 Growl, Lv 12 Fury Attack, Lv 19 Double Hit |  |
| **Seel** | Lv 38 Freeze-Dry, Lv 40 Surf, Lv 54 Hydro Pump | — |  |
| **Dewgong** | Lv 38 Freeze-Dry, Lv 44 Surf, Lv 58 Blizzard, Lv 58 Hydro Pump | — |  |
| **Grimer** | Lv 14 Knock Off, Lv 27 Dive, Lv 30 Toxic, Lv 42 Drain Punch | — |  |
| **Muk** | Lv 18 Knock Off, Lv 31 Dive, Lv 34 Toxic, Lv 46 Drain Punch | — |  |
| **Shellder** | Lv 50 Snap Trap, Lv 58 Body Press | — |  |
| **Cloyster** | Lv 11 Icicle Spear, Lv 16 Protect, Lv 30 Razor Shell, Lv 50 Snap Trap, Lv 55 Shell Smash, Lv 58 Body Press | — |  |
| **Gastly** | Lv 34 Sludge Wave, Lv 36 Yawn, Lv 40 Nasty Plot, Lv 44 Focus Blast, Lv 54 Sludge Bomb | — |  |
| **Haunter** | Lv 36 Yawn, Lv 38 Sludge Wave, Lv 44 Nasty Plot, Lv 48 Focus Blast, Lv 58 Sludge Bomb | Lv 1 Spite, Lv 8 Mean Look, Lv 19 Confuse Ray |  |
| **Gengar** | Lv 36 Yawn, Lv 38 Sludge Wave, Lv 44 Nasty Plot, Lv 48 Focus Blast, Lv 58 Sludge Bomb | Lv 1 Spite, Lv 8 Mean Look, Lv 19 Confuse Ray |  |
| **Onix** | Lv 12 Bulldoze, Lv 50 Head Smash | — |  |
| **Drowzee** | Lv 10 Faint Attack, Lv 20 Night Shade, Lv 28 Nightmare, Lv 32 Dark Pulse, Lv 44 Focus Blast, Lv 44 Psychic Noise, Lv 54 Sludge Wave | — |  |
| **Hypno** | Lv 1 Hypnosis, Lv 14 Faint Attack, Lv 24 Night Shade, Lv 32 Nightmare, Lv 36 Dark Pulse, Lv 40 Nasty Plot, Lv 44 Psyshock, Lv 48 Focus Blast, Lv 48 Psychic Noise, Lv 58 Sludge Wave | Lv 1 Disable, Lv 33 Psych Up, Lv 45 Swagger |  |
| **Krabby** | Lv 12 Metal Claw, Lv 28 Iron Head, Lv 38 Rock Slide, Lv 42 Liquidation, Lv 42 Lunge, Lv 46 Swords Dance | — |  |
| **Kingler** | Lv 28 Iron Head, Lv 36 Bullet Punch, Lv 38 Rock Slide, Lv 39 Hammer Arm, Lv 42 Liquidation, Lv 42 Lunge, Lv 46 Swords Dance | Lv 1 Leer, Lv 1 Mud Sport, Lv 11 Harden, Lv 37 Guillotine |  |
| **Voltorb** | Lv 10 Mirror Shot, Lv 26 Flash Cannon, Lv 27 Signal Beam, Lv 44 Steel Beam, Lv 54 Zap Cannon | — |  |
| **Electrode** | Lv 14 Mirror Shot, Lv 30 Flash Cannon, Lv 31 Signal Beam, Lv 58 Zap Cannon, Lv 72 Steel Beam, Lv 73 Explosion | Lv 13 Screech |  |
| **Exeggcute** | Lv 12 Mega Drain, Lv 43 Psychic Noise, ~~Confusion~~ *(removed)* | — |  |
| **Exeggutor** | Lv 1 Psybeam, Lv 12 Mega Drain, Lv 41 SolarBeam, Lv 43 Psychic Noise | — |  |
| **Cubone** | Lv 50 Superpower, Lv 54 Head Smash, ~~StompingTantrum~~ *(removed)*, ~~Leer~~ *(removed)* | — |  |
| **Marowak** | Lv 1 Shadow Sneak, Lv 28 Shadow Bone, Lv 41 Shadow Punch, Lv 44 Poltergeist, Lv 54 Superpower, Lv 58 Head Smash, ~~StompingTantrum~~ *(removed)*, ~~Leer~~ *(removed)* | — |  |
| **Marowak (F1)** | ~~StompingTantrum~~ *(removed)*, ~~Leer~~ *(removed)* | — |  |
| **Hitmonlee** | Lv 15 Vital Throw, Lv 26 Low Sweep, Lv 32 Blaze Kick, Lv 42 Trop Kick, Lv 46 Close Combat, Lv 54 Superpower | — |  |
| **Hitmonchan** | Lv 15 Vital Throw, Lv 20 Mach Punch, Lv 24 Bullet Punch, Lv 30 Fire Punch, Lv 30 Ice Punch, Lv 30 ThunderPunch, Lv 36 Drain Punch, Lv 46 Close Combat, Lv 46 Hammer Arm, Lv 58 Superpower | — |  |
| **Lickitung** | Lv 12 Swift, Lv 32 Body Slam, Lv 36 Play Rough, Lv 37 Thrash, Lv 40 Moonblast, Lv 48 Slack Off, Lv 58 Double-Edge, Lv 58 Gunk Shot | — |  |
| **Koffing** | Lv 10 Incinerate, Lv 24 Flame Burst, Lv 24 Gunk Shot, Lv 28 Toxic, Lv 34 Flamethrower, Lv 38 Heat Wave, Lv 39 Lava Plume, Lv 42 Fire Blast | — |  |
| **Weezing** | Lv 14 Incinerate, Lv 26 Flame Burst, Lv 28 Gunk Shot, Lv 32 Toxic, Lv 35 Flamethrower, Lv 42 Heat Wave, Lv 43 Lava Plume, Lv 46 Fire Blast, Lv 72 Memento | Lv 1 SmokeScreen |  |
| **Rhyhorn** | Lv 12 Bulldoze, Lv 24 Rock Slide, Lv 49 Double-Edge, Lv 54 Outrage | — |  |
| **Rhydon** | Lv 28 Rock Slide, Lv 46 Earthquake, Lv 53 Double-Edge, Lv 58 Outrage | — |  |
| **Tangela** | Lv 49 SolarBeam | — |  |
| **Kangaskhan** | Lv 36 Drain Punch, Lv 37 Take Down, Lv 40 Sucker Punch, Lv 40 Thrash, Lv 44 Double-Edge, Lv 57 Crush Claw, ~~Tail Whip~~ *(removed)* | — |  |
| **Horsea** | Lv 24 Water Pulse, Lv 54 Wave Crash | — |  |
| **Seadra** | Lv 24 Water Pulse, Lv 58 Outrage, Lv 58 Wave Crash | — |  |
| **Goldeen** | Lv 14 Icy Wind, Lv 24 Icicle Spear, Lv 33 Aqua Tail, Lv 36 Ice Beam, Lv 43 Wave Crash, Lv 46 Icicle Crash, Lv 54 Gunk Shot | — |  |
| **Seaking** | Lv 14 Icy Wind, Lv 18 Spark, Lv 24 Icicle Spear, Lv 34 Wild Charge, Lv 36 Ice Beam, Lv 37 Aqua Tail, Lv 44 Icicle Crash, Lv 47 Wave Crash, Lv 48 Supercell Slam, Lv 58 Gunk Shot | Lv 1 Tail Whip, Lv 1 Supersonic |  |
| **Staryu** | Lv 34 Flip Turn, Lv 40 Ice Spinner, Lv 41 Liquidation, Lv 45 Psycho Cut, Lv 51 Bulk Up | Lv 1 Harden, Lv 6 Water Gun, Lv 25 Minimize, Lv 40 Confuse Ray |  |
| **Starmie** | Lv 17 Brine, Lv 34 Flip Turn, Lv 35 Power Gem, Lv 38 Liquidation, Lv 39 Psychic Noise, Lv 40 Ice Spinner, Lv 42 Psycho Cut, Lv 44 Psychic, Lv 48 Bulk Up, Lv 58 Psystrike | Lv 22 Confuse Ray |  |
| **Mr. Mime** | Lv 12 Disarming Voice, Lv 20 Icy Wind, Lv 46 Moonblast | Lv 29 Substitute, Lv 32 Recycle, Lv 50 Safeguard |  |
| **Mr. Mime (F1)** | Lv 32 Freeze-Dry, Lv 44 Psychic, Lv 46 Freezy Frost | Lv 1 Recycle | Delayed-evo reward: Galarian Mr. Mime learns Freeze-Dry (32 vs 35) & Psychic (44 vs 48) earlier than Mr. Rime |
| **Scyther** | Lv 12 Wing Attack, Lv 36 Dual Wingbeat, Lv 40 Knock Off, Lv 44 Close Combat, Lv 44 Swords Dance, Lv 45 Lunge | — |  |
| **Jynx** | Lv 18 Lovely Kiss, Lv 30 Extrasensory, Lv 36 Hyper Voice, Lv 40 Psyshock, Lv 44 Nasty Plot, Lv 48 Focus Blast, Lv 52 Psychic Noise | Lv 15 DoubleSlap, Lv 25 Mean Look, Lv 28 Fake Tears |  |
| **Electabuzz** | Lv 1 Spark, Lv 15 Mach Punch, Lv 27 Focus Punch, Lv 28 Brick Break, Lv 38 Drain Punch, Lv 40 Ice Punch, Lv 42 Close Combat, Lv 49 Wild Charge | — |  |
| **Magmar** | Lv 28 Dark Pulse, Lv 38 Aura Sphere, Lv 44 Dragon Pulse, Lv 44 Earth Power, Lv 48 Energy Ball, Lv 55 Searing Shot, Lv 58 Sludge Bomb | — |  |
| **Pinsir** | Lv 12 Bulldoze, Lv 14 Quick Attack, Lv 25 Skitter Smack, Lv 30 X-Scissor, Lv 32 Dig, Lv 34 High Horsepower, Lv 42 Earthquake, Lv 45 Drill Run, Lv 46 Close Combat, Lv 52 Megahorn | Lv 1 Focus Energy, Lv 11 Harden, Lv 18 Vital Throw, Lv 26 Submission, Lv 33 Storm Throw, Lv 47 Guillotine |  |
| **Tauros** | Lv 11 Assurance, Lv 31 Take Down, Lv 49 Megahorn, Lv 58 Skull Bash, Lv 60 Close Combat | — |  |
| **Gyarados** | Lv 36 Flip Turn, Lv 37 Waterfall, Lv 44 Power Whip, Lv 54 Outrage, Lv 58 Wave Crash | — |  |
| **Lapras** | Lv 12 DragonBreath, Lv 13 Chilling Water, Lv 34 Dragon Pulse, Lv 36 Hyper Voice, Lv 38 Freeze-Dry, Lv 42 Future Sight, Lv 42 Thunderbolt, Lv 46 Hydro Pump, Lv 50 Draco Meteor, Lv 54 Blizzard | Lv 1 Growl, Lv 1 Sing, Lv 4 Mist, Lv 7 Confuse Ray, Lv 43 Safeguard |  |
| **Eevee** | Lv 36 Hyper Voice, Lv 40 Calm Mind | — |  |
| **Vaporeon** | Lv 30 Scald, Lv 32 Flip Turn, Lv 36 Hyper Voice, Lv 40 Freeze-Dry, Lv 42 Bouncy Bubble, Lv 46 Calm Mind, Lv 58 Water Spout, ~~Water Gun~~ *(removed)* | — |  |
| **Jolteon** | Lv 32 Volt Switch, Lv 36 Hyper Voice, Lv 38 Calm Mind, Lv 38 Shadow Ball, Lv 46 Thunderbolt, Lv 50 Aura Sphere, Lv 53 Energy Ball, Lv 58 Zap Cannon | Lv 0 Flash, Lv 1 Tail Whip, Lv 1 Pin Missile, Lv 5 Sand-Attack |  |
| **Flareon** | Lv 14 Flame Wheel, Lv 24 Flame Charge, Lv 36 Flare Blitz, Lv 36 Hyper Voice, Lv 40 Calm Mind, Lv 44 Superpower, Lv 46 Fire Lash, Lv 50 Sacred Fire | — |  |
| **Porygon** | Lv 12 Shock Wave, Lv 24 Discharge, Lv 36 Thunderbolt, Lv 44 Volt Switch | — |  |
| **Omanyte** | Lv 12 AncientPower, Lv 23 Power Gem, Lv 36 Muddy Water, ~~Detect~~ *(removed)* | — |  |
| **Omastar** | Lv 27 Power Gem, Lv 40 Muddy Water, ~~Detect~~ *(removed)*, ~~Water Gun~~ *(removed)* | — |  |
| **Kabuto** | Lv 10 Fury Cutter, Lv 12 Rock Throw, Lv 22 Razor Shell, Lv 32 Aqua Cutter, Lv 50 Liquidation, Lv 54 Rock Wrecker, Lv 54 Wave Crash | — |  |
| **Kabutops** | Lv 12 Rock Throw, Lv 14 Fury Cutter, Lv 54 Liquidation, Lv 58 Rock Wrecker, Lv 58 Wave Crash | Lv 1 Harden, Lv 45 Metal Sound |  |
| **Aerodactyl** | Lv 12 Rock Throw, Lv 12 Wing Attack, Lv 30 Aerial Ace, Lv 36 Accelerock, Lv 38 Dual Wingbeat, Lv 44 Stone Edge, Lv 48 Head Smash, Lv 52 Dragon Dance | Lv 1 Supersonic |  |
| **Snorlax** | Lv 36 Drain Punch, Lv 42 Earthquake, Lv 48 Slack Off, Lv 58 Double-Edge, Lv 58 Hammer Arm, Lv 58 Superpower | Lv 33 Sleep Talk, Lv 41 Block |  |
| **Articuno** | Lv 40 Freeze-Dry, Lv 44 Air Slash, Lv 46 Ice Beam, Lv 52 Roost | — |  |
| **Zapdos** | Lv 44 Air Slash | — |  |
| **Zapdos (F1)** | Lv 82 Dual Wingbeat, Lv 84 U-turn, Lv 86 Blaze Kick, Lv 87 Stone Edge | — |  |
| **Moltres (F1)** | Lv 82 Heat Wave, Lv 84 Snarl, Lv 86 Foul Play, Lv 87 Shadow Ball | — |  |
| **Dratini** | Lv 40 Ice Spinner, Lv 44 Scale Shot | — |  |
| **Dragonair** | Lv 40 Ice Spinner, Lv 44 Scale Shot | — |  |
| **Dragonite** | Lv 44 Dual Wingbeat, Lv 44 Ice Spinner, Lv 48 Scale Shot, Lv 50 Extreme Speed, Lv 54 Roost | — |  |
| **Mewtwo** | Lv 15 Future Sight, Lv 29 Extrasensory, Lv 65 Soul Robbery | — |  |
| **Mew** | Lv 12 Heart Stamp | — |  |
| **Chikorita** | Lv 18 Magical Leaf, Lv 20 Giga Drain, Lv 30 Weather Ball, Lv 34 Earth Power | — |  |
| **Bayleef** | Lv 12 Disarming Voice, Lv 20 Giga Drain, Lv 24 Draining Kiss, Lv 30 Dazzling Gleam, Lv 30 Weather Ball, Lv 34 Earth Power, Lv 36 Moonblast | — |  |
| **Meganium** | Lv 16 Disarming Voice, Lv 24 Giga Drain, Lv 28 Draining Kiss, Lv 34 Dazzling Gleam, Lv 34 Weather Ball, Lv 38 Earth Power, Lv 40 Moonblast, Lv 46 Synthesis | Lv 54 Safeguard |  |
| **Cyndaquil** | Lv 44 SolarBeam, Lv 49 Shadow Ball, Lv 50 Magma Storm | — |  |
| **Quilava** | Lv 36 Earth Power, Lv 48 SolarBeam, Lv 53 Shadow Ball, Lv 54 Magma Storm | — |  |
| **Typhlosion** | Lv 36 Earth Power, Lv 42 Scorching Sands, Lv 48 SolarBeam, Lv 50 Eruption, Lv 53 Shadow Ball, Lv 58 Magma Storm | Lv 1 SmokeScreen |  |
| **Typhlosion (F1)** | Lv 10 Flame Wheel, Lv 32 Mystical Fire, Lv 34 Earth Power, Lv 40 Lava Plume, Lv 44 Flamethrower, Lv 51 Inferno, Lv 54 Magma Storm, Lv 66 Eruption | — | Packed-form evolution inheritance |
| **Totodile** | Lv 30 Body Slam, Lv 34 Liquidation, Lv 36 Psychic Fangs, Lv 40 Jaw Lock, Lv 50 Wave Crash, Lv 54 Head Smash | Lv 1 Leer, Lv 15 Scary Face, Lv 32 Screech |  |
| **Croconaw** | Lv 20 Liquidation, Lv 33 Body Slam, Lv 36 Psychic Fangs, Lv 40 Jaw Lock, Lv 54 Head Smash, Lv 54 Wave Crash | Lv 1 Leer, Lv 15 Scary Face, Lv 33 Slash, Lv 37 Screech |  |
| **Feraligatr** | Lv 24 Liquidation, Lv 28 Aqua Jet, Lv 30 Crunch, Lv 36 Body Slam, Lv 36 Ice Fang, Lv 40 Psychic Fangs, Lv 44 Jaw Lock, Lv 46 Dragon Dance, Lv 58 Head Smash, Lv 58 Wave Crash | Lv 1 Leer, Lv 15 Scary Face, Lv 38 Screech, Lv 48 Superpower |  |
| **Sentret** | Lv 23 Take Down, Lv 33 Play Rough, Lv 40 Tidy Up, Lv 48 Last Resort | — |  |
| **Furret** | Lv 27 Take Down, Lv 37 Play Rough, Lv 40 Tidy Up, Lv 52 Last Resort | — |  |
| **Hoothoot** | Lv 20 Psybeam, Lv 28 Psyshock, Lv 34 Psychic, Lv 54 Hurricane | — |  |
| **Noctowl** | Lv 24 Psybeam, Lv 30 Roost, Lv 32 Psyshock, Lv 38 Psychic, Lv 44 Moonblast, Lv 58 Hurricane | Lv 1 Growl, Lv 1 Foresight |  |
| **Ledyba** | Lv 12 Struggle Bug, Lv 42 Swords Dance, Lv 58 Superpower | — |  |
| **Ledian** | Lv 12 Struggle Bug, Lv 22 Mach Punch, Lv 24 Sky Uppercut, Lv 28 Drain Punch, Lv 34 Ice Punch, Lv 38 ThunderPunch, Lv 42 Swords Dance, Lv 48 Hammer Arm, Lv 58 Superpower | Lv 1 Comet Punch, Lv 1 Supersonic, Lv 12 Safeguard |  |
| **Spinarak** | Lv 1 Psychic Fangs, Lv 12 Poison Fang, Lv 14 Bite, Lv 16 Leech Life, Lv 19 Skitter Smack, Lv 24 Night Slash, Lv 30 Sucker Punch, Lv 36 Silk Trap | Lv 1 Constrict, Lv 5 Scary Face, Lv 22 Fury Swipes |  |
| **Ariados** | Lv 1 Psychic Fangs, Lv 14 Bite, Lv 20 Leech Life, Lv 23 Skitter Smack, Lv 24 Night Slash, Lv 30 Toxic Spikes, Lv 36 Cross Poison, Lv 36 Silk Trap, Lv 42 Sucker Punch, ~~Absorb~~ *(removed)* | Lv 1 Constrict, Lv 12 Scary Face, Lv 30 Spider Web |  |
| **Crobat** | Lv 29 Crunch, Lv 34 Dual Wingbeat, Lv 40 U-turn, Lv 46 Gunk Shot, Lv 50 Nasty Plot | — |  |
| **Chinchou** | Lv 32 Volt Switch, Lv 45 Thunder, Lv 48 Electro Shot | — |  |
| **Lanturn** | Lv 36 Volt Switch, Lv 48 Electro Shot, Lv 49 Thunder | — |  |
| **Pichu** | Lv 28 Volt Switch, Lv 36 Surf, Lv 40 Grass Knot | — |  |
| **Cleffa** | Lv 36 Moonlight | — |  |
| **Igglybuff** | Lv 58 Boomburst, Lv 58 Heat Wave, ~~Lovely Kiss~~ *(removed)* | — |  |
| **Togepi** | Lv 56 Moonblast | — | Pre-E4 Fairy STAB alignment with Togetic/Togekiss |
| **Togetic** | Lv 18 Air Cutter, Lv 44 Roost, Lv 56 Moonblast, Lv 58 Hurricane | — |  |
| **Natu** | Lv 50 Psystrike, Lv 54 Hurricane | — |  |
| **Xatu** | Lv 54 Psystrike, Lv 58 Hurricane | — |  |
| **Mareep** | Lv 32 Volt Switch, Lv 33 Dazzling Gleam, Lv 40 Focus Blast, Lv 40 Parabolic Charge | — |  |
| **Flaaffy** | Lv 32 Volt Switch, Lv 33 Dazzling Gleam, Lv 40 Focus Blast, Lv 40 Parabolic Charge | — |  |
| **Ampharos** | Lv 30 Dragon Pulse, Lv 36 Volt Switch, Lv 37 Dazzling Gleam, Lv 38 Power Gem, Lv 44 Focus Blast, Lv 44 Parabolic Charge, Lv 50 Tail Glow, Lv 58 Draco Meteor | Lv 11 Cotton Spore, Lv 29 Confuse Ray |  |
| **Bellossom** | Lv 20 DisarmingVoice, Lv 26 Energy Ball, Lv 28 Draining Kiss, Lv 32 Moonblast, Lv 36 Dazzling Gleam, Lv 40 Quiver Dance, Lv 44 Petal Dance, Lv 60 Strength Sap, ~~PoisonPowder~~ *(removed)* | — |  |
| **Marill** | Lv 25 BubbleBeam, Lv 44 Moonblast, Lv 50 Dive | Lv 2 Tail Whip |  |
| **Azumarill** | Lv 29 BubbleBeam, Lv 48 Moonblast, Lv 54 Dive | — |  |
| **Sudowoodo** | Lv 18 Bullet Seed, Lv 24 Trailblaze, Lv 30 Seed Bomb, Lv 40 Rock Climb, Lv 58 Rock Wrecker, Lv 72 Head Smash | — |  |
| **Politoed** | Lv 16 Rain Dance, Lv 27 BubbleBeam, Lv 34 Weather Ball, Lv 38 Earth Power, Lv 40 Muddy Water, Lv 42 Ice Beam, Lv 54 Boomburst | — |  |
| **Hoppip** | Lv 12 Gust, Lv 27 Seed Bomb, Lv 40 Air Slash, Lv 45 Needle Arm | — |  |
| **Skiploom** | Lv 12 Gust, Lv 27 Seed Bomb, Lv 40 Air Slash, Lv 45 Needle Arm | — |  |
| **Jumpluff** | Lv 12 Gust, Lv 31 Seed Bomb, Lv 44 Air Slash, Lv 49 Needle Arm | — |  |
| **Aipom** | Lv 31 Crush Claw | — |  |
| **Sunkern** | Lv 8 Mega Drain, Lv 10 Ember, Lv 20 Flame Burst, Lv 34 Flamethrower, Lv 39 Scald, Lv 40 Weather Ball, Lv 46 Earth Power, Lv 50 Inferno, Lv 58 Overheat, ~~GrassWhistle~~ *(removed)* | Lv 31 Natural Gift |  |
| **Sunflora** | Lv 8 Mega Drain, Lv 10 Ember, Lv 26 Flame Burst, Lv 29 Seed Bomb, Lv 34 Flamethrower, Lv 39 Scald, Lv 40 Weather Ball, Lv 46 Earth Power, Lv 50 Inferno, Lv 58 Overheat | Lv 1 Flower Guard, Lv 16 Razor Leaf, Lv 19 Worry Seed, Lv 25 Bullet Seed, Lv 31 Natural Gift, Lv 37 Double-Edge |  |
| **Yanma** | Lv 12 Struggle Bug, Lv 25 Signal Beam, Lv 58 Boomburst | — |  |
| **Wooper** | Lv 18 Mud Bomb, Lv 29 Waterfall, Lv 45 Dive | — |  |
| **Quagsire** | Lv 18 Mud Bomb, Lv 30 Ice Punch, Lv 33 Waterfall, Lv 49 Dive | — |  |
| **Espeon** | Lv 30 Psychic Noise, Lv 36 Hyper Voice, Lv 38 Power Gem, Lv 40 Calm Mind, Lv 40 Psyshock, Lv 46 Aura Sphere | — |  |
| **Umbreon** | Lv 14 Snarl, Lv 15 Clear Smog, Lv 25 Venoshock, Lv 32 Foul Play, Lv 36 Hyper Voice, Lv 36 Sludge Bomb, Lv 38 Toxic, Lv 40 Calm Mind, Lv 46 Dark Pulse, Lv 46 Slack Off, Lv 58 Night Daze | Lv 17 Confuse Ray, Lv 29 Screech, Lv 37 Mean Look, Lv 45 Guard Swap |  |
| **Murkrow** | Lv 34 Drill Peck, Lv 40 Sucker Punch, Lv 58 Brave Bird | — |  |
| **Slowking** | Lv 9 Water Pulse, Lv 12 Psybeam, Lv 30 Scald, Lv 30 Surf, Lv 41 Psychic Noise, Lv 58 Future Sight, ~~Water Gun~~ *(removed)*, ~~Confusion~~ *(removed)* | Lv 54 Psych Up |  |
| **Misdreavus** | Lv 14 Disarming Voice, Lv 20 Confuse Ray, Lv 26 Dazzling Gleam, Lv 28 Draining Kiss, Lv 36 Nasty Plot, Lv 38 Moonblast, Lv 44 Mystical Fire, Lv 46 Energy Ball, Lv 58 Alluring Voice | Lv 19 Mean Look |  |
| **Wobbuffet** | Lv 24 Night Shade, Lv 30 Psyshock, Lv 36 Taunt, Lv 40 Magic Coat, Lv 44 Shadow Ball, Lv 48 Aura Sphere, Lv 52 Psychic Noise | — |  |
| **Girafarig** | Lv 42 Nasty Plot, Lv 45 Psychic | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Pineco** | Lv 46 Steamroller, ~~Detect~~ *(removed)* | — |  |
| **Forretress** | Lv 44 Iron Head, Lv 50 Steamroller | — |  |
| **Dunsparce** | Lv 12 Quick Attack, Lv 17 Uproar, Lv 38 Earthquake, Lv 40 Moonblast | Lv 6 Spite, Lv 11 Screech, Lv 13 Dual Wingbeat, Lv 30 Ice Spinner |  |
| **Gligar** | Lv 12 Bulldoze, Lv 21 Bone Club, Lv 30 Aerial Ace | — |  |
| **Steelix** | Lv 10 Bulldoze, Lv 10 Rock Tomb, Lv 44 Earthquake, Lv 50 Head Smash | Lv 1 Bind, Lv 1 Harden, Lv 31 Screech |  |
| **Snubbull** | Lv 10 Low Sweep, Lv 11 Rock Smash, Lv 12 Disarming Voice, Lv 24 Brick Break, Lv 32 Close Combat, Lv 49 Skull Bash, Lv 54 Spirit Break | — |  |
| **Granbull** | Lv 10 Low Sweep, Lv 12 Disarming Voice, Lv 15 Rock Smash, Lv 28 Brick Break, Lv 36 Close Combat, Lv 40 Play Rough, Lv 44 Ice Fang, Lv 53 Skull Bash, Lv 58 Spirit Break | Lv 1 Tail Whip, Lv 1 Growl, Lv 1 Scary Face |  |
| **Qwilfish** | Lv 8 Poison Jab, Lv 15 Flip Turn, Lv 32 Toxic, Lv 33 Throat Chop, Lv 44 Gunk Shot | Lv 9 Harden, Lv 25 Stockpile |  |
| **Qwilfish (F1)** | Lv 30 Throat Chop, Lv 54 Gunk Shot | — | Delayed-evo reward: Hisuian Qwilfish learns Throat Chop (30 vs 33) & Gunk Shot (54 vs 60) earlier than Overqwil |
| **Scizor** | Lv 12 Wing Attack, Lv 36 Dual Wingbeat, Lv 40 Knock Off, Lv 44 Close Combat, Lv 44 Swords Dance, Lv 45 Lunge | Lv 1 Leer, Lv 5 Focus Energy |  |
| **Heracross** | Lv 1 Bug Bite, Lv 12 Mach Punch, Lv 26 Skitter Smack, Lv 32 First Impression, Lv 38 Lunge, Lv 44 Scale Shot, Lv 48 Swords Dance | Lv 1 Leer, Lv 1 Arm Thrust, Lv 7 Fury Attack, Lv 31 Pin Missile |  |
| **Sneasel** | Lv 40 Knock Off, Lv 44 Icicle Crash, Lv 46 Triple Axel, Lv 50 Swords Dance | — |  |
| **Sneasel (F1)** | ~~Cross Poison~~ *(removed)* | — |  |
| **Teddiursa** | Lv 11 Bulldoze, Lv 22 Dig, Lv 26 High Horsepower, Lv 40 Earthquake | — |  |
| **Ursaring** | Lv 15 Bulldoze, Lv 26 Dig, Lv 30 High Horsepower, Lv 44 Earthquake | — |  |
| **Slugma** | Lv 47 Heat Wave, Lv 54 Magma Storm, Lv 54 Overheat | — |  |
| **Magcargo** | Lv 51 Heat Wave, Lv 58 Magma Storm, Lv 58 Overheat | — |  |
| **Swinub** | Lv 38 High Horsepower, Lv 42 Knock Off, Lv 54 Double-Edge | — |  |
| **Piloswine** | Lv 42 High Horsepower, Lv 46 Knock Off, Lv 58 Double-Edge | — |  |
| **Corsola (F1)** | Lv 34 Shadow Ball | — |  |
| **Remoraid** | Lv 28 Scald, Lv 36 Dark Pulse, Lv 44 Dragon Pulse, Lv 54 Zap Cannon | — |  |
| **Octillery** | Lv 8 Water Pulse, Lv 25 Flame Burst, Lv 32 Scald, Lv 34 Flamethrower, Lv 36 Dark Pulse, Lv 44 Dragon Pulse, Lv 48 Fire Blast, Lv 58 Zap Cannon, ~~Constrict~~ *(removed)*, ~~Wring Out~~ *(removed)* | — |  |
| **Delibird** | Lv 18 Fake Out, Lv 22 Rapid Spin, Lv 26 Ice Shard, Lv 26 Quick Attack, Lv 30 Spikes, Lv 32 Freeze-Dry, Lv 34 Extreme Speed, Lv 40 Brave Bird | — |  |
| **Mantine** | Lv 14 Brine, Lv 38 Surf, Lv 48 Electro Shot, Lv 58 Hurricane | — |  |
| **Skarmory** | Lv 21 Aerial Ace, Lv 28 Spikes, Lv 34 Roost, Lv 38 Body Press, Lv 38 Stealth Rock, Lv 42 Iron Defense, Lv 44 Iron Head, Lv 46 Drill Run, Lv 50 Brave Bird | Lv 1 Leer, Lv 6 Sand-Attack, Lv 17 Fury Attack |  |
| **Houndour** | Lv 54 Fire Blast, Lv 54 Overheat | Lv 20 Odor Sleuth |  |
| **Houndoom** | Lv 58 Fire Blast, Lv 58 Overheat | — |  |
| **Kingdra** | Lv 1 Leer, Lv 24 Water Pulse, Lv 58 Outrage, Lv 58 Wave Crash | — |  |
| **Phanpy** | Lv 38 High Horsepower, Lv 43 Play Rough, ~~Bonemerang~~ *(removed)* | — |  |
| **Donphan** | Lv 12 Take Down, Lv 42 High Horsepower, Lv 47 Play Rough, ~~Bonemerang~~ *(removed)* | — |  |
| **Porygon2** | Lv 12 Shock Wave, Lv 24 Discharge, Lv 36 Thunderbolt, Lv 44 Volt Switch | — |  |
| **Stantler** |  | — |  |
| **Tyrogue** | Lv 15 Vital Throw, Lv 36 Close Combat | — |  |
| **Hitmontop** | Lv 15 Vital Throw, Lv 16 Bullet Punch, Lv 32 Triple Axel, Lv 46 Close Combat, Lv 58 Superpower | Lv 6 Focus Energy |  |
| **Smoochum** | Lv 14 Lovely Kiss, Lv 26 Extrasensory, Lv 32 Hyper Voice, Lv 36 Psyshock, Lv 40 Nasty Plot, Lv 44 Focus Blast, Lv 48 Psychic Noise, ~~Sing~~ *(removed)* | — |  |
| **Elekid** | Lv 1 Spark, Lv 11 Mach Punch, Lv 23 Focus Punch, Lv 24 Brick Break, Lv 34 Drain Punch, Lv 36 Ice Punch, Lv 38 Close Combat, Lv 45 Wild Charge | — |  |
| **Magby** | Lv 26 Dark Pulse, Lv 34 Aura Sphere, Lv 40 Dragon Pulse, Lv 40 Earth Power, Lv 44 Energy Ball, Lv 51 Searing Shot, Lv 54 Sludge Bomb | — |  |
| **Miltank** | Lv 14 Headbutt, Lv 45 High Horsepower, Lv 48 Play Rough, ~~Mega Punch~~ *(removed)* | — |  |
| **Larvitar** | Lv 12 Bulldoze, Lv 12 Rock Throw, Lv 21 Rock Tomb, Lv 33 Drill Run, Lv 34 Rock Blast, Lv 54 Superpower | — |  |
| **Pupitar** | Lv 12 Bulldoze, Lv 12 Rock Throw, Lv 21 Rock Tomb, Lv 33 Drill Run, Lv 34 Rock Blast, Lv 54 Superpower | — |  |
| **Tyranitar** | Lv 12 Rock Throw, Lv 25 Rock Tomb, Lv 37 Drill Run, Lv 38 Rock Blast, Lv 42 Knock Off, Lv 46 Dragon Dance, Lv 58 Superpower | Lv 1 Leer, Lv 1 Screech, Lv 23 Scary Face |  |
| **Lugia** | Lv 12 Heart Stamp, Lv 38 Hyper Voice, Lv 44 Acrobatics, Lv 44 Zen Headbutt, Lv 50 Silver Wind, Lv 58 Future Sight, ~~Natural Gift~~ *(removed)*, ~~Punishment~~ *(removed)* | — |  |
| **Ho-Oh** | Lv 12 Wing Attack, Lv 24 Flame Charge, Lv 44 Acrobatics | — |  |
| **Celebi** | Lv 12 Razor Leaf, Lv 44 Seed Bomb, Lv 55 Psychic | — |  |
| **Treecko** | Lv 12 Fury Cutter, Lv 24 Leaf Blade, Lv 34 Aura Sphere, Lv 40 Earth Power, Lv 43 Air Slash | — |  |
| **Grovyle** | Lv 32 Dragon Pulse, Lv 34 Aura Sphere, Lv 40 Earth Power, Lv 43 Air Slash, Lv 44 Draco Meteor | Lv 1 Leer, Lv 23 Screech |  |
| **Sceptile** | Lv 36 Dragon Pulse, Lv 38 Aura Sphere, Lv 44 Earth Power, Lv 47 Air Slash, Lv 48 Draco Meteor, Lv 48 Leaf Blade | Lv 1 Leer, Lv 23 Screech |  |
| **Torchic** | Lv 14 Flame Charge, Lv 18 Take Down, Lv 27 Bounce, Lv 34 Knock Off, Lv 38 U-turn | — |  |
| **Combusken** | Lv 13 Flame Burst, Lv 18 Take Down, Lv 27 Bounce, Lv 34 Close Combat, Lv 34 Knock Off, Lv 38 U-turn | Lv 21 Sand-Attack, Lv 38 FeatherDance |  |
| **Blaziken** | Lv 13 Flame Burst, Lv 22 Take Down, Lv 31 Bounce, Lv 38 Close Combat, Lv 38 Knock Off, Lv 42 U-turn, Lv 46 Flare Blitz | Lv 1 Growl, Lv 20 Flame Charge, Lv 25 ThunderPunch, Lv 41 FeatherDance |  |
| **Mudkip** | Lv 38 Bulk Up, Lv 40 Aqua Tail, Lv 40 Wave Crash, Lv 53 Liquidation | — |  |
| **Marshtomp** | Lv 1 High Horsepower, Lv 38 Bulk Up, Lv 40 Aqua Tail, Lv 40 Wave Crash, Lv 53 Liquidation | Lv 1 Growl, Lv 1 Foresight, Lv 26 Mud Sport |  |
| **Swampert** | Lv 1 High Horsepower, Lv 36 Flip Turn, Lv 42 Bulk Up, Lv 44 Aqua Tail, Lv 44 Wave Crash, Lv 50 Headlong Rush, Lv 57 Liquidation | Lv 1 Growl, Lv 1 Foresight |  |
| **Poochyena** | Lv 14 Thrash | — |  |
| **Mightyena** | Lv 18 Bulldoze, Lv 18 Thrash, Lv 28 Stomping Tantrum, Lv 38 High Horsepower, Lv 44 Jaw Lock, Lv 48 Headlong Rush | Lv 28 Scary Face |  |
| **Zigzagoon** | Lv 37 Crush Claw | — |  |
| **Linoone** | Lv 41 Crush Claw | — |  |
| **Beautifly** | Lv 18 Air Cutter, Lv 24 Silver Wind, Lv 38 Pollen Puff | — |  |
| **Dustox** | Lv 38 Pollen Puff, Lv 42 Psychic, Lv 58 Hurricane, ~~Detect~~ *(removed)* | — |  |
| **Lotad** | Lv 16 Water Pulse, Lv 35 Muddy Water | — |  |
| **Lombre** | Lv 20 Water Pulse, Lv 39 Muddy Water | — |  |
| **Ludicolo** | Lv 20 Water Pulse, Lv 21 Giga Drain, Lv 25 Uproar, Lv 39 Muddy Water, Lv 42 Hydro Pump | — |  |
| **Seedot** | Lv 12 Nature Power | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Nuzleaf** | Lv 38 Dark Pulse | — |  |
| **Shiftry** | Lv 0 Fake Out, Lv 0 Razor Leaf, Lv 13 Nature Power, Lv 16 Sucker Punch, Lv 20 Razor Wind, Lv 21 Synthesis, Lv 25 Leaf Blade, Lv 38 Dark Pulse, Lv 46 Solar Blade | — |  |
| **Taillow** | Lv 10 Hyper Voice, Lv 18 Chip Away, Lv 40 Boomburst, Lv 42 Heat Wave, Lv 54 Drill Peck | — |  |
| **Swellow** | Lv 14 Hyper Voice, Lv 18 Quick Attack, Lv 22 Chip Away, Lv 30 Facade, Lv 40 Brave Bird, Lv 44 Boomburst, Lv 46 Heat Wave, Lv 58 Drill Peck | — |  |
| **Wingull** | Lv 11 Chilling Water, Lv 28 Weather Ball, Lv 36 U-turn, Lv 37 Scald | — |  |
| **Pelipper** | Lv 11 Chilling Water, Lv 32 Weather Ball, Lv 36 Hurricane, Lv 40 U-turn, Lv 41 Scald, Lv 44 Roost | Lv 33 Stockpile |  |
| **Ralts** | Lv 1 Alluring Voice, Lv 30 Calm Mind, Lv 40 Hyper Voice, Lv 46 Moonblast | — |  |
| **Kirlia** | Lv 1 Alluring Voice, Lv 32 Calm Mind, Lv 43 Hyper Voice, Lv 49 Moonblast | — |  |
| **Gardevoir** | Lv 1 Alluring Voice, Lv 13 Psybeam, Lv 34 Calm Mind, Lv 46 Hyper Voice, Lv 48 Psychic, Lv 52 Moonblast | — |  |
| **Surskit** | Lv 1 Silver Wind, Lv 13 Struggle Bug, Lv 18 Water Pulse, Lv 32 Hydro Pump | — |  |
| **Masquerain** | Lv 1 Silver Wind, Lv 13 Struggle Bug, Lv 22 Signal Beam, Lv 22 Water Pulse, Lv 30 Scald, Lv 36 Hydro Pump, Lv 40 Quiver Dance | — |  |
| **Shroomish** | Lv 54 Power Whip | — |  |
| **Breloom** | Lv 44 Hammer Arm, Lv 58 Power Whip, Lv 58 Superpower | — |  |
| **Slakoth** | Lv 47 Double-Edge | — | Delayed-evo family parity |
| **Vigoroth** | Lv 52 Double-Edge | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Nincada** | Lv 12 Bulldoze, Lv 31 Night Slash, Lv 37 Leech Life, Lv 58 Superpower | — |  |
| **Ninjask** | Lv 31 Night Slash, Lv 37 Leech Life, Lv 44 Acrobatics, Lv 58 Superpower | — |  |
| **Whismur** | Lv 23 Bug Buzz, Lv 44 Boomburst, Lv 54 Overheat | — |  |
| **Loudred** | Lv 23 Bug Buzz, Lv 44 Boomburst, Lv 54 Overheat | — |  |
| **Exploud** | Lv 27 Bug Buzz, Lv 40 Hyper Voice, Lv 48 Boomburst, Lv 58 Overheat | — |  |
| **Makuhita** | Lv 1 High Horsepower, Lv 28 Focus Punch, Lv 54 Ice Hammer | — |  |
| **Hariyama** | Lv 1 High Horsepower, Lv 20 Bulldoze, Lv 32 Focus Punch, Lv 44 Earthquake, Lv 58 Ice Hammer | Lv 1 Sand-Attack, Lv 1 Focus Energy |  |
| **Azurill** | Lv 48 Moonblast | — |  |
| **Nosepass** | Lv 1 AncientPower, Lv 58 Steel Beam, ~~Rock Throw~~ *(removed)* | — |  |
| **Skitty** | Lv 16 Secret Power, Lv 26 Dazzling Gleam, Lv 28 Hyper Voice, Lv 38 Moonblast, Lv 40 Calm Mind, Lv 54 Last Resort, ~~Fury Swipes~~ *(removed)* | Lv 25 Charm, Lv 43 Captivate |  |
| **Delcatty** | Lv 1 Disarming Voice, Lv 16 Secret Power, Lv 22 Fake Out, Lv 26 Dazzling Gleam, Lv 28 Hyper Voice, Lv 34 Play Rough, Lv 37 Facade, Lv 38 Moonblast, Lv 40 Calm Mind, Lv 54 Last Resort | — |  |
| **Sableye** | Lv 12 Bite, Lv 28 Night Slash, Lv 28 Slash, Lv 39 Shadow Punch | Lv 4 Foresight, Lv 46 Mean Look |  |
| **Mawile** | Lv 28 Bullet Punch, Lv 34 Play Rough, Lv 38 Iron Head, Lv 42 Sucker Punch, Lv 50 Snap Trap, Lv 58 Spirit Break | Lv 41 Stockpile |  |
| **Aron** | Lv 54 Head Smash, Lv 54 Outrage, Lv 54 Superpower | — |  |
| **Lairon** | Lv 54 Head Smash, Lv 54 Outrage, Lv 54 Superpower | — |  |
| **Aggron** | Lv 58 Head Smash, Lv 58 Outrage, Lv 58 Superpower | — |  |
| **Meditite** | Lv 34 Zen Headbutt, Lv 36 Jump Kick, Lv 38 Close Combat, Lv 50 Focus Punch | Lv 18 Mind Reader, Lv 31 Psych Up |  |
| **Medicham** | Lv 34 Bullet Punch, Lv 38 Zen Headbutt, Lv 40 Jump Kick, Lv 42 Close Combat, Lv 54 Focus Punch | — |  |
| **Electrike** | Lv 19 Volt Switch, Lv 44 Overheat | — |  |
| **Manectric** | Lv 23 Volt Switch, Lv 48 Overheat | — |  |
| **Plusle** | Lv 14 Incinerate, Lv 26 Flame Burst, Lv 38 Flamethrower, Lv 49 Searing Shot, Lv 50 Fire Pledge, Lv 58 Overheat | Lv 1 Growl, Lv 1 Play Nice, Lv 13 Bestow, Lv 21 Fake Tears, Lv 25 Charm, Lv 49 Entrainment |  |
| **Minun** | Lv 10 Helping Hand, Lv 14 Icy Wind, Lv 26 Freeze-Dry, Lv 31 Aurora Beam, Lv 38 Ice Beam, Lv 53 Thunder, Lv 58 Blizzard | Lv 1 Growl, Lv 1 Play Nice, Lv 22 Copycat, Lv 25 Fake Tears, Lv 49 Entrainment |  |
| **Volbeat** | Lv 12 Spark, Lv 32 Wild Charge, Lv 36 Volt Switch, Lv 40 U-turn, Lv 44 Quiver Dance, ~~Detect~~ *(removed)* | Lv 1 Flash, Lv 1 Play Nice, Lv 8 Confuse Ray, Lv 23 Air Cutter |  |
| **Illumise** | Lv 12 Disarming Voice, Lv 24 Draining Kiss, Lv 32 Dazzling Gleam, Lv 38 Moonblast, Lv 42 Bug Buzz | — |  |
| **Roselia** | Lv 38 Sludge Bomb, Lv 44 Aura Sphere, Lv 54 SolarBeam | — |  |
| **Gulpin** | Lv 37 Earthquake, Lv 40 Body Press | — |  |
| **Swalot** | Lv 41 Earthquake, Lv 44 Body Press | — |  |
| **Carvanha** | Lv 40 Waterfall, Lv 54 Head Smash, Lv 54 Wave Crash | — |  |
| **Sharpedo** | Lv 44 Waterfall, Lv 58 Head Smash, Lv 58 Wave Crash | — |  |
| **Wailmer** | Lv 11 Chilling Water, Lv 32 Scald, Lv 35 Surf, Lv 38 Ice Beam, Lv 48 Double-Edge | — |  |
| **Wailord** | Lv 11 Chilling Water, Lv 36 Scald, Lv 39 Surf, Lv 42 Ice Beam, Lv 48 Water Spout, Lv 52 Double-Edge | — |  |
| **Numel** | Lv 4 Flame Wheel, Lv 12 Mud Shot, Lv 54 Heat Wave | — |  |
| **Camerupt** | Lv 4 Flame Wheel, Lv 12 Mud Shot, Lv 58 Heat Wave | — |  |
| **Torkoal** | Lv 36 Weather Ball, Lv 40 Body Press, Lv 44 Earth Power, Lv 58 Eruption, Lv 58 Overheat, ~~Protect~~ *(removed)* | — |  |
| **Spoink** | Lv 16 AncientPower, Lv 42 Meteor Beam | — | Native STAB moves for 3-pillar Unwritten base retype |
| **Grumpig** | Lv 16 AncientPower, Lv 46 Meteor Beam | — | Native STAB moves for 3-pillar Unwritten base retype |
| **Spinda** | Lv 28 Hyper Voice, Lv 42 Crush Claw, Lv 58 Close Combat | — |  |
| **Trapinch** | Lv 29 Earthquake, Lv 31 First Impression, Lv 38 U-turn | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Vibrava** | Lv 10 Dig, Lv 31 First Impression, Lv 38 U-turn, Lv 54 Draco Meteor | Lv 22 Screech |  |
| **Flygon** | Lv 10 Dig, Lv 35 First Impression, Lv 40 Dragon Dance, Lv 42 U-turn, Lv 44 Earthquake, Lv 48 Bug Buzz, Lv 52 Boomburst, Lv 58 Draco Meteor | Lv 1 SonicBoom, Lv 1 Sand Tomb, Lv 19 Supersonic, Lv 22 Screech |  |
| **Cacnea** | Lv 12 Faint Attack, Lv 24 Giga Drain, Lv 40 Barb Barrage, Lv 40 Night Slash, Lv 49 Leaf Storm, Lv 50 Snap Trap | — |  |
| **Cacturne** | Lv 12 Faint Attack, Lv 28 Giga Drain, Lv 40 Barb Barrage, Lv 44 Night Slash, Lv 53 Leaf Storm, Lv 54 Snap Trap | Lv 1 Leer |  |
| **Swablu** | Lv 21 Draining Kiss, Lv 40 Hyper Voice, Lv 47 Double-Edge, Lv 54 Alluring Voice | Lv 29 Refresh |  |
| **Altaria** | Lv 25 Draining Kiss, Lv 34 Air Slash, Lv 43 Hyper Voice, Lv 50 Double-Edge, Lv 58 Alluring Voice, Lv 58 Draco Meteor | Lv 1 Growl, Lv 9 Safeguard, Lv 14 Mist, Lv 26 Refresh |  |
| **Zangoose** | Lv 12 Mach Punch, Lv 15 Chip Away, Lv 28 Brick Break, Lv 36 Close Combat, Lv 36 Lunge, Lv 40 Facade, Lv 44 Night Slash | Lv 1 Leer, Lv 19 Embargo, Lv 29 False Swipe |  |
| **Seviper** | Lv 26 Poison Fang, Lv 32 Crunch, Lv 38 Dark Pulse, Lv 43 Aqua Tail, Lv 43 Iron Tail, Lv 44 Sucker Punch, Lv 46 Sludge Bomb | Lv 1 Wrap, Lv 1 Swagger, Lv 14 Screech, Lv 29 Gastro Acid |  |
| **Lunatone** | Lv 16 Disarming Voice, Lv 20 Dream Eater, Lv 28 Dazzling Gleam, Lv 40 Moonblast, Lv 46 AncientPower, Lv 48 Lumina Crash, Lv 53 Ice Beam | Lv 1 Harden, Lv 17 Embargo, Lv 25 Cosmic Power |  |
| **Solrock** | Lv 16 Flame Charge, Lv 28 Flame Wheel, Lv 38 Flare Blitz | — |  |
| **Barboach** | Lv 11 Aqua Jet, Lv 16 Bulldoze, Lv 22 Razor Shell, Lv 26 Waterfall, Lv 33 Drill Run, Lv 40 Aqua Tail | — |  |
| **Whiscash** | Lv 11 Aqua Jet, Lv 16 Bulldoze, Lv 22 Razor Shell, Lv 30 Waterfall, Lv 37 Drill Run, Lv 44 Aqua Tail | Lv 1 Tickle |  |
| **Corphish** | Lv 1 Metal Claw, Lv 47 Liquidation, Lv 54 Superpower | — |  |
| **Crawdaunt** | Lv 1 Metal Claw, Lv 51 Liquidation, Lv 58 Superpower | — |  |
| **Baltoy** | Lv 37 Psychic Noise, Lv 54 Psycho Boost | — |  |
| **Claydol** | Lv 41 Psychic Noise, Lv 58 Psycho Boost | — |  |
| **Lileep** | Lv 12 AncientPower, Lv 12 Mega Drain, Lv 23 Power Gem, Lv 54 Meteor Beam | — |  |
| **Cradily** | Lv 12 Mega Drain, Lv 27 Power Gem, Lv 58 Meteor Beam | — |  |
| **Anorith** | Lv 32 Rock Slide, Lv 47 Stone Edge, ~~Detect~~ *(removed)* | — |  |
| **Armaldo** | Lv 36 Rock Slide, Lv 51 Stone Edge, ~~Detect~~ *(removed)* | — |  |
| **Feebas** | Lv 10 Disarming Voice, Lv 18 Draining Kiss | — |  |
| **Milotic** | Lv 10 Disarming Voice, Lv 16 Draining Kiss, Lv 36 Flip Turn, Lv 40 Moonblast, Lv 40 Scald, Lv 42 Calm Mind, Lv 58 Alluring Voice | Lv 21 Captivate, Lv 34 Attract, Lv 37 Safeguard |  |
| **Castform** | Lv 10 Swift, Lv 20 Uproar, Lv 45 Hyper Voice | — |  |
| **Kecleon** | Lv 37 Crush Claw, Lv 46 Foul Play, Lv 58 Outrage | Lv 37 Substitute |  |
| **Shuppet** | Lv 24 Take Down, Lv 58 Poltergeist | — | Native STAB moves for 3-pillar Unwritten base retype |
| **Banette** | Lv 24 Take Down, Lv 35 Shadow Claw, Lv 52 Crush Claw, Lv 62 Poltergeist | — |  |
| **Dusclops** | Lv 24 Power-Up Punch, Lv 54 Ice Hammer | — |  |
| **Tropius** | Lv 34 Giga Drain, Lv 44 Leaf Blade, Lv 48 Energy Ball, Lv 58 Hurricane | Lv 6 Sweet Scent, Lv 40 Bestow |  |
| **Chimecho** | Lv 26 Mirror Shot, Lv 34 Flash Cannon, Lv 38 Future Sight, Lv 40 Recover, Lv 44 Moonblast, Lv 58 Boomburst | — |  |
| **Absol** | Lv 12 Disarming Voice, Lv 30 Play Rough, Lv 36 Night Slash, Lv 36 Sacred Sword, Lv 42 Foul Play, Lv 44 Psycho Cut, Lv 50 Megahorn, Lv 58 Spirit Break | — |  |
| **Wynaut** | Lv 12 Counter | — |  |
| **Snorunt** | Lv 36 Freeze-Dry, Lv 36 Nasty Plot, Lv 40 Ice Beam | — |  |
| **Glalie** | Lv 1 Earth Power, Lv 24 Rock Slide, Lv 36 Freeze-Dry, Lv 36 Nasty Plot, Lv 40 Ice Beam, Lv 42 Stone Edge, Lv 48 Icicle Crash, Lv 50 Double-Edge, Lv 54 Head Charge, Lv 58 Head Smash | Lv 1 Leer, Lv 31 Crunch, Lv 37 Frost Breath, Lv 59 Sheer Cold |  |
| **Spheal** | Lv 13 Chilling Water, Lv 35 Surf | — |  |
| **Sealeo** | Lv 13 Chilling Water, Lv 35 Surf | — |  |
| **Walrein** | Lv 13 Chilling Water, Lv 39 Surf | — |  |
| **Clamperl** | Lv 34 Surf, Lv 44 Ice Beam, Lv 51 Muddy Water | — |  |
| **Huntail** | Lv 28 Crunch, Lv 30 Ice Fang, Lv 34 Psychic Fangs, Lv 34 Surf, Lv 40 Liquidation, Lv 44 Ice Beam, Lv 44 Sucker Punch, Lv 51 Muddy Water | — |  |
| **Gorebyss** | Lv 15 Aurora Beam, Lv 18 Icy Wind, Lv 26 Draining Kiss, Lv 34 Surf, Lv 40 Moonblast, Lv 44 Ice Beam, Lv 45 Dragon Pulse, Lv 46 Freeze-Dry, Lv 48 Shell Smash, Lv 51 Muddy Water | — |  |
| **Relicanth** | Lv 29 Rock Slide, Lv 32 Waterfall, Lv 57 Stone Edge | — |  |
| **Luvdisc** | Lv 14 Icy Wind, Lv 20 Draining Kiss, Lv 24 Aurora Beam, Lv 24 Flip Turn, Lv 28 Scald, Lv 34 Moonblast, Lv 40 Calm Mind, Lv 42 Freeze-Dry, Lv 44 Ice Beam, ~~Lovely Kiss~~ *(removed)*, ~~Captivate~~ *(removed)* | Lv 49 Safeguard |  |
| **Bagon** | Lv 46 Dragon Rush, Lv 54 Outrage | — |  |
| **Shelgon** | Lv 46 Dragon Rush, Lv 54 Outrage | — |  |
| **Salamence** | Lv 44 Acrobatics, Lv 50 Dragon Rush, Lv 58 Fly, Lv 58 Outrage | — |  |
| **Metang** | Lv 16 Psycho Cut, Lv 35 DynamicPunch, Lv 36 StompingTantrum, Lv 40 Body Press | — |  |
| **Metagross** | Lv 20 Psycho Cut, Lv 38 Psychic Fangs, Lv 39 DynamicPunch, Lv 40 StompingTantrum, Lv 44 Body Press, Lv 44 Bullet Punch, Lv 51 Iron Head | Lv 35 Scary Face |  |
| **Regirock** | Lv 57 Ice Hammer | — |  |
| **Regice** | Lv 44 Ice Beam | — |  |
| **Registeel** | Lv 57 Ice Hammer | — |  |
| **Latias** | Lv 12 Confusion, Lv 12 DragonBreath, Lv 35 Moonblast, Lv 44 Dragon Pulse, Lv 58 Surf | — |  |
| **Latios** | Lv 12 Confusion, Lv 12 DragonBreath, Lv 35 Dazzling Gleam, Lv 44 Dragon Pulse, Lv 58 Draco Meteor, Lv 58 Surf | Lv 1 Safeguard, Lv 13 Refresh |  |
| **Kyogre** | Lv 35 Ice Beam, Lv 44 Scald, Lv 45 AncientPower | — |  |
| **Groudon** | Lv 35 Earthquake | — |  |
| **Rayquaza** | Lv 16 Air Cutter, Lv 44 Dragon Claw, ~~V-create~~ *(removed)* | — |  |
| **Jirachi** | Lv 12 Disarming Voice, Lv 14 Mirror Shot, Lv 20 Dazzling Gleam, Lv 40 Moonblast, Lv 45 Play Rough, Lv 60 Doom Desire | — |  |
| **Deoxys** | Lv 12 Heart Stamp, Lv 49 Psychic Noise | — |  |
| **Turtwig** | Lv 18 Seed Bomb, Lv 34 Wood Hammer, Lv 45 Rock Wrecker, Lv 50 Skull Bash | — |  |
| **Grotle** | Lv 18 Wood Hammer, Lv 22 Seed Bomb, Lv 45 Rock Wrecker, Lv 54 Skull Bash | — |  |
| **Torterra** | Lv 22 Wood Hammer, Lv 46 Headlong Rush, Lv 49 Rock Wrecker, Lv 52 Shell Smash, Lv 58 Skull Bash | — |  |
| **Chimchar** | Lv 14 Mach Punch, Lv 18 Fire Punch, Lv 40 U-turn, Lv 44 Nasty Plot, Lv 54 Overheat | — |  |
| **Monferno** | Lv 18 Fire Punch, Lv 32 Drain Punch, Lv 32 Sky Uppercut, Lv 40 U-turn, Lv 43 Hammer Arm, Lv 44 Nasty Plot, Lv 54 Overheat | — |  |
| **Infernape** | Lv 22 Fire Punch, Lv 28 Mach Punch, Lv 36 Drain Punch, Lv 36 Nasty Plot, Lv 36 Sky Uppercut, Lv 44 U-turn, Lv 47 Hammer Arm, Lv 58 Overheat | Lv 1 Leer, Lv 16 Fury Swipes, Lv 42 Fire Spin |  |
| **Piplup** | Lv 13 Chilling Water, Lv 32 Flip Turn, Lv 44 Roost, Lv 50 Hurricane | — |  |
| **Prinplup** | Lv 13 Chilling Water, Lv 32 Flip Turn, Lv 44 Roost, Lv 54 Hurricane | — |  |
| **Empoleon** | Lv 13 Chilling Water, Lv 36 Flip Turn, Lv 42 Flash Cannon, Lv 48 Roost, Lv 58 Hurricane, Lv 58 Steel Beam, ~~Make It Rain~~ *(removed)* | Lv 4 Growl, Lv 24 Swagger, Lv 46 Mist |  |
| **Starly** | Lv 42 Drill Peck, Lv 44 Roost | — |  |
| **Staravia** | Lv 42 Drill Peck, Lv 44 Roost | — |  |
| **Staraptor** | Lv 1 Brick Break, Lv 13 Submission, Lv 34 Close Combat, Lv 40 Dual Wingbeat, Lv 46 Drill Peck, Lv 48 Roost, Lv 58 Superpower | — |  |
| **Bidoof** | Lv 54 Double-Edge | — |  |
| **Bibarel** | Lv 34 Waterfall, Lv 58 Double-Edge, Lv 58 Wave Crash | — |  |
| **Kricketot** | Lv 8 Fury Cutter, Lv 14 Aerial Ace | — |  |
| **Kricketune** | Lv 14 Aerial Ace, Lv 20 Bug Bite, Lv 26 Night Slash, Lv 32 X-Scissor, Lv 38 Sacred Sword, Lv 47 Slash | Lv 1 Growl, Lv 18 Sing, Lv 34 Screech |  |
| **Shinx** | Lv 30 Ice Fang, Lv 36 Play Rough, Lv 38 Psychic Fangs, Lv 40 Sucker Punch, Lv 50 Superpower, Lv 51 Double-Edge | — |  |
| **Luxio** | Lv 30 Ice Fang, Lv 36 Play Rough, Lv 38 Psychic Fangs, Lv 40 Sucker Punch, Lv 51 Double-Edge, Lv 54 Superpower | — |  |
| **Luxray** | Lv 30 Crunch, Lv 34 Ice Fang, Lv 34 Thunder Fang, Lv 40 Play Rough, Lv 42 Psychic Fangs, Lv 44 Sucker Punch, Lv 46 Wild Charge, Lv 55 Double-Edge, Lv 58 Superpower, ~~Zing Zap~~ *(removed)* | — |  |
| **Budew** | Lv 38 Sludge Bomb, Lv 44 Aura Sphere, Lv 54 SolarBeam | — |  |
| **Roserade** | Lv 23 Giga Drain, Lv 38 Petal Dance, Lv 38 Sludge Bomb, Lv 42 Energy Ball, Lv 44 Aura Sphere, Lv 50 Quiver Dance, Lv 54 SolarBeam, Lv 58 Leaf Storm | Lv 1 Sweet Scent, Lv 1 Silver Wind, Lv 1 Ominous Wind, Lv 50 AncientPower |  |
| **Cranidos** | Lv 11 Breaking Swipe, Lv 26 Dragon Claw, Lv 42 Dragon Rush, Lv 44 Outrage, Lv 49 Stone Edge, Lv 54 Rock Wrecker | — |  |
| **Rampardos** | Lv 15 Breaking Swipe, Lv 30 Dragon Claw, Lv 46 Dragon Rush, Lv 48 Outrage, Lv 53 Stone Edge, Lv 58 Rock Wrecker | — |  |
| **Shieldon** | Lv 20 Iron Head, Lv 50 Skull Bash, Lv 54 Head Smash, Lv 54 Rock Wrecker | — |  |
| **Bastiodon** | Lv 24 Iron Head, Lv 32 Body Press, Lv 54 Skull Bash, Lv 58 Head Smash, Lv 58 Rock Wrecker, ~~Detect~~ *(removed)* | — |  |
| **Burmy** | ~~Detect~~ *(removed)* | — |  |
| **Wormadam** | Lv 10 Struggle Bug, Lv 25 Leaf Tornado, Lv 41 Energy Ball | — |  |
| **Wormadam (F1)** | Lv 38 Rock Blast | — |  |
| **Mothim** | Lv 31 Skitter Smack, Lv 54 Sky Attack, ~~Detect~~ *(removed)* | — |  |
| **Combee** | Lv 10 Poison Sting, Lv 18 Venoshock | — |  |
| **Vespiquen** | Lv 10 Poison Sting, Lv 18 Venoshock, Lv 28 Cross Poison, Lv 37 U-turn, Lv 38 Sludge Bomb, Lv 40 Pollen Puff, Lv 58 Hurricane | Lv 1 Confuse Ray, Lv 1 Sweet Scent, Lv 13 Fury Swipes, Lv 41 Captivate, Lv 49 Swagger |  |
| **Pachirisu** | Lv 22 Shock Wave, Lv 40 Dazzling Gleam, Lv 56 Moonblast | — |  |
| **Buizel** | Lv 26 Take Down, Lv 44 Liquidation, Lv 50 Surging Strikes, Lv 54 Double-Edge | — |  |
| **Floatzel** | Lv 30 Take Down, Lv 48 Liquidation, Lv 50 Surging Strikes, Lv 58 Double-Edge | — |  |
| **Cherubi** | Lv 10 Ember, Lv 10 Flame Burst, Lv 12 Mega Drain, Lv 24 Weather Ball, Lv 34 Flamethrower | — |  |
| **Cherrim** | Lv 12 Mega Drain, Lv 14 Ember, Lv 14 Flame Burst, Lv 28 Weather Ball, Lv 38 Flamethrower | Lv 48 Lucky Chant |  |
| **Shellos** | Lv 10 Chilling Water, Lv 20 Brine | — |  |
| **Gastrodon** | Lv 10 Chilling Water, Lv 24 Brine, Lv 43 Earthquake | — |  |
| **Ambipom** | Lv 31 Crush Claw | — |  |
| **Drifloon** | Lv 20 Uproar, Lv 23 Air Cutter, Lv 54 Heat Wave | — |  |
| **Drifblim** | Lv 24 Uproar, Lv 27 Air Cutter, Lv 58 Heat Wave | — |  |
| **Buneary** | Lv 33 Retaliate, Lv 36 Swords Dance, Lv 44 Body Slam, Lv 44 Triple Axel, Lv 58 Last Resort | — |  |
| **Lopunny** | Lv 1 Mach Punch, Lv 1 Sky Uppercut, Lv 26 Jump Kick, Lv 32 Fake Out, Lv 33 Retaliate, Lv 36 Swords Dance, Lv 38 High Jump Kick, Lv 40 Close Combat, Lv 44 Body Slam, Lv 44 Triple Axel, Lv 58 Last Resort | Lv 1 Rototiller, Lv 46 Charm, Lv 53 Entrainment |  |
| **Mismagius** | Lv 12 Confuse Ray, Lv 14 Disarming Voice, Lv 22 Hex, Lv 24 Dazzling Gleam, Lv 28 Draining Kiss, Lv 32 Nasty Plot, Lv 38 Moonblast, Lv 39 Shadow Ball, Lv 42 Mystical Fire, Lv 44 Energy Ball, Lv 53 Power Gem, Lv 58 Alluring Voice | Lv 1 Growl, Lv 1 Mean Look, Lv 1 Lucky Chant |  |
| **Honchkrow** | Lv 31 Taunt, Lv 32 Drill Peck, Lv 35 Faint Attack, Lv 58 Brave Bird | — |  |
| **Glameow** | Lv 26 Thrash, Lv 35 Slash, Lv 54 Last Resort | — |  |
| **Purugly** | Lv 30 Thrash, Lv 39 Slash, Lv 58 Last Resort | — |  |
| **Chingling** | Lv 12 Mirror Shot, Lv 24 Flash Cannon, Lv 38 Future Sight, Lv 40 Recover, Lv 44 Moonblast, Lv 58 Boomburst | — |  |
| **Stunky** | Lv 12 Bite | — |  |
| **Bronzor** | Lv 12 Gyro Ball, Lv 35 Zen Headbutt, Lv 54 Steel Beam | — |  |
| **Bronzong** | Lv 16 Gyro Ball, Lv 39 Zen Headbutt, Lv 42 Flash Cannon, Lv 58 Steel Beam | Lv 25 Safeguard |  |
| **Bonsly** | Lv 30 Seed Bomb, Lv 40 Rock Climb, Lv 58 Rock Wrecker | — |  |
| **Mime Jr.** | Lv 12 Disarming Voice, Lv 20 Icy Wind | — |  |
| **Chatot** | Lv 12 Swift, Lv 20 Uproar, Lv 26 Chatter, Lv 34 Hyper Voice, Lv 40 Air Slash, Lv 42 Boomburst, Lv 58 Hurricane | — |  |
| **Spiritomb** | Lv 12 Shadow Sneak, Lv 53 Foul Play, Lv 58 Night Daze | — |  |
| **Gible** | Lv 12 Twister, Lv 36 Spikes, Lv 40 StompingTantrum, Lv 42 Scale Shot, Lv 54 Outrage, Lv 54 Stone Edge | — |  |
| **Gabite** | Lv 12 Twister, Lv 36 Spikes, Lv 40 StompingTantrum, Lv 42 Scale Shot, Lv 54 Outrage, Lv 54 Stone Edge | — |  |
| **Garchomp** | Lv 12 Twister, Lv 40 Spikes, Lv 44 StompingTantrum, Lv 46 Scale Shot, Lv 58 Outrage, Lv 58 Stone Edge | — |  |
| **Munchlax** | Lv 36 Drain Punch, Lv 42 Earthquake, Lv 48 Slack Off, Lv 58 Double-Edge, Lv 58 Hammer Arm, Lv 58 Superpower | Lv 1 Recycle, Lv 1 Odor Sleuth, Lv 20 Screech, Lv 49 Natural Gift |  |
| **Riolu** | Lv 13 Force Palm, Lv 29 Crunch, Lv 40 Nasty Plot, Lv 44 Close Combat | — |  |
| **Lucario** | Lv 13 Force Palm, Lv 29 Crunch, Lv 40 Nasty Plot, Lv 44 Close Combat, Lv 48 Meteor Mash, Lv 58 Steel Beam | Lv 1 Foresight, Lv 1 Laser Focus, Lv 19 Me First, Lv 24 Metal Sound |  |
| **Hippopotas** | Lv 12 Bulldoze, Lv 36 Slack Off, Lv 40 Body Press, Lv 50 Snap Trap | — |  |
| **Hippowdon** | Lv 23 Bulldoze, Lv 40 Slack Off, Lv 44 Body Press, Lv 48 Earthquake, Lv 54 Snap Trap | — |  |
| **Skorupi** | Lv 11 Poison Tail, Lv 12 Bug Bite, Lv 12 Poison Fang, Lv 18 X-Scissor, Lv 42 Needle Arm, Lv 50 Wicked Blow, ~~Cross Poison~~ *(removed)* | — |  |
| **Drapion** | Lv 11 Poison Tail, Lv 22 X-Scissor, Lv 46 Needle Arm, Lv 50 Wicked Blow, ~~Cross Poison~~ *(removed)* | — |  |
| **Croagunk** | Lv 12 Mach Punch, Lv 45 Cross Chop, Lv 50 Focus Punch, Lv 54 Gunk Shot | — |  |
| **Toxicroak** | Lv 12 Mach Punch, Lv 49 Cross Chop, Lv 54 Focus Punch, Lv 58 Gunk Shot | — |  |
| **Carnivine** | Lv 1 Cut, Lv 22 Mirror Shot, Lv 26 Crunch, Lv 30 Sucker Punch, Lv 36 Knock Off, Lv 38 Barb Barrage, Lv 38 Snap Trap, Lv 43 Iron Head, Lv 44 Jaw Lock, Lv 46 Heavy Slam, Lv 46 Power Whip, ~~Vine Whip~~ *(removed)* | — |  |
| **Finneon** | Lv 14 Icy Wind, Lv 24 Aurora Beam, Lv 36 Ice Beam, Lv 44 Quiver Dance, Lv 46 Freeze-Dry, Lv 49 Thunder, Lv 50 Blizzard | — |  |
| **Lumineon** | Lv 14 Icy Wind, Lv 16 DisarmingVoice, Lv 24 Aurora Beam, Lv 24 Draining Kiss, Lv 34 Dazzling Gleam, Lv 36 Ice Beam, Lv 42 Moonblast, Lv 44 Freeze-Dry, Lv 44 Quiver Dance, Lv 53 Thunder, Lv 54 Blizzard | Lv 1 Attract, Lv 26 Captivate, Lv 26 Ominous Wind, Lv 29 Safeguard, Lv 29 Silver Wind, Lv 42 Whirlpool |  |
| **Mantyke** | Lv 14 Brine, Lv 32 Air Slash, Lv 38 Surf, Lv 44 Hydro Pump, Lv 48 Electro Shot, Lv 58 Hurricane | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Snover** | Lv 9 Razor Leaf, Lv 36 Hammer Arm, ~~GrassWhistle~~ *(removed)* | — |  |
| **Abomasnow** | Lv 9 Razor Leaf, Lv 40 Hammer Arm | — |  |
| **Weavile** | Lv 34 Ice Shard, Lv 40 Knock Off, Lv 44 Icicle Crash, Lv 46 Triple Axel, Lv 50 Swords Dance | Lv 1 Leer, Lv 16 Fury Swipes, Lv 32 Screech |  |
| **Magnezone** | Lv 0 Tri Attack, Lv 1 ThunderShock, Lv 18 Spark, Lv 50 Overheat, Lv 58 Steel Beam, Lv 58 Thunder | Lv 39 Screech, Lv 49 Lock-On |  |
| **Lickilicky** | Lv 12 Swift, Lv 32 Body Slam, Lv 36 Play Rough, Lv 37 Thrash, Lv 40 Moonblast, Lv 44 Knock Off, Lv 48 Slack Off, Lv 49 Double-Edge, Lv 58 Gunk Shot | — |  |
| **Rhyperior** | Lv 0 Hammer Arm, Lv 26 Rock Slide, Lv 44 Earthquake, Lv 53 Double-Edge, Lv 58 Outrage | — |  |
| **Tangrowth** | Lv 49 SolarBeam | — |  |
| **Electivire** | Lv 0 ThunderPunch, Lv 1 Spark, Lv 27 Focus Punch, Lv 28 Brick Break, Lv 36 Drain Punch, Lv 40 Ice Punch, Lv 42 Close Combat, Lv 44 Mach Punch, Lv 49 Wild Charge | Lv 1 Leer, Lv 1 ThunderShock, Lv 12 Swift, Lv 42 Screech, Lv 45 Darkest Lariat |  |
| **Magmortar** | Lv 0 Lava Plume, Lv 1 Dark Pulse, Lv 36 Aura Sphere, Lv 44 Dragon Pulse, Lv 44 Earth Power, Lv 48 Energy Ball, Lv 55 Searing Shot, Lv 58 Sludge Bomb | Lv 1 Leer, Lv 1 SmokeScreen, Lv 15 Fire Spin, Lv 26 Confuse Ray |  |
| **Togekiss** | Lv 0 Fairy Wind, Lv 18 Air Cutter, Lv 27 Air Slash, Lv 31 AncientPower, Lv 44 Roost, Lv 56 Moonblast, Lv 58 Hurricane | — |  |
| **Yanmega** | Lv 1 Silver Wind, Lv 12 Struggle Bug, Lv 22 DragonBreath, Lv 25 Signal Beam, Lv 33 Dragon Pulse, Lv 49 Draco Meteor, Lv 58 Boomburst | Lv 1 Foresight, Lv 14 SonicBoom, Lv 22 Supersonic, Lv 46 Screech |  |
| **Leafeon** | Lv 14 Trop Kick, Lv 21 Zen Headbutt, Lv 34 Sacred Sword, Lv 36 Hyper Voice, Lv 40 Calm Mind, Lv 40 High Horsepower, Lv 42 Sappy Seed, Lv 48 Solar Blade, Lv 58 Wood Hammer | Lv 1 Tail Whip, Lv 5 Sand-Attack, Lv 17 GrassWhistle |  |
| **Glaceon** | Lv 17 Uproar, Lv 32 Freeze-Dry, Lv 36 Dazzling Gleam, Lv 36 Hyper Voice, Lv 38 Calm Mind, Lv 39 Last Resort, Lv 40 Earth Power, Lv 42 Freezy Frost, Lv 53 Steel Beam | Lv 1 Tail Whip, Lv 5 Sand-Attack |  |
| **Gliscor** | Lv 10 Bulldoze, Lv 21 Bone Club, Lv 30 Aerial Ace, Lv 42 Roost, Lv 58 Earthquake | — |  |
| **Mamoswine** | Lv 36 Ice Shard, Lv 38 Icicle Crash, Lv 42 High Horsepower, Lv 46 Knock Off, Lv 48 Headlong Rush, Lv 56 Mountain Gale, Lv 58 Double-Edge | Lv 1 Scary Face |  |
| **Porygon-Z** | Lv 12 Shock Wave, Lv 24 Discharge, Lv 36 Thunderbolt, Lv 44 Volt Switch | Lv 45 Metal Sound |  |
| **Gallade** | Lv 30 Calm Mind, Lv 40 Hyper Voice, Lv 42 Sacred Sword, Lv 45 Cross Poison | — |  |
| **Probopass** | Lv 1 AncientPower, Lv 1 Rock Blast, Lv 1 Shock Wave, Lv 17 Discharge, Lv 23 Earth Power, Lv 28 Volt Switch, Lv 48 Thunderbolt, Lv 58 Steel Beam | Lv 1 Gravity, Lv 43 Lock-On |  |
| **Dusknoir** | Lv 0 Shadow Punch, Lv 24 Power-Up Punch, Lv 37 Drain Punch, Lv 44 Mach Punch, Lv 48 Ice Punch, Lv 50 Focus Punch, Lv 50 Ice Hammer, Lv 58 Superpower | Lv 1 Leer, Lv 1 Gravity, Lv 9 Foresight, Lv 49 Mean Look |  |
| **Froslass** | Lv 35 Frost Breath, Lv 36 Freeze-Dry, Lv 36 Nasty Plot, Lv 40 Ice Beam, Lv 44 Bitter Malice, Lv 44 Blizzard, Lv 44 Shadow Ball, Lv 48 Snowscape, Lv 55 Alluring Voice | Lv 31 Captivate |  |
| **Rotom** | Lv 32 Volt Switch, Lv 35 Shadow Ball, Lv 44 Thunderbolt, Lv 45 Air Slash, Lv 45 Scald, Lv 58 Leaf Storm, Lv 59 Hurricane, Lv 59 Overheat | Lv 36 Substitute |  |
| **Uxie** | Lv 12 Disarming Voice, Lv 25 Dazzling Gleam, Lv 31 Uproar, Lv 45 Moonblast, Lv 58 Last Resort | — |  |
| **Mesprit** | Lv 12 Disarming Voice, Lv 25 Dazzling Gleam, Lv 31 Uproar, Lv 45 Moonblast, Lv 50 Play Rough, Lv 58 Last Resort | — |  |
| **Azelf** | Lv 12 Disarming Voice, Lv 25 Dazzling Gleam, Lv 45 Moonblast, Lv 50 Play Rough | — |  |
| **Dialga** | Lv 12 DragonBreath, Lv 33 Earth Power, Lv 46 Draco Meteor, Lv 68 Steel Beam | — |  |
| **Palkia** | Lv 12 DragonBreath, Lv 19 Power Gem, Lv 33 Earth Power, Lv 44 Scald, Lv 46 Draco Meteor | — |  |
| **Heatran** | Lv 12 Mirror Shot, Lv 44 Flash Cannon, Lv 58 Earth Power, Lv 58 Heat Wave | — |  |
| **Regigigas** | Lv 60 Crush Grip | — |  |
| **Giratina** | Lv 6 Ominous Wind, Lv 12 Twister, Lv 42 Shadow Claw, Lv 50 Hex | — |  |
| **Cresselia** | Lv 12 Disarming Voice, Lv 25 Dazzling Gleam, Lv 45 Moonblast, Lv 58 Play Rough | — |  |
| **Manaphy** | Lv 45 Tail Glow, Lv 55 Scald, Lv 65 Ice Beam | — | Mythical signature & coverage polish |
| **Darkrai** | Lv 12 Snarl, Lv 44 Dark Pulse, Lv 65 Dark Hole | — |  |
| **Shaymin** | Lv 44 Seed Bomb, Lv 60 Air Slash, Lv 60 Energy Ball, Lv 60 Leaf Storm, ~~Synthesis~~ *(removed)*, ~~GrassWhistle~~ *(removed)* | — |  |
| **Arceus** | Lv 1 AncientPower, Lv 12 Quick Attack, Lv 65 Judgment, Lv 80 Healing Wish | — |  |
| **Victini** | Lv 58 Psycho Boost, Lv 72 Double-Edge, Lv 75 Flare Blitz | — |  |
| **Snivy** | Lv 14 Leaf Tornado, Lv 20 DragonBreath, Lv 24 Giga Drain, Lv 40 Aura Sphere, Lv 42 Energy Ball | — |  |
| **Servine** | Lv 18 DragonBreath, Lv 28 Dragon Pulse, Lv 32 Giga Drain, Lv 40 Aura Sphere, Lv 42 Energy Ball, Lv 58 Draco Meteor | — |  |
| **Serperior** | Lv 22 DragonBreath, Lv 32 Glare, Lv 36 Dragon Pulse, Lv 44 Aura Sphere, Lv 46 Energy Ball, Lv 54 Leaf Storm, Lv 62 Draco Meteor | — |  |
| **Tepig** | Lv 12 Flame Wheel, Lv 12 Headbutt, Lv 20 Take Down, Lv 26 Bulk Up, Lv 44 Wild Charge | — |  |
| **Pignite** | Lv 12 Flame Wheel, Lv 12 Headbutt, Lv 13 Bulldoze, Lv 20 Drain Punch, Lv 26 Bulk Up, Lv 26 Flare Blitz, Lv 28 StompingTantrum, Lv 32 Earthquake, Lv 35 High Horsepower, Lv 44 Wild Charge | Lv 0 Arm Thrust, Lv 1 Tail Whip, Lv 1 Odor Sleuth, Lv 7 SmokeScreen |  |
| **Emboar** | Lv 12 Flame Wheel, Lv 16 Headbutt, Lv 17 Bulldoze, Lv 30 Bulk Up, Lv 30 StompingTantrum, Lv 36 Drain Punch, Lv 36 Earthquake, Lv 39 High Horsepower, Lv 40 Flare Blitz, Lv 44 Head Smash, Lv 48 Headlong Rush, Lv 48 Wild Charge, Lv 58 Rock Wrecker | Lv 1 Tail Whip, Lv 1 Arm Thrust, Lv 1 Odor Sleuth, Lv 13 Defense Curl, Lv 21 Low Sweep, Lv 23 Rollout, Lv 38 Assurance |  |
| **Oshawott** | Lv 14 Razor Shell, Lv 18 Aqua Jet, Lv 20 Night Slash, Lv 22 Aerial Ace, Lv 32 Aqua Cutter, Lv 38 Flip Turn, Lv 52 Crabhammer, Lv 54 Wave Crash, ~~Water Gun~~ *(removed)* | — |  |
| **Dewott** | Lv 17 Revenge, Lv 18 Razor Shell, Lv 24 Night Slash, Lv 26 Aura Sphere, Lv 30 Sacred Sword, Lv 36 Aqua Cutter, Lv 42 Flip Turn, Lv 56 Crabhammer, Lv 58 Superpower, Lv 58 Wave Crash | Lv 1 Tackle, Lv 1 Tail Whip, Lv 1 Focus Energy, Lv 1 Water Sport, Lv 44 Retaliate |  |
| **Samurott** | Lv 17 Revenge, Lv 26 Aura Sphere, Lv 28 Razor Shell, Lv 36 Aqua Cutter, Lv 36 Sacred Sword, Lv 42 Flip Turn, Lv 42 Night Slash, Lv 48 Swords Dance, Lv 56 Crabhammer, Lv 58 Superpower, Lv 58 Wave Crash | Lv 1 Tackle, Lv 1 Tail Whip, Lv 1 Water Sport, Lv 13 Focus Energy, Lv 49 Retaliate |  |
| **Samurott (F1)** | Lv 0 Aqua Jet, Lv 1 Water Gun, Lv 1 Water Sport, Lv 16 Razor Shell, Lv 20 Fury Cutter, Lv 22 Night Slash, Lv 24 Aura Sphere, Lv 28 Flip Turn, Lv 28 Sacred Sword, Lv 34 Aqua Cutter, Lv 35 Encore, Lv 40 Aqua Tail, Lv 42 Crabhammer, Lv 43 Retaliate, Lv 48 Superpower, Lv 48 Swords Dance, Lv 54 Wave Crash | Lv 1 Tackle, Lv 1 Megahorn, Lv 5 Tail Whip, Lv 13 Focus Energy | Packed-form evolution inheritance |
| **Patrat** | Lv 49 Double-Edge, Lv 54 Last Resort, ~~Slam~~ *(removed)* | — |  |
| **Watchog** | Lv 16 Spark, Lv 25 Hyper Fang, Lv 28 ThunderPunch, Lv 38 Wild Charge, Lv 48 Supercell Slam, Lv 53 Double-Edge, Lv 58 Last Resort | Lv 1 Confuse Ray, Lv 1 Rototiller |  |
| **Lillipup** | Lv 12 Headbutt, Lv 46 Double-Edge, Lv 54 Superpower | — |  |
| **Herdier** | Lv 12 Headbutt, Lv 46 Double-Edge, Lv 54 Superpower | — |  |
| **Stoutland** | Lv 12 Headbutt, Lv 50 Double-Edge, Lv 58 Superpower | — |  |
| **Purrloin** | Lv 11 Snarl, Lv 33 Foul Play, Lv 52 Knock Off, Lv 54 Night Daze | — |  |
| **Liepard** | Lv 11 Snarl, Lv 37 Foul Play, Lv 56 Knock Off, Lv 58 Night Daze | — |  |
| **Pansage** | Lv 32 Leech Seed, Lv 40 Knock Off, Lv 48 Power Whip | — |  |
| **Simisage** | Lv 14 Leech Seed, Lv 17 Bite, Lv 20 Seed Bomb, Lv 26 Acrobatics, Lv 38 Knock Off, Lv 41 Crunch, Lv 48 Power Whip, ~~Vine Whip~~ *(removed)* | — |  |
| **Pansear** | Lv 28 Scorching Sands, Lv 31 Hyper Voice, Lv 40 Nasty Plot, Lv 50 Fire Pledge, Lv 58 Overheat | — |  |
| **Simisear** | Lv 20 Flame Burst, Lv 26 Scorching Sands, Lv 31 Hyper Voice, Lv 34 Fire Blast, Lv 38 Nasty Plot, Lv 41 Crunch, Lv 50 Fire Pledge, Lv 58 Overheat | — |  |
| **Panpour** | Lv 28 Ice Beam, Lv 40 Nasty Plot, Lv 50 Water Pledge, Lv 58 Water Spout, ~~Water Gun~~ *(removed)* | — |  |
| **Simipour** | Lv 10 Water Pulse, Lv 20 Scald, Lv 26 Ice Beam, Lv 32 Brine, Lv 38 Nasty Plot, Lv 50 Water Pledge, Lv 58 Water Spout | — |  |
| **Munna** | Lv 12 Disarming Voice, Lv 24 Draining Kiss, Lv 34 Dazzling Gleam, Lv 40 Moonblast, Lv 50 Focus Blast | — |  |
| **Musharna** | Lv 1 Draining Kiss, Lv 7 Yawn, Lv 12 Disarming Voice, Lv 15 Moonlight, Lv 28 Dazzling Gleam, Lv 29 Dream Eater, Lv 29 Future Sight, Lv 40 Moonblast, Lv 50 Focus Blast | — |  |
| **Pidove** | Lv 54 Double-Edge, Lv 54 Superpower | — |  |
| **Tranquill** | Lv 54 Double-Edge, Lv 54 Superpower | — |  |
| **Unfezant** | Lv 58 Double-Edge, Lv 58 Superpower, ~~Wing Attack~~ *(removed)* | — |  |
| **Blitzle** | Lv 1 Temper Flare, Lv 12 Flame Charge, Lv 38 Blaze Kick, Lv 42 High Horsepower | — |  |
| **Zebstrika** | Lv 1 Temper Flare, Lv 27 Flame Charge, Lv 34 Wild Charge, Lv 40 Flare Blitz, Lv 42 Blaze Kick, Lv 46 High Horsepower, Lv 60 Volt Tackle, ~~Bolt Strike~~ *(removed)* | — |  |
| **Roggenrola** | Lv 12 Smack Down, Lv 22 Rock Slide | — |  |
| **Woobat** | Lv 40 Psychic Noise, Lv 49 Hurricane, Lv 58 Boomburst | — |  |
| **Swoobat** | Lv 40 Psychic Noise, Lv 49 Hurricane, Lv 58 Boomburst | — |  |
| **Drilbur** | Lv 13 Bulldoze, Lv 16 Rapid Spin, Lv 38 High Horsepower, Lv 42 Swords Dance, Lv 46 Head Smash | — |  |
| **Excadrill** | Lv 13 Bulldoze, Lv 38 Iron Head, Lv 42 High Horsepower, Lv 46 Head Smash, Lv 46 Swords Dance, Lv 58 Meteor Mash | — |  |
| **Audino** | Lv 25 Draining Kiss, Lv 38 Ice Beam, Lv 44 Moonblast, Lv 48 Thunderbolt | Lv 40 After You |  |
| **Timburr** | Lv 4 Low Sweep, Lv 12 Rock Smash, Lv 18 Drain Punch, Lv 54 Rock Wrecker, ~~Wake-Up Slap~~ *(removed)* | — |  |
| **Gurdurr** | Lv 4 Low Sweep, Lv 12 Rock Smash, Lv 22 Drain Punch, Lv 58 Rock Wrecker, ~~Wake-Up Slap~~ *(removed)* | — |  |
| **Conkeldurr** | Lv 4 Low Sweep, Lv 12 Rock Smash, Lv 33 Drain Punch, Lv 58 Rock Wrecker, ~~Wake-Up Slap~~ *(removed)* | — |  |
| **Tympole** | Lv 54 Boomburst | — |  |
| **Palpitoad** | Lv 21 Bulldoze, Lv 54 Boomburst, Lv 54 Earthquake | — |  |
| **Seismitoad** | Lv 25 Bulldoze, Lv 58 Boomburst, Lv 58 Earthquake | — |  |
| **Throh** | Lv 16 Bulldoze, Lv 28 Stomping Tantrum, Lv 42 Cross Chop, Lv 50 Earthquake, Lv 56 Headlong Rush | — |  |
| **Sawk** | Lv 16 Rock Tomb, Lv 24 Stealth Rock, Lv 29 Strength, Lv 30 Rock Slide, Lv 44 Stone Edge, Lv 50 Double-Edge, Lv 54 Last Resort | Lv 1 Leer, Lv 1 Focus Energy, Lv 29 Retaliate |  |
| **Sewaddle** | Lv 12 Fury Cutter, Lv 18 Razor Leaf, Lv 21 Skitter Smack, Lv 26 Leaf Blade, Lv 42 Silk Trap, Lv 54 Power Whip | — |  |
| **Swadloon** | Lv 12 Fury Cutter, Lv 22 Bug Bite, Lv 25 Skitter Smack, Lv 30 Leaf Blade, Lv 42 Silk Trap, Lv 58 Power Whip, ~~Protect~~ *(removed)*, ~~Seed Bomb~~ *(removed)* | — |  |
| **Leavanny** | Lv 12 Fury Cutter, Lv 25 Skitter Smack, Lv 36 Sticky Web, Lv 42 Silk Trap, Lv 58 Power Whip, ~~Victory Dance~~ *(removed)* | — |  |
| **Venipede** | Lv 12 Poison Fang, Lv 38 Mortal Spin, Lv 53 Outrage, ~~Detect~~ *(removed)*, ~~Cross Poison~~ *(removed)* | — |  |
| **Whirlipede** | Lv 12 Poison Fang, Lv 17 Bug Bite, Lv 38 Mortal Spin, Lv 57 Outrage, ~~Detect~~ *(removed)*, ~~Cross Poison~~ *(removed)* | — |  |
| **Scolipede** | Lv 12 Poison Fang, Lv 17 X-Scissor, Lv 38 Mortal Spin, Lv 57 Outrage, ~~Cross Poison~~ *(removed)* | Lv 1 Screech |  |
| **Cottonee** | Lv 16 Draining Kiss, Lv 45 Pollen Puff | — |  |
| **Whimsicott** | Lv 1 Fairy Wind, Lv 16 Draining Kiss, Lv 45 Pollen Puff | — |  |
| **Petilil** | Lv 1 Alluring Voice, Lv 14 Disarming Voice, Lv 24 Draining Kiss, Lv 32 Dazzling Gleam, Lv 42 Moonblast, Lv 53 SolarBeam | Lv 44 After You |  |
| **Lilligant** | Lv 1 Alluring Voice, Lv 10 Sleep Powder, Lv 14 Disarming Voice, Lv 24 Draining Kiss, Lv 30 Giga Drain, Lv 32 Dazzling Gleam, Lv 33 Energy Ball, Lv 36 Quiver Dance, Lv 42 Moonblast, Lv 46 Earth Power, Lv 53 SolarBeam, Lv 58 Focus Blast, ~~Synthesis~~ *(removed)* | Lv 1 PoisonPowder, Lv 1 Leafage, Lv 5 Magical Leaf, Lv 10 Teeter Dance |  |
| **Lilligant (F1)** | Lv 10 Sleep Powder, Lv 13 Mega Drain, Lv 14 Disarming Voice, Lv 17 Synthesis, Lv 33 Recover, Lv 35 Energy Ball | — |  |
| **Basculin** | Lv 45 Psychic Fangs, Lv 52 Dive, ~~Aqua Fang~~ *(removed)* | — |  |
| **Basculin (F1)** | Lv 12 Astonish, Lv 24 Hex, Lv 36 Shadow Ball, Lv 45 Psychic Fangs, Lv 48 Phantom Force, Lv 52 Dive, ~~Aqua Fang~~ *(removed)* | Lv 30 Scary Face | Water/Ghost Basculin STAB progression (Blue/White-Striped) |
| **Basculin (F2)** | Lv 12 Astonish, Lv 24 Hex, Lv 36 Shadow Ball, Lv 45 Psychic Fangs, Lv 48 Phantom Force, Lv 52 Dive | — | Water/Ghost Basculin STAB progression (Blue/White-Striped) |
| **Sandile** | Lv 52 Wicked Blow, Lv 54 Close Combat, Lv 54 Outrage, Lv 54 Sucker Punch | — |  |
| **Krokorok** | Lv 52 Wicked Blow, Lv 54 Close Combat, Lv 54 Outrage, Lv 54 Sucker Punch | — |  |
| **Krookodile** | Lv 52 Wicked Blow, Lv 58 Close Combat, Lv 58 Outrage, Lv 58 Sucker Punch | — |  |
| **Darumaka** | Lv 43 Zen Headbutt, Lv 46 High Horsepower | — |  |
| **Darmanitan** | Lv 47 Zen Headbutt, Lv 50 High Horsepower | — |  |
| **Darmanitan (F1)** | Lv 35 Psychic, ~~Temper Flare~~ *(removed)* | — | Zen Psychic STAB |
| **Darmanitan (F2)** | Lv 34 Belly Drum, Lv 38 Blizzard, Lv 42 Thrash, Lv 46 Superpower | — |  |
| **Maractus** | Lv 24 Scorching Sands, Lv 26 Uproar, Lv 38 Earth Power, Lv 40 Scald, Lv 58 Overheat | Lv 3 Sweet Scent, Lv 10 Pin Missile, Lv 18 Cotton Spore, Lv 57 After You |  |
| **Dwebble** | Lv 15 Skitter Smack, Lv 45 Stone Edge, Lv 49 Crabhammer | — |  |
| **Crustle** | Lv 19 Skitter Smack, Lv 49 Stone Edge, Lv 53 Crabhammer | — |  |
| **Scraggy** | Lv 1 Knock Off, Lv 29 Drain Punch, Lv 54 Rock Wrecker | — |  |
| **Scrafty** | Lv 1 Knock Off, Lv 33 Drain Punch, Lv 58 Rock Wrecker | — |  |
| **Sigilyph** | Lv 32 Dream Eater, Lv 58 Hurricane, Lv 58 Psycho Boost | — |  |
| **Yamask** | Lv 38 AncientPower, Lv 42 Body Press | — |  |
| **Yamask (F1)** | Lv 60 Poltergeist | Lv 28 Mean Look | Ensures wild Lv 62 Galarian Yamask arrives with a damaging STAB move |
| **Cofagrigus** | Lv 1 Mirror Shot, Lv 34 Flash Cannon, Lv 42 AncientPower, Lv 42 Iron Defense, Lv 46 Body Press | Lv 1 Disable, Lv 51 Mean Look |  |
| **Tirtouga** | Lv 12 Rock Throw, Lv 31 Razor Shell, Lv 45 Stone Edge, Lv 46 Head Smash, ~~Detect~~ *(removed)* | — |  |
| **Carracosta** | Lv 12 Rock Throw, Lv 35 Razor Shell, Lv 46 Head Smash, Lv 49 Stone Edge, ~~Detect~~ *(removed)* | — |  |
| **Archen** | Lv 49 Stone Edge, Lv 54 Drill Peck, Lv 54 Head Smash | — |  |
| **Archeops** | Lv 53 Stone Edge, Lv 58 Drill Peck, Lv 58 Head Smash | — |  |
| **Trubbish** | Lv 16 Acid Spray, Lv 26 Drain Punch | — |  |
| **Garbodor** | Lv 20 Acid Spray, Lv 30 Drain Punch, Lv 43 Hammer Arm | — |  |
| **Zorua** | Lv 13 Hex, Lv 31 Extrasensory | — |  |
| **Zoroark** | Lv 17 Hex, Lv 35 Extrasensory | — |  |
| **Minccino** | Lv 11 Headbutt, Lv 44 Tidy Up, ~~DoubleSlap~~ *(removed)* | — |  |
| **Cinccino** | Lv 11 Headbutt, Lv 13 Encore, Lv 29 Wake-Up Slap, Lv 35 Slam, Lv 43 Last Resort, Lv 44 Tidy Up | — |  |
| **Gothita** | Lv 12 Night Shade, Lv 20 Hex, Lv 29 Dream Eater, Lv 38 Nasty Plot, Lv 42 Aura Sphere, Lv 44 Destiny Bond, Lv 54 Psystrike | Lv 28 Flatter, Lv 46 Charm |  |
| **Gothorita** | Lv 12 Night Shade, Lv 20 Hex, Lv 29 Dream Eater, Lv 38 Nasty Plot, Lv 42 Aura Sphere, Lv 46 Destiny Bond, Lv 54 Psystrike | Lv 1 Play Nice, Lv 28 Flatter, Lv 50 Charm |  |
| **Gothitelle** | Lv 12 Night Shade, Lv 20 Hex, Lv 33 Dream Eater, Lv 42 Nasty Plot, Lv 46 Aura Sphere, Lv 49 Psychic Noise, Lv 50 Destiny Bond, Lv 58 Psystrike | Lv 1 Fake Tears, Lv 1 Tickle, Lv 1 Play Nice, Lv 28 Flatter, Lv 54 Charm |  |
| **Solosis** | Lv 17 Uproar, Lv 31 Shadow Ball, Lv 35 Tri Attack | — |  |
| **Duosion** | Lv 17 Uproar, Lv 31 Shadow Ball, Lv 35 Tri Attack | — |  |
| **Reuniclus** | Lv 21 Uproar, Lv 35 Shadow Ball, Lv 39 Tri Attack | — |  |
| **Ducklett** | Lv 1 Alluring Voice, Lv 13 Chilling Water, Lv 28 Scald, Lv 49 Ice Beam | — |  |
| **Swanna** | Lv 1 Alluring Voice, Lv 13 Chilling Water, Lv 32 Scald, Lv 38 Hurricane, Lv 44 Hydro Pump, Lv 48 Roost, Lv 53 Ice Beam | — |  |
| **Vanillite** | Lv 47 Tri Attack, Lv 54 Sludge Wave | — |  |
| **Vanillish** | Lv 47 Tri Attack, Lv 54 Sludge Wave | — |  |
| **Vanilluxe** | Lv 51 Tri Attack, Lv 58 Sludge Wave | — |  |
| **Deerling** | Lv 43 Solar Blade, Lv 46 Head Smash, Lv 51 Head Charge | — |  |
| **Sawsbuck** | Lv 46 Head Smash, Lv 47 Solar Blade, Lv 55 Head Charge | — |  |
| **Emolga** | Lv 12 Gust, Lv 44 Air Slash, Lv 58 Hurricane, Lv 58 Sky Attack, Lv 58 Thunder | — |  |
| **Karrablast** | Lv 24 Leech Life, Lv 48 Lunge, Lv 54 Megahorn | — |  |
| **Escavalier** | Lv 24 Leech Life, Lv 48 Lunge, Lv 54 Megahorn | — |  |
| **Foongus** | Lv 49 Foul Play, Lv 50 Spore, Lv 54 Gunk Shot | — |  |
| **Amoonguss** | Lv 19 Venoshock, Lv 53 Foul Play, Lv 54 Spore, Lv 58 Gunk Shot | — |  |
| **Frillish** | Lv 8 Chilling Water, Lv 12 Ominous Wind, Lv 36 Muddy Water, Lv 52 Shadow Ball | — |  |
| **Jellicent** | Lv 8 Chilling Water, Lv 40 Muddy Water, Lv 56 Shadow Ball | — |  |
| **Alomomola** | Lv 25 Waterfall, Lv 58 Wave Crash | — |  |
| **Joltik** | Lv 38 Bug Buzz, Lv 40 Silk Trap, Lv 40 Thunder, Lv 41 Volt Switch, Lv 44 Sludge Bomb | — |  |
| **Galvantula** | Lv 40 Silk Trap, Lv 42 Bug Buzz, Lv 44 Thunder, Lv 45 Volt Switch, Lv 48 Sludge Bomb | Lv 1 String Shot, Lv 7 Screech |  |
| **Ferroseed** | Lv 12 Razor Leaf, Lv 22 Leech Seed, Lv 31 Seed Bomb, Lv 36 Stealth Rock, Lv 50 Snap Trap | — |  |
| **Ferrothorn** | Lv 12 Razor Leaf, Lv 26 Leech Seed, Lv 35 Seed Bomb, Lv 40 Stealth Rock, Lv 54 Snap Trap | — |  |
| **Klink** | Lv 12 Spark, Lv 26 Iron Head, Lv 28 Wild Charge, Lv 39 Discharge | — |  |
| **Klang** | Lv 12 Spark, Lv 26 Iron Head, Lv 30 Wild Charge, Lv 41 Discharge | — |  |
| **Klinklang** | Lv 16 Spark, Lv 30 Iron Head, Lv 40 Wild Charge, Lv 41 Discharge | — |  |
| **Tynamo** | Lv 1 Water Gun, Lv 12 Water Pulse, Lv 20 Aqua Jet | — |  |
| **Eelektrik** | Lv 1 Water Gun, Lv 1 Water Pulse, Lv 10 Bite, Lv 18 Thunder Fang, Lv 20 Aqua Jet, Lv 24 Flip Turn, Lv 34 Scald, Lv 38 Liquidation, Lv 42 Giga Drain, Lv 47 Dive, Lv 50 Hydro Pump | Lv 9 Bind, Lv 49 Acid Spray, Lv 64 Gastro Acid |  |
| **Eelektross** | Lv 0 Crunch, Lv 1 Flip Turn, Lv 1 Spark, Lv 1 Water Gun, Lv 1 Water Pulse, Lv 10 Bite, Lv 16 Thunder Fang, Lv 19 Acid Spray, Lv 20 Aqua Jet, Lv 34 Scald, Lv 36 Liquidation, Lv 42 Giga Drain, Lv 47 Dive, Lv 50 Hydro Pump, Lv 58 Close Combat | Lv 1 Headbutt, Lv 1 Acid, Lv 1 Crush Claw, Lv 1 Gastro Acid, Lv 1 Discharge, Lv 32 Drain Punch |  |
| **Elgyem** | Lv 12 Psybeam, Lv 31 Psyshock, Lv 32 Simple Beam, Lv 46 Psychic Noise, Lv 54 Psycho Boost | — |  |
| **Beheeyem** | Lv 35 Psyshock, Lv 36 Simple Beam, Lv 50 Psychic Noise, Lv 58 Psycho Boost | — |  |
| **Litwick** | Lv 32 Mystical Fire, Lv 34 Fiery Dance, Lv 40 Earth Power, Lv 44 Energy Ball | — |  |
| **Lampent** | Lv 36 Mystical Fire, Lv 38 Fiery Dance, Lv 44 Earth Power, Lv 48 Energy Ball | — |  |
| **Chandelure** | Lv 14 Will-O-Wisp, Lv 36 Mystical Fire, Lv 38 Fiery Dance, Lv 44 Earth Power, Lv 48 Energy Ball, Lv 50 Inferno | — |  |
| **Axew** | Lv 54 Close Combat, Lv 54 Dragon Rush | — |  |
| **Fraxure** | Lv 20 Smart Strike, Lv 34 Iron Head, Lv 44 Heavy Slam, Lv 45 Iron Tail, Lv 54 Close Combat, Lv 54 Dragon Rush | — |  |
| **Haxorus** | Lv 24 Smart Strike, Lv 38 Iron Head, Lv 48 Heavy Slam, Lv 49 Iron Tail, Lv 58 Close Combat, Lv 58 Dragon Rush | Lv 16 Scary Face |  |
| **Cubchoo** | Lv 12 Rock Smash, Lv 16 Focus Punch, Lv 26 Brick Break, Lv 34 Cross Chop, Lv 38 Close Combat, Lv 42 Ice Shard | Lv 12 Play Nice, Lv 29 Charm |  |
| **Beartic** | Lv 16 Rock Smash, Lv 20 Focus Punch, Lv 37 Brick Break, Lv 38 Cross Chop, Lv 42 Close Combat, Lv 46 Ice Shard, Lv 58 Play Rough | Lv 1 Growl, Lv 12 Play Nice, Lv 29 Swagger |  |
| **Cryogonal** | Lv 31 Dazzling Gleam, Lv 32 Flash Cannon, Lv 38 Freeze-Dry, Lv 44 Recover | Lv 41 Confuse Ray |  |
| **Shelmet** | Lv 12 Acid Spray, Lv 20 Signal Beam, Lv 24 Dark Pulse, Lv 24 Venoshock, Lv 40 Energy Ball, Lv 40 Muddy Water, Lv 42 Sludge Bomb, Lv 46 Focus Blast | — |  |
| **Accelgor** | Lv 12 Acid Spray, Lv 20 Signal Beam, Lv 24 Venoshock, Lv 34 Dark Pulse, Lv 38 Bug Buzz, Lv 40 Energy Ball, Lv 40 Muddy Water, Lv 42 Sludge Bomb, Lv 46 Focus Blast | Lv 1 Power Swap, Lv 20 Mega Drain, Lv 28 Me First |  |
| **Mienfoo** | Lv 44 Iron Tail, Lv 54 Superpower | — |  |
| **Mienshao** | Lv 48 Iron Tail, Lv 58 Superpower | — |  |
| **Druddigon** | Lv 12 Twister, Lv 48 Dragon Rush, Lv 50 Aqua Tail, Lv 50 Iron Tail | — |  |
| **Golett** | Lv 24 ThunderPunch, Lv 42 Stone Edge, Lv 50 Meteor Mash | — |  |
| **Golurk** | Lv 28 ThunderPunch, Lv 46 Stone Edge, Lv 54 Meteor Mash, ~~StompingTantrum~~ *(removed)* | — |  |
| **Pawniard** | Lv 12 Assurance, Lv 12 Metal Claw, Lv 42 Iron Defense, Lv 44 Night Slash, Lv 46 Sucker Punch | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Bisharp** | Lv 12 Assurance, Lv 46 Night Slash, Lv 49 Sucker Punch | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Bouffalant** | Lv 24 Bulldoze, Lv 28 Take Down, Lv 48 Earthquake, Lv 51 High Horsepower, ~~Double-Edge~~ *(removed)* | — |  |
| **Rufflet** | Lv 28 Aerial Ace, Lv 42 Crush Claw, Lv 48 Double-Edge | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Braviary** | Lv 28 Aerial Ace | — |  |
| **Braviary (F1)** | Lv 53 Whirlwind, Lv 59 Brave Bird | — |  |
| **Vullaby** | Lv 12 Pursuit, Lv 28 Foul Play, Lv 42 Bonemerang, Lv 48 Knock Off, Lv 50 Sky Attack | — |  |
| **Mandibuzz** | Lv 12 Pursuit, Lv 32 Foul Play, Lv 42 Bonemerang, Lv 52 Knock Off, Lv 54 Sky Attack | — |  |
| **Heatmor** | Lv 26 Flash Cannon, Lv 36 Iron Head, Lv 41 Cross Chop, Lv 44 Iron Tail, Lv 46 Heavy Slam, Lv 58 Overheat | Lv 56 Stockpile, Lv 56 Swallow |  |
| **Durant** | Lv 23 Skitter Smack, Lv 40 First Impression, Lv 53 Lunge, Lv 58 Superpower | — |  |
| **Deino** | Lv 54 Draco Meteor, Lv 54 Night Daze | — |  |
| **Zweilous** | Lv 54 Draco Meteor, Lv 54 Night Daze | — |  |
| **Hydreigon** | Lv 58 Draco Meteor, Lv 58 Night Daze | — |  |
| **Larvesta** | Lv 12 Bug Bite, Lv 24 Flame Burst, Lv 44 Mystical Fire, Lv 54 Searing Shot | — |  |
| **Volcarona** | Lv 12 Bug Bite, Lv 28 Flame Burst, Lv 48 Mystical Fire, Lv 58 Searing Shot | — |  |
| **Cobalion** | Lv 7 Low Sweep | — |  |
| **Terrakion** | Lv 7 Low Sweep, Lv 45 Accelerock | — |  |
| **Virizion** | Lv 7 Low Sweep | — |  |
| **Thundurus** | Lv 12 Gust, Lv 44 Air Slash, Lv 52 Thunderclap | — |  |
| **Reshiram** | Lv 12 DragonBreath, Lv 12 Ember, Lv 22 Flamethrower, Lv 50 Heat Wave, Lv 58 Fire Blast, Lv 62 Blue Flare | — |  |
| **Zekrom** | Lv 12 Spark, Lv 12 Twister, Lv 36 Slash, Lv 62 Bolt Strike, Lv 68 Wild Charge | — |  |
| **Landorus** | Lv 16 Air Cutter, Lv 44 Acrobatics, ~~Rock Throw~~ *(removed)* | — |  |
| **Landorus (F1)** | ~~Rock Throw~~ *(removed)* | — |  |
| **Kyurem** | Lv 12 Twister, Lv 44 Dragon Claw | — |  |
| **Genesect** | Lv 40 Signal Beam, Lv 44 Iron Head, Lv 55 Bug Buzz, Lv 74 Steel Beam | Lv 11 Lock-On |  |
| **Froakie** | Lv 32 Flip Turn, Lv 40 Scald, Lv 44 Ice Beam, Lv 48 Gunk Shot | — |  |
| **Frogadier** | Lv 32 Flip Turn, Lv 40 Scald, Lv 44 Ice Beam, Lv 48 Gunk Shot | — |  |
| **Greninja** | Lv 36 Flip Turn, Lv 42 Dark Pulse, Lv 44 Scald, Lv 48 Ice Beam, Lv 52 Gunk Shot | Lv 42 Substitute |  |
| **Fletchling** | Lv 1 Peck | — |  |
| **Fletchinder** | Lv 0 Flame Charge, Lv 19 Incinerate | — | Evolution-learned Fire STAB (Lv 0 trigger, guaranteed from every enc_1/enc_128 catch level) |
| **Talonflame** | Lv 0 Flame Charge | — | Evolution-learned Fire STAB parity with Fletchinder |
| **Flabébé** | Lv 24 Dazzling Gleam, Lv 26 Draining Kiss, Lv 30 Giga Drain, Lv 34 Psychic, Lv 34 Synthesis, Lv 36 Energy Ball, Lv 40 Calm Mind, Lv 42 Shadow Ball | — |  |
| **Flabébé (F1)** | Lv 22 Dazzling Gleam, Lv 26 Draining Kiss, Lv 32 Giga Drain, Lv 34 Psychic, Lv 36 Synthesis, Lv 38 Energy Ball, Lv 40 Calm Mind, Lv 42 Shadow Ball, Lv 54 SolarBeam | — |  |
| **Flabébé (F2)** | Lv 22 Dazzling Gleam, Lv 26 Draining Kiss, Lv 32 Giga Drain, Lv 34 Psychic, Lv 36 Synthesis, Lv 38 Energy Ball, Lv 40 Calm Mind, Lv 42 Shadow Ball, Lv 54 SolarBeam | — |  |
| **Flabébé (F3)** | Lv 22 Dazzling Gleam, Lv 26 Draining Kiss, Lv 32 Giga Drain, Lv 34 Psychic, Lv 36 Synthesis, Lv 38 Energy Ball, Lv 40 Calm Mind, Lv 42 Shadow Ball, Lv 54 SolarBeam | — |  |
| **Flabébé (F4)** | Lv 22 Dazzling Gleam, Lv 26 Draining Kiss, Lv 32 Giga Drain, Lv 34 Psychic, Lv 36 Synthesis, Lv 38 Energy Ball, Lv 40 Calm Mind, Lv 42 Shadow Ball, Lv 54 SolarBeam | — |  |
| **Floette** | Lv 16 Magical Leaf, Lv 26 Wish, Lv 28 Dazzling Gleam, Lv 34 Giga Drain, Lv 38 Psychic, Lv 38 Synthesis, Lv 40 Energy Ball, Lv 42 Calm Mind, Lv 46 Shadow Ball, Lv 48 Moonblast | — |  |
| **Floette (F1)** | Lv 26 Dazzling Gleam, Lv 30 Draining Kiss, Lv 36 Giga Drain, Lv 38 Psychic, Lv 40 Synthesis, Lv 42 Energy Ball, Lv 44 Calm Mind, Lv 46 Shadow Ball, Lv 58 SolarBeam | — |  |
| **Floette (F2)** | Lv 26 Dazzling Gleam, Lv 30 Draining Kiss, Lv 36 Giga Drain, Lv 38 Psychic, Lv 40 Synthesis, Lv 42 Energy Ball, Lv 44 Calm Mind, Lv 46 Shadow Ball, Lv 58 SolarBeam | — |  |
| **Floette (F3)** | Lv 26 Dazzling Gleam, Lv 30 Draining Kiss, Lv 36 Giga Drain, Lv 38 Psychic, Lv 40 Synthesis, Lv 42 Energy Ball, Lv 44 Calm Mind, Lv 46 Shadow Ball, Lv 58 SolarBeam | — |  |
| **Floette (F4)** | Lv 26 Dazzling Gleam, Lv 30 Draining Kiss, Lv 36 Giga Drain, Lv 38 Psychic, Lv 40 Synthesis, Lv 42 Energy Ball, Lv 44 Calm Mind, Lv 46 Shadow Ball, Lv 58 SolarBeam | — |  |
| **Florges** | Lv 0 Draining Kiss, Lv 14 Magical Leaf, Lv 20 Wish, Lv 24 Dazzling Gleam, Lv 28 Aromatherapy, Lv 31 Petal Blizzard, Lv 34 Giga Drain, Lv 36 Psychic, Lv 38 Synthesis, Lv 40 Energy Ball, Lv 42 Calm Mind, Lv 44 Moonblast, Lv 44 Shadow Ball, Lv 49 Petal Dance, Lv 56 SolarBeam | — |  |
| **Florges (F1)** | Lv 24 Dazzling Gleam, Lv 28 Draining Kiss, Lv 34 Giga Drain, Lv 36 Psychic, Lv 38 Synthesis, Lv 40 Energy Ball, Lv 42 Calm Mind, Lv 44 Shadow Ball, Lv 56 SolarBeam | — |  |
| **Florges (F2)** | Lv 24 Dazzling Gleam, Lv 28 Draining Kiss, Lv 34 Giga Drain, Lv 36 Psychic, Lv 38 Synthesis, Lv 40 Energy Ball, Lv 42 Calm Mind, Lv 44 Shadow Ball, Lv 56 SolarBeam | — |  |
| **Florges (F3)** | Lv 24 Dazzling Gleam, Lv 28 Draining Kiss, Lv 34 Giga Drain, Lv 36 Psychic, Lv 38 Synthesis, Lv 40 Energy Ball, Lv 42 Calm Mind, Lv 44 Shadow Ball, Lv 56 SolarBeam | — |  |
| **Florges (F4)** | Lv 24 Dazzling Gleam, Lv 28 Draining Kiss, Lv 34 Giga Drain, Lv 36 Psychic, Lv 38 Synthesis, Lv 40 Energy Ball, Lv 42 Calm Mind, Lv 44 Shadow Ball, Lv 56 SolarBeam | — |  |
| **Pancham** | Lv 50 Wicked Blow | — |  |
| **Pangoro** | Lv 50 Wicked Blow | — |  |
| **Rockruff** | Lv 35 Crunch, Lv 43 Stone Edge, Lv 50 Thrash, Lv 58 Head Smash | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Lycanroc** | Lv 54 Thrash, Lv 58 Head Smash | — |  |
| **Lycanroc (F1)** | Lv 32 Throat Chop, Lv 36 Thrash, Lv 46 Knock Off, ~~PrecipiceBlades~~ *(removed)* | Lv 65 Sing | Packed-form evolution inheritance |
| **Lycanroc (F2)** | ~~Take Down~~ *(removed)* | — |  |
| **Nymble** | Lv 30 Sucker Punch, Lv 36 First Impression | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Lokix** | Lv 44 Night Slash | — |  |
| **Pawmo** | Lv 12 Mach Punch, Lv 22 ThunderPunch | — |  |
| **Pawmot** | Lv 12 Mach Punch | — |  |
| **Skrelp** | Lv 34 Flip Turn | — |  |
| **Dragalge** | Lv 38 Flip Turn, Lv 44 Sludge Bomb, Lv 48 Draco Meteor | — |  |
| **Golisopod** | Lv 36 Flip Turn, Lv 36 Leech Life, Lv 40 First Impression, Lv 42 Sucker Punch, Lv 44 Liquidation, Lv 48 Close Combat | — |  |
| **Chewtle** | Lv 50 Wave Crash | — |  |
| **Drednaw** | Lv 22 Brick Break, Lv 34 Superpower, Lv 44 Close Combat, Lv 54 Wave Crash, ~~Rock Throw~~ *(removed)* | — |  |
| **Arrokuda** | Lv 44 Wave Crash, ~~Laser Focus~~ *(removed)* | — |  |
| **Barraskewda** | Lv 48 Wave Crash, ~~Laser Focus~~ *(removed)* | — |  |
| **Bellibolt** | Lv 52 Parabolic Charge | — | Stone/Item evolution learnset acceleration (no penalty) |
| **Wiglett** | Lv 10 Water Shuriken, Lv 22 Rock Blast, Lv 34 Triple Dive | — |  |
| **Wugtrio** | Lv 14 Water Shuriken, Lv 26 Rock Blast, Lv 38 Triple Dive | — |  |
| **Skiddo** | Lv 12 Bulldoze | — |  |
| **Rookidee** | Lv 11 Taunt, Lv 34 Body Press, Lv 40 Roost, Lv 44 Defog, Lv 46 U-turn | — |  |
| **Corvisquire** | Lv 34 Body Press, Lv 40 Roost, Lv 44 Defog, Lv 46 U-turn | — |  |
| **Corviknight** | Lv 38 Body Press, Lv 44 Iron Head, Lv 44 Roost, Lv 48 Defog, Lv 50 U-turn | — |  |
| **Lechonk** | Lv 26 Body Slam, Lv 30 High Horsepower, Lv 36 Slack Off, Lv 40 Earthquake, Lv 44 Play Rough | — |  |
| **Oinkologne** | Lv 30 Body Slam, Lv 34 High Horsepower, Lv 40 Slack Off, Lv 44 Earthquake, Lv 48 Play Rough | — |  |
| **Tarountula** | Lv 10 Poison Sting, Lv 18 Venoshock, Lv 28 Cross Poison | — |  |
| **Spidops** | Lv 10 Poison Sting, Lv 18 Venoshock, Lv 28 Cross Poison, Lv 40 Gunk Shot | Lv 1 Arm Thrust, Lv 1 Gastro Acid, Lv 15 Block |  |
| **Fidough** | Lv 12 Disarming Voice, Lv 24 Fire Fang, Lv 32 Flare Blitz, Lv 40 Body Press | — |  |
| **Dachsbun** | Lv 12 Disarming Voice, Lv 28 Fire Fang, Lv 36 Flare Blitz, Lv 40 Play Rough, Lv 44 Body Press | — |  |
| **Dhelmise** | Lv 36 Liquidation, Lv 45 Slam | — |  |
| **Wooloo** | Lv 13 Double Kick | — |  |
| **Yamper** | Lv 14 Spark, Lv 26 Wild Charge, Lv 46 Supercell Slam | — |  |
| **Boltund** | Lv 16 DisarmingVoice, Lv 32 Play Rough, Lv 50 Supercell Slam | — |  |
| **Spritzee** | Lv 12 Confusion, Lv 34 Psyshock, Lv 40 Trick Room, Lv 46 Lovely Kiss | — |  |
| **Aromatisse** | Lv 9 Draining Kiss, Lv 12 Confusion, Lv 34 Psyshock, Lv 36 Calm Mind, Lv 38 Psychic, Lv 40 Trick Room, Lv 42 Moonblast, Lv 46 Lovely Kiss, Lv 48 Disarming Voice, ~~Flail~~ *(removed)* | — |  |
| **Yungoos** | Lv 44 Jaw Lock | — |  |
| **Gumshoos** | Lv 28 Sucker Punch, Lv 38 Throat Chop, Lv 46 Jaw Lock | — |  |
| **Pyukumuku** | Lv 12 Clear Smog, Lv 15 Selfdestruct, Lv 20 Mirror Coat, Lv 24 Endure, Lv 28 Endeavor, Lv 28 Poison Jab, Lv 32 Metal Burst, Lv 38 Destiny Bond, Lv 38 Liquidation, Lv 43 Healing Wish, Lv 46 Final Gambit, Lv 52 Explosion, ~~Water Sport~~ *(removed)*, ~~Mud Sport~~ *(removed)*, ~~Harden~~ *(removed)*, ~~Bide~~ *(removed)* | Lv 16 Stockpile, Lv 22 Swallow, Lv 25 Refresh |  |
| **Varoom** | Lv 18 Iron Head | — |  |
| **Revavroom** | Lv 22 Iron Head | — |  |
| **Swirlix** | Lv 18 Headbutt, Lv 24 Play Rough, Lv 28 Zen Headbutt | — |  |
| **Slurpuff** | Lv 18 Headbutt, Lv 24 Play Rough, Lv 28 Zen Headbutt | — |  |
| **Carkol** | Lv 40 Flamethrower | — |  |
| **Coalossal** | Lv 24 Mirror Shot, Lv 34 Flash Cannon, Lv 40 Heavy Slam, Lv 44 Flamethrower | — |  |
| **Dedenne** | Lv 12 Disarming Voice | — |  |
| **Toucannon** | Lv 18 Flame Charge, Lv 34 Heat Wave, Lv 48 Flare Blitz, Lv 54 Overheat | — |  |
| **Grubbin** | Lv 36 Energy Ball | — |  |
| **Charjabug** | Lv 34 Volt Switch, Lv 40 Energy Ball | — |  |
| **Vikavolt** | Lv 0 Charge, Lv 1 Bug Bite, Lv 34 Volt Switch, Lv 40 Energy Ball, Lv 46 Roost, Lv 50 Quiver Dance | — |  |
| **Snom** | Lv 36 Freeze-Dry | — |  |
| **Frosmoth** | Lv 38 Freeze-Dry | — |  |
| **Litleo** | Lv 24 Flame Burst | — |  |
| **Helioptile** | Lv 36 Surf, Lv 44 Focus Blast | — | Stone-evo family sync (pre-evo learns 2 levels later) |
| **Heliolisk** | Lv 20 Bulldoze, Lv 20 Razor Wind, Lv 22 Volt Switch, Lv 23 Parabolic Charge, Lv 34 Surf, Lv 42 Focus Blast | — | Stone/Item evolution full learnset progression (no dead learnset) |
| **Maushold** | Lv 48 Population Bomb | — |  |
| **Stufful** | Lv 12 Mach Punch | — |  |
| **Bewear** | Lv 12 Mach Punch | — |  |
| **Chespin** | Lv 44 Synthesis | — |  |
| **Quilladin** | Lv 44 Synthesis | — |  |
| **Chesnaught** | Lv 36 Drain Punch, Lv 44 Body Press, Lv 48 Synthesis | Lv 1 Growl |  |
| **Fennekin** | Lv 32 Mystical Fire, Lv 34 Dazzling Gleam, Lv 34 Nasty Plot, Lv 42 Focus Blast, Lv 42 Scorching Sands | — |  |
| **Braixen** | Lv 32 Mystical Fire, Lv 34 Dazzling Gleam, Lv 34 Nasty Plot, Lv 42 Focus Blast, Lv 42 Scorching Sands | — |  |
| **Delphox** | Lv 36 Mystical Fire, Lv 38 Dazzling Gleam, Lv 38 Nasty Plot, Lv 46 Focus Blast, Lv 46 Scorching Sands | Lv 28 Lucky Chant |  |
| **Klawf** | ~~Protect~~ *(removed)* | — |  |
| **Comfey** | ~~Bind~~ *(removed)* | — |  |
| **Mareanie** | Lv 12 Aqua Jet, Lv 40 Waterfall | — |  |
| **Toxapex** | Lv 12 Aqua Jet, Lv 44 Waterfall | — |  |
| **Clobbopus** | Lv 12 Aqua Jet, Lv 14 Mach Punch, Lv 24 Drain Punch, Lv 32 Ice Punch, Lv 34 Liquidation | — |  |
| **Grapploct** | Lv 32 Ice Punch, Lv 34 Liquidation, Lv 38 Aqua Jet, Lv 42 Drain Punch, Lv 46 Mach Punch | Lv 1 Leer |  |
| **Cufant** | Lv 18 Iron Head | — |  |
| **Copperajah** | Lv 22 Iron Head | — |  |
| **Toxel** | Lv 12 Shock Wave | — |  |
| **Armarouge** | Lv 36 Aura Sphere, Lv 40 Psychic, Lv 42 Armor Cannon, Lv 42 Dark Pulse, Lv 44 Dragon Pulse, Lv 48 Energy Ball, Lv 52 Calm Mind | Lv 1 Leer, Lv 8 SmokeScreen |  |
| **Ceruledge** | Lv 36 Psycho Cut, Lv 36 Shadow Sneak, Lv 38 Night Slash, Lv 42 Bitter Blade, Lv 42 Sacred Sword, Lv 44 Poltergeist, Lv 48 Close Combat, Lv 48 Solar Blade | Lv 1 Leer, Lv 8 SmokeScreen |  |
| **Tinkatink** | Lv 36 Encore, Lv 41 Swords Dance, Lv 42 Stealth Rock, Lv 47 Knock Off | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Tinkatuff** | Lv 36 Encore, Lv 42 Stealth Rock, Lv 46 Swords Dance | — |  |
| **Tinkaton** | Lv 34 Knock Off, Lv 40 Encore, Lv 46 Stealth Rock, Lv 50 Swords Dance | — |  |
| **Overqwil** | Lv 12 Poison Jab, ~~Mortal Spin~~ *(removed)* | — |  |
| **Fomantis** | Lv 16 Bug Bite, Lv 26 Lunge, Lv 34 X-Scissor, Lv 42 Superpower, Lv 46 First Impression | — |  |
| **Lurantis** | Lv 16 Bug Bite, Lv 26 Lunge, Lv 34 X-Scissor, Lv 38 Leaf Blade, Lv 42 Superpower, Lv 46 First Impression | — |  |
| **Hatenna** | Lv 26 Dazzling Gleam, Lv 32 Psychic | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Hattrem** | Lv 33 Psychic, Lv 36 Healing Wish | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Noibat** | Lv 14 Ominous Wind, Lv 40 Flamethrower, Lv 44 Boomburst, Lv 44 Nasty Plot | — |  |
| **Noivern** | Lv 18 Ominous Wind, Lv 36 Air Slash, Lv 40 Roost, Lv 42 Dragon Pulse, Lv 44 Flamethrower, Lv 48 Boomburst, Lv 48 Nasty Plot | — |  |
| **Sizzlipede** | Lv 25 Fire Fang | — |  |
| **Centiskorch** | Lv 28 Fire Fang | — |  |
| **Klefki** | Lv 12 Mirror Shot, Lv 44 Flash Cannon | — |  |
| **Togedemaru** | Lv 22 Iron Head | — |  |
| **Sneasler** | ~~Cross Poison~~ *(removed)* | — |  |
| **Impidimp** | Lv 12 Disarming Voice | — |  |
| **Morgrem** | Lv 12 Disarming Voice | — |  |
| **Grimmsnarl** | Lv 12 Disarming Voice | — |  |
| **Bombirdier** | Lv 44 Acrobatics, Lv 44 Night Slash | — |  |
| **Clauncher** | Lv 16 Silver Wind, Lv 50 Origin Pulse, Lv 52 Flash Cannon | — |  |
| **Clawitzer** | Lv 20 Silver Wind, Lv 50 Origin Pulse, Lv 56 Flash Cannon | — |  |
| **Falinks** | Lv 18 Aerial Ace, Lv 32 Iron Head, Lv 38 Smart Strike, Lv 42 Sacred Sword, ~~Detect~~ *(removed)* | — |  |
| **Cramorant** | Lv 14 Water Pulse, Lv 18 Air Cutter, Lv 32 Air Slash, Lv 38 Surf, Lv 52 Hurricane, ~~Pluck~~ *(removed)*, ~~Drill Peck~~ *(removed)*, ~~Brave Bird~~ *(removed)*, ~~Thrash~~ *(removed)*, ~~Fury Attack~~ *(removed)* | — |  |
| **Pincurchin** | Lv 14 Acid Spray, Lv 16 Shock Wave, Lv 24 Venoshock, Lv 30 Parabolic Charge, Lv 34 Sludge Bomb, Lv 38 Discharge, Lv 40 Toxic Spikes, ~~Spark~~ *(removed)*, ~~Poison Jab~~ *(removed)*, ~~Zing Zap~~ *(removed)* | — |  |
| **Espurr** | Lv 27 Shadow Ball, Lv 31 Extrasensory, Lv 41 Signal Beam, Lv 46 Future Sight | — |  |
| **Meowstic** | Lv 31 Shadow Ball, Lv 35 Extrasensory, Lv 45 Signal Beam, Lv 50 Future Sight | Lv 15 Charm |  |
| **Morelull** | Lv 11 Mega Drain | — |  |
| **Shiinotic** | Lv 24 Draining Kiss, Lv 30 Giga Drain, Lv 36 Moonblast, Lv 42 Spore | — |  |
| **Mimikyu** | Lv 12 Disarming Voice | — |  |
| **Goomy** | Lv 1 Flash Cannon, Lv 12 DragonBreath, Lv 48 Recover, Lv 52 Sludge Bomb | — |  |
| **Sliggoo** | Lv 1 Flash Cannon, Lv 48 Recover, Lv 52 Sludge Bomb | — |  |
| **Sliggoo (F1)** | Lv 9 Protect, Lv 10 DragonBreath, Lv 25 Rain Dance, Lv 38 Recover, Lv 40 Dragon Pulse, Lv 41 Curse, ~~Acid Armor~~ *(removed)* | — | Packed-form evolution inheritance |
| **Goodra** | Lv 1 Flash Cannon, Lv 42 Scald, Lv 48 Hydro Pump, Lv 48 Recover, Lv 52 Flip Turn, Lv 52 Sludge Bomb | Lv 32 Body Slam |  |
| **Goodra (F1)** | Lv 38 Recover | — | Packed-form evolution inheritance |
| **Indeedee** | Lv 12 Swift, Lv 34 Mystical Fire, Lv 38 Expanding Force, Lv 42 Dazzling Gleam | — |  |
| **Orthworm** | Lv 22 Iron Head | — |  |
| **Carbink** | Lv 12 Disarming Voice | — |  |
| **Spewpa** | ~~Detect~~ *(removed)* | — |  |
| **Dottler** | Lv 32 Psychic, Lv 38 Calm Mind | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Morpeko** | Lv 12 Bite, Lv 48 Aura Wheel, ~~Leer~~ *(removed)* | — |  |
| **Morpeko (F1)** | ~~Leer~~ *(removed)* | — |  |
| **Flittle** | Lv 38 Dazzling Gleam, Lv 43 Psychic | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Tyrunt** | Lv 12 Twister | — |  |
| **Tyrantrum** | Lv 12 Twister, Lv 48 Head Smash | — |  |
| **Polteageist** | ~~Detect~~ *(removed)* | — |  |
| **Bounsweet** | Lv 10 Take Down | — |  |
| **Steenee** | Lv 14 Take Down, Lv 24 Jump Kick, Lv 34 High Jump Kick, Lv 38 Trop Kick | — |  |
| **Tsareena** | Lv 14 Take Down, Lv 24 Jump Kick, Lv 32 High Jump Kick, Lv 38 Trop Kick, Lv 42 Close Combat | — |  |
| **Honedge** | Lv 12 Shadow Sneak, Lv 12 Smart Strike, Lv 22 Metal Sound, Lv 30 Gyro Ball, Lv 36 Flash Cannon, Lv 36 Poltergeist, Lv 40 Close Combat, Lv 44 Destiny Bond | — |  |
| **Doublade** | Lv 16 Smart Strike, Lv 18 Shadow Sneak, Lv 24 Metal Sound, Lv 28 Swords Dance, Lv 32 Gyro Ball, Lv 36 Iron Head, Lv 40 Flash Cannon, Lv 40 Poltergeist, Lv 44 Close Combat, Lv 44 Sacred Sword, Lv 46 Destiny Bond | — |  |
| **Aegislash** | Lv 0 Smart Strike, Lv 8 Metal Sound, Lv 20 Slash, Lv 24 Autotomize, Lv 24 Retaliate, Lv 26 Swords Dance, Lv 30 Gyro Ball, Lv 36 Shadow Sneak, Lv 38 Flash Cannon, Lv 40 Poltergeist, Lv 43 Iron Head, Lv 44 Close Combat, Lv 44 Destiny Bond, Lv 48 Head Smash, Lv 49 Sacred Sword | Lv 1 Double Hit |  |
| **Gimmighoul** | Lv 42 Nasty Plot, Lv 46 Recover, Lv 50 Focus Blast | — |  |
| **Gholdengo** | Lv 42 Nasty Plot, Lv 46 Recover, Lv 50 Focus Blast, Lv 50 Make It Rain | — |  |
| **Crabominable** | Lv 13 BubbleBeam, Lv 37 Crabhammer, ~~Gigaton Hammer~~ *(removed)* | — |  |
| **Scorbunny** | Lv 38 U-turn, Lv 44 High Jump Kick, Lv 48 Flare Blitz | — |  |
| **Raboot** | Lv 38 U-turn, Lv 44 High Jump Kick, Lv 52 Flare Blitz | — |  |
| **Cinderace** | Lv 36 Pyro Ball, Lv 42 U-turn, Lv 48 High Jump Kick, Lv 52 Sucker Punch, Lv 56 Flare Blitz | — |  |
| **Furfrou** |  | — |  |
| **Hawlucha** | Lv 34 Acrobatics, Lv 38 Swords Dance, Lv 42 Close Combat | — |  |
| **Sylveon** | Lv 32 Mystical Fire, Lv 36 Hyper Voice, Lv 40 Calm Mind, Lv 40 Psyshock, Lv 42 Sparkly Swirl | Lv 1 Growl, Lv 25 Skill Swap, Lv 45 Psych Up |  |
| **Flamigo** | Lv 12 Quick Attack | — |  |
| **Minior** | Lv 12 Rock Throw, Lv 16 Air Cutter, Lv 44 Acrobatics | — |  |
| **Oricorio** | Lv 12 Ember, Lv 44 Flamethrower | — |  |
| **Oricorio (F1)** | Lv 28 Discharge | — | Pom-Pom Electric STAB |
| **Oricorio (F2)** | Lv 28 Psychic | — | Pau Psychic STAB |
| **Oricorio (F3)** | Lv 28 Shadow Ball | — | Sensu Ghost STAB |
| **Turtonator** | Lv 12 DragonBreath | — |  |
| **Duraludon** | Lv 40 Aura Sphere, Lv 44 Body Press, Lv 60 Steel Beam, ~~Laser Focus~~ *(removed)* | — |  |
| **Finizen** | Lv 42 Hydro Pump | — | Delayed-evo reward: learns signature/core STAB earlier than evolution |
| **Palafin** | ~~Aqua Jet~~ *(removed)* | — |  |
| **Wishiwashi** | Lv 41 Dragon Pulse, Lv 54 Outrage, Lv 58 Dragon Hammer | — |  |
| **Jangmo-o** | Lv 12 Twister, Lv 44 Scale Shot | — |  |
| **Hakamo-o** | Lv 12 Twister, Lv 36 Aura Sphere, Lv 40 Body Press, Lv 44 Scale Shot | — |  |
| **Kommo-o** | Lv 12 Twister, Lv 40 Aura Sphere, Lv 44 Body Press, Lv 48 Scale Shot, Lv 50 Clangorous Soul | Lv 38 Noble Roar |  |
| **Drampa** | Lv 12 Swift, ~~Protect~~ *(removed)* | — |  |
| **Binacle** | Lv 34 Liquidation, Lv 38 Close Combat, ~~Water Gun~~ *(removed)* | — |  |
| **Barbaracle** | Lv 38 Liquidation, Lv 42 Close Combat, Lv 46 Shell Smash | — |  |
| **Veluza** | Lv 12 Heart Stamp | — |  |
| **Bergmite** | Lv 1 Rock Slide, Lv 38 Bulldoze | — |  |
| **Avalugg** | Lv 1 Rock Slide, Lv 38 Bulldoze, Lv 50 Mountain Gale | — |  |
| **Avalugg (F1)** | Lv 1 Rapid Spin, Lv 37 Avalanche, Lv 42 Double-Edge, Lv 45 Recover, ~~Accelerock~~ *(removed)* | — |  |
| **Flapple** | Lv 1 DragonBreath | — | Stone/Item evolution learnset acceleration (no penalty) |
| **Appletun** | ~~Stomp~~ *(removed)* | — |  |
| **Kingambit** | Lv 12 Assurance, ~~Faint Attack~~ *(removed)* | — |  |
| **Cetitan** | Lv 72 Mountain Gale | — |  |
| **Arctovish** | Lv 18 Ice Fang, Lv 24 Aqua Fang, Lv 44 Icicle Crash, Lv 50 Fishious Rend | — |  |
| **Dracovish** | Lv 12 Twister, Lv 44 Dragon Rush, Lv 50 Fishious Rend | — |  |
| **Basculegion** | Lv 12 Astonish, Lv 44 Thrash, Lv 45 Psychic Fangs, Lv 50 Last Respects, ~~Spirit Shackle~~ *(removed)* | Lv 1 Tail Whip, Lv 20 Scary Face | Packed-form evolution inheritance |
| **Basculegion (F1)** | ~~Spirit Shackle~~ *(removed)* | — |  |
| **Spectrier** | Lv 74 Double-Edge | — |  |
| **Yveltal** | Lv 12 Wing Attack, Lv 44 Acrobatics | — |  |
| **Tapu Lele** | Lv 44 Moonblast | — |  |
| **Eternatus** | Lv 65 Eternabeam, ~~Cross Poison~~ *(removed)* | — |  |
| **Tapu Fini** | Lv 48 Moonblast, Lv 56 Scald, Lv 64 Calm Mind | — | Guardian signature STAB & setup polish |
| **Diancie** | Lv 12 Disarming Voice | — |  |
| **Munkidori** | Lv 12 Acid Spray | — |  |
| **Tapu Bulu** | Lv 12 Disarming Voice, Lv 44 Play Rough, ~~Mega Drain~~ *(removed)* | — |  |
| **Silvally** | Lv 58 Razor Wind, ~~Take Down~~ *(removed)* | — |  |
| **Marshadow** | Lv 12 Mach Punch, Lv 12 Shadow Sneak, Lv 60 Spectral Thief | — |  |
| **Kleavor** | Lv 40 Knock Off, Lv 43 Lunge, Lv 44 Close Combat, Lv 44 Swords Dance | Lv 1 Leer, Lv 5 Focus Energy |  |
| **Pheromosa** | Lv 12 Mach Punch | — |  |
| **Decidueye** | Lv 1 Trop Kick, Lv 11 Low Sweep, Lv 34 Shadow Sneak, Lv 40 First Impression, Lv 46 Poltergeist, Lv 50 Roost | Lv 19 Foresight, Lv 49 FeatherDance |  |
| **Decidueye (F1)** | Lv 0 Sucker Punch, Lv 1 Growl, Lv 36 Roost, Lv 38 First Impression, Lv 40 Leaf Blade, Lv 49 Brave Bird | — | Packed-form evolution inheritance |
| **Rowlet** | Lv 11 Low Sweep, Lv 36 First Impression, Lv 46 Roost | — |  |
| **Dartrix** | Lv 1 Trop Kick, Lv 11 Low Sweep, Lv 40 First Impression, Lv 50 Roost | Lv 19 Foresight |  |
| **Incineroar** | Lv 28 Fake Out, Lv 36 Knock Off, Lv 42 Parting Shot, Lv 48 Drain Punch | — |  |
| **Popplio** | Lv 32 Flip Turn, Lv 38 Calm Mind, Lv 42 Psychic Noise | — |  |
| **Brionne** | Lv 32 Flip Turn, Lv 38 Calm Mind, Lv 42 Psychic Noise | — |  |
| **Primarina** | Lv 36 Flip Turn, Lv 42 Calm Mind, Lv 42 Moonblast, Lv 46 Psychic Noise | — |  |
| **Grookey** | Lv 32 Grassy Glide, Lv 38 High Horsepower, Lv 42 U-turn | — |  |
| **Thwackey** | Lv 32 Grassy Glide, Lv 38 High Horsepower, Lv 42 U-turn | — |  |
| **Rillaboom** | Lv 36 Grassy Glide, Lv 42 High Horsepower, Lv 42 Knock Off, Lv 46 U-turn | — |  |
| **Sobble** | Lv 32 Flip Turn, Lv 38 Freeze-Dry, Lv 38 Ice Beam, Lv 44 Focus Energy, Lv 46 Nasty Plot | — |  |
| **Drizzile** | Lv 32 Flip Turn, Lv 38 Freeze-Dry, Lv 38 Ice Beam, Lv 44 Focus Energy, Lv 46 Nasty Plot | — |  |
| **Inteleon** | Lv 18 Night Shade, Lv 28 Hex, Lv 36 Flip Turn, Lv 38 Shadow Ball, Lv 42 Freeze-Dry, Lv 42 Ice Beam, Lv 48 Focus Energy, Lv 48 Nasty Plot | Lv 1 Bind, Lv 1 Growl |  |
| **Fuecoco** | Lv 40 Slack Off, Lv 44 Earth Power | — |  |
| **Crocalor** | Lv 40 Slack Off, Lv 44 Earth Power | — |  |
| **Skeledirge** | Lv 36 Torch Song, Lv 38 Hyper Voice, Lv 40 Shadow Ball, Lv 44 Slack Off, Lv 48 Earth Power | — |  |
| **Quaxly** | Lv 32 Flip Turn, Lv 42 Triple Axel | — |  |
| **Quaxwell** | Lv 32 Flip Turn, Lv 42 Triple Axel | — |  |
| **Quaquaval** | Lv 36 Flip Turn, Lv 42 Close Combat, Lv 46 Triple Axel, Lv 52 Victory Dance | — |  |
| **Xerneas** | Lv 12 Disarming Voice, Lv 44 Play Rough | — |  |
| **Solgaleo** | Lv 12 Heart Stamp, Lv 68 Flare Blitz, Lv 69 Wild Charge | — |  |
| **Lunala** | Lv 12 Ominous Wind | — |  |
| **Zacian** | Lv 12 Disarming Voice, Lv 48 Play Rough | — |  |
| **Zacian (F1)** | Lv 50 Behemoth Blade | — |  |
| **Zamazenta** | Lv 20 Revenge, Lv 44 Body Press | — |  |
| **Zamazenta (F1)** | Lv 50 Behemoth Bash | — |  |
| **Koraidon** | Lv 12 Mach Punch, Lv 12 Twister, Lv 44 Dragon Claw | — |  |
| **Miraidon** | Lv 12 DragonBreath, Lv 44 Thunderbolt | — |  |
| **Zygarde** | Lv 12 Bulldoze, Lv 12 Twister, Lv 44 Dragon Claw, Lv 60 Core Enforcer, Lv 65 Nihil Light | — |  |
| **Wyrdeer** |  | — |  |
| **Annihilape** | Lv 12 Mach Punch, Lv 20 Power-Up Punch, Lv 28 Drain Punch | — |  |
| **Ursaluna** | Lv 0 Body Slam, Lv 15 Bulldoze, Lv 26 Dig, Lv 32 Scary Face, Lv 36 Rest, Lv 40 Thrash, Lv 44 Earthquake, Lv 48 Close Combat | Lv 1 Fake Tears |  |
| **Ursaluna (F1)** | Lv 50 Blood Moon, ~~StompingTantrum~~ *(removed)* | — |  |
| **Tapu Koko** | Lv 12 Disarming Voice, Lv 44 Play Rough | — |  |
| **Magearna** | Lv 12 Disarming Voice, Lv 12 Mirror Shot, Lv 44 Moonblast, Lv 62 Fleur Cannon | Lv 42 Lock-On, Lv 89 Heart Swap |  |
| **Ting-Lu** | Lv 74 Memento | — |  |
| **Buzzwole** | Lv 55 Leech Life, Lv 62 Drain Punch, Lv 70 Close Combat | — | Static Ultra Jungle UB STAB polish |
| **Nihilego** | Lv 12 AncientPower | — |  |
| **Sirfetch'd** | Lv 34 Leaf Blade, Lv 36 Psycho Cut, Lv 38 Night Slash, Lv 40 Sacred Sword, Lv 44 First Impression, Lv 50 Meteor Assault | — |  |
| **Archaludon** | Lv 10 Metal Sound, Lv 40 Aura Sphere, Lv 44 Body Press, Lv 48 Dragon Pulse, Lv 60 Steel Beam | — |  |
| **Volcanion** | Lv 38 Aura Sphere, Lv 44 Dark Pulse, ~~Hydro Pump~~ *(removed)* | — |  |
| **Oranguru** | Lv 12 Swift, Lv 48 Lumina Crash | — |  |
| **Cursola** | Lv 12 AncientPower, Lv 38 Power Gem, Lv 44 Meteor Beam, Lv 48 Shadow Ball | — |  |
| **Mr. Rime** | Lv 34 Tri Attack, Lv 42 Hyper Voice, Lv 44 Ice Beam, Lv 46 Freezy Frost, Lv 56 Frost Breath, ~~Pound~~ *(removed)*, ~~Mimic~~ *(removed)* | Lv 1 Safeguard, Lv 1 Role Play, Lv 1 Recycle |  |
| **Dracozolt** | Lv 12 Twister, Lv 44 Dragon Claw, Lv 50 Bolt Beak | — |  |
| **Arctozolt** | Lv 50 Bolt Beak | — |  |
| **Arctibax** | Lv 38 Icicle Crash, Lv 42 Crunch | — | Delayed-evo reward: learns Icicle Crash (38 vs 41) & Crunch (42 vs 45) earlier than Baxcalibur |
| **Fezandipiti** | Lv 55 Moonblast, Lv 65 Sludge Bomb, Lv 75 U-turn, ~~Cross Poison~~ *(removed)* | — | Static National Park Loyal Three polish |
| **Enamorus** | Lv 35 Air Slash | — | Native Flying STAB |
| **Dudunsparce** | Lv 12 Quick Attack, Lv 28 Uproar, Lv 32 Coil, Lv 36 Earth Power, Lv 38 Roost, Lv 42 Earthquake, Lv 44 Moonblast, Lv 46 No Retreat, Lv 50 Boomburst | Lv 1 Lunge, Lv 6 Spite, Lv 11 Screech, Lv 13 Dual Wingbeat, Lv 18 AncientPower, Lv 43 Air Slash |  |
| **Cetoddle** | Lv 72 Mountain Gale | — |  |
| **Dipplin** | Lv 1 DragonBreath | — | Stone/Item evolution learnset acceleration (no penalty) |
| **Sinistcha** | Lv 1 Absorb, Lv 1 Withdraw, Lv 40 Strength Sap | — |  |
| **Celesteela** | Lv 55 Heavy Slam, Lv 62 Air Slash, Lv 68 Double-Edge, Lv 70 Flamethrower | — | Static Ultra Crater UB coverage polish |
| **Kartana** | Lv 55 Leaf Blade, Lv 62 Smart Strike, Lv 70 Sacred Sword | — | Static Ultra Forest UB signature polish |
| **Meltan** | Lv 12 Gyro Ball, Lv 12 Mirror Shot, Lv 24 Flash Cannon | — |  |
| **Melmetal** | Lv 12 Gyro Ball, Lv 16 Mirror Shot, Lv 28 Flash Cannon | — | Packed-form evolution inheritance |
| **Calyrex (F1)** | Lv 40 Zen Headbutt | Lv 1 Tail Whip |  |
| **Ogerpon** | Lv 50 Ivy Cudgel, Lv 58 Horn Leech, Lv 66 Play Rough, Lv 74 Wood Hammer | — | Legendary signature & coverage polish |
| **Necrozma** | Lv 50 Photon Geyser, Lv 58 Earth Power, Lv 65 Prismatic Laser, Lv 66 Dragon Pulse, ~~Moonlight~~ *(removed)* | — | Legendary signature & coverage polish |
| **Necrozma (F1)** | Lv 65 Sunsteel Strike, ~~Moonlight~~ *(removed)* | — |  |
| **Necrozma (F2)** | Lv 65 Moongeist Beam, ~~Moonlight~~ *(removed)* | — |  |
| **ScreamTail** | Lv 52 Lumina Crash, ~~Take Down~~ *(removed)* | — |  |
| **Walking Wake** | Lv 55 Hydro Steam, Lv 65 Dragon Pulse, Lv 75 Flamethrower | — | Static Lake of Rage Paradox signature polish |
| **RagingBolt** | Lv 55 Thunderclap, Lv 65 Dragon Pulse, Lv 75 Calm Mind | — | Static Cianwood Paradox signature polish |
| **Type: Null** | ~~Take Down~~ *(removed)* | — |  |
| **Runerigus** | Lv 62 Poltergeist | — | Ensures late wild arrival has physical Ghost STAB (Poltergeist) |
| **Stonjourner** | Lv 10 Astonish, Lv 22 Night Shade, Lv 32 Curse, Lv 44 Poltergeist, Lv 52 Phantom Force | — |  |
| **Regieleki** | Lv 50 Thunder Cage, Lv 58 Volt Switch, Lv 66 Rapid Spin | — | Legendary signature & utility polish |
| **Regidrago** | Lv 50 Dragon Energy, Lv 58 Dragon Pulse, Lv 66 Earth Power, ~~Laser Focus~~ *(removed)* | — | Legendary signature & coverage polish |
| **Iron Jugulis** | ~~Aeroblast~~ *(removed)* | — |  |
| **IronThorns** | Lv 60 Double Shock, ~~Fusion Bolt~~ *(removed)* | — |  |
| **IronLeaves** | Lv 55 Psyblade, Lv 65 Leaf Blade, Lv 75 Sacred Sword | — | Static Route 27 Paradox signature polish |
| **Okidogi** | Lv 55 Gunk Shot, Lv 65 Drain Punch, Lv 75 Bulk Up | — | Loyal Three STAB & setup polish |
| **Iron Boulder** | Lv 55 Mighty Cleave, Lv 65 Psycho Cut, Lv 75 Close Combat | — | Static Blackthorn Paradox signature polish |
| **IronCrown** | Lv 55 Tachyon Cutter, Lv 65 Psychic, Lv 75 Focus Blast | — | Paradox signature & coverage polish |
| **Pecharunt** | Lv 55 Malignant Chain, Lv 65 Shadow Ball, Lv 75 Nasty Plot, ~~Withdraw~~ *(removed)* | — | Static Slowpoke Well Mythical signature polish |

## 4. TM01–TM95 Compatibility Additions (435 Pokémon/Forms)

| Pokémon | Added Compatible TMs |
|---|---|
| **Bulbasaur** | Rock Smash |
| **Ivysaur** | Rock Smash |
| **Venusaur** | Rock Smash |
| **Charmander** | Rock Smash |
| **Charmeleon** | Dragon Tail, Rock Smash |
| **Charizard** | Rock Smash |
| **Wartortle** | Flash Cannon |
| **Beedrill** | Rock Smash |
| **Rattata** | Rock Smash, Wild Charge |
| **Raticate** | Rock Smash |
| **Spearow** | Payback, Taunt |
| **Fearow** | Payback, Taunt |
| **Ekans** | Taunt |
| **Arbok** | Taunt |
| **Pikachu** | Psychic, Rock Smash |
| **Raichu** | Psychic, Rock Smash |
| **Sandshrew** | Rock Smash |
| **Sandslash** | Rock Smash |
| **Nidorina** | Rock Smash |
| **Nidoqueen** | Rock Smash |
| **Nidorino** | Rock Smash |
| **Nidoking** | Rock Smash |
| **Clefairy** | Rock Smash |
| **Clefable** | Rock Smash |
| **Vulpix** | Calm Mind |
| **Paras** | Rock Smash, Shadow Claw |
| **Parasect** | Rock Smash, Shadow Claw |
| **Venonat** | Calm Mind, Psyshock |
| **Venomoth** | Calm Mind, Psyshock |
| **Diglett** | Rock Smash |
| **Dugtrio** | Rock Smash |
| **Mankey** | Rock Smash |
| **Primeape** | Rock Smash |
| **Growlithe** | Bulldoze, Rock Smash |
| **Arcanine** | Rock Smash |
| **Machop** | Rock Smash |
| **Machoke** | Rock Smash |
| **Machamp** | Rock Smash |
| **Geodude** | Rock Smash |
| **Graveler** | Rock Smash |
| **Golem** | Rock Smash |
| **Ponyta** | Psychic |
| **Rapidash** | Psychic |
| **Slowbro** | Rock Smash |
| **Magnemite** | Wild Charge |
| **Magneton** | Wild Charge |
| **Farfetch'd** | Bulk Up, Low Sweep |
| **Doduo** | Bulldoze, Dig, Earthquake, Rock Slide, Rock Tomb, Stone Edge |
| **Dodrio** | Bulldoze, Dig, Earthquake, Rock Slide, Rock Tomb, Stone Edge |
| **Muk** | Rock Smash |
| **Onix** | Rock Smash |
| **Drowzee** | Payback, Snarl |
| **Hypno** | Payback, Snarl |
| **Krabby** | Gyro Ball, Rock Smash |
| **Kingler** | Gyro Ball, Rock Smash |
| **Voltorb** | Energy Ball, Wild Charge |
| **Electrode** | Energy Ball, Wild Charge |
| **Exeggutor** | Earthquake, Flamethrower |
| **Cubone** | Rock Smash |
| **Marowak** | Rock Smash, Shadow Ball, Shadow Claw, Will-O-Wisp |
| **Hitmonlee** | Rock Smash |
| **Hitmonchan** | Rock Smash |
| **Lickitung** | Rock Smash |
| **Koffing** | Flame Charge |
| **Weezing** | Flame Charge |
| **Rhyhorn** | Rock Smash |
| **Rhydon** | Rock Smash |
| **Chansey** | Rock Smash |
| **Tangela** | Rock Smash |
| **Kangaskhan** | Rock Smash |
| **Seadra** | Dragon Tail |
| **Seaking** | Wild Charge, Volt Switch, Thunder Wave, Thunderbolt |
| **Scyther** | Rock Smash |
| **Electabuzz** | Bulk Up, Rock Smash |
| **Magmar** | Rock Smash |
| **Pinsir** | Rock Smash |
| **Tauros** | Rock Smash |
| **Lapras** | Dragon Tail |
| **Jolteon** | Rock Smash |
| **Flareon** | Rock Smash |
| **Porygon** | Volt Switch |
| **Aerodactyl** | Rock Smash |
| **Snorlax** | Rock Smash |
| **Articuno** | Rock Smash |
| **Zapdos** | Rock Smash, Wild Charge |
| **Moltres** | Rock Smash |
| **Mewtwo** | Rock Smash |
| **Bayleef** | Calm Mind |
| **Meganium** | Calm Mind |
| **Cyndaquil** | Wild Charge |
| **Quilava** | Bulldoze, Earthquake, Rock Smash |
| **Typhlosion** | Rock Smash |
| **Typhlosion (F1)** | Rock Smash |
| **Croconaw** | Payback, Taunt, Thief |
| **Feraligatr** | Payback, Taunt, Thief |
| **Furret** | Rock Smash |
| **Hoothoot** | Calm Mind, Psyshock |
| **Noctowl** | Calm Mind, Psyshock |
| **Ledyba** | Focus Blast |
| **Ledian** | Bulk Up, Low Sweep, Rock Smash |
| **Spinarak** | Snarl, Thief |
| **Ariados** | Snarl, Thief |
| **Chinchou** | Wild Charge |
| **Lanturn** | Wild Charge |
| **Pichu** | Wild Charge |
| **Togepi** | Rock Smash |
| **Togetic** | Rock Smash |
| **Mareep** | Wild Charge |
| **Flaaffy** | Rock Smash |
| **Ampharos** | Dragon Tail, Rock Smash |
| **Bellossom** | Calm Mind |
| **Sudowoodo** | Rock Smash, Energy Ball, Grass Knot |
| **Aipom** | Rock Smash |
| **Sunkern** | Fire Blast, Flame Charge, Flamethrower, Will-O-Wisp |
| **Sunflora** | Flame Charge, Will-O-Wisp |
| **Wooper** | Rock Slide, Rock Tomb, Stone Edge |
| **Slowking** | Rock Smash |
| **Wobbuffet** | Psyshock, Shadow Ball, Taunt, Light Screen, Reflect |
| **Girafarig** | Rock Smash |
| **Pineco** | Rock Smash |
| **Forretress** | Rock Smash |
| **Dunsparce** | Rock Smash |
| **Gligar** | Rock Smash |
| **Steelix** | Rock Smash |
| **Snubbull** | Low Sweep, Rock Smash |
| **Granbull** | Low Sweep, Rock Smash |
| **Scizor** | Rock Smash |
| **Shuckle** | Rock Smash |
| **Heracross** | Rock Smash |
| **Sneasel** | Focus Blast, Rock Smash |
| **Teddiursa** | Focus Blast, Rock Smash |
| **Ursaring** | Rock Smash |
| **Slugma** | Rock Smash |
| **Magcargo** | Rock Smash |
| **Swinub** | Rock Smash |
| **Piloswine** | Rock Smash |
| **Corsola** | Rock Smash |
| **Octillery** | Flame Charge, Will-O-Wisp |
| **Skarmory** | Rock Smash |
| **Houndour** | Rock Smash |
| **Houndoom** | Rock Smash |
| **Kingdra** | Dragon Tail |
| **Phanpy** | Rock Smash |
| **Donphan** | Rock Smash |
| **Porygon2** | Volt Switch |
| **Stantler** | Wild Charge |
| **Tyrogue** | Rock Smash |
| **Hitmontop** | Rock Smash |
| **Elekid** | Bulk Up, Focus Blast, Low Sweep, Rock Smash, Wild Charge |
| **Magby** | Rock Smash |
| **Miltank** | Rock Smash |
| **Blissey** | Rock Smash |
| **Raikou** | Rock Smash |
| **Entei** | Rock Smash |
| **Larvitar** | Rock Smash |
| **Pupitar** | Rock Smash |
| **Tyranitar** | Rock Smash |
| **Ho-Oh** | Rock Smash |
| **Treecko** | Rock Smash |
| **Grovyle** | Dragon Tail, Rock Smash |
| **Sceptile** | Dragon Tail, Rock Smash |
| **Torchic** | Rock Smash |
| **Combusken** | Rock Smash |
| **Blaziken** | Rock Smash |
| **Poochyena** | Rock Smash |
| **Mightyena** | Rock Smash, Earthquake, Bulldoze, Dig |
| **Zigzagoon** | Rock Smash |
| **Linoone** | Rock Smash |
| **Seedot** | Rock Smash |
| **Nuzleaf** | Rock Smash |
| **Shiftry** | Rock Smash |
| **Masquerain** | Surf |
| **Breloom** | Rock Smash |
| **Slakoth** | Rock Smash |
| **Vigoroth** | Rock Smash |
| **Slaking** | Rock Smash |
| **Loudred** | Rock Smash |
| **Exploud** | Rock Smash |
| **Makuhita** | Rock Smash |
| **Hariyama** | Rock Smash, Earthquake, Bulldoze, Dig |
| **Nosepass** | Rock Smash |
| **Delcatty** | Rock Smash |
| **Sableye** | Rock Smash |
| **Mawile** | Rock Smash |
| **Aron** | Rock Smash |
| **Lairon** | Rock Smash |
| **Aggron** | Rock Smash |
| **Meditite** | Rock Smash |
| **Medicham** | Rock Smash |
| **Plusle** | Fire Blast, Flamethrower, Wild Charge, Will-O-Wisp |
| **Minun** | Blizzard, Frost Breath, Ice Beam, Wild Charge |
| **Volbeat** | Wild Charge |
| **Illumise** | Calm Mind |
| **Gulpin** | Rock Smash |
| **Swalot** | Rock Smash |
| **Numel** | Rock Smash |
| **Camerupt** | Rock Smash |
| **Torkoal** | Rock Smash |
| **Spoink** | Snarl, Thief, Rock Tomb |
| **Grumpig** | Snarl, Thief, Rock Tomb |
| **Spinda** | Rock Smash |
| **Trapinch** | Rock Smash |
| **Vibrava** | Rock Smash |
| **Flygon** | Rock Smash |
| **Cacnea** | Snarl, Taunt, Thief |
| **Cacturne** | Snarl, Taunt, Thief |
| **Swablu** | Calm Mind |
| **Altaria** | Calm Mind, Rock Smash |
| **Zangoose** | Bulk Up, Low Sweep, Rock Smash |
| **Seviper** | Rock Smash, Snarl |
| **Solrock** | Flame Charge |
| **Claydol** | Rock Smash |
| **Cradily** | Rock Smash |
| **Anorith** | Rock Smash |
| **Armaldo** | Rock Smash |
| **Feebas** | Calm Mind |
| **Milotic** | Calm Mind |
| **Kecleon** | Rock Smash |
| **Shuppet** | Return, Facade |
| **Dusclops** | Rock Smash |
| **Tropius** | Dragon Tail, Rock Smash |
| **Chimecho** | Flash Cannon |
| **Absol** | Rock Smash |
| **Glalie** | Rock Tomb, Rock Slide, Stone Edge |
| **Huntail** | Payback, Taunt, Thief |
| **Gorebyss** | Calm Mind |
| **Luvdisc** | Calm Mind |
| **Bagon** | Rock Smash |
| **Shelgon** | Rock Smash |
| **Salamence** | Rock Smash |
| **Metang** | Rock Smash |
| **Metagross** | Rock Smash |
| **Regirock** | Rock Smash |
| **Regice** | Rock Smash |
| **Registeel** | Rock Smash |
| **Groudon** | Rock Smash |
| **Deoxys** | Rock Smash |
| **Turtwig** | Rock Smash |
| **Grotle** | Rock Smash |
| **Torterra** | Rock Smash |
| **Chimchar** | Rock Smash |
| **Monferno** | Rock Smash |
| **Infernape** | Rock Smash |
| **Staraptor** | Bulk Up, Low Sweep |
| **Bidoof** | Rock Smash |
| **Kricketune** | Rock Smash |
| **Shinx** | Payback, Taunt |
| **Luxio** | Payback, Taunt |
| **Luxray** | Payback, Taunt |
| **Cranidos** | Dragon Claw, Dragon Tail, Rock Smash |
| **Rampardos** | Dragon Claw, Rock Smash |
| **Shieldon** | Rock Smash |
| **Bastiodon** | Rock Smash |
| **Cherubi** | Fire Blast, Flamethrower, Will-O-Wisp |
| **Cherrim** | Fire Blast, Flamethrower, Will-O-Wisp |
| **Ambipom** | Rock Smash |
| **Buneary** | Rock Smash |
| **Lopunny** | Bulk Up, Rock Smash |
| **Chingling** | Flash Cannon |
| **Stunky** | Rock Smash |
| **Skuntank** | Rock Smash |
| **Bronzong** | Rock Smash |
| **Gible** | Rock Smash |
| **Gabite** | Rock Smash |
| **Garchomp** | Rock Smash |
| **Munchlax** | Rock Smash |
| **Riolu** | Rock Smash |
| **Lucario** | Rock Smash |
| **Hippopotas** | Rock Smash |
| **Hippowdon** | Rock Smash |
| **Skorupi** | Rock Smash |
| **Drapion** | Rock Smash |
| **Croagunk** | Rock Smash |
| **Toxicroak** | Rock Smash |
| **Carnivine** | Bulldoze, Flash Cannon, Gyro Ball, Poison Jab, Snarl, Thief |
| **Abomasnow** | Rock Smash |
| **Weavile** | Rock Smash |
| **Magnezone** | Wild Charge |
| **Lickilicky** | Rock Smash |
| **Rhyperior** | Rock Smash |
| **Tangrowth** | Rock Smash |
| **Electivire** | Bulk Up, Rock Smash |
| **Magmortar** | Rock Smash |
| **Togekiss** | Rock Smash |
| **Leafeon** | Rock Smash |
| **Glaceon** | Rock Smash |
| **Gliscor** | Rock Smash |
| **Mamoswine** | Rock Smash |
| **Porygon-Z** | Volt Switch |
| **Gallade** | Rock Smash |
| **Probopass** | Rock Smash |
| **Dusknoir** | Bulk Up, Low Sweep, Rock Smash |
| **Rotom** | Blizzard, Flamethrower, Ice Beam, Scald |
| **Dialga** | Rock Smash |
| **Palkia** | Rock Smash |
| **Heatran** | Rock Smash |
| **Regigigas** | Rock Smash |
| **Giratina** | Rock Smash |
| **Darkrai** | Rock Smash |
| **Victini** | Rock Smash, Wild Charge |
| **Servine** | Dragon Tail |
| **Serperior** | Rock Smash |
| **Tepig** | Rock Smash |
| **Pignite** | Dig, Earthquake, Rock Smash |
| **Emboar** | Dig, Rock Smash |
| **Dewott** | Brick Break, Bulk Up, Focus Blast, Low Sweep |
| **Samurott** | Brick Break, Bulk Up, Focus Blast, Low Sweep |
| **Watchog** | Rock Smash, Thunderbolt, Volt Switch, Wild Charge, Thunder Wave |
| **Lillipup** | Rock Smash, Wild Charge |
| **Herdier** | Rock Smash |
| **Stoutland** | Rock Smash |
| **Liepard** | Rock Smash |
| **Pansage** | Rock Smash |
| **Simisage** | Rock Smash |
| **Pansear** | Rock Smash |
| **Simisear** | Rock Smash |
| **Blitzle** | Fire Blast, Flamethrower, Wild Charge, Will-O-Wisp |
| **Zebstrika** | Fire Blast, Rock Smash, Wild Charge, Will-O-Wisp |
| **Roggenrola** | Rock Smash |
| **Boldore** | Rock Smash |
| **Gigalith** | Rock Smash |
| **Drilbur** | Rock Smash |
| **Excadrill** | Rock Smash |
| **Audino** | Wild Charge |
| **Timburr** | Rock Smash |
| **Gurdurr** | Rock Smash |
| **Conkeldurr** | Rock Smash |
| **Palpitoad** | Rock Smash |
| **Seismitoad** | Rock Smash |
| **Throh** | Rock Smash, Earthquake, Bulldoze, Dig |
| **Sawk** | Rock Smash, Rock Tomb, Rock Slide, Stone Edge |
| **Leavanny** | U-turn |
| **Venipede** | Rock Smash |
| **Whirlipede** | Rock Smash |
| **Scolipede** | Rock Smash |
| **Petilil** | Calm Mind |
| **Lilligant** | Calm Mind, Focus Blast |
| **Lilligant (F1)** | Calm Mind |
| **Basculin (F1)** | Shadow Ball |
| **Basculin (F2)** | Shadow Ball |
| **Krokorok** | Rock Smash |
| **Krookodile** | Rock Smash |
| **Darumaka** | Rock Smash |
| **Darmanitan** | Rock Smash |
| **Maractus** | Bulldoze, Earthquake |
| **Scraggy** | Rock Smash |
| **Scrafty** | Rock Smash |
| **Cofagrigus** | Flash Cannon |
| **Archen** | Rock Smash |
| **Archeops** | Rock Smash |
| **Zorua** | Flamethrower, Focus Blast, Shadow Claw |
| **Zoroark** | Rock Smash |
| **Gothita** | Snarl, Shadow Ball, Will-O-Wisp |
| **Gothorita** | Snarl, Shadow Ball, Will-O-Wisp |
| **Gothitelle** | Snarl, Shadow Ball, Will-O-Wisp |
| **Reuniclus** | Rock Smash |
| **Deerling** | Wild Charge |
| **Sawsbuck** | Rock Smash, Wild Charge |
| **Emolga** | Wild Charge |
| **Escavalier** | Rock Smash |
| **Joltik** | Wild Charge |
| **Galvantula** | Wild Charge |
| **Ferroseed** | Rock Smash |
| **Ferrothorn** | Rock Smash |
| **Klink** | Rock Smash, Wild Charge |
| **Klang** | Rock Smash, Wild Charge |
| **Klinklang** | Rock Smash, Wild Charge |
| **Tynamo** | Dive, Rain Dance, Scald, Surf, Waterfall |
| **Eelektrik** | Dive, Scald, Surf, Waterfall, Wild Charge |
| **Eelektross** | Dive, Rock Smash, Scald, Surf, Waterfall |
| **Axew** | Rock Smash |
| **Fraxure** | Gyro Ball, Rock Smash |
| **Haxorus** | Gyro Ball, Rock Smash |
| **Cubchoo** | Brick Break, Bulk Up, Low Sweep, Rock Smash |
| **Beartic** | Low Sweep, Rock Smash |
| **Shelmet** | Payback, Taunt, Thief |
| **Accelgor** | Payback, Thief |
| **Mienfoo** | Rock Smash |
| **Mienshao** | Rock Smash |
| **Druddigon** | Rock Smash |
| **Golett** | Rock Smash |
| **Golurk** | Rock Smash |
| **Pawniard** | Rock Smash |
| **Bisharp** | Rock Smash |
| **Bouffalant** | Rock Smash, Bulldoze, Earthquake |
| **Rufflet** | Rock Smash |
| **Braviary** | Rock Smash |
| **Braviary (F1)** | Rock Smash |
| **Vullaby** | Rock Smash |
| **Mandibuzz** | Rock Smash |
| **Heatmor** | Rock Smash, Flash Cannon |
| **Durant** | Rock Smash |
| **Deino** | Rock Smash |
| **Zweilous** | Rock Smash |
| **Hydreigon** | Rock Smash |
| **Larvesta** | Wild Charge |
| **Volcarona** | Wild Charge |
| **Cobalion** | Rock Smash |
| **Terrakion** | Rock Smash |
| **Virizion** | Rock Smash |
| **Tornadus** | Rock Smash |
| **Thundurus** | Rock Smash |
| **Reshiram** | Rock Smash, Calm Mind |
| **Zekrom** | Rock Smash |
| **Landorus** | Rock Smash |
| **Kyurem** | Rock Smash |
| **Keldeo** | Rock Smash |
| **Meloetta** | Rock Smash |
| **Lycanroc (F1)** | Snarl, Thief |
| **Drednaw** | Bulk Up, Low Sweep |
| **Skiddo** | Earthquake |
| **Lechonk** | Earthquake |
| **Tarountula** | Payback, Snarl, Taunt |
| **Spidops** | Payback, Snarl |
| **Spritzee** | Psyshock |
| **Gumshoos** | Snarl, Thief |
| **Pyukumuku** | Explosion |
| **Toucannon** | Flame Charge, Flamethrower, Fire Blast, Overheat, Will-O-Wisp |
| **Clobbopus** | Dive, Waterfall |
| **Grapploct** | Waterfall |
| **Fomantis** | Brick Break, Bulk Up, Focus Blast, Low Sweep, X-Scissor, U-turn |
| **Lurantis** | Bulk Up, Focus Blast, X-Scissor, U-turn |
| **Falinks** | Gyro Ball |
| **Pincurchin** | Sludge Bomb, Sludge Wave |
| **Goodra** | Surf |
| **Tsareena** | Bulk Up |
| **Farigiraf** | Rock Smash |
| **Kingambit** | Rock Smash |
| **Kleavor** | Rock Smash |
| **Inteleon** | Taunt, Shadow Ball |
| **Wyrdeer** | Wild Charge |
| **Annihilape** | Rock Smash |
| **Ursaluna** | Rock Smash |
| **Dudunsparce** | Rock Smash |
| **Stonjourner** | Shadow Ball |

## 5. Extended TML1 TM96–TM199 Compatibility Additions (200 Pokémon/Forms)

> Note: BB2 v1.1.0 + Definitive v1.1.0.5 stores extended TM96–TM199 + HM07 compatibility in `a/0/2/5[1687]` (TML1), granting modern Fairy, Terrain, and Gen 8–9 TMs cleanly across retyped and archetype lines.

| Pokémon | Added Extended TMs (`a/0/2/5[1687]`) |
|---|---|
| **Wartortle** | Steel Beam, Steel Roller |
| **Blastoise** | Steel Beam, Steel Roller |
| **Spearow** | Dark Pulse, Brutal Swing, Lash Out |
| **Fearow** | Dark Pulse, Brutal Swing, Lash Out |
| **Vulpix** | Disarming Voice, Draining Kiss, Misty Terrain, Play Rough, Dazzling Gleam |
| **Ninetales** | Disarming Voice, Draining Kiss, Misty Terrain, Play Rough, Dazzling Gleam |
| **Paras** | Curse, Hex, Phantom Force, Poltergeist |
| **Parasect** | Curse, Hex, Phantom Force, Poltergeist |
| **Venonat** | Expanding Force |
| **Venomoth** | Future Sight, Stored Power, Expanding Force |
| **Psyduck** | Future Sight, Stored Power |
| **Golduck** | Stored Power |
| **Alakazam** | Psychic Noise |
| **Ponyta** | Misty Terrain |
| **Rapidash** | Misty Terrain |
| **Doduo** | Stealth Rock, StompingTantrum |
| **Dodrio** | Stealth Rock |
| **Cloyster** | Body Press |
| **Drowzee** | Dark Pulse, Brutal Swing, Lash Out |
| **Hypno** | Dark Pulse, Brutal Swing, Lash Out |
| **Krabby** | Heavy Slam, Steel Roller |
| **Kingler** | Heavy Slam, Steel Roller |
| **Voltorb** | Steel Beam, Steel Roller |
| **Electrode** | Steel Beam, Steel Roller |
| **Marowak** | Hex, Phantom Force, Poltergeist |
| **Koffing** | Mystical Fire, BurningJealousy, Temper Flare |
| **Weezing** | Mystical Fire, BurningJealousy, Temper Flare |
| **Seaking** | Supercell Slam |
| **Electabuzz** | Aura Sphere |
| **Pinsir** | StompingTantrum |
| **Lapras** | Breaking Swipe, Scale Shot |
| **Jolteon** | Rising Voltage |
| **Porygon** | Elec. Terrain, Rising Voltage |
| **Bayleef** | Draining Kiss, Misty Terrain, Play Rough |
| **Meganium** | Draining Kiss, Misty Terrain, Play Rough |
| **Quilava** | Mud Shot, Stealth Rock, Scorching Sands |
| **Typhlosion** | Mud Shot, Stealth Rock |
| **Typhlosion (F1)** | Mud Shot, Stealth Rock, Scorching Sands |
| **Croconaw** | Dark Pulse, Brutal Swing, Lash Out |
| **Feraligatr** | Dark Pulse |
| **Hoothoot** | Future Sight, Expanding Force, Psychic Noise |
| **Ledyba** | Aura Sphere |
| **Ledian** | Aura Sphere, Body Press |
| **Spinarak** | Dark Pulse, Brutal Swing, Lash Out |
| **Ariados** | Dark Pulse, Brutal Swing, Lash Out |
| **Bellossom** | Disarming Voice, Draining Kiss, Misty Terrain, Dazzling Gleam |
| **Sudowoodo** | Bullet Seed, Trailblaze |
| **Sunkern** | Mystical Fire, BurningJealousy, Temper Flare |
| **Sunflora** | Mystical Fire, BurningJealousy, Temper Flare |
| **Misdreavus** | Disarming Voice, Misty Terrain |
| **Wobbuffet** | Psychic Noise, Aura Sphere |
| **Granbull** | Body Press |
| **Shuckle** | Body Press |
| **Teddiursa** | Stealth Rock, StompingTantrum |
| **Ursaring** | Stealth Rock |
| **Slugma** | Meteor Beam |
| **Magcargo** | Meteor Beam |
| **Octillery** | Mystical Fire, BurningJealousy |
| **Mantine** | Flip Turn |
| **Porygon2** | Elec. Terrain, Rising Voltage |
| **Elekid** | Aura Sphere |
| **Masquerain** | Muddy Water, Brine |
| **Skitty** | Draining Kiss, Misty Terrain, Play Rough, Dazzling Gleam |
| **Delcatty** | Draining Kiss, Misty Terrain, Play Rough, Dazzling Gleam |
| **Plusle** | Mystical Fire, BurningJealousy |
| **Minun** | Haze, Avalanche |
| **Volbeat** | Rising Voltage, Supercell Slam |
| **Illumise** | Misty Terrain |
| **Wailmer** | Flip Turn |
| **Wailord** | Flip Turn |
| **Spoink** | Dark Pulse, Nasty Plot, Power Gem, Meteor Beam, Stealth Rock |
| **Grumpig** | Dark Pulse, Power Gem, Meteor Beam, Stealth Rock |
| **Cacnea** | Brutal Swing, Lash Out |
| **Cacturne** | Brutal Swing |
| **Swablu** | Draining Kiss, Misty Terrain |
| **Altaria** | Draining Kiss, Misty Terrain |
| **Seviper** | Nasty Plot, Stomping Tantrum |
| **Lunatone** | Disarming Voice, Draining Kiss, Misty Terrain, Dazzling Gleam |
| **Solrock** | Power Gem, Temper Flare |
| **Feebas** | Disarming Voice, Draining Kiss, Misty Terrain, Play Rough, Dazzling Gleam |
| **Milotic** | Misty Terrain, Play Rough |
| **Chimecho** | Steel Beam |
| **Absol** | Misty Terrain |
| **Glalie** | Rock Blast, Power Gem, Meteor Beam |
| **Clamperl** | Flip Turn |
| **Huntail** | Dark Pulse, Brutal Swing, Lash Out, Flip Turn |
| **Gorebyss** | Disarming Voice, Draining Kiss, Misty Terrain, Dazzling Gleam, Flip Turn |
| **Luvdisc** | Disarming Voice, Misty Terrain, Dazzling Gleam |
| **Jirachi** | Disarming Voice, Draining Kiss, Misty Terrain |
| **Shinx** | Dark Pulse, Brutal Swing, Lash Out |
| **Luxio** | Dark Pulse, Brutal Swing, Lash Out |
| **Luxray** | Dark Pulse, Brutal Swing, Lash Out |
| **Cranidos** | Breaking Swipe, Scale Shot |
| **Rampardos** | Dragon Dance, Scale Shot |
| **Cherubi** | Mystical Fire, BurningJealousy |
| **Cherrim** | Mystical Fire, BurningJealousy |
| **Mismagius** | Disarming Voice, Misty Terrain |
| **Chingling** | Steel Beam |
| **Spiritomb** | Mystical Fire |
| **Carnivine** | Heavy Slam, Dark Pulse, Throat Chop |
| **Lumineon** | Dazzling Gleam, Draining Kiss |
| **Mantyke** | Flip Turn |
| **Tangrowth** | Body Press |
| **Electivire** | Close Combat, Aura Sphere |
| **Yanmega** | Dragon Pulse |
| **Porygon-Z** | Elec. Terrain, Rising Voltage |
| **Probopass** | Elec. Terrain, Rising Voltage |
| **Dusknoir** | Close Combat, Body Press |
| **Uxie** | Disarming Voice, Misty Terrain |
| **Mesprit** | Disarming Voice, Misty Terrain |
| **Azelf** | Disarming Voice, Misty Terrain |
| **Cresselia** | Disarming Voice, Draining Kiss, Misty Terrain, Play Rough |
| **Servine** | Dragon Pulse, Breaking Swipe, Scale Shot |
| **Pignite** | Stealth Rock |
| **Emboar** | Stealth Rock |
| **Dewott** | Aura Sphere |
| **Samurott** | Close Combat, Aura Sphere, Body Press |
| **Samurott (F1)** | Aura Sphere |
| **Watchog** | Supercell Slam |
| **Munna** | Disarming Voice, Draining Kiss, Misty Terrain |
| **Musharna** | Disarming Voice, Draining Kiss, Misty Terrain, Psychic Noise |
| **Blitzle** | Mystical Fire, BurningJealousy, Temper Flare |
| **Zebstrika** | Flare Blitz, Mystical Fire, BurningJealousy, Temper Flare |
| **Roggenrola** | High Horsepower |
| **Boldore** | High Horsepower |
| **Gigalith** | High Horsepower |
| **Swoobat** | Psychic Noise |
| **Sawk** | Stomping Tantrum, Stealth Rock |
| **Petilil** | Disarming Voice, Draining Kiss, Misty Terrain, Dazzling Gleam |
| **Lilligant** | Disarming Voice, Draining Kiss, Misty Terrain |
| **Lilligant (F1)** | Disarming Voice, Draining Kiss, Misty Terrain, Dazzling Gleam |
| **Basculin (F1)** | Curse, Hex, Phantom Force, Poltergeist |
| **Basculin (F2)** | Curse, Hex, Phantom Force, Poltergeist |
| **Darumaka** | Temper Flare |
| **Darmanitan** | Temper Flare |
| **Maractus** | Mud Shot, Scorching Sands |
| **Cofagrigus** | Steel Beam |
| **Carracosta** | Body Press |
| **Gothita** | Hex |
| **Gothorita** | Hex |
| **Gothitelle** | Hex |
| **Ducklett** | Flip Turn |
| **Klink** | Rising Voltage |
| **Klang** | Elec. Terrain, Rising Voltage |
| **Klinklang** | Supercell Slam |
| **Tynamo** | Muddy Water, Water Pulse, Brine, Liquidation, Flip Turn, Chilling Water |
| **Eelektrik** | Muddy Water, Water Pulse, Brine, Liquidation, Flip Turn, Chilling Water |
| **Eelektross** | Hydro Pump, Water Pulse, Brine, Flip Turn, Chilling Water |
| **Elgyem** | Rising Voltage |
| **Beheeyem** | Psychic Noise, Rising Voltage |
| **Shelmet** | Dark Pulse, Nasty Plot, Brutal Swing, Lash Out |
| **Accelgor** | Dark Pulse, Nasty Plot, Brutal Swing, Lash Out |
| **Heatmor** | Steel Beam |
| **Flabébé** | Bullet Seed, Leaf Storm |
| **Flabébé (F1)** | Bullet Seed, Leaf Storm |
| **Flabébé (F2)** | Bullet Seed, Leaf Storm |
| **Flabébé (F3)** | Bullet Seed, Leaf Storm |
| **Flabébé (F4)** | Bullet Seed, Leaf Storm |
| **Floette** | Bullet Seed, Leaf Storm |
| **Floette (F1)** | Bullet Seed, Leaf Storm |
| **Floette (F2)** | Bullet Seed, Leaf Storm |
| **Floette (F3)** | Bullet Seed, Leaf Storm |
| **Floette (F4)** | Bullet Seed, Leaf Storm |
| **Florges** | Bullet Seed, Leaf Storm |
| **Florges (F1)** | Bullet Seed, Leaf Storm |
| **Florges (F2)** | Bullet Seed, Leaf Storm |
| **Florges (F3)** | Bullet Seed, Leaf Storm |
| **Florges (F4)** | Bullet Seed, Leaf Storm |
| **Lycanroc (F1)** | Throat Chop, Dark Pulse |
| **Drednaw** | Close Combat |
| **Skiddo** | Stealth Rock, Scorching Sands |
| **Gogoat** | Stealth Rock, Scorching Sands |
| **Lechonk** | Stealth Rock, StompingTantrum, Scorching Sands |
| **Oinkologne** | Stealth Rock, Scorching Sands |
| **Oinkologne (F1)** | Stealth Rock |
| **Tarountula** | Dark Pulse, Brutal Swing, Lash Out |
| **Spidops** | Dark Pulse, Brutal Swing, Lash Out |
| **Boltund** | Play Rough, Dazzling Gleam |
| **Spritzee** | Future Sight, Stored Power, Expanding Force, Psychic Noise |
| **Aromatisse** | Future Sight, Stored Power, Expanding Force, Psychic Noise |
| **Gumshoos** | Throat Chop, Dark Pulse |
| **Pyukumuku** | Endure, Encore |
| **Coalossal** | Steel Beam, Steel Roller |
| **Clobbopus** | Water Pulse, Flip Turn |
| **Grapploct** | Water Pulse, Flip Turn |
| **Armarouge** | Psychic Noise |
| **Fomantis** | Aura Sphere |
| **Lurantis** | Close Combat, Aura Sphere, Body Press |
| **Falinks** | Heavy Slam |
| **Mimikyu** | Poltergeist |
| **Goodra** | Brine |
| **Tsareena** | Close Combat, Body Press |
| **Aegislash** | Body Press |
| **Basculegion** | Poltergeist, Curse |
| **Basculegion (F1)** | Curse |
| **Aurorus** | Power Gem |
| **Inteleon** | Nasty Plot, Hex |
| **Ursaluna** | Stealth Rock |
| **Runerigus** | Scorching Sands |
| **Stonjourner** | Poltergeist, Phantom Force, Hex |
