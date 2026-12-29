#include "unwritten_style.h"
#include "unwritten_bw1_offsets.h"
#include "unwritten_save_timeskip.h"
#include "unwritten_ui_events.h"
#include "constants/items.h"
#include "constants/pokemon.h"
#include "pml/pml_pokemon_party.h"
#include "system/zone/zone_data.h"
#include "constants/sound.h"
#include "system/sound/sound_system.h"
#include "field/player/player_state.h"
#include "field/event/event_battle.h"
#include "field/script/script_trainer_script.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/input/input_key.h"
#include "gfl/input/input_touch_panel.h"
#include "system/ui/ui_gf_font.h"
#include "system/game/game_data.h"
#include "system/game/game_event_work.h"
#include <nitro_port_fmv.h>
extern int snprintf(char *, size_t, const char *, ...);
#include <stdlib.h>
#include <string.h>

// BW1 scripts do not use works 41F2..41F5. Access their isolated bank even in Rosa's era.
enum { OWNED = 0x61F2, EQUIPPED = 0x61F4, ORIGINAL = 0, FIRST = 1, SECOND, THIRD, AFTER };
typedef struct {
    const char *name, *hint;
    u8 look, act;
    u16 zone, trainer;
} Outfit;

static const Outfit hilbert[] = {
    {"Hilbert", "Original", 3, ORIGINAL, 0, 0},
    {"Nate", "Route 2 / Great Ball", 0, FIRST, 1599, 0},
    {"Hugh", "Pinwheel Forest / inside", 6, FIRST, 1435, 0},
    {"Rocket Grunt", "Desert Resort / BlackGlasses", 28, FIRST, 1438, 0},
    {"Blue", "Route 16 / beat Peter", 25, FIRST, 0, UNWRITTEN_BW1_TRAINER_BASE + 442},
    {"Marlon", "Route 17 / surf", 22, FIRST, 1703, 0},
    {"Lucas", "Route 7 / beat Elmer", 29, FIRST, 0, UNWRITTEN_BW1_TRAINER_BASE + 606},
    {"Ethan", "Route 10 / beat Karla", 26, FIRST, 0, UNWRITTEN_BW1_TRAINER_BASE + 179},
    {"Lance", "Victory Road / summit", 27, FIRST, 1506, 0},
    {"Red", "Victory Road / beat Martell", 24, FIRST, 0, UNWRITTEN_BW1_TRAINER_BASE + 250},
    {"Grimsley", "Beat Grimsley at the League", 16, FIRST, 0, UNWRITTEN_BW1_TRAINER_BASE + 230},
    {"Cheren", "Aspertia / Trainers' School", 8, AFTER, 436, 632},
    {"N", "N's Castle", 2, AFTER, 264, 782},
    {"Colress", "Plasma Frigate", 10, AFTER, 552, 852},
    {"Plasma Grunt", "Cold Storage / past", 12, AFTER, 1471, 0},
    {"Clay", "Driftveil City", 20, AFTER, 96, 158},
    {"Alder", "Floccesy Town", 18, AFTER, 439, 582},
    {"Ghetsis", "Giant Chasm / cave", 14, AFTER, 604, 0},
};
static const Outfit rosa[] = {
    {"Rosa", "Original", 1, ORIGINAL, 0, 0},
    {"Hilda", "Floccesy Ranch / Berry Juice", 4, SECOND, 444, 0},
    {"Roxie", "Castelia / Liberty Pier", 15, SECOND, 36, 0},
    {"Elesa", "Route 5 / beat Ava and Aya", 11, SECOND, 0, 252},
    {"Shauntal", "Celestial Tower / roof", 17, SECOND, 342, 0},
    {"Skyla", "Lentimas Town", 21, SECOND, 458, 0},
    {"Caitlin", "Route 13 / beat Miguel", 19, SECOND, 0, 134},
    {"Iris", "Route 22 / beat Shel", 9, SECOND, 0, 44},
    {"Bianca", "Liberty Pier after Nuvema", 7, THIRD, 36, 0},
    {"Prof. Juniper", "Olivine / Route 38 or 39 catch", 23, THIRD, 1024, 0},
    {"Lyra", "Route 38 / beat Valerie", 31, THIRD, 0, 1015},
    {"Plasma Grunt", "Ice Path / after ambush", 13, THIRD, 1238, 0},
    {"Dawn", "Pokestar Studios", 30, AFTER, 566, 867},
    {"Cynthia", "Undella Town", 5, AFTER, 316, 456},
};

