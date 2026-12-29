# AI Video Models, Visual Bibles & Prompt Engineering Reference

Diffusion video models rebuild every frame from noise. Treating a video generator like a slot machine ("type a cinematic prompt and hope") produces character drift, erratic camera spins, and disconnected clips. Treat AI models like specialized studio departments driven by deterministic visual anchors.

---

## 1. Why Blind Text-to-Video Fails for Game Trailers

Pure text-to-video (T2V) fails on four trailer-critical axes:
1. **Identity drift:** Faces, outfits, armor, and creatures mutate across shots—and even within a single 5-second clip.
2. **Camera drift:** Unprompted panning/zooming ruins match cuts and eyelines.
3. **No destination framing:** The shot ends wherever the latent trajectory wanders, making it impossible to cut cleanly into gameplay.
4. **Style mismatch:** Models default to an over-smoothed, hyper-saturated "AI glossy" look that clashes horribly with real game footage.

**The Fix — Deterministic Control Hierarchy (strongest to weakest):**
1. **Start + End Frame Interpolation (First/Last Frame I2V)** — both endpoints locked; model only interpolates motion.
2. **Multi-Reference / Elements I2V** — locked character sheets + environment plate + keyframe start image.
3. **Single-Keyframe Image-to-Video (I2V)** — canonical static key art animated with one constrained camera move.
4. **Pure Text-to-Video (T2V)** — **avoid** for characters/IP; acceptable *only* for abstract VFX textures, atmospheric skies, smoke/embers, or background particle plates.

---

## 2. Model Routing Matrix (2025/2026 Landscape)

Route each beat to the engine that dominates that technical task rather than forcing one model to do everything:

| Model Family | Core Strength | Best Trailer Shots | Weaknesses / Watch-Outs |
| :--- | :--- | :--- | :--- |
| **Seedance 2.0 / 2.5** | Top-tier **multi-reference consistency** (characters, costumes, anime styles, structural guides) | Recurring characters across 10+ shots; stylized 2D/anime continuity; start/end-frame bridging | Over-complex prompts can stiffen motion; keep actions clean |
| **Kling 3.0+ (incl. O1 / Elements)** | Sharp **anime & 3D action choreography**, native multi-shot continuity, strong element locking, budget-friendly 4K/high-fps | Dynamic combat cut-ins, sharp cel-shaded anime beats, multi-angle character action, lip-sync | Fast 360 rotations can still warp limb/weapon geometry over long clips |
| **Google Veo 3.1** | Broadcast-grade **lighting, optical physics, atmospheric environments**, native first/last-frame polish | Sweeping world reveals, moody weather (rain/fog/snow/god rays), cinematic lighting heroes | Less rigid on exact custom anime character turnaround locking without strong ref plates |
| **Sora 2** | Global **physics simulation** (cloth, fluids, destruction, hard-body collisions) | Environmental collapse, mech/vehicle physics, fire/water spectacle, cause-and-effect shots | API/availability constraints; leans realistic/Western cinema unless tightly anchored |
| **Runway Gen-4.5** | Precise **camera vector control**, long continuous takes, VFX pipeline integration | Controlled tracking shots, dramatic hero push-ins, stylized VFX conversions | Less anime-native than Seedance/Kling without strong style keyframes |
| **Wan / Vidu (Specialized)** | Fast iteration, strong stylized/anime motion & open/low-cost variants | Rapid storyboard previz, stylized 2D/anime micro-inserts, high-volume culling runs | Higher artifact rate on hands/faces; trim strictly to best 1.5–3s |
| **Higgsfield (MCP / Cinema Studio)** | **Orchestration hub**: unified model routing (`auto` or catalog IDs), saved Visual Elements, Genjutsu motion transfer/object swap, Editing Room & cloud FFmpeg sandbox | End-to-end agentic production inside this workspace (character sheets -> batch I2V -> montage) | Check `models_explore` first—catalog IDs, roles, and pricing change over time |

---

## 3. The Visual Bible (Zero-Drift Foundation)

Before generating a single video clip, assemble a `visual_bible/` folder (or Higgsfield Project + Elements) containing:

