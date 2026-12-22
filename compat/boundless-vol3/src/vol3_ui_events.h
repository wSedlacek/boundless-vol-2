#ifndef VOL3_UI_EVENTS_H
#define VOL3_UI_EVENTS_H

#include "types.h"
#include "struct_decls.h"

/*
 * Native Gen 5 in-world dialogue + ME fanfare announcements for Boundless Vol. 3
 * trilogy milestones (Desert Resort Ancient Key Stone discovery, BW1 Gym Mega Stone
 * awards, and Post-Iris Act III Full PC Vault Reunion).
 */
void vol3_ui_queue_announcement(u32 meId, const char *page1, const char *page2);
void vol3_ui_events_tick(Field *field);

#endif /* VOL3_UI_EVENTS_H */
