---
name: game-trailers
description: End-to-end playbook for planning, directing, generating, assembling, and QA-checking high-craft game trailers using AI image, video, and audio models alongside real gameplay capture. Use whenever the user asks to design, storyboard, prompt, produce, edit, or critique a game trailer, teaser, reveal, launch trailer, or vertical social cut.
---

# Game Trailers

Game trailers are functional pitches, not random sizzle reels. Gamers have hyper-tuned detectors for "AI slop" — pure text-to-video montages with rubbery physics, morphing details, plastic gloss, generic voiceover, and zero real gameplay get rejected on sight.

This skill pairs classic game-trailer craft (verbal-pitch structure, muted 0–3s hooks, gameplay clarity, beat-locked sound design) with deterministic AI production (Visual Bibles, image-first keyframing, start/end-frame anchoring, model routing, visual unification, and frame-by-frame QA).

Reference manuals (open only when needed for that phase):
- `references/trailer-craft.md` — trailer archetypes, Derek Lieu structural rules, hybrid gameplay/cinematic pacing, title cards, 16:9 vs. 9:16 safe zones, and beat-sheet template.
- `references/models-and-prompting.md` — 2025/2026 video model routing matrix, Visual Bible & immutable identity tokens, Single Action + Single Camera prompting, optical lens vocabulary, start/end-frame anchoring, and Higgsfield MCP execution guide.
- `references/post-audio-and-qa.md` — sound-first editing, risers/hits/micro-silence, -14 LUFS loudness, LUT + universal grain unification, FFmpeg inspection/assembly recipes, and the Anti-Slop / Gamer-Backlash QA Gate.

---

## The Six Non-Negotiables

1. **Real gameplay carries substance; AI carries mood and bridges.** Never use AI video to fake HUDs, menus, pixel sprites, or core mechanical movement. Capture real gameplay from the engine; use AI for atmospheric establishing shots, animated key art, anime/cinematic narrative inserts, and dramatic transitions.
2. **Never prompt blind Text-to-Video for a trailer.** Lock a Visual Bible (canonical character sheets, location plates, palette, verbatim style block) and animate via **Image-to-Video (I2V)**, **Start/End-Frame Interpolation**, or **Multi-Reference Elements**.
3. **Hook in 0–3 seconds on mute.** No studio logos, no black fades, no slow empty landscape pans at the open. Start *in media res* on a clear, kinetic visual that tells a muted viewer the genre and why it looks compelling.
4. **Cut to the audio, vary shot lengths.** Lock the music track before generating every clip. Sync cuts to transients and mix rapid 0.5–1.5s energy beats with 3–4s payoff holds ("burstiness" — uniform 2-second cuts feel hypnotic and amateur).
5. **Unify disparate footage in post.** Raw AI clips next to raw game captures look stitched together. Glue them with a shared color grade/LUT, a universal subtle film grain pass, intentional transition bridges (match cuts, glitch/CRT tears, impact flashes), and a cohesive sound mix.
6. **Plan to discard 60–70% of raw AI takes.** Over-generate 2–4 variants per hero shot, inspect contact sheets frame by frame with `read_file`, and kill anything with morphing, extra fingers, gibberish text, drifting faces, or AI plastic sheen.

---

## Production Pipeline (Run in Order)

### Phase 0: Creative Brief & Archetype Lock

Define these five constraints in writing before generating a single pixel:
- **Trailer type & length** (see `references/trailer-craft.md`):
  - **Teaser** (15–30s): mood + premise + date/hook.
  - **Reveal / Announcement** (60–90s max): genre baseline -> unique hook -> escalating gameplay -> goal -> CTA.
  - **Launch** (60–90s max): emotional payoff, variety, key set pieces, "Out Now" CTA.
  - **Social Vertical Cut** (15–30s, 9:16): re-framed from scratch (never blind center-cropped from 16:9).
- **3-sentence verbal pitch**: (1) What kind of game is this? (2) What makes it unlike every other game in that genre? (3) What is the player fighting toward? Every shot in the trailer must serve one of those three sentences.
- **Gameplay-to-AI split**: Aim for **60–80% real gameplay** on reveals/launches; up to **50–70% AI-assisted cinematics** only on atmospheric teasers, anime openers, or story-heavy promos—and still anchor the audience with real gameplay proof before the title card.
- **Target deliverables**: `16:9` master (`1920×1080`) for YouTube/Steam + separate re-framed `9:16` (`1080×1920`) for Shorts/TikTok/Reels if needed.
- **Disclosure & brand posture**: Decide upfront how AI assistance will be communicated if asked; never ship unpolished placeholders or misrepresent AI cinematics as live gameplay.

### Phase 1: Audio-First Beat Sheet & Storyboard

1. **Pick and lock the music track first** (or draft a temp track with clear sections: Hook -> Pulse -> Switch/Drop -> Climax -> Final Button). Real game OST stems or licensed tracks beat generic AI music loops; if generating music, lock the arrangement and BPM before cutting.
2. **Map the timeline on paper** using the beat-sheet template in `references/trailer-craft.md`:
   - Timestamp & duration (vary lengths intentionally; avoid monotonous intervals).
   - Audio beat (silence, riser, beat drop, SFX accent, music swell).
   - Source tag: `[GAMEPLAY]`, `[AI-CINEMATIC]`, `[HYBRID-TRANSITION]`, or `[TITLE-CARD]`.
   - Exact visual action + transition bridge into the next shot.
3. **Draft title cards & VO copy last—and test without them first.** If a title card could apply to 50 other games ("Epic adventure!", "Over 100 items!"), cut or rewrite it to state a concrete mechanic or emotional stake. Run all copy through `.agents/skills/de-aify-prose/SKILL.md` to eliminate AI buzzwords, mirrored punchlines, and *"In a world where..."* clichés.

