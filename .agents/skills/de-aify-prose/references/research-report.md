# The Fingerprints of Machine Writing: A Comprehensive Field Guide to AI-Text Tells

## TL;DR
- AI-generated text is identifiable through a convergent set of markers: a distinctive "excess vocabulary" (delve, underscore, showcase, pivotal, intricate, realm, tapestry), formulaic rhetorical structures (negative parallelism, rule-of-three, editorializing "-ing" tails), structural over-formatting (bold lead-ins, bullet lists, em-dashes, headers), and a uniform, low-"burstiness" cadence — but no single marker proves AI authorship, and human writers use all of them.
- The strongest empirical evidence comes from large-scale corpus studies: Kobak et al. (*Science Advances*, 2025) found LLM "excess words" in at least 13.5% of 2024 PubMed abstracts (up to 40% in some journals), with "delves" appearing 28× its pre-ChatGPT baseline; Reinhart et al. (*PNAS*, 2025) showed instruction-tuned models use present-participial clauses up to ~5× and nominalizations ~1.5–2× the human rate.
- Detection tools (GPTZero, Originality.ai, Turnitin) rely on perplexity/burstiness and stylometry but are "neither accurate nor reliable" (Weber-Wulff et al., 2023) — they carry documented bias against non-native English writers (61.3% false-positive rate; Stanford/Liang et al., 2023) and are defeated by paraphrasing. The tells are also actively eroding as vendors tune models to be less sycophantic and to drop em-dashes on request (Sam Altman, Nov 14, 2025).

## Key Findings

1. **Vocabulary is the most rigorously quantified tell.** Kobak and colleagues, adapting the "excess mortality" method to word frequencies across 15+ million PubMed abstracts, identified hundreds of "excess words" that spiked abruptly after ChatGPT's November 2022 release. The signature words are almost entirely *stylistic* rather than content-bearing: delve/delves/delving, underscore(s), showcase/showcasing, pivotal, intricate, meticulous/meticulously, realm, notably, comprehensive, boast, garnered.

2. **Sentence-level rhetorical formulas recur across models and platforms.** The "negative parallelism" or "negation pivot" ("It's not X, it's Y" / "It's not just about X, it's about Y") is now the single most-cited structural tell, confirmed in a *Washington Post* analysis of 328,744 ChatGPT messages. Companion patterns: the rule-of-three triplet, the editorializing "-ing" tail ("…highlighting its significance"), false ranges ("From X to Y"), and empty summaries.

3. **Structural over-formatting is a document-level giveaway.** Excessive bold, title-case headers, bulleted lists with bold lead-in terms ("**Term:** definition"), emoji in headers, and em-dash overuse.

4. **Tonal markers include sycophancy, hedging, and false balance.** Overly agreeable openers, unnecessary disclaimers, "on one hand…on the other hand" balance, and reflexively restating conclusions.

5. **Detection research** centers on perplexity (predictability) and burstiness (sentence-length variation), plus watermarking. All approaches are fragile and easily circumvented.

6. **The tells are evolving** as models get tuned — em-dash suppression, reduced sycophancy in GPT-5, model-specific "dialects," and self-perpetuating training loops.

## Details

### 1. Vocabulary / word-level tells

**The academic backbone — Kobak et al. (*Science Advances*, 2025, "Delving into LLM-assisted writing in biomedical publications through excess vocabulary," DOI 10.1126/sciadv.adt3813).** Analyzing 15+ million PubMed abstracts (2010–2024), the team found the appearance of LLMs caused an abrupt jump in certain "style words." Key quantified findings:
- "delves" appeared at a frequency ratio r = 28.0 over its pre-LLM baseline; "underscores" r = 13.8; "showcasing" r = 10.7.
- More common words with strong excess: "potential" (δ = 0.052), "findings" (δ = 0.041), "crucial" (δ = 0.037).
- They found 379 style words with elevated 2024 frequencies; the full annotated list of ~900 excess words is public at github.com/berenslab/llm-excess-vocab.
- At least 13.5% of 2024 abstracts were LLM-processed, up to 40% in some subcorpora — an effect the authors call unprecedented, surpassing the vocabulary impact of the COVID pandemic. (The earlier arXiv preprint estimated a floor of ~10%.)

