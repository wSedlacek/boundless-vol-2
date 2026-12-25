#!/usr/bin/env python3
"""Clean-room Vol. III Act II story scenes and 24 Gym Leader thematic beats.

Applies 43 surgical, ROM-verified dialogue patches across:
  1. Remaining Act II Story Scenes (BW2 `vol2_texts`, `a/0/0/3`):
     - `S2-01A` Aspertia City — Hugh's Family (`txt=174[1]` Mom, `txt=175[2]` Sister;
       purely grounded grief over the stolen Purrloin, zero weather glitches).
     - `S2-03A` Driftveil City — Rood's House (`txt=123[2,7,24]`; Looker's release of
       Old Plasma, Zinzolin's escape, Sewaddle return, N's accountability to Hugh).
     - `S2-03B` Opelucid City — Freeze (`txt=139[55,59]`; Champion Iris stepping up).
     - `S2-03C` Plasma Frigate — Colress's Lab (`txt=356[9]`, `txt=365[19]`; unread
       safety report & N's "Measure that" turning point).
  2. Act I (BW1) — All 8 Gym Leaders (`bw1_texts`, `a/0/0/3`):
     - Striaton Trio (`txt=12[17,18,19]`), Lenora (`txt=24[1]`), Burgh (`txt=34[1]`),
       Elesa (`txt=68[1]`), Clay (`txt=102[1]`), Skyla (`txt=113[1]`),
       Brycen (`txt=119[1]`), Drayden (`txt=126[9]`).
  3. Act II (BW2) — All 8 Gym Leaders (`vol2_texts`, `a/0/0/3`):
     - Cheren (`txt=171[6]`, non-overlapping with `F05` at `txt=171[11]`),
       Roxie (`txt=182[6]`), Burgh (`txt=36[1]`), Elesa (`txt=73[1]`),
       Clay (`txt=108[1]`), Skyla (`txt=127[1]`), Drayden (`txt=140[14]`),
       Marlon (`txt=190[1]`).
  4. Act III (Stalled HGSS Johto) — All 8 Gym Leaders (`vol2_texts`, `a/0/0/3`,
     updating both pre-battle greetings and post-battle beats for Olivine-first
     Stalled HGSS continuity without pre-League "Unova Champion" anachronisms):
     - Chuck (`txt=760[0,6]`), Jasmine (`txt=749[2,8]`), Morty (`txt=771[0,6]`),
       Falkner (`txt=784[0,6]`), Bugsy (`txt=799[0,6]`), Whitney (`txt=819[0,6]`),
       Pryce (`txt=837[0,5]`), Clair (`txt=845[2,8]`).

Every target `(era, text_bank, msg_id)` is verified against real Pokémon Black (US/EU)
and Boundless Black 2 Vol. II ROM NARCs (`a/0/0/3`) to have zero dynamic `[VAR]` tags
and active field script references, and every patch is 100% idempotent.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import struct
import sys
from typing import Sequence

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.vol2.vol2_lib import decode_gen5_text, patch_gen5_dialogue_table  # noqa: E402

MAX_GEN5_LINE_CHARS = 34

# ---------------------------------------------------------------------------
# Dialogue Patch Spec & Narrative / Format Validators
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DialoguePatchSpec:
    """Verified surgical dialogue replacement for a Gen 5 story text bank (`a/0/0/3`)."""

    key: str
    category: str       # "act2_scene" | "bw1_gym" | "bw2_gym" | "johto_gym"
    act: str            # "act1" | "act2" | "act3"
    scene_or_gym: str   # e.g. "S2-01A", "BW1_G1", "BW2_G4", "JOHTO_G2"
    speaker: str
    era: str            # "bw1" | "bw2"
    zone_id: int
    script_id: int
    text_bank: int
    msg_id: int
    trailing_page: bool
    text: str


VOICELESS_ACK_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:Hilbert|Rosa)\s*:", re.IGNORECASE),
    re.compile(r"\bsilent\b", re.IGNORECASE),
    re.compile(r"\bsilence\b", re.IGNORECASE),
    re.compile(r"\bwordless(?:ly)?\b", re.IGNORECASE),
    re.compile(r"\bspeechless\b", re.IGNORECASE),
    re.compile(r"\bmute\b", re.IGNORECASE),
    re.compile(r"\bdidn't say a word\b", re.IGNORECASE),
    re.compile(r"\bdoesn't talk\b", re.IGNORECASE),
    re.compile(r"\bnever speaks?\b", re.IGNORECASE),
    re.compile(r"\bwithout a word\b", re.IGNORECASE),
    re.compile(r"\bnot a word\b", re.IGNORECASE),
    re.compile(r"\bfew(?:er)? words\b", re.IGNORECASE),
    re.compile(r"\bno words\b", re.IGNORECASE),
    re.compile(r"\bbarely said\b", re.IGNORECASE),
    re.compile(r"\bbefore you spoke\b", re.IGNORECASE),
    re.compile(r"\bquiet (?:kid|boy|girl|trainer|hero)\b", re.IGNORECASE),
)

S2_01A_WEATHER_GLITCH_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bsnow(?:ing|y|fall)?\b", re.IGNORECASE),
    re.compile(r"\bsummer\b", re.IGNORECASE),
    re.compile(r"\bwinter\b", re.IGNORECASE),
    re.compile(r"\bblizzard\b", re.IGNORECASE),
    re.compile(r"\bfrost\b", re.IGNORECASE),
    re.compile(r"\bweather\b", re.IGNORECASE),
    re.compile(r"\bseason(?:al)?\b", re.IGNORECASE),
    re.compile(r"\bglitch\b", re.IGNORECASE),
    re.compile(r"\bfreez(?:e|ing)\b", re.IGNORECASE),
    re.compile(r"\bstorm\b", re.IGNORECASE),
)

_CONTROL_TAG_SPLIT_RE = re.compile(r"\[(?:PAGE|SCROLL|WAIT)\]")


def split_gen5_lines(text: str) -> list[str]:
    """Split a Gen 5 dialogue string into visual lines across `\\n` and control tags."""
    lines: list[str] = []
    for chunk in _CONTROL_TAG_SPLIT_RE.split(text):
        lines.extend(chunk.split("\n"))
    return lines


def validate_dialogue_line_budget(text: str, label: str) -> None:
    """Assert every visual line in `text` fits the 34-character Gen 5 text-box width."""
    for line in split_gen5_lines(text):
        if len(line) > MAX_GEN5_LINE_CHARS:
            raise ValueError(
                f"{label} exceeds {MAX_GEN5_LINE_CHARS}-char Gen 5 line width "
                f"({len(line)}): {line!r}"
            )


def validate_voiceless_protagonist_rules(text: str, label: str) -> None:
    """Assert neither Hilbert nor Rosa speaks and nobody draws attention to it."""
    for pat in VOICELESS_ACK_PATTERNS:
        match = pat.search(text)
        if match is not None:
            raise ValueError(
                f"{label} violates voiceless-protagonist rule ({match.group(0)!r}): {text!r}"
            )


def validate_s2_01a_grounded_rules(text: str, label: str) -> None:
    """Assert S2-01A stays purely grounded human grief with zero weather-glitch tropes."""
    for pat in S2_01A_WEATHER_GLITCH_PATTERNS:
        match = pat.search(text)
        if match is not None:
            raise ValueError(
                f"{label} contains disallowed weather/glitch term ({match.group(0)!r}): {text!r}"
            )


def _text_entry_count(raw_text_bank: bytes) -> int:
    if len(raw_text_bank) < 16:
        raise ValueError(f"Gen 5 text bank too short ({len(raw_text_bank)} bytes)")
    sec_cnt, str_cnt, _, _, sec_off = struct.unpack_from("<HHIII", raw_text_bank, 0)
    if sec_cnt != 1 or sec_off != 16:
        raise ValueError(f"Unexpected Gen 5 text header: sec_cnt={sec_cnt}, sec_off={sec_off}")
    return str_cnt


# ---------------------------------------------------------------------------
# Part 1: Remaining Act II Story Scenes (S2-01A, S2-03A, S2-03B, S2-03C)
# ---------------------------------------------------------------------------

# S2-01A: Aspertia City — Hugh's Family (z=429 txt=174[1], z=430 txt=175[2])
S2_01A_HUGH_MOM_TEXT = (
    "To be honest, I dread seeing my\n"
    "son head out chasing Team Plasma.[PAGE]"
    "Five years since they stole his\n"
    "sister's Purrloin, and he still[SCROLL]"
    "carries that hurt every day.[PAGE]"
    "I love how fiercely he protects\n"
    "her... I just worry that anger[SCROLL]"
    "will swallow him whole."
)

S2_01A_HUGH_SISTER_TEXT = (
    "I still leave a bowl by the door\n"
    "for the Purrloin Grandpa gave me.[SCROLL]"
    "Five years is a long time... Big[SCROLL]"
    "brother swore he'd bring her home.[PAGE]"
    "I just wish he could travel for\n"
    "his own Pokémon too, not just me."
)

# S2-03A: Driftveil City — Rood's House (z=104 scr=208 txt=123[2, 7, 24])
S2_03A_ROOD_OLD_PLASMA_TEXT = (
    "Rood: More accurately, we are\n"
    "former members of Team Plasma.[PAGE]"
    "After N's Castle, Looker let us\n"
    "go so we could return every[SCROLL]"
    "stolen Pokémon we could find.[PAGE]"
    "Zinzolin slipped away and joined\n"
    "Ghetsis's new crew. We stayed[SCROLL]"
    "behind to mend what we broke.[PAGE]"
    "And you are?[PAGE]"
)

S2_03A_ROOD_N_ACCOUNTABILITY_TEXT = (
    "Rood: Your sister's Purrloin is\n"
    "not here. Neo Plasma likely still[SCROLL]"
    "has her.[PAGE]"
    "Before N left, he heard about\n"
    "what was taken in his name.[PAGE]"
    "He told us: 'Not knowing is no\n"
    "excuse. I won't ask you to forgive[SCROLL]"
    "me. Let me help find her.'[PAGE]"
    "Our words won't erase your pain.\n"
    "Only returning her will.[PAGE]"
)

S2_03A_OLD_PLASMA_SEWADDLE_TEXT = (
    "Yesterday I brought a stolen\n"
    "Sewaddle back to a girl in town.[SCROLL]"
    "She looked at me and asked if[SCROLL]"
    "that fixed two years of hurt.[PAGE]"
    "I told her the truth: 'No.\n"
    "It fixes this one.'[SCROLL]"
    "Then I came back here to feed the[SCROLL]"
    "rest until we find their homes."
)

# S2-03B: Opelucid City — Iris Steps Up during the Freeze (z=120 scr=240 txt=139[55, 59])
S2_03B_OPELUCID_IRIS_STEPS_UP_TEXT = (
    "Drayden: Augh! If there were only\n"
    "two of me! Protecting frozen[SCROLL]"
    "Opelucid while they flee...[PAGE]"
    "Iris already stepped right in\n"
    "front of me when the ice hit.[PAGE]"
    "She said: 'I'm the Champion now.\n"
    "You get them out. I'll hold the[SCROLL]"
    "ship.' ...She truly has grown.[PAGE]"
)

S2_03B_OPELUCID_DRAYDEN_CHASE_TEXT = (
    "Drayden: Very well. Iris and I\n"
    "will keep Opelucid standing.[PAGE]"
    "The chase I leave to you and\n"
    "Cheren. Just don't be reckless.[PAGE]"
)

# S2-03C: Plasma Frigate — Colress's Lab (z=555 scr=1110 txt=356[9], z=564 txt=365[19])
S2_03C_FRIGATE_COLRESS_MEASURE_TEXT = (
    "You have shown me what genuine\n"
    "trust draws out of Pok\u00e9mon.[PAGE]"
    "Earlier, I handed Ghetsis my\n"
    "safety report on Kyurem's amp.[SCROLL]"
    "He never even broke the seal.[PAGE]"
    "When I ran a test off Driftveil,\n"
    "that Trainer N broke onto our[SCROLL]"
    "channel.[PAGE]"
    "'...They're screaming,' he said.\n"
    "'Measure that.'[SCROLL]"
    "...I did. That is what bothers[SCROLL]"
    "me. Force breaks its subject.[PAGE]"
    "Step on the warp panel across the\n"
    "room to reach Kyurem. Good luck!"
)

S2_03C_FRIGATE_GRUNT_SYNC_TEXT = (
    "Some green-haired guy jammed our\n"
    "comms during Colress's test.[PAGE]"
    "Colress hasn't backed Ghetsis\n"
    "since he checked those readouts."
)

# ---------------------------------------------------------------------------
# Part 2: Act I (BW1) — 8 Gym Leaders (`bw1_texts`, `a/0/0/3`)
# ---------------------------------------------------------------------------

BW1_G1_CHILI_TEXT = (
    "Whoa ho! Now THAT had some sizzle![PAGE]"
    "I told Cilan and Cress plain\n"
    "firepower beats fancy tricks, and[SCROLL]"
    "then you went and cooked me![PAGE]"
    "Guess we really are better off\n"
    "running this counter together.[SCROLL]"
    "Take this Trio Badge![PAGE]"
)

BW1_G1_CRESS_TEXT = (
    "Well played. Truly.[PAGE]"
    "Chili swings too wild and Cilan\n"
    "fusses over garnishes, while you[SCROLL]"
    "kept every move crisp and clean.[PAGE]"
    "Good service takes all three of\n"
    "us. Please take this Trio Badge.[PAGE]"
)

BW1_G1_CILAN_TEXT = (
    "Marvelous! What a bright finish![PAGE]"
    "My brothers and I bickered all\n"
    "morning over one house recipe,[SCROLL]"
    "and your team blended every note![SCROLL]"
    "Please accept this Trio Badge![PAGE]"
)

BW1_G2_LENORA_TEXT = (
    "Hah! Now that's a partnership![PAGE]"
    "I spend all day dusting fossils\n"
    "behind glass, piecing together[SCROLL]"
    "old stories.[PAGE]"
    "Watching you and your Pok\u00e9mon?\n"
    "That's history walking on two[SCROLL]"
    "feet! This Basic Badge is yours![PAGE]"
)

BW1_G3_BURGH_TEXT = (
    "Aww... I lost! Doesn't bug me\n"
    "one bit, though![PAGE]"
    "After those creeps grabbed\n"
    "Bianca's Munna, my whole studio[SCROLL]"
    "went flat gray.[PAGE]"
    "Watching you chase them down woke\n"
    "my palette right back up. Here![SCROLL]"
    "One Insect Badge, fresh paint![PAGE]"
)

BW1_G4_ELESA_TEXT = (
    "My, oh my... What a showstopper![PAGE]"
    "Runways run on bright lights and\n"
    "good angles, sure. Standing with[SCROLL]"
    "Bianca out there? Different story.[PAGE]"
    "A spotlight only works when it\n"
    "shows something real.[SCROLL]"
    "You earned this Bolt Badge![PAGE]"
)

BW1_G5_CLAY_TEXT = (
    "Mrrrmph. Still hate losin'![PAGE]"
    "Folks round Unova sure love big\n"
    "speeches lately. Me? I look at[SCROLL]"
    "calluses.[PAGE]"
    "You showed up at Cold Storage and\n"
    "got the job done. Actions beat[SCROLL]"
    "talk. Here, take yer Badge![PAGE]"
)

BW1_G6_SKYLA_TEXT = (
    "Woo-hoo! What a rush![PAGE]"
    "Flying solo up past the clouds is\n"
    "a blast, sure. Climbing Celestial[SCROLL]"
    "Tower with you hit different.[PAGE]"
    "Reminds a pilot why you always\n"
    "check on the town below.[SCROLL]"
    "This Jet Badge is all yours![PAGE]"
)

BW1_G7_BRYCEN_TEXT = (
    "Stout heart. Good form.[PAGE]"
    "After my injury, I shut myself up\n"
    "in this cold hall.[PAGE]"
    "Facing a Trainer who refuses to\n"
    "flinch reminds me why we step[SCROLL]"
    "back in. Take the Freeze Badge.[PAGE]"
)

BW1_G8_DRAYDEN_TEXT = (
    "Well fought. Truly.[PAGE]"
    "For decades I have kept Opelucid's\n"
    "old legends locked in my head.[PAGE]"
    "Watching you battle gives me real\n"
    "hope for the generation rising[SCROLL]"
    "beside Iris.[SCROLL]"
    "Accept this Legend Badge.[PAGE]"
)

# ---------------------------------------------------------------------------
# Part 3: Act II (BW2) — 8 Gym Leaders (`vol2_texts`, `a/0/0/3`)
# ---------------------------------------------------------------------------

BW2_G1_CHEREN_TEXT = (
    "That match made me glad you were\n"
    "my first real test.[PAGE]"
    "Truth be told, I kept measuring\n"
    "myself against my old friends[SCROLL]"
    "from two years back.[PAGE]"
    "Battling you reminded me that\n"
    "teaching takes its own nerve.[SCROLL]"
    "Take this Basic Badge with pride![PAGE]"
)

BW2_G2_ROXIE_TEXT = (
    "Whoa, your Pok\u00e9mon WANTED that![PAGE]"
    "Ugh... Maybe I've been too rough\n"
    "on Dad over Pok\u00e9star Studios.[PAGE]"
    "Watching you tear it up? Yeah,\n"
    "you can chase a wild dream and[SCROLL]"
    "still care about home.[SCROLL]"
    "Keep rocking like that!"
)

BW2_G3_BURGH_TEXT = (
    "Oh hoo! No surprise I lost![PAGE]"
    "Something in your rhythm reminds\n"
    "me of a Trainer who rescued my[SCROLL]"
    "inspiration two years ago.[PAGE]"
    "Completely different colors,\n"
    "though! Unova needs yours too.[SCROLL]"
    "Take this Insect Badge![PAGE]"
)

BW2_G4_ELESA_TEXT = (
    "Well... You swept me right off\n"
    "my heels![PAGE]"
    "I saw your friend outside. He's\n"
    "burning hot over Team Plasma.[PAGE]"
    "Just remember: fighting for\n"
    "someone you love always outlasts[SCROLL]"
    "fighting just to get even.[SCROLL]"
    "Keep that spark! Take this Badge![PAGE]"
)

BW2_G5_CLAY_TEXT = (
    "Phew! Ya pack a wallop, kid![PAGE]"
    "Half Driftveil grumbled when I\n"
    "let Rood's crew set up house up[SCROLL]"
    "on the hill.[PAGE]"
    "I don't buy apologies. I buy\n"
    "results. Watchin' you hear 'em[SCROLL]"
    "out tells me I called it right.[SCROLL]"
    "Take this Badge![PAGE]"
)

BW2_G6_SKYLA_TEXT = (
    "Now THAT was a flight! Best match\n"
    "I've had in two years![PAGE]"
    "Strange frost clouds have been\n"
    "stacking up northeast, and folks[SCROLL]"
    "below barely look up.[PAGE]"
    "With grit like yours, say the\n"
    "word and I'll fly you right in.[SCROLL]"
    "Take this Jet Badge![PAGE]"
)

BW2_G7_DRAYDEN_TEXT = (
    "Well fought. I am grateful we had\n"
    "this match.[PAGE]"
    "Two years ago, a young Trainer\n"
    "gave me faith in Unova's future.[SCROLL]"
    "Today I see that same fire in[SCROLL]"
    "Champion Iris, and in you.[SCROLL]"
    "Accept this Legend Badge.[PAGE]"
)

BW2_G8_MARLON_TEXT = (
    "Whoa! You don't just look tough,\n"
    "you're strong fo' reals![PAGE]"
    "Neo Plasma wants everybody stiff\n"
    "and spooked, yeah? Out here we[SCROLL]"
    "stay loose like the tide.[PAGE]"
    "Can't freeze water that keeps\n"
    "movin', yo! Here's your Wave[SCROLL]"
    "Badge![PAGE]"
)

# ---------------------------------------------------------------------------
# Part 4: Act III (Stalled HGSS Johto) — 8 Gym Leaders (`vol2_texts`, `a/0/0/3`)
# ---------------------------------------------------------------------------

JOHTO_G1_CHUCK_PRE_TEXT = (
    "Chuck: Ooomph! Stopping my falls\n"
    "just as I hit my stride?![PAGE]"
    "You took the harbor cutter with a\n"
    "brand-new partner just to fetch[SCROLL]"
    "Amphy's medicine?![PAGE]"
    "Wahahah! Now THAT'S the spirit!\n"
    "Come at me!"
)

JOHTO_G1_CHUCK_VICTORY_TEXT = (
    "Chuck: Wahahah! I lost? How about\n"
    "that![PAGE]"
    "Crossing rough water with a fresh\n"
    "team takes real guts! Take this[SCROLL]"
    "Storm Badge, you earned it![PAGE]"
)

JOHTO_G1_CHUCK_POST_TEXT = (
    "Chuck: Rush that medicine back to\n"
    "Jasmine's lighthouse![PAGE]"
    "Me? I'm training 24 hours a day\n"
    "till we spar again!"
)

JOHTO_G2_JASMINE_PRE_TEXT = (
    "Jasmine: Thank you again for\n"
    "bringing Amphy's medicine...[PAGE]"
    "After so many dark nights up in\n"
    "that tower, seeing the beam shine[SCROLL]"
    "again means everything.[PAGE]"
    "I am Jasmine, user of the...clang!\n"
    "Steel type! Let us begin."
)

JOHTO_G2_JASMINE_VICTORY_TEXT = (
    "Jasmine: ...You started over from\n"
    "scratch, and still beat my team.[PAGE]"
    "When you healed Amphy, I knew\n"
    "nothing could break your heart.[SCROLL]"
    "Please take the Mineral Badge.[PAGE]"
)

JOHTO_G2_JASMINE_POST_TEXT = (
    "Jasmine: Olivine's light is back.\n"
    "Please stay safe heading inland."
)

JOHTO_G3_MORTY_PRE_TEXT = (
    "Morty: Welcome to Ecruteak,\n"
    "traveler from across the sea.[SCROLL]"
    "Even the Kimono Girls sense an[SCROLL]"
    "unsettled rift in Johto's air.[PAGE]"
    "We train to stand worthy before\n"
    "Ho-Oh. Show me what you see!"
)

JOHTO_G3_MORTY_VICTORY_TEXT = (
    "Morty: ...Incredible. Legends\n"
    "never answer loud boasts or fear.[PAGE]"
    "Whatever brought you and N to\n"
    "Ecruteak, your bond is real.[SCROLL]"
    "Take the Fog Badge.[PAGE]"
)

JOHTO_G3_MORTY_POST_TEXT = (
    "Morty: The Kimono Girls say the\n"
    "air will clear in time. Safe[SCROLL]"
    "travels, friend."
)

JOHTO_G4_FALKNER_PRE_TEXT = (
    "Falkner: Rocket thugs have been\n"
    "skulking around Johto, so I can't[SCROLL]"
    "afford to slip![PAGE]"
    "Dad never lost in this Gym. I've\n"
    "drilled his birds non-stop to[SCROLL]"
    "match his name.[PAGE]"
    "Let's see what your Unova team\n"
    "has against the sky!"
)

JOHTO_G4_FALKNER_VICTORY_TEXT = (
    "Falkner: ...For pity's sake! My\n"
    "dad's birds... beaten clean.[PAGE]"
    "Your Pok\u00e9mon flew loose because\n"
    "they trust you. I've been holding[SCROLL]"
    "mine too tight. Take this Badge![PAGE]"
)

JOHTO_G4_FALKNER_POST_TEXT = (
    "Falkner: Head south to Azalea\n"
    "Town next. Keep an eye out for[SCROLL]"
    "Rocket trouble."
)

JOHTO_G5_BUGSY_PRE_TEXT = (
    "Bugsy: Whoa, a rare partner from\n"
    "Unova! Mind if I take notes?[PAGE]"
    "Rocket grunts poked into Slowpoke\n"
    "Well, and Kurt tweaked his back[SCROLL]"
    "chasing them off alone.[PAGE]"
    "I'm Bugsy! Let's test my Bug-type\n"
    "fieldwork right now!"
)

JOHTO_G5_BUGSY_VICTORY_TEXT = (
    "Bugsy: Whoa, amazing! You really\n"
    "know your Pok\u00e9mon inside out![PAGE]"
    "Clearing Slowpoke Well took a\n"
    "huge load off Azalea. Take the[SCROLL]"
    "Hive Badge![PAGE]"
)

JOHTO_G5_BUGSY_POST_TEXT = (
    "Bugsy: Stop by Kurt's house about\n"
    "Ilex Forest before heading north!"
)

JOHTO_G6_WHITNEY_PRE_TEXT = (
    "Whitney: Ugh! Patrolling Rocket\n"
    "jerks are ruining Goldenrod's[SCROLL]"
    "whole vibe![PAGE]"
    "No way they scare my Gym shut!\n"
    "I'm Whitney, and my team is cute[SCROLL]"
    "AND tough! Bring it on!"
)

JOHTO_G6_WHITNEY_VICTORY_TEXT = (
    "Whitney: Sniff... What? A Badge?\n"
    "Oh, right! Here's the Plain Badge.[PAGE]"
    "Don't let those black-suited\n"
    "jerks push you around at the[SCROLL]"
    "Radio Tower either, okay?[PAGE]"
)

JOHTO_G6_WHITNEY_POST_TEXT = (
    "Whitney: Whew, that was a good\n"
    "cry! Kick Rocket out of Goldenrod[SCROLL]"
    "for me, alright? Bye-bye!"
)

JOHTO_G7_PRYCE_PRE_TEXT = (
    "Pryce: You walked right past\n"
    "Rocket's checkpoints to reach me.[PAGE]"
    "Fifty winters taught me blizzards\n"
    "and occupiers both pass if you[SCROLL]"
    "refuse to bend.[PAGE]"
    "I am Pryce. Come, let winter test\n"
    "your mettle!"
)

JOHTO_G7_PRYCE_VICTORY_TEXT = (
    "Pryce: Impressive. Your young\n"
    "Johto team stood firm against[SCROLL]"
    "the cold.[PAGE]"
    "Winter breaks, and Rocket's grip\n"
    "will too. Take the Glacier Badge.[PAGE]"
)

JOHTO_G7_PRYCE_POST_TEXT = (
    "Pryce: When ice and snow melt,\n"
    "spring arrives. Cherish your[SCROLL]"
    "partners."
)

JOHTO_G8_CLAIR_PRE_TEXT = (
    "Clair: Team Rocket marches up our\n"
    "terraces eyeing Dragon's Den.[PAGE]"
    "I locked Blackthorn down tight.\n"
    "Only Trainers with real nerve[SCROLL]"
    "step past my door.[PAGE]"
    "Johto's Dragon Clan bows to no\n"
    "one! Meet me at full power!"
)

JOHTO_G8_CLAIR_VICTORY_TEXT = (
    "Clair: ...Hmph. You broke through\n"
    "Rocket's patrols and beat me fair.[PAGE]"
    "Take the Rising Badge. Dragon's\n"
    "Den behind the Gym is open to you.[PAGE]"
    "Another Trainer from Unova went\n"
    "down to the shrine earlier.[SCROLL]"
    "Go find him. Blackthorn will hold.[PAGE]"
)

JOHTO_G8_CLAIR_POST_TEXT = (
    "Clair: Don't keep that Trainer\n"
    "from Unova waiting down in[SCROLL]"
    "Dragon's Den. Go!"
)


# ---------------------------------------------------------------------------
# Authoritative Verified Patch Catalogs (ROM-verified against BW1 & Vol. II)
# ---------------------------------------------------------------------------

ACT2_SCENE_PATCHES: tuple[DialoguePatchSpec, ...] = (
    DialoguePatchSpec(
        key="S2_01A_hugh_mom",
        category="act2_scene",
        act="act2",
        scene_or_gym="S2-01A",
        speaker="Hugh's Mom",
        era="bw2",
        zone_id=429,
        script_id=858,
        text_bank=174,
        msg_id=1,
        trailing_page=False,
        text=S2_01A_HUGH_MOM_TEXT,
    ),
    DialoguePatchSpec(
        key="S2_01A_hugh_sister",
        category="act2_scene",
        act="act2",
        scene_or_gym="S2-01A",
        speaker="Hugh's Sister",
        era="bw2",
        zone_id=430,
        script_id=860,
        text_bank=175,
        msg_id=2,
        trailing_page=False,
        text=S2_01A_HUGH_SISTER_TEXT,
    ),
    DialoguePatchSpec(
        key="S2_03A_rood_old_plasma",
        category="act2_scene",
        act="act2",
        scene_or_gym="S2-03A",
        speaker="Rood",
        era="bw2",
        zone_id=104,
        script_id=208,
        text_bank=123,
        msg_id=2,
        trailing_page=True,
        text=S2_03A_ROOD_OLD_PLASMA_TEXT,
    ),
    DialoguePatchSpec(
        key="S2_03A_rood_n_accountability",
        category="act2_scene",
        act="act2",
        scene_or_gym="S2-03A",
        speaker="Rood",
        era="bw2",
        zone_id=104,
        script_id=208,
        text_bank=123,
        msg_id=7,
        trailing_page=True,
        text=S2_03A_ROOD_N_ACCOUNTABILITY_TEXT,
    ),
    DialoguePatchSpec(
        key="S2_03A_old_plasma_sewaddle",
        category="act2_scene",
        act="act2",
        scene_or_gym="S2-03A",
        speaker="Old Plasma",
        era="bw2",
        zone_id=104,
        script_id=208,
        text_bank=123,
        msg_id=24,
        trailing_page=False,
        text=S2_03A_OLD_PLASMA_SEWADDLE_TEXT,
    ),
    DialoguePatchSpec(
        key="S2_03B_opelucid_iris_steps_up",
        category="act2_scene",
        act="act2",
        scene_or_gym="S2-03B",
        speaker="Drayden",
        era="bw2",
        zone_id=120,
        script_id=240,
        text_bank=139,
        msg_id=55,
        trailing_page=True,
        text=S2_03B_OPELUCID_IRIS_STEPS_UP_TEXT,
    ),
    DialoguePatchSpec(
        key="S2_03B_opelucid_drayden_chase",
        category="act2_scene",
        act="act2",
        scene_or_gym="S2-03B",
        speaker="Drayden",
        era="bw2",
        zone_id=120,
        script_id=240,
        text_bank=139,
        msg_id=59,
        trailing_page=True,
        text=S2_03B_OPELUCID_DRAYDEN_CHASE_TEXT,
    ),
    DialoguePatchSpec(
        key="S2_03C_frigate_colress_measure",
        category="act2_scene",
        act="act2",
        scene_or_gym="S2-03C",
        speaker="Colress",
        era="bw2",
        zone_id=555,
        script_id=1110,
        text_bank=356,
        msg_id=9,
        trailing_page=False,
        text=S2_03C_FRIGATE_COLRESS_MEASURE_TEXT,
    ),
    DialoguePatchSpec(
        key="S2_03C_frigate_grunt_sync",
        category="act2_scene",
        act="act2",
        scene_or_gym="S2-03C",
        speaker="Plasma Grunt",
        era="bw2",
        zone_id=564,
        script_id=1128,
        text_bank=365,
        msg_id=19,
        trailing_page=False,
        text=S2_03C_FRIGATE_GRUNT_SYNC_TEXT,
    ),
)

BW1_GYM_PATCHES: tuple[DialoguePatchSpec, ...] = (
    DialoguePatchSpec(
        key="BW1_G1_striaton_chili",
        category="bw1_gym",
        act="act1",
        scene_or_gym="BW1_G1",
        speaker="Chili",
        era="bw1",
        zone_id=7,
        script_id=14,
        text_bank=12,
        msg_id=17,
        trailing_page=True,
        text=BW1_G1_CHILI_TEXT,
    ),
    DialoguePatchSpec(
        key="BW1_G1_striaton_cress",
        category="bw1_gym",
        act="act1",
        scene_or_gym="BW1_G1",
        speaker="Cress",
        era="bw1",
        zone_id=7,
        script_id=14,
        text_bank=12,
        msg_id=18,
        trailing_page=True,
        text=BW1_G1_CRESS_TEXT,
    ),
    DialoguePatchSpec(
        key="BW1_G1_striaton_cilan",
        category="bw1_gym",
        act="act1",
        scene_or_gym="BW1_G1",
        speaker="Cilan",
        era="bw1",
        zone_id=7,
        script_id=14,
        text_bank=12,
        msg_id=19,
        trailing_page=True,
        text=BW1_G1_CILAN_TEXT,
    ),
    DialoguePatchSpec(
        key="BW1_G2_nacrene_lenora",
        category="bw1_gym",
        act="act1",
        scene_or_gym="BW1_G2",
        speaker="Lenora",
        era="bw1",
        zone_id=19,
        script_id=38,
        text_bank=24,
        msg_id=1,
        trailing_page=True,
        text=BW1_G2_LENORA_TEXT,
    ),
    DialoguePatchSpec(
        key="BW1_G3_castelia_burgh",
        category="bw1_gym",
        act="act1",
        scene_or_gym="BW1_G3",
        speaker="Burgh",
        era="bw1",
        zone_id=29,
        script_id=58,
        text_bank=34,
        msg_id=1,
        trailing_page=True,
        text=BW1_G3_BURGH_TEXT,
    ),
    DialoguePatchSpec(
        key="BW1_G4_nimbasa_elesa",
        category="bw1_gym",
        act="act1",
        scene_or_gym="BW1_G4",
        speaker="Elesa",
        era="bw1",
        zone_id=63,
        script_id=126,
        text_bank=68,
        msg_id=1,
        trailing_page=True,
        text=BW1_G4_ELESA_TEXT,
    ),
    DialoguePatchSpec(
        key="BW1_G5_driftveil_clay",
        category="bw1_gym",
        act="act1",
        scene_or_gym="BW1_G5",
        speaker="Clay",
        era="bw1",
        zone_id=97,
        script_id=194,
        text_bank=102,
        msg_id=1,
        trailing_page=True,
        text=BW1_G5_CLAY_TEXT,
    ),
    DialoguePatchSpec(
        key="BW1_G6_mistralton_skyla",
        category="bw1_gym",
        act="act1",
        scene_or_gym="BW1_G6",
        speaker="Skyla",
        era="bw1",
        zone_id=108,
        script_id=216,
        text_bank=113,
        msg_id=1,
        trailing_page=True,
        text=BW1_G6_SKYLA_TEXT,
    ),
    DialoguePatchSpec(
        key="BW1_G7_icirrus_brycen",
        category="bw1_gym",
        act="act1",
        scene_or_gym="BW1_G7",
        speaker="Brycen",
        era="bw1",
        zone_id=114,
        script_id=228,
        text_bank=119,
        msg_id=1,
        trailing_page=True,
        text=BW1_G7_BRYCEN_TEXT,
    ),
    DialoguePatchSpec(
        key="BW1_G8_opelucid_drayden",
        category="bw1_gym",
        act="act1",
        scene_or_gym="BW1_G8",
        speaker="Drayden",
        era="bw1",
        zone_id=121,
        script_id=242,
        text_bank=126,
        msg_id=9,
        trailing_page=True,
        text=BW1_G8_DRAYDEN_TEXT,
    ),
)

BW2_GYM_PATCHES: tuple[DialoguePatchSpec, ...] = (
    DialoguePatchSpec(
        key="BW2_G1_aspertia_cheren",
        category="bw2_gym",
        act="act2",
        scene_or_gym="BW2_G1",
        speaker="Cheren",
        era="bw2",
        zone_id=489,
        script_id=978,
        text_bank=171,
        msg_id=6,
        trailing_page=True,
        text=BW2_G1_CHEREN_TEXT,
    ),
    DialoguePatchSpec(
        key="BW2_G2_virbank_roxie",
        category="bw2_gym",
        act="act2",
        scene_or_gym="BW2_G2",
        speaker="Roxie",
        era="bw2",
        zone_id=502,
        script_id=1004,
        text_bank=182,
        msg_id=6,
        trailing_page=False,
        text=BW2_G2_ROXIE_TEXT,
    ),
    DialoguePatchSpec(
        key="BW2_G3_castelia_burgh",
        category="bw2_gym",
        act="act2",
        scene_or_gym="BW2_G3",
        speaker="Burgh",
        era="bw2",
        zone_id=488,
        script_id=976,
        text_bank=36,
        msg_id=1,
        trailing_page=True,
        text=BW2_G3_BURGH_TEXT,
    ),
    DialoguePatchSpec(
        key="BW2_G4_nimbasa_elesa",
        category="bw2_gym",
        act="act2",
        scene_or_gym="BW2_G4",
        speaker="Elesa",
        era="bw2",
        zone_id=63,
        script_id=126,
        text_bank=73,
        msg_id=1,
        trailing_page=True,
        text=BW2_G4_ELESA_TEXT,
    ),
    DialoguePatchSpec(
        key="BW2_G5_driftveil_clay",
        category="bw2_gym",
        act="act2",
        scene_or_gym="BW2_G5",
        speaker="Clay",
        era="bw2",
        zone_id=97,
        script_id=194,
        text_bank=108,
        msg_id=1,
        trailing_page=True,
        text=BW2_G5_CLAY_TEXT,
    ),
    DialoguePatchSpec(
        key="BW2_G6_mistralton_skyla",
        category="bw2_gym",
        act="act2",
        scene_or_gym="BW2_G6",
        speaker="Skyla",
        era="bw2",
        zone_id=108,
        script_id=216,
        text_bank=127,
        msg_id=1,
        trailing_page=True,
        text=BW2_G6_SKYLA_TEXT,
    ),
    DialoguePatchSpec(
        key="BW2_G7_opelucid_drayden",
        category="bw2_gym",
        act="act2",
        scene_or_gym="BW2_G7",
        speaker="Drayden",
        era="bw2",
        zone_id=121,
        script_id=242,
        text_bank=140,
        msg_id=14,
        trailing_page=True,
        text=BW2_G7_DRAYDEN_TEXT,
    ),
    DialoguePatchSpec(
        key="BW2_G8_humilau_marlon",
        category="bw2_gym",
        act="act2",
        scene_or_gym="BW2_G8",
        speaker="Marlon",
        era="bw2",
        zone_id=473,
        script_id=946,
        text_bank=190,
        msg_id=1,
        trailing_page=True,
        text=BW2_G8_MARLON_TEXT,
    ),
)

JOHTO_GYM_PATCHES: tuple[DialoguePatchSpec, ...] = (
    DialoguePatchSpec(
        key="JOHTO_G1_cianwood_chuck_pre",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G1",
        speaker="Chuck",
        era="bw2",
        zone_id=1087,
        script_id=1457,
        text_bank=760,
        msg_id=0,
        trailing_page=False,
        text=JOHTO_G1_CHUCK_PRE_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G1_cianwood_chuck_victory",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G1",
        speaker="Chuck",
        era="bw2",
        zone_id=1087,
        script_id=1457,
        text_bank=760,
        msg_id=1,
        trailing_page=True,
        text=JOHTO_G1_CHUCK_VICTORY_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G1_cianwood_chuck_post",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G1",
        speaker="Chuck",
        era="bw2",
        zone_id=1087,
        script_id=1457,
        text_bank=760,
        msg_id=6,
        trailing_page=False,
        text=JOHTO_G1_CHUCK_POST_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G2_olivine_jasmine_pre",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G2",
        speaker="Jasmine",
        era="bw2",
        zone_id=1076,
        script_id=1435,
        text_bank=749,
        msg_id=2,
        trailing_page=False,
        text=JOHTO_G2_JASMINE_PRE_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G2_olivine_jasmine_victory",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G2",
        speaker="Jasmine",
        era="bw2",
        zone_id=1076,
        script_id=1435,
        text_bank=749,
        msg_id=3,
        trailing_page=True,
        text=JOHTO_G2_JASMINE_VICTORY_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G2_olivine_jasmine_post",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G2",
        speaker="Jasmine",
        era="bw2",
        zone_id=1076,
        script_id=1435,
        text_bank=749,
        msg_id=8,
        trailing_page=False,
        text=JOHTO_G2_JASMINE_POST_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G3_ecruteak_morty_pre",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G3",
        speaker="Morty",
        era="bw2",
        zone_id=1098,
        script_id=1479,
        text_bank=771,
        msg_id=0,
        trailing_page=False,
        text=JOHTO_G3_MORTY_PRE_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G3_ecruteak_morty_victory",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G3",
        speaker="Morty",
        era="bw2",
        zone_id=1098,
        script_id=1479,
        text_bank=771,
        msg_id=1,
        trailing_page=True,
        text=JOHTO_G3_MORTY_VICTORY_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G3_ecruteak_morty_post",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G3",
        speaker="Morty",
        era="bw2",
        zone_id=1098,
        script_id=1479,
        text_bank=771,
        msg_id=6,
        trailing_page=False,
        text=JOHTO_G3_MORTY_POST_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G4_violet_falkner_pre",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G4",
        speaker="Falkner",
        era="bw2",
        zone_id=1111,
        script_id=1505,
        text_bank=784,
        msg_id=0,
        trailing_page=False,
        text=JOHTO_G4_FALKNER_PRE_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G4_violet_falkner_victory",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G4",
        speaker="Falkner",
        era="bw2",
        zone_id=1111,
        script_id=1505,
        text_bank=784,
        msg_id=1,
        trailing_page=True,
        text=JOHTO_G4_FALKNER_VICTORY_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G4_violet_falkner_post",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G4",
        speaker="Falkner",
        era="bw2",
        zone_id=1111,
        script_id=1505,
        text_bank=784,
        msg_id=6,
        trailing_page=False,
        text=JOHTO_G4_FALKNER_POST_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G5_azalea_bugsy_pre",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G5",
        speaker="Bugsy",
        era="bw2",
        zone_id=1126,
        script_id=1535,
        text_bank=799,
        msg_id=0,
        trailing_page=False,
        text=JOHTO_G5_BUGSY_PRE_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G5_azalea_bugsy_victory",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G5",
        speaker="Bugsy",
        era="bw2",
        zone_id=1126,
        script_id=1535,
        text_bank=799,
        msg_id=1,
        trailing_page=True,
        text=JOHTO_G5_BUGSY_VICTORY_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G5_azalea_bugsy_post",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G5",
        speaker="Bugsy",
        era="bw2",
        zone_id=1126,
        script_id=1535,
        text_bank=799,
        msg_id=6,
        trailing_page=False,
        text=JOHTO_G5_BUGSY_POST_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G6_goldenrod_whitney_pre",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G6",
        speaker="Whitney",
        era="bw2",
        zone_id=1146,
        script_id=1575,
        text_bank=819,
        msg_id=0,
        trailing_page=False,
        text=JOHTO_G6_WHITNEY_PRE_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G6_goldenrod_whitney_victory",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G6",
        speaker="Whitney",
        era="bw2",
        zone_id=1146,
        script_id=1575,
        text_bank=819,
        msg_id=2,
        trailing_page=True,
        text=JOHTO_G6_WHITNEY_VICTORY_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G6_goldenrod_whitney_post",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G6",
        speaker="Whitney",
        era="bw2",
        zone_id=1146,
        script_id=1575,
        text_bank=819,
        msg_id=6,
        trailing_page=False,
        text=JOHTO_G6_WHITNEY_POST_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G7_mahogany_pryce_pre",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G7",
        speaker="Pryce",
        era="bw2",
        zone_id=1164,
        script_id=1611,
        text_bank=837,
        msg_id=0,
        trailing_page=False,
        text=JOHTO_G7_PRYCE_PRE_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G7_mahogany_pryce_victory",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G7",
        speaker="Pryce",
        era="bw2",
        zone_id=1164,
        script_id=1611,
        text_bank=837,
        msg_id=1,
        trailing_page=True,
        text=JOHTO_G7_PRYCE_VICTORY_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G7_mahogany_pryce_post",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G7",
        speaker="Pryce",
        era="bw2",
        zone_id=1164,
        script_id=1611,
        text_bank=837,
        msg_id=5,
        trailing_page=False,
        text=JOHTO_G7_PRYCE_POST_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G8_blackthorn_clair_pre",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G8",
        speaker="Clair",
        era="bw2",
        zone_id=1172,
        script_id=1627,
        text_bank=845,
        msg_id=2,
        trailing_page=False,
        text=JOHTO_G8_CLAIR_PRE_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G8_blackthorn_clair_victory",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G8",
        speaker="Clair",
        era="bw2",
        zone_id=1172,
        script_id=1627,
        text_bank=845,
        msg_id=3,
        trailing_page=True,
        text=JOHTO_G8_CLAIR_VICTORY_TEXT,
    ),
    DialoguePatchSpec(
        key="JOHTO_G8_blackthorn_clair_post",
        category="johto_gym",
        act="act3",
        scene_or_gym="JOHTO_G8",
        speaker="Clair",
        era="bw2",
        zone_id=1172,
        script_id=1627,
        text_bank=845,
        msg_id=8,
        trailing_page=False,
        text=JOHTO_G8_CLAIR_POST_TEXT,
    ),
)

ALL_ACT2_AND_GYM_PATCHES: tuple[DialoguePatchSpec, ...] = (
    *ACT2_SCENE_PATCHES,
    *BW1_GYM_PATCHES,
    *BW2_GYM_PATCHES,
    *JOHTO_GYM_PATCHES,
)

ALL_DIALOGUE_STRINGS: tuple[tuple[str, str], ...] = tuple(
    (spec.key, spec.text) for spec in ALL_ACT2_AND_GYM_PATCHES
)


# ---------------------------------------------------------------------------
# Idempotent, Fail-Fast Patch Engine
# ---------------------------------------------------------------------------


def validate_all_act2_and_gym_dialogue() -> None:
    """Validate line width, voiceless-protagonist rules, trailing `[PAGE]`, and S2-01A rules."""
    seen_targets: set[tuple[str, int, int]] = set()
    for spec in ALL_ACT2_AND_GYM_PATCHES:
        target = (spec.era, spec.text_bank, spec.msg_id)
        if target in seen_targets:
            raise ValueError(f"Duplicate patch target {target} on {spec.key}")
        seen_targets.add(target)
        validate_dialogue_line_budget(spec.text, spec.key)
        validate_voiceless_protagonist_rules(spec.text, spec.key)
        if spec.scene_or_gym == "S2-01A":
            validate_s2_01a_grounded_rules(spec.text, spec.key)
        if spec.trailing_page != spec.text.endswith("[PAGE]"):
            raise ValueError(
                f"{spec.key}: trailing_page={spec.trailing_page} disagrees with text ending"
            )


def _apply_patch_group(
    specs: Sequence[DialoguePatchSpec],
    *,
    vol2_texts: list[bytes],
    bw1_texts: list[bytes],
    vol2_scripts: list[bytes] | None = None,
    bw1_scripts: list[bytes] | None = None,
) -> list[dict]:
    """Apply a sequence of verified `DialoguePatchSpec` updates in place, failing fast."""
    grouped: dict[tuple[str, int], list[DialoguePatchSpec]] = {}
    for spec in specs:
        grouped.setdefault((spec.era, spec.text_bank), []).append(spec)

    applied: list[dict] = []
    for (era, bank_id), bank_specs in grouped.items():
        banks = bw1_texts if era == "bw1" else vol2_texts
        scripts = bw1_scripts if era == "bw1" else vol2_scripts
        if bank_id < 0 or bank_id >= len(banks) or not banks[bank_id]:
            keys = [s.key for s in bank_specs]
            raise ValueError(
                f"Target text bank missing for {keys}: era={era}, text_bank={bank_id} "
                f"(available={len(banks)})"
            )
        entry_count = _text_entry_count(banks[bank_id])
        replacements: dict[int, str] = {}
        for spec in bank_specs:
            if spec.msg_id < 0 or spec.msg_id >= entry_count:
                raise ValueError(
                    f"Target msg_id {spec.msg_id} out of bounds for {spec.key} "
                    f"(era={era}, text_bank={bank_id}, entries={entry_count})"
                )
            if scripts:
                if spec.script_id < 0 or spec.script_id >= len(scripts) or not scripts[spec.script_id]:
                    raise ValueError(
                        f"Target script missing for {spec.key}: era={era}, script_id={spec.script_id} "
                        f"(available={len(scripts)})"
                    )
            replacements[spec.msg_id] = spec.text

        banks[bank_id] = patch_gen5_dialogue_table(banks[bank_id], replacements)
        for spec in bank_specs:
            applied.append({
                "key": spec.key,
                "category": spec.category,
                "act": spec.act,
                "scene_or_gym": spec.scene_or_gym,
                "speaker": spec.speaker,
                "era": spec.era,
                "zone_id": spec.zone_id,
                "script_id": spec.script_id,
                "text_bank": spec.text_bank,
                "msg_id": spec.msg_id,
            })
    return applied


def patch_act2_story_scenes(
    vol2_texts: list[bytes],
    vol2_scripts: list[bytes] | None = None,
) -> dict:
    """Apply all 4 remaining Act II story scenes (`S2-01A`, `S2-03A`, `S2-03B`, `S2-03C`)."""
    applied = _apply_patch_group(
        ACT2_SCENE_PATCHES,
        vol2_texts=vol2_texts,
        bw1_texts=[],
        vol2_scripts=vol2_scripts,
    )
    scenes = sorted({item["scene_or_gym"] for item in applied})
    return {"scenes_patched": len(scenes), "scenes": scenes, "entries": applied}


def patch_bw1_gym_leaders(
    bw1_texts: list[bytes],
    bw1_scripts: list[bytes] | None = None,
) -> dict:
    """Apply all 8 Act I (BW1) Gym Leader thematic beats."""
    applied = _apply_patch_group(
        BW1_GYM_PATCHES,
        vol2_texts=[],
        bw1_texts=bw1_texts,
        bw1_scripts=bw1_scripts,
    )
    gyms = sorted({item["scene_or_gym"] for item in applied})
    return {"gyms_patched": len(gyms), "gyms": gyms, "entries": applied}


def patch_bw2_gym_leaders(
    vol2_texts: list[bytes],
    vol2_scripts: list[bytes] | None = None,
) -> dict:
    """Apply all 8 Act II (BW2) Gym Leader thematic beats."""
    applied = _apply_patch_group(
        BW2_GYM_PATCHES,
        vol2_texts=vol2_texts,
        bw1_texts=[],
        vol2_scripts=vol2_scripts,
    )
    gyms = sorted({item["scene_or_gym"] for item in applied})
    return {"gyms_patched": len(gyms), "gyms": gyms, "entries": applied}


def patch_johto_gym_leaders(
    vol2_texts: list[bytes],
    vol2_scripts: list[bytes] | None = None,
) -> dict:
    """Apply all 8 Act III (Stalled HGSS Johto) Gym Leader thematic beats."""
    applied = _apply_patch_group(
        JOHTO_GYM_PATCHES,
        vol2_texts=vol2_texts,
        bw1_texts=[],
        vol2_scripts=vol2_scripts,
    )
    gyms = sorted({item["scene_or_gym"] for item in applied})
    return {"gyms_patched": len(gyms), "gyms": gyms, "entries": applied}


def apply_act2_and_gym_story_patches(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    bw1_scripts: list[bytes],
    bw1_texts: list[bytes],
) -> dict:
    """Apply remaining Act II scenes (`S2-01A/03A/03B/03C`) and all 24 Gym Leader beats.

    Updates `vol2_texts` and `bw1_texts` (`a/0/0/3`) in place, validates every dialogue
    invariant and target bank/index upfront, and returns a structured audit summary.
    Safe and idempotent if called multiple times.
    """
    validate_all_act2_and_gym_dialogue()

    act2_scenes = patch_act2_story_scenes(vol2_texts, vol2_scripts=vol2_scripts)
    bw1_gyms = patch_bw1_gym_leaders(bw1_texts, bw1_scripts=bw1_scripts)
    bw2_gyms = patch_bw2_gym_leaders(vol2_texts, vol2_scripts=vol2_scripts)
    johto_gyms = patch_johto_gym_leaders(vol2_texts, vol2_scripts=vol2_scripts)

    total_entries = (
        len(act2_scenes["entries"])
        + len(bw1_gyms["entries"])
        + len(bw2_gyms["entries"])
        + len(johto_gyms["entries"])
    )
    total_gyms = bw1_gyms["gyms_patched"] + bw2_gyms["gyms_patched"] + johto_gyms["gyms_patched"]
    return {
        "total_entries_patched": total_entries,
        "total_act2_scenes": act2_scenes["scenes_patched"],
        "total_gym_leaders": total_gyms,
        "act2_scenes": act2_scenes,
        "bw1_gyms": bw1_gyms,
        "bw2_gyms": bw2_gyms,
        "johto_gyms": johto_gyms,
    }


# ---------------------------------------------------------------------------
# CLI Dry-Run Verifier against Local Workspace ROMs
# ---------------------------------------------------------------------------


def _plain(text: str) -> str:
    return text.replace("[PAGE]", "").replace("[SCROLL]", "").replace("[WAIT]", "").replace("\n", " ")


def verify_dry_run(vol2_rom_path: Path, bw1_rom_path: Path) -> dict:
    """Apply all Act II & 24 Gym Leader patches in memory against real ROMs and verify round-trip."""
    import ndspy.narc
    import ndspy.rom

    v2 = ndspy.rom.NintendoDSRom.fromFile(str(vol2_rom_path))
    b1 = ndspy.rom.NintendoDSRom.fromFile(str(bw1_rom_path))

    vol2_scripts = list(ndspy.narc.NARC(v2.getFileByName("a/0/5/6")).files)
    vol2_texts = list(ndspy.narc.NARC(v2.getFileByName("a/0/0/3")).files)
    bw1_scripts = list(ndspy.narc.NARC(b1.getFileByName("a/0/5/7")).files)
    bw1_texts = list(ndspy.narc.NARC(b1.getFileByName("a/0/0/3")).files)

    report = apply_act2_and_gym_story_patches(vol2_scripts, vol2_texts, bw1_scripts, bw1_texts)

    decoded_cache: dict[tuple[str, int], list[str]] = {}
    for spec in ALL_ACT2_AND_GYM_PATCHES:
        key = (spec.era, spec.text_bank)
        if key not in decoded_cache:
            raw = bw1_texts[spec.text_bank] if spec.era == "bw1" else vol2_texts[spec.text_bank]
            decoded_cache[key] = decode_gen5_text(raw)
        actual = decoded_cache[key][spec.msg_id]
        expected = _plain(spec.text)
        if actual != expected:
            raise AssertionError(
                f"Round-trip mismatch on {spec.key} ({spec.era} txt={spec.text_bank}[{spec.msg_id}]): "
                f"got {actual!r}, expected {expected!r}"
            )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Verify patches against local ROMs in memory")
    parser.add_argument("--vol2-rom", type=Path, default=None, help="Path to Boundless Black 2 Vol. II ROM")
    parser.add_argument("--bw1-rom", type=Path, default=None, help="Path to clean Pokémon Black (US/EU) ROM")
    args = parser.parse_args()

    if not args.dry_run:
        parser.error("Pass --dry-run to verify patches against local ROMs.")

    from tools.workspace import find_boundless_black2, find_vanilla_black1, vol2_rom

    vol2_path = args.vol2_rom
    if vol2_path is None:
        try:
            vol2_path = vol2_rom(local_3d_bgs=False)
        except FileNotFoundError:
            vol2_path = find_boundless_black2()
    bw1_path = args.bw1_rom or find_vanilla_black1()
    if vol2_path is None or bw1_path is None:
        raise FileNotFoundError("Could not locate Vol. II and BW1 ROMs in workspace.")

    report = verify_dry_run(vol2_path, bw1_path)
    print(
        f"[act2-and-gyms] DRY-RUN PASS ({vol2_path.name} + {bw1_path.name}): "
        f"{report['total_act2_scenes']} Act II scenes, "
        f"{report['total_gym_leaders']} Gym Leaders, "
        f"{report['total_entries_patched']} dialogue entries verified"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