static const Outfit *wardrobe(void) { return unwritten_playing_hilbert() ? hilbert : rosa; }
static unsigned count(void) { return unwritten_playing_hilbert() ? NELEMS(hilbert) : NELEMS(rosa); }
static u16 *equipped(void) { return unwritten_event_work_get_work_ptr(EQUIPPED + !unwritten_playing_hilbert()); }
static u16 *word(unsigned look) { return unwritten_event_work_get_work_ptr(OWNED + look / 16); }
static bool earned(const Outfit *o) { return !o->act || (*word(o->look) & (1u << (o->look % 16))); }

static unsigned current(void)
{
    unsigned slot = *equipped();
    return slot < count() && earned(&wardrobe()[slot]) ? slot : 0;
}

static int act(void)
{
    switch (unwritten_save_get_campaign_stage()) {
    case UNWRITTEN_STAGE_ACT1:
        return unwritten_playing_hilbert() ? FIRST : -1;
    case UNWRITTEN_STAGE_ACT2:
        return unwritten_playing_hilbert() ? -1 : SECOND;
    case UNWRITTEN_STAGE_ACT3_JOHTO:
    case UNWRITTEN_STAGE_ACT3_HILBERT_FOUND:
    case UNWRITTEN_STAGE_RETURN1_CLEARED:
        return unwritten_playing_hilbert() ? -1 : THIRD;
    case UNWRITTEN_STAGE_TRUE_ENDING:
        return AFTER;
    default:
        return -1;
    }
}

static bool here(const Outfit *o, GameData *game)
{
    u16 zone = PlayerState_GetZoneID(GameData_GetPlayerState(game));
    if (!o->zone || act() != o->act)
        return false;
    switch (o->look) {
    case 2:
        return zone >= 264 && zone <= 278;
    case 4:
        return zone == 444 || zone == 445;
    case 5:
        return zone == 316 || (zone >= 412 && zone <= 417);
    case 7:
        return zone == 36 && EventWork_FlagGet(GameData_GetEventWork(game), 0x3E47);
    case 10:
        return (zone >= 552 && zone <= 564) || (zone >= 575 && zone <= 583);
    case 12:
        return zone >= 1471 && zone <= 1473;
    case 13:
        return zone == 1238 && EventWork_FlagGet(GameData_GetEventWork(game), 0x3E54);
    case 14:
        return zone == 604 || (zone >= 230 && zone <= 234);
    case 20:
        return zone == 96 || (zone >= 543 && zone <= 550);
    case 30:
        return (zone >= 566 && zone <= 568) || zone == 574 || zone == 586;
    default:
        return zone == o->zone;
    }
}

static bool can_search(const Outfit *o, GameData *game)
{
    if (!here(o, game))
        return false;
    PokemonParty *party = GameData_GetParty(game);
    if (o->trainer)
        return PokemonParty_GetFirstBattleReady(party) < (unsigned)PokemonParty_GetPkmCount(party);
    switch (o->look) {
    case 0:
    case 4:
    case 28:
        return false;
    case 22:
        return FieldPlayerState_GetExState(GameData_GetPlayerState(game)) == FIELD_PLAYER_EXSTATE_SURF;
    case 23:
        for (int i = 0; i < PokemonParty_GetPkmCount(party); i++) {
            PartyPkm *mon = PokemonParty_GetPkm(party, i);
            if (PokemonParty_GetParam(mon, PKM_PARAM_EGG_OR_BAD_EGG, NULL))
                continue;
            u32 place = PokemonParty_GetParam(mon, PKM_PARAM_MET_LOCATION, NULL);
            if (place == ZoneData_GetPlaceNameID(1045) || place == ZoneData_GetPlaceNameID(1046))
                return true;
        }
        return false;
    default:
        return true;
    }
}

