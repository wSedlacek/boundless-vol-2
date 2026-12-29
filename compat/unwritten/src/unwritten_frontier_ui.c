#include "unwritten_frontier_ui.h"
#include "constants/arc.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/archive/archive_arc_util.h"
#include "gfl/gfl_graphics.h"
#include "gfl/graphics/graphics_bg_system.h"
#include "gfl/graphics/graphics_bmp_window.h"
#include "gfl/heap/heap.h"
#include "pml/pml_pokemon_icon.h"
#include "pml/pml_pokemon_party.h"
#if defined(SDK_PORT_3DS)
#include "port_wide_layout.h"
#endif
#include <nitro/gx.h>
#include <string.h>

#if defined(SDK_PORT_3DS)
static const short kFrontierDefaultWideMain[][8] = {
    WIDE_FILL(WIDE_BG(1), 0, 192, -32, 0, 0),
    WIDE_FILL(WIDE_BG(1), 0, 192, 256, 288, 255),
    WIDE_MOVE(WIDE_BG(1), 0, 192, 0, 256, 0),
};
#endif

// Outside a 256x192 board the widescreen compositor still shows the field.
int unwritten_frontier_hide_field(void)
{
    int planes = GX_GetVisiblePlane();
    GX_SetVisiblePlane(GX_PLANEMASK_BG1);
#if defined(SDK_PORT_3DS)
    WIDE_LAYOUT(WIDE_ENGINE_MAIN, kFrontierDefaultWideMain);
#endif
    return planes;
}

void unwritten_frontier_restore_field(int planes)
{
#if defined(SDK_PORT_3DS)
    WIDE_LAYOUT_NONE(WIDE_ENGINE_MAIN);
#endif
    GX_SetVisiblePlane(planes);
}

static unsigned nearest_color(const u16 *palette, unsigned color)
{
    unsigned best = 1, distance = 4096;
    for (unsigned i = 1; i < 16; i++) {
        unsigned diff = 0;
        for (unsigned shift = 0; shift <= 10; shift += 5) {
            int d = (int)((palette[i] >> shift) & 31) - (int)((color >> shift) & 31);
            diff += d * d;
        }
        if (diff < distance) {
            distance = diff;
            best = i;
        }
    }
    return best;
}

// The field layer has one palette per 8x8 tile. Preserve each party icon's
// original colors and use free entries for the board behind its silhouette.
bool unwritten_frontier_icon(BmpWindow *window, unsigned x, unsigned y, unsigned dstBank,
                        unsigned species, unsigned form, const u16 *backdrop)
{
    if (!window || !species || !backdrop || x > 28 || y > 20 || dstBank >= 16) return false;
    GFLBitmap *bmp = BmpWindow_GetBitmap(window);
    if (bmp->width != 256 || bmp->height != 192 || bmp->tileSize != 32) return false;
    ArcTool *arc = GFL_ArcSystemCreateFileHandle(ARCID_POKEICON, HEAPID_GAME_EVENT);
    if (!arc) return false;
    NNSG2dPaletteData *data = NULL;
    void *palFile = GFL_G2DIOReadNCLRArc(arc, PokemonIcon_GetPaletteFile(), &data, HEAPID_GAME_EVENT);
    bool ok = false;
    NNSG2dCharacterData *ch = NULL;
    u32 fileId = PokemonParty_GetIconIndex(species, form, 0, FALSE);
    void *file = GFL_G2DIOReadOBJNCGRArc(arc, fileId, FALSE, &ch, HEAPID_GAME_EVENT);
    if (palFile && data && data->pRawData && data->szByte >= 96 && file &&
        ch && ch->pRawData && ch->szByte >= 512) {
        const u16 *colors = data->pRawData;
        unsigned bank = PokemonIcon_GetPalette(species, form, 0, FALSE);
        u16 palette[16];
        memcpy(palette, colors + (bank < 3 ? bank : 0) * 16, sizeof(palette));
        u8 *icon = ch->pRawData;
        unsigned used = 1;
        for (unsigned i = 0; i < 512; i++) used |= (1u << (icon[i] & 15)) | (1u << (icon[i] >> 4));
        u8 lookup[16] = {0};
        for (unsigned row = 0; row < 4; row++) {
            u8 *dst = bmp->pixels + ((y + row) * 32 + x) * 32;
            for (unsigned j = 0; j < 128; j++) {
                u8 pair = icon[row * 128 + j];
                for (unsigned shift = 0; shift <= 4; shift += 4) {
                    if ((pair >> shift) & 15) continue;
                    unsigned bg = (dst[j] >> shift) & 15;
                    if (!lookup[bg]) {
                        unsigned free = 1;
                        while (free < 16 && (used & (1u << free))) free++;
                        if (free < 16) {
                            palette[free] = backdrop[bg];
                            used |= 1u << free;
                            lookup[bg] = free;
                        } else {
                            lookup[bg] = nearest_color(palette, backdrop[bg]);
                        }
                    }
                    pair |= lookup[bg] << shift;
                }
                dst[j] = pair;
            }
        }
        GFL_BGSystemUploadStdPalette(1, palette, 32, dstBank * 32);
        GFL_BGSystemSetScriptPaletteNumber(1, x, y, 4, 4, dstBank);
        ok = true;
    }
    if (file) GFL_HeapFree(file);
    if (palFile) GFL_HeapFree(palFile);
    GFL_ArcToolFree(arc);
    return ok;
}
