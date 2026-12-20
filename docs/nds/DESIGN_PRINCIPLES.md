# Universal Design Principles Handbook

> **Purpose:** A universal, opinionated, pass/fail design and interaction specification for ambitious interactive guides, reference applications, and editorial web publications.
>
> **Lineage:** Synthesizes Swiss International Typographic Style (Müller-Brockmann, Vignelli), classic book and magazine art direction (Bringhurst, Future Press / Collector's-Edition print spreads, NYT Magazine, Kinfolk, Monocle), information design (Tufte, Gestalt psychology), interaction ergonomics (Fitts's Law, Doherty Threshold, Spatial Stability), modern CSS architecture, and every design mandate forged across this project's full iteration history.
>
> **How to use this handbook:** Designers use Sections 1–9 to compose new screens and components. Engineers use Sections 2, 7, 8, and 10 to enforce token hygiene, layout stability, and frame budgets. Human and AI Design Reviewers use Section 11 as a strict pass/fail ship gate.

---

## 1. North Star & The 12 Iron Laws

An interactive guide should never feel like a database dump wrapped in generic dashboard cards, nor like a brittle art-school experiment that sacrifices utility for decoration. The north star is a **living collector's-edition print publication engineered with software-grade precision**: tactile, calm, razor-sharp, immediately scannable, and trustworthy under every click, scroll, and viewport width.

These **12 Iron Laws** are non-negotiable. Violating any one of them is a ship-blocking defect.

1. **One Unified Design System (Zero Mixed Systems).** Start from one headless/primitive component foundation (e.g., `shadcn`) and one semantic token layer, and extend outward to every custom editorial composition. Legacy stylesheets, mismatched border radii, leftover utility bars, or two competing visual grammars on the same screen are strictly forbidden.
2. **One Canonical Grammar Per Entity.** Every recurring domain entity (unit/specimen, type/category badge, stat bar, boss/character, map pin, jump action, completion toggle) owns **one** atomic visual grammar. Specialized views (boss rosters, static encounters, gifts, team planners, detail modals) *extend* that base grammar—they never invent an unrelated one-off card style.
3. **Zero Layout Shift & Spatial Trust (`0.000 CLS`).** Loading must match loaded 1:1. Switching tabs, forms, difficulty modes, accordions, or checked states must never cause neighboring elements or click targets to jump. Nothing moves without clear, legible cause-and-effect.
4. **Variant Geometry Invariance.** Presenting the same entity in alternate visual modes (pixel sprite vs. high-resolution artwork, base form vs. alternate form, unchecked vs. checked, empty vs. populated) must produce **`0.0px` baseline shift** across sibling cards and headers.
5. **Swiss Hairline Precision Over Card-in-Card Soup.** Separate structured data using `1px` hairline grid dividers (`background: var(--border); gap: 1px`) inside a single outer plate (`8–10px` radius, `0px` inner cell radius). Never stack nested rounded boxes whose borders touch, pinch, or double up.
6. **First-Look Parsability (Zero Back-and-Forth).** A reader must be able to parse an entire milestone encounter, route overview, or comparison table on first look without scrolling back and forth to decode references. Put primary scouting signals upfront; tuck exhaustive detail one click away.
7. **Intentional Negative Space, Zero Accidental Voids.** Whitespace is deliberate architectural margin and breathing room—never empty black holes caused by `justify-content: space-between` stretching, mismatched column heights, odd-grid orphan slots, or crushed media aspect ratios.
8. **Editorial Rhythm, Narrative Voice & Momentous Climaxes.** Alternate dense, high-utility field ledgers with dramatic magazine spreads. Major milestones, boss confrontations, rare discoveries, and story turns must be built into the layout hierarchy so arriving at them feels genuinely momentous.
9. **Content-First Fitting & Zero-Orphan Typography.** Never paper over verbose copy with ugly ellipsis (`...`) or stranded single-word trailing lines. Fix wrapping at the content layer first, bind inseparable semantic tokens with `nowrap`, keep card/route headers to `1` line, and cap modal headers at `2` lines (`kicker` + `title`).
10. **Monotone Canvas + Disciplined Semantic Accents.** Anchor dark mode in deep obsidian neutrals and light mode in crisp warm paper so semantic data colors pop cleanly. Navigation and utility chrome stay monotone—never build rainbow toolbars. Every text and icon pair must clear WCAG AA/AAA in **both** themes.
11. **Restrained Tactile Joy & Purposeful Motion.** High-frequency controls (especially completion checkboxes) must feel crisp, unified, and satisfying without gimmicky scaling, vertical button hopping, or screen-hijacking flourishes. Motion explains spatial transitions (`150–240ms`), stays GPU-composited, and strictly honors `prefers-reduced-motion`.
12. **Single-Home Navigation, Universal Search & Native Speed.** Center universal search as the primary discovery hub. Give every destination **exactly one home** at any breakpoint. Pair clean, uncluttered headers with native-feeling mobile ergonomics, full keyboard accessibility, and instant, flicker-free scrolling.

---

## 2. Visual System, Surfaces & Color Discipline

### 2.1 Token-Only Architecture
- **Rule:** Zero hardcoded hex values, raw font stacks, ad-hoc shadows, or arbitrary pixel spacing inside components or views. Every color, radius, spacing step, border width, and typography axis resolves through a semantic design token (`--bg`, `--card`, `--border`, `--fg`, `--body-ink`, `--muted`, `--primary`, `--success`, `--destructive`, etc.).
- **Single Source of Truth:** Base interactive primitives (`Button`, `Dialog`, `Popover`, `Tabs`, `Accordion`, `Input`, `Checkbox`, `Separator`, `Stepper`, `Badge`) inherit directly from the design system library (`shadcn`) themed via CSS custom properties, and custom domain compositions extend those exact tokens.

### 2.2 Monotone Surface Ladder (Dark Obsidian & Crisp Light)
Dark mode is built on deep, neutral obsidian blacks—never muddy navy-gray soup—so color-coded data signals pop with jewel-like clarity. Light mode uses subtle warm paper steps rather than sterile `#fff`-on-`#fff` flatness.

| Elevation Layer | Role | Obsidian Dark | Crisp Light |
| --- | --- | --- | --- |
| **Gutter / Stage** (`--page-bg`) | Outer viewport margin, document canvas, full-bleed pixel-art stage | `#050507` | `#f4f3ef` *(map stage stays `#050507`)* |
| **Canvas** (`--bg`) | Primary editorial plate & spread background | `#09090b` | `#fafaf8` |
| **Surface Cell** (`--card`) | Hairline grid cells, masthead bar, modals, ledger rows | `#111114` | `#ffffff` |
| **Elevated Control** (`--elevated`) | Interactive inputs, segmented tracks, hover rows, stat bar tracks | `#18181b` | `#f4f4f5` |
| **Subtle Fill** (`--secondary`) | Inactive bar segments, passive pills | `#202024` | `#e4e4e7` |
| **Hairline** (`--border`) | `1px` Swiss grid gaps & internal dividers | `#232327` | `#e4e4e7` |
| **Strong Frame** (`--border-strong`) | Interactive control borders, ruler ticks, modal outer frames | `#27272a` | `#d4d4d8` |
| **Primary Ink** (`--fg`) | Headlines, entity names, primary tabular values | `#fafafa` | `#09090b` |
| **Editorial Ink** (`--body-ink`) | Long-form prose (anti-halation comfort) | `#e4e4e7` | `#27272a` |
| **Muted Ink** (`--muted`) | Kickers, column headers, inactive tabs, secondary labels | `#a1a1aa` | `#52525b` |

- **Canvas-Match Scroll Invariant:** The root `html` and `body` background color **must** match `--page-bg`. If the underlying browser canvas is dark gray while the page gutter is pure black, high-velocity scrolling exposes harsh half-screen color-cutoff bands.
- **Anti-Halation Prose:** Long-form dark-mode reading uses slightly softened off-white (`#e4e4e7`) rather than pure `#ffffff` to prevent optical bloom during extended reading sessions.

