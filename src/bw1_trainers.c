#include "bw2_addrs.h"

// ============================================================================
// Feature: Original Pokémon Black & White Protagonists (Hilbert & Hilda)
//
// Persistent SaveData slot (BB2 B2DEXEXT, auto-saved/loaded/cleared on New Game):
//   *(uint16_t*)0x0220C438:
//     0 = BW2 Light Skin (Nate / Rosa — default)
//     1 = BW2 Dark Skin  (Nate / Rosa — Boundless Black 2 alternate skin)
//     2 = BW1 Original   (Hilbert / Hilda)
// ============================================================================

#define BB2_PLAYER_SKIN_PTR           ((volatile uint16_t*)0x0220C438u)
#define BB2_SKIN_BW2_LIGHT            0u
#define BB2_SKIN_BW2_DARK             1u
#define BB2_SKIN_BW1                  2u

#define BB2_INTRO_BUSY_FLAG           (*(volatile uint32_t*)0x0214B458u)
#define BB2_GFL_G3DManagerDeleteScene ((fn_void_ptr_u32)0x02049F4Du)
#define BB2_GFL_G3DManagerGetActor    ((fn_ptr_ptr_u32)0x0204A5C1u)
#define BB2_G3DActor_EnableAnim       ((fn_void_ptr_u32)0x02049975u)
#define BB2_G3DActor_DisableAnim      ((fn_void_ptr_u32)0x02049995u)
#define BB2_IntroScene_PlayAnim       ((fn_void_ptr_u32)0x021A3ABDu)
#define BB2_IntroScene_IsAnimDone     ((fn_u32_ptr)0x021A3B01u)

#define BB2_SKIN_RING8_ADDR           0x022164ACu
#define BB2_SKIN_RING32_ADDR          0x022164F0u
#define BB2_ORIG_SKIN_LOOKUP          ((fn_u32_4u32)0x022159B5u)
#define BB2_ARCSYS_SEEK_AND_SIZE      ((fn_u32_ptr_3u32)0x0204A871u)

typedef struct {
    uint32_t arcId;
    uint32_t fileId;
    uint32_t flag;
} IntroG3dResSetup;

typedef struct {
    const IntroG3dResSetup* res;
    uint32_t                resCount;
    const void*             actors;
    uint32_t                actorCount;
} IntroG3dSceneSetup;

extern uint32_t c_hook_intro_g3d_new_scene(void* mgr, const void* origSetup);

// Black 2 3D scene setups for BW1 vs BW2 Trainer Style Picker (Left=BW2, Right=BW1).
// When UI THEME == White 2, c_hook_intro_g3d_new_scene transparently maps 35->37, 36->38.
static const IntroG3dResSetup kStyleBoyRes[6] = {
    { 168u, 35u, 0u }, { 168u, 16u, 0u }, { 168u, 17u, 0u },
    { 168u, 18u, 0u }, { 168u, 12u, 0u }, { 168u, 13u, 0u },
};

static const IntroG3dResSetup kStyleGirlRes[6] = {
    { 168u, 36u, 0u }, { 168u, 16u, 0u }, { 168u, 17u, 0u },
    { 168u, 18u, 0u }, { 168u, 12u, 0u }, { 168u, 13u, 0u },
};

static const IntroG3dSceneSetup kStyleSetups[2] = {
    { kStyleBoyRes,  6u, (const void*)0x021A4B18u, 1u },
    { kStyleGirlRes, 6u, (const void*)0x021A4B18u, 1u },
};

