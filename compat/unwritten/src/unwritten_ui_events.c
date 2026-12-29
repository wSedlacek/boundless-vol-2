#include "unwritten_ui_events.h"

#include "constants/sound.h"
#include "field/map/map.h"
#include "field/menu/menu_message_bg.h"
#include "gfl/heap/heap.h"
#include "gfl/input/input_key.h"
#include "gfl/input/input_touch_panel.h"
#include "gfl/text/text_string_buffer.h"
#include "system/game/game_event.h"
#include "system/game/game_system.h"
#include "system/sound/sound_event_sound.h"
#include "system/sound/sound_system.h"

#include <string.h>

#define UNWRITTEN_UI_MAX_PAGE_LEN 160u
#define UNWRITTEN_UI_MAX_PAGES    2u
#define UNWRITTEN_UI_QUEUE_LEN    4u

typedef struct {
    u32  meId;
    u8   pageCount;
    char pages[UNWRITTEN_UI_MAX_PAGES][UNWRITTEN_UI_MAX_PAGE_LEN];
} UnwrittenQueuedAnnouncement;

typedef struct {
    GameSystem         *gsys;
    Field              *field;
    FieldMessageBG     *msgBG;
    FieldMessageWindow *win;
    StringBuf          *sb;
    u32                 meId;
    u8                  playedMe;
    u8                  page;
    u8                  pageCount;
    u8                  waitFrames;
    char                pages[UNWRITTEN_UI_MAX_PAGES][UNWRITTEN_UI_MAX_PAGE_LEN];
} UnwrittenAnnouncementEventWork;

static UnwrittenQueuedAnnouncement sQueue[UNWRITTEN_UI_QUEUE_LEN];
static u8 sQueueCount;

enum {
    UNWRITTEN_ANN_STEP_OPEN = 0,
    UNWRITTEN_ANN_STEP_PRINT = 1,
    UNWRITTEN_ANN_STEP_WAIT_CONFIRM = 2,
    UNWRITTEN_ANN_STEP_CLOSE = 3,
};

static void unwritten_fill_strbuf_ascii(StringBuf *sb, const char *text)
{
    GFL_StringBufClear(sb);
    if (text == NULL) {
        return;
    }
    for (const u8 *p = (const u8 *)text; *p != 0u; p++) {
        if (*p == (u8)'\n') {
            GFL_StringBufAppend(sb, CHAR_NEWLINE);
        } else if ((*p & 0xE0u) == 0xC0u && (p[1] & 0xC0u) == 0x80u) {
            u16 cp = (u16)(((u16)(p[0] & 0x1Fu) << 6) | (u16)(p[1] & 0x3Fu));
            GFL_StringBufAppend(sb, cp);
            p++;
        } else {
            GFL_StringBufAppend(sb, (u16)(*p));
        }
    }
}

static void unwritten_copy_cstr(char *dst, size_t dstSize, const char *src)
{
    if (dst == NULL || dstSize == 0u) {
        return;
    }
    if (src == NULL) {
        dst[0] = '\0';
        return;
    }
    size_t n = strlen(src);
    if (n >= dstSize) {
        n = dstSize - 1u;
    }
    memcpy(dst, src, n);
    dst[n] = '\0';
}

void unwritten_ui_queue_announcement(u32 meId, const char *page1, const char *page2)
{
    if (page1 == NULL || page1[0] == '\0') {
        return;
    }
    if (sQueueCount == UNWRITTEN_UI_QUEUE_LEN) {
        return;
    }
    UnwrittenQueuedAnnouncement *next = &sQueue[sQueueCount++];
    memset(next, 0, sizeof(*next));
    next->meId = meId;
    unwritten_copy_cstr(next->pages[0], sizeof(next->pages[0]), page1);
    next->pageCount = 1u;
    if (page2 != NULL && page2[0] != '\0') {
        unwritten_copy_cstr(next->pages[1], sizeof(next->pages[1]), page2);
        next->pageCount = 2u;
    }
}

