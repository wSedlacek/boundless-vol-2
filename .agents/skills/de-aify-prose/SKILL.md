---
name: "de-aify-prose"
description: "Checklist and editing method for finding and removing \"AI-writing tells\" — the vocabulary, sentence patterns, and cadence habits that make prose read as machine-generated rather than human-written. ALWAYS consult this when asked to \"de-AI-ify,\" \"humanize,\" \"make this sound less like AI/ChatGPT,\" or otherwise polish prose for authenticity — and specifically before/during any editing pass on fiction chapters. Also consult proactively while drafting new creative prose or any character dialogue, including sample lines in outlines and pitches, to avoid introducing these tells in the first place rather than fixing them after the fact."
---

# De-AI-ify Prose

Distilled from a research report on empirically-documented AI-text tells (Kobak et al., Science Advances 2025; Reinhart et al., PNAS 2025; Weber-Wulff et al. 2023; Juzek & Ward 2025; Wikipedia's WikiProject AI Cleanup; and others). Full word bank and citations live in `references/word-bank-and-research.md`, and the original research report itself is in `references/research-report.md` — only open those for the exhaustive list or the research backing; everything needed for a normal editing pass is here.

## The core principle

**No single tell proves AI authorship. Humans use every one of these too.** The actual signal is *clustering* and *monotony* — several tells co-occurring, or one pattern repeating without variation. One em dash is a stylistic choice. An em dash in every third sentence is a tell. Treat this list as a scanning tool, not a search-and-destroy word ban.

**Cadence is the tell that matters most and fades slowest.** Vocabulary tells (specific words) get tuned away by model updates every few months. Sentence-rhythm uniformity is the hardest one for a model — or a rushed human — to fake, and the easiest thing to fix by hand. If you only have time to check one thing, check burstiness.

**Trust the reader to infer — this is the thread connecting several of the Tier 1 patterns below, and worth naming on its own.** Show-then-tell, editorializing "-ing" tails, and puffery/empty-summary reflexes are all specific shapes of the same underlying habit: explaining a feeling, a gesture, or a scene's significance instead of trusting the concrete detail to do that work by itself. The same habit shows up in plainer form too — stating a reaction, then immediately explaining why in terms the context already made obvious ("Her hands were shaking. She was terrified." — the shaking already said it) — and in a doubled form worth watching for specifically: building an image, then justifying it, then justifying it *again* a sentence or two later. ("Crossed off nothing, because it wasn't the kind of thing you could put on a list... because there wasn't a list for that either, and she wasn't sure yet that she wanted to be the one who wrote it." One clean image — something left deliberately unexamined — got explained twice before it was allowed to just sit there.) When something already shows what it means, adding the explanation on top doesn't reinforce it. Adding it twice really doesn't. It's often the single most reliable marker that a writer — human or otherwise — didn't trust the material to land without help.

## The method (do these in order)

1. **Read the whole passage once, out loud if possible, for rhythm alone.** Don't stop to fix anything yet. Just notice: does every sentence feel roughly the same length? Does every paragraph resolve the same way?
2. **Burstiness pass** — see Tier 1 below.
3. **Sentence-pattern pass** — hunt the specific formulas in Tier 1 (for dialogue, start with mirrored punchlines and the dialogue pass below), actively checking for over-explaining in each of its shapes (show-then-tell, editorializing tails, puffery, the doubled-justification variant) rather than waiting to notice it in passing.
4. **Vocabulary pass** — scan for Tier 2 words.
5. **"The way" check, on its own, before the broader repetition scan** — grep for it specifically; see below for why it gets first billing.
6. **Repetition scan** — search for any other word or construction recurring more than 2-3 times, regardless of whether it's on any list.
7. **Structural pass** — only relevant for non-fiction docs (see Tier 3); skip for narrative chapters.
8. **Final read** — the fixes should make it read slower and rougher, not smoother. Smooth is the failure mode.

---

## Tier 1 — check these hardest (durable, matters most in fiction)

### Cadence uniformity / low "burstiness"
Human prose swings wildly in sentence length — a fragment, then a long winding sentence, then another fragment. AI prose (and tired human prose) settles into a comfortable 18–24 word rhythm and stays there for paragraphs. This is the single most reliable tell and the one readers feel even when they can't name it.
**Fix:** After drafting, count words per sentence for a page. If they cluster tightly, vary them: join two sentences, split one, or let one run long where the emotion calls for it. A short sentence has to be there because the thought is short. Don't add clipped fragments to raise the variation; that produces the mirrored punchline described next.

### Mirrored punchlines
Two short sentences or clauses with matching grammar, where the second flips or answers the first: "Ghetsis fired it. I built it." / "You hear them. I measure them." / "Mine obey me. Yours want to." It turns up most in dialogue, at confessions, comebacks and scene endings, and it survives every other check here because it has no banned words, no triplet and no "not X but Y."

It fails for these reasons:
- It sounds composed. Someone admitting a terrible thing hedges, over-explains, or gets stuck on one detail.
- The symmetry stands in for content. "I built it" leaves out what the speaker knew, what they ignored, and who got hurt.
- It has no owner. Any brooding character could say it, so a cast that talks this way blurs into one voice.

Its close relative is the clipped hard-boiled line, such as "Go. I know how he hunts."

**Fix:** Work out what the speaker would be stuck on, then write that in their own speech pattern. Don't just join the halves with "and" or a comma; the slogan is still there.
- Before: "Ghetsis fired it. I built it. I would like to be useful to you, if you'll allow it."
- After: "That machine on the Frigate was my design. I did warn Ghetsis what it would do at full power, but I never checked whether he'd read the report."

A character who is known for one-liners can have one occasionally. Count them across the whole scene and cast, since each one looks fine alone.

### Rule-of-three
Stacking exactly three adjectives, clauses, or examples ("quiet, wary, and a little proud"; "she ran, she stumbled, she kept going"). One triplet is a legitimate rhetorical device. A triplet in every emotional beat is a machine tic.
**Fix:** Cut to two, or expand to a messier four, or break the pattern with a single unadorned word.

**A specific variant worth checking on its own: the "Between X, Y, and Z" opener.** Three items stacked after "Between," resolving into a main clause about what the character realizes or starts to feel. Tends to show up in summary after summary, each time forcing plain, specific setup into the same mold: "Between family, friendships, and the weight of a legacy she never asked for..." / "Between unexpected friendships, a father clinging to a story nobody believes, and a few cracks beginning to form in the walls he's built..." / "Between new friendships, old wounds, and a strange moment in class..." Worth flagging separately from ordinary rule-of-three because it's specifically a blurb/summary-context habit — stacking three punchy qualities to open a hook is a genre convention in back-cover copy generally, which makes it easy to reach for reflexively and easy to miss as a repeating tell, since any single instance looks like a reasonable choice in isolation. Check summaries and blurbs for this construction by name, not just for triplets in general.
**Fix:** Same as above, plus: for blurb copy specifically, try leading with one small, concrete, specific detail instead of a three-part abstract setup — a single earned image beats three stacked-up nouns.

**A second blurb-specific variant: three short parallel fragments standing alone as their own paragraph.** Different packaging from the "Between" opener, same underlying tic — e.g. "A missing answer. A guarded reaction. A story nobody wants to talk about." Reads as a list because it is one, just with periods instead of commas. Same fix: cut to two, expand to a messier four with varied sentence structure, or (often strongest for a summary) rewrite the three pieces as full sentences of different lengths and grammatical shapes so none of them match each other anymore.

### Negative parallelism / "negation pivot"
"It wasn't X, it was Y." / "This isn't about X — it's about Y." The single most-cited tell in large-sample studies (a Washington Post analysis of ChatGPT logs flagged it as a leading marker). Sounds insightful; is actually a template.
**Fix:** Say the true thing directly. Cut the throat-clearing setup.

### Negation-fragment stacking
A short affirmative statement followed by a cascade of two-or-three-word negated fragments that re-explain it by listing its opposite: "I need someone to see it. Properly. Not glancing. Not politely." Distinct from rule-of-three (these aren't parallel items, they're negations of the same single claim) and from negative parallelism (no "it wasn't X, it was Y" template) — its own thing. "Properly" already excludes glancing and politeness; stacking the exclusions on top doesn't add information, it dresses up a repeat as dramatic staccato rhythm. Same disease as the "trust the reader" family above, wearing fragments instead of a full sentence.
**Fix:** Cut the fragment stack entirely. If the affirmative needs more than itself, it needs one genuinely specific image or contrast — not a list of what it isn't.

### Editorializing "-ing" tails
Bolting a vague significance-clause onto the end of a sentence or action: "...cementing their friendship," "...underscoring how much had changed." The prose narrates and then explains its own meaning in the same breath.
**Fix:** Cut the tail. Trust the reader to feel the significance from the action itself. If it needs explaining, the scene isn't doing its job yet — fix the scene, don't add a label.

### Show-then-tell (stating what a silence "said")
Setting up that something is unspoken, wordless, or implicit — then immediately spelling out exactly what it "said" anyway, often as italicized quasi-dialogue right after. "Nothing dramatic, nothing that needed saying out loud. Just *I see you. I'm glad you're here.*" The setup promises the reader gets to do the inferring; the very next clause takes the inference away and hands over the answer instead. This is the sharpest version of a broader habit worth watching for generally: assuming the reader can't be trusted to get it from the concrete detail alone, so the prose supplies the translation just in case.
**Fix:** Pick one. Either render the gesture and stop — trust it — or have the character actually say the thing out loud and drop the "unspoken" framing entirely. Never both. If cutting the translation leaves the moment feeling like it didn't land, that's a sign the gesture itself wasn't specific enough yet, not a reason to keep the translation.

### Em dash density
Not a ban — dashes are a real, useful tool for interruption and aside, and plenty of good prose voices lean on them. The tell is *frequency*, not presence: multiple per paragraph, every paragraph, for pages.
**Fix:** Read a page and count them. If there are more than one or two per paragraph on average, convert some to periods, commas, or parentheses — whichever actually fits the rhythm of that specific sentence.

### Puffery / empty-summary reflexes
"In the end, it was a moment that would stay with her." "Overall, it had been a day like no other." Reflexive summarizing or grand-statement closers, especially on scenes too small to need one.
**Fix:** End on the concrete last beat, not a narrator's verdict on it.

### Downshifting to a generic analogy
Building toward something specific and true to the character, then hedging it away — "she didn't think about it as often as this made it sound," "mostly," "not really" — and landing on the single most universal comparison available. ("Mostly it was just true, the ordinary kind of true, like weather — you dressed for it and got on with your day.") Weather isn't rooted in this character, this house, or this story; it's the comparison *any* narrator could reach for about *anyone*. Often paired with a slide into generic "you" address, which drops the specific character's POV entirely in favor of a relatable-sounding aphorism aimed at no one in particular. It reads as reaching for wisdom instead of staying with the actual person.
**Fix:** Cut the hedge. Replace the generic analogy with something only this character's specific world would produce — a detail the story has actually earned, not a comparison borrowed from nowhere.

---

## Tier 2 — vocabulary scan (fast, but the fastest-fading tier — don't be dogmatic)

These words spike hard in LLM output relative to human baselines, but they're also just... words. A character can plausibly say "intricate." The problem is frequency and register-mismatch (a wry teenage narrator suddenly reaching for "multifaceted").

Highest-value words to scan for in narration (condensed — full ~300-word bank in the reference file): **delve/delving, underscore(s)/underscoring, showcase/showcasing, pivotal, intricate, meticulous(ly), realm, tapestry, testament, boast(s), garnered, notably, comprehensive, multifaceted, nuanced, seamless(ly), leverage/leveraging, foster(ing), elevate, embark, navigate, landscape (metaphorical), palpable, vibrant, robust, holistic, poised, resonate, crucial, unlock, harness.**

Common phrase-level offenders: "in today's world," "it's worth noting," "a testament to," "stands as a reminder," "at the end of the day," "paving the way," "a tapestry of," "breaking barriers."

**Fix:** Replace the abstract/vague word with something concrete and specific to the scene. "A robust friendship" tells you nothing. "A friendship that survived a shared muffin ritual and one very bad Tuesday" tells you something. Specificity is, definitionally, the opposite of a generic tell.

---

## Repetition scan — the tic no word list can catch

Every tell above assumes a check against a known list. This one doesn't need a list at all: **any word or construction recurring more than a couple of times across a short piece is a tic, whether or not it's a documented AI tell.**

**"The way" specifically has earned its own flag, separate from the general list below.** It has proven to be the single worst recurring offender in long-form drafts — not a one-time fluke that gets fixed and stays fixed, but a tic that comes back fresh in the very next chapter every time, often in double digits per chapter. Being caught once does not appear to inoculate against it recurring later. Grep for "the way" specifically, by itself, before running any broader scan — don't rely on it surfacing as part of a general pass.

**Synonym-swapping isn't the same as fixing a repetition.** "Particular" and "specific" are the same intensifier tic wearing two different words. Same thing with comparison words: "she smelled it the way she always did" and "she smelled it like she always did" are the identical construction with a different linking word — converting instances of one into the other doesn't reduce the actual density of comparison-based description, it just moves the tally into a column that isn't being watched. "The way," "like," and "as if" are one category, not three, for scanning purposes. When fixing a flagged word or phrase, check what job it's actually doing (comparing something to something else? intensifying a noun? hedging around specificity?) and vary *that*, rather than reaching for a same-function synonym and calling it variety.

Beyond that, comparison constructions in general ("the way," "like," "as if"), generic intensifiers ("particular," "certain," "specific," "real"), and vague categorical hedges ("the kind of thing," "that sort of") are the usual suspects, because they're reusable scaffolding — quick to reach for whenever a sentence needs to gesture at "this is a pattern," "this one matters," or "this resists being said plainly," which is exactly why they creep back in every few sentences without the writer noticing.

**"Real" specifically gets a slightly different test than the others.** "Particular" and "specific" are basically never doing real work as bare intensifiers — cut on sight. "Real" can legitimately earn its place, but only when there's an actual contrast sitting next to it: "the real one, not the version she wore to formal dinners" is doing something, because there's a fake/performed version right there to contrast against. "Listened with real interest" isn't contrasting against anything — it's just "interest" with a filler word bolted on, and should either lose "real" entirely or get replaced with something concrete (an action, a specific reaction) instead of an intensified abstraction.

**Fix:** After a draft, actually search the text for anything suspicious — don't rely on a read-through catching it, repetition is precisely the thing a read-through habituates to and stops noticing. If something shows up more than 2-3 times in a chapter, at least half those instances need a genuinely different construction, not a synonym. Varying *what kind* of construction carries the comparison (a flat statement instead of "the way X did," a specific simile instead of "particular") matters more than varying the word itself.

---

## Tier 3 — mostly N/A for narrative chapters, relevant for nonfiction and planning docs

Bold-lead-in bullet lists ("**Term:** definition"), title-case headers, emoji in headers, and heavy structural formatting are real tells — but they're nonfiction/document tells, not fiction tells. A story chapter shouldn't have bullet lists or headers in the first place, so this tier mostly doesn't apply when editing prose chapters.

It *does* apply to nonfiction and planning documents (outlines, story and chapter plans, notes, essays) and to this reference set itself — worth a lighter pass on those if they start to feel like a template rather than a working document. Sycophancy and hedging ("as an AI," "I hope this helps!") are assistant-conversation tells, not relevant to third-person narration at all — skip this tier for fiction entirely.

---

## Calibration — don't overcorrect

- These tells fade on their own timeline — vocabulary tells especially, since model vendors actively tune them out (e.g., em-dash suppression added to some models in late 2025). A word list from 2025 will be stale by the time it matters again. Treat the word bank as a *starting point* for a scan, not gospel.
- Detection tools built on these signals (GPTZero, Turnitin, etc.) are documented as unreliable — sub-80% accuracy in independent testing, with a 61.3% false-positive rate against non-native English writing specifically, because those tools key on predictability and simpler ESL prose reads as "more predictable." The lesson for editing, not just detecting: don't chase an artificial floor of unpredictability for its own sake. The goal is prose that sounds like *this specific narrator*, not prose that would fool a detector.
- A human writer under deadline pressure produces plenty of these same tells naturally (uniform cadence, reflexive summaries, rule-of-three). Fixing them improves the writing regardless of whether AI was involved at all.

## Applying this to dialogue

Do this pass on every spoken line, including sample lines in outlines, pitches and character notes. Those get copied into scenes later.

1. **Read real lines first.** For an existing character, pull several of their canonical lines and note how they talk: sentence length, filler, what excites them. A personality summary ("crisp," "analytical") is not enough to write from.
2. **Cover the name.** If another character in the scene could say the line unchanged, rewrite it.
3. **Check for a quotable line.** If it would work on a poster, it probably came from the writer. Replace it with something the character knows, wants or is avoiding.
4. **Scan the scene for mirrored punchlines** and clipped fragments, across all speakers together.
5. **Don't inherit tics.** Existing notes and recorded scenes may already contain these patterns. Take facts and voice from them, not their slogans.

## Applying this to fiction

Check against the narrator's established voice first. A voice that already leans on fragments and asides resists cadence uniformity better than default AI prose, but check anyway, especially in scenes drafted quickly or scenes with a lot of emotional exposition (a big reveal, the climax) where the temptation to over-explain significance is highest. Watch hardest for: editorializing tails on emotional beats, show-then-tell on any quiet family moment (the instinct to spell out the unspoken keeps coming back), rule-of-three in description of settings/characters, "the way" specifically (it does not stop recurring on its own, so grep for it every single pass), other personal crutch phrases creeping back in chapter over chapter, and vocabulary register slipping into something too formal for the narrator's internal voice (delve, multifaceted, resonate).
