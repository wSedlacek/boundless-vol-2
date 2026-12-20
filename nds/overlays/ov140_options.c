#include "bw2_addrs.h"
#define BB2_JUKEBOX_INCLUDE_CATALOG
#include "jukebox_catalog.h"

// ============================================================================
// OV 140 Options Menu Extension (appended to OV 140 @ 0x0219F314)
//
// Keeps the entire Options Menu UI engine out of always-resident Autoload[7]
// payload RAM (same overlay-extension pattern as OV 302 pokedex_strategy.c).
// ============================================================================

#define B2_OV140_AllocWork          ((fn_ptr_ptr_2u32)0x0203AAEDu)
#define B2_OV140_GetGameData        B2_GameSys_GetGameData
#define B2_OV140_HeapFreeHelper     B2_GFL_HeapFree
#define B2_CLACT_SetPos             ((fn_void_ptr_ptr_u32)0x0204C141u)
#define B2_CLACT_SetAnmSeq          ((fn_void_ptr_u32)0x0204C4B9u)
#define B2_Snd_GetLastResourceID    ((fn_u32_void)0x0200592Du)
#define B2_Snd_BGMPlay              ((fn_void_2u32)0x02005DF5u)
typedef int (*fn_tp_get_trg)(uint32_t*, uint32_t*);
#define B2_OV140_TP_GetPointTrg     ((fn_tp_get_trg)0x0203DAC9u)
#define B2_OV140_MsgUpdate          ((fn_void_ptr)0x0219D1C1u)

static uint32_t get_cfg_bit(uint16_t mask, uint32_t invert) {
    uint16_t* cfg = bb2_get_config_ptr();
    if (!cfg) return invert ? 1u : 0u;
    uint32_t set = (cfg[0] & mask) ? 1u : 0u;
    return invert ? (set ^ 1u) : set;
}

static void set_cfg_bit(uint16_t mask, uint32_t enabled, uint32_t invert) {
    uint16_t* cfg = bb2_get_config_ptr();
    if (!cfg) return;
    uint32_t want_set = invert ? (enabled ? 0u : 1u) : (enabled ? 1u : 0u);
    if (want_set) cfg[0] = (uint16_t)(cfg[0] | mask);
    else          cfg[0] = (uint16_t)(cfg[0] & (uint16_t)~mask);
}

static uint32_t get_color_theme_raw(void) {
    uint16_t* cfg = bb2_get_config_ptr();
    if (!cfg) return 0u;
    uint16_t raw = cfg[1];
    if ((raw & 7u) != 1u) return 0u;
    uint32_t val = (((uint32_t)raw >> 9) & 0xFu) ^ 0xCu;
    return (val < 9u) ? val : 0u;
}

static uint32_t get_color_theme_resolved(void) {
    uint32_t v = get_color_theme_raw();
    if (v == 0u || v >= 9u) {
        return bb2_get_player_gender() ? 2u : 1u;
    }
    return v;
}

static uint32_t is_battle_style_locked(void) {
    void* sd = B2_SAVEDATA_GLOBAL_PTR;
    if (!sd) return 1u;
    void* ks = B2_SaveData_GetKeySystem(sd);
    if (!ks) return 1u;
    return (B2_KeySystem_GetDifficulty(ks) != 0u) ? 1u : 0u;
}

// Compact 1-byte ASCII extended Options strings (decoded on-the-fly into OV 140 BSS UTF-16LE buffer)
static uint16_t s_opt_str_buf[96];

static const uint16_t* opt_str_decode_nth(const char* p, uint32_t n) {
    while (n--) {
        while (*p++) {}
    }
    uint32_t i = 0u;
    while (i < 95u) {
        uint8_t c = (uint8_t)p[i];
        if (c == 0u) break;
        s_opt_str_buf[i++] = (c == (uint8_t)'\n') ? 0xFFFEu : (uint16_t)c;
    }
    s_opt_str_buf[i] = 0xFFFFu;
    return s_opt_str_buf;
}

static const char kOptExtStrs[] =
    "OVERWORLD ENC.\0"                                                                    // 0x1D
    "ON spawns wild Pok\xe9mon in the field.\nOFF uses classic random encounters.\0"       // 0x1E
    "INSTANT UI\0"                                                                         // 0x1F
    "Instant text and HP/EXP bars.\0"                                                      // 0x20
    "\0"                                                                                   // 0x21 (reserved)
    "\0"                                                                                   // 0x22 (reserved)
    "UI THEME\0"                                                                           // 0x23
    "Switches menu, battle HUD, and banner\npalettes between Black 2 and White 2.\0"       // 0x24
    "BLACK 2\0"                                                                            // 0x25
    "WHITE 2\0"                                                                            // 0x26
    "COLOR THEME\0"                                                                        // 0x27
    "Press Left/Right or tap to recolor Bag,\nC-Gear, Pok\xe9" "dex cover, and save ring.\0" // 0x28
    "\0"                                                                                   // 0x29 (color label)
    "BAG AUTO-SORT\0"                                                                      // 0x2A
    "Automatically sorts Bag pockets on\nopen using your preferred sort order.\0"          // 0x2B
    "FAST BATTLES\0"                                                                       // 0x2C
    "2X battle animations.\0"                                                              // 0x2D
    "JUKEBOX\0";                                                                           // 0x2E