### 2.3 The 85 / 10 / 5 Semantic Color Budget
In information-dense applications, color loses meaning the instant chrome starts competing with data.
- **85% Monotone Surfaces & Hairlines:** Canvas, cards, grids, headers, and navigation chrome.
- **10% Typographic Ink Hierarchy:** Primary, body, and muted neutral text.
- **5% Earned Semantic Accents:** Reserved exclusively for meaningful state and domain taxonomy:
  - **Active / Primary Brand Accent** (`--primary` / `--milestone-fg`): Active tab underline, primary CTA, milestone numbers, prices, key benchmarks.
  - **Completion / Positive** (`--success` / `--success-fg`): Checked completion discs, progress fill bars, verified states.
  - **Domain Taxonomy:** Entity types (18-type semantic palette), move categories (`PHY` crimson / `SPC` sky / `STA` slate), 4-tier stat bars (`<60` crimson, `60–89` gold, `90–119` emerald, `≥120` sky), difficulty modes (Crimson Challenge / Blue Normal), and section-scoped link tones (e.g., matching a feature category's accent color).
  - **Deferred / Special** (`--legend-border` / `--legend-fg`): Purple left-accent rails (`2px solid`) for gated/return-later items and special mechanics—**never** dashed neon boxes.

| DO | DON'T |
| --- | --- |
| Keep top-bar utility buttons, filters, and neutral tags monotone (`1px solid var(--border-strong)`). | Turn the masthead into a rainbow of blue, green, purple, and orange utility pills. |
| Use a `3px` left semantic color stripe on monotone obsidian chips (e.g., TM chips, move rows) so dense grids stay calm while still scanning by type. | Fill every chip in a 30-item grid with neon solid backgrounds that visually scream and destroy hierarchy. |
| Scope contextual links (e.g., feature cards) to their parent section's semantic accent token. | Hardcode sky-blue links inside emerald or violet feature sections. |

### 2.4 Dual-Theme Contrast & Automated Verification
- **WCAG Minimums:** `>= 4.5:1` for normal body/label text (`< 18px`), `>= 3.0:1` for large headlines (`>= 24px` or `>= 18.6px` bold) and interactive UI boundaries/icons, across **both** Dark and Light themes.
- **Perceptual Color Mixing:** Derive hover washes, badge tints, and active fills using `color-mix(in oklch, var(--accent) 14%, transparent)` rather than hand-picked RGBA guesses that muddy in one theme.
- **Zero Same-Hue Collisions:** Icons and checkmarks inside filled semantic pills or buttons must inherit contrasting foreground ink (`currentColor` / `--primary-fg` / `#ffffff`)—never render emerald checkmarks on emerald fills or dark text over dark crimson banners in Light Mode.
- **Light-Mode Parity Gate:** Never treat Light Mode as an afterthought. Every dark-tint banner, overlay gradient, badge text, and active chip must be audited in Light Mode (`#92400e` gold ink instead of unreadable `#fcd34d` yellow on white).

### 2.5 Surface Texture, Matte Zero-Glow Discipline, Rounding, Shadows & Spacing Scale
Every surface, border radius, shadow, and spacing step MUST resolve from one strict, finite token ladder (`web/src/styles/theme.css`). Ad-hoc `rounded-[14px]`, `rounded-[12px]`, `rounded-[9px]`, or neon-tinted outer `box-shadow` glows are **strictly forbidden**.

#### Canonical 5-Step Radius Scale
| Token | Value | Strict Usage |
| --- | --- | --- |
| `--radius-none` | `0px` | **ALL** inner hairline grid cells, ledger rows, modal body sections, TM ledger cells, tab bars, and nested bands inside any outer plate or modal. |
| `--radius-tag` | `3px` | Micro badges, type pills (`.v2-tp`), key pin codes (`N3`, `B1`), status tags (`MART`, `PICKUP`, `ACE`, `LEAD`), `Kbd` keycaps, and segmented sub-buttons. |
| `--radius-control` | `6px` | **ALL** interactive buttons (`Map ↑`, `Defeated`, `Caught`, `×` close, `Walkthrough →`, `Route Map`), inputs, segmented control shells, and floating popovers (`Tools`, `Reference`, `Difficulty`, `Zone Index`). |
| `--radius-plate` / `--radius-modal` | `8px` | Outer editorial plates (Boss spreads, Route folios, Rival showdowns, Gift plates, standalone Mart shelves, Damage Calc workbench) and Dialog/Modal shells (`.gm-shell`). |
| `9999px` | `full` | Strictly reserved for circular completion discs (`○`/`✓`), journey progress dots, and map pins (`21px`). Never use `rounded-full` on rectangular buttons or text badges. |

#### Matte Surface & Zero-Glow Law
- **Zero Colored Glows:** Never apply colored `box-shadow` halos (`rgba(16,185,129,.25)`, `rgba(245,158,11,.22)`, `rgba(37,99,235,.18)`) or neon full-perimeter outlines on chips, buttons, cards, or inputs.
- **Restrained Matte Semantics:** Indicate semantic category or state using a **flat `2px–3px` left/top accent stripe** (`border-left: 2px solid ...` or `box-shadow: inset 2px 0 0 ...`) on a matte monotone obsidian surface (`--card` / `--surface-elevated`) with a neutral `1px solid var(--border)` frame.
- **Strict 3-Tier Shadow Scale:**
  - `--shadow-none` (`none`): **ALL** in-flow cards, plates, buttons, chips, stat boxes, inputs, and completed toggles.
  - `--shadow-popover`: Floating header popovers & menus only (neutral dark drop shadow, zero white inset glare).
  - `--shadow-modal`: Modal dialog shells only (deep neutral backdrop separation, zero colored rim glow).

#### Unified Control Height & 4px Spacing Rhythm
- **Spacing Scale:** Strictly use multiples of `4px` (`--space-1: 4px` through `--space-6: 24px`). Standalone stacked plates always receive `16px` (`mt-4`) vertical breathing room so rounded outer frames never touch.
- **Unified Control Heights:**
  - `--control-h-sm` (`24px`): Compact inline roster/table actions (`CALC`, `Dossier →`, `Inside Gate →`, `Backtracking Sweep →`).
  - `--control-h` (`28px`): Standard header/modal/section controls (`Map ↑`, `Defeated`, `Caught`, `Done`, `×` close, `Easy|Normal|Challenge` segmented shell, `Route Map`, `Walkthrough →`). Any two sibling buttons in the same bar MUST share the exact same height (`28px`) and radius (`6px`).
  - `--control-h-lg` (`34px`): Full-width underline tab strips (Season tabs, Playbook/Dossier tabs, Modal tabs, Cosplay/Evo tabs).
- **Constant-Width Completion Labels:** Because every completion control displays a circular checkbox disc (`○` → `✓`), use a crisp constant 1-word label (`Defeated`, `Caught`, `Obtained`, `Done`) in both unchecked and checked states — guaranteeing **`0.0px` width shift** and **zero awkward blank text voids** before keyboard shortcut badges (`[D]`).
- **Universal Ledger Over Chip Soup:** Dense catalogs (Compatible TMs, Wild Encounters, Mart Stock, Modal Locations) ALWAYS render as flush multi-column Swiss hairline ledgers (`0px` inner radius, `3px` vertical type stripe `::before`), never as wrapped clouds of floating rounded chips.

#### Texture, Glass & Iconography Discipline
- **Paper Grain:** Apply ultra-subtle SVG `fractalNoise` texture (`opacity: 0.03–0.04`, `mix-blend-mode: overlay`, `pointer-events: none`) on major editorial plates only—never on dense data tables or interactive forms.
- **Glass & Safe-Area Hygiene:** Avoid heavy glass blur where matte obsidian is cleaner; mobile Safari headers use a solid safe-area-aware background (`env(safe-area-inset-top)`).
- **Zero System Emojis in UI Chrome:** Replace all emojis (`🎮`, `⚡`, `🔍`, `🗺`, `🎁`, `⚔`, `🚪`) with one cohesive custom SVG icon sprite (`currentColor`, consistent stroke weight, pixel-aligned viewBox).
- **No Double-Icon / Double-Arrow Clutter:** Never place two icons or duplicate arrows (`[ → ] → Castelia City`) adjacent to each other inside the same label, row, or button. Every arrow inside a pin code box must be an optically centered SVG icon, never an off-center unicode glyph.

---

## 3. Typography & Editorial Voice

### 3.1 Canonical Editorial Type Triad
Following Robert Bringhurst's *The Elements of Typographic Style*, pair three distinct typographic voices—each with a strict job and zero overlap:

| Voice | Role | Variable Font Axes / Features | Scale & Leading |
| --- | --- | --- | --- |
| **Display Serif** *(e.g., Fraunces Variable)* | Monumental bleed numbers, spread headlines (H1–H3), editorial wordmark, italic pullquotes | `opsz` matched to size (`24`–`144`), `wght 750–900`, `SOFT 0`, `WONK 0` (roman) / `WONK 1` (italic pullquotes) | Bleed `clamp(3.8rem, 12.5cqi, 5.2rem)` (`lh 0.82`, `ls -0.045em`); H1 `28–32px` (`lh 0.92–0.96`, `ls -0.03em`); H2/H3 `18–24px` (`lh 1.0–1.15`) |
| **Grotesque / Humanist Sans** *(e.g., Instrument Sans Variable)* | Body prose (`wdth 100`) & compact UI labels/badges/nav (`wdth 86`) | `font-stretch: 86%` for condensed badges & dense rosters; `100%` for prose | Prose `11.5–15px` (`lh 1.5–1.58`, `color: var(--body-ink)`); UI labels `10–12px`; Micro badges `7.5–9px` uppercase (`ls 0.05–0.06em`) |
| **Technical Monospace** *(e.g., JetBrains Mono Variable)* | Micro-kickers, stat matrices, prices, coordinates, level caps, damage rolls, code/shortcuts | `font-variant-numeric: tabular-nums slashed-zero` | Kickers `8–9.5px` uppercase (`ls 0.12–0.14em`); Data readouts `8.5–13px` |

- **Zero-CLS Font Loading:** Preload primary Latin `.woff2` variable subsets in `<head>` and prefer `font-display: optional` (or metric-matched fallback descriptors `size-adjust`, `ascent-override`) so web fonts never cause first-load text reflow.
- **Optical Vertical Centering:** Use `text-box-trim: trim-both; text-box-edge: cap alphabetic;` (with balanced padding fallback) on badges, chips, and pill buttons so uppercase micro-labels sit dead-center optically rather than floating low due to descender lead.
- **Tabular Figures Everywhere:** Every number that appears in a column, stat strip, counter, timer, price list, or dynamic readout **must** use `font-variant-numeric: tabular-nums` so numbers align vertically and never jitter horizontally when values update.
- **Editorial Measure:** Keep long-form reading columns between **`48ch` and `72ch`**. Never let narrative prose stretch across a `1440px` monitor as an exhausting single-line ribbon.

### 3.2 Anti-Wrap & Content-First Fitting Laws
Bad line wrapping is one of the fastest ways to make a high-craft site look broken. **Design copy and containers together—never treat CSS truncation as an excuse for bloated strings.**

| Context | Hard Rule | Engineering + Content Enforcement |
| --- | --- | --- |
| **Card & Route Headers** | Strictly **`1` line** across desktop and mobile. | Shorten titles at the content source (e.g., `"Unova Level Caps"` not `"Unova Level Cap Progression Reference"`). Strip redundant subtitles and internal zone tags. Pair with `flex-wrap: nowrap; min-width: 0; overflow: hidden; text-overflow: ellipsis;` only as a last-resort safety net. |
| **Modal Headers** | Strictly **`<= 2` lines** (`1`-line micro-kicker + `1`-line title). Never `3` lines. | Shorten redundant kickers; keep `.modal-title` single-line with `text-overflow: ellipsis` so switching to a long alternate form name (e.g., `#503 Hisuian Samurott` at `320px`) causes **`0px`** vertical header shift. |
| **Multi-Line Titles & Labels** | **Zero single-word orphan wrap** on 2-line titles, badges, or cards. | Apply `text-wrap: balance` site-wide on headings, subtitles, chips, buttons, and card titles, and `text-wrap: pretty` on body paragraphs and list descriptions. |
| **Atomic Semantic Pairs** | Never split tightly coupled pairs across lines. | Wrap inseparable tokens—`HA: Ability Name`, `Hold Mega Stone`, `Lv 27–31`, and `·`-delimited metadata segments—in `white-space: nowrap` spans so lines only break *between* semantic units. |
| **Equal-Weight Multi-Box Grids** | Sibling summary boxes must carry visually balanced text lengths. | Never place a 2-line box with two orphaned words next to a crisp 1-line box; edit copy so sibling boxes share uniform rhythm. |
| **Never Clip Essential Data** | Never truncate move names, stat numbers, or critical tags to 1–3 letters (`T... STAB`, `32 E`). | Fix the grid column count with `@container` queries so cards always receive their minimum readable width (`>= 220px` for encounter chips, `>= 300px` for tactical team cards). |

### 3.3 Editorial Voice & Prose Hygiene
- **Story-Integrated Utility:** Every chapter opener, boss dossier, and landmark blurb should carry the tone and narrative stakes of the experience while directly moving the reader forward.
- **Zero Redundant Restatement:** Never narrate in an intro paragraph what a dedicated battle card, gift card, or encounter table immediately below already presents with richer structure. Intros orient ("where to go, what to prepare, what no card covers"); cards deliver the tactical payload.
- **Zero Meta-Layout Commentary:** Never write sentences explaining the UI to the user (e.g., *"This encounter is called out on the area map and is not listed in the wild table below."*). If the layout is clear, the prose doesn't need to apologize for it.
- **Zero Leaked Internal IDs:** Internal identifiers (`tr_822`, `Zone #97`, `enc_48`, `tid 315`) must **never** appear in user-facing copy, tooltips, or fallback labels. Enforce this with an automated build gate.
- **Plain Language Before Technical Proof:** On deep analytical or methodology screens, lead every concept with a concrete, plain-language worked example before revealing formulas, datasets, or expandable technical tables.
- **Zero AI-Slop Prose:** Cut hollow throat-clearing ("delve into," "it's worth noting," "a testament to," "seamlessly blends"). Prefer crisp verbs, exact numbers, and concrete tactical cause-and-effect.

---

## 4. Grid, Spatial Architecture & Magazine Composition

### 4.1 Swiss Hairline Grids vs. Card-in-Card Soup
Borrowing from Josef Müller-Brockmann's *Grid Systems in Graphic Design*:
- **Single Outer Plate, Flat Hairline Interior:** Construct multi-cell rosters, stat strips, mart shelves, encounter tables, and modal key-value bands using:
  ```css
  .hairline-grid {
    display: grid;
    gap: 1px;
    background: var(--border);
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
  }
  .hairline-grid > * {
    background: var(--card);
    border-radius: 0;
  }
  ```
- **Zero Touching Rounded Corners:** Never place rounded inner cards flush against an outer rounded border (`4px` or `0px` pinch), nor stack rounded pills/skeletons flush with zero gap. Either use flat `0px` hairline grid cells inside one outer frame, OR give distinct floating items unmistakable breathing room (`>= 8–12px` inset/gap).
- **Consistent Page Container Margins:** Every top-level view (Walkthrough, Pokédex, Tools, References, Credits, Features, Patcher) must share the exact same max-width container and responsive side padding (`16–20px` desktop, `10–12px` mobile) so page content always aligns cleanly with the masthead edges.

### 4.2 Collector's-Edition 2-Page Spread Anatomy
Borrowing from Future Press strategy guides, *New York Times Magazine*, and *Kinfolk*, major milestones (Gyms, Mini-Bosses, Rivals, Legendaries, Chapter Openers) break out of uniform vertical lists into genuine architectural spreads:

1. **Rotated Folio Spine (Desktop):** A narrow left margin column (`writing-mode: vertical-rl; transform: rotate(180deg)`) carrying monospace index telemetry (`CHAPTER 04 · BOLT BADGE · FOLIO 042`). Hidden cleanly on mobile (`<= 768px`) to reclaim horizontal space.
2. **3-Layer Depth Cover Stage:**
   - *Layer 1 (Atmosphere):* Subtle radial accent wash + monumental low-opacity bleed numeral/glyph (`opacity: 0.08–0.13`, `pointer-events: none`).
   - *Layer 2 (Hero Artwork):* Full-height transparent RGBA cutout anchored cleanly with zero head/limb clipping.
   - *Layer 3 (Foreground Editorial & Telemetry):* Kicker, Fraunces display title, pullquote, difficulty/cap telemetry strip, and completion pill.
3. **Art-Integrated Silhouette Text Wrap (`shape-outside`):**
   - For high-resolution transparent character and creature cutouts, pre-compute tight alpha-mask `polygon(...)` contours at build time and apply `shape-outside: polygon(...)` + `shape-margin: 14px` so editorial briefings flow organically along hair, coats, and wings.
   - **Mobile Guardrail:** Always disable `float` / `shape-outside` below `<= 520px` so narrow phone columns never get pinched into 3-word fragments beside artwork.
4. **Self-Contained Dual-Page Split:**
   - **Left Folio (Briefing & Identity):** Character art, atmospheric quote, arena rules, level cap, rewards, and compact First-Look Weakness/Speed scouting ribbon—strictly **top-aligned** (`justify-content: flex-start`).
   - **Right Folio (Tactical Roster):** `2×2` (or `2×3`) Swiss hairline subgrid displaying the complete team on first look.
   - **Full-Width Bottom Band (Playbook / Strategy):** Collapsible phase-by-phase strategy accordions live in a **full-width bottom band** spanning both columns—never trapped inside one column where expanding them stretches the adjacent column into empty void or shifts left-column headings.
5. **Climax Diversity:** Give each milestone archetype its own unmistakable editorial signature within the same token grammar:
   - *Chapter Frontispiece:* Oversized Swiss chapter numeral column + continuous transit stop rail.
   - *Gym / Mini-Boss Spread:* Full 2-page spread (rotated spine + 3-layer portrait + `2×2` hairline roster + full-width playbook). **Mini-Bosses and iconic guest cameos earn the exact same 2-page spread dignity as Gym Leaders**—never demote them to a broken oversized "giant ace" hack.
   - *Rival Confrontation:* Diagonal `clip-path: polygon(...)` split, crisp crimson accent rail, `VS` badge, and clean starter-branch tabs.
   - *Legendary Climax:* Full-bleed dark atmospheric plate with subtle rim-light, lore hook, capture telemetry ledger, and encounter moveset card.
   - *Starter / Choice Triptych:* Balanced 3-way column/tabbed comparison with zero-shift pane switching.

### 4.3 Aspect-Ratio-Aware & Content-Driven Layouts
Never force every route or data table into a rigid 50/50 split regardless of content dimensions:
- **Wide / Landscape Media (`aspect-ratio > 1.35`) or Dense Ledgers:** Automatically stack the full-bleed map/media on top of a balanced 2-column hairline Key Ledger below—never crush a wide route map into a tiny postage stamp beside a mile-long legend.
- **Square / Portrait Media (`aspect-ratio <= 1.35`):** Pair side-by-side (`1.15fr / 1fr` or `auto / 1fr`) with a matched-height top-aligned Key Ledger on desktop; stack cleanly on narrow screens (`<= 768px`).
- **Heavy-Density Sections:** Routes with long trainer gauntlets or deep shop stock automatically promote to full-width multi-column hairline shelves (e.g., 5-column PokéMart shelves on desktop, 2-column on mobile) rather than cramped narrow vertical strips.
- **Container Queries Over Viewport Queries:** Size cards and inner grids using `container-type: inline-size` and `@container (min-width: ...)` so a component behaves identically whether mounted inside a full-width page, a split spread, a modal drawer, or an isolated Storybook canvas.

### 4.4 The Anti-Void Architecture Rules
Accidental empty space destroys the authority of a layout. Eliminate all five common sources:
1. **No `justify-content: space-between` on Variable-Height Columns:** Top-align editorial stacks with controlled `gap` so expanding a sibling panel never rips open a vertical chasm between a header and a footer.
2. **No Odd-Grid Orphan Holes:** When a 2-column grid holds 3 or 5 items (e.g., a 3-unit Mini-Boss team in a `2×2` hairline grid), fill the final cell intentionally with a high-value **Tactical Scouting Summary** (team weaknesses, speed benchmark, key trap) rather than leaving an empty quarter-grid hole. On mixed-width card lists (like Credits), either span trailing orphans cleanly to full width or use a clean single-column stack so empty half-tracks are structurally impossible.
3. **Cards Hug Content:** Never `flex: 1` stretch a short inner box vertically to match a taller neighbor, leaving floating content stranded in empty padding.
4. **Balance Asymmetric Two-Column Plates:** When a short early-game learnset or compact spec list sits beside a taller stat column, pair the short column with a high-signal contextual block directly beneath (e.g., a left-accented Upgrade/Synergy note) so both columns terminate in visual harmony.
5. **No Mystery Empty Tracks:** Only reserve right/left padding for optional controls (such as a caught checkbox) when that control exists OR when alignment invariance with adjacent sibling cards explicitly requires the reserved track (`20×20px`).

---

## 5. Entity Consistency & First-Look Parsability

### 5.1 Edward Tufte's Data-Ink Ratio & Small Multiples
- Maximize **data-ink** (stats, types, abilities, items, moves, frequencies, locations) and minimize **non-data ink** (redundant boxes, heavy drop shadows, decorative gradients, repetitive labels like repeating `"Category"` three times on one modal).
- Use **Small Multiples** (identical subgrid-aligned cards arranged side-by-side) for teams, encounters, and comparisons so the human eye detects outliers (highest Speed, shared Ice weakness, Mega evolution, rare `1%` spawn) instantaneously.

### 5.2 Unified Entity Extension Model (6 Contexts, 1 Grammar)
Every representation of a core domain entity must descend from one canonical anatomy:
1. **Header Row:** Fixed-size media box + Name/Role + canonical micro Type Badges + Level/Tag + reserved top-right `20×20px` tracking/indicator slot.
2. **Metadata Bar:** Hairline-divided `Ability` | `Held Item` (or primary key-value traits).
3. **Stat Strip:** Canonical 6-stat hairline strip or 4-tier ruler-ticked bars (`0 → 160` scale with embedded `50` / `100` ruler hairlines, semantic tier colors, and tabular `BST` pill).
4. **Move / Action List:** Compact hairline rows with a `3px` left semantic type bar, canonical Move Category micro-badge (`PHY` / `SPC` / `STA` with `10×10px` inline SVG icon), move name, and right-aligned tabular Power/Accuracy (`BP = 1` variable moves labeled cleanly as `Var` rather than misleading `1`).

- **Strict Extension Law:**
  - *Catalog / Index Card* = Header + compact stats + tracking slot.
  - *Boss / Mini-Boss / Route Trainer / Static Encounter / Gift / Team Planner Card* = exact same Base Grammar + Metadata Bar + Move List.
  - *Detail Modal* = exact same Base Grammar expanded with full tabbed reference (Moves, Locations, Matchups, Evo Chain) + inline completion pill in the header + gold underline tabs.
- **Zero Badge Mixing:** Never mix unlabeled circular type icons in one screen with rectangular text pills in another. Use one canonical badge primitive (`.tp` Standard and `.tp.tp-micro` Micro) across the entire application.
- **Ace Differentiation Without Breaking the Grid:** Highlight a signature Ace via a crisp `2px` top accent inset bar + subtle header tint wash—never by making the Ace a giant mismatched card that breaks small-multiple alignment.

### 5.3 Progressive Disclosure & Specific Deep-Linking
- **First-Look Layer:** Everything needed to make an immediate decision (who is on the team, what types/abilities they bring, top speed benchmark, shared weaknesses, level cap, rewards) is visible immediately on the spread.
- **One-Click Layer:** Clicking any entity, move, item, ability, trainer, or map pin opens its canonical detail modal or jumps directly to the exact target anchor—never forcing users to memorize names and manually search another tab.
- **Specific Deep-Linking:** Every cross-link must target the **exact** item, shop section, gift card, battle dossier, or map pin (e.g., jumping to a specific town's PokéMart section or a specific static encounter card)—never dumping the user at the top of a 500-row appendix.
- **Unified Jump Buttons:** Every "Walkthrough →", "Map Pins →", "Full Team →", "Load in Calc →", and "← Back" jump button across all modals and cards shares one consistent component family (icon + concise label + subtle hover arrow slide, 3 semantic variants: primary, secondary, compact).
- **Direct Tactical Shortcuts:** Expose high-value contextual bridges directly where players need them (e.g., a direct `Load in Calc` action on individual enemy Pokémon and teams, or a direct jump to the active battle Pokémon from LiveSync).

---

## 6. Navigation, Search & Cross-Device Ergonomics

### 6.1 Universal Centered Search
Search is the fastest escape hatch in any deep reference publication.
- **Desktop Masthead:** Place Universal Search **dead-center** in the primary header bar as a generous, unmistakable command-palette trigger (`Search Pokémon, moves, items, routes… ⌘K`), balancing brand/primary nav on the left and monotone utility controls on the right.
- **Mobile Sheet (`<= 720px`):** Open as a full-screen native `100dvh` sheet respecting `env(safe-area-inset-top/bottom)` with:
  - `16px` input font size (prevents iOS Safari auto-zoom on focus), `inputmode="search"`, `enterkeyhint="search"`.
  - Explicit `Cancel` button (replacing desktop `Esc` keycap).
  - Thumb-friendly `36px+` category chips and `56–60px` result rows.
  - Auto-blur input when the user begins scrolling the results list so the on-screen keyboard drops out of the way.
- **Smart Ranking:** Normalize diacritics and punctuation (`Ho-Oh` → `hooh`, `Flabébé` → `flabebe`, `U-turn` → `uturn`), rank exact/prefix matches above substring noise (`Route 2` above `Route 20`), support category prefixes, and keep search functional immediately—never block search waiting for non-essential sprite packs to finish downloading.

### 6.2 Single-Home Navigation & Honest Active States
- **One Home Per Breakpoint:** Every route, tool, and utility has **exactly one home** at any given viewport width. If `Patcher` lives in the Tools menu, it must not also sit as a duplicate top-bar button. If `Map`, `Dex`, or `Profile` lives in the mobile bottom tab bar, remove it from the mobile top header.
- **Header Decluttering:** Ruthlessly evict situational controls from the global masthead. Controls that only apply to one section (such as a starter selector for rival branches) belong inline on the relevant cards, never occupying permanent header real estate.
- **Primary vs. Tucked-Away Tools:** Keep everyday primary destinations (`Walkthrough`, `Pokédex`, `Map`, `Progress`) one tap away. Tuck niche/power tools (`Damage Calc`, `Team Planner`, `Patcher`, `LiveSync`, `Methodology`, `Credits`) cleanly inside a structured popover/menu separated by `.pop-group + .pop-group { border-top: 1px solid var(--border) }` so **orphan dividers are structurally impossible**.
- **Strict Active Highlighting:** Highlight a nav tab, menu item, or bottom-bar item **only** when that exact route is active. Never silently default the active highlight back to "Guide" when viewing a Reference appendix, Tool, or Credits page.
- **Re-Tap Behavior:** Tapping a primary tab you are *already on* scrolls smoothly back to the top; switching *away* and returning restores your prior scroll position. Clicking the publication brand wordmark always returns to the very top/cover of the guide.
- **Route-Scoped Chrome:** Contextual rails (such as a chapter journey progress bar) must follow a single structural route-visibility rule so they appear **exclusively** on their owning view—including during initial SSR load and history navigation—never leaking onto tools, maps, or methodology screens.
- **Bespoke Isolated Routes:** Every major tool, reference appendix, and mobile World Map owns its own clean URL route (`/tools/calc`, `/ref/type-chart`, `/map`) with zero cross-view bleed, zero fallback to an unrelated tool, and zero hidden sibling loading skeletons rendered underneath.

### 6.3 Desktop & Mobile Chrome Harmony
- **Desktop Masthead:** Maximum **2 rows** (Row 1: Brand + Primary Nav | Centered Universal Search | Monotone Utilities + Difficulty + Progress + `⋯`; Row 2 [Walkthrough only]: slim Journey Progress Track with single-line clamped tooltips `max-width: 340px; white-space: nowrap; text-overflow: ellipsis`—never requiring horizontal scrolling on desktop when space exists).
- **Mobile Chrome (`<= 720px`):** Never stack 3 cramped header rows! Use a **compact 2-row (or 1-row + journey bar) header** combined with a clean **bottom tab bar** (no "More" dumping-ground tab; centered Search or dedicated primary tabs; clear gaps between active tab indicators so selection pills never touch).
- **Single-Row Mobile Sub-Tabs:** Secondary tab strips (e.g., Profile hub tabs, Patcher 3-step horizontal hairline stepper `1 Configure · 2 Files · 3 Build`) stay on **one** clean row with equal-width distribution (`flex: 1; white-space: nowrap`) and concise visible labels—never wrap into ragged 2-row piles and never strip labels down to mystery numbers (`1 · 2 · 3`).
- **Dropdown & Popover Clearance:** Menus drop cleanly directly beneath their trigger with a `10–12px` breathing gap (never sitting flush against the header border).
- **Touch Target Ergonomics (Fitts's Law):** Minimum `36–44px` interactive hit area on touch devices (using expanded invisible `::after` hit boxes where visual density requires a compact `26–32px` visible pill), paired with `touch-action: manipulation` to kill 300ms tap delay and disable sticky desktop `:hover` styles under `@media (hover: none) and (pointer: coarse)`.

### 6.4 Modifier + Mobile Power-Action Pattern
When an interactive element has a 90% primary action and a 10% secondary inspection action (e.g., Route Gates: 90% want to jump straight to the next route map; 10% want to inspect the gate interior):
- **Default Click / Tap:** Always executes the 90% primary action immediately.
- **Desktop Secondary Access:** Modifier click (`Alt`/`Option`+click or `Shift`+click) and/or right-click/tooltip hint opens the secondary interior view.
- **Mobile Parity:** Never trap functionality behind keyboard modifiers! Provide both long-press AND an explicit, discoverable secondary button inside the legend row / bottom sheet so touch users have 100% feature parity.

### 6.5 Sticky Headers, Scroll Anchors & Keyboard Accessibility
- **Exact Sticky Offset Math:** Programmatic `scrollToAnchor` and CSS `scroll-margin-top` must measure **both** the fixed masthead height AND any enclosing sticky section header, landing targets cleanly **`12px`** below the sticky bottom—never tucked underneath a header and never exposing a trailing border line from the previous section.
- **Zero Colliding Sticky Headers:** Never nest two `position: sticky` headers at the same `top` offset. Wrap parent sticky sections so the outer header naturally scrolls off-screen before any nested card header engages.
- **Baseline Keyboard Accessibility:**
  - Provide a visible-on-focus **Skip to Content** link as Tab stop #1.
  - Use **roving `tabindex`** on dense rails, chapter lists, and tab strips (1 Tab stop to enter, Arrow keys to traverse—never force 25+ Tab presses just to pass the header!).
  - Move focus intentionally on modal open/close and chapter jumps; `Escape` closes dialogs and cancels in-flight async dialog loads.
  - Style `:focus-visible` with crisp, high-contrast rings (`outline: 2px solid var(--primary); outline-offset: -2px` on hairline rows so outlines are never clipped by `overflow: hidden`) while suppressing distracting outlines on mouse clicks.

---

## 7. Spatial Trust, Zero-Shift Stability & Loading Parity

Users lose trust in an interface the moment a button dodges their cursor or a page snaps vertically after load. **Spatial stability is a first-class design feature.**

### 7.1 The `0.000 CLS` & Loading == Loaded Law
1. **1:1 SSR / Boot Parity:** Static initial HTML and render-blocking CSS (`theme.css`) must emit the **exact** header row count, button inventory, typography metrics, cover layout, and container widths as the hydrated application.
   - **Never** keep layout-critical shell or above-the-fold styles inside lazily loaded component `<style>` blocks.
   - **Never** inject persistent header buttons (like an install pill or tool link) asynchronously after mount.
2. **Scrollbar Gutter Reservation:** Set `html { scrollbar-gutter: stable; }` so appearing scrollbars or modal `overflow: hidden` scroll locks never shift page width by `8–15px`.
3. **Locked Interactive Geometry:**
   - Toggling a filter, switching difficulty (`Easy` / `Normal` / `Challenge`), switching alternate Pokémon forms, toggling a build verification status, or opening a popover must **never** resize surrounding chrome or nudge adjacent controls.
   - Reserve fixed height/min-height slots for dynamic status banners (e.g., Patcher verification & build progress dock, modal form headers, type-effectiveness strips).
4. **True Subgrid Row Lock:** Side-by-side multi-part cards span `grid-row: span N; grid-template-rows: subgrid;` so headers, metadata bars, stat strips, and move lists align at **`0.0px` delta** regardless of content variance.
5. **Pre-Hydration Scroll Stability:** Apply sticky-header scroll offsets and deep-link anchor positions *before* first paint/reveal—never paint at `scrollY = 0` and then jump `14px` or `250px` 175ms later. Never synchronously expand unloaded content *above* the current viewport during scroll or arrival.

### 7.2 High-Velocity Scrolling, Virtualization & Doherty Threshold
Following the **Doherty Threshold** (`< 400ms` feels responsive; `< 100ms` feels instant; `< 16.6ms` / `< 8.3ms` sustains 60–120fps):
- **Preemptive Viewport-First Rendering:** When virtualizing long publications, prioritize the *exact* currently visible viewport first and immediately cancel/discard stale render queues from sections the user already flung past. Never let a fast scroll turn into a static frozen page or leave half-rendered cutoff seams.
- **Zero-Thrash Skeletons:**
  - Skeleton placeholders must match the exact outer box geometry, spacing, and borders of the real cards (and never forget `display: flex` on stacked skeleton containers so boxes don't pinch together!).
  - Animate skeletons with a single **GPU-composited `transform: translate3d(...)`** shimmer sweep active *only* near the viewport and paused during high-velocity flings—never run per-bar CPU `background-position` animations (which saturate the main thread even while idle!).
  - Never mount thousands of skeleton DOM nodes inside hidden tabs/sections.
- **Intent-Driven Prefetching:** Prefetch modal datasets, target chapters, and language packs on `pointerdown`, `mouseenter`, or `focus` so opening modals (`< 30ms`), jumping milestones, and switching languages feel instantaneous.
- **Zero Scroll-Bounce Detachment:** Apply `overscroll-behavior: none` on modal scroll containers, headers, and pinned footers (and block vertical touch-drags on fixed headers/footers while allowing horizontal scroll on chip rails) so iOS Safari and trackpad rubber-banding never peel modal headers or footers away from viewport edges.
- **Native Resize Speed:** Let CSS Grid, Flexbox, and `@container` queries handle viewport resizing natively; avoid heavy JS `resize` DOM measurements or full re-renders.

---

## 8. Tactile Feedback, Completion Joy & Purposeful Motion

### 8.1 Universal In-Place Press Baseline
- **Locked Hit Geometry on Press:** Every clickable surface (buttons, cards, rows, pills, tabs) must share one coherent press feel (subtle background/border deepening or crisp `opacity`/tint shift)—**never** shift buttons vertically (`translateY(1px)`/`-1px` hopping), **never** scale buttons or checkboxes (`scale(1.15)`), and **never** apply global press brightness filters to `<svg>` map canvases.
- **Inner Content Cohesion:** When an interactive row or card enters `:active` or `:hover`, its inner labels and icons must respond cohesively—never leave inner badges looking frozen or disconnected.
- **Innermost-Target Hover Isolation:** When a clickable chip or link sits inside a clickable card, use `:has(.child-interactive:hover)` so hovering the inner target suppresses the parent card's hover highlight—giving crystal-clear feedback on *what* a click will trigger.

### 8.2 The Canonical Completion Grammar (3 Surfaces, 1 Language)
Completion tracking is the heartbeat of an interactive guide. Users will click hundreds of checkboxes—every single one must feel crisp, unmistakable, and quietly joyful without ever becoming noisy.

1. **Leading-Edge Completion Disc (List rows, pickups, encounters, objectives, secrets):**
   - `16–18px` circular disc (`border-radius: 9999px`, `1.5px solid var(--muted)` unchecked → `--success` emerald fill + crisp white SVG checkmark when checked, paired with subtle label dimming/strikethrough).
   - **Wordless Bare Control:** Checkboxes inside rows, chips, and cards never carry noisy text labels (`"Caught"`, `"Done"`)—position them consistently (vertically centered on the leading edge of rows, or pinned top-right on cards).
2. **Top-Right `20×20px` Locked Track (Catalog & Grid Cards):**
   - Completion disc sits pinned at top-right inside a fixed `20px` track. If an entity also displays a secondary status icon (e.g., Mega Evolution `M` diamond), both share that exact track so sibling cards stay `0.0px` aligned.
3. **Unified Action Pill (Full-Bleed Hero Spreads & Dossier Modals):**
   - Single `5px`-radius button (`○ Mark Defeated` / `○ Mark Caught` → `✓ Defeated` / `✓ Caught`) transitioning cleanly to emerald tint, border, and foreground ink with optional keyboard shortcut hint (`[D]`).
- **Restrained Delight Choreography:** On toggle, animate an inline SVG checkmark stroke draw (`stroke-dashoffset`, `180ms`) + a subtle, zero-layout-shift emerald ring pulse (`220ms`, `box-shadow` / `opacity` fade). **Never** explode confetti on routine checkboxes, **never** scale the checkbox beyond its bounds, and **never** cover content. Reserve celebratory accents solely for genuine macro milestones (e.g., completing a full chapter or campaign).

### 8.3 Motion Choreography Budgets & Reduced Motion

| Interaction | Duration & Easing | Allowed Properties | Prohibited Anti-Patterns |
| --- | --- | --- | --- |
| **Hover / Press** | `120–150ms ease-out` | `background-color`, `border-color`, `color`, `opacity` | Vertical `translateY` jump, `scale` bloat, full-SVG filter flash |
| **Checkbox / Toggle** | `180–220ms cubic-bezier(0.22, 1, 0.36, 1)` | `stroke-dashoffset`, `background-color`, `opacity`, subtle `box-shadow` pulse | Scaling box bounds, screen-wide overlays, layout reflow |
| **Accordions / Disclosures** | `200–240ms cubic-bezier(0.22, 1, 0.36, 1)` | `interpolate-size: allow-keywords` + `::details-content` height/opacity + chevron `rotate` | Instant pop with zero motion; shifting adjacent columns |
| **Modals / Popovers / Sheets** | Enter `180–220ms ease-out` · Exit `130–160ms ease-in` | `opacity`, subtle `transform: translateY(6px)` / `scale(0.985)` | Slow `400ms+` float; double-backdrop blur flicker on modal-to-modal handoffs |
| **Sticky Title Swaps** | `140–160ms ease-out` | `opacity` + subtle `5px` translate crossfade | Full-height vertical slide; rapid reverse-trigger jitter on scroll bounce |
| **Route / View Transitions** | Instant or `<= 160ms` crossfade | `opacity` | Re-triggering hero `staggerChildren` from `opacity: 0` on back-navigation (causes flash/CLS!) |

- **Modal-to-Modal Backdrop Continuity:** When one overlay hands off to another (e.g., clicking a Universal Search result to open a Detail Modal), share a single backdrop appearance and keep the source visible until the destination is ready so the page behind never flashes or shifts blur radius.
- **Reduced Motion Contract:** Wrap every non-essential keyframe and transition in `@media (prefers-reduced-motion: reduce)` (falling back to instant state swaps or `<= 100ms` opacity fades) and verify with automated tests.

---

## 9. Artwork, Media & Cartography Standards

### 9.1 Complete & Inclusive Visual Coverage
- **Zero Half-Illustrated Rosters:** If Gym Leaders receive full-body official artwork, then Rivals, Villains, Elite Four, Champions, Mini-Bosses, Cameo Guests, Starters, and Legendaries must **all** receive matching high-resolution transparent artwork. Missing art on iconic encounters immediately reads as unfinished.
- **Exact State & Variant Fidelity:** Guaranteed shiny encounters, regional variants, and Mega forms must render their exact matching sprite and artwork across cards, previews, and detail modals. Verify asset lookup indices programmatically against source data so off-by-one character/sprite swaps are impossible.

### 9.2 Framing, Contours & Rendering Crispness
- **Zero Decapitation or Clipping:** Frame full-body character cutouts with `object-fit: contain` (or deliberately calibrated focal points) and ample top headroom—never clip heads or faces with blind `height: 112%; object-position: bottom; overflow: hidden;`.
- **Pixel-Art Integrity:** Always apply `image-rendering: pixelated` (and crisp integer scaling where practical) to pixel sprites and 2D/3D tile maps. Never let browsers blur pixel art with bilinear filtering.
- **Async Non-Blinking Decode:** Use modern WebP/AVIF assets with explicit `width` / `height` or `aspect-ratio` and `decoding="async"`. Never overwrite an already-painted `<img>` `src` (`img.complete && img.naturalWidth > 0`) with a blob URL of the same image, which causes a visible blank decode blink.
- **Contained Media Bounds:** Enforce explicit box dimensions and `min-width: 0` on flex/grid parents so sprites and badges never escape their card borders.

### 9.3 Interactive Cartography Standards
- **Fit-to-Window on Open:** Both world maps and regional/area maps must fit completely inside the available viewport on initial open across desktop and mobile (`320px–1440px`) without cropping edges, while supporting smooth pan and zoom.
- **Full-Bleed Presentation:**
  - Area pixel maps sit edge-to-edge on a `#050507` dark stage in **both** themes for crisp pixel contrast, with an unclipped corner stamp (`top: 10px; left: 10px`) and clean ringed pins (`2px` semantic rings on `#09090b` cores).
  - Regional world maps fill differing aspect ratios cleanly using a blurred, cover-scaled edge bleed behind the crisp fitted map so flat letterbox bars never break immersion.
- **Authentic In-Game World Map Fidelity:** Render painted roads/routes as the visual edges rather than synthetic node-graph spiderwebs. Use authentic selection highlights/timing, ensure **100% of visible landmarks, routes, and dots are clickable** with zero dead zones or overlapping hitboxes, and mark static/legendary encounters at their true locations.
- **Pixel-Accurate Pin & Warp Direction Math:** Center warp arrows accurately on their tile coordinates; when nudging overlapping pins to avoid collisions, **always preserve the true travel direction** of the warp arrow.
- **Modal Building Interiors & Pinned Variant Controls:** Open building interiors and route gates as modals linked directly from overworld warp pins, using the exact same Key Ledger grammar as outdoor routes. Pin map variant/season selectors inside the modal header—never floating over the pan/zoom canvas.

---

## 10. Engineering Foundations & Modern CSS Leverage

### 10.1 Modularity, Component Isolation & Automated Visual Testing
- **Bounded Architecture:** Decompose large runtimes into cohesive domain modules (`< 1,500` lines per orchestrator; pure state/data modules cleanly separated from DOM rendering). Never allow 10,000-line monoliths.
- **Isolated Component Workbench (Storybook):** Every atomic badge, specimen card, completion control, header, modal, and 2-page editorial spread must render cleanly in isolation AND in composition, backed by automated Playwright screenshot suites across Dark/Light themes and `320px / 390px / 768px / 1440px` viewports.
- **Enforced CI Quality Gates:** Automate zero-tolerance checks for TypeScript strictness, zero lint warnings (anti-slop ruleset), `0.000 CLS`, WCAG contrast across modals/views/themes, route isolation, anchor scroll clearance, internal ID leaks, and fast-scroll/modal latency budgets.

### 10.2 Modern CSS Primitives Cheat Sheet

| Modern CSS Feature | Canonical Use Case | Guardrail / Fallback |
| --- | --- | --- |
| **`grid-template-rows: subgrid`** | Lock row baselines across side-by-side multi-part specimen cards (`0.0px` shift across art/sprite variants). | Keep row count identical across sibling cards (`span 4`). |
| **`container-type: inline-size` & `@container`** | Component-intrinsic responsive columns (e.g., `1-col` → `2-col` at `580px` → `3-col` only `>= 1120px`). | Eliminates narrow-column text crushing across spreads, modals, and Storybook. |
| **`shape-outside: polygon(...)` + `shape-margin`** | Magazine prose flowing tightly around alpha-transparent character/creature cutouts. | Pre-compute polygons from RGBA alpha at build time; disable at `<= 520px`. |
| **`clip-path: polygon(...)` / `shape()`** | Diagonal showdown dividers and architectural climax framing with zero wrapper DOM. | Keep interactive controls safely clear of clipped corners. |
| **`writing-mode: vertical-rl`** | Print-style rotated folio spines on desktop 2-page spreads. | Hide below `<= 768px` to protect mobile reading width. |
| **`color-mix(in oklch, ...)`** | Perceptually uniform hover tints, badge fills, and border mixes in both themes. | Verify resulting foreground contrast in both Dark and Light modes. |
| **`text-wrap: balance` / `pretty`** | Global elimination of single-word orphan wraps on titles (`balance`) and prose (`pretty`). | Graceful progressive enhancement; still author concise copy. |
| **`text-box-trim: trim-both`** | Optical vertical centering inside micro-badges and stat pills. | Keep symmetric padding so older engines still look crisp. |
| **`interpolate-size: allow-keywords` + `::details-content`** | Smooth native CSS accordion expand/collapse transitions without JS height hacking. | Respect `prefers-reduced-motion: reduce`. |
| **`:has()`** | Innermost-target hover isolation (`card:has(a:hover)`) and conditional padding reservation. | Keep selectors shallow and scoped to avoid style-recalc overhead. |
| **`scrollbar-gutter: stable`** | Eliminate horizontal page shift when scrollbars toggle or modals lock body scroll. | Apply on `html`. |
| **`overscroll-behavior: none`** | Prevent modal header/footer elastic scroll-bounce detachment on iOS Safari and macOS trackpads. | Allow `touch-action: pan-x` on horizontal chip rails inside headers. |
| **`content-visibility: auto`** | Skip offscreen layout/paint cost on long reference documents while preserving scroll stability via `contain-intrinsic-size`. | Pair with accurate measured heights so scrollbar length never jumps. |

---

## 11. Pre-Ship Ruthless Audit Checklist (Pass/Fail Rubric)

Run this exact 10-gate rubric before shipping any screen, component, or redesign. Every view must pass at **`320px`**, **`390px`**, **`768px`**, and **`1440px`** in **both Obsidian Dark and Crisp Light** themes. Any single **FAIL** blocks shipping.

### Gate 1 — Zero-CLS & Loading Parity
- [ ] Cold load (throttled + unthrottled) measures **`CLS === 0.000`**.
- [ ] First SSR/loading paint matches hydrated layout 1:1 (identical header row count, button positions, cover spacing, and font metrics).
- [ ] Switching difficulty, Pokémon form, tab, season, or accordion produces **`0.0px`** shift in sibling columns and headers.
- [ ] Opening/closing modals or search produces **`0.0px`** horizontal page jump (`scrollbar-gutter: stable`) and zero double-blur backdrop flash.

### Gate 2 — Design System Cohesion
- [ ] Zero legacy/outdated components or mixed visual grammars visible anywhere on the screen.
- [ ] Zero raw hardcoded hex colors, font families, or arbitrary magic spacing outside semantic tokens.
- [ ] Zero system emojis in UI chrome; all icons come from one crisp SVG icon family, with zero adjacent double-icons.
- [ ] All interactive controls (`Button`, `Dialog`, `Popover`, `Accordion`, `Tabs`, `Stepper`, `Input`) use the unified primitive foundation.

### Gate 3 — Surface, Color & Dual-Theme Contrast
- [ ] Dark mode sits on deep obsidian neutrals (`#050507`–`#18181b`) with monotone chrome; Light mode renders cleanly on crisp paper (`#f4f3ef`–`#ffffff`).
- [ ] Root canvas background matches page gutter (zero gray/white cutoff flashes during fast scroll).
- [ ] Every text and icon clears WCAG AA (`>= 4.5:1` body, `>= 3:1` large/UI) in **both** themes; zero same-hue-on-same-hue collisions (e.g., green-on-green checks or dark text on dark banners in Light Mode).
- [ ] Zero orphan dividers inside menus or popovers.

### Gate 4 — Typography, Wrapping & Prose Hygiene
- [ ] All card and route headers stay strictly **`1` line** across all widths (shortened at the content layer, not lazily ellipsized).
- [ ] All modal headers stay strictly **`<= 2` lines** (`kicker` + `title`) even on the longest entity/form name at `320px`.
- [ ] Zero single-word orphan wraps on 2-line titles; inseparable semantic pairs (`HA: Ability`, `Hold Item`, `·`-segments) wrap together.
- [ ] Zero 1–3 letter truncated move names, species names, or clipped stat values at any width.
- [ ] Zero internal IDs (`tr_*`, `Zone #*`, `enc_*`), zero meta-layout commentary, and zero redundant narrative repetition.

### Gate 5 — Grid Discipline & Zero Accidental Voids
- [ ] Multi-cell rosters, stats, marts, and modal KV strips use `1px` Swiss hairline grids (`0px` inner radius inside one outer plate)—zero nested rounded corners touching or pinching edges.
- [ ] Zero cavernous empty voids from `justify-content: space-between`, un-hugged stretched cards, or empty half-row grid orphans.
- [ ] Wide/dense maps and heavy trainer/mart lists automatically stack full-width instead of crushing into narrow columns.
- [ ] Outer page margins and alignment match the masthead consistently across every route.

### Gate 6 — Canonical Entity & Badge Unification
- [ ] Types, move categories (`PHY`/`SPC`/`STA`), 4-tier stat bars, and specimen cards use ONE identical grammar across walkthroughs, bosses, mini-bosses, statics, gifts, Pokédex, team planner, damage calc, and modals.
- [ ] Side-by-side cards align at `0.0px` subgrid delta across sprite vs. artwork and Mega vs. base variants.
- [ ] Jump buttons (`Walkthrough →`, `Map Pins →`, `Full Team →`, `Load in Calc →`) share one unified style and behavior across every modal.

### Gate 7 — Navigation, Search & Cross-Device Ergonomics
- [ ] Universal Search sits centered in the desktop masthead and opens as a full-screen `100dvh` touch-native sheet on mobile (`16px` input font, `Cancel` button, auto-blur on scroll).
- [ ] Every destination has **exactly one home** at each breakpoint (zero duplicate links across header, dropdowns, and mobile tab bar).
- [ ] Active highlights reflect the exact open page only (zero false fallback to Guide); re-tapping an active primary tab scrolls to top; logo returns to top.
- [ ] Route-scoped chrome (e.g., Journey bar) appears exclusively on its owning route; every tool/appendix/mobile map is an isolated bespoke route with zero leaking sibling skeletons.
- [ ] Mobile header stays compact (`<= 2` rows), dropdowns clear triggers by `10–12px`, sub-tabs stay 1-line equal-width without touching edges, and touch targets meet `>= 36–44px`.
- [ ] Anchor scroll targets land cleanly `12px` below all fixed/sticky headers with zero overlap and zero colliding nested sticky bars.

### Gate 8 — Tactile Feedback, Completion Joy & Motion
- [ ] Checkboxes are bare/wordless on rows and cards (consistent position) and use the unified action pill on hero spreads/modals, with crisp restrained emerald completion motion (zero scaling, zero screen takeover).
- [ ] Every pressable surface uses the locked in-place press baseline (zero vertical button bouncing, zero full-map SVG color flashes, innermost-target `:has()` hover isolation).
- [ ] Accordions, modals, and sticky title swaps animate smoothly (`140–240ms`), and `@media (prefers-reduced-motion: reduce)` cleanly disables decorative motion.

### Gate 9 — Artwork, Media & Cartography Fidelity
- [ ] All iconic characters, bosses, mini-bosses/guests, rivals, starters, and legendaries display complete, accurate, unclipped artwork (no decapitated heads, no off-by-one wrong sprites, accurate shiny/Mega variants).
- [ ] Pixel sprites and maps render crisp (`image-rendering: pixelated`); zero sprites escape card bounds.
- [ ] World and area maps fit-to-window on open, use edge-to-edge dark stage or blurred bleed, center warp arrows accurately with true travel direction, make 100% of landmarks clickable, pin variant bars in the modal header, and support modifier + mobile secondary access for route gates.

### Gate 10 — Performance & Accessibility
- [ ] Fast scrolling remains fluid with zero blank gaps, zero half-rendered frozen cutoffs, zero scroll-bounce header/footer detachment, and zero main-thread shimmer saturation.
- [ ] Modals open in `< 50ms` (target `< 30ms`); intent-prefetching warms dialogs, milestones, and language packs.
- [ ] Full keyboard operability: Skip link, roving `tabindex` on dense rails, clean `:focus-visible` rings, Escape dismissal/cancellation, and proper focus restoration.

---

## 12. Source Appendix — Distilled Directives From Project History

Every rule in this handbook traces directly to concrete issues caught and directives issued during real-world reviews across the project's history. Keep this institutional memory close so no solved defect ever regresses:

| Theme | Distilled Non-Negotiable Directives (Historical Provenance) |
| --- | --- |
| **Design System & Foundation** | Start everything from `shadcn-svelte` + `shadcn-svelte-extras` and extend outward (`83038e15`, `6a3f8f7b`). Zero hardcoded fonts, colors, or spacing; monotone deep-obsidian dark base with popping semantic colors (`83038e15`). Zero mixed/outdated design systems across screens (`83038e15`). Replace all emojis with custom SVG icons (`90a237c8`, `59a89875`); never place two icons side by side (`6a3f8f7b`). |
| **Editorial Composition & Art** | True 2-page collector's-edition Gym spreads, Route spreads, and Rival/Legendary climaxes using modern CSS (`shape-outside`, `subgrid`, `clip-path`, `@container`, variable serif/sans/mono typography) (`83038e15`). Complete & inclusive artwork for every iconic trainer, guest/cameo (e.g., Dawn, Wattson), Pokémon, and Legendary—never partial coverage (`83038e15`). Mini-bosses use the Gym spread grammar (`83038e15`). Correct sprite indices and guaranteed shiny + Mega shiny parity (`f1001c6a`, `bdd2d4bb`). |
| **Zero-CLS & Spatial Trust** | Loading MUST look identical to loaded—zero SSR-to-hydrated layout jump (`83038e15`, `e9c736f0`, `59a89875`, `6a3f8f7b`). Variant invariance: art vs. sprite or form switches NEVER shift card/header height (`83038e15`, `87cd5fa0`, `bdd2d4bb`). Zero layout shift on accordion toggle, difficulty switch, tab switch, map city click, or patcher verify/build (`83038e15`, `90a237c8`, `2d1fc4a4`, `6a3f8f7b`, `c0506edb`). `scrollbar-gutter: stable` and zero post-scroll anchor jump (`6a3f8f7b`). |
| **Grid, Borders & Anti-Void** | Never allow rounded corners touching edges or touching tabs/skeleton boxes (`83038e15`, `90a237c8`, `a6879a8e`, `78ac4fcc`, `c0506edb`). Eliminate empty voids on boss left columns, short learnsets, odd-count grids, and Credits cards (`83038e15`, `4f8be5bc`, `03ad1c03`, `c0506edb`). Cards hug their content (`03ad1c03`). Equal-height apples-to-apples comparisons (`c0506edb`). Proper outer page padding everywhere (`a39ed829`). |
| **Entity Unification & Parsability** | One unified representation for types, `PHY`/`SPC`/`STA`, Pokémon, trainers, encounters, statics, gifts, events, team planner, and maps across every screen and tool (`83038e15`, `87cd5fa0`, `6a3f8f7b`, `2e54fe3b`). First-look parsability without back-and-forth scrolling (`83038e15`). Static encounters open full trainer-style loadout modals (`2e54fe3b`, `6a3f8f7b`). Unified Jump-To buttons and modal headers everywhere (`a39ed829`, `2d1fc4a4`). Specific deep-links to exact gifts, shops, and battles (`90a237c8`, `7ec6b7ec`). |
| **Typography, Wrapping & Copy** | Design content shorter so card/route headers never wrap (`4262dfdd`, `90a237c8`, `bdd2d4bb`). Modal headers never exceed 2 lines (`90a237c8`). Never strand a single orphan word on 2-line titles (`90a237c8`). Wrap `HA:` + ability name together (`4262dfdd`). Strip redundant intro summaries, meta-layout commentary, and all internal code IDs (`tr_*`, `Zone #*`) (`90a237c8`, `bdd2d4bb`). Plain-language, deeply detailed, understandable methodology with high-signal metrics (`c0506edb`). |
| **Navigation, Header & Search** | Universal Search centered in the desktop header; touch-native full-screen mobile sheet (`83038e15`, `9583ae81`). Remove starter picker from global header (`83038e15`). Every destination has exactly 1 home per breakpoint (`a39ed829`). Compact `<= 2`-row mobile header + non-duplicating bottom tab bar (`cc963c96`, `a39ed829`). Bespoke isolated routes for tools, appendices, and mobile `/map` (`90a237c8`, `a39ed829`, `6a3f8f7b`). Active highlight only for the genuinely open page; re-tap active tab scrolls to top; logo jumps to cover (`a39ed829`, `f8541582`, `90a237c8`). Guide-only Journey track (`c0506edb`). Dropdowns spaced `10–12px` under trigger (`055a3595`, `f1001c6a`). Equal-width 1-line mobile sub-tabs (`a6879a8e`). |
| **Checkboxes, Press & Motion** | Consistent, fun, restrained completion checkboxes across every surface without gimmicky scaling or screen takeover (`83038e15`). Bare wordless checkboxes on rows/cards (`2d1fc4a4`, `29b57af0`). Universal in-place press baseline with zero vertical button hopping and zero full-map SVG flash (`6a3f8f7b`). Smooth accordion, modal, and sticky-title animations with unified modal-to-modal backdrops (`83038e15`, `6a3f8f7b`). Zero header/footer scroll bounce (`4792b69b`, `f1001c6a`). |
| **Cartography & Route Gates** | Fit-to-window maps on open (`6a3f8f7b`), authentic in-game Unova & Johto world maps with blurred-bleed letterboxing, painted route edges, blinking game-accurate cursors, 100% clickable dots, and marked static/legendary encounters (`a39ed829`). Modal interior maps for buildings/Poké Centers/gates with matching route legends (`90a237c8`, `8bd3a5fd`). Centered warp arrows preserving travel direction (`83038e15`, `6a3f8f7b`). Route gates default to next-map jump with modifier + mobile access to gate interior (`83038e15`). Map variant picker inside modal header (`cc963c96`). |
| **Speed, Contrast & A11y** | Wicked-fast viewport-first virtualization with zero blank gaps, zero half-renders, zero gray canvas flashes, and `< 30ms` modal opens (`0b668b38`, `aee2b031`, `3369d29e`, `6a3f8f7b`). Pre-download language packs on dropdown open (`cd257cae`). Automated contrast audit catching green-on-green and theme regressions in CI (`2e54fe3b`). Accessible keyboard Tab order, skip links, roving tabindex, and clean row focus states (`6a3f8f7b`). Modular decomposed engine files + Storybook visual isolation (`83038e15`). |
