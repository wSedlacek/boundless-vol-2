# Full Word Bank & Research Backing

Companion to `../SKILL.md`. This is the exhaustive version — only worth opening for a deep pass or if the condensed Tier 2 list wasn't enough.

## Full vocabulary bank

Grouped loosely by how strongly each is documented to spike in LLM output vs. human baselines.

**Highest-signal (large frequency-ratio jumps in peer-reviewed corpus studies):**
delve, delves, delving, underscore, underscores, underscoring, showcase, showcases, showcasing, pivotal, intricate, meticulous, meticulously, multifaceted, boast, boasts, garnered, notable, noteworthy, nuanced, nuances

**Strong secondary tier:**
realm, realms, tapestry, testament, seamless, seamlessly, streamline, strategically, leverage, leveraging, foster, fostering, elevate, elevating, embark, embarking, navigate, navigating, landscape (used metaphorically, e.g. "the landscape of X"), poised, palpable, resonate, resonates, crucial, comprehensive, robust, holistic, vibrant, dynamic, unlock, harness, harnessing, empower, empowering, orchestrating, optimizing, necessitate, offering (as a noun-ish filler)

**Crowdsourced / lower-confidence but widely reported:**
game-changer, transformative, groundbreaking, cutting-edge, unparalleled, unwavering, indelible, profound, deeply rooted, rich (as in "rich history/heritage"), enduring, captivating, breathtaking, must-visit, journey (metaphorical, "embark on a journey")

## Full phrase bank

**Preambles / hedges:**
"It's important to note," "It's worth noting," "It is worth remembering," "No discussion would be complete without"

**Puffery formulas:**
"stands as a testament to," "plays a vital/pivotal role," "leaves a lasting legacy," "rich cultural heritage," "deeply rooted," "enduring legacy," "nestled in the heart of," "captivates both residents and visitors alike"

**False ranges:**
"From X to Y" used to imply a spectrum where none really exists ("from intimate gatherings to global movements")

**Empty summaries:**
"In summary," "In conclusion," "Overall," used reflexively on passages too short to need one

**Cliché transitions/openers:**
"In today's fast-paced world," "In the ever-evolving landscape of," "Let's dive in," "Without further ado," "At the end of the day," "Master the art of," "Unlock the secrets of," "Push the boundaries of," "Paving the way for," "Breaking barriers"

**Leftover-conversational (only relevant if editing something that started as a chat response rather than prose):**
"I hope this helps!," "Certainly!," "Of course!," "Let me know if you need anything else," "Feel free to expand this section"

## The core research (for context, not required reading before an edit pass)

- **Kobak et al., Science Advances (2025)** — analyzed 15+ million PubMed abstracts (2010–2024) using an "excess mortality"-style statistical method adapted to word frequency. Found hundreds of style words spiked abruptly after ChatGPT's late-2022 release; "delves" appeared at roughly 28x its pre-LLM baseline, "underscores" ~14x, "showcasing" ~11x. Estimated at least 13.5% of 2024 abstracts showed LLM involvement, up to 40% in some subfields. Full list of ~900 flagged words is public (berenslab/llm-excess-vocab on GitHub).
- **Reinhart et al., PNAS (2025)** — quantified grammatical-level tells: instruction-tuned models use present-participial clauses (the "-ing" tails) at roughly 5x the human rate, nominalizations at 1.5–2x, and specific words like "camaraderie" and "tapestry" at wildly elevated rates (roughly 150x for some model/word pairs). Notably, their classifier confused different versions of the *same* model with each other more often than it confused humans with AI — meaning each model has a strong, consistent "accent" of its own.
- **Juzek & Ward (2025, "Why Does ChatGPT 'Delve' So Much?")** — traced a chunk of the vocabulary effect to RLHF (reinforcement learning from human feedback): words that survived human-preference tuning skew toward this same register-inflated vocabulary, suggesting the tells are partly a side effect of how these models get tuned to sound "helpful" and "thorough," not just a training-data artifact.
- **Weber-Wulff et al. (2023)** and the **Stanford/Liang et al. (2023)** studies — the reliability half of the picture. Detection tools (GPTZero, Turnitin, Originality.ai, etc.) scored below 80% accuracy across the board, and — critically — falsely flagged 61.3% of essays written by non-native English speakers as AI-generated, because the tools key on "predictability" (perplexity), and simpler, more standard ESL prose reads as more predictable to these classifiers. Paraphrasing collapses detector accuracy almost entirely. This is the reason the SKILL.md calibration section warns against treating any word list as gospel or chasing "unpredictability" as a goal in itself.
- **Evolution note:** vendors are actively tuning these tells away — OpenAI added em-dash suppression (on request) to a late-2025 model update, and sycophancy metrics have been a moving target across GPT-4o and GPT-5. This means vocabulary- and tone-level tells have a short shelf life; structural/cadence tells (burstiness, rule-of-three, negative parallelism) have proven far more stable across model generations, which is why the SKILL.md ranks them higher.

## A note on detection tools

If ever asked to run text through or evaluate against a detector (GPTZero-style perplexity/burstiness scoring, etc.): the research above should make you skeptical of any confident verdict either direction. Sub-80% accuracy and a documented bias against non-native and simply-written prose means a "detected as AI" result is weak evidence at best, and should never be the sole basis for an accusation or a rewrite decision.
