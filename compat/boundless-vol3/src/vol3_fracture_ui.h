#ifndef VOL3_FRACTURE_UI_H
#define VOL3_FRACTURE_UI_H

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
GameEvent *vol3_fracture_ui_create_lockout_event(GameSystem *gsys);

/* Panel 08: In-cavern route-aware dragon roar & bolt/flare surge rendered
 * alpha-blended directly over live Giant Chasm (z=604) after Ghetsis's
 * dialogue closes and before he retreats north. */
GameEvent *vol3_fracture_ui_create_dragon_surge_event(GameSystem *gsys);

/* Panel 10: Subtle drifting pixel-art emerald leaf & sparkles over live
 * Giant Chasm (z=604) during N's quiet recognition beat. */
void vol3_fracture_ui_start_celebi_leaf(GameSystem *gsys);
void vol3_fracture_ui_stop_celebi_leaf(void);

/* Panel 11: Native 400x240 BW2 Red Pokedex hardware shutter + corner scratch
 * + cyan crystalline frost cracks + DS scanline tear -> instant hard cut to
 * pure black right before Vault #2 save & soft reset to Title Screen. */
GameEvent *vol3_fracture_ui_create_snap_event(GameSystem *gsys);
#endif

#ifdef __cplusplus
}
#endif

#endif /* VOL3_FRACTURE_UI_H */