### Phase 2: Visual Bible & Real Gameplay Capture

1. **Capture real gameplay FIRST** so AI cinematics can match the game's actual color temperature, contrast, and framing:
   - Play cleanly with intentional camera motion ("ideal" expert play, zero hesitant menu fumbling).
   - In this repo (`boundless-vol-2`), capture 60 FPS native widescreen gameplay/cutscenes via `.agents/skills/headless-replays/SKILL.md`, `.agents/skills/cross-platform-testing/SKILL.md`, or `python3 tools/story/stage_inspect.py clip`.
2. **Build the Visual Bible** (see `references/models-and-prompting.md`):
   - **Master Reference Images**: canonical character turnarounds (front + 3/4 profile), core location plates, and 2–3 real gameplay screenshots as color/palette anchors.
   - **Immutable Identity & Style Token Blocks**: exact, verbatim text descriptors for each recurring character and the unified art style. Copy-paste verbatim into every prompt—never paraphrase with synonyms, which causes semantic drift.
   - **Style-consistency rule for 2D/Pixel/Anime games**: lock a specific traditional aesthetic (e.g., cel-shaded anime key animation with crisp line art and the game's exact palette) instead of generic hyper-glossy 3D renders.

### Phase 3: Deterministic AI Shot Generation

Read `references/models-and-prompting.md` before prompting. Follow this sequence for every `[AI-CINEMATIC]` shot:

1. **Generate or lock the Start Frame (and End Frame for hero transitions)** as high-resolution static images first. Verify anatomy, costume, lighting, composition, and eye-trace **before** spending video generations.
2. **Route each shot to the model built for that job:**
   - Multi-shot character/anime consistency -> **Seedance 2.0/2.5** (multi-reference) or **Kling 3.0+** (elements + sharp cel/3D action).
   - Expansive world lighting, weather, atmospheric polish -> **Google Veo 3.1**.
   - Heavy physics / cloth / fluids / mechanical collisions -> **Sora 2**.
   - Long single-take camera control / VFX integration -> **Runway Gen-4.5**.
   - **Using Higgsfield MCP in this workspace**: check `models_explore` (`action: "list"`, `type: "video"`) and `get_preset_instructions` (`/anime-studio`, `/character-sheet`, `/video-montage`), upload local reference plates via `media_upload` + `curl PUT` + `media_confirm`, quote with `estimate_video_cost`, generate independent shots via `generate_video_batch` + `jobs_wait`, and organize assets inside a single `create_project` folder.
3. **Follow the prompting invariants:**
   - **Single Action + Single Camera Move** per 3–5s clip (never stack "walks forward, draws sword, spins, camera orbits and zooms").
   - **Optical behavior, not bare mm numbers** (pair focal length with spatial depth and framing cues).
   - **Transition-only prompts for Start+End Frame shots**: when both frames are supplied, describe only the camera/subject motion connecting them—do not re-describe the static scene.
   - **Over-generate 2–4 takes** for hero shots and immediately cull failures via contact sheets.

### Phase 4: Assembly, Visual Unification & Audio Mix

Read `references/post-audio-and-qa.md` for mixing targets and FFmpeg recipes:

1. **Rough cut to audio markers first** (DaVinci Resolve, Premiere, Higgsfield Editing Room, or FFmpeg timeline scripts). Trim every AI clip ruthlessly—cut *out* before motion drifts or morphs (often keeping only the best 1.5–3.5s of a 5s generation).
2. **Bridge AI <-> Gameplay intentionally**: use directional motion match cuts, graphic shape matches, CRT/pixelation/glitch tears (for retro/2D games), or rhythmic impact flashes. Rescue slightly floaty AI action clips with short kinetic speed ramps where appropriate, or cut them completely.
3. **Apply the Visual Glue pass**:
   - Unified color grade / LUT matching AI clips to the gameplay palette.
   - Subtle universal 35mm/16mm film grain across the top adjustment layer to break AI digital gloss.
   - Clean, high-contrast title cards with subtle dark backing or drop shadow (respecting 9:16 top/bottom/right platform safe zones).
4. **Build the 3-layer sound mix**:
   - Strip muddy native AI video audio (keep only isolated usable ambience/foley if clean).
   - Layer: (a) music track with ducking under VO/key SFX, (b) crisp real gameplay SFX, (c) cinematic trailer punctuation (risers into cuts, 3-layer impacts = transient + punch + sub drop, tactical 0.2–0.5s micro-silence before major drops).
   - Master to **-14 LUFS** integrated, **-1.0 dBFS** True Peak (`ffmpeg -af ebur128=peak=true`).

### Phase 5: Anti-Slop & Platform QA Gate

Before presenting or shipping any cut, run the full checklist in `references/post-audio-and-qa.md`:
1. **Generate a contact sheet** of the assembled cut (1–2 fps thumbnails) and inspect it visually with `read_file`.
2. **Muted 0–3s test**: watch the first 3–5 seconds with sound off. Is the genre obvious, visually arresting, and free of logos/black fades?
3. **Frame-level AI tell sweep**: reject any shot with morphing backgrounds, bad hands/weapons, unreadable gibberish text/signs, broken shadow/occlusion physics, character face drift between cuts, or plastic AI sheen.
4. **Copy & pacing check**: zero AI cliché copy, title cards readable twice on screen, varied shot lengths, clear escalation, crisp CTA at the end.
5. **Technical & platform check**: exact aspect ratio (`16:9` / `9:16`), clean frame cadence, `-14 LUFS` loudness verified, 9:16 safe-zone overlay check passed.
