"""Hand-crafted Gen 5 dialogue copy for Boundless Black 2 Vol. III.

Every line is wrapped to <= 34 characters for Gen 5 text balloons and system
windows (counting `[HILBERT]` and `[ROSA]` dynamic WordSet tags as the full
7-character Gen 5 Trainer name budget), using distinct character voices
consistent with the BW1/BW2/HGSS cast.
"""
from __future__ import annotations

from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Clean-Room Reference Lookup Pointer for Build-Time HGSS Catalog Dialogue
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CatalogDialogueRef:
    """Pointer to a literal HGSS line in `build/johto_reference/johto_catalog.sqlite`.

    Git stores only catalog coordinates plus a concise original fallback string
    for ROM-free CI; local builds resolve the literal HGSS dialogue from SQLite
    and wrap it cleanly to <= 34 characters per line for Gen 5 text balloons.
    """

    key: str
    source_slug: str
    bank_id: int
    entry_id: int
    fallback_text: str


# ---------------------------------------------------------------------------
# Act I: Accumula Town Truth / Ideals Choice (BW1 z=397, txt=436)
# ---------------------------------------------------------------------------

# Vanilla BW1 txt[29] speaks as N without a "N: " prefix; omit prefix here too
# so the entire Accumula Plaza exchange stays consistent inside one balloon.
ACCUMULA_QUESTION_TEXT = (
    "...Wait. Your Pok\u00e9mon...\n"
    "Even after a battle, its voice[SCROLL]"
    "hasn't changed at all. ...Odd.[PAGE]"
    "Tell me... If you were going to\n"
    "change this world, what would[SCROLL]"
    "you put your faith in?[PAGE]"
    "The truth of how it really is...\n"
    "Or ideals of what it ought to be?"
)
ACCUMULA_CHOICE_TRUTH = "Truth"
ACCUMULA_CHOICE_IDEALS = "Ideals"
ACCUMULA_REPLY_TRUTH = (
    "...Truth? Good. Then don't look\n"
    "away from what Pok\u00e9 Balls do.[PAGE]"
    "Your Pok\u00e9mon answered the same\n"
    "way a moment before you did...[SCROLL]"
    "Almost like it's heard that[SCROLL]"
    "choice from you before.[PAGE]"
    "Show me a truth strong enough to\n"
    "stand against my dream."
)
ACCUMULA_REPLY_IDEALS = (
    "...Ideals? You think you can\n"
    "reshape this world too?[PAGE]"
    "Your Pok\u00e9mon echoed that same\n"
    "answer a moment before you did...[SCROLL]"
    "Almost like it's heard that[SCROLL]"
    "choice from you before.[PAGE]"
    "Let's see if your ideal survives\n"
    "the truth waiting ahead."
)

# ---------------------------------------------------------------------------
# Act I & Act II Surgical Foreshadowing Beats (F02, F03, F05, F06)
# ---------------------------------------------------------------------------

# F03: BW1 Nimbasa Ferris Wheel (z=64, txt=69[7])
BW1_NIMBASA_N_FORESHADOW = (
    "N: You're quite strong.\n"
    "...People never add up cleanly.[SCROLL]"
    "Even Unova's legends split apart.[PAGE]"
    "One dragon became two, and every\n"
    "chronicle tries to erase whichever[SCROLL]"
    "half it fears.[PAGE]"
    "But I have a future that I must\n"
    "change. And, for that future...[PAGE]"
)

# F02: BW1 Mistralton City (z=107, txt=112[27])
BW1_MISTRALTON_N_FORESHADOW = (
    "My vision is to change the world\n"
    "without force. Force only makes[SCROLL]"
    "people resist, and innocent[SCROLL]"
    "Pok\u00e9mon pay the price.[PAGE]"
    "Still... standing across from you\n"
    "feels strangely familiar. As if a[SCROLL]"
    "bond like yours already tested my[SCROLL]"
    "formula once before.[PAGE]"
    "You understand. Pok\u00e9mon are not\n"
    "just tools for people to use![PAGE]"
)

# F05: BW2 Aspertia Gym (z=489, txt=171[11])
BW2_ASPERTIA_CHEREN_FORESHADOW = (
    "Cheren: Decide your own path from\n"
    "here. Your Pok\u00e9mon have your back.[PAGE]"
    "Funny thing, though... Bianca and\n"
    "I both stood at N's Castle two[SCROLL]"
    "years ago.[PAGE]"
    "Yesterday we realized we couldn't\n"
    "even agree on which dragon our[SCROLL]"
    "friend rode, or which chose N![SCROLL]"
    "Two years blurs a lot, I guess."
)

BW2_ASPERTIA_CHEREN_PARADOX_TEXT = (
    "Cheren: Decide your own path from\n"
    "here. Your Pok\u00e9mon have your back.[PAGE]"
    "Odd thing, though... I could have\n"
    "sworn our friend stood with the[SCROLL]"
    "opposite dragon at N's Castle.[PAGE]"
    "Bianca insists I'm misremembering.\n"
    "Maybe two years plays tricks."
)

# F06: BW2 Route 4 Colress (z=326, txt=525[9])
BW2_ROUTE4_COLRESS_FORESHADOW = (
    "Colress: Ah! Just as I suspected.\n"
    "Kindness draws out real power.[PAGE]"
    "Hmm... Curious. My analyzer caught\n"
    "a second Trainer's signature[SCROLL]"
    "clinging to your Pok\u00e9dex.[PAGE]"
    "I caught a faint pulse like it\n"
    "once near Driftveil. Probably just[SCROLL]"
    "sensor drift.[PAGE]"
    "No matter! You are the Trainer I\n"
    "wanted to meet."
)

# ---------------------------------------------------------------------------
# Act III Opening: Aspertia House (z=428, txt=173) & Aspertia City (z=427, txt=169)
# ---------------------------------------------------------------------------

ASPERTIA_MOM_WAKEUP_TEXT = (
    "Mom: Oh! You're finally awake!\n"
    "You walked through the door white[SCROLL]"
    "as a sheet and went straight to[SCROLL]"
    "bed.[PAGE]"
    "Bianca stopped by looking for you\n"
    "a minute ago. She looked rattled.[SCROLL]"
    "She's waiting up at the overlook.[SCROLL]"
    "Go check in with her, okay?"
)

ASPERTIA_POKEDEX_GLITCH_TEXT = (
    "Your belt is completely empty.\n"
    "Your team is gone, and the PC[SCROLL]"
    "won't open your boxes.[PAGE]"
    "Your Pok\u00e9dex flickers on. Every\n"
    "entry is still intact, stamped[SCROLL]"
    "under an older owner's name."
)

