"""Exercise the renderer's actual cache predicates during a palette upload."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


class BattleTextureUploadTests(unittest.TestCase):
    def test_upload_during_decode_cannot_poison_either_lookup(self):
        root = Path(__file__).resolve().parents[2]
        patch = next((root / 'patches/port').glob('0009-*'))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            rel = Path('port/game/resident/port_gx3d_pica.c')
            path = folder / rel
            path.parent.mkdir(parents=True)
            path.write_bytes((root / '3ds_port/game/resident/port_gx3d_pica.c').read_bytes())
            subprocess.run(['git', 'apply', '--include=' + str(rel), str(patch)], cwd=folder, check=True)
            source = path.read_text()
            reusable = re.search(r'static int texture_reusable.*?\n}', source, re.S).group()
            self.assertIn('sBatchTexFrame!=sFrame', source)
            code = source.split('static C3D_Tex *get_texture(', 1)[1].split('/* Polygon modes', 1)[0]
            animated = re.search(r'if\(([^()]*c->hash==hash)\)', code).group(1)
            single = re.search(r'else if\(([^()]*e->hash==hash)\)', code).group(1)
            publish = code[code.index('e->hash=hash;'):]
            generation = re.search(r'e->texVramGen=(.*?);', publish).group(1)
            transient = re.search(r'e->transientUpload=(.*?);', publish).group(1)
            self.assertIn('sBatchTexVramGen=0u;', publish)
            strip = re.search(r'int signStrip=(.*?);', code).group(1)
            sheet = re.search(r'int actorSheet=(.*?);', code, re.S).group(1)
            multi = re.search(r'int multiFrameCache=(.*?);', code, re.S).group(1)
            verify = re.search(r'if\(([^()]*cacheVerify32==contentVerify32)\)', code).group(1)
            replace = re.search(r'if\((oldestSame && .*?)\)\{', code, re.S).group(1)
            driver = folder / 'test.c'
            driver.write_text(f'''#include <assert.h>
#include <stddef.h>
#include <stdint.h>
static int sFramesOwn=1;
static uint32_t sSafeFrame=10, sFrame=12;
{reusable}
#define NitroPort_Gx3dTexFormat(param) (((param)>>26)&7u)
typedef struct {{ unsigned hash,texVramGen,transientUpload,cacheVerify32; }} Entry;
static unsigned active,gen;
static unsigned NitroPort_TexLoadActive(void) {{ return active; }}
static unsigned NitroPort_TexVramGen(void) {{ return gen; }}
int main(void) {{
    assert(texture_reusable(10));
    assert(!texture_reusable(11));
    assert(!texture_reusable(12));
    sSafeFrame=11;
    assert(!texture_reusable(12));
    sSafeFrame=0;
    assert(texture_reusable(UINT32_MAX));
    const unsigned vramGen=15, hash=31;
    Entry item={{31,0,0,77}}, *c=&item, *e=&item;
    unsigned width=1024, height=16, param=0x2cf169dc, sTexMode=4;
    int inBattleFast=0, inSummaryFast=0;
    int noXbrzFast=0, actorSheet={sheet};
    int signStrip={strip};
    assert(signStrip && ({multi}));
    unsigned contentVerify32=77;
    assert({verify});
    contentVerify32++;
    assert(!({verify}));
    assert(!({single}));
    contentVerify32--;
    Entry *oldestSame=c;
    for(unsigned sameCount=0; sameCount<=5; sameCount++)
        assert(({replace}) == (sameCount>=4));
    height=32;
    assert(!({strip}));
    width=32; height=512; param=0x2f2036a0;
    signStrip=0;
    actorSheet={sheet};
    assert(actorSheet && ({multi}));
    for(unsigned sameCount=0; sameCount<=5; sameCount++)
        assert(({replace}) == (sameCount>=4));
    noXbrzFast=1;
    assert(!({sheet}));
    for(int signStrip=0; signStrip<=1; signStrip++) {{
        inBattleFast=!signStrip;
        for(unsigned i=0; i<16; i++) {{
            unsigned banksOk=!(i&1), texLoadBefore=i&2;
            active=i&4;
            gen=vramGen+(i>>3);
            e->texVramGen={generation};
            e->transientUpload={transient};
            assert(({animated}) == (i==0));
            assert(({single}) == (i==0));
        }}
    }}
    return 0;
}}
''')
            exe = folder / 'check'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Werror', str(driver), '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True)