static void award(const Outfit *o, bool announce)
{
    if (act() != o->act || earned(o))
        return;
    *word(o->look) |= 1u << (o->look % 16);
    if (announce) {
        char text[80];
        snprintf(text, sizeof(text), "New outfit: %s!\nTry it on in the Style Case.", o->name);
        unwritten_ui_queue_announcement(SEQ_ME_ITEM, text, NULL);
    }
}

void unwritten_style_win(GameData *game, u16 trainer)
{
    if (act() == FIRST && !UNWRITTEN_IS_BW1_TRAINER(trainer) && trainer < UNWRITTEN_BW1_TRAINER_COUNT)
        trainer += UNWRITTEN_BW1_TRAINER_BASE;
    for (unsigned i = 1; i < count(); i++) {
        const Outfit *o = wardrobe() + i;
        if (!o->trainer || (o->zone && !here(o, game)))
            continue;
        if (o->trainer == trainer || (o->look == 29 && trainer == UNWRITTEN_BW1_TRAINER_BASE + 607))
            award(o, true);
    }
}

void unwritten_style_pickup(GameData *game, u16 item)
{
    for (unsigned i = 1; i < count(); i++) {
        const Outfit *o = wardrobe() + i;
        if (((o->look == 0 && item == ITEM_GREAT_BALL) || (o->look == 4 && item == ITEM_BERRY_JUICE) ||
             (o->look == 28 && item == ITEM_BLACK_GLASSES)) &&
            here(o, game))
            award(o, true);
    }
}

u32 unwritten_style_file(u32 arc, u32 file)
{
    if ((arc != 48 || file < 209 || file > 226) && (arc != 39 || file > 51) && arc != 72 && arc != 132)
        return UNWRITTEN_STYLE_DEFAULT_FILE;
    unsigned slot = current();
    if (!slot)
        return UNWRITTEN_STYLE_DEFAULT_FILE;
    unsigned id = wardrobe()[slot].look;
    bool male = unwritten_playing_hilbert();
    unsigned first = male ? 209 : 218;
    if (arc == 48 && file >= first && file < first + 9)
        return 6000 + id * 9 + file - first;
    if (arc == 39) {
        if (file == 36)
            return 256 + id * 17;
        if (file == 50 || file == 51)
            return 800;
        if ((file >= 8 && file <= 14) || (file >= 18 && file <= 23))
            return 257 + id * 17 + file - 8;
    }
    if (arc == 72) {
        first = (male ? 0 : 8) + (file >= 72 ? 72 : 0);
        if (file >= first && file < first + 8)
            return 512 + id * 8 + file - first;
    }
    if (arc == 132) {
        static const u8 faces[32][3] = {
            [0] = {2, 18, 56}, [2] = {163, 164, 166}, [4] = {201, 202, 204}, [6] = {3, 20, 60},
            [7] = {5, 24, 68}, [8] = {4, 22, 64},     [23] = {0, 14, 44},    [31] = {170, 171, 173},
        };
        if (!faces[id][1])
            return UNWRITTEN_STYLE_DEFAULT_FILE;
        if (male && file >= UNWRITTEN_BW1_XTRANS_GFX_BASE) {
            u32 part = file - UNWRITTEN_BW1_XTRANS_GFX_BASE;
            if (part == 20)
                return faces[id][0];
            if (part == 28 || part == 29)
                return faces[id][1] + part - 28;
            if (part >= 51 && part <= 54)
                return faces[id][2] + part - 51;
        }
        if (file == (male ? 2u : 1u))
            return faces[id][0];
        first = male ? 18 : 16;
        if (file >= first && file < first + 2)
            return faces[id][1] + file - first;
        first = male ? 56 : 52;
        if (file >= first && file < first + 4)
            return faces[id][2] + file - first;
    }
    return UNWRITTEN_STYLE_DEFAULT_FILE;
}