1. **Canonical Character Sheets:** Front view, 3/4 view, and profile view on a neutral background with exact costume colors, silhouettes, hair geometry, and signature props. (On Higgsfield MCP, call `get_preset_instructions` with `{ "preset": "/character-sheet" }`.)
2. **Location Plates:** 1–3 high-res concept/key-art stills per recurring biome/arena, color-matched to actual in-game screenshots.
3. **Immutable Identity & Style Token Blocks:** Write exact text strings once and paste them **character-for-character** in every image/video prompt that features that subject.

```text
[STYLE_BLOCK]
90s-meets-modern theatrical cel-shaded anime key animation, crisp hand-inked dark linework,
dramatic high-contrast rim lighting, muted slate-blue shadows with warm amber highlights,
subtle film grain, 2D illustrated textures, zero 3D plastic gloss.

[CHAR_PROTAGONIST]
Teenage trainer in a cropped dark-navy jacket with white collar trim, crimson visor cap
turned slightly low, dark teal backpack strap across chest, determined expression.
```

**Why verbatim matters:** Changing `"dark-navy jacket"` to `"blue coat"` or `"cel-shaded"` to `"anime render"` introduces semantic drift across clips and breaks audience suspension of disbelief.

---

## 4. Prompt Engineering Rules That Actually Hold Up

### Rule A: Single Action + Single Camera Move
Video attention collapses when you stack actions or compound camera trajectories.
- **Bad:** `"The knight sprints forward, leaps over rubble, draws a glowing sword, spins to slash a dragon while the camera orbits 180 degrees and zooms into his eyes."`
- **Good:** `"Slow dolly-in. The armored knight raises his sword steadily into a guard stance as ash drifts past the foreground."`

### Rule B: Describe Optical Behavior, Not Bare Millimeters
Bare numbers (`"85mm"`) often trigger random stock bokeh aesthetics. Pair focal length with optical spatial behavior:

| Range | Spatial Behavior | Prompt Phrasing |
| :--- | :--- | :--- |
| **Wide (16–24mm)** | Vast architectural scale, deep focus, strong foreground perspective | `"Wide-angle 20mm view, deep depth of field, towering spatial scale, grounded horizon"` |
| **Standard (35–50mm)** | Natural eye-level perspective, balanced subject-to-world ratio | `"Natural 35mm eye-level perspective, balanced depth, crisp subject separation"` |
| **Telephoto (85–135mm)** | Compressed background layers, isolated silhouette, soft background falloff | `"Telephoto 85mm framing, compressed background distance, soft shallow-focus backdrop"` |

### Rule C: Cut-Safe Camera Vocabulary
Prefer camera moves with high temporal stability:
- **Most reliable:** `Slow dolly-in`, `Slow pull-back reveal`, `Locked-off tripod shot with subtle atmospheric parallax`, `Gentle vertical tilt-up reveal`, `Steady lateral tracking shot`.
- **High morphing risk (avoid unless speed-ramped or heavily anchored):** `360-degree rapid orbit`, `Handheld whip-pan`, `Complex crane-to-closeup spiral`, `Fast multi-character melee choreography`.

### Rule D: Master Prompt Formula

**For Single-Keyframe I2V (Start Frame supplied):**
```text
[Shot Size & Optics] + [Single Subject Action] + [Single Camera Move] +
[Fixed Lighting & Physics Anchors] + [Style Block (if needed)] + [Stability Guardrails]
```

Example:
> `Medium close-up, 50mm natural eye-level perspective. The cloaked rival slowly turns his head toward camera left as rain streaks down his collar and his coat hem flutters gently in a steady crosswind. Slow, continuous dolly-in. Fixed cold moonlight from upper right casting stable shadows across his brow. Crisp 2D cel-shaded anime linework, locked horizon, stable proportions, no morphing, no sudden camera cuts.`

