"""Compare gate sign and scrolling actor sheet filtering against the generic DS-to-PICA pipeline."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class GateSignTests(unittest.TestCase):
    def test_filtered_pixels_and_transparency(self):
        root = Path(__file__).resolve().parents[2]
        patch = next((root / 'patches/port').glob('0004-*'))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            args = ['git', 'apply']
            for rel in ('port/nitro/include/nitro_port_gx3d_texture.h',
                        'port/nitro/src/port_gx3d_texture.c'):
                path = folder / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((root / '3ds_port' / rel[5:]).read_bytes())
                args.append('--include=' + rel)
            subprocess.run([*args, str(patch)], cwd=folder, check=True)
            driver = folder / 'compare.c'
            driver.write_text(r"""
#include <assert.h>
#include <string.h>
#include <nitro_port_gx3d_texture.h>
void NitroPort_TexVramGenBump(void) {}
unsigned char NitroPort_IoReg[4096], NitroPort_LcdcVram[0xA4000] = {0};
static unsigned char tex[4][131072], pal[2][16384];
static uint32_t tiled[16384], linear[16384], scratch[1026*18], grade[32768];
static uint16_t reference[65536], actual[65536];
int main(void) {
    NitroGx3dTexBanks banks = {0};
    for(unsigned i=0;i<4;i++) banks.texture[i]=tex[i];
    for(unsigned i=0;i<2;i++) banks.palette[i]=pal[i];
    for(unsigned i=0;i<32768;i++) grade[i]=(i*314159u)&0xffffff00u;
    for(unsigned shape=0;shape<3;shape++)
    for(unsigned mode=0;mode<12;mode++){
        unsigned w=shape ? 32 : 1024, h=shape ? 512 : 16, scale=shape==2 ? 2 : 1;
        unsigned param=(shape ? 0x2f200000u : 0x2cf00000u) | (mode%2 ? 0x7fffu : 0x69dcu);
        unsigned base=mode%2 ? 1023 : 362;
        NitroPort_Gx3dSetGrade(mode>=6 ? grade : NULL);
        for(unsigned i=0;i<32;i++) pal[(base*16+i)>>14][(base*16+i)&16383]=(i+mode)*71;
        for(unsigned i=0;i<8192;i++){
            unsigned off=(param&65535)*8+i;
            unsigned byte=mode%6==0 ? 0 : mode%6==1 ? 0x12 :
                mode%6==2 ? (i%512==0 ? 1 : i%512==511 ? 0x20 : 0) :
                mode%6==3 ? (i%7==0 ? 0x34 : 0) : i*53+mode;
            tex[off>>17][off&131071]=byte;
        }
        NitroPort_Gx3dDecodeTextureTiled(&banks,param,base,tiled);
        NitroPort_Gx3dUntileRGBA8(tiled,w,h,linear);
        NitroPort_Gx3dFilterTexelsTiled5551(linear,w,h,scale,reference);
        int holes=NitroPort_Gx3dFilterIndexed4(&banks,param,base,scale,actual,scratch);
        assert(holes==(mode%6!=1));
        assert(!memcmp(reference,actual,w*h*scale*scale*sizeof(*actual)));
        for(unsigned i=0;i<16384;i++)
            assert(!!(linear[i]&255)==!!scratch[(i/w+1)*(w+2)+1+i%w]);
    }
}
""")
            exe = folder / 'compare'
            subprocess.run(['cc', '-std=c11', '-O2', '-Iport/nitro/include',
                            'port/nitro/src/port_gx3d_texture.c', str(driver), '-o', str(exe)],
                           cwd=folder, check=True)
            subprocess.run([str(exe)], check=True)
