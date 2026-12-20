#ifndef BB2_MOVE_ANIMATION_H
#define BB2_MOVE_ANIMATION_H

#include <stdint.h>
#include <stdbool.h>

/* Only StartMove tags IDs. The VM also receives unrelated battle effects
 * (including throws) whose numbers overlap the extended move range. */
#define BB2_MOVE_TAG 0x8000u
#define BB2_ANIM_TABLE_FILE 1016
#define BB2_ANIM_TABLE_OFFSET 26516
#define BB2_ANIM_TABLE_ROWS 263

typedef struct {
    uint16_t move, base, script;
} Bb2MoveRoute;

static inline void bb2_resolve_route(const Bb2MoveRoute *routes, uint16_t id,
                                     uint16_t *base, uint16_t *script) {
    *base = *script = id;
    if (id <= 559) return;
    *base = *script = 1;
    for (unsigned i = 0; i < BB2_ANIM_TABLE_ROWS; ++i) {
        const Bb2MoveRoute *r = &routes[i];
        if (!r->move) break;
        if (r->move != id) continue;
        /* 604 uses placeholder slots 580/581. 678 uses script zero. */
        if (r->base <= 559) *base = r->base;
        *script = *base;
        if (r->script == 581 || (r->script >= 601 && r->script <= 991 && (r->script & 1)))
            *script = r->script;
        return;
    }
}

static inline bool bb2_asset_id(uint32_t id) {
    return (id >= 602 && id <= 1006 && !(id & 1)) || id == 1007 || id == 1008;
}

typedef struct {
    uint32_t format, pixels, bytes, palette, colors;
    uint16_t width, height;
} Bb2Backdrop;

typedef struct {
    uint32_t magic;
    uint16_t version, ticks, frames[2];
    uint32_t track[2], format;
    uint16_t size, cells;
    uint32_t pixels, bytes, palette, colors, layers, backgrounds;
    uint32_t scene[2], sound[2], atlas;
} Bb2Animation;

typedef struct {
    uint16_t first, count;
} Bb2Frame;

typedef struct {
    int16_t x, y;
    uint16_t angle;
    uint8_t cell, opacity, sx, sy, flags, order;
} Bb2Object;

typedef struct {
    uint16_t x, y, w, h;
    int16_t left, top, right, bottom;
} Bb2Cell;

typedef struct {
    uint8_t layer, opacity;
    int16_t x, y;
    uint8_t tint[6];
} Bb2Layer;

typedef struct {
    uint16_t frame, sequence;
    uint8_t volume, pitch, reserved[2];
} Bb2Cue;

static inline bool bb2_range(uint32_t len, uint32_t off, uint32_t count, uint32_t stride) {
    return !(off & 3) && off <= len && count <= (len - off) / stride;
}

static inline bool bb2_texture_valid(uint32_t len, uint32_t fmt, uint32_t tex, uint32_t bytes,
                                     uint32_t pal, uint32_t colors) {
    if (!bytes) return !fmt && !colors;
    unsigned mode = (fmt >> 26) & 7;
    return (mode == 1 || mode == 3 || mode == 4 || mode == 6) && colors && colors <= 512 && !(bytes & 7) && !(colors & 7)
        && bb2_range(len, tex, bytes, 1) && bb2_range(len, pal, colors, 1);
}

/* Validate every variable offset before exposing archive data to the GX
 * uploader or the per-frame player. Both tracks share the same atlas. */
static inline bool bb2_animation_valid(const void *data, uint32_t len) {
    const uint8_t *p = data;
    const Bb2Animation *a = data;
    if (!a || len < sizeof(*a) || a->magic != 0x414d3242 || a->version != 4 || !a->ticks ||
        !a->frames[0] || a->size > 256 || a->layers > 3 || !bb2_range(len, a->atlas, a->cells, sizeof(Bb2Cell)) ||
        !bb2_range(len, a->backgrounds, a->layers, sizeof(Bb2Backdrop)) ||
        !bb2_texture_valid(len, a->format, a->pixels, a->bytes, a->palette, a->colors)) return false;
    const Bb2Backdrop *bg = (const Bb2Backdrop *)(p + a->backgrounds);
    for (unsigned i = 0; i < a->layers; ++i)
        if (bg[i].width > 1024 || bg[i].height > 1024 ||
            !bb2_texture_valid(len, bg[i].format, bg[i].pixels, bg[i].bytes, bg[i].palette, bg[i].colors & 65535))
            return false;
    for (unsigned side = 0; side < 2; ++side) {
        unsigned n = a->frames[side], off = a->track[side], snd = a->sound[side];
        if (!n) continue;
        if (!bb2_range(len, off, n, sizeof(Bb2Frame)) || !bb2_range(len, a->scene[side], n, 2*sizeof(Bb2Layer))
            || !bb2_range(len, snd, 1, 4) || !bb2_range(len, snd+4, *(const uint32_t *)(p+snd), sizeof(Bb2Cue)))
            return false;
        const Bb2Frame *frames = (const Bb2Frame *)(p + off);
        for (unsigned j = 0; j < n; ++j)
            if (!bb2_range(len, off + n*sizeof(Bb2Frame), frames[j].first + frames[j].count, sizeof(Bb2Object)))
                return false;
    }
    return true;
}

#ifndef BB2_ANIMATION_HOST
#include "types.h"
#include "system/game/game_vm.h"
#include "pml/pml_multi_cell_sprite.h"
void bb2_animation_route(u16 id, u16 *base, u16 *script);
BOOL bb2_animation_start(VM *vm, u32 attacker, u32 defender);
void bb2_animation_stop(void);
void bb2_animation_draw(BOOL front);
void bb2_animation_pose(MultiCellSprite *sprite, int pos, BOOL restore);
#endif
#endif