static const char kOptColorLabels[] =
    "< BLUE >\0< BLUE >\0< PINK >\0< RED >\0< GREEN >\0"
    "< PURPLE >\0< GOLD >\0< TEAL >\0< BLACK >\0";

typedef struct __attribute__((packed)) {
    uint16_t descId;
    uint16_t count;
    uint8_t  btns[4];
} Ov140RowMeta;

typedef struct __attribute__((packed)) {
    uint32_t row;
    uint32_t val;
    uint32_t xText;
    uint32_t yText;
    uint16_t xBox;
    uint16_t yBox;
    uint16_t wBox;
    uint16_t hBox;
} Ov140Button;

typedef struct __attribute__((packed)) {
    uint16_t msgId;
    uint16_t pad;
    uint8_t  x;
    uint8_t  y;
    uint8_t  w;
    uint8_t  h;
} Ov140Window;

typedef struct {
    void*        win_ptrs[56];   // offset 0x000 (must be first for Hook_OV140_CreateWin!)
    Ov140Window  wins[56];       // offset 0x0E0
    uint8_t      pals[20];       // offset 0x2A0
    Ov140RowMeta rows[18];       // offset 0x2B4
    Ov140Button  btns[38];       // offset 0x344 (total 0x6D4 <= 0x700)
} Ov140ExtTables;

__attribute__((used))
Ov140ExtTables* s_ov140_tbl = (Ov140ExtTables*)0;
static uint32_t s_ov140_num_btns = 38u;
__attribute__((used))
uint32_t s_ov140_color_btn_idx = 0xFFu;
static uint32_t s_ov140_color_row_idx = 0xFFu;
static uint8_t  s_ov140_color_val = 1u;
static uint8_t  s_ov140_color_defaulted = 1u;

__attribute__((used))
uint32_t s_ov140_jb_btn_idx = 0xFFu;
static uint32_t s_ov140_jb_row_idx = 0xFFu;
static uint16_t s_ov140_jb_idx = 0u;
static uint16_t s_ov140_jb_orig_id = 0u;
static uint16_t s_ov140_jb_entry_bgm = 0u;
static uint8_t  s_ov140_jb_saved = 0u;
static uint8_t* s_ov140_work = (uint8_t*)0;

static uint32_t jb_u32_to_dec(char* dst, uint32_t v) {
    static const uint16_t kPow10[3] = { 100u, 10u, 1u };
    uint32_t n = 0u;
    uint32_t started = 0u;
    for (uint32_t i = 0u; i < 3u; ++i) {
        uint32_t p = kPow10[i];
        uint32_t d = 0u;
        while (v >= p) {
            v -= p;
            ++d;
            __asm__ volatile("" : "+r"(v));
        }
        if (d != 0u || started || i == 2u) {
            dst[n++] = (char)('0' + d);
            started = 1u;
        }
    }
    return n;
}

static uint32_t jb_append_cstr(char* dst, uint32_t pos, uint32_t cap, const char* s) {
    while (*s != '\0' && pos + 1u < cap) {
        dst[pos++] = *s++;
    }
    return pos;
}

static const uint16_t* jb_format_btn_label(uint32_t idx) {
    const char* name = bb2_jukebox_track_name(idx);
    uint32_t len = 0u;
    while (name[len] != '\0') ++len;
    uint32_t i = 0u;
    s_opt_str_buf[i++] = (uint16_t)'<';
    s_opt_str_buf[i++] = (uint16_t)' ';
    uint32_t max_chars = 16u;
    if (len <= max_chars) {
        for (uint32_t k = 0u; k < len; ++k) s_opt_str_buf[i++] = (uint16_t)(uint8_t)name[k];
    } else {
        for (uint32_t k = 0u; k < max_chars - 2u; ++k) s_opt_str_buf[i++] = (uint16_t)(uint8_t)name[k];
        s_opt_str_buf[i++] = (uint16_t)'.';
        s_opt_str_buf[i++] = (uint16_t)'.';
    }
    s_opt_str_buf[i++] = (uint16_t)' ';
    s_opt_str_buf[i++] = (uint16_t)'>';
    s_opt_str_buf[i] = 0xFFFFu;
    return s_opt_str_buf;
}

