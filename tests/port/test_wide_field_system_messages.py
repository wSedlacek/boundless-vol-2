"""Exercise real field-system message helpers with immediate and queued print APIs."""
from pathlib import Path
import json
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from tools.workspace import resolve_upstream_dir
from prepare_project import PATCHES, apply_patch


def function(text, name):
    match = re.search(r'^static void '+name+r'\([^;]*?\)\s*\{', text, re.M)
    if not match:
        raise ValueError(name)
    end = match.end(); depth = 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    return text[match.start():end]


@unittest.skipUnless((resolve_upstream_dir('pokebw2') / '.git').exists(), 'bootstrap pinned game')
class WideFieldSystemMessageTests(unittest.TestCase):
    def test_queued_and_instant_messages_reuse_and_clear_the_wide_surface(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rel = 'src/field/menu/menu_message_bg.c'
            path = root / rel; path.parent.mkdir(parents=True)
            commit = json.loads((ROOT / 'upstream.lock').read_text())['sources']['pokebw2']['commit']
            path.write_bytes(subprocess.check_output(['git','-C',str(resolve_upstream_dir('pokebw2')),
                                                     'show',commit+':'+rel]))
            for name in PATCHES:
                patch = ROOT / name
                if f'+++ b/{rel}\n' in patch.read_text():
                    apply_patch(root, patch, include=rel)
            text = path.read_text()
            code = '\n'.join(function(text, name) for name in [
                'MessageBGPrinter_PrintWide', 'MessageBGPrinter_PrintStringBuf',
                'MessageBGPrinter_PrintColorFont', 'MessageBGPrinter_Clear', 'MessageBGPrinter_ClearArea'])
            fixture = r'''
#include <assert.h>
#include <stddef.h>
#define SDK_PORT_3DS 1
#define TRUE 1
#define FALSE 0
#define MESSAGE_BG_COLOR_BG 15
#define MESSAGE_BG_COLOR_BG_FILL 255
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;
typedef int BOOL;
typedef struct { unsigned ink,width; int id; } GFLBitmap;
typedef struct { GFLBitmap original,wide; int enabled,allocated,dirty,indicator; } BmpWindow;
typedef struct { unsigned ink; } StringBuf;
typedef struct { int unused; } Font;
typedef struct { int unused; } PrintQueue;
typedef struct { BmpWindow *window; } PrintWindow;
typedef struct { BmpWindow *window; PrintQueue *queue; Font *font; PrintWindow printWindow; } MessageBGPrinter;
static int order[20],count,starts,cleared_width;
static unsigned text_color=7;
static void GFL_TextRndGetGlobalColors(u8 *letter,u8 *shadow,u8 *background) {
    *letter=text_color; *shadow=2; *background=15;
}
static void GFL_TextRndUpdateColorIndexLUT(u8 letter,u8 shadow,u8 background) {
    assert(shadow==2 && background==15); text_color=letter;
}
static GFLBitmap *BmpWindow_GetBitmap(BmpWindow *w) { return &w->original; }
static GFLBitmap *BmpWindow_GetWideDialogue(BmpWindow *w) { return w->enabled && w->allocated?&w->wide:NULL; }
static GFLBitmap *BmpWindow_StartWideDialogue(BmpWindow *w,int color) {
    (void)color;
    if(!w->enabled) return NULL;
    starts++; w->allocated=1; w->wide.ink=0; w->wide.width=288; w->wide.id=2; w->dirty=1;
    return &w->wide;
}
static void BmpWindow_DirtyWideDialogue(BmpWindow *w) { w->dirty=1; }
static void NitroPort_WindowIndicator(BmpWindow *w,int on) { w->indicator=on; }
static int BmpWindow_GetBGIndex(BmpWindow *w) { (void)w; return 2; }
static void GFL_BGSystemLoadScript(int bg) { assert(bg==2); }
static unsigned GFL_BitmapGetWidth(GFLBitmap *b) { return b->width; }
static void GFL_BitmapFill(GFLBitmap *b,int color) { (void)color; b->ink=0; }
static void GFL_BitmapFillArea(GFLBitmap *b,unsigned x,unsigned y,unsigned width,unsigned height,int color) {
    (void)x;(void)y;(void)height;(void)color; b->ink=0;
    if(b->id==2) cleared_width=width;
}
static void PrintQueue_Print(PrintQueue *q,GFLBitmap *b,unsigned x,unsigned y,StringBuf *s,Font *f) {
    (void)q;(void)x;(void)y;(void)f; order[count++]=b->id; b->ink|=s->ink;
    if(b->id==2) text_color=99; // simulate an inline font color command
    else assert(text_color==7); // canonical drawing retains the caller's initial colors
}
static void PrintQueue_PrintColor(PrintQueue *q,GFLBitmap *b,unsigned x,unsigned y,StringBuf *s,Font *f,u16 color) {
    assert(color==123); PrintQueue_Print(q,b,x,y,s,f);
}
static void PrintWindow_PrintNoColor(PrintWindow *w,PrintQueue *q,unsigned x,unsigned y,StringBuf *s,Font *f) {
    PrintQueue_Print(q,&w->window->original,x,y,s,f);
}
static void PrintWindow_Print(PrintWindow *w,PrintQueue *q,unsigned x,unsigned y,StringBuf *s,Font *f,u16 color) {
    PrintQueue_PrintColor(q,&w->window->original,x,y,s,f,color);
}
''' + code + r'''
int main(void) {
    BmpWindow w={.original={.width=240,.id=1},.enabled=1,.indicator=1};
    Font font; PrintQueue queue;
    MessageBGPrinter printer={.window=&w,.queue=&queue,.font=&font,.printWindow={&w}};
    StringBuf a={1},b={2};
    MessageBGPrinter_PrintStringBuf(&printer,0,0,&a);
    MessageBGPrinter_PrintColorFont(&printer,0,16,&b,123,&font);
    assert(starts==1 && w.original.ink==3 && w.wide.ink==3);
    assert(count==4 && order[0]==2 && order[1]==1 && order[2]==2 && order[3]==1);
    // Canonical completion is the last queued job, so the existing flush check covers both surfaces.
    MessageBGPrinter_Clear(&printer);
    assert(!w.original.ink && !w.wide.ink && !w.indicator && w.dirty);
    MessageBGPrinter_PrintStringBuf(&printer,0,0,&b);
    assert(w.original.ink==2 && w.wide.ink==2); // no previous page's glyphs
    MessageBGPrinter_ClearArea(&printer,0,0,240,32);
    assert(cleared_width==288 && !w.wide.ink && !w.original.ink);
    w.enabled=0;
    MessageBGPrinter_PrintStringBuf(&printer,0,0,&a);
    assert(w.original.ink==1 && !w.wide.ink); // canonical view never starts a wide surface
    return 0;
}
'''
            source=root/'fixture.c';source.write_text(fixture)
            binary=root/'fixture'
            subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror',str(source),'-o',str(binary)],check=True)
            subprocess.run([str(binary)],check=True)