// Intro Script 14: Trainer Style Picker (runs right after "Are you a boy? Or a girl?" -> YES).
//   cmd 0x35 arg0=1 : Init 3D Style Picker scene (Left=Nate/Rosa, Right=Hilbert/Hilda)
//   cmd 0x1E 0x31   : "Which Trainer would you like to be?"
//   cmd 0x36 arg0=1 : Pick Left (skin=0 BW2) or Right (skin=2 BW1)
//   cmd 0x1E 0x32   : "You want to play as this Trainer?"
//   cmd 0x03 YES/NO : YES -> cmd 0x35 arg0=2 (BW1 -> Script 0x0F Nuzlocke/Name; BW2 -> Script 0x11 Skin Tone)
//                     NO  -> cmd 0x27 (reset) -> Script 0x0E (retry Style Picker)
static const uint32_t kIntroStyleScript[11][6] = {
    { 0x35u, 1u,    0u,    0u, 0u, 0u },
    { 0x23u, 1u,    0u,    0u, 0u, 1u },
    { 0x25u, 0u,    0u,    0u, 0u, 0u },
    { 0x1Eu, 0x31u, 0u,    1u, 0u, 0u },
    { 0x36u, 1u,    0u,    0u, 0u, 0u },
    { 0x1Eu, 0x32u, 0u,    1u, 0u, 0u },
    { 0x03u, 0x13u, 0x14u, 1u, 0u, 0u },
    { 0x35u, 2u,    0u,    0u, 0u, 0u },
    { 0x27u, 0u,    0u,    0u, 0u, 0u },
    { 0x01u, 0x0Eu, 0u,    0u, 0u, 0u },
    { 0x34u, 0u,    0u,    0u, 0u, 0u },
};

// 18-entry Intro Script Pointer Table replacing Collection r29.1's 0x02235060 (referenced by OV 294 @ 0x021A3064)
__attribute__((used, aligned(4)))
const uint32_t Hook_Intro_ScriptTable[18] = {
    0x021A3FE4u, //  0
    0x021A3FCCu, //  1
    0x021A456Cu, //  2
    0x021A4914u, //  3
    0x021A41C4u, //  4
    0x021A4464u, //  5: Boy/Girl picker (YES -> Script 14)
    0x021A414Cu, //  6: Name entry
    0x021A468Cu, //  7: Name confirmation
    0x021A402Cu, //  8
    0x021A426Cu, //  9
    0x021A47C4u, // 10
    0x021A40ECu, // 11
    0x021A435Cu, // 12
    0x021A408Cu, // 13
    (uint32_t)kIntroStyleScript, // 14: BW1 vs BW2 Trainer Style Picker
    0x02235AF4u, // 15: Collection r29.1 Nuzlocke prompt
    0x02235914u, // 16: Collection r29.1 Nuzlocke options
    0x022162C4u, // 17: BB2 Skin Tone Picker ("How do you look?")
};

__attribute__((used))
uint32_t c_hook_intro_init_skin(uint8_t* introWork, void* stateBuf, const uint32_t* args) {
    (void)stateBuf;
    uint32_t mode = args ? args[0] : 0u;

    // Mode 2: Branch after confirming BW1 vs BW2 Trainer Style
    if (mode == 2u) {
        uint32_t nextScript = (*BB2_PLAYER_SKIN_PTR == BB2_SKIN_BW1) ? 0x0Fu : 0x11u;
        *(uint32_t*)(introWork + 0x1Cu) = nextScript;
        *(uint32_t*)(introWork + 0xA0u) = 0u;
        return 1u;
    }

    if (BB2_INTRO_BUSY_FLAG != 0u) {
        return 0u;
    }

    void** pInfoHolder = *(void***)(introWork + 0x04u);
    uint8_t* scene = *(uint8_t**)(introWork + 0x0Cu);
    uint32_t gender = B2_GetTrainerGender(*pInfoHolder) ? 1u : 0u;

    *BB2_PLAYER_SKIN_PTR = BB2_SKIN_BW2_LIGHT;

    void* g3dMgr = *(void**)(scene + 0x08u);
    uint16_t oldSceneId = *(uint16_t*)(scene + 0x10u);
    BB2_GFL_G3DManagerDeleteScene(g3dMgr, oldSceneId);

    const void* setupPtr;
    if (mode == 1u) {
        setupPtr = (const void*)&kStyleSetups[gender];
    } else {
        setupPtr = (const void*)(0x02215B78u + gender * 16u);
    }

    uint32_t newSceneId = c_hook_intro_g3d_new_scene(g3dMgr, setupPtr);
    *(uint16_t*)(scene + 0x10u) = (uint16_t)newSceneId;

    void* actor = BB2_GFL_G3DManagerGetActor(g3dMgr, newSceneId);
    BB2_G3DActor_EnableAnim(actor, 3u);
    BB2_G3DActor_EnableAnim(actor, 4u);
    BB2_G3DActor_DisableAnim(actor, 0u);
    BB2_G3DActor_DisableAnim(actor, 1u);
    BB2_G3DActor_DisableAnim(actor, 2u);

    *(uint32_t*)(scene + 0x14u) = 0u;
    *(uint32_t*)(scene + 0x1Cu) = 0u;
    *(uint32_t*)(scene + 0x20u) = 0u;
    *(uint32_t*)(scene + 0x24u) = 0u;
    *(uint32_t*)(scene + 0x28u) = 0u;
    return 1u;
}

