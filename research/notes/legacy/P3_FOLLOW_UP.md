# Redux experiments · 16 December 2026

## Shopping Mall Nine

The [Heartfelt Gold and Unbound notes](UNBOUND_HEARTFELT_STATS.md) suggested teaching a tactic in an optional battle and rewarding the equipment needed to try it.

Diantha opens with Lv 44 Diancie. Her introduction names the Power Herb, warns that Meteor Beam can fire immediately and promises an Herb for winning. Protect can waste the shot, though Diancie still gains Special Attack. A Steel attacker must watch for Earth Power. The trainer reward uses the previously empty victory slot. The existing Gardevoirite script is unchanged. No gym setup moves were added.

Route 13 offers Solrock at a 10% rate in ordinary grass year-round at levels 39–42. It accepts TM17 Protect and learns SolarBeam at 45. That takes three to six levels from capture and leaves seven levels before Marlon’s Normal cap of 52. Rain halves SolarBeam damage. This is a usable opportunity, not a requirement to beat Marlon. The build checks the clue, equipment, moves, shop timing, catch and reward.

**Recorded before gameplay testing stopped.** In a controlled Castelia multi battle, the opponent had Diancie’s four moves and two Fire/Flying targets. The AI selected Meteor Beam on turn one, spent item 271, reached +1 Special Attack and dealt 27 damage with move 800. Without the Herb it chose Stealth Rock. These two outcomes do not establish a selection rate. The scripted single battle, prize delivery and player use remain unobserved.

The old battle fixture changed moves after the AI queued its command. Three AI checks failed with that timing. The updated fixture patches before send-out and checks the source of damage. Only the earlier controlled experiment and a static snapshot check cover this change. The full AI suite has not been rerun. The NDS build also reduces battle heap 19 from 0x10BD00 to 0x100000 to account for the larger program. The Castelia transition and Route 19 smoke checks passed before gameplay testing stopped.

## Facility review

`make audit-design` reads the compiled Subway and PWT archives. Of 7,136 sets, 82 originally had only status moves. The builder added a damaging option to 34 and retained 48 with indirect paths such as Toxic, Leech Seed, Nature Power or Perish Song. Five stranded Power Herbs became Sitrus Berries. The validator checks duplicate moves, Choice locks with a Trick or Switcheroo exception, damage category, Assault Vest, Black Sludge, Power Herb and Light Clay. It preserves support moves like Follow Me during the new repair.

The follow-up also checks whether a set can keep attacking after the opening turn. The compiled repairs include Iron Head and a Sitrus Berry on Durant (436), Moonblast on Mr. Mime (405) and Giga Impact on Lickilicky (506) in `a/2/1/1`. Smeargle (937) in `a/2/5/3` gets Swift through Sketch. The six archives contain 367 item and 609 move substitutions. The audit reads the resulting records without running battles.

Subway pool numbers sample early, middle, late and boss rosters. They do not identify an exact streak number. The audit counts each spread move against each possible partner after removing identical species and duplicate nonempty items. It credits type immunity first, then available guards. An exposed partner may have an ability or switch available. No AI decision or actual pairing is assumed.

| Pool | First entry | Sets | Type immune | Guard available | Exposed |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | Ivysaur | 68 | 55 | 114 | 617 |
| 100 | Gyarados | 53 | 64 | 24 | 521 |
| 200 | Pidgeot | 16 | 70 | 0 | 0 |
| 300 | Articuno | 23 | 79 | 2 | 27 |
| 324–329 | Boss pools | 5 each | 0 | 10 | 13 |

The guide gives two optional replay goals. Keep both leads standing while using Earthquake in Subway doubles. Win a second PWT bracket with an entirely different team. These are self-directed challenges without new game rewards.

## Blind run protocol

No participant observations were collected. The logger stores anonymous records locally under `build/blind-runs`. For a future first-time participant, use one code throughout all 16 gyms. Keep the guide and other players’ answers out of sight. Record each step only once.

1. At first gym entry run `python3 research/prep_playtest.py entry P01`. Record the build, mode, starter, highest party level and cash.
2. Before choosing the first move run `python3 research/prep_playtest.py before P01`. Record the player’s unprompted prediction in their own words.
3. After victory or stopping run `python3 research/prep_playtest.py finish P01`. Record the outcome, retries, catch-up minutes, berries and actual tool used.
4. `python3 research/prep_playtest.py report` lists completed observations and coverage. A missing record is never counted as zero retries.

## Cap and EXP checks

The NDS build path is available. With Unicorn 2 installed, `make payload` followed by `PYTHONPATH=. .venv/bin/python3 tools/check_exp_edges.py` checks the built Thumb routines. The original 264 checks passed across Easy, Normal and Challenge, 22 progression states and four EXP positions. The checks simulate save services, levels and a cubic growth curve. They include the Ghetsis flag, Johto badges, Victory Road Silver, both Hall of Fame flags and Red. They do not verify in-game EXP awards or native 3DS behavior. No matching 3DS cap scenario was present in the local replay catalog.

## Gym Guide

The [proposal](../redux/GYM_GUIDE_TIPS_PROPOSAL.md) led to 17 compiled briefing changes across 16 gyms including Skyla’s alternate line. The build checks text width, bank and line, tactical clues and a maximum of two named team members per gym briefing. Player comprehension and in-game presentation remain open.