typedef struct {
    uint32_t pixels[240][400];
    u16 palette[16], cardColors[256];
    u8 frames[12][512], card[110][64];
    u8 glyph[96][128];
    GlyphInfo metrics[96];
    unsigned cursor, direction, tick, top;
    u8 bar[128], icons[3456];
    u16 barColors[16], iconColors[48];
    u16 barMap[96];
    struct {
        u16 colors[16];
        u8 face[512];
    } mini[NELEMS(hilbert)];
} FittingRoom;
static FittingRoom *room;
static const Outfit *pending;

#define INK 0x303040ffu
#define WHITE 0xffffffffu
#define BLACK 0x101018ffu

static void box(int x, int y, int w, int h, u32 color)
{
    for (int row = y; row < y + h; row++)
        for (int col = x; col < x + w; col++)
            room->pixels[row][col] = color;
}

static void cache_font(Font *font)
{
    u8 letter, shadow, bg;
    GFL_TextRndGetGlobalColors(&letter, &shadow, &bg);
    GFL_TextRndInitColorIndexLUT();
    for (int i = 0; i < 95; i++)
        GFL_FontGetGlyph(font, i + 32, room->glyph[i], &room->metrics[i]);
    GFL_TextRndUpdateColorIndexLUT(letter, shadow, bg);
}

static void label(int x, int y, const char *s, u32 color, bool centered)
{
    if (centered) {
        int width = 0;
        for (const char *p = s; *p; p++)
            width += room->metrics[*p - 32].advance;
        x -= width / 2;
    }
    for (; *s; s++) {
        int id = *s - 32;
        GlyphInfo m = room->metrics[id];
        for (int j = 0; j < m.height && j < 16; j++)
            for (int i = 0; i < m.width; i++) {
                unsigned off = (j / 8 * 2 + i / 8) * 32 + (j % 8) * 4 + (i % 8) / 2;
                int v = (room->glyph[id][off] >> (4 * (i & 1))) & 15;
                if (v)
                    room->pixels[y + j][x + m.x + i] = v == 1         ? color
                                                       : color == INK ? 0x98f8ffff
                                                                      : 0x182030ff;
            }
        x += m.advance;
    }
}

static u32 rgb(u16 c)
{
    return ((u32)(c & 31) << 27) | ((u32)(c & 992) << 14) | ((u32)(c & 31744) << 1) | 255u;
}

// The common touch bar icons use 4bpp Nitro tiles.
static u32 tile(const u8 *chars, const u16 *palette, u16 entry, int x, int y)
{
    int col = (x & 7) ^ ((entry & 1024) ? 7 : 0), row = (y & 7) ^ ((entry & 2048) ? 7 : 0);
    int index = (chars[(entry & 1023) * 32 + row * 4 + col / 2] >> ((col & 1) * 4)) & 15;
    return index ? rgb(palette[(entry >> 12) * 16 + index]) : 0;
}

static void load_case(void)
{
    GFL_ArcSystemReadRange(room->bar, 82, 28, 48, sizeof(room->bar));
    GFL_ArcSystemReadRange(room->barColors, 82, 27, 40, sizeof(room->barColors));
    GFL_ArcSystemReadRange(room->barMap, 82, 29, 36 + 21 * 64, sizeof(room->barMap));
    GFL_ArcSystemReadRange(room->icons, 82, 20, 48, sizeof(room->icons));
    GFL_ArcSystemReadRange(room->iconColors, 82, 19, 40, sizeof(room->iconColors));
    for (unsigned i = 0; i < count(); i++) {
        const Outfit *o = wardrobe() + i;
        if (!earned(o))
            continue;
        GFL_ArcSystemReadRange(room->mini[i].colors, 39, 801 + o->look, 0, 32);
        GFL_ArcSystemReadRange(room->mini[i].face, 39, 801 + o->look, 32 + 3 * 512, 512);
    }
}