ASPERTIA_ROUTE19_GUARD_TEXT = (
    "Your belt is empty! Head up to the\n"
    "overlook and check in with Bianca[SCROLL]"
    "before leaving town."
)

BIANCA_ACT3_AUTH_TEXT = (
    "Bianca: There you are! Are you\n"
    "okay? Wait, let me see your Dex![PAGE]"
    "All your entries are still right\n"
    "in here beside [HILBERT]'s...[SCROLL]"
    "Wait... the owner tag flipped back[SCROLL]"
    "to his name from two years ago![PAGE]"
    "Your whole team is locked behind\n"
    "his PC account! No wonder you[SCROLL]"
    "couldn't reach them![PAGE]"
    "You can't head out looking for him\n"
    "without a partner! Juniper sent[SCROLL]"
    "three young partners. Pick one!"
)

BIANCA_STARTER_GROOKEY = "Grookey"
BIANCA_STARTER_FENNEKIN = "Fennekin"
BIANCA_STARTER_POPPLIO = "Popplio"

BIANCA_GOT_GROOKEY_TEXT = (
    "You received Grookey from Bianca!\n"
    "It taps its stick eagerly."
)
BIANCA_GOT_FENNEKIN_TEXT = (
    "You received Fennekin from Bianca!\n"
    "Warm air puffs from its ears."
)
BIANCA_GOT_POPPLIO_TEXT = (
    "You received Popplio from Bianca!\n"
    "It bounces a tiny water bubble."
)

BIANCA_ACT3_SENDOFF_TEXT = (
    "Bianca: Great pick! Take good care\n"
    "of each other out there, okay?[PAGE]"
    "Skyarrow Bridge just opened east\n"
    "of Castelia City. Follow it east[SCROLL]"
    "to Nuvema Town.[PAGE]"
    "Go ask [HILBERT]'s mom where he\n"
    "went! Nobody in Unova has heard[SCROLL]"
    "from him in ages, so if he stopped[SCROLL]"
    "by home at all, she'll know.[PAGE]"
    "Stay safe through Pinwheel Forest,\n"
    "and track him down so you can get[SCROLL]"
    "your team unlocked!"
)

BIANCA_ACT3_REMINDER_TEXT = (
    "Bianca: Cross Skyarrow Bridge east\n"
    "from Castelia to reach Nuvema.[PAGE]"
    "[HILBERT]'s mom still lives in\n"
    "their old house there. She'll[SCROLL]"
    "know where he headed!"
)

# ---------------------------------------------------------------------------
# Act III N Partner Arc: Castelia Pier -> Olivine -> Burned Tower -> Radio -> Dragon's Den
# ---------------------------------------------------------------------------

# Castelia Pier (z=36, txt=43): N recognizes the scratched Pokédex & sails to Johto with you
CASTELIA_PIER_N_TEXT = (
    "N: Wait... That Pok\u00e9dex in your\n"
    "hand. That scratch on the corner.[SCROLL]"
    "Juniper passed [HILBERT]'s to you?[PAGE]"
    "...Wait. What did you just say?\n"
    "You spoke with his mother in[SCROLL]"
    "Nuvema Town?[PAGE]"
    "He stopped by home and sailed for\n"
    "Johto just last week...?[PAGE]"
    "Two years of following cold rumors\n"
    "across Unova, and he was right[SCROLL]"
    "here on this pier a week ago.[PAGE]"
    "My dragon broke free from Kyurem's\n"
    "surge, and that shock locked your[SCROLL]"
    "PC back under his name.[PAGE]"
    "If you're chartering a boat to\n"
    "Olivine City, let me come with[SCROLL]"
    "you.[PAGE]"
    "I still owe him an honest answer\n"
    "from my castle, and you deserve[SCROLL]"
    "your team back.[PAGE]"
    "Go speak with the captain at the\n"
    "gangplank. We'll search Johto for[SCROLL]"
    "[HILBERT] together."
)

# Olivine Harbor (z=1025, txt=698): N splits up to track inland while Rosa raises her new team
OLIVINE_HARBOR_N_TEXT = (
    "N: The lighthouse above the harbor\n"
    "has gone dark. People on the dock[SCROLL]"
    "say the Pok\u00e9mon up top is sick.[PAGE]"
    "I'll follow [HILBERT]'s trail\n"
    "inland toward Ecruteak.[PAGE]"
    "Take your time with your new\n"
    "partner, and cross to Cianwood if[SCROLL]"
    "you can help them.[PAGE]"
    "You'll need a team that truly\n"
    "trusts you before we catch up to[SCROLL]"
    "him. I'll find you down the road."
)

# Burned Tower 1F (z=1092, txt=765): Running into N #1 — conflicting dragon tales & Goldenrod lead
BURNED_TOWER_N_TEXT = (
    "N: We meet again. Standing in\n"
    "these ashes... I can see why[SCROLL]"
    "[HILBERT] stopped here.[PAGE]"
    "I spoke with Eusine outside. Even\n"
    "Unova travelers here can't agree[SCROLL]"
    "which dragon chose [HILBERT] and[SCROLL]"
    "which chose me.[PAGE]"
    "That never sat right with me.\n"
    "[HILBERT] headed south when odd[SCROLL]"
    "static hit Eusine's radio.[PAGE]"
    "I'll follow those radio reports\n"
    "down to Goldenrod. Keep walking[SCROLL]"
    "your own road through Johto."
)

# Goldenrod Radio Tower 6F (z=1194, txt=867): Running into N #2 beside Colress — N reads Ilex from Rosa's Pokémon!
RADIO_TOWER_N_TEXT = (
    "N: Colress just showed me his wave\n"
    "chart. He thinks we can't undo[SCROLL]"
    "Kyurem's lock from today.[PAGE]"
    "We would have to stop Ghetsis\n"
    "inside Giant Chasm before it blew.[PAGE]"
    "Wait. Passing through Azalea, Kurt\n"
    "told me about an old shrine deep[SCROLL]"
    "in Ilex Forest.[PAGE]"
    "People call its guardian the Voice\n"
    "of the Forest. He said it answers[SCROLL]"
    "a Trainer who lived that moment...[PAGE]"
    "And the shrine stirred right when\n"
    "[HILBERT]'s Pok\u00e9dex passed by.[PAGE]"
    "If that legend holds, we need\n"
    "[HILBERT] with us. Colress traced[SCROLL]"
    "him east to Dragon's Den.[PAGE]"
    "I'll head toward Blackthorn ahead\n"
    "of you. Meet me at the shrine."
)

