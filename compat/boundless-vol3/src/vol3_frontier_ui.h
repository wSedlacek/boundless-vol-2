#ifndef VOL3_FRONTIER_UI_H
#define VOL3_FRONTIER_UI_H
#include "types.h"
#include "struct_decls.h"
#include <stdbool.h>

int vol3_frontier_hide_field(void);
void vol3_frontier_restore_field(int planes);

// Call after FlushMap on a full-screen BG1 window. x and y are tile coordinates.
// The caller owns the chosen palette bank and restores it when leaving the menu.
bool vol3_frontier_icon(BmpWindow *window, unsigned x, unsigned y, unsigned bank,
                        unsigned species, unsigned form, const u16 *backdrop);
#endif