static void preview(void)
{
    const Outfit *o = wardrobe() + room->cursor;
    room->tick = 0;
    room->top = room->cursor / 5 * 5;
    if (!earned(o))
        return;
    GFL_ArcSystemReadRange(room->palette, 39, 801 + o->look, 0, sizeof(room->palette));
    GFL_ArcSystemReadRange(room->frames, 39, 801 + o->look, sizeof(room->palette), sizeof(room->frames));
    // Packed Trainer Card NCGR and NCLR payloads, without the Nitro headers.
    GFL_ArcSystemReadRange(room->card, 39, 256 + 17 * o->look, 48, sizeof(room->card));
    GFL_ArcSystemReadRange(room->cardColors, 39, 257 + 17 * o->look, 40, sizeof(room->cardColors));
}

static void models(void)
{
    // Card screen 800 has one blank tile before each row of ten 8bpp tiles.
    for (int y = 0; y < 80; y++)
        for (int x = 0; x < 80; x++) {
            u8 index = room->card[1 + y / 8 * 11 + x / 8][y % 8 * 8 + x % 8];
            if (index)
                box(20 + x * 2, 48 + y * 2, 2, 2, rgb(room->cardColors[index]));
        }
    static const u8 walk[] = {0, 1, 0, 2}, facing[] = {1, 3, 0, 2};
    const u8 *pixels = room->frames[3 * facing[room->direction] + walk[(room->tick / 12) % 4]];
    for (int i = 0; i < 1024; i++) {
        int index = (pixels[i / 2] >> (4 * (i % 2))) & 15;
        if (index)
            box(268 + 2 * (i % 32), 83 + 2 * (i / 32), 2, 2, rgb(room->palette[index]));
    }
}

static void icon(int x, int id)
{
    // Common touch-bar icons are 24x24 OBJ cells with a four-tile pitch.
    for (int j = 0; j < 30; j++)
        for (int i = 0; i < 30; i++) {
            int u = i * 4 / 5, v = j * 4 / 5;
            u32 c = tile(room->icons, room->iconColors, id * 16 + v / 8 * 4 + u / 8, u, v);
            if (c)
                room->pixels[210 + j][x + i] = c;
        }
}

#define GOLD 0xffc858ffu
#define CREAM 0xfff0c0ffu
#define NIGHT 0x201830ffu

static void sparkle(int x, int y, int r)
{
    box(x - r, y, 2 * r + 1, 1, WHITE);
    box(x, y - r, 1, 2 * r + 1, WHITE);
    box(x - 1, y - 1, 3, 3, WHITE);
}

static void hanger(int x, int y, u32 c)
{
    box(x - 3, y, 7, 2, c);
    box(x - 5, y + 2, 2, 3, c);
    box(x + 3, y + 2, 2, 5, c);
    box(x, y + 6, 4, 2, c);
    box(x - 1, y + 8, 2, 4, c);
    for (int i = 0; i < 7; i++) {
        box(x - i * 3 - 3, y + 11 + i, 4, 2, c);
        box(x + i * 3, y + 11 + i, 4, 2, c);
    }
    box(x - 21, y + 19, 42, 2, c);
}

static void stitches(int x, int y, int width, u32 color)
{
    for (int i = 0; i + 4 <= width; i += 7)
        box(x + i, y, 4, 1, color);
}

static int curtain_width(int y)
{
    return 17 + (y < 122 ? (122 - y) * (122 - y) / 360 : (y - 122) / 6);
}