# ---------------------------------------------------------------------------
# Act III Johto 5-Stage Investigation & Hilbert Reunion
# ---------------------------------------------------------------------------

# Clue #1: Olivine Harbor (z=1025, txt=698)
OLIVINE_HARBOR_CLUE_TEXT = (
    "Sailor: A Trainer from Unova?\n"
    "Sure, a boy in a red cap stepped[SCROLL]"
    "off the ferry not long ago.[PAGE]"
    "He asked around about twin dragon\n"
    "legends, checked the signpost for[SCROLL]"
    "Ecruteak, and headed north."
)

# Clue #2: Ecruteak City & Burned Tower (z=1044 txt=717, z=1092 txt=765)
ECRUTEAK_CLUE_TEXT = (
    "Sage: Two Unova travelers argued\n"
    "by the Burned Tower this week.[PAGE]"
    "One swore their hero rode truth's\n"
    "dragon and N rode ideals. The[SCROLL]"
    "other swore it was reversed.[PAGE]"
    "A Unova boy overheard them, shook\n"
    "his head, and walked straight into[SCROLL]"
    "the Burned Tower."
)

BURNED_TOWER_CLUE_TEXT = (
    "Eusine: Looking for a Unova boy?\n"
    "He stood right by these ashes,[SCROLL]"
    "studying the charred pillars.[PAGE]"
    "Then static hissed over my radio,\n"
    "and he took off toward Goldenrod."
)

# Clue #3: Goldenrod Radio Tower 6F (z=1194, txt=867)
RADIO_TOWER_COLRESS_CLUE_TEXT = (
    "Colress: Well now! Fancy meeting\n"
    "you atop Goldenrod's transmitter.[PAGE]"
    "After Plasma's core ruptured at\n"
    "Giant Chasm, I traced Kyurem's[SCROLL]"
    "resonance wave across the sea.[PAGE]"
    "When Ghetsis overdrove my splicer\n"
    "amp, Kyurem tried to force one[SCROLL]"
    "single Dragon Hero bond.[PAGE]"
    "It latched straight onto\n"
    "[HILBERT]'s old Pok\u00e9dex in your[SCROLL]"
    "pocket, locking your whole team![PAGE]"
    "Worse, the core already blew. You\n"
    "cannot undo it from today. You'd[SCROLL]"
    "have to stop Ghetsis inside Giant[SCROLL]"
    "Chasm before it fired![PAGE]"
    "Another Unova Trainer tracked this\n"
    "same radio static up here, then[SCROLL]"
    "left east for Dragon's Den to ask[SCROLL]"
    "the elders.[PAGE]"
    "Earn Johto's eight Badges so Clair\n"
    "grants you entry to the shrine."
)

RADIO_TOWER_COLRESS_EARLY_TEXT = (
    "Colress: Goldenrod's antenna is\n"
    "old, and its logs are fascinating.[PAGE]"
    "Do come back if you notice any\n"
    "odd signal interference."
)

# Stage 4: Dragon's Den Cavern Hilbert Reunion (z=1182, txt=855)
# Zero puppeted Hilbert/Rosa actions: N carries the entire two-year emotional payoff and
# unites the trio; once N heads to Ilex Forest, Hilbert simply joins your party.
DRAGONS_DEN_HILBERT_REUNION_TEXT = (
    "Quick footsteps echo along the\n"
    "stone walkway behind the shrine."
)

DRAGONS_DEN_N_ARRIVE_TEXT = (
    "N: ...It really is you.[PAGE]"
    "Two years, [HILBERT]. Every ruin,\n"
    "every harbor, every cold rumor of[SCROLL]"
    "a Trainer from Nuvema Town.[PAGE]"
    "After my castle fell, I flew off\n"
    "thinking I could outrun everything[SCROLL]"
    "Ghetsis built me to be.[PAGE]"
    "It took months just to admit I\n"
    "walked away and left you holding[SCROLL]"
    "the pieces of Unova alone.[PAGE]"
    "When your mother told [ROSA] you\n"
    "sailed from Castelia last week, I[SCROLL]"
    "half expected this shrine to be[SCROLL]"
    "empty when we finally arrived.[PAGE]"
    "Look at you. You never gave up the\n"
    "search either. You came all this[SCROLL]"
    "way to learn why the original[SCROLL]"
    "dragon ever tore itself in two."
)

DRAGONS_DEN_HILBERT_CHART_TEXT = (
    "The cavern falls quiet for a long\n"
    "moment above the dark water."
)

DRAGONS_DEN_N_PLAN_TEXT = (
    "N: Look at that scratched Pok\u00e9dex\n"
    "between the two of you.[PAGE]"
    "Juniper passed your old Dex on to\n"
    "[ROSA], and now both of your[SCROLL]"
    "journeys share the same knot.[PAGE]"
    "Ghetsis's overload at Giant Chasm\n"
    "sealed [ROSA]'s whole team behind[SCROLL]"
    "your old name.[PAGE]"
    "I finally understand what you\n"
    "tried to show me in Unova. Truth[SCROLL]"
    "and ideals were never meant to[SCROLL]"
    "erase each other.[PAGE]"
    "Worse, Team Rocket and Colress\n"
    "tracked that same wave straight to[SCROLL]"
    "Ilex Forest's wooden shrine.[PAGE]"
    "Colress thinks that shrine can\n"
    "carry a Trainer back to a place[SCROLL]"
    "they once stood. If we want to[SCROLL]"
    "break Ghetsis's lock, neither of[SCROLL]"
    "us can walk into Ilex alone.[PAGE]"
    "This time we go as one party.\n"
    "Travel together, [ROSA] and[SCROLL]"
    "[HILBERT]. I'll scout ahead and[SCROLL]"
    "meet you at Ilex Forest's shrine."
)

DRAGONS_DEN_HILBERT_NOD_TEXT = "[HILBERT] joined your party!"

# Retained as clean compatibility aliases for legacy tests; Dragon's Den hides both NPCs once reunited.
DRAGONS_DEN_HILBERT_WAIT_R1_TEXT = (
    "[HILBERT] glances west toward Ilex\n"
    "Forest, where N is waiting."
)

DRAGONS_DEN_HILBERT_WAIT_R2_TEXT = (
    "[HILBERT] watches the dark water\n"
    "of Dragon's Den, looking west."
)