__attribute__((used))
uint32_t c_hook_intro_pick_skin(uint8_t* introWork, uint32_t* st, const uint32_t* args) {
    uint32_t mode = args ? args[0] : 0u;
    void* scene = *(void**)(introWork + 0x0Cu);
    uint32_t state = st[0];

    if (state == 0u) {
        BB2_IntroScene_PlayAnim(scene, 0u);
        st[0] = 4u;
        return 0u;
    }

    if (state == 1u) {
        uint32_t keys = B2_GCTX_HIDGetPressedKeys();
        if (keys & 0x10u) { // KEY_RIGHT
            if (st[1] != 1u) {
                B2_Snd_PlaySE(0x548u);
                BB2_IntroScene_PlayAnim(scene, 2u);
                st[1] = 1u;
                st[0] = 4u;
            }
            return 0u;
        }
        if (keys & 0x20u) { // KEY_LEFT
            if (st[1] != 0u) {
                B2_Snd_PlaySE(0x548u);
                BB2_IntroScene_PlayAnim(scene, 1u);
                st[1] = 0u;
                st[0] = 4u;
            }
            return 0u;
        }
        if (keys & 0x01u) { // KEY_A
            B2_Snd_PlaySE(0x54Du);
            st[0] = 2u;
            return 0u;
        }
        return 0u;
    }

    if (state == 2u) {
        uint32_t sel = st[1];
        if (mode == 1u) {
            *BB2_PLAYER_SKIN_PTR = (sel == 1u) ? BB2_SKIN_BW1 : BB2_SKIN_BW2_LIGHT;
        } else {
            *BB2_PLAYER_SKIN_PTR = (uint16_t)sel;
        }
        BB2_IntroScene_PlayAnim(scene, (sel != 0u) ? 4u : 3u);
        st[0] = 3u;
        return 0u;
    }

    if (state == 3u) {
        return BB2_IntroScene_IsAnimDone(scene) ? 1u : 0u;
    }

    if (BB2_IntroScene_IsAnimDone(scene) != 0u) {
        st[0] = 1u;
    }
    return 0u;
}

// ============================================================================
// Runtime Archive File Remapper for Original BW1 Protagonists (skin == 2)
// ============================================================================

typedef struct {
    void*    handle;
    uint32_t arcId;
} SkinArcSlot;

static uint32_t lookup_tracked_arc_id(uint32_t ringAddr, uint32_t ringLen, void* handle) {
    const SkinArcSlot* slots = (const SkinArcSlot*)ringAddr;
    uint32_t arcId = 0xFFFFu;
    for (uint32_t i = 0u; i < ringLen; ++i) {
        if (slots[i].handle == handle) {
            arcId = slots[i].arcId;
        }
    }
    return arcId;
}

// All 18 BW1 Hilbert & Hilda overworld BTX0 sprites already present in vanilla Black 2 a/0/4/8
static const uint8_t kBw1OwMap[18] = {
    // Boy (Nate 209..217 -> Hilbert): Walk/Run, Bike, Surf, ItemGet, Save, PC, Cutin, Dowsing, Fish
      7u,   8u,   9u, 137u, 139u, 141u, 154u, 156u, 158u,
    // Girl (Rosa 218..226 -> Hilda):  Walk/Run, Bike, Surf, ItemGet, Save, PC, Cutin, Dowsing, Fish
     10u,  11u,  12u, 138u, 140u, 142u, 155u, 157u, 159u,
};