static const uint16_t* jb_format_desc(uint32_t idx) {
    char tmp[96];
    uint32_t p = 0u;
    uint32_t cat = bb2_jukebox_track_category(idx);
    p = jb_append_cstr(tmp, p, sizeof(tmp), kBb2JukeboxCatNames[cat]);
    p = jb_append_cstr(tmp, p, sizeof(tmp), " (");
    p += jb_u32_to_dec(tmp + p, idx + 1u);
    p = jb_append_cstr(tmp, p, sizeof(tmp), "/");
    p += jb_u32_to_dec(tmp + p, BB2_JUKEBOX_TRACK_COUNT);
    p = jb_append_cstr(tmp, p, sizeof(tmp), ")\nL/R: Category  Left/Right: Track  Y: Reset");
    uint32_t i = 0u;
    for (; i < p && i < 95u; ++i) {
        tmp[i] == '\n' ? (s_opt_str_buf[i] = 0xFFFEu) : (s_opt_str_buf[i] = (uint16_t)(uint8_t)tmp[i]);
    }
    s_opt_str_buf[i] = 0xFFFFu;
    return s_opt_str_buf;
}

static void patch_hw(uint32_t addr, uint16_t expected, uint16_t replacement) {
    volatile uint16_t* p = (volatile uint16_t*)addr;
    if (*p == expected) {
        *p = replacement;
    }
}

static void patch_word(uint32_t addr, uint32_t expected, uint32_t replacement) {
    volatile uint32_t* p = (volatile uint32_t*)addr;
    if (*p == expected) {
        *p = replacement;
    }
}

static void copy_bytes(void* dst, const void* src, uint32_t n) {
    uint8_t* d = (uint8_t*)dst;
    const uint8_t* s = (const uint8_t*)src;
    for (uint32_t i = 0u; i < n; ++i) {
        d[i] = s[i];
        __asm__ volatile("" ::: "memory");
    }
}

// Patched to 0 by tools/build_patch.py --no-3d-bgs so the Options menu omits the 3D BACKDROPS row.
__attribute__((used, aligned(4)))
const uint32_t OV140_HAS_3D_BACKDROPS = 1u;

static inline uint32_t ov140_has_3d_backdrops(void) {
    return *(const volatile uint32_t*)&OV140_HAS_3D_BACKDROPS != 0u;
}

