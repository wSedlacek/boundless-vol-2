# Post-Production, Sound Design, FFmpeg Recipes & Anti-Slop QA

Post-production is where an AI-assisted trailer stops looking like "a pile of generated clips" and starts feeling like a real studio trailer. Sound design carries at least 50% of the perceived quality; color grading, grain, and ruthless trimming carry the rest.

---

## 1. Sound-First Editing & Mixing

### The 5-Part Trailer Music Arc
1. **The Hook (`0:00–0:05`):** Ambient tension drone, isolated crisp gameplay SFX, or immediate musical stab—never dead air.
2. **The Pulse (`0:05–0:25`):** Establish steady rhythmic drive that carries core gameplay cuts.
3. **The Switch / Drop (`~0:25–0:35`):** Build a 2–4 bar **riser**, drop *all* audio into **0.2–0.5 seconds of tactical micro-silence**, then slam into the main theme with a layered hit. That brief acoustic vacuum makes the drop feel 3× louder without clipping.
4. **The Escalation (`0:35–0:55`):** Faster percussion, rising harmonies, rapid beat-synced cuts alternating gameplay and dramatic inserts.
5. **The Final Button (Outro):** Definitive impact on the logo reveal, followed by a clean decay tail (or quiet resonant chime/wind) into the CTA.

### The 3-Layer Audio Mix
- **Layer 1 — Music Score:** Prefer real game OST tracks/stems over generic AI trailer music. Automate subtle EQ/volume ducking (`-3 to -6 dB` around 1–4 kHz) whenever VO or signature gameplay SFX occur.
- **Layer 2 — Real Gameplay SFX:** Sword clashes, menu confirms, Pokémon cries/battle impacts, footsteps, explosions. Real game audio grounds the trailer immediately and makes viewers feel the game's tactile weight.
- **Layer 3 — Trailer Punctuation:**
  - **Risers:** Pull the viewer's ear into major visual transitions and title reveals.
  - **3-Layer Hits:** Stack a high-frequency transient (crack/snap), a mid-range body punch, and a sub-bass drop (`40–80 Hz`) aligned to the exact cut frame.
  - **Braams:** Use *at most* once or twice for massive dread/scale reveals—overusing braams reads as dated parody.
- **Native AI Video Audio Rule:** Models like Veo 3.1 and Kling 3.0 output native audio, which is great for quick previz—but for final cuts, **strip raw AI audio** on almost every clip (it creates jarring room-tone jumps across cuts and muffled transients). Keep only clean, isolated ambient beds if they genuinely blend under the mix.

### Mastering Loudness Standards
- Target **-14.0 LUFS** integrated loudness for YouTube, Steam, X/Twitter, and TikTok.
- Hard True Peak ceiling: **-1.0 dBFS** (prevents platform transcoding distortion).

---

## 2. Visual Unification (Making AI + Gameplay Look Like One World)

1. **Trim Ruthlessly Before Grading:** Most 5-second AI video clips have a golden 1.5–3.5s window and degrade in the final second (morphing, gaze drift, awkward physics slowdown). Cut *early*—leave on peak motion.
2. **Unified Color Grade / Master LUT:** Match black levels, white balance, saturation, and contrast across AI shots and gameplay captures. Slightly cool shadows or warm highlights applied consistently across the entire master track bind heterogeneous sources together.
3. **The Universal Film Grain Pass (Crucial):** AI video looks unnaturally smooth ("plastic sheen"), while game captures look razor-digital. Adding a subtle, consistent **35mm or 16mm film grain overlay** across the entire timeline's top adjustment layer acts as visual glue that hides minor texture/resolution gaps.
4. **Intentional Transition Bridges:**
   - **Motion Match Cut:** Cut mid-pan or mid-swing from an AI character action directly into an in-game move traveling in the same screen direction.
   - **Glitch / CRT / Pixel-Tear Bridge:** Ideal for 2D, retro, or pixel-art games transitioning between anime cinematics and sprite gameplay.
   - **Speed Ramps (Floaty-Motion Rescue):** If an AI establishing sweep or action clip feels slightly floaty/uncanny at 100% speed, try a brief **400%–1200% kinetic speed ramp** into a hard cut—or discard the clip completely.
5. **Real UI/HUD Only:** Never let an AI video model hallucinate health bars, minimaps, or text. If an AI cinematic shot needs UI framing, composite crisp vector/in-game PNG overlays on top in your NLE or FFmpeg.

---

## 3. Ready-to-Use FFmpeg Inspection & Assembly Recipes

### A. Build a Visual QA Contact Sheet (Inspect Every Clip with `read_file`)
Extract 2 frames/sec into a labeled grid so you can spot morphing, bad hands, face drift, or black frames in seconds:
```bash
ffmpeg -y -i clip.mp4 \
  -vf "fps=2,scale=480:-1,drawtext=text='%{pts\:hms}':x=8:y=8:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.65,tile=4x3" \
  -frames:v 1 clip_sheet.png
```