DRAGONS_DEN_HILBERT_POST_TEXT = (
    "[HILBERT] rests a hand on the\n"
    "shrine rail. The sky is clear."
)

DRAGONS_DEN_ROSA_WAIT_R1_TEXT = (
    "[ROSA] glances west toward Ilex\n"
    "Forest, where N is waiting."
)

DRAGONS_DEN_ROSA_WAIT_R2_TEXT = (
    "[ROSA] watches the dark water of\n"
    "Dragon's Den, looking west."
)

DRAGONS_DEN_ROSA_POST_TEXT = (
    "[ROSA] rests a hand on the shrine\n"
    "rail. The sky is clear."
)

# ---------------------------------------------------------------------------
# Stage 5: Ilex Forest Celebi Shrine State Machine (z=1120, txt=793)
# ---------------------------------------------------------------------------

ILEX_SHRINE_INSCRIPTION_TEXT = (
    "Ilex Forest Shrine...\n"
    "The weathered inscription honors[SCROLL]"
    "the forest's protector.[PAGE]"
    "It reads: Time answers those who\n"
    "return to where they stood."
)

ILEX_SHRINE_CELEBI_TEXT = (
    "Your Pok\u00e9dex hums sharply, and the\n"
    "wooden shrine shimmers bright![PAGE]"
    "A tiny green Pok\u00e9mon darts out,\n"
    "startled by your Dex, and fades."
)

ILEX_SHRINE_RETURN1_NARRATE_TEXT = (
    "Soft emerald light gathers around\n"
    "the wooden shrine."
)

ILEX_SHRINE_RETURN1_PROMPT_TEXT = (
    "N: Your Johto partners will stand\n"
    "beside you in Giant Chasm.[PAGE]"
    "Stop Ghetsis before Kyurem's surge\n"
    "seals your team away."
)

ILEX_SHRINE_RETURN1_CONFIRM_TEXT = "Step back to Giant Chasm now?"

ILEX_SHRINE_RETURN1_DEPART_TEXT = (
    "Celebi chimes once. Bright light\n"
    "carries you back to Giant Chasm!"
)

ILEX_SHRINE_RETURN2_PUZZLED_TEXT = (
    "N: Wait... Your Unova team is\n"
    "free, and the rift above the[SCROLL]"
    "shrine still hasn't closed.[PAGE]"
    "Stopping Ghetsis didn't mend the\n"
    "split between the eras. Why?"
)

ILEX_SHRINE_RETURN2_PROMPT_TEXT = (
    "Colress: Hold on! Look at the\n"
    "waveform from Giant Chasm![PAGE]"
    "Stopping Ghetsis freed your team\n"
    "because Kyurem didn't create this[SCROLL]"
    "rift. It only pried open an older[SCROLL]"
    "fault line![PAGE]"
    "The split between truth and ideals\n"
    "started two years ago in Accumula[SCROLL]"
    "Plaza, the hour [HILBERT] and N[SCROLL]"
    "chose opposite poles![PAGE]"
    "Only [HILBERT] stood in Accumula\n"
    "Plaza that day... and this jump is[SCROLL]"
    "one-way. Once he shifts that hour,[SCROLL]"
    "he won't snap back here."
)

ILEX_SHRINE_RETURN2_PARADOX_TEXT = (
    "Colress: Look at these records,\n"
    "too! Even Unova's own memory of[SCROLL]"
    "which dragon rose doesn't match.[PAGE]"
    "That contradiction proves the\n"
    "fracture began in Accumula Plaza!"
)

ILEX_SHRINE_RETURN2_N_FAREWELL_TEXT = (
    "N: Then this is goodbye on this\n"
    "side of the road, [HILBERT].[PAGE]"
    "Two years ago, I cornered you in\n"
    "Accumula Plaza and demanded you[SCROLL]"
    "pick one half of a broken world.[PAGE]"
    "Don't accept my question this\n"
    "time. Show the boy I was that[SCROLL]"
    "neither half has to be erased.[PAGE]"
    "Take care of Unova for me...\n"
    "my friend."
)

ILEX_SHRINE_RETURN2_CONFIRM_TEXT = "Send [HILBERT] back to Accumula?"

ILEX_SHRINE_RETURN2_DEPART_TEXT = (
    "[HILBERT] meets N's eyes, then\n"
    "turns to you with a quiet smile.[PAGE]"
    "Celebi chimes once, carrying him\n"
    "back two years to Accumula Town!"
)

ILEX_SHRINE_RETURN1_NARRATE_HILBERT_TEXT = (
    "Soft emerald light gathers around\n"
    "the shrine. [ROSA] steps beside[SCROLL]"
    "you."
)

ILEX_SHRINE_RETURN1_PROMPT_HILBERT_TEXT = (
    "N: Only [ROSA] stood in Giant\n"
    "Chasm. Your Johto partners will[SCROLL]"
    "stand beside her there.[PAGE]"
    "Stop Ghetsis before Kyurem's surge\n"
    "seals her team away."
)

ILEX_SHRINE_RETURN1_CONFIRM_HILBERT_TEXT = "Send [ROSA] back to Giant Chasm?"

ILEX_SHRINE_RETURN1_DEPART_HILBERT_TEXT = (
    "[ROSA] meets your eyes and steps\n"
    "up to the shrine.[PAGE]"
    "Celebi chimes once, carrying her\n"
    "back to Giant Chasm!"
)

ILEX_SHRINE_RETURN2_PROMPT_HILBERT_TEXT = (
    "Colress: Hold on! Look at the\n"
    "waveform from Giant Chasm![PAGE]"
    "Stopping Ghetsis freed [ROSA]'s\n"
    "team because Kyurem only pried[SCROLL]"
    "open an older fault line![PAGE]"
    "The split between truth and ideals\n"
    "started two years ago in Accumula[SCROLL]"
    "Plaza, the hour you and N chose[SCROLL]"
    "opposite poles![PAGE]"
    "Only you stood in Accumula Plaza\n"
    "that day... and this jump is[SCROLL]"
    "one-way. Once you shift that hour,[SCROLL]"
    "there is no snapping back here."
)

ILEX_SHRINE_RETURN2_N_FAREWELL_HILBERT_TEXT = (
    "N: Then this is goodbye on this\n"
    "side of the road, [HILBERT].[PAGE]"
    "Two years ago, I cornered you in\n"
    "Accumula Plaza and demanded you[SCROLL]"
    "pick one half of a broken world.[PAGE]"
    "Don't accept my question this\n"
    "time. Show the boy I was that[SCROLL]"
    "neither half has to be erased.[PAGE]"
    "Take care of Unova for me...\n"
    "my friend."
)