static void ov140_configure_menu(Ov140ExtTables* t, uint32_t isChallenge) {
    const uint8_t*      orig_pals = (const uint8_t*)0x0219EED8u;
    const Ov140RowMeta* orig_rows = (const Ov140RowMeta*)0x0219EEEAu;
    const Ov140Button*  orig_btns = (const Ov140Button*)0x0219EF74u;
    const Ov140Window*  orig_wins = (const Ov140Window*)0x0219EBE4u;

    uint8_t src_rows[16];
    uint32_t num_rows = 0u;
    src_rows[num_rows++] = 0u;    // TEXT SPEED (3 btns)
    src_rows[num_rows++] = 1u;    // BATTLE SCENE
    if (!isChallenge) {
        src_rows[num_rows++] = 2u; // BATTLE STYLE (Easy Mode only)
    }
    uint32_t sound_row = num_rows;
    src_rows[num_rows++] = 3u;    // SOUND
    src_rows[num_rows++] = 4u;    // BUTTON MODE
    src_rows[num_rows++] = 0xFEu; // INSTANT UI (bits 1..3: Instant Text + HP/EXP)
    src_rows[num_rows++] = 0xFDu; // FAST BATTLES (bit 5: 2X battle anims; bit 4 overworld stays off)
    if (ov140_has_3d_backdrops()) {
        src_rows[num_rows++] = 15u;   // 3D BACKDROPS (!bit 11)
    }
    src_rows[num_rows++] = 16u;   // BATTLE INFO (bit 12)
    src_rows[num_rows++] = 0xFFu; // OVERWORLD ENC. (Config+0 !bit 15)
    src_rows[num_rows++] = 0xF7u; // BAG AUTO-SORT (Config+0 !bit 14)
    src_rows[num_rows++] = 0xF9u; // UI THEME (Config+0 bit 11: BLACK 2 / WHITE 2)
    src_rows[num_rows++] = 0xF8u; // COLOR THEME (Config+1 bits 9..12 XOR 0xC: < COLOR >)
    src_rows[num_rows++] = 0xF6u; // JUKEBOX (RGNV work 0x51FF @ 0x0220C0DA: < Track >)

    s_ov140_color_row_idx = num_rows - 2u;
    s_ov140_jb_row_idx = num_rows - 1u;
    s_ov140_color_defaulted = (get_color_theme_raw() == 0u) ? 1u : 0u;
    s_ov140_color_val = (uint8_t)get_color_theme_resolved();
    s_ov140_jb_orig_id = bb2_jukebox_sanitize_id(*(const volatile uint16_t*)BB2_JUKEBOX_NDS_RAM_ADDR);
    s_ov140_jb_idx = (uint16_t)bb2_jukebox_find_track_index(s_ov140_jb_orig_id);
    uint16_t cur_bgm = (uint16_t)B2_Snd_GetLastResourceID();
    uint16_t zone_bgm = *(const volatile uint16_t*)BB2_JUKEBOX_NDS_ZONE_BGM_ADDR;
    s_ov140_jb_entry_bgm = (s_ov140_jb_orig_id != 0u && zone_bgm != 0u) ? zone_bgm : cur_bgm;
    s_ov140_jb_saved = 0u;

    // Pass 1: build pals[], rows[], btns[], and button windows wins[0..num_btns-1]
    uint32_t num_btns = 0u;
    for (uint32_t r = 0u; r < num_rows; ++r) {
        uint8_t code = src_rows[r];
        uint32_t tpl = (code >= 0xF6u) ? 5u : (uint32_t)code;
        uint32_t yPx = r * 24u;
        uint8_t  yTile = (uint8_t)(5u + r * 3u);

        t->pals[r] = orig_pals[tpl];
        copy_bytes(&t->rows[r], &orig_rows[tpl], sizeof(Ov140RowMeta));
        if (code == 0xFEu)      t->rows[r].descId = 0x8020u;
        else if (code == 0xFDu) t->rows[r].descId = 0x802Du;
        else if (code == 0xFFu) t->rows[r].descId = 0x801Eu;
        else if (code == 0xF7u) t->rows[r].descId = 0x802Bu;
        else if (code == 0xF9u) t->rows[r].descId = 0x8024u;
        else if (code == 0xF8u) t->rows[r].descId = 0x8028u;
        else if (code == 0xF6u) t->rows[r].descId = 0x802Fu;

        uint32_t cnt = (code == 0xF8u || code == 0xF6u) ? 1u : orig_rows[tpl].count;
        if (cnt > 4u) cnt = 4u;
        t->rows[r].count = (uint16_t)cnt;
        for (uint32_t k = 0u; k < cnt; ++k) {
            uint32_t ob = orig_rows[tpl].btns[k];
            uint32_t nb = num_btns++;
            t->rows[r].btns[k] = (uint8_t)nb;

            copy_bytes(&t->btns[nb], &orig_btns[ob], sizeof(Ov140Button));
            t->btns[nb].row   = r;
            t->btns[nb].yText = yPx;
            t->btns[nb].yBox  = (uint16_t)yPx;

            copy_bytes(&t->wins[nb], &orig_wins[ob], sizeof(Ov140Window));
            t->wins[nb].y = yTile;

            if (code == 0xF9u) {
                t->btns[nb].val = k;
                t->wins[nb].msgId = (k == 0u) ? 0x8025u : 0x8026u;
            } else if (code == 0xF8u) {
                s_ov140_color_btn_idx = nb;
                t->btns[nb].val  = 0xFFu;
                t->btns[nb].wBox = 144u;
                t->wins[nb].msgId = 0x8029u;
                t->wins[nb].w = 12u;
            } else if (code == 0xF6u) {
                s_ov140_jb_btn_idx = nb;
                t->btns[nb].val  = 0xFFu;
                t->btns[nb].wBox = 144u;
                t->wins[nb].msgId = 0x8030u;
                t->wins[nb].w = 16u;
            }
        }
        for (uint32_t k = cnt; k < 4u; ++k) {
            t->rows[r].btns[k] = 0u;
        }
    }

    // Pass 2: build row title windows wins[num_btns .. num_btns+num_rows-1]
    for (uint32_t r = 0u; r < num_rows; ++r) {
        uint8_t code = src_rows[r];
        uint32_t tpl = (code >= 0xF6u) ? 5u : (uint32_t)code;
        Ov140Window* w = &t->wins[num_btns + r];
        copy_bytes(w, &orig_wins[36u + tpl], sizeof(Ov140Window));
        w->y = (uint8_t)(5u + r * 3u);
        if (code == 0xFEu)      w->msgId = 0x801Fu;
        else if (code == 0xFDu) w->msgId = 0x802Cu;
        else if (code == 0xFFu) w->msgId = 0x801Du;
        else if (code == 0xF7u) w->msgId = 0x802Au;
        else if (code == 0xF9u) w->msgId = 0x8023u;
        else if (code == 0xF8u) w->msgId = 0x8027u;
        else if (code == 0xF6u) w->msgId = 0x802Eu;
    }

    uint32_t num_wins = num_btns + num_rows;
    uint32_t last_row = num_rows - 1u;
    uint32_t confirm_row = num_rows;
    uint32_t cancel_row = num_rows + 1u;
    uint32_t max_scroll_half = ((last_row * 24u) - 128u) >> 1;
    s_ov140_num_btns = num_btns;

    for (uint32_t i = 0u; i < 56u; ++i) {
        t->win_ptrs[i] = (void*)0;
    }

    static const struct { uint16_t off; uint8_t tbl; } kPtrPatches[11] = {
        { 0x0304u, 0u }, { 0x0AACu, 0u },
        { 0x0300u, 1u },
        { 0x10DCu, 2u }, { 0x17ECu, 2u },
        { 0x0098u, 3u }, { 0x0170u, 3u }, { 0x0308u, 3u }, { 0x0EC4u, 3u }, { 0x10E0u, 3u }, { 0x1B38u, 3u },
    };
    const uint32_t origTbl[4] = { 0x0219EBE4u, 0x0219EED8u, 0x0219EEEAu, 0x0219EF74u };
    const uint32_t newTbl[4]  = { (uint32_t)t->wins, (uint32_t)t->pals, (uint32_t)t->rows, (uint32_t)t->btns };
    for (uint32_t i = 0u; i < 11u; ++i) {
        uint32_t idx = kPtrPatches[i].tbl;
        patch_word(0x0219CE00u + kPtrPatches[i].off, origTbl[idx], newTbl[idx]);
    }

    *(volatile uint32_t*)0x0219D8B0u = (1u << 0);
    *(volatile uint32_t*)0x0219D8B4u = (1u << 2);
    *(volatile uint32_t*)0x0219D8B8u = (1u << 1);
    *(volatile uint32_t*)0x0219E93Cu = 0x000002ECu + sound_row;

    const uint8_t vals[14] = {
        2u, (uint8_t)sound_row, (uint8_t)last_row, (uint8_t)(2u + num_rows * 3u),
        (uint8_t)num_btns, (uint8_t)(num_btns * 8u + 4u), 0u, (uint8_t)num_rows,
        (uint8_t)num_wins, (uint8_t)(num_btns * 4u), (uint8_t)max_scroll_half,
        (uint8_t)confirm_row, (uint8_t)cancel_row, (uint8_t)(0x31u + num_btns * 4u),
    };
    static const struct { uint16_t off; uint16_t exp; uint8_t vi; } kHwPatches[38] = {
        { 0x096Cu, 0x2B19u, 0u  }, { 0x102Eu, 0x2803u, 1u  },
        { 0x017Eu, 0x2B10u, 2u  }, { 0x01C8u, 0x2D35u, 3u  }, { 0x022Au, 0x2F24u, 4u  },
        { 0x0232u, 0x3525u, 5u  }, { 0x0234u, 0x35FFu, 6u  }, { 0x0262u, 0x2E11u, 7u  },
        { 0x02DAu, 0x2D24u, 4u  }, { 0x0A1Au, 0x2B35u, 8u  }, { 0x0B88u, 0x3390u, 9u  },
        { 0x0CBEu, 0x2324u, 4u  }, { 0x104Cu, 0x2D10u, 2u  }, { 0x165Eu, 0x2124u, 4u  },
        { 0x1692u, 0x2B10u, 2u  }, { 0x16A6u, 0x2380u, 10u }, { 0x16C8u, 0x2B10u, 2u  },
        { 0x1760u, 0x2B12u, 12u }, { 0x1766u, 0x2312u, 12u }, { 0x178Cu, 0x2312u, 12u },
        { 0x17DAu, 0x2A12u, 12u }, { 0x1816u, 0x2810u, 2u  }, { 0x18CCu, 0x2E24u, 4u  },
        { 0x18D4u, 0x2B10u, 2u  }, { 0x18EAu, 0x2B11u, 11u }, { 0x18F0u, 0x2612u, 12u },
        { 0x190Au, 0x2E10u, 2u  }, { 0x191Cu, 0x2E12u, 12u }, { 0x1922u, 0x2311u, 11u },
        { 0x1928u, 0x2B12u, 12u }, { 0x192Cu, 0x2312u, 12u }, { 0x1944u, 0x2B12u, 12u },
        { 0x1948u, 0x2312u, 12u }, { 0x1958u, 0x2380u, 10u }, { 0x1B20u, 0x2B11u, 11u },
        { 0x1B24u, 0x2B12u, 12u }, { 0x1BF0u, 0x2211u, 7u  }, { 0x1CD2u, 0x37C1u, 13u },
    };
    for (uint32_t i = 0u; i < 38u; ++i) {
        uint16_t exp = kHwPatches[i].exp;
        patch_hw(0x0219CE00u + kHwPatches[i].off, exp, (uint16_t)((exp & 0xFF00u) | vals[kHwPatches[i].vi]));
    }

    B2_DC_FlushRange((void*)0x0219CE80u, 0x2494u);
    B2_IC_InvalidateRange((void*)0x0219CE80u, 0x2494u);
}

