/**
 * Structured Credits, Upstream Patch Sources, 3DS Build Dependencies,
 * Recursive Upstream Credits, AI Attributions & Legal Notice for:
 *   - Pokémon Boundless Black 2 Enhanced & Redux (bw2-boundless)
 *   - Native New Nintendo 3DS Builds & CIA Engine (bw2-3ds)
 *   - Interactive Strategy Guide & Client-Side Patcher PWA (web/)
 *
 * Single source of truth rendered by CreditsView.svelte and verified by web/tests/credits.test.ts.
 */

export interface CreditRosterRow {
  label: string;
  names: string;
}

export interface CreditEntry {
  id: string;
  name: string;
  author: string;
  version?: string;
  license?: string;
  role: string;
  details: string;
  url?: string;
  urlLabel?: string;
  secondaryUrl?: string;
  secondaryUrlLabel?: string;
  tags?: Array<string>;
  /** Optional grouped contributor rosters for recursive upstream credits. */
  roster?: Array<CreditRosterRow>;
  /** Span full 2-column width for dense recursive credit cards. */
  wide?: boolean;
}

export interface CreditGroup {
  id: string;
  anchor: string;
  kicker: string;
  title: string;
  /** Compact label for the jump rail. */
  shortTitle: string;
  intro: string;
  iconId: string;
  tone: 'amber' | 'sky' | 'emerald' | 'violet' | 'rose' | 'teal';
  entries: Array<CreditEntry>;
}

export const FAN_PROJECT_NOTICE = {
  headline: 'Unofficial, Non-Commercial Fan Project',
  summary:
    'Pokémon Boundless Black 2 Redux, the companion native New 3DS builds (bw2-3ds), and this Strategy Guide & Client-Side Patcher are independent fan projects created for educational and community enjoyment. They are not affiliated with, endorsed by, sponsored by, or associated with Nintendo, Game Freak, Creatures Inc., or The Pokémon Company.',
  trademarks:
    'Pokémon, Nintendo DS, Nintendo 3DS, and all related game titles, characters, sprites, music, and trademarks are the property of Nintendo, Game Freak, Creatures Inc., and The Pokémon Company.',
  noRoms:
    'Zero proprietary ROMs, save files, or copyrighted game binaries are hosted or distributed by this site or its repositories. Players must supply their own legally dumped copies of Pokémon Black 2 (and optional White 2 / Black); all client-side patching executes locally inside your browser.',
  maintainer: 'William Sedlacek (wSedlacek)',
  repos: [
    {
      label: 'wSedlacek/bw2-boundless',
      url: 'https://github.com/wSedlacek/bw2-boundless',
      note: 'Layer 1 Base Enhanced, Layer 2 Redux & Strategy Guide PWA',
    },
    {
      label: 'wSedlacek/bw2-3ds',
      url: 'https://github.com/wSedlacek/bw2-3ds',
      note: 'Companion Native New Nintendo 3DS Engine & CIA Builder',
    },
  ],
} as const;

