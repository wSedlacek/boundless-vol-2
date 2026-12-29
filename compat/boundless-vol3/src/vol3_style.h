#ifndef VOL3_STYLE_H
#define VOL3_STYLE_H

#include "types.h"
#include "struct_decls.h"

#define VOL3_STYLE_CASE 622u
// A matching file number can still override the default Hilbert remap.
#define VOL3_STYLE_DEFAULT_FILE 0xFFFFFFFFu
enum { STYLE_BROWSE, STYLE_CANCEL, STYLE_CLOSE };

u32 vol3_style_file(u32 arc, u32 file);
void vol3_style_win(GameData *game, u16 trainer);
void vol3_style_pickup(GameData *game, u16 item);
BOOL vol3_style_open(GameData *game, Font *font);
int vol3_style_update(GameData *game, u32 keys);
GameEvent *vol3_style_battle(GameSystem *gsys, Field *field, GameData *game);

#endif