__attribute__((used))
void* c_hook_ov140_alloc_work(void* proc, uint32_t origSize, uint32_t heapId) {
    (void)origSize;
    void* work = B2_OV140_AllocWork(proc, 0x0B00u, heapId);
    if (work) {
        Ov140ExtTables* t = (Ov140ExtTables*)((uint8_t*)work + 0x400u);
        s_ov140_tbl = t;
        s_ov140_work = (uint8_t*)work;
        ov140_configure_menu(t, is_battle_style_locked());
    }
    return work;
}

__attribute__((used))
uint32_t c_hook_ov140_get_ext_string(uint32_t idx) {
    if (idx == 0x29u) {
        return (uint32_t)opt_str_decode_nth(kOptColorLabels, s_ov140_color_val <= 8u ? s_ov140_color_val : 1u);
    }
    if (idx == 0x2Fu) {
        return (uint32_t)jb_format_desc(s_ov140_jb_idx);
    }
    if (idx == 0x30u) {
        return (uint32_t)jb_format_btn_label(s_ov140_jb_idx);
    }
    if (idx >= 0x1Du && idx <= 0x2Eu) {
        return (uint32_t)opt_str_decode_nth(kOptExtStrs, idx - 0x1Du);
    }
    return B2_Collection_GetOptionStr(idx);
}

