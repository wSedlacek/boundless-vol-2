#ifndef UNWRITTEN_FRACTURE_UI_H
#define UNWRITTEN_FRACTURE_UI_H

#include <stdbool.h>
#include <stdint.h>

#if !defined(BB2_HOST_TEST)
#include "types.h"
#include "struct_decls.h"
#endif

#ifdef __cplusplus
extern "C" {
#endif

#if !defined(BB2_HOST_TEST)

/* Panels 03-04: Native 400x240 BW2 Unova Pokedex Owner-ID Lockout close-up.
 * Plays immediately after Ghetsis's mid-battle lockout fades to black and
 * before Giant Chasm Cave (z=604) resumes. */
GameEvent *unwritten_fracture_ui_create_lockout_event(GameSystem *gsys);

/* Panel 08: In-cavern route-aware dragon roar & bolt/flare surge rendered
 * alpha-blended directly over live Giant Chasm (z=604) after Ghetsis's
 * dialogue closes and before he retreats north. */
GameEvent *unwritten_fracture_ui_create_dragon_surge_event(GameSystem *gsys);

/* Panel 10: Subtle drifting pixel-art emerald leaf & sparkles over live
 * Giant Chasm (z=604) during N's quiet recognition beat. */
void unwritten_fracture_ui_start_celebi_leaf(GameSystem *gsys);
void unwritten_fracture_ui_stop_celebi_leaf(void);

/* Panel 11: opens the real Pokedex on both screens, where its glass cracks and the damage runs down
 * into the ball cover. Ends black. The field must be closed. */
GameEvent *unwritten_fracture_ui_create_snap_event(GameSystem *gsys);

/* The damage over pokedex_open.c's cover: the scratch from Chargestone Cave on, and the cracks from the fracture
 * until Rosa's vault opens. begin does nothing when the Pokedex is whole, and the rest does nothing without begin. */
void unwritten_dex_cracks_begin(void);
void unwritten_dex_cracks_end(void);
/* lit: the screens are not fading. slide: DS pixels the cover has moved. zoom: frames of the zoom after it. */
void unwritten_dex_cracks_update(bool lit, int slide, int zoom);
/* Call right after the cover's own backgrounds move, or the two part by a frame. */
void unwritten_dex_cracks_vblank(void);
/* While snapping, the Pokedex takes no input. Call snap once a frame until it returns true. */
bool unwritten_dex_cracks_snapping(void);
bool unwritten_dex_cracks_snap(void);
#endif

#ifdef __cplusplus
}
#endif

#endif /* UNWRITTEN_FRACTURE_UI_H */
