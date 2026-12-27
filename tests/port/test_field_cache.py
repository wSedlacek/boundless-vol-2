"""Compile the native field cache decision with two alternating vertex buffers."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class FieldCacheTests(unittest.TestCase):
    def test_field_cache(self):
        root = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            rel = "port/game/resident/port_gx3d_pica.c"
            target = tmp / rel
            target.parent.mkdir(parents=True)
            target.write_bytes((root / "3ds_port/game/resident/port_gx3d_pica.c").read_bytes())
            patch = next((root / "patches/port").glob("0009-*"))
            subprocess.run(["git", "apply", "--include=" + rel, str(patch)], cwd=tmp, check=True)
            source = target.read_text()
            block = source[source.index("#define FIELD_BATCHES"):source.index("static void field_copy(")]
            (tmp / "main.c").write_text(r"""
#include <assert.h>
#include <stddef.h>
#include <string.h>
typedef unsigned u32;
typedef unsigned char u8;
typedef struct { float lut[4]; } C3D_FogLut;
typedef struct { unsigned width,height; } Fb;
typedef struct {
    Fb *fb;
    struct Rect { float xy[4]; } rect;
    int tintMode,again,band,scissor,part,edgeFb[4],stereo;
} PicaView;
typedef struct Rect PicaRect;
#define NITRO_GX3D_REGS_SIZE 160
#define PICA_DRAW_ALL 0
typedef struct { unsigned first,count,texture_param; } NitroGx3dBatch;
typedef int NitroGx3dGpuVertex;
typedef struct { unsigned param; } C3D_Tex;
typedef struct { int transientUpload; unsigned conversions; C3D_Tex tex; } TexEntry;
static TexEntry textures[3];
static C3D_Tex sCapTex;
static struct { unsigned gen; } sBatchTex[3];
static NitroGx3dBatch sBatches[]={{0,1500,1},{1500,1500,1},{3000,60,1}};
static int sVertices[2][3060],sPrepared,sFogOn=1,loading;
static unsigned sFirstTranslucent=3,sPreparedCount=3060,sShadowReady,sCapHold,sDrawInTransition;
static unsigned sMapGeneration,sGroundReady;
static u8 sGroundBatch[3],sBatchShadowMask[3],sGroundMaterial[3];
static float sCoverScale[3];
static struct { float receiver[4][4]; } sShadow;
static unsigned sPreparedSerial=1,sBatchTexGen,sDrawsCut,sDisp3d,render=1;
static u8 sRegs3d[160];
static C3D_FogLut sFogLut;
static float sDepthMtxZ,sDepthMtxW;
static int NitroPort_TexLoadActive(void){return loading;}
static unsigned NitroPort_PicaRenderStateGen(void){return render;}
static C3D_Tex *resolve_batch_tex(unsigned b,const NitroGx3dBatch *batch){
    (void)batch;
    return &textures[b].tex;
}
""" + block + r"""
static Fb fb={240,400};
static PicaView view={.fb=&fb};
static int step(void){
    sPreparedSerial++;
    sPrepared^=1;
    sVertices[sPrepared][sBatches[2].first+1]++;
    sVertices[sPrepared][sBatches[2].first+2]=sPrepared;
    int mode=field_pass(&view);
    sField.ready=mode!=0;
    return mode;
}
int main(void){
    sField.color=&fb;
    assert(step()==0);
    assert(step()==1);
    assert(step()==2 && sField.moving[2] && !sField.moving[0]);
    /* A moving sprite drops out of the opaque list and returns.
       An unrelated translucent tail must not evict the backdrop. */
    sFirstTranslucent=2;
    sPreparedCount=4000;
    assert(step()==2);
    sFirstTranslucent=3;
    sPreparedCount=3060;
    assert(step()==2 && sField.moving[2]);
    textures[2].transientUpload=1;
    assert(step()==0 && !sField.ready);
    textures[2].transientUpload=0;
    assert(step()==0 && step()==1 && step()==2);
    NitroPort_PicaDiscardField();
    assert(step()==0 && step()==1 && step()==2);
    textures[0].conversions++;
    assert(step()==0);
    assert(step()==1 && step()==2);
    sVertices[sPrepared^1][100]++;
    assert(step()==0);
    sVertices[sPrepared^1][100]=sVertices[sPrepared][100];
    assert(step()==1 && step()==2);
    sFogLut.lut[1]=1;
    assert(step()==0);
    assert(step()==1 && step()==2);
    sShadowReady=1;
    assert(step()==0 && step()==1 && step()==2);
    /* A fresh map or reprojected sun invalidates lit pixels, even
       when the geometry and all material textures stayed put. */
    sMapGeneration++;
    assert(step()==1 && step()==2);
    sShadow.receiver[1][3]=0.25f;
    assert(step()==1 && step()==2);
    sGroundMaterial[0]=1;
    assert(step()==1 && step()==2);
    sBatchShadowMask[0]=1;
    assert(step()==1 && step()==2);
    sCoverScale[0]=0.8f;
    assert(step()==1 && step()==2);
    sGroundReady=sGroundBatch[0]=1;
    assert(step()==1 && step()==2);
    sCoverScale[2]=0.8f;
    assert(step()==2);
    sShadowReady=0;
    assert(step()==0 && step()==1 && step()==2);
    sMapGeneration++;
    assert(step()==2);
    render++;
    assert(step()==0);
    assert(step()==1 && step()==2);
    loading=1;
    assert(step()==0);
    loading=0;
    assert(step()==0 && step()==1 && step()==2);
    view.stereo=1;
    assert(step()==0);
    view.stereo=0;
    assert(step()==0 && step()==1 && step()==2);
    fb.height=800;
    assert(step()==0);
    NitroPort_PicaDiscardField();
    sPreparedCount=1620;
    sBatches[0].count=780;
    sBatches[1].first=780;
    sBatches[1].count=780;
    sBatches[2].first=1560;
    assert(step()==0 && step()==1 && step()==2 && sField.moving[2]);
    sVertices[sPrepared^1][900]++;
    assert(step()==0);
    return 0;
}
""")
            subprocess.run(["cc", "-std=c11", "-Wall", "-Werror", "main.c", "-o", "test"], cwd=tmp, check=True)
            subprocess.run([str(tmp / "test")], cwd=tmp, check=True)
