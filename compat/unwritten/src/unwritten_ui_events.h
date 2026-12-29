#ifndef UNWRITTEN_UI_EVENTS_H
#define UNWRITTEN_UI_EVENTS_H

#include "types.h"
#include "struct_decls.h"

/*
 * Native Gen 5 in-world dialogue + ME fanfare announcements for Pokémon Unwritten
 * trilogy milestones (Desert Resort Ancient Key Stone discovery, BW1 Gym Mega Stone
 * awards, and the Act III vault returns).
 */
void unwritten_ui_queue_announcement(u32 meId, const char *page1, const char *page2);
void unwritten_ui_events_tick(Field *field);

#endif /* UNWRITTEN_UI_EVENTS_H */
