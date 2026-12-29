#ifndef UNWRITTEN_STYLE_H
#define UNWRITTEN_STYLE_H

#include "types.h"
#include "struct_decls.h"

#define UNWRITTEN_STYLE_CASE 622u
// A matching file number can still override the default Hilbert remap.
#define UNWRITTEN_STYLE_DEFAULT_FILE 0xFFFFFFFFu
enum { STYLE_BROWSE, STYLE_CANCEL, STYLE_CLOSE };

u32 unwritten_style_file(u32 arc, u32 file);
void unwritten_style_win(GameData *game, u16 trainer);
void unwritten_style_pickup(GameData *game, u16 item);
BOOL unwritten_style_open(GameData *game, Font *font);
int unwritten_style_update(GameData *game, u32 keys);
GameEvent *unwritten_style_battle(GameSystem *gsys, Field *field, GameData *game);

#endif