static void ov140_redraw_btn_text(uint32_t btn_idx, const uint16_t* text) {
    Ov140ExtTables* t = s_ov140_tbl;
    if (!t || btn_idx >= 56u) return;
    void* win = t->win_ptrs[btn_idx];
    if (!win) return;
    typedef void* (*fn_font_create)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
    typedef void  (*fn_draw_text)(void*, int32_t, int32_t, void*, void*);
    typedef void* (*fn_ptr_2u32_sb)(uint32_t, uint32_t);
    typedef void  (*fn_void_ptr_cptr_sb)(void*, const void*);
    void* bmp = ((fn_ptr_ptr)0x020484F5u)(win);
    ((fn_void_ptr_u32)0x0204713Du)(bmp, 0u);
    void* str = ((fn_ptr_2u32_sb)0x02048531u)(48u, 4u);
    if (str) {
        ((fn_void_ptr_cptr_sb)0x02048615u)(str, text);
        void* font = ((fn_font_create)0x02022D59u)(0x17u, 0u, 0u, 0u, 4u);
        if (font) {
            ((fn_draw_text)0x02021CFDu)(bmp, 0, 0, str, font);
            ((fn_void_ptr)0x02022DA9u)(font);
        }
        B2_GFL_StrBufFree(str);
    }
    ((fn_void_ptr)0x0219D137u)(win);
}

static void ov140_redraw_color_label(void) {
    ov140_redraw_btn_text(
        s_ov140_color_btn_idx,
        opt_str_decode_nth(kOptColorLabels, s_ov140_color_val <= 8u ? s_ov140_color_val : 1u)
    );
}

static void ov140_jukebox_apply_preview(void) {
    uint16_t track = kBb2JukeboxTrackIds[s_ov140_jb_idx];
    *(volatile uint16_t*)BB2_JUKEBOX_NDS_RAM_ADDR = track;
    uint16_t play_id = (track != 0u) ? track : s_ov140_jb_entry_bgm;
    if (play_id != 0u) {
        B2_Snd_BGMPlay((uint32_t)play_id, 0xFFFFu);
    }
    ov140_redraw_btn_text(s_ov140_jb_btn_idx, jb_format_btn_label(s_ov140_jb_idx));
    if (s_ov140_work) {
        *(uint32_t*)(s_ov140_work + 0x304u) = 1u;
    }
}

__attribute__((used))
void c_hook_ov140_step(uint8_t* scroll, int32_t dir) {
    uint32_t cursor = *(uint32_t*)(scroll + 4u);
    if (cursor == s_ov140_color_row_idx) {
        int32_t v = (int32_t)s_ov140_color_val + dir;
        if (v < 1) v = 8;
        else if (v > 8) v = 1;
        s_ov140_color_val = (uint8_t)v;
        s_ov140_color_defaulted = 0u;
        uint8_t* s = scroll + 0xA8u;
        s[cursor] = s_ov140_color_val;
        scroll[0xB9u] = (uint8_t)s_ov140_color_btn_idx;
        ov140_redraw_color_label();
        return;
    }
    if (cursor == s_ov140_jb_row_idx) {
        int32_t v = (int32_t)s_ov140_jb_idx + dir;
        if (v < 0) v = (int32_t)BB2_JUKEBOX_TRACK_COUNT - 1;
        else if (v >= (int32_t)BB2_JUKEBOX_TRACK_COUNT) v = 0;
        s_ov140_jb_idx = (uint16_t)v;
        uint8_t* s = scroll + 0xA8u;
        s[cursor] = (uint8_t)s_ov140_jb_idx;
        scroll[0xB9u] = (uint8_t)s_ov140_jb_btn_idx;
        ov140_jukebox_apply_preview();
        return;
    }
    ((fn_void_ptr_u32)0x0219DE45u)(scroll, (uint32_t)dir);
}

__attribute__((used))
void c_hook_ov140_frame_tick(void* msg, uint8_t* work, uint8_t* scroll) {
    B2_OV140_MsgUpdate(msg);
    if (!work || !scroll) return;
    uint32_t cursor = *(uint32_t*)(scroll + 4u);
    if (cursor != s_ov140_jb_row_idx) return;
    uint32_t trg = B2_GCTX_HIDGetPressedKeys();
    if ((trg & 0x0B00u) == 0u) return; // KEY_R=0x100, KEY_L=0x200, KEY_Y=0x800
    if (trg & 0x0800u) {
        s_ov140_jb_idx = 0u;
    } else {
        uint32_t cat = bb2_jukebox_track_category(s_ov140_jb_idx);
        if (trg & 0x0100u) {
            cat = (cat + 1u >= BB2_JUKEBOX_CAT_COUNT) ? 0u : (cat + 1u);
        } else {
            cat = (cat == 0u) ? (BB2_JUKEBOX_CAT_COUNT - 1u) : (cat - 1u);
        }
        s_ov140_jb_idx = kBb2JukeboxCatBounds[cat];
    }
    scroll[0xA8u + s_ov140_jb_row_idx] = (uint8_t)s_ov140_jb_idx;
    scroll[0xB9u] = (uint8_t)s_ov140_jb_btn_idx;
    B2_Snd_PlaySE(0x548u);
    ov140_jukebox_apply_preview();
}