static uint32_t bw1_remap_file(uint32_t arcId, uint32_t fileId) {
    switch (arcId) {
        case 30u: // a/0/3/0: Mini walking sprites (BW1 a/0/3/1[4..7] appended at 26..29)
            if (fileId >= 4u && fileId <= 7u) return fileId + 22u;
            break;

        case 39u: // a/0/3/9: Trainer Card (BW1 RGCN at 98; spliced rank palettes at 99..111)
            if (fileId == 36u) return 98u;
            if (fileId >= 8u && fileId <= 14u) return fileId + 91u;
            if (fileId >= 18u && fileId <= 23u) return fileId + 88u;
            break;

        case 48u: // a/0/4/8: Overworld BTX0 sprites (all 18 Hilbert/Hilda native in Black 2)
            if (fileId >= 209u && fileId <= 226u) return kBw1OwMap[fileId - 209u];
            break;

        case 63u: // a/0/6/3 & a/0/7/2: Battle backsprites (Hilbert=88..95, Hilda=96..103 native)
        case 72u:
            if (fileId <= 15u) return fileId + 88u;
            if (fileId >= 72u && fileId <= 87u) return fileId + 16u;
            break;

        case 71u: // a/0/7/1: Battle front sprites (Hilbert=1152..1159, Hilda=1160..1167 native)
            if (fileId <= 15u) return fileId + 1152u;
            if (fileId >= 1136u && fileId <= 1151u) return fileId + 16u;
            break;

        case 116u: // a/1/1/6: Fly 3D BMD0s (BW1 a/1/1/5[58,66,107,111] appended at 310..313)
            if (fileId == 58u)  return 310u;
            if (fileId == 66u)  return 311u;
            if (fileId == 138u) return 312u;
            if (fileId == 142u) return 313u;
            break;

        case 132u: // a/1/3/2: Xtransceiver portraits + eyes/mouth (BW1 appended at 201..214)
            if (fileId == 1u) return 201u;
            if (fileId == 16u || fileId == 17u) return fileId + 186u; // 202, 203
            if (fileId >= 52u && fileId <= 55u) return fileId + 152u; // 204..207
            if (fileId == 2u) return 208u;
            if (fileId == 18u || fileId == 19u) return fileId + 191u; // 209, 210
            if (fileId >= 56u && fileId <= 59u) return fileId + 155u; // 211..214
            break;

        case 158u: // a/1/5/8: 3D field cutscene models (fmdl_hero=233, fmdl_heroine=234 native)
            if (fileId == 239u) return 233u;
            if (fileId == 240u) return 234u;
            break;

        case 291u: // a/2/9/1: Static trainer portraits (Hilbert=364..365/368..369, Hilda=366..367/370..371)
            if (fileId <= 3u) return fileId + 364u;
            if (fileId >= 360u && fileId <= 363u) return fileId + 8u;
            break;

        default:
            break;
    }
    return fileId;
}

__attribute__((used))
uint32_t c_hook_skin_remap32(void* arcHandle, uint32_t fileId) {
    uint32_t skin = *BB2_PLAYER_SKIN_PTR;
    if (skin == BB2_SKIN_BW2_DARK) {
        return BB2_ORIG_SKIN_LOOKUP(BB2_SKIN_RING32_ADDR, 32u, (uint32_t)arcHandle, fileId);
    }
    if (skin == BB2_SKIN_BW1) {
        uint32_t arcId = lookup_tracked_arc_id(BB2_SKIN_RING32_ADDR, 32u, arcHandle);
        if (arcId != 0xFFFFu) {
            return bw1_remap_file(arcId, fileId);
        }
    }
    return fileId;
}

__attribute__((used))
uint32_t c_hook_skin_remap8_read(void* fsFile, uint32_t fileId, uint32_t offset, uint32_t size) {
    uint32_t skin = *BB2_PLAYER_SKIN_PTR;
    if (skin == BB2_SKIN_BW2_DARK) {
        fileId = BB2_ORIG_SKIN_LOOKUP(BB2_SKIN_RING8_ADDR, 8u, (uint32_t)fsFile, fileId);
    } else if (skin == BB2_SKIN_BW1) {
        uint32_t arcId = lookup_tracked_arc_id(BB2_SKIN_RING8_ADDR, 8u, fsFile);
        if (arcId != 0xFFFFu) {
            fileId = bw1_remap_file(arcId, fileId);
        }
    }
    return BB2_ARCSYS_SEEK_AND_SIZE(fsFile, fileId, offset, size);
}