ILEX_SHRINE_RETURN2_CONFIRM_HILBERT_TEXT = "Step back to Accumula Town now?"

ILEX_SHRINE_RETURN2_DEPART_HILBERT_TEXT = (
    "You meet N's eyes and step up to\n"
    "the weathered shrine.[PAGE]"
    "Celebi chimes once, carrying you\n"
    "back two years to Accumula Town!"
)

ILEX_SHRINE_WAIT_TEXT = (
    "Celebi drifts back into the boughs\n"
    "and waits until you are ready."
)

ILEX_SHRINE_TRUE_ENDING_TEXT = (
    "The cedar shrine rests peacefully\n"
    "beneath the forest canopy.[PAGE]"
    "Celebi's soft glow lingers among\n"
    "the leaves above."
)

# ---------------------------------------------------------------------------
# Return #2: BW1 Accumula Town Binary Negation (BW1 z=397, txt=436)
# ---------------------------------------------------------------------------

ACCUMULA_RETURN2_ARRIVAL_TEXT = (
    "...Wait. Your Pok\u00e9mon...\n"
    "Even after a battle, its voice[SCROLL]"
    "hasn't changed at all. ...Odd."
)

ACCUMULA_RETURN2_CHALLENGE_TEXT = (
    "Tell me... If you were going to\n"
    "change this world, what would[SCROLL]"
    "you put your faith in?[PAGE]"
    "The truth of how it really is...\n"
    "Or ideals of what it ought to be?"
)

ACCUMULA_RETURN2_OPT_TRUTH = "Truth alone"
ACCUMULA_RETURN2_OPT_IDEALS = "Ideals alone"
ACCUMULA_RETURN2_OPT_NEGATE = "Refuse the split"

ACCUMULA_RETURN2_LOOP_WARN_TEXT = (
    "...But nothing changed."
)

ACCUMULA_RETURN2_REFUSAL_TEXT = (
    "[HILBERT] shakes his head."
)

ACCUMULA_RETURN2_N_REALIZE_TEXT = (
    "...Neither? Wait.\n"
    "You aren't picking either one?[PAGE]"
    "I never even considered that...\n"
    "Can a world hold both without[SCROLL]"
    "tearing itself apart?[PAGE]"
    "...I don't have an answer for\n"
    "that. Not yet.[PAGE]"
    "I need to think.\n"
    "...Until we meet again."
)

ACCUMULA_RETURN2_NEGATED_TEXT = (
    "Warm light settles softly over\n"
    "Accumula Plaza. The split between[SCROLL]"
    "truth and ideals is gone.[PAGE]"
    "Both journeys live on together,\n"
    "waiting under one open sky."
)

# ---------------------------------------------------------------------------
# Stage 4B: Act III Johto World-Building (Concurrent HGSS Timeline)
# ---------------------------------------------------------------------------

# 1. Olivine City (z=1024) & Cianwood City (z=1079) — Early Act III Landing
JOHTO_OLIVINE_SS_AQUA_FALLBACK = (
    "Fast ships skim right over the\n"
    "bay when the water lays flat."
)

JOHTO_OLIVINE_FERRY_SAILOR_TEXT = (
    "Fog sat heavy on the strait all\n"
    "morning. Still calm out there.[PAGE]"
    "Your Unova ferry docked right on\n"
    "schedule, though. Good captain on[SCROLL]"
    "that boat."
)

JOHTO_OLIVINE_REDCAP_SAILOR_TEXT = (
    "You came in from Unova, right?\n"
    "Another traveler did too.[PAGE]"
    "He checked the harbor signpost for\n"
    "Ecruteak and took off at a jog."
)

JOHTO_CIANWOOD_COAST_TEXT = (
    "Water around the Whirl Islands is\n"
    "usually rough. Dead calm today.[PAGE]"
    "A Unova Trainer checked the old\n"
    "weather chart by the pharmacy,[SCROLL]"
    "then sailed back east."
)

# 2. Azalea Town (z=1038) & Slowpoke Well B1F (z=1123)
JOHTO_AZALEA_KURT_BALLS_FALLBACK = (
    "Kurt still carves Pok\u00e9 Balls out\n"
    "of Apricorns by hand. Beats store[SCROLL]"
    "stock half the time."
)

JOHTO_AZALEA_SLOWPOKE_BACK_FALLBACK = (
    "Slowpoke are back lounging by the\n"
    "well. Quiet town again."
)

JOHTO_AZALEA_SHRINE_HUM_TEXT = (
    "Rocket grunts were poking around\n"
    "Slowpoke Well, and poor Kurt hurt[SCROLL]"
    "his back chasing them off alone.[PAGE]"
    "Kurt says Ilex Forest's shrine\n"
    "honors the Voice of the Forest.[PAGE]"
    "Weird thing: locals say the shrine\n"
    "has been humming all week."
)

JOHTO_SLOWPOKE_WELL_CALM_TEXT = (
    "Slowpoke: ...Yawn?[PAGE]"
    "... ... ...Yawn!"
)

# 3. Goldenrod City (z=1040) & Radio Tower 1F/2F (z=1145, z=1190)
JOHTO_GOLDENROD_WHITNEY_FALLBACK = (
    "Whitney ran right past me headed\n"
    "for the Radio Tower quiz again."
)

JOHTO_GOLDENROD_STATIC_LOCAL_TEXT = (
    "Team Rocket Grunts have been\n"
    "marching right down our avenues![PAGE]"
    "And past midnight, my radio spits\n"
    "short static bursts on the Unova[SCROLL]"
    "channels. What is going on?"
)

JOHTO_RADIO_1F_RECEPTION_TEXT = (
    "Keep your voice down. Rocket\n"
    "scouts were casing the lobby![SCROLL]"
    "Night shift logged odd static on[SCROLL]"
    "Unova frequencies all week.[PAGE]"
    "A researcher in white went up to\n"
    "the 6F deck to look at the dish."
)

JOHTO_RADIO_2F_LULLABY_FALLBACK = (
    "Radio lullabies make wild Pok\u00e9mon\n"
    "drowsy out in the tall grass."
)

JOHTO_RADIO_2F_STAFF_TEXT = (
    "Welcome to 2F! Buena's mailbags\n"
    "are piled sky-high today.[PAGE]"
    "Only snag is our shortwave tuner.\n"
    "Every night around two, static[SCROLL]"
    "clobbers the Unova relay band."
)