**For Dual-Anchor Start + End Frame Interpolation:**
Do **NOT** re-describe the setting or costume—both frames already define them. Prompt **only the motion bridge** between Start and End:
- Ensure Start Frame and End Frame share identical aspect ratio, lighting direction, palette, and costume details (if the End Frame invents new objects, the model will awkwardly morph them into existence).
- *Formula:* `[Camera Transition Path] + [Subject's Continuous Motion] + [Pacing & Physical Continuity]`
- *Example:* `"Smooth continuous dolly-in from start frame to end frame as the hero steps forward into frame and raises the lantern smoothly to chest height; steady pacing, rigid architecture, consistent lighting, zero morphing."`

### Rule E: Anti-Drift Physics & Stability Anchors
- Specify **one fixed light direction** (`"single hard key light from camera left, stable grounded shadows"`).
- Specify **one wind/environment direction** (`"wind blowing consistently left to right"`).
- When the model supports negative prompts, include: `morphing, melting faces, shifting clothing details, extra fingers, asymmetrical weapons, flickering background geometry, gibberish text, plastic 3D gloss, random camera cuts`.
- **Never ask an AI video model to render readable text, UI panels, or logos.** Composite all typography and HUD elements cleanly in post-production.

---

## 5. Anime & Pixel-Art-to-Cinematic Bridging

When building cinematics for a 2D pixel-art, DS/3DS, or stylized RPG:
1. **Generate the Start Keyframe from actual game art/screenshots** (using image-to-image / reference styling) so character silhouettes, colors, and landmarks match the real game rather than generic fantasy art.
2. **Avoid "Unreal Engine 5 photoreal" prompts** next to pixel art unless the contrast is an explicit joke—2D cel-shaded anime key animation or painterly 2.5D illustration bridges far more cohesively with sprite art.
3. **Keep AI clips short (1.5–3.5s on the final timeline):** Generate 5-second clips, then slice out the cleanest middle/opening 2 seconds where linework and faces are rock-solid.

---

## 6. Executing Directly with Higgsfield MCP (Workspace Playbook)

When producing trailer assets via the connected `higgsfield` MCP server, follow its server conventions strictly:

1. **Discover current models & presets first (never guess model IDs):**
   - `models_explore({ action: "list", type: "image" })` and `models_explore({ action: "list", type: "video" })` to inspect `auto`, specialized `purpose` entries, allowed `durations`, `aspect_ratios`, and `medias[].roles`.
   - For anime trailers or character sheets, call `get_preset_instructions` first (`"/anime-studio"`, `"/character-sheet"`, `"/video-montage"`, `"/3d-jutsu"`, `"/genkai"`).
2. **Organize everything into one project folder:**
   - Call `create_project` once -> reuse its `default_folder_id` on every generation and batch call in the trailer run.
   - Save canonical characters/props as reusable Visual Elements (`elements_create` / `elements_assign`) when supported by the target model (`models_explore` with `reference_elements: true`).
3. **Upload local game screenshots / keyframes properly:**
   - Never pass raw `https://` URLs or local file paths in `params.medias[].value`.
   - For local files: `media_upload` -> `curl -X PUT` upload -> `media_confirm` -> pass the returned `media_id` with role `"image"` (reference) or `"start_image"` (exact opening frame).
   - For web media URLs: call `media_import_url` first and pass its `media_id`.
4. **Quote and batch-generate efficiently:**
   - Estimate spend with `estimate_image_cost` / `estimate_video_cost` before large runs; check `balance` if unsure.
   - Use `count: 2`–`4` on `generate_video` for variants of a single hero shot; use `generate_video_batch` (2–12 independent shots) + `jobs_wait` + `show_generation_by_ids` for parallel scene production.
   - Use `hf_mult_motion_control` (via `generate_video`) to transfer choreography/camera motion from a driving clip onto reference characters, and `hf_mult_replace_object` to swap objects/characters cleanly.
5. **Post & assembly inside Higgsfield or locally:**
   - Use `upscale_video` / `reframe` for final delivery polish.
   - Use `editing_room_*` for timeline cuts/renders, or `sandbox_exec` (remote cloud sandbox with `ffmpeg`, ImageMagick, Python+Pillow preinstalled) / local `ffmpeg` for contact sheets, grain/LUT unification, and loudness mastering.
