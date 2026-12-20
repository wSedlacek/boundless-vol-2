"""Clearing shop tilemap rows must retire the corresponding wide overlays."""
from pathlib import Path
import json
import re
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from tools.workspace import resolve_upstream_dir
from prepare_project import PATCHES,apply_patch


@unittest.skipUnless((resolve_upstream_dir('pokebw2') / '.git').exists(),'bootstrap pinned game')
class WideShopClearLifecycleTests(unittest.TestCase):
    def test_partial_clear_keeps_message_and_full_clear_retires_it(self):
        self.check_lifecycle('src/field/script/script_command_shop.c', 'ShopUI_ClearListScreen')

    def test_join_avenue_partial_and_full_clear_retire_the_right_owners(self):
        self.check_lifecycle('src/field/script_facility/script_facility_script_command_join_avenue_shop.c',
                             'JoinAvenueShop_ClearListScreen')

    def check_lifecycle(self, rel, function):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            path=root/rel;path.parent.mkdir(parents=True)
            commit=json.loads((ROOT/'upstream.lock').read_text())['sources']['pokebw2']['commit']
            path.write_bytes(subprocess.check_output(['git','-C',str(resolve_upstream_dir('pokebw2')),'show',commit+':'+rel]))
            for name in PATCHES:
                patch=ROOT/name
                if f'+++ b/{rel}\n' in patch.read_text():apply_patch(root,patch,include=rel)
            text=path.read_text()
            match=re.search(r'static void '+function+r'\([^;]+?\) \{.*?\n}',text,re.S)
            assert match
            fixture=r'''
#include <assert.h>
#define SDK_PORT_3DS 1
#define FALSE 0
typedef unsigned u32;
typedef struct {int frame,indicator;} Window;
typedef struct {Window *windows[7];} ShopUIWork;
typedef ShopUIWork JoinAvenueShopWork;
enum {JOIN_AVENUE_SHOP_WINDOW_BAG_COUNT=3, JOIN_AVENUE_SHOP_WINDOW_MESSAGE=6};
#define JoinAvenueShop_SetWideConfirm(value) (confirm_mode=(value))
static int confirm_mode;
typedef struct {unsigned x,y,width,height;} Rect;
static const Rect sListRects[]={{0,12,32,12},{0,12,32,6}};
static int erased_message;
static void NitroPort_WindowFramed(Window *w,int frame) {w->frame=frame;}
static void NitroPort_WindowIndicator(Window *w,int on) {w->indicator=on;}
static void GFL_BGSystemFillScriptArea(int bg,int tile,unsigned x,unsigned y,unsigned width,unsigned height,int palette) {
    assert(bg==1 && tile==0 && x==0 && y==12 && width==32 && palette==0);
    erased_message=height==12;
}
''' + match[0].replace(function, 'ShopUI_ClearListScreen') + r'''
int main(void) {
    Window bag={1,0},amount={1,0},message={3,1};
    ShopUIWork work={.windows={[3]=&bag,[4]=&amount,[6]=&message}};
    confirm_mode=1;
    ShopUI_ClearListScreen(&work,1);
    assert(confirm_mode);
    assert(!bag.frame && !amount.frame && message.frame==3 && message.indicator && !erased_message);
    bag.frame=amount.frame=1;
    ShopUI_ClearListScreen(&work,0);
    assert(!bag.frame && !amount.frame && !message.frame && !message.indicator && erased_message);
    return 0;
}
'''
            if function.startswith('JoinAvenue'):
                fixture=fixture.replace('&& erased_message);', '&& erased_message && !confirm_mode);')
            source=root/'fixture.c';source.write_text(fixture);binary=root/'fixture'
            subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror',str(source),'-o',str(binary)],check=True)
            subprocess.run([str(binary)],check=True)