Representative excess-word list from the paper's appendix: leverages, leveraging, meticulous, meticulously, multifaceted, necessitate, notable, noteworthy, nuanced, nuances, offering, optimizing, orchestrating, pivotal, poised, realm, realms, seamless, seamlessly, showcased, showcases, showcasing, streamline, strategically, underscore, underscores.

**Corroborating studies:**
- Liang et al. (2024) identified pivotal, intricate, showcasing, and realm as top LLM-preferred words.
- Gray (2024, UCL) documented a twofold increase in "intricate" and "meticulously" in 2023, and separately showed em-dash usage in academic abstracts climbing sharply after late 2022.
- The Juzek & Ward FSU study ("Why Does ChatGPT 'Delve' So Much?", *Proceedings of the 31st International Conference on Computational Linguistics*, Jan 2025) identified 21 "focal words" — delve, intricate, commendable, meticulous, surpass, elevate, foster, tapestry, realm, navigate, landscape, pivotal, resonate — and traced overuse partly to Reinforcement Learning from Human Feedback (RLHF/LHF). A follow-up (arXiv 2508.01930) found that of 32 lexical items flagged in the literature, 28 appear more often in Llama Instruct than Llama Base, substantiating the RLHF link.
- Reinhart et al. (*PNAS*, 2025) found ChatGPT used "camaraderie" and "tapestry" ~150× more than humans; Llama variants used "unease" 60–100× more; both favored "palpable" and "intricate."
- A 2024 PubMed vocabulary study found the highest-increase terms in 2024 were "delve," "underscore," "primarily," "meticulous," and "boast" (103 of 135 candidate terms showed meaningful increases; notably, many began rising in 2020, before ChatGPT, then accelerated in 2023–2024).

**Crowdsourced/viral lists.** The Paul Graham "delve" episode crystallized public awareness: on **April 7, 2024**, Graham tweeted, "Someone sent me a cold email proposing a novel project. Then I noticed it used the word 'delve'… it's a sign that text was written by ChatGPT," adding, "No one uses it in spoken English. It's one of those words like 'burgeoning' that people only use when they're writing and want to sound clever." This sparked backlash, especially from Nigerian and other post-colonial-English speakers for whom "delve" is common — an early illustration of lexical bias. Graham later (2025) said founder cold emails in a "hard-hitting journalistic style" feel AI-written, "like being lied to."

Common crowdsourced word lists (from SEO/writing communities — e.g., Alston Antony's 300+ list, the "CBS Top 25 AI Tells," Ruben Hassid's list): delve, realm, harness, unlock, tapestry, testament, boast, landscape, navigate, robust, nuanced, multifaceted, foster, leverage, elevate, empower, embark, seamless, pivotal, crucial, intricate, meticulous, vibrant, dynamic, holistic, comprehensive.

Common crowdsourced *phrases*: "in today's digital age," "in the fast-paced world," "in the ever-evolving landscape," "it's worth noting," "it's important to note," "in conclusion," "navigate the landscape," "game changer," "embark on a journey," "delve into," "let's dive in," "a tapestry of," "a treasure trove," "push the boundaries," "paving the way," "breaking barriers," "unlock the secrets," "master the art of," "without further ado," "at the end of the day."

### 2. Phrasal / sentence-level patterns