__attribute__((used))
void c_hook_ov140_scroll(uint8_t* subWork, uint32_t deltaU, uint32_t minYU, uint32_t maxYU) {
    typedef int32_t (*fn_bg_get_y)(uint32_t);
    typedef void    (*fn_bg_set_y)(uint32_t, uint32_t, int32_t);
    int32_t delta = (int32_t)deltaU;
    int32_t minY  = (int32_t)minYU;
    int32_t maxY  = (int32_t)maxYU;

    uint8_t bg0 = subWork[0];
    uint8_t bg2 = subWork[2];
    int32_t cur = ((fn_bg_get_y)0x02044E75u)((uint32_t)*(const uint16_t*)(subWork + 2u));
    int32_t ny = cur + delta;
    if (ny > maxY) {
        ny = maxY;
    } else if (ny < minY) {
        ny = minY;
    }
    ((fn_bg_set_y)0x02045E1Du)((uint32_t)bg0, 3u, ny + 20);
    ((fn_bg_set_y)0x02045E1Du)((uint32_t)bg2, 3u, ny);

    int32_t* sprScroll = (int32_t*)(subWork + 0x98u);
    int32_t sy = *sprScroll - delta;
    int32_t hi = 16 - minY;
    int32_t lo = 16 - maxY;
    if (sy > hi) {
        sy = hi;
    } else if (sy <= lo) {
        sy = lo;
    }
    *sprScroll = sy;

    Ov140ExtTables* t = s_ov140_tbl;
    if (t != (void*)0) {
        void** sprs = (void**)(subWork + 8u);
        uint16_t pos[2];
        for (uint32_t i = 0u; i < s_ov140_num_btns; ++i) {
            if (sprs[i]) {
                const Ov140Button* b = &t->btns[i];
                pos[0] = (uint16_t)b->xText;
                pos[1] = (uint16_t)((uint16_t)sy + (uint16_t)b->yText);
                B2_CLACT_SetPos(sprs[i], pos, 0u);
            }
        }
    }
}

__attribute__((used))
void c_hook_ov140_set_btn_sprite_anm(void* spr, uint32_t anm, uint8_t* subWork, uint32_t nextIdx, uint32_t highlightActive) {
    (void)subWork;
    (void)highlightActive;
    if (nextIdx > 0u && ((nextIdx - 1u) == s_ov140_color_btn_idx || (nextIdx - 1u) == s_ov140_jb_btn_idx)) {
        anm = (anm >= 2u) ? 3u : 1u;
    }
    B2_CLACT_SetAnmSeq(spr, anm);
}

__attribute__((used))
void c_hook_ov140_free_wins(void* arg0) {
    if (s_ov140_jb_saved == 0u) {
        uint16_t cur = *(const volatile uint16_t*)BB2_JUKEBOX_NDS_RAM_ADDR;
        if (cur != s_ov140_jb_orig_id) {
            *(volatile uint16_t*)BB2_JUKEBOX_NDS_RAM_ADDR = s_ov140_jb_orig_id;
            uint16_t restore = (s_ov140_jb_orig_id != 0u) ? s_ov140_jb_orig_id : s_ov140_jb_entry_bgm;
            if (restore != 0u) {
                B2_Snd_BGMPlay((uint32_t)restore, 0xFFFFu);
            }
        }
    }
    s_ov140_work = (uint8_t*)0;
    Ov140ExtTables* t = s_ov140_tbl;
    if (t != (void*)0) {
        for (uint32_t i = 0u; i < 56u; ++i) {
            if (t->win_ptrs[i]) {
                B2_GFL_BMPWIN_Delete(t->win_ptrs[i]);
                t->win_ptrs[i] = (void*)0;
            }
        }
        s_ov140_tbl = (Ov140ExtTables*)0;
    }
    B2_OV140_HeapFreeHelper(arg0);
}