static void stage(bool owned)
{
    static const u32 velvet[] = {0x481838ff, 0x802048ff, 0xb83050ff, 0xd84860ff,
                                 0xb83050ff, 0x982048ff, 0x681838ff};
    box(0, 0, 400, 240, NIGHT);
    for (int y = 0; y < 240; y += 4)
        for (int x = 202 + (y % 8); x < 398; x += 8)
            box(x, y, 3, 2, 0x302440ff);
    for (int y = 0; y < 210; y++) {
        int width = curtain_width(y);
        for (int x = 0; x < width; x++) {
            u32 color = (y >= 117 && y < 125) ? GOLD : velvet[((x * 21) / width) % 7];
            room->pixels[y][x] = room->pixels[y][199 - x] = color;
        }
        int corner = y < 40 ? (40 - y) * (40 - y) / 64 : 0;
        int rim = width + corner;
        box(width, y, 200 - 2 * width, 1, 0xb87038ff);
        box(rim + 1, y, 198 - 2 * rim, 1, GOLD);
        box(rim + 2, y, 196 - 2 * rim, 1, 0x804830ff);
        if (y < 11)
            continue;
        for (int x = rim + 13; x < 187 - rim; x++) {
            int band = (2 * x + y) % 142;
            room->pixels[y][x] = band < 9 || (band > 15 && band < 43) ? 0xe0f8ffff : 0xb8e0f0ff;
        }
    }
    for (int y = 51; y < 185; y += 22) {
        int inset = curtain_width(y) + 7;
        for (int i = 0; i < 2; i++) {
            int x = i ? 199 - inset : inset;
            box(x - 3, y - 2, 7, 5, GOLD);
            box(x - 2, y - 3, 5, 7, CREAM);
            box(x - 1, y - 2, 3, 3, WHITE);
        }
    }
    for (int y = 0; y < 30; y++)
        for (int x = 0; x < 200; x++)
            room->pixels[210 + y][x] = (((x + 32) / (24 + y / 3) + y / 10) & 1) ? 0x483048ff : 0x704858ff;
    box(0, 207, 200, 3, GOLD);
    for (int y = -8; y <= 8; y++) {
        int w = 70 - y * y;
        box(100 - w, 211 + y, w * 2, 1, 0x683050ff);
        box(100 - w, 207 + y, w * 2, 1, y == 8 ? GOLD : 0xb84060ff);
    }
    sparkle(51, 61, 4);
    sparkle(144, 42, 6);
    sparkle(155, 64, 3);
    box(199, 0, 2, 240, GOLD);
    box(205, 8, 190, 32, 0x983050ff);
    stitches(210, 11, 180, CREAM);
    stitches(210, 36, 180, CREAM);
    hanger(232, 13, CREAM);
    label(264, 16, "STYLE CASE", WHITE, false);
    stitches(210, 77, 180, 0xb09078ff);
    stitches(210, 174, 180, 0xb09078ff);
    if (owned) {
        box(269, 144, 62, 4, 0x685478ff);
        box(279, 148, 42, 2, 0x483858ff);
        models();
    } else {
        hanger(100, 97, INK);
        for (int i = 0; i < 5; i++) {
            box(92 + i * 3, 128, 3, 3, INK);
            box(92 + i * 3, 140, 3, 3, INK);
        }
        box(104, 131, 4, 9, INK);
        box(89, 131, 4, 5, INK);
        box(97, 141, 4, 7, INK);
        box(97, 152, 4, 4, INK);
    }
}

static void garment(int x, unsigned i, unsigned wearing)
{
    bool selected = i == room->cursor, visible = earned(wardrobe() + i);
    int y = selected ? 40 : 47;
    u32 trim = selected ? GOLD : visible ? 0x90d8d8ff : 0x807890ff;
    u32 cloth = selected ? 0x903050ff : visible ? 0x285870ff : 0x453858ff;
    hanger(x, 24, trim);
    box(x - 1, 34, 2, y - 31, trim);
    for (int j = 0; j < 100; j++) {
        int w = j < 12 ? 8 + j * 2 : j > 95 ? 28 - (j - 95) : 28;
        box(x - w, y + j, w * 2, 1, NIGHT);
        box(x - w + 1, y + j, w * 2 - 2, 1, trim);
        if (j > 2 && j < 97)
            box(x - w + 3, y + j, w * 2 - 6, 1, cloth);
    }
    for (int j = 17; j < 92; j += 6) {
        box(x - 23, y + j, 1, 3, trim);
        box(x + 22, y + j, 1, 3, trim);
    }
    box(x - 4, y + 6, 8, 3, trim);
    if (visible) {
        const u8 *face = room->mini[i].face;
        for (int j = 0; j < 1024; j++) {
            int idx = (face[j / 2] >> (4 * (j % 2))) & 15;
            if (idx)
                box(x - 32 + j % 32 * 2, y + 10 + j / 32 * 2, 2, 2, rgb(room->mini[i].colors[idx]));
        }
    } else {
        box(x - 7, y + 34, 14, 12, trim);
        box(x - 4, y + 37, 8, 8, cloth);
        box(x - 10, y + 43, 20, 15, trim);
        box(x - 2, y + 47, 4, 7, cloth);
    }
    char number[8];
    snprintf(number, sizeof(number), "%02u", i + 1);
    stitches(x - 19, y + 73, 39, trim);
    label(x, y + 77, number, selected ? CREAM : WHITE, true);
    if (i == wearing) {
        box(x + 8, y + 10, 16, 14, 0x186860ff);
        for (int j = 0; j < 4; j++)
            box(x + 10 + j, y + 16 + j, 2, 2, WHITE);
        for (int j = 0; j < 7; j++)
            box(x + 14 + j, y + 19 - j, 2, 2, WHITE);
    }
    if (selected)
        for (int j = 0; j < 7; j++)
            box(x - j, y + 102 + j, 1 + j * 2, 1, GOLD);
}