# 4. Mahogany Town (z=1051) & Lake of Rage (z=1053 / z=1155)
JOHTO_MAHOGANY_SHORE_UNEASE_TEXT = (
    "Rocket Grunts marched into town\n"
    "yesterday and blocked the square![PAGE]"
    "Stay healed up before walking past\n"
    "their patrols. Even Pryce is[SCROLL]"
    "holding his ground inside the Gym."
)

JOHTO_MAHOGANY_REDCAP_LOCAL_TEXT = (
    "A Trainer from Unova passed right\n"
    "through town yesterday.[PAGE]"
    "Picked up warm gear at the mart\n"
    "and headed east toward Ice Path[SCROLL]"
    "and Blackthorn."
)

JOHTO_LAKE_OF_RAGE_SIGN_TEXT = (
    "Lake of Rage\n"
    "Also Known As Gyarados Lake[PAGE]"
    "A fresh notice is pinned below:\n"
    "'Waters calm again. Watch for[SCROLL]"
    "strong currents along the north.'"
)

JOHTO_LAKE_OF_RAGE_GURU_FALLBACK = (
    "Old stories say rampaging Gyarados\n"
    "carved this whole crater lake."
)

# 5. Blackthorn City (z=1055) & Dragon's Den Shrine Interior (z=1183)
JOHTO_BLACKTHORN_CLAN_FALLBACK = (
    "Only Trainers acknowledged by the\n"
    "Dragon Clan may walk these steps."
)

JOHTO_BLACKTHORN_ICEPATH_NPC_TEXT = (
    "Team Rocket set up checkpoints\n"
    "right below Clair's Gym steps![PAGE]"
    "Another Unova Trainer pushed right\n"
    "past them yesterday and headed[SCROLL]"
    "into Dragon's Den."
)

JOHTO_BLACKTHORN_ELDER_TEXT = (
    "A young Trainer from Unova came\n"
    "asking after twin dragons.[PAGE]"
    "He left for the shrine inside the\n"
    "cavern. Clair can open the gate."
)

JOHTO_DRAGON_SHRINE_OLD_MAN_TEXT = (
    "Elder: Two dragons born from one\n"
    "cannot be mended by erasing half.[SCROLL]"
    "Another Unova youth stood right[SCROLL]"
    "here asking the same question.[PAGE]"
    "Go outside by the cavern shore.\n"
    "He is waiting by the shrine rail."
)

# Build-time HGSS SQLite catalog pointers (`build/johto_reference/johto_catalog.sqlite`).
JOHTO_CATALOG_DIALOGUE_REFS: dict[str, CatalogDialogueRef] = {
    "olivine_ss_aqua": CatalogDialogueRef(
        key="olivine_ss_aqua",
        source_slug="base_heartgold",
        bank_id=255,
        entry_id=1,
        fallback_text=JOHTO_OLIVINE_SS_AQUA_FALLBACK,
    ),
    "azalea_kurt_balls": CatalogDialogueRef(
        key="azalea_kurt_balls",
        source_slug="base_heartgold",
        bank_id=381,
        entry_id=11,
        fallback_text=JOHTO_AZALEA_KURT_BALLS_FALLBACK,
    ),
    "azalea_slowpoke_back": CatalogDialogueRef(
        key="azalea_slowpoke_back",
        source_slug="base_heartgold",
        bank_id=564,
        entry_id=14,
        fallback_text=JOHTO_AZALEA_SLOWPOKE_BACK_FALLBACK,
    ),
    "goldenrod_whitney_radio": CatalogDialogueRef(
        key="goldenrod_whitney_radio",
        source_slug="base_heartgold",
        bank_id=581,
        entry_id=28,
        fallback_text=JOHTO_GOLDENROD_WHITNEY_FALLBACK,
    ),
    "radio_2f_lullaby": CatalogDialogueRef(
        key="radio_2f_lullaby",
        source_slug="base_heartgold",
        bank_id=388,
        entry_id=12,
        fallback_text=JOHTO_RADIO_2F_LULLABY_FALLBACK,
    ),
    "lake_of_rage_gyarados": CatalogDialogueRef(
        key="lake_of_rage_gyarados",
        source_slug="base_heartgold",
        bank_id=620,
        entry_id=14,
        fallback_text=JOHTO_LAKE_OF_RAGE_GURU_FALLBACK,
    ),
    "blackthorn_dragon_clan": CatalogDialogueRef(
        key="blackthorn_dragon_clan",
        source_slug="base_heartgold",
        bank_id=633,
        entry_id=0,
        fallback_text=JOHTO_BLACKTHORN_CLAN_FALLBACK,
    ),
}

JOHTO_WORLD_DIALOGUE_TEXTS: dict[str, str] = {
    "olivine_ferry_sailor": JOHTO_OLIVINE_FERRY_SAILOR_TEXT,
    "olivine_redcap_sailor": JOHTO_OLIVINE_REDCAP_SAILOR_TEXT,
    "cianwood_coast": JOHTO_CIANWOOD_COAST_TEXT,
    "azalea_shrine_hum": JOHTO_AZALEA_SHRINE_HUM_TEXT,
    "slowpoke_well_calm": JOHTO_SLOWPOKE_WELL_CALM_TEXT,
    "goldenrod_static_local": JOHTO_GOLDENROD_STATIC_LOCAL_TEXT,
    "radio_1f_reception": JOHTO_RADIO_1F_RECEPTION_TEXT,
    "radio_2f_staff": JOHTO_RADIO_2F_STAFF_TEXT,
    "mahogany_shore_unease": JOHTO_MAHOGANY_SHORE_UNEASE_TEXT,
    "mahogany_redcap_local": JOHTO_MAHOGANY_REDCAP_LOCAL_TEXT,
    "lake_of_rage_sign": JOHTO_LAKE_OF_RAGE_SIGN_TEXT,
    "blackthorn_icepath": JOHTO_BLACKTHORN_ICEPATH_NPC_TEXT,
    "blackthorn_elder": JOHTO_BLACKTHORN_ELDER_TEXT,
}