export const CREDIT_GROUPS: ReadonlyArray<CreditGroup> = [
  {
    id: 'patches',
    shortTitle: 'Patches',
    anchor: 'credits-patches',
    kicker: 'Layer 1 · ROM Foundation',
    title: 'Upstream Patch Sources',
    intro:
      'Every community ROM patch and feature suite integrated into Boundless Black 2 Enhanced & Redux, pinned and verified by SHA-256 in patches/manifest.json.',
    iconId: 'install',
    tone: 'amber',
    entries: [
      {
        id: 'boundless-black-2',
        name: 'Pokémon Boundless Black 2',
        author: 'magickappy & contributors',
        version: 'v1.1.0',
        role: 'Foundational Base ROM Hack',
        details:
          'The core Gen 5 expansion adding Gens 1–9 Pokémon and Mega Evolutions, the full Johto second region, DexNav, Following Pokémon, modern items/moves/abilities, and Global EXP Share. All upstream sprite, animation, sound, and tool contributors from magickappy’s credits page are also attributed in full below.',
        url: 'https://github.com/magickappy/boundless-black-2',
        urlLabel: 'GitHub',
        secondaryUrl: 'https://magickappy.github.io/boundless-black-2/credits/',
        secondaryUrlLabel: 'Base Credits',
        tags: ['Base Hack', 'Gens 1–9', 'Johto', 'DexNav'],
      },
      {
        id: 'bb2-patch-collection',
        name: 'BB2 Extra Patch Collection',
        author: 'mymicrowaveisdry-web',
        version: 'v1.1.0 r29.1',
        role: 'QoL, Battle Info & Nuzlocke',
        details:
          'Provides Instant UI/text/HP/EXP bars, 2×/3×/5× battle speed, Shiny Sparkle, DexNav touchscreen/ORAS shiny odds/level cap/hunting tools, Battle Info & Battle Bag catch-rate foundations, Static Re-roll, C-Gear Encounter Counter, Shiny Escape confirmation, and the built-in opt-in Nuzlocke Challenge.',
        url: 'https://github.com/mymicrowaveisdry-web/boundless-black2-patch-collection',
        urlLabel: 'GitHub',
        secondaryUrl: 'https://github.com/Skeli789/Complete-Fire-Red-Upgrade',
        secondaryUrlLabel: 'Skeli (CFRU)',
        tags: ['QoL', 'Nuzlocke', 'Battle Info', 'Speed-Up'],
        roster: [
          {
            label: 'Upstream Credits',
            names:
              'magickappy (Boundless Black 2), Skeli (Complete Fire Red Upgrade type icons), Pokémon Showdown (MIT, archived modern moveset reference)',
          },
        ],
      },
      {
        id: 'bb2-definitive-edition',
        name: 'BB2 Definitive Edition',
        author: 'Definitive Edition team',
        version: 'v1.1.0.5 (Moves & TMs)',
        role: '142 New Moves & TM195–199',
        details:
          'Background_Border_33 and rep0mancer supplied 142 modern moves with battle handlers and animations (a/0/6/5), expanded learnset & egg-move baselines, and TM195–TM199 / TML1 (excluding the Pokémon Center stylist and EV/IV editor).',
        url: 'https://github.com/rep0mancer/boundless-black-2-graf-keks-definitive-edition',
        urlLabel: 'GitHub',
        secondaryUrl: 'https://rep0mancer.github.io/boundless-black-2-graf-keks-definitive-edition/',
        secondaryUrlLabel: 'Project Site',
        tags: ['142 Moves', 'Animations', 'TM195–199'],
        roster: [
          {
            label: 'Move & Learnset References',
            names:
              'soupercell & the Radical Red team (4.1 move data), JwowSquared (Radical Red Pokédex), iriv24 (Emerald Imperium), Elite Redux team (ER-nextdex), Buffel Saft (Inclement Emerald), Skeli (Unbound / Dynamic Pokémon Expansion), DS Pokémon Hacking',
          },
          {
            label: 'Showcase & Sprites',
            names:
              'Dazz, Dracon, Kaori, MufasaKong (upstream trainer sheets), Stefie Justprince (Pixelify Sans, SIL OFL)',
          },
        ],
      },
      {
        id: 'bb2-ost-patch',
        name: 'BB2 Complete OST Patch',
        author: 'teezgo',
        version: 'V25',
        role: '54 Custom Battle Themes',
        details:
          'Integrates 54 custom battle themes for trainers, legendaries, mythicals, and PWT bouts via compacted swan_sound_data.sdat, PWT music table (a/2/4/7), AL[4] lookup tables, and OV 36 track selection.',
        url: 'https://github.com/teezgo/Boundless-Black-2-OST-Patch-Trainers-Legendary',
        urlLabel: 'GitHub',
        secondaryUrl: 'https://teezgo.github.io/Boundless-Black-2-OST-Patch-Trainers-Legendary/',
        secondaryUrlLabel: 'OST Gallery',
        tags: ['Audio', 'SDAT', '54 Themes'],
      },
      {
        id: 'overworld-encounters',
        name: 'BB2 Overworld Encounters',
        author: 'r/PkmnBoundlessBlack2',
        version: 'v1.0.9 BPS',
        role: 'Roaming Tall-Grass Overworld Pokémon',
        details:
          'Spawns roaming wild Pokémon sprites in tall grass, relocated and cleanly chained into Extra Collection r29.1’s wild-battle & Nuzlocke hooks with an in-game OVERWORLD ENC. toggle and save-safe transient actor exclusion.',
        tags: ['Overworld', 'Wild Spawns'],
      },
    ],
  },
  {
    id: 'base-recursive',
    shortTitle: 'Base BB2',
    anchor: 'credits-base-upstream',
    kicker: 'Base Hack · Recursive Credits',
    title: 'Base Boundless Black 2 Contributors',
    intro:
      'Boundless Black 2 v1.1.0 stands on years of work by pixel artists, animators, sound designers, and Gen 5 reverse engineers. Reproduced recursively from magickappy’s official Boundless Black 2 credits.',
    iconId: 'ribbon',
    tone: 'teal',
    entries: [
      {
        id: 'bb2-pokemon-sprites',
        name: 'Pokémon Sprites & Icons',
        author: 'Sprite & icon artists',
        role: 'Animated Sprites, Megas & Followers',
        details:
          'Every Gen 6–9 and Mega Pokémon battle sprite, animated rig, box icon, footprint, and overworld follower sprite shipped in base Boundless Black 2 comes from these community sprite projects and pixel artists.',
        url: 'https://magickappy.github.io/boundless-black-2/credits/',
        urlLabel: 'Full Official Credits',
        tags: ['Battle Sprites', 'Z-A Megas', 'Icons', 'Followers'],
        wide: true,
        roster: [
          {
            label: 'Animated Sprites Pack',
            names:
              'Lucidious89, Caruban, Regis, Rod, kayzering, LcorpOfficial  -  built on Golisopod User (Generation 8 Pack) and Luka S.J. (Elite Battle: DX, Gen 1–5 battle sprites)',
          },
          {
            label: '“Sprites Animados” Plugin',
            names:
              'Tenshi of War, DPertierra, Skyflyer, Hellfire_raptor, Antiant, AshnixsLaw, AyanoCloud, Azrita, BR0DE0, Caruban, Creobnil, DanEx, Diegotoon20, dimbly, ekurepu, Ebaru, EricLostie, Falcon7, Federico97_ez, Fleimer_, Franark122k, Hellfire0raptor, HM100, HyperactiveFlummi, iametrine, Involuntary-Twitch, ItsYugen, jinta, justnyxnow, KingOfThe-X-Roads, kiriaura, Legitimate Username, localghost, lucasomi, MallowOut, mangalos810, MCH4R1Z4RD, N-Kin, NoelleMBrooks, Noobiess, Nolo33, OldSoulja, OmegalingYT, PKMarioG, PomPomKing, Poki Papillon, PumpkinPastel, RetroNC, RadicalCharizard, seleccion, SelenaArmorclaw, SkidMarc25, Snivy101, Sopita_Yorita, SoulWardenInfinity, TheAetherPlayer, TheCynicalPoet, Typhlito, uppababy',
          },
          {
            label: 'Gen 6–9 Battle Sprites',
            names:
              'Smogon X/Y, Sun/Moon, Sword/Shield & Scarlet/Violet Sprite Project contributors; Gen 9 battle sprites by KingOfThe-X-Roads, Mak, Caruban, jinxed, leParagon, Sopita_Yorita, Azria, Mashirosakura, JordanosArt, Abnayami, OldSoulja, Katten, Divaruta 666, Clara, Skyflyer, AshnixsLaw, ace_stryfe',
          },
          {
            label: 'Z-A Megas & Icons',
            names:
              'Caruban, ace_stryfe, KingOfThe-X-Roads, camiloveso, Mak, luis779, Rauru (Pepsiman), Batin, ezerart, Alfpixel, SrGio, Alaguesia, harveydentmd, Marin, MapleBranchWing, Larry Turbo, leParagon, magnusbanette, StarrWolf, LuigiTKO, JordanosArt, DS Styled Gen 7+ Repository contributors, Pokémon Shattered Light Team, Golisopod User, UberDunsparce',
          },
          {
            label: 'Footprints & Followers',
            names:
              'Footprints: Caruban, komeiji514, pokeemerald-expansion contributors · Followers: Golisopod User, Nononever, Help-14, zingzags, Rayd12smitty, Venom12, mej71, PurpleZaffre, Akizakura16, Thundaga, Armin, Maruno',
          },
        ],
      },
      {
        id: 'bb2-trainer-art',
        name: 'Trainers, UI & Tilesets',
        author: 'Gen 5 community artists',
        role: 'Trainers, Item Icons & Fonts',
        details:
          'Custom trainer battle/overworld/back sprites, modern item icons, Fairy-type graphics, Xtransceiver art, map tilesets, and logo typography credited by Boundless Black 2.',
        tags: ['Trainers', 'Item Icons', 'Tilesets', 'SIL OFL'],
        roster: [
          {
            label: 'Trainer Sprites',
            names:
              'Zender1752, TobalCR, KyleDove, Beliot419, Brumirage, tebited15, ZacWeavile, rocklicker42, kemikaruow, Arkeweditor, Lichenprincess, pocketmonster98, X-5-4-5-2, crolite55, DiegoWT, mid117, Gnomowladny, hyo-oppa, Horo, Poffin Case, Selena, Wolfang62, BagBoy (Red), Pokémon Showdown',
          },
          {
            label: 'UI, Icons & Fonts',
            names:
              'Lucidious89 (Deluxe Battle Kit Mega animation), BluRosie & hg-engine contributors (item icons), msikma (PokeSprite item icons), lichenprincess / Caruban / jinxed (Gen 9 Pack Teal Mask & Fresh Start Mochi), pokeemerald-expansion contributors (Mirror Herb), MeroMero / BluRose / PlatinumMaster / White2Upgrade contributors (Fairy graphics), NATANIEL_SAMA & baronessfaron (PMD SpriteCollab Solgaleo/Lunala), redblueyellow (N Xtransceiver portrait), sauceyaTTa (map tilesets), The Michroma Project Authors (Michroma font, SIL OFL)',
          },
        ],
      },
      {
        id: 'bb2-animations-sound-code',
        name: 'Animations, Audio & Tools',
        author: 'Artists & reverse engineers',
        role: 'Animations, SFX & Hacking Tools',
        details:
          'Battle animation projects, sound effect libraries, symbol maps, map editors, and reverse-engineering frameworks credited in base Boundless Black 2.',
        tags: ['Move Animations', 'Audio SFX', 'Gen 5 Tools'],
        roster: [
          {
            label: 'Move Animations',
            names:
              'Gen 9 Animation Project: KRLW890 & Nut0066 (leads), Toxillian, QuahogTheCreator, Lcorp, Shashu-Greninja · Gen 8 Animation Project: StCooler (lead), DarrylBD99, WolfPP, ardicoozer, riddlemeree, Drake Baku · The Pokémon Reborn team',
          },
          {
            label: 'Sound & Cries',
            names:
              'BellBlitzKing (Pokémon Sound Effects Pack: Gen 1–7), PokéAPI (Pokémon cries & data), PRSFX (Mega Evolution sound)',
          },
          {
            label: 'Gen 5 Tools',
            names:
              'BluRosie & hg-engine contributors, White2Upgrade, swan, PW2Code, fuddlesworth (pokebw2), pret (pokeheartgold & pokeplatinum), Pokémon Showdown, Trifindo / AdAstra / Trinsic64 (DS Map Studio), Marc Robledo (Rom Patcher JS)',
          },
        ],
      },
    ],
  },
  {
    id: 'engine-3ds',
    shortTitle: '3DS Builds',
    anchor: 'credits-3ds',
    kicker: 'Native Hardware · bw2-3ds',
    title: 'Native New 3DS Builds',
    intro:
      'Every native New 3DS engine layer, decompilation upstream, CIA/3D-banner builder, upscaler, embedded C library, and recursive dependency powering standalone Pokémon Black 2, White 2, and Boundless Black 2 Redux 3DS builds (bw2-3ds, GPL-3.0).',
    iconId: 'gamepad',
    tone: 'sky',
    entries: [
      {
        id: 'bw2-3ds-project',
        name: 'bw2-3ds',
        author: 'William Sedlacek (wSedlacek)',
        license: 'GPL-3.0',
        role: 'Native New 3DS Engine',
        details:
          'Integrates the 4-core resident PICA200 display pipeline, 320×192→400×240 widescreen, 480×800 supersampling, HD filter_2d/filter_3d, animated 3D Kyurem HOME Menu banners, 60 FPS HD intro FMVs, C-Gear LiveSync, and the isolated compat/boundless-b2 runtime for Boundless Black 2 Enhanced & Redux.',
        url: 'https://github.com/wSedlacek/bw2-3ds',
        urlLabel: 'GitHub',
        tags: ['New 3DS', 'PICA200', 'CIA / 3DSX', 'LiveSync'],
      },
      {
        id: 'pokebw2',
        name: 'pokebw2 & Its Upstreams',
        author: 'fuddlesworth & Contributors',
        license: 'GPL-3.0',
        role: 'Matching BW2 Decompilation',
        details:
          'Fetched at build time to compile native ARM11 3DS binaries for Black 2, White 2, and Boundless Black 2. Built on an extensive community decompilation ecosystem.',
        url: 'https://github.com/fuddlesworth/pokebw2',
        urlLabel: 'GitHub',
        secondaryUrl: 'https://github.com/ds-pokemon-hacking/swan',
        secondaryUrlLabel: 'swan',
        tags: ['Decompilation', 'GPL-3.0', 'Gen 5'],
        roster: [
          {
            label: 'Names & Decomp References',
            names:
              'DS Pokémon Hacking (swan symbol/type/field names), pret (pokeplatinum, pokeheartgold, pokediamond, pokeemerald), ntrtwl (NitroSDK & NitroSystem reconstructions), Project-Holon (aletheia Black 1 decomp SDK object map)',
          },
          {
            label: 'Decomp Tools & Converters',
            names:
              'AetiasHax (ds-decomp, ds-rom, decomp.aetias.com MWCC packages), encounter (objdiff, sjiswrap), decompals (wibo), simonlindholm (decomp-permuter), scurest (Apicula), ByteMatch, Michael Neuberger (nitro_cells.py from DeltaDX117/pokegrey), bjayers (Paper White 2 model/texture tools), rh-hideout (pokeemerald-expansion layout)',
          },
        ],
      },
      {
        id: 'ezequiel-bw2-3ds',
        name: 'Black-And-White-2-3DS',
        author: 'Ezequiel Luppino',
        version: 'v0.7.0',
        license: 'GPL-3.0',
        role: 'NitroSDK Layer & CIA Builder',
        details:
          'Starting codebase for the 3DS NitroSDK hardware abstraction layer (3ds_port/nitro, including ntrtwl’s ARM7 sound driver), game pipeline, data pack reader, 3D banner pipeline, and CIA packaging builder.',
        url: 'https://github.com/EzequielLuppino/Black-And-White-2-3DS',
        urlLabel: 'GitHub',
        tags: ['GPL-3.0', 'NitroSDK', '3DS HAL', 'ARM7 Sound'],
        roster: [
          {
            label: 'Upstream Credits',
            names:
              'fuddlesworth (pokebw2), GabeSud0 (pokeplatinum-3ds), pret, ntrtwl (NitroSDK ARM7 sound driver), devkitPro, Zenju (xBRZ), Sean Barrett (stb_image), Kaeru WFC (default community WFC DNS)',
          },
        ],
      },
      {
        id: 'pokeplatinum-3ds',
        name: 'pokeplatinum-3ds',
        author: 'GabeSud0',
        license: 'GPL-3.0',
        role: 'PICA200 Display & 3D Banner',
        details:
          'Source of the resident GPU-composed PICA200 3D/2D display backend, PICA shaders, speed module, animated 3D HOME Menu banner workflow, and overall 3DS port architecture. Inspired by ZallaxDev’s pokeemerald-3Ds-dualscreen.',
        url: 'https://github.com/GabeSud0/pokeplatinum-3ds',
        urlLabel: 'GitHub',
        secondaryUrl: 'https://github.com/ZallaxDev/pokeemerald-3Ds-dualscreen',
        secondaryUrlLabel: 'pokeemerald-3Ds',
        tags: ['GPL-3.0', 'PICA200', 'Compositor'],
        roster: [
          {
            label: 'Upstream Credits',
            names:
              'pret (pokeplatinum & pokeheartgold), ZallaxDev (pokeemerald-3Ds-dualscreen), Zenju (xBRZ via HqMAME/PPSSPP), skyfloogle (pycgfx), daaaaavia (CBC-for-YANBF), scurest (Apicula), S. Christian Collins (GeneralUser GS SoundFont in upstream Platinum chime)',
          },
        ],
      },
      {
        id: 'unowncollectables-3ds',
        name: 'BW2 & HGSS New 3DS Ports',
        author: 'unowncollectables',
        license: 'GPL-3.0',
        role: 'Save, Fog & Audio Reference',
        details:
          'Referenced for save-field alignment, map-load caching, DS fog rendering, logging, and multi-core New 3DS threading patterns (across Pokemon-Black2-White2-New3ds, Pokemon-HeartGold-SoulSilver-New3ds, and 3ds-platinum).',
        url: 'https://github.com/unowncollectables/Pokemon-Black2-White2-New3ds',
        urlLabel: 'BW2 New 3DS',
        secondaryUrl: 'https://github.com/unowncollectables/Pokemon-HeartGold-SoulSilver-New3ds',
        secondaryUrlLabel: 'HGSS New 3DS',
        tags: ['Save ABI', 'Threading', 'Fog'],
        roster: [
          {
            label: 'Recursive Technical References',
            names:
              'pokebw2, pret/pokediamond (ARM7 SND decomp), ntrtwl/NitroSDK, Martin Korth (GBATEK DS Sound docs), fincs (FeOS Sound System / FSS), CyberBotX (in_xsf), DeSmuME (GPL-2.0+ BIOS pitch reference), libctru (soc:U IPC)',
          },
        ],
      },
      {
        id: 'frigate',
        name: 'Frigate',
        author: 'CallanCampos',
        license: 'GPL-3.0',
        role: 'SDK Audit & Save Validation',
        details:
          'Provided the audit map of Black 2’s hardware-facing SDK files along with replay/oracle tooling and save-integrity validation techniques.',
        url: 'https://github.com/CallanCampos/Frigate',
        urlLabel: 'GitHub',
        tags: ['SDK Audit', 'Validation'],
      },
      {
        id: '3ds-cia-banners-toolchain',
        name: '3DS CIA Toolchain',
        author: 'devkitPro & 3DSGuy',
        license: 'Zlib / MIT / OFL',
        role: 'Compiler, CIA & 3D Banners',
        details:
          'Everything that compiles, packages, and gives standalone 3DS CIA builds their HOME Menu icon, chime, and rotating 3D Kyurem banner directly from the user’s ROM.',
        url: 'https://devkitpro.org/',
        urlLabel: 'devkitPro',
        secondaryUrl: 'https://github.com/3DSGuy/Project_CTR',
        secondaryUrlLabel: 'Project_CTR',
        tags: ['devkitARM', 'makerom', 'bannertool', 'pycgfx'],
        roster: [
          {
            label: '3DS SDK & Homebrew Runtime',
            names:
              'devkitPro (devkitARM, libctru [zlib], citro3d [zlib], 3dstools, general-tools), Luma3DS Team (custom firmware & chainloader), Steveice10 (FBI CIA installer)',
          },
          {
            label: 'CIA & 3D Banner Tools',
            names:
              '3DSGuy (Project_CTR / makerom v0.18.4, MIT + mbedtls [Apache-2.0], libyaml [MIT], blz [GPL]), diasurgical & Steveice10 / carstene1ns (bannertool 1.2.0, MIT), Floogle / skyfloogle (pycgfx, MIT), daaaaavia (CBC-for-YANBF, MIT HOME Menu CGFX fixes), scurest (Apicula, 0BSD NSBMD/NSBCA format docs), Black Ops One font (SIL OFL fallback generator)',
          },
        ],
      },
      {
        id: '3ds-embedded-libs-relay',
        name: 'Graphics & Relay',
        author: 'Zenju & Sean Barrett',
        license: 'GPL / MIT / PD',
        role: 'Upscaling, FMVs & Cloud Relay',
        details:
          'Embedded C graphics/video decoders powering the 3DS HD presentation pipeline plus the Rust/WebAssembly crates behind the optional pokebw-linkroom-relay WebSocket room service.',
        url: 'https://github.com/nothings/stb',
        urlLabel: 'stb_image',
        secondaryUrl: 'https://github.com/phoboslab/pl_mpeg',
        secondaryUrlLabel: 'pl_mpeg',
        tags: ['xBRZ', 'stb_image', 'pl_mpeg', 'Rust WASM'],
        roster: [
          {
            label: 'Embedded C Rendering & Media',
            names:
              'Zenju (xBRZ 2× pixel scaler, GPL-3.0 via HqMAME/PPSSPP), Sean Barrett (stb_image.h v2.30, Public Domain / MIT), Dominic Szablewski (pl_mpeg.h, MIT MPEG-1/MP2 decoder), Timothy Lottes (FXAA technique) & Catmull-Rom bicubic filtering',
          },
          {
            label: 'LiveSync Relay Crates',
            names: 'Cloudflare workers-rs (worker), serde, serde_json, p256, sha2, base64, getrandom, rand_core',
          },
        ],
      },
    ],
  },
  {
    id: 'research',
    shortTitle: 'Research',
    anchor: 'credits-research',
    kicker: 'Layer 2 · Redux Doctrine',
    title: 'Research & Inspiration',
    intro:
      'We compared trainer teams, wild encounters and move availability across ROM hacks, then read creator notes to understand the choices behind them. These projects informed the 13 laws of Redux. Their ROM code, scripts and assets stay with their authors.',
    iconId: 'book',
    tone: 'emerald',
    entries: [
      {
        id: 'pokemon-legacy',
        name: 'Pokémon Legacy Series',
        author: 'SmithPlays & cRz-Shadows',
        role: 'Design Philosophy & Pacing Inspiration',
        details:
          'Yellow / Crystal / Emerald / X & Y / Stadium Legacy taught anti-Kaizo fairness, learnset-first viability, purposeful trades, cheap Repels, pedagogical early gyms, and a self-contained in-game Strategy Pokédex. Adapted into Johto dynamic gym scaling, Law 2 curriculum briefings, and the in-game Strategy Pokédex tabs.',
        url: 'https://github.com/cRz-Shadows/Pokemon_Emerald_Legacy',
        urlLabel: 'Emerald Legacy',
        secondaryUrl: 'https://github.com/cRz-Shadows/Pokemon_Crystal_Legacy',
        secondaryUrlLabel: 'Crystal Legacy',
        tags: ['Legacy Philosophy', 'Johto Curve', 'Utility Dex'],
      },
      {
        id: 'drayano-aphexcubed',
        name: 'Drayano’s Redux Hacks',
        author: 'Drayano & AphexCubed',
        role: 'Gen 5 Benchmark & Difficulty Structure',
        details:
          'Blaze Black 2 / Volt White 2 Redux, Renegade Platinum, Sacred Gold / Storm Silver, and related titles benchmarked B2W2 encounter variety, Easy/Normal/Challenge structure, ace spotlighting, and modernizing neglected lines. Adapted into Law 1c/12 difficulty tiers, Edge EXP caps, Forced Set + no bag items on Normal/Challenge, and Signature Pokémon elevation rules.',
        url: 'https://drive.google.com/drive/folders/1xGtMbYtM2JIsTGg9PeRBvr5NBghBUqJ5',
        urlLabel: 'BB2 / VW2 Redux',
        secondaryUrl: 'https://www.pokecommunity.com/threads/290429/',
        secondaryUrlLabel: 'Original BB2 / VW2',
        tags: ['Gen 5 Benchmark', 'Difficulty Tiers', 'Ace Design'],
      },
      {
        id: 'cascade-white-2',
        name: 'Cascade White 2',
        author: 'Trusty Peaches & team',
        role: 'Tactical Team Design & Policy Research',
        details:
          'Studied as same-engine (B2W2) research for curated synergistic gyms/bosses, held-item discipline, trainer-class fingerprints, TM overhaul lessons (replace filler with real tools without gutting Protect/U-turn), Battle Scan clarity, doubles ally-synergy design, and ability-modernization ideas. Informed Redux team engines, Law 2/4/8/11 doctrine, Boundless AI policy goals (hazard-aware switching, absorber penalties, difficulty-gated knowledge), and Redux-only ability rules (Iron Fist 1.3×, Regenerator 1/4, pinch boosts, Heatproof burn immunity, Rivalry, Truant, metals, Pickup, Run Away, Harvest). Tracked builds do not ship Cascade scripts, models, or assets.',
        url: 'https://drive.google.com/drive/folders/1CTip_CtDnC70qqGL6Q1F-or6sohbg7kk',
        urlLabel: 'Cascade White 2',
        secondaryUrl: 'https://discord.gg/5fcymZt9',
        secondaryUrlLabel: 'Cascade Discord',
        tags: ['Team Synergy', 'AI Policy Research', 'Ability Research', 'Battle Scan'],
        wide: true,
        roster: [
          {
            label: 'Design lessons adapted',
            names:
              'Milestone battles as readable tactical exams; utility/field leads; coverage that punishes mono-type sweeps; Unova ace continuity; route trainer-class identity; doubles spread+absorber / Weakness Policy / Gastro Acid ally support patterns',
          },
          {
            label: 'Engine features inspired (Boundless-owned)',
            names:
              'Battle Scan opponent inspection; Boundless enemy AI policy hooks on native scripts; Redux-only ability modernization with Boundless tuning ratios',
          },
        ],
      },
      {
        id: 'buffel-saft',
        name: 'Buffel Saft Hacks',
        author: 'Buffel Saft',
        role: 'Systematic Balance & Field Leads',
        details:
          'Inclement Emerald, Eternal X, and Photonic Sun demonstrated systematic Gen 1–7 buffs, dedicated utility/field leads, and transparent tactical depth. Adapted into Redux species/move kit cohesion, weather/terrain lead design, and coverage that answers mono-type snowballing.',
        url: 'https://github.com/BuffelSaft/pokeemerald',
        urlLabel: 'Inclement Emerald',
        tags: ['Field Leads', 'Move/Ability Buffs'],
      },
      {
        id: 'heartfelt-gold',
        name: 'Heartfelt Gold',
        author: 'Trinsic64',
        version: 'v1.0.15',
        role: 'Level caps and evolution timing',
        details:
          'The Heartfelt Gold guide documents when players can find Starly and Staraptite, when Staravia evolves and when the level cap rises. That example helped us check when a Redux player can actually use a discovery. We now compare encounter locations, evolution requirements, moves and items before each major fight.',
        url: 'https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/README.md',
        urlLabel: 'Heartfelt Gold guides',
        secondaryUrl:
          'https://github.com/wSedlacek/bw2-boundless/blob/main/docs/legacy_research/PREP_WINDOW_LEARNINGS.md',
        secondaryUrlLabel: 'Preparation research',
        tags: ['Evolution timing', 'Mega Stones', 'Level caps'],
      },
      {
        id: 'unbound-field-guide',
        name: 'Pokémon Unbound',
        author: 'Skeli & community authors',
        version: 'v2.1.1.1',
        role: 'Battle conditions and difficulty modes',
        details:
          'Skeli’s battles prompted us to ask whether a familiar counter still works under a special field effect. We compared team variants using the community trainer and location workbooks collected by jimineybillybob1 in the Pokémon Unbound Field Guide, alongside the Dynamic Pokémon Expansion and Complete FireRed Upgrade data.',
        url: 'https://github.com/jimineybillybob1/pokemon-unbound-field-guide',
        urlLabel: 'Unbound Field Guide',
        secondaryUrl:
          'https://github.com/wSedlacek/bw2-boundless/blob/main/docs/legacy_research/UNBOUND_HEARTFELT_STATS.md',
        secondaryUrlLabel: 'Comparison and limitations',
        tags: ['Field effects', 'Trainer teams', 'Difficulty'],
      },
      {
        id: 'community-romhacks',
        name: 'Reference Hacks',
        author: 'soupercell & dekzeh',
        role: 'Cross-Generation Comparative Analysis',
        details:
          'Radical Red 4.1 (soupercell & JwowSquared): Gen 1–9 kit buffs, signature co-ownership precedent, boss synergy. Run & Bun (dekzeh): pivot/bait Challenge composition. Emerald Imperium, Elite Redux, Sterling Silver, Luminescent Platinum, Vintage White+, Emerald Kaizo: difficulty anatomy, ecology ceilings, and unfair-vs-fair matrices. Adapted into Laws 3/4/8/9/11, signature move/ability registries, lean marts, and facility sanitization.',
        url: 'https://github.com/JwowSquared/Radical-Red-Pokedex',
        urlLabel: 'Radical Red Dex',
        secondaryUrl: 'https://github.com/Skeli789/Dynamic-Pokemon-Expansion',
        secondaryUrlLabel: 'Dynamic Expansion',
        tags: ['Move Balance', 'Boss Synergy', 'Difficulty Anatomy'],
        wide: true,
      },
      {
        id: 'competitive-docs',
        name: 'Research Communities',
        author: 'Showdown & Smogon',
        license: 'MIT / Docs',
        role: 'Move Data & Gen 5 Docs',
        details:
          'Pokémon Showdown (MIT), Smogon University, projectpokemon/champout, and data.pkmn.cc supplied the Pokémon Champions (2026) move & competitive baseline (100% Champions move sync in Redux). DS Pokémon Hacking documented B2W2 NARC, sprite, and script formats used throughout the build and research pipeline.',
        url: 'https://github.com/smogon/pokemon-showdown',
        urlLabel: 'Pokémon Showdown',
        secondaryUrl: 'https://ds-pokemon-hacking.github.io/',
        secondaryUrlLabel: 'DS Hacking Docs',
        tags: ['Champions 2026', 'Gen 5 Specs'],
      },
    ],
  },
  {
    id: 'tooling',
    shortTitle: 'Guide & Tools',
    anchor: 'credits-tooling',
    kicker: 'Strategy Guide, LiveSync & Stack',
    title: 'Guide Inspiration & Tooling',
    intro:
      'B4Ya’s community guide (https://b4yaa.github.io/boundless-black-2/), Trainer Profile documentation (https://b4yaa.github.io/boundless-black-2/docs/profile/) and BB2-LiveSync (https://github.com/B4Yaa/BB2-LiveSync) shaped the companion. The tools below help us build, translate and test it.',
    iconId: 'gear',
    tone: 'violet',
    entries: [
      {
        id: 'b4ya-community-guide',
        name: 'B4Ya Community Guide',
        author: 'B4Ya & contributors',
        role: 'Trainer Profile docs · Content & Features',
        details:
          'Explicit credit: https://b4yaa.github.io/boundless-black-2/docs/profile/  -  B4Ya’s Boundless Black 2 Community Guide Trainer Profile & Progress Tracker page, multilingual community wiki (https://b4yaa.github.io/boundless-black-2/), and Android/iOS docs apps inspired and informed this guide’s Trainer Profile & save-flag tracking (16-badge shelf, automatic trainer & item detection, Hall of Fame rematch & Icirrus Shadow Triad checks, story objectives, Living Dex PC box organizer), Zone Explorer / interactive World Map, Damage Calculator, Move Tutors, Shiny Rates & Shiny Hunt counter, OBS streamer overlay, ROM-backed reference catalogs, and 5-language support (EN/FR/IT/ES/JA).',
        url: 'https://b4yaa.github.io/boundless-black-2/docs/profile/',
        urlLabel: 'Profile docs (b4yaa.github.io)',
        secondaryUrl: 'https://b4yaa.github.io/boundless-black-2/',
        secondaryUrlLabel: 'Community guide site',
        tags: ['Trainer Profile', 'Community Guide', 'Living Dex', 'OBS Overlay', '5 Languages'],
        wide: true,
        roster: [
          {
            label: 'Guide & Translations',
            names:
              'B4Ya (community wiki at b4yaa.github.io/boundless-black-2/, Trainer Profile docs at b4yaa.github.io/boundless-black-2/docs/profile/, Android/iOS apps, FR/ES translation & adaptation with ChatGPT assistance), Low Priority (ROM data extraction, catalog comparisons, Damage Calculator & Gen 5 switch-in AI, IT translation & integration), Dowflamingow (interactive Unova/Johto map, Team tab, OBS overlay), めたもん / metamon (@976wp, JA translation & adaptation)',
          },
          {
            label: 'Upstream Save & Docs Refs',
            names:
              'magickappy (original Boundless Black 2 documentation), Landeel (BB2-Standalone-Save-Editor  -  1 MiB save layout & CRC integrity reference for Living Dex box sorting)',
          },
        ],
      },
      {
        id: 'b4ya-livesync-tech',
        name: 'BB2 Live Sync Tech',
        author: 'B4Ya & contributors',
        role: 'C-Gear Auto-Sync · Live Sync stack',
        details:
          'Explicit credit for Live Sync technology: https://b4yaa.github.io/boundless-black-2/ and https://github.com/B4Yaa/BB2-LiveSync  -  B4Ya’s community Boundless Black 2 site and BB2-LiveSync companion (melonDS & DeSmuME memory sync, C-Gear / Wi-Fi Auto-Sync, QR connect) inspired and informed this guide’s 3DS LiveSync & local save import stack, party/PC auto-follow, and Live Sync UX.',
        url: 'https://b4yaa.github.io/boundless-black-2/',
        urlLabel: 'b4yaa.github.io/boundless-black-2',
        secondaryUrl: 'https://github.com/B4Yaa/BB2-LiveSync',
        secondaryUrlLabel: 'BB2-LiveSync repo',
        tags: ['Live Sync', 'Auto-Sync', 'C-Gear', 'BB2-LiveSync', 'QR Connect'],
        wide: true,
        roster: [
          {
            label: 'Live Sync Tech',
            names:
              'B4Ya (BB2-LiveSync / Auto-Sync companion, C-Gear Wi-Fi sync design, community guide Live Sync docs at b4yaa.github.io/boundless-black-2/), Low Priority (ROM data & catalog support feeding Live Sync surfaces), Dowflamingow (Team tab & OBS overlay tied to synced playthroughs)',
          },
        ],
      },
      {
        id: 'rom-toolchain',
        name: 'Build Toolchain',
        author: 'LLVM, xdelta3 & ndspy',
        license: 'Apache / GPL / MIT',
        role: 'ARM9 Builds, Diffing & NARCs',
        details:
          'Clang/lld (armv5te-none-eabi) compiles all modular ARM9 C payloads; xdelta3 generates RFC 3284 VCDIFF patches (including chunked browser CIA/ROM patches); ndspy handles NDS ROM/NARC/NitroFS packing; Capstone disassembles ARM/Thumb verification checks; Pillow renders sprites and 3D map atlases.',
        url: 'https://github.com/RoadrunnerWMC/ndspy',
        urlLabel: 'ndspy',
        secondaryUrl: 'https://github.com/jmacd/xdelta',
        secondaryUrlLabel: 'xdelta3',
        tags: ['LLVM', 'xdelta3', 'ndspy', 'Capstone', 'Pillow'],
      },
      {
        id: 'emulators',
        name: 'Emulators',
        author: 'Arisotura & JesseTG',
        license: 'GPL-3.0',
        role: 'Headless NDS & 3DS Regression Testing',
        details:
          'libretro melonDS DS powers our headless NDS smoke suite and parallel Battle Lab (live BattleMon RAM verification), while Azahar powers headless New 3DS replay verification and NDS-vs-3DS parity contact sheets.',
        url: 'https://melonds.kuribo64.net/',
        urlLabel: 'melonDS',
        secondaryUrl: 'https://azahar-emu.org/',
        secondaryUrlLabel: 'Azahar',
        tags: ['melonDS DS', 'libretro', 'Azahar'],
      },
      {
        id: 'web-pwa-stack',
        name: 'Web Stack',
        author: 'Svelte, Vite & Bun',
        license: 'MIT / Apache',
        role: 'Guide, Patcher & LiveSync',
        details:
          'This offline-capable Strategy Guide, interactive 3D Map Atlas, 1,372-entry Pokédex, Save Inspector, and streaming Web Worker VCDIFF Patcher are built with Svelte 5, Vite, TypeScript, and Bun. jsQR (Cosmo Wolfe, Apache-2.0) decodes 3DS C-Gear LiveSync QR codes locally on-device.',
        url: 'https://svelte.dev/',
        urlLabel: 'Svelte 5',
        secondaryUrl: 'https://github.com/cozmo/jsQR',
        secondaryUrlLabel: 'jsQR',
        tags: ['Svelte 5', 'Vite', 'TypeScript', 'Bun', 'jsQR'],
      },
      {
        id: 'guide-interface',
        name: 'Guide Interface',
        author: 'Open-source contributors',
        role: 'Navigation, maps and trainer tools',
        details:
          'sv-router gives guide pages shareable addresses. TanStack Table and Virtual help display large reference lists. Bits UI supplies accessible controls, Tailwind CSS styles the guide, and Iconify supplies the Lucide icons. Effect and TanStack Query help manage asynchronous work and data loading.',
        url: 'https://github.com/wSedlacek/bw2-boundless/blob/main/web/package.json',
        urlLabel: 'Guide dependencies',
        secondaryUrl: 'https://github.com/wSedlacek/bw2-boundless/pull/90',
        secondaryUrlLabel: 'Guide and patcher update',
        tags: ['Svelte', 'TanStack', 'Bits UI', 'Lucide', 'Tailwind CSS'],
      },
      {
        id: 'guide-testing',
        name: 'Guide Testing',
        author: 'VoidZero, Vitest & Microsoft',
        role: 'Builds, benchmarks and browser checks',
        details:
          'Vite+ runs the guide build and code checks. Vitest benchmarks search, rendering, save processing and patching. Playwright drives browser checks for navigation, contrast and layout at different screen sizes.',
        url: 'https://github.com/wSedlacek/bw2-boundless/blob/main/web/BENCHMARKS.md',
        urlLabel: 'Guide benchmarks',
        secondaryUrl: 'https://github.com/wSedlacek/bw2-boundless/blob/main/web/scripts/contrast-audit.ts',
        secondaryUrlLabel: 'Contrast checks',
        tags: ['Vite+', 'Vitest', 'Playwright'],
      },
      {
        id: 'hosting-infra',
        name: 'Hosting',
        author: 'GitHub & Cloudflare',
        role: 'PWA Hosting & LiveSync Relay',
        details:
          'GitHub Pages serves this static Strategy Guide & PWA at boundless.pokebw.dev; Cloudflare Workers hosts the optional ephemeral LiveSync Cloud Mirror relay for 3DS save-state synchronization when direct LAN TLS is unavailable.',
        url: 'https://pages.github.com/',
        urlLabel: 'GitHub Pages',
        secondaryUrl: 'https://workers.cloudflare.com/',
        secondaryUrlLabel: 'Cloudflare Workers',
        tags: ['Static PWA', 'LiveSync Relay'],
      },
    ],
  },
  {
    id: 'ai',
    shortTitle: 'AI',
    anchor: 'credits-ai',
    kicker: 'Development Transparency',
    title: 'AI Attributions',
    intro:
      'William Sedlacek directed the project and made the final balance decisions. Across 50+ rounds of feedback, GPT-6.1 Sol, GPT-6.3 Astra, Claude and Gemini helped challenge assumptions about what players could catch, afford and use before each battle. The in-game trainer AI runs native battle scripts and scoring rules.',
    iconId: 'sparkle',
    tone: 'rose',
    entries: [
      {
        id: 'ai-claude',
        name: 'Claude Opus 5.5',
        author: 'Anthropic',
        role: 'ARM9 C & 3DS Porting',
        details:
          'Assisted with modular ARM9/overlay C implementations (In-Game Strategy Pokédex, Native DexNav, Battle Info HUD, Quick Throw Poké Ball, Fake RTC, Themes, Bag Auto-Sort, Capture Swap), native 3DS engine porting in bw2-3ds, Redux 13-Law validation scripts, and Strategy Guide architecture.',
        url: 'https://www.anthropic.com/claude',
        urlLabel: 'Anthropic Claude',
        tags: ['Anthropic', 'Claude Opus 5.5', 'C / ARM9', '3DS'],
      },
      {
        id: 'ai-openai',
        name: 'GPT-6.1 Sol',
        author: 'OpenAI',
        role: 'Balance & Parity Audits',
        details:
          'Conducted deep multi-pass technical and balance audits across Layer 2 Redux (ecology, bio/anatomy learnsets, Johto DAG progression, Mega reward loops, Battle Subway/PWT sanitization, and Trainer 3-tier parity) as well as bw2-3ds save-ABI and DS-vs-3DS parity reviews.',
        url: 'https://openai.com/',
        urlLabel: 'OpenAI',
        tags: ['OpenAI', 'GPT-6.1 Sol', 'Audits', 'Verification'],
      },
      {
        id: 'ai-astra',
        name: 'GPT-6.3 Astra',
        author: 'OpenAI',
        role: 'Redux balance, trainer AI and guide development',
        details:
          'Assisted with encounter and reward tuning, checks for accessible counters, and trainer decisions about setup, switching and partner safety. Guide work included interior maps, LiveSync battle controls, the patcher, localization checks and the Redux Methodology charts.',
        url: 'https://github.com/wSedlacek/bw2-boundless/pull/88',
        urlLabel: 'Balance and preparation',
        secondaryUrl: 'https://github.com/wSedlacek/bw2-boundless/pull/89',
        secondaryUrlLabel: 'Trainer battle decisions',
        tags: ['Codex', 'Battle AI', 'Redux Methodology'],
      },
      {
        id: 'guide-localization',
        name: 'Guide Translation',
        author: 'PokéAPI, Qwen, OpenAI, Apple',
        role: 'French, Italian, Spanish and Japanese',
        details:
          'The guide uses PokéAPI terminology, existing translations and recurring text templates. Local Qwen3 models and GPT-6.3 Astra helped draft translations. Apple Foundation Models reviewed batches of guide text. Automated checks protect numbers and game terms. Some translations still await bilingual review.',
        url: 'https://github.com/PokeAPI/pokeapi/tree/master/data/v2/csv',
        urlLabel: 'PokéAPI terminology',
        secondaryUrl: 'https://github.com/wSedlacek/bw2-boundless/blob/main/web/i18n/README.md',
        secondaryUrlLabel: 'Translation and review process',
        tags: ['Qwen3', 'Apple Foundation Models', 'Localization'],
      },
      {
        id: 'ai-gemini',
        name: 'Gemini 4 Neon',
        author: 'Google DeepMind',
        role: 'Guide UI & UX',
        details:
          'Assisted with Strategy Guide PWA interface design, responsive layout polish, Universal Search & Credits integration, offline i18n coverage, documentation updates, and automated verification.',
        url: 'https://deepmind.google/models/gemini/',
        urlLabel: 'Google DeepMind Gemini',
        tags: ['Google DeepMind', 'Gemini 4 Neon', 'Strategy Guide'],
      },
      {
        id: 'ai-harnesses',
        name: 'Coding tools',
        author: 'T3, OpenAI & editor teams',
        role: 'Agentic Development',
        details:
          'T3 Code coordinated worktrees and review rounds. OpenAI Codex, Antigravity and Cursor supported development. Depending on the change, verification included data validators, guide tests, emulator runs or physical New 3DS XL testing. The individual pull requests record which checks ran.',
        tags: ['T3 Code', 'Antigravity', 'Cursor', 'Human-Directed'],
      },
      {
        id: 'ai-upstream-disclosures',
        name: 'Upstream AI Disclosures',
        author: 'GabeSud0 & unowncollectables',
        role: 'Disclosed by Our 3DS Sources',
        details:
          'Several upstream 3DS engine projects we build upon or reference also publish explicit AI disclosures, carried forward here for full transparency across the dependency chain.',
        tags: ['Upstream Transparency', 'Claude', 'Codex', 'Grok'],
        wide: true,
        roster: [
          {
            label: 'pokeplatinum-3ds (AI_DISCLOSURE.md)',
            names:
              'GabeSud0 discloses development assistance from Anthropic Claude for C backend work, hardware research, and build fixes (all PR-reviewed, CI-built, and tested in Azahar / New 3DS hardware; zero AI-generated game art)',
          },
          {
            label: 'Pokemon-Black2-White2-New3ds (README.md)',
            names:
              'unowncollectables discloses development with Anthropic Claude, with early assistance from OpenAI Codex and xAI Grok',
          },
        ],
      },
    ],
  },
];

export const ALL_CREDITS_FLAT: ReadonlyArray<CreditEntry> = CREDIT_GROUPS.flatMap((g) => g.entries);
