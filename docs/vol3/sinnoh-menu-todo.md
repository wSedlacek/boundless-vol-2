# Sinnoh menu TODO

## Hearthome Super Contests

Registration, practice and link contests are unavailable in Vol. III. The three receptionists explain this before party selection. The first visit with Mom and Keira, Fantina’s invitation and the Mild Poffin gift remain part of the story.

- [ ] Import the stage, dressing room, accessories, judges, score panels and animations from the supplied Reforged ROM. Read the original tile, palette, cell and animation data from `contest/graphic/contest_bg.narc` and `contest/graphic/contest_obj.narc`. Keep the graphics out of version control.
- [ ] Build the visual round around the selected Pokémon and its visible accessories. Use the 12 themes and 100 accessory weights from `contest/data/contest_data.narc`. Verify Poffins, condition, Scarves, the outfit from Mom and Keira’s Glitter Powder.
- [ ] Show all four contestants dancing, alternate the lead and backing roles, and synchronize the original step cues with both screens. Check touch and button input at normal speed on a New 3DS.
- [ ] Show the move category, effect, three judges, current Voltage and appeal order together during acting. Check Reforged’s move table, define the mapping for later moves, and test all four turns, ties and repeated moves.
- [ ] Restore the results ceremony and rank progression. Test all five categories and four ranks, ribbon persistence, portraits and repeat wins. Confirm that cancellation and soft reset never change the party or grant an award.
- [ ] Restore practice separately from ranked entry. Keep link-only services closed until multiplayer is supported.

## Pal Park

The Catching Show is unavailable. Keep the Route 221 lobby and Oak's visit accessible independently of the show.

- [ ] Decide how Vol. III should source the six entrants without a DS cartridge slot. Keep the player's party, stored Pokémon and Sinnoh box lock intact on cancellation or reset.
- [ ] Restore the park encounters, Park Balls, timer, scoring, results and rewards. Check both the normal exit and recovery from a save behind the counter before opening registration.

## Veilstone Game Corner

Veilstone uses Gen 5 reels with the original Reforged guide poses. A paid win can bring out Clefairy. The trainer ID seeds the cabinet shuffle. While the guide is present, a center line of Balls or sevens starts the bonus. Each round has 15 one-Coin spins. During a spin use Y, B and A for the left, middle and right reels, or touch the buttons. Follow the green lights except on a red moon.

- [x] Count consecutive completed rounds at the cabinet. Let the session end naturally after at least ten rounds to qualify. Quitting the machine forfeits an active streak.
- [x] Award TM64 once at the counter. Offer a PP Max to players who already have TM64. Keep a separate receipt for collection so a full Bag can be retried.
- [ ] Verify a ten-round run, a save and reload before collection, and a full Bag retry on hardware. Compare the Gen 5 opening spin and guide appearance rates against Reforged.

## Route traversal

- [ ] Play through all 17 mud slopes on Routes 207, 209, 210 and 228 and in Wayward Cave. Check a standing start, an uninterrupted bicycle approach, a mid-slope reversal and walking downhill. Confirm that the cyclist clears with the Cycling Road Pass on Route 207 and that every basin has a usable run-up.

## Battle Frontier

- [ ] Verify the Frontier screens on hardware in both display modes, including input timing, palette restoration after cancellation and a suspended challenge after a cold boot.