static void draw(GameData *game, bool redrawList)
{
    static const char *when[] = {"Original", "Act I", "Act II", "Act III", "Postgame"};
    const Outfit *list = wardrobe(), *o = list + room->cursor;
    unsigned total = count(), have = 0, wearing = current();
    bool owned = earned(o), ready = !owned && can_search(o, game);
    char line[48];
    stage(owned);
    label(300, 51, owned ? o->name : when[o->act], CREAM, true);
    if (!owned)
        label(300, 151, ready ? "Available here" : "Locked", WHITE, true);
    label(300, 185, o->hint, WHITE, true);
    label(300, 209,
          owned   ? (wearing == room->cursor ? "Wearing" : "Preview")
          : ready ? (o->trainer ? "Challenge the Trainer!" : "Search here!")
                  : "Find this outfit.",
          GOLD, true);
    NitroPort_CutsceneOverlayPresent(&room->pixels[0][0]);
    if (!redrawList)
        return;
    box(0, 0, 320, 210, NIGHT);
    for (int i = 0; i < 320; i += 8)
        box(i, 0, 3, 159, 0x302440ff);
    box(0, 0, 320, 23, 0x483858ff);
    label(10, 4, list->name, WHITE, false);
    for (unsigned i = 0; i < (total + 4) / 5; i++)
        box(140 + 12 * i, 9, 8, 5, i == room->top / 5 ? GOLD : 0x887890ff);
    for (unsigned i = 1; i < total; i++)
        have += earned(list + i);
    snprintf(line, sizeof(line), "%u / %u", have, total - 1);
    label(280, 4, line, CREAM, true);
    box(0, 27, 320, 6, 0x907078ff);
    box(0, 28, 320, 2, CREAM);
    for (unsigned i = room->top; i < room->top + 5 && i < total; i++)
        garment(36 + 62 * (i - room->top), i, wearing);
    box(0, 159, 320, 51, 0x483858ff);
    stitches(5, 162, 310, 0xbb98a8ff);
    stitches(5, 206, 310, 0xbb98a8ff);
    label(160, 168, owned ? o->name : when[o->act], CREAM, true);
    label(160, 186, owned ? (wearing == room->cursor ? "Wearing" : "Try on this outfit") : o->hint, WHITE,
          true);
    for (int y = 210; y < 240; y++)
        for (int x = 0; x < 320; x++) {
            int u = x * 4 / 5, v = (y - 210) * 4 / 5;
            u32 c = tile(room->bar, room->barColors, room->barMap[v / 8 * 32 + u / 8], u, v);
            room->pixels[y][x] = c ? c : BLACK;
        }
    icon(0, 4);
    icon(55, 5);
    label(42, 217, "Page", WHITE, true);
    if (!owned)
        label(164, 217, ready ? (o->trainer ? "A  Battle" : "A  Search") : "Locked", WHITE, true);
    else if (room->cursor == wearing)
        label(164, 217, "A  OK", WHITE, true);
    icon(250, 0);
    icon(290, 1);
    NitroPort_CutsceneLowerPresent(&room->pixels[0][0], 400);
}