### B. Normalize Heterogeneous Clips (1080p, 30fps or 60fps, Clean Pixel Format)
```bash
ffmpeg -y -i raw_ai_clip.mp4 \
  -vf "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30,format=yuv420p" \
  -c:v libx264 -crf 16 -preset slow -an normalized_clip.mp4
```
*(Use `-an` to strip raw AI audio before mixing. For 2D pixel-art gameplay captures, use `flags=neighbor` on integer upscales so sprites stay razor-sharp instead of blurry.)*

### C. Subtle Universal Grain + Contrast Unification Pass
```bash
ffmpeg -y -i rough_cut.mp4 \
  -vf "eq=contrast=1.04:saturation=1.03,noise=alls=6:allf=t+u,format=yuv420p" \
  -c:v libx264 -crf 16 -preset slow -c:a copy graded_cut.mp4
```
*(Keep `alls` subtle—`4` to `8`—so it breaks AI gloss without muddying pixel art or typography.)*

### D. Mux Master Audio Losslessly onto Master Video
```bash
ffmpeg -y -i trailer_video.mp4 -i master_mix_48k.wav \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 320k -ar 48000 \
  -movflags +faststart trailer_master.mp4
```

### E. Verify Broadcast Loudness (-14 LUFS, Peak <= -1.0 dBFS)
```bash
ffmpeg -i trailer_master.mp4 -af ebur128=peak=true -f null -
```
Check `I:` (Integrated loudness near `-14.0 LUFS`) and `Peak:` (`<= -1.0 dBFS`). To normalize a stereo mix automatically:
```bash
ffmpeg -y -i raw_mix.wav \
  -af "loudnorm=I=-14:TP=-1.0:LRA=9" -ar 48000 -c:a pcm_s24le master_mix_48k.wav
```

### F. Visual 9:16 Safe-Zone Audit Overlay (Before Final Vertical Export)
Render a temporary check frame/video showing TikTok/Shorts/Reels UI danger zones (top 15%, bottom 25%, lower-right 15%):
```bash
ffmpeg -y -i vertical_cut.mp4 \
  -vf "drawbox=x=0:y=0:w=iw:h=ih*0.15:color=red@0.35:t=fill,\
       drawbox=x=0:y=ih*0.75:w=iw:h=ih*0.25:color=red@0.35:t=fill,\
       drawbox=x=iw*0.85:y=ih*0.45:w=iw*0.15:h=ih*0.30:color=red@0.35:t=fill" \
  -t 5 vertical_safezone_check.mp4
```

---

## 4. The Anti-Slop & Gamer-Backlash QA Gate

Players do freeze-frame sleuthing on every game trailer. One glaring AI artifact erodes trust in the entire game. **Every single item below is a hard reject—fix, trim, or replace before shipping:**

### Visual AI Tells Audit (Check via Contact Sheets & Playback)
- [ ] **No morphing geometry:** Backgrounds, buildings, trees, crowds, and props stay rigid from first frame to cut frame.
- [ ] **No anatomical/prop failures:** Clean hands/fingers, symmetrical glasses/helmets, rigid weapon shafts, consistent limb count.
- [ ] **Zero AI gibberish text:** No garbled street signs, books, banners, runes, or hallucinated UI elements in any AI shot.
- [ ] **Consistent lighting & grounded shadows:** Light direction matches across objects; characters cast contact shadows where feet touch ground.
- [ ] **No "AI plastic gloss":** Skin, armor, and environments match the game's art direction rather than default over-smoothed diffusion sheen.
- [ ] **Sane physics:** Hair, capes, rain, smoke, and liquids move in one coherent direction without defying gravity or flickering.
- [ ] **Zero character face/costume drift:** Recurring characters look unmistakably identical across every shot they appear in.

### Copy, Pacing & Substance Audit
- [ ] **0–3s muted hook passes:** Watching the opening 5 seconds on mute immediately communicates genre, visual appeal, and momentum (zero opening studio logos or black fades).
- [ ] **Real gameplay proof present:** The viewer clearly sees what they will actually control and play—no bait-and-switch cinematic-only deception.
- [ ] **Title cards & VO are de-AI-ified:** Checked against `.agents/skills/de-aify-prose/SKILL.md`. No *"In a world where..."*, *"Embark on an epic journey"*, generic feature counts, or deadpan robotic VO cadence.
- [ ] **Title cards readable twice:** Bold contrast, clean backing, held >= 2.0s, zero overlap with platform safe zones.
- [ ] **Rhythmic burstiness & escalation:** Shot lengths vary naturally with the beat; trailer builds from simple baseline -> twist -> climax -> clean CTA.
- [ ] **Technical polish:** Clean frame rate, unified color/grain pass, raw AI audio stripped, loudness verified near `-14 LUFS` / `<= -1.0 dBFS` True Peak.
- [ ] **Transparency check:** If the trailer is public-facing and uses AI-generated visuals or audio, verify alignment with platform disclosure rules (e.g., Steam AI disclosure, YouTube altered/synthetic content tag) and never claim AI cinematics are in-engine gameplay.