static GameEventReturnCode unwritten_announcement_event_main(GameEvent *event, u32 *state, void *data)
{
    UnwrittenAnnouncementEventWork *work = (UnwrittenAnnouncementEventWork *)data;

    switch (*state) {
    case UNWRITTEN_ANN_STEP_OPEN:
        work->msgBG = Field_GetMessageBGSystem(work->field);
        if (work->msgBG == NULL) {
            return GAMEEVENT_DONE;
        }
        work->win = MessageBGPrinter_CreateBottomSystemWindow(work->msgBG, NULL);
        work->sb = GFL_StringBufCreate(256u, HEAPID_USER);
        if (work->win == NULL || work->sb == NULL) {
            *state = UNWRITTEN_ANN_STEP_CLOSE;
            break;
        }
        unwritten_fill_strbuf_ascii(work->sb, work->pages[0]);
        MessageBGPrinter_SystemWindowPrintString(work->win, 0u, 0u, work->sb);
        work->page = 0u;
        work->playedMe = 0u;
        work->waitFrames = 0u;
        *state = UNWRITTEN_ANN_STEP_PRINT;
        break;

    case UNWRITTEN_ANN_STEP_PRINT:
        if (MessageBGPrinter_SystemWindowMain(work->win) == TRUE) {
            if (!work->playedMe && work->meId != 0u) {
                work->playedMe = 1u;
                GameEvent_ChainNext(event, EventMEPlay_Create(work->gsys, work->meId));
            }
            work->waitFrames = 6u;
            *state = UNWRITTEN_ANN_STEP_WAIT_CONFIRM;
        }
        break;

    case UNWRITTEN_ANN_STEP_WAIT_CONFIRM:
        MessageBGPrinter_SystemWindowDrawCursor(work->win);
        if (work->waitFrames > 0u) {
            work->waitFrames--;
            break;
        }
        if (((GCTX_HIDGetPressedKeys() & (PAD_BUTTON_A | PAD_BUTTON_B)) != 0u) ||
            GFL_HIDIsTouchPressed() == TRUE) {
            GFL_SoundSEPlay(SEQ_SE_MESSAGE);
            if ((u32)(work->page + 1u) < (u32)work->pageCount) {
                work->page++;
                MessageBGPrinter_ClearSystemWindow(work->win);
                unwritten_fill_strbuf_ascii(work->sb, work->pages[work->page]);
                MessageBGPrinter_SystemWindowPrintString(work->win, 0u, 0u, work->sb);
                *state = UNWRITTEN_ANN_STEP_PRINT;
            } else {
                *state = UNWRITTEN_ANN_STEP_CLOSE;
            }
        }
        break;

    case UNWRITTEN_ANN_STEP_CLOSE:
        if (work->win != NULL) {
            MessageBGPrinter_DeleteSystemWindow(work->win);
            work->win = NULL;
        }
        if (work->sb != NULL) {
            GFL_StringBufFree(work->sb);
            work->sb = NULL;
        }
        return GAMEEVENT_DONE;
    }

    return GAMEEVENT_CONTINUE;
}

void unwritten_ui_events_tick(Field *field)
{
    if (field == NULL || sQueueCount == 0u) {
        return;
    }
    extern GameSystem *GSYS_GetActive(void);
    GameSystem *gsys = GSYS_GetActive();
    if (gsys == NULL || GSYS_CheckNowEvent(gsys) == TRUE) {
        return;
    }
    if (Field_GetMessageBGSystem(field) == NULL) {
        return;
    }

    GameEvent *ev = GameEvent_Create(gsys, NULL, unwritten_announcement_event_main,
                                     sizeof(UnwrittenAnnouncementEventWork));
    if (ev == NULL) {
        return;
    }
    UnwrittenAnnouncementEventWork *work = (UnwrittenAnnouncementEventWork *)GameEvent_GetData(ev);
    memset(work, 0, sizeof(*work));
    work->gsys = gsys;
    work->field = field;
    work->meId = sQueue[0].meId;
    work->pageCount = sQueue[0].pageCount;
    memcpy(work->pages, sQueue[0].pages, sizeof(work->pages));
    sQueueCount--;
    memmove(&sQueue[0], &sQueue[1], sQueueCount * sizeof(sQueue[0]));
    GSYS_SetNowEvent(gsys, ev);
}