BOOL unwritten_style_open(GameData *game, Font *font)
{
    if (room || GFL_ArcSystemGetDataMax(39) < 833)
        return FALSE;
    room = calloc(1, sizeof(*room));
    if (!room || !NitroPort_CutsceneOverlayBegin()) {
        free(room);
        room = NULL;
        return FALSE;
    }
    if (!NitroPort_CutsceneLowerBegin()) {
        NitroPort_CutsceneOverlayEnd();
        free(room);
        room = NULL;
        return FALSE;
    }
    cache_font(font);
    load_case();
    GFL_SoundSEPlay(SEQ_SE_DECIDE2);
    room->cursor = current();
    preview();
    draw(game, true);
    return TRUE;
}

int unwritten_style_update(GameData *game, u32 keys)
{
    int result = STYLE_BROWSE;
    u32 x, y;
    unsigned next = room->cursor, total = count();
    if (GFL_HIDGetTouchPressedPoint(&x, &y)) {
        x = x * 5 / 4;
        y = y * 5 / 4;
        if (y >= 210) {
            if (x >= 245)
                keys = PAD_BUTTON_B;
            else if (x < 90)
                keys = x < 45 ? PAD_KEY_UP : PAD_KEY_DOWN;
            else
                keys = PAD_BUTTON_A;
        } else if (y >= 34 && y < 150 && x >= 5 && x < 315) {
            unsigned hit = room->top + (x - 5) / 62;
            if (hit < total)
                next = hit;
            if (hit == room->cursor && earned(wardrobe() + hit))
                keys = PAD_BUTTON_R;
        }
    }
    const Outfit *o = wardrobe() + room->cursor;
    if (keys & PAD_KEY_RIGHT)
        next = (next + 1) % total;
    else if (keys & PAD_KEY_LEFT)
        next = (next + total - 1) % total;
    else if (keys & (PAD_KEY_UP | PAD_KEY_DOWN)) {
        unsigned pages = (total + 4) / 5;
        unsigned page = (room->top / 5 + ((keys & PAD_KEY_DOWN) ? 1 : pages - 1)) % pages;
        next = page * 5 + room->cursor % 5;
        if (next >= total)
            next = total - 1;
    }
    bool moved = next != room->cursor;
    if (keys & PAD_BUTTON_B) {
        GFL_SoundSEPlay(SEQ_SE_CLOSE1);
        result = STYLE_CANCEL;
    } else if (moved) {
        room->cursor = next;
        preview();
        GFL_SoundSEPlay(SEQ_SE_SELECT1);
    } else if (keys & (PAD_BUTTON_L | PAD_BUTTON_R)) {
        room->direction = (room->direction + ((keys & PAD_BUTTON_L) ? 3 : 1)) % 4;
        GFL_SoundSEPlay(SEQ_SE_SELECT1);
    } else if (keys & PAD_BUTTON_A) {
        GFL_SoundSEPlay(earned(o) || can_search(o, game) ? SEQ_SE_DECIDE1 : SEQ_SE_BEEP);
        if (earned(o)) {
            *equipped() = room->cursor;
            result = STYLE_CLOSE;
        } else if (can_search(o, game)) {
            if (o->trainer) {
                pending = o;
                result = STYLE_CLOSE;
            } else {
                award(o, false);
                preview();
                memcpy(room->mini[room->cursor].colors, room->palette, sizeof(room->palette));
                memcpy(room->mini[room->cursor].face, room->frames[3], sizeof(room->frames[3]));
            }
        }
    }
    if (result != STYLE_BROWSE) {
        NitroPort_CutsceneLowerEnd();
        NitroPort_CutsceneOverlayEnd();
        free(room);
        room = NULL;
    } else if (keys || moved || (earned(o) && ++room->tick % 12 == 0))
        draw(game, moved || (keys & PAD_BUTTON_A));
    return result;
}

GameEvent *unwritten_style_battle(GameSystem *gsys, Field *field, GameData *game)
{
    const Outfit *o = pending;
    pending = NULL;
    if (!o || !here(o, game) || earned(o))
        return NULL;
    return EventTrainerBattleCall_Create(gsys, field, getBattleType(o->trainer), 0, o->trainer, 0, 1);
}
