/* Feed the actual runtime decoder the NARC records from check_boundless_animations.py. */
#define BB2_ANIMATION_HOST
#include "bb2_move_animation.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    Bb2MoveRoute routes[BB2_ANIM_TABLE_ROWS];
    assert(fread(routes, sizeof(routes), 1, stdin) == 1);
    for (unsigned i = 0; i < BB2_ANIM_TABLE_ROWS; ++i) {
        uint16_t base, script;
        bb2_resolve_route(routes, routes[i].move, &base, &script);
        assert(base <= 559 && (base == routes[i].base || routes[i].move == 604));
        assert(script == (routes[i].script ? routes[i].script : routes[i].base));
    }
    uint32_t id, len;
    while (fread(&id, sizeof(id), 1, stdin)) {
        assert(bb2_asset_id(id));
        assert(fread(&len, sizeof(len), 1, stdin) == 1 && len <= 256*1024);
        uint8_t *data = malloc(len);
        assert(data && fread(data, len, 1, stdin) == 1);
        if (!bb2_animation_valid(data, len)) {
            fprintf(stderr, "Invalid B2MA member %u\n", id);
            return 1;
        }
        const Bb2Animation *a = (const Bb2Animation *)data;
        for (int side = 0; side < 2; ++side) {
            unsigned n = a->frames[side];
            if (!n) continue;
            const Bb2Frame *frames = (const Bb2Frame *)(data + a->track[side]);
            const Bb2Object *objects = (const Bb2Object *)(frames + n);
            const Bb2Layer *layers = (const Bb2Layer *)(data + a->scene[side]);
            for (unsigned j = 0; j < n; ++j) {
                for (unsigned k = 0; k < frames[j].count; ++k) {
                    int cell = objects[frames[j].first+k].cell;
                    assert(cell >= 254 || cell < a->cells);
                }
                for (unsigned k = 2*j; k < 2*j+2; ++k)
                    assert(layers[k].layer >= 254 || layers[k].layer < a->layers);
            }
        }
        free(data);
    }
    return 0;
}