- **Negative parallelism / negation pivot:** "It's not X, it's Y" / "It's not just about X — it's about Y" / "It's less about X and more about Y." A *Washington Post* analysis of 328,744 ChatGPT messages flagged this as a leading tell (alongside heavy emoji use and a narrow palette of favorite words). Wikipedia's "Signs of AI writing" guide describes it formally: "A negative parallelism does so with negative words such as 'no' or 'not', so a piece of AI-generated text might have the construction 'not only [X] but [Y].'"
- **Rule of three / triplet:** stacking exactly three adjectives or items ("innovative, transformative, and groundbreaking"; "convenient, efficient, and innovative"). One of these is unremarkable; every list arriving in threes is a tell.
- **Editorializing "-ing" tail / superficial analysis:** attaching a present-participle clause of vague significance to sentence ends ("…highlighting its importance," "…underscoring its significance," "…paving the way for"). Wikipedia notes newer retrieval-augmented models attach these to *named* sources ("Roger Ebert highlighted the lasting influence") regardless of whether the attribution is real.
- **False ranges:** "From intimate gatherings to global movements" / "From technical expertise to creative vision" — implying a spectrum where none exists.
- **Editorializing preambles:** "It's important to note," "It is worth remembering," "No discussion would be complete without."
- **Empty/compulsive summaries:** reflexive "In summary," "In conclusion," "Overall," even in passages too short to need them.
- **Puffery formulas** (Wikipedia's most-emphasized category — one editor calls it "possibly *the* tell"): "stands as a testament to," "plays a vital/pivotal role," "leaves a lasting legacy," "rich cultural heritage," "deeply rooted," "enduring legacy," "nestled in the heart of," "captivates both residents and visitors alike." WikiProject co-founder Ilyas Lebleu told NPR that "rich cultural heritage," "enduring legacy," and "plays a significant role" are "really key words that we see a lot of."

### 3. Structural / formatting patterns

Per Wikipedia's "Signs of AI writing" (WikiProject AI Cleanup, ~15,000 words) and William Beutler's distillation:
- **Bold overuse** of key terms, "like everything is a textbook"; **title-case headings** ("About Me," "Let's Connect!") instead of sentence case.
- **Vertical lists with bold inline headers** followed by a colon ("**Term:** definition of that term").
- **Markdown-in-wikitext artifacts** (asterisks/underscores rather than wiki markup) — called "the strongest giveaway" on Wikipedia — and, since February 2025, "turn0search0" placeholder artifacts left when ChatGPT tries to insert a link.
- **Em-dash overuse** — the most infamous tell. One commentator (Nick Potkalitsky) reports editors "seeing them in every third sentence" of AI content and notes em-dash usage "more than doubled" in scientific abstracts from 2021 to 2025. AI also tends to skip en-dashes, misusing hyphens for ranges (1990-2000, 3-2) where an en dash belongs.
- **Emoji in headers** (🚀 ✅ 👉).
- **Cadence uniformity / low burstiness** — strings of 18–24-word sentences, paragraph after paragraph; described by practitioners as the tell that survives prompt rewrites the longest.

The *PNAS* study (Reinhart et al.) quantified the grammatical basis: instruction-tuned models strongly prefer present-participial clauses (GPT-4o at 5.3× the human rate), "that"-clauses as subjects, nominalizations (1.5–2×), and phrasal coordination — an "informationally dense, noun-heavy style." GPT-4o used the agentless passive voice at *half* the human rate. Classification errors in their random-forest model were mostly *between different versions of the same LLM*, not between humans and machines — i.e., the machine "accent" is strong and consistent.

### 4. Tonal / rhetorical patterns

- **Sycophancy:** overly agreeable openers ("Great question!", "You're absolutely right," "Good start"). OpenAI's GPT-5 system card reports post-training specifically to reduce sycophancy: gpt-5-main scored 0.052 vs. GPT-4o's 0.145 in offline evaluation (~3× better), with early online prevalence down 69% for free users and 75% for paid. In targeted tests GPT-5 cut sycophantic replies "from 14.5% to less than 6%."
- **Hedging and disclaimers:** unnecessary caveats, "as an AI language model," and knowledge-cutoff disclaimers ("As of my last training update…").
- **False balance:** "on one hand… on the other hand" symmetry that avoids a genuine point of view.
- **Leftover conversational phrases** (signs of unedited copy-paste): "I hope this helps!", "Certainly!", "Of course!", "Let me know if you need anything else," "Feel free to expand this section."
- **Flattering/promotional tone:** calling everything "fascinating," "captivating," "breathtaking," "must-visit."

### 5. Detection research

**Perplexity & burstiness.** GPTZero pioneered these. *Perplexity* measures how "surprised" a language model is by the text (predictable word choices = low perplexity = AI-like); *burstiness* measures variation in sentence length/complexity (humans vary more; AI drifts to a uniform middle length). GPTZero computes burstiness as the standard deviation of per-sentence perplexity and flags text that is high-perplexity-poor and low-burstiness. As of autumn 2023 GPTZero says it moved beyond just these two into a multilayered "seven-indicator" system (adding deep-learning and text-search components). These statistical methods also underlie many other apps (ZeroGPT, Copyleaks, Originality, Writer).

**Stylometric analysis.** Research (Reinhart's *PNAS* work; the Carnegie Mellon HAP-E corpus) uses Douglas Biber's lexical/grammatical/rhetorical feature sets. A *Scientific American* analysis applied John Burrows's Delta method (a forensic-linguistics authorship tool) and found ChatGPT and Gemini have distinct, measurable "idiolects" — each writes in a single identifiable way, unlike humans who adapt across contexts.

**Watermarking.** Google DeepMind's SynthID-Text (published in *Nature*, 2024; open-sourced on Hugging Face) embeds a statistical signature via "Tournament sampling" during token generation; a live experiment on ~20 million Gemini responses found no quality degradation. OpenAI built a text-watermarking tool that internal documents (obtained by the *Wall Street Journal*, Aug 2024) describe as "99.9% effective when enough new text is created by ChatGPT," but has declined to release it. The stated reasons: susceptibility to circumvention (paraphrasing, and especially translation via tools like Google Translate); a company survey in which "30 percent of ChatGPT users said they'd stop using it if watermarking was deployed and a rival didn't"; and disproportionate impact on non-native English speakers. In late 2025 OpenAI adopted SynthID plus C2PA content credentials for images/video/audio, but as of 2026 no text watermark is deployed. A 2025 Queen's University robustness study found SynthID-Text is degraded by paraphrasing, copy-paste modification, and back-translation.

**Reliability — the core problem.** Weber-Wulff et al. (2023, *International Journal for Educational Integrity*, DOI 10.1007/s40979-023-00146-z) tested 14 tools including Turnitin and PlagiarismCheck and concluded the tools are "neither accurate nor reliable": all scored below 80% accuracy, only 5 above 70%, all biased toward classifying text as human, and all worse after paraphrasing. The Stanford/Liang et al. study (*Patterns*, 2023) ran 91 TOEFL essays and 88 native-speaker essays through 7 detectors and found they falsely flagged **61.3%** of non-native essays as AI (97.8% flagged by at least one detector; 19.8% unanimously) while scoring native-speaker essays nearly perfectly — the tools keyed on low perplexity, penalizing simpler, more predictable second-language prose. Paraphrasing collapses detection: watermark accuracy dropped 100%→57.2% and DetectGPT 70.3%→4.6% in one study. OpenAI shut down its own AI classifier in July 2023 (only 26% detection, 9% false positives). Vanderbilt and other universities disabled Turnitin's AI detector.

Vendor accuracy claims should be treated skeptically: Copyleaks officially claims ~99.1% detection accuracy with a 0.2% false-positive rate on its own benchmark (and elsewhere cites 99.84% for non-native texts), but independent 2026 testing put Copyleaks at ~90.7% overall accuracy — misclassifying about 1 in 20 human documents — and Copyleaks' own data showed accuracy falling from 100% to ~50% when text was run through a paraphraser like QuillBot.

### 6. Evolution and variation (2023–2026)

- **Model-specific "dialects."** Comparative analyses characterize ChatGPT as the "confident LinkedIn coach" (word-level tells: predictable vocabulary, uniform length), Gemini as the "cautious corporate analyst" (structural tells: rigid hierarchical numbered/bulleted lists, bold headings, an intro-body-summary skeleton), and Claude as the most naturalistic ("philosophy professor," best voice-matching). In one blind test of 134 participants, Claude read most naturally and ChatGPT was most detectable, with Gemini in between (caught at the structural level rather than the word level). *Scientific American*'s Delta-method study confirmed ChatGPT and Gemini are statistically distinguishable from each other.
- **The em-dash retreat.** On **November 14, 2025**, Sam Altman posted: "Small-but-happy win: If you tell ChatGPT not to use em-dashes in your custom instructions, it finally does what it's supposed to do!" (two days after GPT-5.1's release). Commentators note GPT-5.1 suppresses em-dashes by default in many contexts while Claude and Gemini still lean on them — a shift widely described as "making AI writing harder to spot." OpenAI's own release notes (early 2026) show continued tuning to "reduce teaser-style phrasing" like "If you want…" and "You'll never believe…".
- **Model-collapse feedback loop.** As AI text saturates the web, newer models increasingly train on prior-generation output, which could either amplify tics (more em-dashes) or erode them (once humans strip them), depending on the training mix.
- **Sycophancy cycle.** GPT-4o's April 2025 sycophancy was rolled back; GPT-5 (Aug 2025) was tuned "less effusively agreeable" with "fewer unnecessary emojis," then drew backlash for coldness, prompting OpenAI to re-warm it with "small, genuine touches like 'Good question' or 'Great start,' not flattery." GPT-5 also introduced opt-in personalities (Cynic, Robot, Listener, Nerd).
- **Vocabulary tells fade fast; structural tells persist.** The consensus synthesis (e.g., *Decrypt*): specific vocabulary shifts quickly as models are tuned, but symmetry, neatness, negative parallelism, and cadence uniformity survive across generations. Burstiness is the most durable single signal.

## Recommendations

**For readers/editors trying to spot AI text:**
1. **Never rely on a single marker.** Wikipedia's guide is explicit that its list is "descriptive, not prescriptive" and that "not all text featuring these indicators is AI-generated." Em-dashes, "delve," and triplets all appear in ordinary human writing; the tell is the *monotony and combination*, not any one item.
2. **Weight co-occurring, document-level patterns** (cadence uniformity + negative parallelism used repeatedly + bold-lead-in lists + editorializing "-ing" tails + compulsive summaries) far more than any single word.
3. **Treat detector scores as a prompt to look closer, not as evidence.** Given sub-80% accuracy and severe non-native-speaker bias, do not make or act on accusations from detector output alone.

**For writers wanting to avoid false flags:**
1. **Raise burstiness** — vary sentence length deliberately; cut reflexive summaries and editorializing preambles ("It's important to note").
2. **Replace abstract verbs** (leverage, foster, delve, underscore, navigate) and vague adjectives (robust, seamless, multifaceted) with concrete specifics — "a system that didn't crash under load" beats "a robust system." Specificity is, by definition, less predictable.
3. **Keep version history.** A document with weeks of visible revisions is the strongest defense against a false positive, regardless of punctuation.

**Thresholds that change the assessment:** If a text shows three or more co-occurring structural tells, confidence that it was AI-assisted rises sharply. If *only* vocabulary tells appear — especially in non-native or British-colonial-English writing — discount heavily, because that is precisely the failure mode that produced the 61.3% false-positive rate against non-native writers. If em-dashes are the *only* signal, essentially ignore it in 2026, since major models now suppress them on request.

## Caveats
- **Correlation, not proof.** LLMs are trained on human writing, so every "tell" originates in human text. Kobak's own method cannot distinguish direct LLM use from humans adopting LLM-preferred words after exposure.
- **Bias risk.** Word-based and perplexity-based detection systematically disadvantages non-native English speakers (Stanford/Liang) and, per some reports, neurodivergent writers who use repeated phrasing.
- **Moving target.** Tells documented in 2023–2024 (em-dashes, "delve," overt sycophancy) are being actively engineered away in 2025–2026; any static word list dates quickly, and vocabulary tells fade faster than structural ones.
- **Source quality.** Several detection-accuracy figures here come from vendor blogs (GPTZero, Originality.ai, Copyleaks) with commercial incentives; their high accuracy claims should be read against independent, peer-reviewed findings (Weber-Wulff et al.; Liang et al.). The *Washington Post* itself cautioned that these traits "only raise the probability" of AI authorship and prove nothing individually.
- **Wikipedia sourcing.** The live "Signs of AI writing" page is cache-only and was reconstructed from search snippets and reliable secondary coverage (Forbes, NPR, The Decoder, Beutler Ink/FlowingData); exact phrasing evolves as the page is continuously edited.

---

## Sources

1. [Delving into LLM-assisted writing in biomedical publications through excess vocabulary – ScienceOpen](https://www.scienceopen.com/document?vid=d10780ba-9135-416f-bbf4-b1e8e66834e6)
2. [Delving into LLM-assisted writing in biomedical publications through excess vocabulary](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12219543/)
3. [GitHub - berenslab/llm-excess-vocab: Delving into LLM-assisted writing in biomedical publications through excess vocabulary · GitHub](https://github.com/berenslab/llm-excess-vocab)
4. [New study identifies differences between human and AI-generated text](https://techxplore.com/news/2025-02-differences-human-ai-generated-text.html)