__attribute__((used))
void* c_hook_ov140_after_load(void* arg0, uint8_t* work) {
    uint8_t* s = work + 0x3B4;
    uint32_t flags = B2_Collection_GetOptionFlags();

    uint8_t instant_ui = ((flags & 1u) != 0u && (flags & 0x0Eu) != 0u) ? 1u : 0u;
    uint8_t fast_battles = ((flags & 1u) != 0u && (flags & 0x20u) != 0u) ? 1u : 0u;
    uint8_t bd3d       = (uint8_t)(((flags >> 11) & 1u) ^ 1u);
    uint8_t binfo      = (uint8_t)((flags >> 12) & 1u);
    uint8_t ow_enc     = (uint8_t)get_cfg_bit(BB2_CFG0_OW_ENC_OFF_BIT, 1u);

    uint8_t* ext;
    if (is_battle_style_locked()) {
        s[2] = s[3];
        s[3] = s[4];
        ext = s + 4;
    } else {
        ext = s + 5;
    }
    uint32_t ei = 0u;
    ext[ei++] = instant_ui;
    ext[ei++] = fast_battles;
    if (ov140_has_3d_backdrops()) {
        ext[ei++] = bd3d;
    }
    ext[ei++] = binfo;
    ext[ei++] = ow_enc;
    ext[ei++] = (uint8_t)get_cfg_bit(BB2_CFG0_BAG_AUTOSORT_OFF_BIT, 1u);
    ext[ei++] = (uint8_t)get_cfg_bit(BB2_CFG0_UI_THEME_W2_BIT, 0u);
    ext[ei++] = s_ov140_color_val;
    ext[ei++] = (uint8_t)s_ov140_jb_idx;
    for (uint32_t i = (uint32_t)(ext - s) + ei; i < 17u; ++i) {
        s[i] = 0u;
    }
    return B2_OV140_GetGameData(arg0);
}

__attribute__((used))
void c_hook_ov140_commit_vanilla(uint8_t* s) {
    if (s_ov140_color_row_idx < 17u && s[s_ov140_color_row_idx] == 0xFFu) {
        int32_t v = (int32_t)s_ov140_color_val + 1;
        if (v > 8) v = 1;
        s_ov140_color_val = (uint8_t)v;
        s_ov140_color_defaulted = 0u;
        s[s_ov140_color_row_idx] = s_ov140_color_val;
        ov140_redraw_color_label();
    }
    if (s_ov140_jb_row_idx < 17u && s[s_ov140_jb_row_idx] == 0xFFu) {
        uint32_t tx = 0u, ty = 0u;
        int32_t dir = (B2_OV140_TP_GetPointTrg(&tx, &ty) && tx < 184u) ? -1 : 1;
        int32_t v = (int32_t)s_ov140_jb_idx + dir;
        if (v < 0) v = (int32_t)BB2_JUKEBOX_TRACK_COUNT - 1;
        else if (v >= (int32_t)BB2_JUKEBOX_TRACK_COUNT) v = 0;
        s_ov140_jb_idx = (uint16_t)v;
        s[s_ov140_jb_row_idx] = (uint8_t)s_ov140_jb_idx;
        ov140_jukebox_apply_preview();
    }
    void* cfg = *(void**)(s + 0x14);
    B2_Config_SetTextSpeed(cfg, s[0]);
    B2_Config_SetBattleScene(cfg, s[1]);
    if (is_battle_style_locked()) {
        B2_Config_SetBattleStyle(cfg, 1u);
        B2_Config_SetSound(cfg, s[2]);
        B2_Config_SetButtonMode(cfg, s[3]);
    } else {
        B2_Config_SetBattleStyle(cfg, s[2]);
        B2_Config_SetSound(cfg, s[3]);
        B2_Config_SetButtonMode(cfg, s[4]);
    }
}

__attribute__((used))
void c_hook_ov140_save_options(uint32_t* procState, uint32_t unused, uint8_t* work) {
    (void)unused;
    uint8_t* s = work + 0x2EC;
    c_hook_ov140_commit_vanilla(s);

    uint8_t* ext = is_battle_style_locked() ? (s + 4) : (s + 5);
    uint32_t prevFlags = B2_Collection_GetOptionFlags();
    uint32_t rawColor = s_ov140_color_defaulted ? 0u : (uint32_t)s_ov140_color_val;
    uint32_t flags = (1u << 10) | (((rawColor ^ 0xCu) & 0xFu) << 6);
    uint32_t ei = 0u;
    uint8_t instant_ui = ext[ei++];
    uint8_t fast_battles = ext[ei++];
    if (instant_ui) flags |= 0x0Eu;
    if (fast_battles) flags |= 0x20u; // bit 5: battle anims. Bit 4 (overworld) stays clear.
    if (instant_ui || fast_battles) flags |= 0x01u;
    if (ov140_has_3d_backdrops()) {
        if (ext[ei++] == 0u) flags |= (1u << 11);
    } else {
        flags |= (prevFlags & (1u << 11));
    }
    if (ext[ei++]) flags |= (1u << 12);

    B2_Collection_SetOptionFlags(flags);
    set_cfg_bit(BB2_CFG0_OW_ENC_OFF_BIT, ext[ei++] ? 1u : 0u, 1u);
    set_cfg_bit(BB2_CFG0_BAG_AUTOSORT_OFF_BIT, ext[ei++] ? 1u : 0u, 1u);
    set_cfg_bit(BB2_CFG0_UI_THEME_W2_BIT, ext[ei++] ? 1u : 0u, 0u);
    *(volatile uint16_t*)BB2_JUKEBOX_NDS_RAM_ADDR = kBb2JukeboxTrackIds[s_ov140_jb_idx];
    s_ov140_jb_saved = 1u;

    B2_Snd_PlaySE(0x558u);
    procState[0] = 0x0219D18Du;
    procState[2] = 0u;
}
