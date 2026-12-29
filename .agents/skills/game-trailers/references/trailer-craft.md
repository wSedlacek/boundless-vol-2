# Game Trailer Craft & Structure Reference

Distilled from industry-standard game trailer editing methodology (including Derek Lieu's Video Game Trailer Academy principles) adapted for hybrid AI + gameplay production.

> **Golden Rule:** *"Act like more people will see your trailer than will ever play your game."* A trailer is not a mood reel for people who already love your game—it is a functional pitch to strangers scrolling on mute.

---

## 1. Trailer Archetypes & Budgets

| Archetype | Target Length | Gameplay vs. AI Ratio | Primary Job | Must Include | Avoid |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Teaser** | 15–30s | 20–50% gameplay / 50–80% cinematic or key art | Signal existence, lock tone, tease a mystery or date | Unmistakable visual hook, one memorable image, title + date/CTA | Trying to explain every mechanic |
| **Reveal / Announcement** | 60–90s (hard cap) | 60–80% gameplay / 20–40% AI cinematic bridges | Answer *"What is this game, what do I do, and why this one?"* | Genre baseline in first 10s, core loop, escalation, climax, title + CTA | Slow 20s logo/landscape intro; endgame visual chaos before basics |
| **Launch Trailer** | 60–90s | 65–85% gameplay / 15–35% cinematic payoffs | Convert fence-sitters into players today | Emotional arc, feature variety, boss/story highs, "Play / Out Now" CTA | Feeling like an identical re-cut of the reveal |
| **Update / Expansion** | 45–75s | 75–90% gameplay / 10–25% cinematic highlights | Show concrete *new* playable content fast | Fast "what's new" visual proof, clear before/after stakes | Re-explaining the base game from scratch |
| **Social Vertical (9:16)** | 15–30s | 70–90% gameplay / 10–30% punchy cinematic hook | Stop the scroll in 1.5s on muted autoplay | Immediate action/payoff at `t=0.0s`, big centered text, tight loop | Blind center-cropping a 16:9 trailer; tiny UI; text in platform chrome zones |

**The "Meal Size" Rule:** If you only have 45 seconds of distinct, escalating footage, cut a blistering 45-second trailer. Padding to 90 seconds by repeating the same mechanic or adding filler landscape shots actively lowers conversions.

---

## 2. Structural Architecture (The Verbal-Pitch Spine)

A strong trailer mirrors a 3-sentence verbal pitch:

1. **Hook (`0:00–0:05`) — Stop the scroll on mute.**
   - Drop straight into kinetic action, an unmistakable visual premise, or a striking anime/cinematic beat that cuts directly into gameplay.
   - **Never** open with studio logos, publisher cards, black screens, or slow fades from black.
2. **Genre Baseline (`0:05–0:15`) — Answer "What am I looking at?"**
   - Show the core verb cleanly (walking/exploring, turn-based battle, parry/dodge, deck-building, puzzle interaction) with readable framing.
   - Do **not** start with late-game particle-soup explosions; viewers need simple rules first so late-game escalation actually lands.
3. **The "Ice Cream Shop" Pivot (`0:15–0:35`) — Why *this* game?**
   - Once the viewer knows you're an ice cream shop (the genre), show what makes your shop worth crossing town for (your unique twist, art identity, mechanic, or story hook).
   - This is the ideal window to introduce hybrid beats (e.g., an AI-animated dramatic character close-up cutting into the matching in-game ultimate or story confrontation).
4. **Escalation & Complications (`0:35–0:55`) — Raise the stakes.**
   - Speed up cut cadence with the music. Show tougher enemies, new biomes, higher-tier abilities, party/cast dynamics, or narrative peril.
   - Every clip must either **explain a new layer**, **escalate stakes**, or **evoke emotion**. Cut anything redundant ("kill your darlings").
5. **Climax & Final Button (`0:55–1:15`) — The peak and the release.**
   - Build via music riser -> brief tactical silence (0.2–0.5s) -> biggest visual payoff (boss clash, legendary reveal, transformation, or dramatic turn).
   - Cut cleanly to the **Logo / Title Card** + **Call to Action** (platform icons, URL, release window, or "Play Now"), holding 3–5 seconds so viewers can absorb the name.
   - Optional **post-logo stinger** (2–4s): a funny, eerie, or hype micro-beat after the title card that rewards watching to the end.

---

## 3. Gameplay Capture & Visual Clarity Rules

- **Capture "Ideal" Gameplay:** Real casual play looks hesitant and sloppy. Rehearse routes, trigger crisp dodges/crits/combos, move the camera smoothly, and stage encounters so the viewer feels the *fantasy* of playing well.
- **No Empty Environment Montages:** Slowly panning over an empty forest or hallway tells players nothing about the game. If you show an environment, put living motion or gameplay interaction inside it (a character running through rain, a boss silhouette emerging, weather/combat particles).
- **Eye Trace Across Cuts:** Track where the viewer's eye sits at the end of Shot A and place the focal subject of Shot B near that same screen region (or lead the eye along a clear motion vector). Jumping the focal point wildly across corners forces the brain to re-scan on every cut and makes fast montages feel like visual mush.
- **Shot-Length Burstiness:** Never cut on a rigid metronome (e.g., every 2.0s). Pair bursts of rapid action cuts (`0.6s`, `0.8s`, `0.7s`) with a deliberate longer payoff (`3.2s`–`4.0s`) so the viewer's eyes can actually register the coolest mechanic before the next flurry.
- **Action Continuity:** Anchor consecutive cuts logically—if a character leaps or winds up a strike in Shot A (e.g., an AI anime close-up), land the impact in Shot B (real gameplay hit with screen shake and SFX).

---

## 4. Hybrid Trailers (Blending AI Cinematics with 2D / Pixel / 3D Gameplay)

For indie, retro, 2D pixel-art, or RPG projects, the highest-performing AI trailer pattern is **Hybrid Staging**:

- **AI owns:** Opening atmospheric hook, animated character portraits/cut-ins, dramatic story tableaus (wind, rain, glowing eyes, rival standoffs), impossible wide vistas, and logo/outro transitions.
- **Engine owns:** All movement, combat loops, menus, dialogue boxes, HUDs, damage numbers, and boss mechanics.
- **How to bridge the visual jump cleanly:**
  1. **Palette Lock:** Extract 4–6 exact hex colors from the game's actual sprites/tiles and enforce them in the AI style prompt and post-production LUT.
  2. **Intentional Transition Language:** Use a repeating bridge motif between AI anime/cinematic frames and pixel/3D gameplay—such as a CRT scanline tear, chromatic-aberration glitch, directional slash wipe, or white impact flash. Intentional contrast reads as style; accidental hard cuts read as mismatched assets.
  3. **Match Composition:** Frame the AI shot's last frame to mirror the silhouette/position of the in-game sprite or 3D camera angle on the very next frame.

---

## 5. Title Cards & Copywriting Rules

- **Test without title cards first.** Watch the rough cut muted with zero text cards. Add text *only* where visuals alone cannot communicate a crucial hook or structural turn.
- **Never write generic checklists:**
  - *Bad:* `"EXPLORE A VAST WORLD"` / `"OVER 100 ITEMS"` / `"EPIC TURN-BASED COMBAT"` / `"EMBARK ON AN UNFORGETTABLE JOURNEY"`
  - *Good:* `"ONE SAVE. DS, 3DS & WEB."` / `"THREE ACTS. TWO REGIONS."` / `"EVERY BULLET BENDS TIME"`
- **De-AI-ify every word:** Check all title cards, taglines, and VO scripts against `.agents/skills/de-aify-prose/SKILL.md`. Ban *"In a world where..."*, *"realm"*, *"tapestry"*, *"unleash"*, *"delve"*, *"embark"*, stacked triplets, and mirrored slogan pairs unless genuinely earned.
- **Readability timing:** Hold every title card long enough to be read **twice** aloud (~2.0–3.0s for 3–5 words). Never bury raw thin text over busy gameplay—use bold typography, high contrast, subtle dark vignette/backing bar, or a clean dedicated card.

---

## 6. Aspect Ratios & Platform Safe Zones

- **16:9 Master (`1920×1080`):** Steam store page, YouTube, website hero embeds. Keep critical text inside the inner 90% title-safe margin.
- **9:16 Vertical Cut (`1080×1920`):** TikTok, YouTube Shorts, Instagram Reels.
  - Re-frame gameplay and generate/outpaint AI shots natively in `9:16`—do not blindly center-crop `16:9` footage (it chops off HUDs, combatants, and silhouettes).
  - **Safe-zone exclusion margins** (keep all text, logos, and key faces *outside* these zones):
    - **Top 15%** (search bar, Following/For You tabs, status bar).
    - **Bottom 20–25%** (username, caption, audio ticker, progress scrubber).
    - **Right 15% of lower half** (like, comment, bookmark, share icons).
  - Place vertical title cards in the **upper-middle or dead-center band** (`y = 20%..65%`, `x = 10%..82%`).

---

## 7. Paper Beat-Sheet Template

Fill this table completely before generating AI clips or locking the timeline:

```markdown
# Trailer Beat Sheet — <Game Title> (<Archetype>, <Target Length>, <Aspect>)

- **Verbal Pitch (3 sentences):**
  1. Genre & baseline: ...
  2. Unique differentiator: ...
  3. Climax / player goal: ...
- **Music Track & BPM:** <Track name / tempo / key drop timestamps>
- **Gameplay / AI Split:** <e.g., 70% real gameplay / 30% AI cinematic>

| # | Time | Dur | Section | Source | Visual Action & Framing | Audio / SFX Beat | Transition Out |
|---|------|-----|---------|--------|-------------------------|------------------|----------------|
| 01 | 0:00 | 2.5s | Hook | `[AI-CINEMATIC]` | Low-angle push-in on protagonist stepping into rain-lit ruins | Rain + distant thunder + sharp riser | Glitch tear on beat |
| 02 | 0:02.5 | 3.0s | Baseline | `[GAMEPLAY]` | Clean overworld dash into battle encounter | Music drops in; crisp retro battle start SFX | Hard cut on snare |
| 03 | 0:05.5 | 1.2s | Loop | `[GAMEPLAY]` | Signature mechanic / super-effective strike | Heavy layered hit | Match-cut flash |
| ... | ... | ... | ... | ... | ... | ... | ... |
```