# All authored story strings, validated by unit tests for 34-char Gen 5 line width.
ALL_DIALOGUE_STRINGS: tuple[tuple[str, str], ...] = (
    ("ACCUMULA_QUESTION_TEXT", ACCUMULA_QUESTION_TEXT),
    ("ACCUMULA_CHOICE_TRUTH", ACCUMULA_CHOICE_TRUTH),
    ("ACCUMULA_CHOICE_IDEALS", ACCUMULA_CHOICE_IDEALS),
    ("ACCUMULA_REPLY_TRUTH", ACCUMULA_REPLY_TRUTH),
    ("ACCUMULA_REPLY_IDEALS", ACCUMULA_REPLY_IDEALS),
    ("BW1_NIMBASA_N_FORESHADOW", BW1_NIMBASA_N_FORESHADOW),
    ("BW1_MISTRALTON_N_FORESHADOW", BW1_MISTRALTON_N_FORESHADOW),
    ("BW2_ASPERTIA_CHEREN_FORESHADOW", BW2_ASPERTIA_CHEREN_FORESHADOW),
    ("BW2_ASPERTIA_CHEREN_PARADOX_TEXT", BW2_ASPERTIA_CHEREN_PARADOX_TEXT),
    ("BW2_ROUTE4_COLRESS_FORESHADOW", BW2_ROUTE4_COLRESS_FORESHADOW),
    ("ASPERTIA_MOM_WAKEUP_TEXT", ASPERTIA_MOM_WAKEUP_TEXT),
    ("ASPERTIA_POKEDEX_GLITCH_TEXT", ASPERTIA_POKEDEX_GLITCH_TEXT),
    ("ASPERTIA_ROUTE19_GUARD_TEXT", ASPERTIA_ROUTE19_GUARD_TEXT),
    ("BIANCA_ACT3_AUTH_TEXT", BIANCA_ACT3_AUTH_TEXT),
    ("BIANCA_STARTER_GROOKEY", BIANCA_STARTER_GROOKEY),
    ("BIANCA_STARTER_FENNEKIN", BIANCA_STARTER_FENNEKIN),
    ("BIANCA_STARTER_POPPLIO", BIANCA_STARTER_POPPLIO),
    ("BIANCA_GOT_GROOKEY_TEXT", BIANCA_GOT_GROOKEY_TEXT),
    ("BIANCA_GOT_FENNEKIN_TEXT", BIANCA_GOT_FENNEKIN_TEXT),
    ("BIANCA_GOT_POPPLIO_TEXT", BIANCA_GOT_POPPLIO_TEXT),
    ("BIANCA_ACT3_SENDOFF_TEXT", BIANCA_ACT3_SENDOFF_TEXT),
    ("BIANCA_ACT3_REMINDER_TEXT", BIANCA_ACT3_REMINDER_TEXT),
    ("CASTELIA_PIER_N_TEXT", CASTELIA_PIER_N_TEXT),
    ("OLIVINE_HARBOR_N_TEXT", OLIVINE_HARBOR_N_TEXT),
    ("BURNED_TOWER_N_TEXT", BURNED_TOWER_N_TEXT),
    ("RADIO_TOWER_N_TEXT", RADIO_TOWER_N_TEXT),
    ("OLIVINE_HARBOR_CLUE_TEXT", OLIVINE_HARBOR_CLUE_TEXT),
    ("ECRUTEAK_CLUE_TEXT", ECRUTEAK_CLUE_TEXT),
    ("BURNED_TOWER_CLUE_TEXT", BURNED_TOWER_CLUE_TEXT),
    ("RADIO_TOWER_COLRESS_CLUE_TEXT", RADIO_TOWER_COLRESS_CLUE_TEXT),
    ("RADIO_TOWER_COLRESS_EARLY_TEXT", RADIO_TOWER_COLRESS_EARLY_TEXT),
    ("DRAGONS_DEN_HILBERT_REUNION_TEXT", DRAGONS_DEN_HILBERT_REUNION_TEXT),
    ("DRAGONS_DEN_N_ARRIVE_TEXT", DRAGONS_DEN_N_ARRIVE_TEXT),
    ("DRAGONS_DEN_HILBERT_CHART_TEXT", DRAGONS_DEN_HILBERT_CHART_TEXT),
    ("DRAGONS_DEN_N_PLAN_TEXT", DRAGONS_DEN_N_PLAN_TEXT),
    ("DRAGONS_DEN_HILBERT_NOD_TEXT", DRAGONS_DEN_HILBERT_NOD_TEXT),
    ("DRAGONS_DEN_HILBERT_WAIT_R1_TEXT", DRAGONS_DEN_HILBERT_WAIT_R1_TEXT),
    ("DRAGONS_DEN_HILBERT_WAIT_R2_TEXT", DRAGONS_DEN_HILBERT_WAIT_R2_TEXT),
    ("DRAGONS_DEN_HILBERT_POST_TEXT", DRAGONS_DEN_HILBERT_POST_TEXT),
    ("DRAGONS_DEN_ROSA_WAIT_R1_TEXT", DRAGONS_DEN_ROSA_WAIT_R1_TEXT),
    ("DRAGONS_DEN_ROSA_WAIT_R2_TEXT", DRAGONS_DEN_ROSA_WAIT_R2_TEXT),
    ("DRAGONS_DEN_ROSA_POST_TEXT", DRAGONS_DEN_ROSA_POST_TEXT),
    ("ILEX_SHRINE_INSCRIPTION_TEXT", ILEX_SHRINE_INSCRIPTION_TEXT),
    ("ILEX_SHRINE_CELEBI_TEXT", ILEX_SHRINE_CELEBI_TEXT),
    ("ILEX_SHRINE_RETURN1_NARRATE_TEXT", ILEX_SHRINE_RETURN1_NARRATE_TEXT),
    ("ILEX_SHRINE_RETURN1_PROMPT_TEXT", ILEX_SHRINE_RETURN1_PROMPT_TEXT),
    ("ILEX_SHRINE_RETURN1_CONFIRM_TEXT", ILEX_SHRINE_RETURN1_CONFIRM_TEXT),
    ("ILEX_SHRINE_RETURN1_DEPART_TEXT", ILEX_SHRINE_RETURN1_DEPART_TEXT),
    ("ILEX_SHRINE_RETURN2_PUZZLED_TEXT", ILEX_SHRINE_RETURN2_PUZZLED_TEXT),
    ("ILEX_SHRINE_RETURN2_PROMPT_TEXT", ILEX_SHRINE_RETURN2_PROMPT_TEXT),
    ("ILEX_SHRINE_RETURN2_PARADOX_TEXT", ILEX_SHRINE_RETURN2_PARADOX_TEXT),
    ("ILEX_SHRINE_RETURN2_N_FAREWELL_TEXT", ILEX_SHRINE_RETURN2_N_FAREWELL_TEXT),
    ("ILEX_SHRINE_RETURN2_CONFIRM_TEXT", ILEX_SHRINE_RETURN2_CONFIRM_TEXT),
    ("ILEX_SHRINE_RETURN2_DEPART_TEXT", ILEX_SHRINE_RETURN2_DEPART_TEXT),
    ("ILEX_SHRINE_RETURN1_NARRATE_HILBERT_TEXT", ILEX_SHRINE_RETURN1_NARRATE_HILBERT_TEXT),
    ("ILEX_SHRINE_RETURN1_PROMPT_HILBERT_TEXT", ILEX_SHRINE_RETURN1_PROMPT_HILBERT_TEXT),
    ("ILEX_SHRINE_RETURN1_CONFIRM_HILBERT_TEXT", ILEX_SHRINE_RETURN1_CONFIRM_HILBERT_TEXT),
    ("ILEX_SHRINE_RETURN1_DEPART_HILBERT_TEXT", ILEX_SHRINE_RETURN1_DEPART_HILBERT_TEXT),
    ("ILEX_SHRINE_RETURN2_PROMPT_HILBERT_TEXT", ILEX_SHRINE_RETURN2_PROMPT_HILBERT_TEXT),
    ("ILEX_SHRINE_RETURN2_N_FAREWELL_HILBERT_TEXT", ILEX_SHRINE_RETURN2_N_FAREWELL_HILBERT_TEXT),
    ("ILEX_SHRINE_RETURN2_CONFIRM_HILBERT_TEXT", ILEX_SHRINE_RETURN2_CONFIRM_HILBERT_TEXT),
    ("ILEX_SHRINE_RETURN2_DEPART_HILBERT_TEXT", ILEX_SHRINE_RETURN2_DEPART_HILBERT_TEXT),
    ("ILEX_SHRINE_WAIT_TEXT", ILEX_SHRINE_WAIT_TEXT),
    ("ILEX_SHRINE_TRUE_ENDING_TEXT", ILEX_SHRINE_TRUE_ENDING_TEXT),
    ("ACCUMULA_RETURN2_ARRIVAL_TEXT", ACCUMULA_RETURN2_ARRIVAL_TEXT),
    ("ACCUMULA_RETURN2_CHALLENGE_TEXT", ACCUMULA_RETURN2_CHALLENGE_TEXT),
    ("ACCUMULA_RETURN2_OPT_TRUTH", ACCUMULA_RETURN2_OPT_TRUTH),
    ("ACCUMULA_RETURN2_OPT_IDEALS", ACCUMULA_RETURN2_OPT_IDEALS),
    ("ACCUMULA_RETURN2_OPT_NEGATE", ACCUMULA_RETURN2_OPT_NEGATE),
    ("ACCUMULA_RETURN2_LOOP_WARN_TEXT", ACCUMULA_RETURN2_LOOP_WARN_TEXT),
    ("ACCUMULA_RETURN2_REFUSAL_TEXT", ACCUMULA_RETURN2_REFUSAL_TEXT),
    ("ACCUMULA_RETURN2_N_REALIZE_TEXT", ACCUMULA_RETURN2_N_REALIZE_TEXT),
    ("ACCUMULA_RETURN2_NEGATED_TEXT", ACCUMULA_RETURN2_NEGATED_TEXT),
    ("JOHTO_OLIVINE_SS_AQUA_FALLBACK", JOHTO_OLIVINE_SS_AQUA_FALLBACK),
    ("JOHTO_OLIVINE_FERRY_SAILOR_TEXT", JOHTO_OLIVINE_FERRY_SAILOR_TEXT),
    ("JOHTO_OLIVINE_REDCAP_SAILOR_TEXT", JOHTO_OLIVINE_REDCAP_SAILOR_TEXT),
    ("JOHTO_CIANWOOD_COAST_TEXT", JOHTO_CIANWOOD_COAST_TEXT),
    ("JOHTO_AZALEA_KURT_BALLS_FALLBACK", JOHTO_AZALEA_KURT_BALLS_FALLBACK),
    ("JOHTO_AZALEA_SLOWPOKE_BACK_FALLBACK", JOHTO_AZALEA_SLOWPOKE_BACK_FALLBACK),
    ("JOHTO_AZALEA_SHRINE_HUM_TEXT", JOHTO_AZALEA_SHRINE_HUM_TEXT),
    ("JOHTO_SLOWPOKE_WELL_CALM_TEXT", JOHTO_SLOWPOKE_WELL_CALM_TEXT),
    ("JOHTO_GOLDENROD_WHITNEY_FALLBACK", JOHTO_GOLDENROD_WHITNEY_FALLBACK),
    ("JOHTO_GOLDENROD_STATIC_LOCAL_TEXT", JOHTO_GOLDENROD_STATIC_LOCAL_TEXT),
    ("JOHTO_RADIO_1F_RECEPTION_TEXT", JOHTO_RADIO_1F_RECEPTION_TEXT),
    ("JOHTO_RADIO_2F_LULLABY_FALLBACK", JOHTO_RADIO_2F_LULLABY_FALLBACK),
    ("JOHTO_RADIO_2F_STAFF_TEXT", JOHTO_RADIO_2F_STAFF_TEXT),
    ("JOHTO_MAHOGANY_SHORE_UNEASE_TEXT", JOHTO_MAHOGANY_SHORE_UNEASE_TEXT),
    ("JOHTO_MAHOGANY_REDCAP_LOCAL_TEXT", JOHTO_MAHOGANY_REDCAP_LOCAL_TEXT),
    ("JOHTO_LAKE_OF_RAGE_SIGN_TEXT", JOHTO_LAKE_OF_RAGE_SIGN_TEXT),
    ("JOHTO_LAKE_OF_RAGE_GURU_FALLBACK", JOHTO_LAKE_OF_RAGE_GURU_FALLBACK),
    ("JOHTO_BLACKTHORN_CLAN_FALLBACK", JOHTO_BLACKTHORN_CLAN_FALLBACK),
    ("JOHTO_BLACKTHORN_ICEPATH_NPC_TEXT", JOHTO_BLACKTHORN_ICEPATH_NPC_TEXT),
    ("JOHTO_BLACKTHORN_ELDER_TEXT", JOHTO_BLACKTHORN_ELDER_TEXT),
    ("JOHTO_DRAGON_SHRINE_OLD_MAN_TEXT", JOHTO_DRAGON_SHRINE_OLD_MAN_TEXT),
)
