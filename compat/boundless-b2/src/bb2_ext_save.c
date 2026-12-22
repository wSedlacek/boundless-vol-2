#include "bb2_ext_save.h"
#include "bb2_compat.h"
#include "bb2_sha256.h"
#if !defined(BB2_HOST_TEST)
#include "bb2_collection.h"
#endif

#include <stddef.h>
#include <string.h>

#ifdef BB2_HOST_TEST
#include <stdio.h>
static void bb2_log(const char *msg) { (void)msg; }
#else
extern void NitroPort_Log(const char *fmt, ...);
static void bb2_log(const char *msg) { NitroPort_Log("%s", msg); }
#endif

/* ============================================================================
 * Constants & Packed On-Flash Headers
 * ============================================================================ */

#define DEXEXT_SLOT_SIZE        0x20000u
#define DEXEXT_COMMIT_OFFSET    0x1FFF0u
#define DEXEXT_HEADER_SIZE      0x80u
#define DEXEXT_PAGE_SIZE        0x1000u
#define DEXEXT_MAX_FORMS        223u
#define DEXEXT_FORM_ENTRY_SIZE  20u

#define DEXNAV_SLOT_SIZE        0x1000u
#define DEXNAV_COMMIT_OFFSET    0x0FF0u
#define DEXNAV_HEADER_SIZE      0x40u

/* Packed RAM buffer offsets inside sPackedPayload[0x2722] */
#define PACK_OFF_DEX_BITS       0x0000u /* 9 * 0x9A = 0x56A */
#define PACK_OFF_LANG_BITS      0x056Au /* 7 * 0x40 = 0x1C0 */
#define PACK_OFF_DISP_FORM      0x072Au /* 1232 * 2 = 0x9A0 */
#define PACK_OFF_STOCK_DEX      0x10CAu /* 0x4DC */
#define PACK_OFF_FORM_COUNT     0x15A6u /* 4 bytes (u32) */
#define PACK_OFF_FORMS_AND_TLV  0x15AAu /* up to 0x1178 bytes */
#define PACK_MAX_TAIL_BYTES     0x1178u

#define DEX_SPECIES_MAX_EXT     0x4CFu  /* 1231 */
#define STOCK_BAG_OFFSET        0x18400u
#define STOCK_BAG_TMS_OFFSET    0x0624u
#define STOCK_BAG_TMS_CAP       109u
#define STOCK_DEX_OFFSET        0x21400u
#define STOCK_DEX_SIZE          0x04DCu

/* AL[4] / AL[8] constant table addresses (BB2 v1.1.0 + Definitive Moves v1.1.0.5) */
#define AL4_EXT_FORM_COUNTS      0x02205348u /* 84 * 4B: { u16 species, u16 count } */
#define AL4_EXT_FORM_COUNT_NUM   84u
#define AL4_FORM_ASSET_TABLE     0x02205498u /* 307 * 14B */
#define AL4_FORM_ASSET_NUM       307u
#define AL4_STOCK_FORM_TABLE     0x02207DF0u /* 21 * 6B: { u16 species, u16 bit_off, u16 count } */
#define AL4_STOCK_FORM_NUM       21u
#define AL4_EXT_ITEM_POCKETS     0x02213D20u /* 331 * u8 */
#define AL4_EXT_ITEM_POCKETS_NUM 331u
#define AL4_EXT_ITEM_SKIP        0x02213E6Cu /* 211 * u16 */
#define AL4_EXT_ITEM_SKIP_NUM    211u
#define AL4_EXTRA_TMHM_TABLE_V11 0x0221417Au /* Clean BB2 v1.1.0: 100 * 8B ({u16 item, u16 move, u16 num_flags, u16 tml_idx}) */
#define AL8_EXTRA_TMHM_TABLE_DEF 0x022408A0u /* Definitive v1.1.0.5 AL[8]: 105 * 8B (TM96..TM199 + HM07) */
#define AL4_EXTRA_TMHM_MAX       160u

static const uint8_t kB2DexNativeV2[16] = "B2DEX-native-v2"; /* 15 chars + NUL */
static const uint8_t kB2DexExtMagic[8]  = {'B','2','D','E','X','E','X','T'};
static const uint8_t kB2DexCommit[16]   = {'B','2','D','E','X','-','C','O','M','M','I','T','-','v','1','!'};
static const uint8_t kB2DexNavMagic[8]  = {'B','2','D','E','X','N','A','V'};
static const uint8_t kB2NavCommit[16]   = {'B','2','N','A','V','-','C','O','M','M','I','T','-','v','1','!'};
static const uint8_t kSchemaUuid[16]    = {
    0x93, 0x31, 0xc9, 0xa0, 0xcd, 0xb7, 0x46, 0x25,
    0x90, 0x48, 0xc4, 0x8a, 0x27, 0x6c, 0xe1, 0xaf
};

typedef struct __attribute__((packed)) {
    uint8_t magic[8];
    uint16_t version;
    uint16_t header_size;
    uint32_t payload_size;
    uint32_t page_size;
    uint32_t save_count;
    uint32_t reserved;
    uint64_t ext_generation;
    uint8_t schema_uuid[16];
    uint8_t main_save_sha256[32];
    uint8_t slot_sha256[32];
    uint8_t padding[12];
} B2DexExtHeader;

typedef struct __attribute__((packed)) {
    uint8_t magic[8];
    uint16_t version;
    uint16_t header_size;
    uint32_t payload_size;
    uint32_t save_count;
    uint32_t reserved;
    uint64_t ext_generation;
    uint8_t slot_sha256[32];
} B2DexNavHeader;

typedef struct __attribute__((packed)) {
    uint16_t species;
    uint16_t form_count;
    uint32_t seen_normal;
    uint32_t seen_shiny;
    uint32_t displayed_normal;
    uint32_t displayed_shiny;
} DexFormEntry;

typedef struct {
    char tag[4];
    uint16_t version;
    uint16_t body_size;
} TlvSpec;

static const TlvSpec kTlvSpecs[7] = {
    { {'I','T','E','M'}, 1, 0x080 },
    { {'E','V','N','T'}, 1, 0x180 },
    { {'F','U','S','N'}, 2, 0x118 },
    { {'T','M','H','M'}, 1, 0x040 },
    { {'R','G','N','F'}, 1, 0x180 },
    { {'R','G','N','V'}, 1, 0x240 },
    { {'H','V','A','R'}, 1, 0x080 },
};

/* ============================================================================
 * Little-Endian Helpers
 * ============================================================================ */

static inline uint16_t rd16(const uint8_t *p)
{
    return (uint16_t)p[0] | (uint16_t)((uint16_t)p[1] << 8);
}

static inline uint32_t rd32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static inline void wr16(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)(v >> 8);
}

static inline void wr32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)((v >> 8) & 0xFFu);
    p[2] = (uint8_t)((v >> 16) & 0xFFu);
    p[3] = (uint8_t)(v >> 24);
}

static bool buf_is_all(const uint8_t *p, size_t n, uint8_t byte_val)
{
    for (size_t i = 0; i < n; ++i) {
        if (p[i] != byte_val) {
            return false;
        }
    }
    return true;
}

static bool buf_any_nonzero(const uint8_t *p, size_t n)
{
    for (size_t i = 0; i < n; ++i) {
        if (p[i] != 0) {
            return true;
        }
    }
    return false;
}

/* ============================================================================
 * Resident Extended Save State
 * ============================================================================ */

static struct {
    void *sv;
    uint8_t *main_data;
    uint32_t state_mode;   /* 0=uninit/erased, 1=loaded/saved, 2=fresh_init */
    uint32_t faulted;
    uint32_t active_slot;  /* 0 or 1 */
    uint32_t save_phase;   /* 0=idle/compare, 1=write DEXEXT, 3=write DEXNAV, 2=stock main */
    uint32_t write_offset;
    uint32_t write_end;
    uint32_t payload_size; /* virtual payload size [0x44E0 .. 0x5658] */
    uint32_t target_slot;
    uint32_t load_generation;
} sExt;

static B2DexExtHeader sActiveHdr;
static B2DexExtHeader sPendingHdr;
static B2DexNavHeader sPendingNavHdr;
static uint8_t sPacked[BB2_DEXEXT_PACKED_SIZE];
static uint8_t sDexNavBuf[BB2_DEXNAV_PAYLOAD_SIZE];
static uint8_t sFlashScratch[0x100];

/* Runtime TLV RAM mirrors (matching AL[4] layout) */
static uint8_t sEvntBuf[0x180]; /* +0x000 flags 0x3000..0x33FF, +0x080 works 0x5000..0x507F */
static uint8_t sFusnBuf[0x118]; /* 2 * 140B fusion slots */
static uint8_t sTmhmBuf[0x040]; /* +0x000 owned bits 0x400..0x4FF, +0x020 free-space bits */
static uint8_t sRgnfBuf[0x180]; /* flags 0x3400..0x3FFF */
static uint8_t sRgnvBuf[0x240]; /* +0x000 works 0x5100..0x51FF, +0x200 flags 0x4400..0x45FF */
static uint8_t sHvarBuf[0x080]; /* works 0x5080..0x50BF */

static bool sHasTlv[7]; /* indexed 0..6 matching kTlvSpecs (0=ITEM unused here, 1..6 active) */

/* Virtual 126-slot TM/HM pocket cache */
static void *sTmCachedBag;
static uint32_t sTmCachedGen;
static Bb2BagItem sTmVirtualPocket[BB2_TMHM_POCKET_CAP];

static uint8_t *tlv_ram_buf(int idx)
{
    switch (idx) {
    case 1: return sEvntBuf;
    case 2: return sFusnBuf;
    case 3: return sTmhmBuf;
    case 4: return sRgnfBuf;
    case 5: return sRgnvBuf;
    case 6: return sHvarBuf;
    default: return NULL;
    }
}

static bool tlv_ram_is_active(int idx)
{
    if (sHasTlv[idx]) {
        return true;
    }
    const uint8_t *b = tlv_ram_buf(idx);
    if (b == NULL) {
        return false;
    }
    if (idx == 2) {
        return b[0] != 0 || b[0x8C] != 0;
    }
    return buf_any_nonzero(b, kTlvSpecs[idx].body_size);
}

static inline uint32_t dexext_slot_base(uint32_t slot) { return (slot + 4u) << 17; }
static inline uint32_t dexnav_slot_base(uint32_t slot) { return (slot + 0xC0u) << 12; }

/* ============================================================================
 * Virtual <-> Packed Payload Mapping (AL4_0x02202a38)
 * ============================================================================ */

static uint8_t *map_virtual_byte(uint32_t voff, uint8_t *out_default)
{
    if (voff < 0x1200u) {
        uint32_t sec = voff >> 9;
        uint32_t rem = voff & 0x1FFu;
        if (rem < 0x9Au) {
            return &sPacked[PACK_OFF_DEX_BITS + sec * 0x9Au + rem];
        }
        *out_default = 0x00u;
        return NULL;
    }
    if (voff < 0x2000u) {
        uint32_t lang = (voff - 0x1200u) >> 9;
        uint32_t rem = (voff - 0x1200u) & 0x1FFu;
        if (rem < 0x40u) {
            return &sPacked[PACK_OFF_LANG_BITS + lang * 0x40u + rem];
        }
        *out_default = 0x00u;
        return NULL;
    }
    if (voff < 0x4000u) {
        uint32_t rem = voff - 0x2000u;
        if (rem < 0x9A0u) {
            return &sPacked[PACK_OFF_DISP_FORM + rem];
        }
        *out_default = 0xFFu;
        return NULL;
    }
    if (voff < 0x44DCu) {
        return &sPacked[PACK_OFF_STOCK_DEX + (voff - 0x4000u)];
    }
    if (voff < 0x44E0u) {
        return &sPacked[PACK_OFF_FORM_COUNT + (voff - 0x44DCu)];
    }
    if (voff < BB2_DEXEXT_MAX_PAYLOAD) {
        return &sPacked[PACK_OFF_FORMS_AND_TLV + (voff - 0x44E0u)];
    }
    *out_default = 0x00u;
    return NULL;
}

static uint8_t read_virtual_byte(uint32_t voff)
{
    uint8_t def = 0;
    uint8_t *p = map_virtual_byte(voff, &def);
    return p != NULL ? *p : def;
}

/* ============================================================================
 * TLV & Form Entry Helpers
 * ============================================================================ */

static uint32_t get_form_count(void)
{
    return rd32(sPacked + PACK_OFF_FORM_COUNT);
}

static void set_form_count(uint32_t n)
{
    wr32(sPacked + PACK_OFF_FORM_COUNT, n);
}

static uint32_t tlv_start_voff(void)
{
    return BB2_DEXEXT_MIN_PAYLOAD + get_form_count() * DEXEXT_FORM_ENTRY_SIZE;
}

static uint8_t *tail_ptr(uint32_t voff)
{
    return sPacked + PACK_OFF_FORMS_AND_TLV + (voff - BB2_DEXEXT_MIN_PAYLOAD);
}

/* Find TLV chunk by index (0..6); returns virtual offset of 8B header, or 0 if absent. */
static uint32_t find_tlv_chunk(int target_idx, uint32_t payload_size)
{
    uint32_t pos = tlv_start_voff();
    while (pos + 8u <= payload_size) {
        const uint8_t *hdr = tail_ptr(pos);
        uint16_t bsz = rd16(hdr + 6);
        if (pos + 8u + bsz > payload_size) {
            return 0;
        }
        if (memcmp(hdr, kTlvSpecs[target_idx].tag, 4) == 0) {
            return pos;
        }
        pos += 8u + bsz;
    }
    return 0;
}

/* Insert TLV chunk in canonical ascending order if absent; returns virtual offset of 8B header or 0 on overflow. */
static uint32_t ensure_tlv_chunk(int target_idx)
{
    uint32_t existing = find_tlv_chunk(target_idx, sExt.payload_size);
    if (existing != 0) {
        return existing;
    }
    uint32_t add_len = 8u + kTlvSpecs[target_idx].body_size;
    if (sExt.payload_size + add_len > BB2_DEXEXT_MAX_PAYLOAD) {
        return 0;
    }
    /* Find insertion point so TLV tags remain strictly ascending in kTlvSpecs order */
    uint32_t pos = tlv_start_voff();
    while (pos + 8u <= sExt.payload_size) {
        const uint8_t *hdr = tail_ptr(pos);
        uint16_t bsz = rd16(hdr + 6);
        int cur_idx = -1;
        for (int k = 0; k < 7; ++k) {
            if (memcmp(hdr, kTlvSpecs[k].tag, 4) == 0) {
                cur_idx = k;
                break;
            }
        }
        if (cur_idx > target_idx) {
            break;
        }
        pos += 8u + bsz;
    }
    uint32_t move_len = sExt.payload_size - pos;
    uint8_t *dst = tail_ptr(pos);
    if (move_len > 0) {
        memmove(dst + add_len, dst, move_len);
    }
    memcpy(dst, kTlvSpecs[target_idx].tag, 4);
    wr16(dst + 4, kTlvSpecs[target_idx].version);
    wr16(dst + 6, kTlvSpecs[target_idx].body_size);
    memset(dst + 8, 0, kTlvSpecs[target_idx].body_size);
    sExt.payload_size += add_len;
    return pos;
}

/* Validate unpacked form entries + TLV chain (AL4_0x0220307c) */
static bool validate_unpacked_payload(uint32_t payload_size)
{
    if (payload_size < BB2_DEXEXT_MIN_PAYLOAD || payload_size > BB2_DEXEXT_MAX_PAYLOAD) {
        return false;
    }
    uint32_t fc = get_form_count();
    if (fc > DEXEXT_MAX_FORMS) {
        return false;
    }
    uint32_t forms_end = BB2_DEXEXT_MIN_PAYLOAD + fc * DEXEXT_FORM_ENTRY_SIZE;
    if (forms_end > payload_size) {
        return false;
    }
    int32_t prev_sp = -1;
    for (uint32_t i = 0; i < fc; ++i) {
        const uint8_t *ep = tail_ptr(BB2_DEXEXT_MIN_PAYLOAD + i * DEXEXT_FORM_ENTRY_SIZE);
        uint16_t sp = rd16(ep + 0);
        uint16_t cnt = rd16(ep + 2);
        uint32_t sn = rd32(ep + 4);
        uint32_t ss = rd32(ep + 8);
        uint32_t dn = rd32(ep + 12);
        uint32_t ds = rd32(ep + 16);
        if (sp > DEX_SPECIES_MAX_EXT || (int32_t)sp <= prev_sp) {
            return false;
        }
        if (cnt == 0 || cnt > 32u) {
            return false;
        }
        if (cnt < 32u) {
            uint32_t unused_mask = ~((1u << cnt) - 1u);
            if (((sn | ss | dn | ds) & unused_mask) != 0) {
                return false;
            }
        }
        prev_sp = (int32_t)sp;
    }

    /* Validate optional TLV chain */
    uint32_t pos = forms_end;
    int last_spec = -1;
    while (pos < payload_size) {
        if (pos + 8u > payload_size) {
            return false;
        }
        const uint8_t *hdr = tail_ptr(pos);
        uint16_t ver = rd16(hdr + 4);
        uint16_t bsz = rd16(hdr + 6);
        if (pos + 8u + bsz > payload_size) {
            return false;
        }
        int match = -1;
        for (int k = 0; k < 7; ++k) {
            if (memcmp(hdr, kTlvSpecs[k].tag, 4) == 0) {
                match = k;
                break;
            }
        }
        if (match <= last_spec) {
            return false;
        }
        if (ver != kTlvSpecs[match].version || bsz != kTlvSpecs[match].body_size) {
            return false;
        }
        const uint8_t *body = hdr + 8;
        if (match == 0) {
            /* ITEM: bits 0..638 must be 0 */
            for (uint32_t b = 0; b < 79u; ++b) {
                if (body[b] != 0) return false;
            }
            if ((body[79] & 0x7Fu) != 0) return false;
        } else if (match == 2) {
            /* FUSN: slot flags <= 1 */
            if (body[0] > 1u || body[0x8C] > 1u) return false;
        }
        last_spec = match;
        pos += 8u + bsz;
    }
    return pos == payload_size;
}

/* ============================================================================
 * B2DEX-native-v2 Main Save Hash (AL4_0x022032a0)
 * ============================================================================ */

static bool compute_main_save_sha256(const Bb2SaveCtx *ctx, uint8_t out_sha[32], bool write_crcs)
{
    if (ctx->block_count != BB2_SAVE_BLOCK_COUNT || ctx->data == NULL) {
        return false;
    }
    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    bb2_sha256_update(&sha, kB2DexNativeV2, 16);

    uint8_t *data = ctx->data;
    for (uint32_t i = 0; i < BB2_SAVE_BLOCK_COUNT; ++i) {
        uint32_t off = ctx->get_block_offset(ctx->sv, i);
        uint32_t sz = ctx->get_block_size(ctx->sv, i);
        if (off > BB2_SAVE_CRCS_OFFSET || sz > BB2_SAVE_CRCS_OFFSET - off ||
            off + sz + 4u > BB2_SAVE_CRCS_OFFSET) {
            return false;
        }
        uint16_t crc = ctx->calc_crc16(data + off, sz);
        if (write_crcs) {
            wr16(data + off + sz + 2u, crc);
            wr16(data + BB2_SAVE_CRCS_OFFSET + i * 2u, crc);
        } else {
            if (rd16(data + off + sz + 2u) != crc ||
                rd16(data + BB2_SAVE_CRCS_OFFSET + i * 2u) != crc) {
                return false;
            }
        }
        uint8_t meta[8];
        wr32(meta + 0, i);
        wr32(meta + 4, sz);
        bb2_sha256_update(&sha, meta, 8);
        bb2_sha256_update(&sha, data + off, sz);
    }

    if (write_crcs && ctx->fill_footer != NULL) {
        ctx->fill_footer(ctx->sv);
    }

    if (rd32(data + BB2_SAVE_FOOTER_OFFSET + 4u) != BB2_SAVE_TOTAL_SIZE ||
        rd32(data + BB2_SAVE_FOOTER_OFFSET + 8u) != BB2_SAVE_MAGIC) {
        return false;
    }
    uint16_t footer_crc = ctx->calc_crc16(data + BB2_SAVE_CRCS_OFFSET, BB2_SAVE_BLOCK_COUNT * 2u);
    if (rd16(data + BB2_SAVE_FOOTER_OFFSET + 14u) != footer_crc) {
        return false;
    }
    bb2_sha256_update(&sha, data + BB2_SAVE_CRCS_OFFSET, 0xC4u);
    bb2_sha256_final(&sha, out_sha);
    return true;
}

/* ============================================================================
 * Flash Slot Validation (B2DEXEXT + B2DEXNAV)
 * ============================================================================ */

static bool validate_dexext_slot(const Bb2SaveCtx *ctx, uint32_t slot,
                                 B2DexExtHeader *out_hdr,
                                 const uint8_t main_sha[32],
                                 uint32_t save_count)
{
    uint32_t base = dexext_slot_base(slot);
    uint8_t commit[16];
    if (!ctx->flash_read(base + DEXEXT_COMMIT_OFFSET, commit, 16)) {
        return false;
    }
    if (memcmp(commit, kB2DexCommit, 16) != 0) {
        return false;
    }
    B2DexExtHeader hdr;
    if (!ctx->flash_read(base, &hdr, sizeof(hdr))) {
        return false;
    }
    if (memcmp(hdr.magic, kB2DexExtMagic, 8) != 0 ||
        hdr.version != 1u ||
        hdr.header_size != DEXEXT_HEADER_SIZE ||
        hdr.payload_size < BB2_DEXEXT_MIN_PAYLOAD ||
        hdr.payload_size > BB2_DEXEXT_MAX_PAYLOAD ||
        hdr.page_size != DEXEXT_PAGE_SIZE ||
        hdr.save_count != save_count ||
        hdr.reserved != 0u ||
        hdr.ext_generation == UINT64_MAX ||
        memcmp(hdr.schema_uuid, kSchemaUuid, 16) != 0 ||
        memcmp(hdr.main_save_sha256, main_sha, 32) != 0 ||
        !buf_is_all(hdr.padding, 12, 0x00u)) {
        return false;
    }

    /* Compute slot SHA-256 over (header with slot_sha256 zeroed || payload) */
    B2DexExtHeader hdr_zero = hdr;
    memset(hdr_zero.slot_sha256, 0, 32);
    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    bb2_sha256_update(&sha, &hdr_zero, sizeof(hdr_zero));

    uint32_t rem = hdr.payload_size;
    uint32_t off = DEXEXT_HEADER_SIZE;
    while (rem > 0) {
        uint32_t chunk = rem > sizeof(sFlashScratch) ? (uint32_t)sizeof(sFlashScratch) : rem;
        if (!ctx->flash_read(base + off, sFlashScratch, chunk)) {
            return false;
        }
        bb2_sha256_update(&sha, sFlashScratch, chunk);
        off += chunk;
        rem -= chunk;
    }
    uint8_t calc_sha[32];
    bb2_sha256_final(&sha, calc_sha);
    if (memcmp(calc_sha, hdr.slot_sha256, 32) != 0) {
        return false;
    }

    /* Verify tail bytes [0x80 + payload_size .. 0x1FFEF] are all 0xFF */
    uint32_t tail_off = DEXEXT_HEADER_SIZE + hdr.payload_size;
    while (tail_off < DEXEXT_COMMIT_OFFSET) {
        uint32_t chunk = DEXEXT_COMMIT_OFFSET - tail_off;
        if (chunk > sizeof(sFlashScratch)) chunk = sizeof(sFlashScratch);
        if (!ctx->flash_read(base + tail_off, sFlashScratch, chunk)) {
            return false;
        }
        if (!buf_is_all(sFlashScratch, chunk, 0xFFu)) {
            return false;
        }
        tail_off += chunk;
    }

    if (out_hdr != NULL) {
        *out_hdr = hdr;
    }
    return true;
}

static bool validate_dexnav_slot(const Bb2SaveCtx *ctx, uint32_t slot,
                                 const B2DexExtHeader *ext_hdr,
                                 bool copy_to_ram)
{
    uint32_t base = dexnav_slot_base(slot);
    uint8_t commit[16];
    if (!ctx->flash_read(base + DEXNAV_COMMIT_OFFSET, commit, 16) ||
        memcmp(commit, kB2NavCommit, 16) != 0) {
        return false;
    }
    B2DexNavHeader hdr;
    if (!ctx->flash_read(base, &hdr, sizeof(hdr))) {
        return false;
    }
    if (memcmp(hdr.magic, kB2DexNavMagic, 8) != 0 ||
        hdr.version != 2u ||
        hdr.header_size != DEXNAV_HEADER_SIZE ||
        hdr.payload_size != BB2_DEXNAV_PAYLOAD_SIZE ||
        hdr.save_count != ext_hdr->save_count ||
        hdr.reserved != 0u ||
        hdr.ext_generation != ext_hdr->ext_generation) {
        return false;
    }

    B2DexNavHeader hdr_zero = hdr;
    memset(hdr_zero.slot_sha256, 0, 32);
    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    bb2_sha256_update(&sha, &hdr_zero, sizeof(hdr_zero));

    uint32_t off = 0;
    while (off < BB2_DEXNAV_PAYLOAD_SIZE) {
        uint32_t chunk = BB2_DEXNAV_PAYLOAD_SIZE - off;
        if (chunk > sizeof(sFlashScratch)) chunk = sizeof(sFlashScratch);
        if (!ctx->flash_read(base + DEXNAV_HEADER_SIZE + off, sFlashScratch, chunk)) {
            return false;
        }
        bb2_sha256_update(&sha, sFlashScratch, chunk);
        if (copy_to_ram) {
            memcpy(sDexNavBuf + off, sFlashScratch, chunk);
        }
        off += chunk;
    }
    uint8_t calc_sha[32];
    bb2_sha256_final(&sha, calc_sha);
    if (memcmp(calc_sha, hdr.slot_sha256, 32) != 0) {
        return false;
    }

    uint32_t tail_off = DEXNAV_HEADER_SIZE + BB2_DEXNAV_PAYLOAD_SIZE;
    while (tail_off < DEXNAV_COMMIT_OFFSET) {
        uint32_t chunk = DEXNAV_COMMIT_OFFSET - tail_off;
        if (chunk > sizeof(sFlashScratch)) chunk = sizeof(sFlashScratch);
        if (!ctx->flash_read(base + tail_off, sFlashScratch, chunk)) {
            return false;
        }
        if (!buf_is_all(sFlashScratch, chunk, 0xFFu)) {
            return false;
        }
        tail_off += chunk;
    }
    return true;
}

static void reset_optional_ram(void)
{
    memset(sEvntBuf, 0, sizeof(sEvntBuf));
    memset(sFusnBuf, 0, sizeof(sFusnBuf));
    memset(sTmhmBuf, 0, sizeof(sTmhmBuf));
    memset(sRgnfBuf, 0, sizeof(sRgnfBuf));
    memset(sRgnvBuf, 0, sizeof(sRgnvBuf));
    memset(sHvarBuf, 0, sizeof(sHvarBuf));
    memset(sDexNavBuf, 0, sizeof(sDexNavBuf));
    memset(sHasTlv, 0, sizeof(sHasTlv));
}

static void init_fresh_ext_state(void)
{
    memset(&sActiveHdr, 0, sizeof(sActiveHdr));
    memset(sPacked, 0, sizeof(sPacked));
    reset_optional_ram();
    memset(sPacked + PACK_OFF_DISP_FORM, 0xFF, 0x9A0u);
    memcpy(sActiveHdr.magic, kB2DexExtMagic, 8);
    sActiveHdr.version = 1u;
    sActiveHdr.header_size = DEXEXT_HEADER_SIZE;
    sActiveHdr.payload_size = BB2_DEXEXT_MIN_PAYLOAD;
    sActiveHdr.page_size = DEXEXT_PAGE_SIZE;
    memcpy(sActiveHdr.schema_uuid, kSchemaUuid, 16);
    sExt.active_slot = 1u; /* first save targets slot 0 */
    sExt.payload_size = BB2_DEXEXT_MIN_PAYLOAD;
    sExt.state_mode = 2u;
    sExt.faulted = 0u;
    sExt.save_phase = 0u;
}

static bool load_ext_from_flash(const Bb2SaveCtx *ctx)
{
    uint8_t main_sha[32];
    if (!compute_main_save_sha256(ctx, main_sha, false)) {
        bb2_log("[bb2-save] main save B2DEX-native-v2 SHA check failed");
        return false;
    }
    uint32_t save_count = rd32(ctx->data + BB2_SAVE_FOOTER_OFFSET);

    B2DexExtHeader hdrs[2];
    bool ok0 = validate_dexext_slot(ctx, 0, &hdrs[0], main_sha, save_count);
    bool ok1 = validate_dexext_slot(ctx, 1, &hdrs[1], main_sha, save_count);
    uint32_t slot = 0;
    if (ok0 && ok1) {
        if (hdrs[0].ext_generation > hdrs[1].ext_generation) {
            slot = 0;
        } else if (hdrs[1].ext_generation > hdrs[0].ext_generation) {
            slot = 1;
        } else if (memcmp(&hdrs[0], &hdrs[1], sizeof(B2DexExtHeader)) == 0) {
            slot = 0;
        } else {
            return false;
        }
    } else if (ok0) {
        slot = 0;
    } else if (ok1) {
        slot = 1;
    } else {
        bb2_log("[bb2-save] neither B2DEXEXT slot valid");
        return false;
    }

    if (!validate_dexnav_slot(ctx, slot, &hdrs[slot], true)) {
        memset(sDexNavBuf, 0, sizeof(sDexNavBuf));
    }

    /* Stream virtual payload from flash and unpack into sPacked */
    memset(sPacked, 0, sizeof(sPacked));
    uint32_t base = dexext_slot_base(slot);
    uint32_t psz = hdrs[slot].payload_size;
    for (uint32_t voff = 0; voff < psz; ) {
        uint32_t chunk = psz - voff;
        if (chunk > sizeof(sFlashScratch)) chunk = sizeof(sFlashScratch);
        if (!ctx->flash_read(base + DEXEXT_HEADER_SIZE + voff, sFlashScratch, chunk)) {
            return false;
        }
        for (uint32_t i = 0; i < chunk; ++i) {
            uint8_t expected_pad = 0;
            uint8_t *dst = map_virtual_byte(voff + i, &expected_pad);
            if (dst != NULL) {
                *dst = sFlashScratch[i];
            } else if (sFlashScratch[i] != expected_pad) {
                return false;
            }
        }
        voff += chunk;
    }

    if (!validate_unpacked_payload(psz)) {
        bb2_log("[bb2-save] unpacked B2DEXEXT payload validation failed");
        return false;
    }

    /* Copy present TLV chunks into runtime RAM mirrors */
    for (int k = 1; k <= 6; ++k) {
        uint32_t off = find_tlv_chunk(k, psz);
        if (off != 0) {
            memcpy(tlv_ram_buf(k), tail_ptr(off) + 8, kTlvSpecs[k].body_size);
            sHasTlv[k] = true;
        }
    }

    sActiveHdr = hdrs[slot];
    sExt.active_slot = slot;
    sExt.payload_size = psz;
    sExt.state_mode = 1u;
    sExt.faulted = 0u;
    sExt.save_phase = 0u;
    return true;
}

/* ============================================================================
 * Sync Stock Pokédex -> Extended Pokédex Mirror Before Save
 * ============================================================================ */

static DexFormEntry *find_form_entry(uint16_t species)
{
    uint32_t fc = get_form_count();
    DexFormEntry *arr = (DexFormEntry *)(sPacked + PACK_OFF_FORMS_AND_TLV);
    for (uint32_t i = 0; i < fc; ++i) {
        if (arr[i].species == species) {
            return &arr[i];
        }
    }
    return NULL;
}

static bool insert_or_update_form_entry(uint16_t species, uint16_t form_count,
                                        uint32_t sn, uint32_t ss, uint32_t dn, uint32_t ds)
{
    DexFormEntry *existing = find_form_entry(species);
    if (existing != NULL) {
        if (form_count > existing->form_count) {
            existing->form_count = form_count;
        }
        existing->seen_normal = sn;
        existing->seen_shiny = ss;
        existing->displayed_normal = dn;
        existing->displayed_shiny = ds;
        return true;
    }
    uint32_t fc = get_form_count();
    if (fc >= DEXEXT_MAX_FORMS || sExt.payload_size + DEXEXT_FORM_ENTRY_SIZE > BB2_DEXEXT_MAX_PAYLOAD) {
        return false;
    }
    uint32_t ins = 0;
    DexFormEntry *arr = (DexFormEntry *)(sPacked + PACK_OFF_FORMS_AND_TLV);
    while (ins < fc && arr[ins].species < species) {
        ++ins;
    }
    uint32_t ins_voff = BB2_DEXEXT_MIN_PAYLOAD + ins * DEXEXT_FORM_ENTRY_SIZE;
    uint32_t tail_bytes = sExt.payload_size - ins_voff;
    uint8_t *p = tail_ptr(ins_voff);
    if (tail_bytes > 0) {
        memmove(p + DEXEXT_FORM_ENTRY_SIZE, p, tail_bytes);
    }
    DexFormEntry e;
    e.species = species;
    e.form_count = form_count;
    e.seen_normal = sn;
    e.seen_shiny = ss;
    e.displayed_normal = dn;
    e.displayed_shiny = ds;
    memcpy(p, &e, sizeof(e));
    set_form_count(fc + 1u);
    sExt.payload_size += DEXEXT_FORM_ENTRY_SIZE;
    return true;
}

static void sync_stock_dex_to_packed(const uint8_t *main_data)
{
    const uint8_t *stock_dex = main_data + STOCK_DEX_OFFSET;

    /* Copy 9 species bitfields for stock species 1..649 (stored at bit (sp-1) in stock, bit sp in ext) */
    for (uint32_t sec = 0; sec < 9u; ++sec) {
        const uint8_t *src = stock_dex + 8u + sec * 0x54u;
        uint8_t *dst = sPacked + PACK_OFF_DEX_BITS + sec * 0x9Au;
        for (uint32_t sp = 1u; sp <= 649u; ++sp) {
            uint32_t sb = sp - 1u;
            bool bit = ((src[sb >> 3] >> (sb & 7u)) & 1u) != 0;
            if (bit) {
                dst[sp >> 3] |= (uint8_t)(1u << (sp & 7u));
            } else {
                dst[sp >> 3] &= (uint8_t)~(1u << (sp & 7u));
            }
        }
    }

    /* Copy 7 language bitfields for species 1..493 (stock packs 7 bits/species at stock_dex+0x328) */
    const uint8_t *stock_langs = stock_dex + 0x328u;
    for (uint32_t sp = 1u; sp <= 493u; ++sp) {
        uint32_t base_bit = (sp - 1u) * 7u;
        for (uint32_t lang = 0; lang < 7u; ++lang) {
            uint32_t b = base_bit + lang;
            bool bit = ((stock_langs[b >> 3] >> (b & 7u)) & 1u) != 0;
            uint8_t *dst = sPacked + PACK_OFF_LANG_BITS + lang * 0x40u;
            if (bit) {
                dst[sp >> 3] |= (uint8_t)(1u << (sp & 7u));
            } else {
                dst[sp >> 3] &= (uint8_t)~(1u << (sp & 7u));
            }
        }
    }

    /* Update displayed_form[1..649] for non-form species */
    for (uint32_t sp = 1u; sp <= 649u; ++sp) {
        if (bb2_dex_get_ext_form_count((uint16_t)sp) != 0 ||
            bb2_dex_get_stock_form_count((uint16_t)sp) != 0) {
            continue;
        }
        bool any_disp = false;
        for (uint32_t sec = 5u; sec <= 8u; ++sec) {
            if (bb2_dex_ext_get_bit((uint16_t)sp, sec)) {
                any_disp = true;
                break;
            }
        }
        wr16(sPacked + PACK_OFF_DISP_FORM + sp * 2u, any_disp ? 0u : 0xFFFFu);
    }

    /* Merge stock 21 multi-form species bitfields (stock_dex + 0x2FC: 4 * 11B) */
    const uint8_t *stock_tbl = bb2_al4_ptr(AL4_STOCK_FORM_TABLE, AL4_STOCK_FORM_NUM * 6u);
    if (stock_tbl != NULL) {
        const uint8_t *f_sn = stock_dex + 0x2FCu + 0u;
        const uint8_t *f_ss = stock_dex + 0x2FCu + 11u;
        const uint8_t *f_dn = stock_dex + 0x2FCu + 22u;
        const uint8_t *f_ds = stock_dex + 0x2FCu + 33u;
        for (uint32_t i = 0; i < AL4_STOCK_FORM_NUM; ++i) {
            uint16_t sp = rd16(stock_tbl + i * 6u + 0u);
            uint16_t bit_off = rd16(stock_tbl + i * 6u + 2u);
            uint16_t fcnt = rd16(stock_tbl + i * 6u + 4u);
            uint16_t ext_cnt = bb2_dex_get_ext_form_count(sp);
            uint16_t max_cnt = ext_cnt > fcnt ? ext_cnt : fcnt;
            uint32_t low_mask = (fcnt >= 32u) ? 0xFFFFFFFFu : ((1u << fcnt) - 1u);
            uint32_t sn = 0, ss = 0, dn = 0, ds = 0;
            for (uint32_t f = 0; f < fcnt && f < 32u; ++f) {
                uint32_t b = bit_off + f;
                if ((f_sn[b >> 3] >> (b & 7u)) & 1u) sn |= (1u << f);
                if ((f_ss[b >> 3] >> (b & 7u)) & 1u) ss |= (1u << f);
                if ((f_dn[b >> 3] >> (b & 7u)) & 1u) dn |= (1u << f);
                if ((f_ds[b >> 3] >> (b & 7u)) & 1u) ds |= (1u << f);
            }
            DexFormEntry *cur = find_form_entry(sp);
            if (cur != NULL) {
                uint32_t hi_mask = ~low_mask;
                sn |= (cur->seen_normal & hi_mask);
                ss |= (cur->seen_shiny & hi_mask);
                if (((cur->displayed_normal | cur->displayed_shiny) & hi_mask) != 0) {
                    dn = cur->displayed_normal & hi_mask;
                    ds = cur->displayed_shiny & hi_mask;
                }
            }
            if ((sn | ss | dn | ds) != 0 || cur != NULL) {
                insert_or_update_form_entry(sp, max_cnt, sn, ss, dn, ds);
                if ((dn | ds) != 0) {
                    uint32_t m = dn | ds;
                    uint16_t df = 0;
                    while (df < 32u && ((m >> df) & 1u) == 0) ++df;
                    if (df < max_cnt) {
                        wr16(sPacked + PACK_OFF_DISP_FORM + sp * 2u, df);
                    }
                }
            }
        }
    }

    /* Copy raw 0x4DC stock PokemonDexSave mirror */
    memcpy(sPacked + PACK_OFF_STOCK_DEX, stock_dex, STOCK_DEX_SIZE);
}

/* ============================================================================
 * Public Save Lifecycle Hooks
 * ============================================================================ */

bool bb2_is_main_save(const Bb2SaveCtx *ctx)
{
    return ctx != NULL &&
           ctx->main_offset == BB2_SAVE_MAIN_OFFSET &&
           ctx->backup_offset == BB2_SAVE_BACKUP_OFFSET &&
           ctx->save_size == BB2_SAVE_TOTAL_SIZE;
}

uint32_t bb2_on_save_load(const Bb2SaveCtx *ctx, uint32_t stock_load_result)
{
    if (!bb2_is_main_save(ctx)) {
        return stock_load_result;
    }
    sExt.sv = ctx->sv;
    sExt.main_data = ctx->data;
    sExt.load_generation++;
    sExt.state_mode = 0;
    sExt.faulted = 0;
    sExt.save_phase = 0;
    reset_optional_ram();

    if (stock_load_result == BB2_SAVE_LOAD_OK) {
        if (!load_ext_from_flash(ctx)) {
            sExt.faulted = 1;
            return BB2_SAVE_LOAD_BROKEN;
        }
#if !defined(BB2_HOST_TEST)
        if (ctx->data != NULL && ctx->get_block_offset != NULL) {
            bb2_col_sync_themes_from_cfg(ctx->data + ctx->get_block_offset(ctx->sv, 0x1Bu));
        }
#endif
        return BB2_SAVE_LOAD_OK;
    }
    if (stock_load_result == BB2_SAVE_LOAD_OK_PARTIAL) {
        (void)load_ext_from_flash(ctx);
#if !defined(BB2_HOST_TEST)
        if (ctx->data != NULL && ctx->get_block_offset != NULL) {
            bb2_col_sync_themes_from_cfg(ctx->data + ctx->get_block_offset(ctx->sv, 0x1Bu));
        }
#endif
        return BB2_SAVE_LOAD_OK_PARTIAL;
    }
    if (stock_load_result == BB2_SAVE_LOAD_NONE || stock_load_result == BB2_SAVE_LOAD_BROKEN) {
        init_fresh_ext_state();
#if !defined(BB2_HOST_TEST)
        bb2_col_sync_themes_from_cfg(NULL);
#endif
        return stock_load_result;
    }
    return stock_load_result;
}

static const uint8_t *get_extra_tmhm_table(uint32_t *out_count)
{
    /* 1. Prefer Definitive Moves v1.1.0.5 105-entry 8-byte table in AL[8]
     *    (DEF_AL13_TMTBL at rel_off 0x0EA0: 0x022408A0 on 0x0223FA00 base,
     *    0x02240B60 on r29.1 0x0223FCC0 base; {u16 item, u16 move, u16 num_flags, u16 tml_idx}). */
    uint32_t al8_base = bb2_al8_base();
    uint32_t def_addr = (al8_base != 0u) ? (al8_base + 0x0EA0u) : AL8_EXTRA_TMHM_TABLE_DEF;
    const uint8_t *def_tbl = bb2_al8_ptr(def_addr, 8u);
    if (def_tbl != NULL && rd16(def_tbl) == 1024u && rd16(def_tbl + 2u) == 581u &&
        rd16(def_tbl + 4u) == 96u && rd16(def_tbl + 6u) == 101u) {
        uint32_t n = 0;
        while (n < AL4_EXTRA_TMHM_MAX &&
               bb2_al8_ptr(def_addr + (n + 1u) * 8u, 0u) != NULL) {
            uint16_t iid = rd16(def_tbl + n * 8u);
            uint16_t mid = rd16(def_tbl + n * 8u + 2u);
            uint16_t tml = rd16(def_tbl + n * 8u + 6u);
            if (iid == 0u || mid == 0u || tml < 101u || tml > 254u) {
                break;
            }
            n++;
        }
        if (n > 0u) {
            if (out_count != NULL) *out_count = n;
            return def_tbl;
        }
    }
    /* 2. Fallback to clean BB2 v1.1.0 100-entry 8-byte table in AL[4] @ 0x0221417A. */
    const uint8_t *v11_tbl = bb2_al4_ptr(AL4_EXTRA_TMHM_TABLE_V11, 8u);
    if (v11_tbl != NULL && rd16(v11_tbl) == 1024u && rd16(v11_tbl + 2u) == 581u &&
        rd16(v11_tbl + 4u) == 96u && rd16(v11_tbl + 6u) == 101u) {
        uint32_t n = 0;
        while (n < AL4_EXTRA_TMHM_MAX &&
               bb2_al4_ptr(AL4_EXTRA_TMHM_TABLE_V11 + (n + 1u) * 8u, 0u) != NULL) {
            uint16_t iid = rd16(v11_tbl + n * 8u);
            uint16_t mid = rd16(v11_tbl + n * 8u + 2u);
            uint16_t tml = rd16(v11_tbl + n * 8u + 6u);
            if (iid == 0u || mid == 0u || tml < 101u || tml > 254u) {
                break;
            }
            n++;
        }
        if (n > 0u) {
            if (out_count != NULL) *out_count = n;
            return v11_tbl;
        }
    }
    if (out_count != NULL) *out_count = 0u;
    return NULL;
}

static void flush_tmhm_cache_to_bag(uint8_t *bag)
{
    if (bag == NULL || sTmCachedBag != bag || sTmCachedGen != sExt.load_generation) {
        return;
    }
    /* Clear extra TM/HM owned bits in sTmhmBuf[0..0x1F] */
    uint32_t tbl_cnt = 0;
    const uint8_t *tbl = get_extra_tmhm_table(&tbl_cnt);
    if (tbl != NULL) {
        for (uint32_t i = 0; i < tbl_cnt; ++i) {
            uint16_t id = rd16(tbl + i * 8u);
            if (id >= 0x400u && id < 0x500u) {
                uint32_t bit = id - 0x400u;
                sTmhmBuf[bit >> 3] &= (uint8_t)~(1u << (bit & 7u));
            }
        }
    }
    uint32_t stock_n = 0;
    uint8_t *stock_tms = bag + STOCK_BAG_TMS_OFFSET;
    for (uint32_t i = 0; i < BB2_TMHM_POCKET_CAP; ++i) {
        uint16_t id = sTmVirtualPocket[i].id;
        uint16_t qty = sTmVirtualPocket[i].count;
        if (id == 0) {
            continue;
        }
        if (bb2_extra_tmhm_find_index(id) >= 0) {
            if (id >= 0x400u && id < 0x500u) {
                uint32_t bit = id - 0x400u;
                sTmhmBuf[bit >> 3] |= (uint8_t)(1u << (bit & 7u));
            }
        } else if (stock_n < STOCK_BAG_TMS_CAP) {
            wr16(stock_tms + stock_n * 4u + 0u, id);
            wr16(stock_tms + stock_n * 4u + 2u, qty);
            stock_n++;
        }
    }
    while (stock_n < STOCK_BAG_TMS_CAP) {
        wr32(stock_tms + stock_n * 4u, 0);
        stock_n++;
    }
}

void bb2_on_begin_save(const Bb2SaveCtx *ctx)
{
    if (!bb2_is_main_save(ctx) || ctx->data == NULL) {
        return;
    }
    flush_tmhm_cache_to_bag(ctx->data + STOCK_BAG_OFFSET);
}

static bool prepare_ext_write(const Bb2SaveCtx *ctx)
{
    uint32_t cnt = *ctx->count;
    uint32_t prev = *ctx->prev_count;
    if (cnt == 0 || cnt != prev + 1u) {
        return false;
    }
    if (sExt.state_mode != 2u && (prev - sActiveHdr.save_count) > 1u) {
        return false;
    }
    if (sActiveHdr.ext_generation == UINT64_MAX) {
        return false;
    }

    sync_stock_dex_to_packed(ctx->data);

    /* Serialize active optional TLV chunks (1..6) */
    for (int k = 1; k <= 6; ++k) {
        if (!tlv_ram_is_active(k)) {
            continue;
        }
        uint32_t off = ensure_tlv_chunk(k);
        if (off == 0) {
            return false;
        }
        memcpy(tail_ptr(off) + 8, tlv_ram_buf(k), kTlvSpecs[k].body_size);
        sHasTlv[k] = true;
    }
    if (!validate_unpacked_payload(sExt.payload_size)) {
        return false;
    }

    uint8_t main_sha[32];
    if (!compute_main_save_sha256(ctx, main_sha, true)) {
        return false;
    }

    sExt.target_slot = 1u - sExt.active_slot;
    uint32_t target_base = dexext_slot_base(sExt.target_slot);

    /* Trim 0xFF tail writes if target slot tail is already 0xFF */
    sExt.write_end = DEXEXT_COMMIT_OFFSET;
    B2DexExtHeader old_hdr;
    if (ctx->flash_read(target_base, &old_hdr, sizeof(old_hdr)) &&
        memcmp(old_hdr.magic, kB2DexExtMagic, 8) == 0 &&
        old_hdr.payload_size >= BB2_DEXEXT_MIN_PAYLOAD &&
        old_hdr.payload_size <= BB2_DEXEXT_MAX_PAYLOAD) {
        uint32_t check_off = DEXEXT_HEADER_SIZE + old_hdr.payload_size;
        bool tail_ff = true;
        while (check_off < DEXEXT_COMMIT_OFFSET) {
            uint32_t chunk = DEXEXT_COMMIT_OFFSET - check_off;
            if (chunk > sizeof(sFlashScratch)) chunk = sizeof(sFlashScratch);
            if (!ctx->flash_read(target_base + check_off, sFlashScratch, chunk) ||
                !buf_is_all(sFlashScratch, chunk, 0xFFu)) {
                tail_ff = false;
                break;
            }
            check_off += chunk;
        }
        if (tail_ff) {
            uint32_t old_end = DEXEXT_HEADER_SIZE + old_hdr.payload_size;
            uint32_t new_end = DEXEXT_HEADER_SIZE + sExt.payload_size;
            sExt.write_end = old_end > new_end ? old_end : new_end;
        }
    }

    /* Build pending B2DEXEXT header and compute slot_sha256 */
    sPendingHdr = sActiveHdr;
    sPendingHdr.payload_size = sExt.payload_size;
    sPendingHdr.save_count = cnt;
    sPendingHdr.reserved = 0;
    sPendingHdr.ext_generation = sActiveHdr.ext_generation + 1u;
    memcpy(sPendingHdr.main_save_sha256, main_sha, 32);
    memset(sPendingHdr.slot_sha256, 0, 32);
    memset(sPendingHdr.padding, 0, 12);

    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    bb2_sha256_update(&sha, &sPendingHdr, sizeof(sPendingHdr));
    for (uint32_t voff = 0; voff < sExt.payload_size; ) {
        uint32_t chunk = sExt.payload_size - voff;
        if (chunk > sizeof(sFlashScratch)) chunk = sizeof(sFlashScratch);
        for (uint32_t i = 0; i < chunk; ++i) {
            sFlashScratch[i] = read_virtual_byte(voff + i);
        }
        bb2_sha256_update(&sha, sFlashScratch, chunk);
        voff += chunk;
    }
    bb2_sha256_final(&sha, sPendingHdr.slot_sha256);

    /* Clear target B2DEXEXT commit marker before starting writes */
    uint8_t zero16[16];
    memset(zero16, 0, sizeof(zero16));
    if (!ctx->flash_write(target_base + DEXEXT_COMMIT_OFFSET, zero16, 16)) {
        return false;
    }

    sExt.write_offset = 0;
    sExt.save_phase = 1u;
    return true;
}

uint32_t bb2_on_save_step_single(const Bb2SaveCtx *ctx, int *pass_ended)
{
    if (!bb2_is_main_save(ctx)) {
        return ctx->stock_save_step(ctx->sv, pass_ended);
    }
    *pass_ended = 0;
    if (sExt.faulted || sExt.state_mode == 0 || sExt.sv != ctx->sv) {
        return BB2_SAVE_STEP_NG;
    }

    if (*ctx->state == 0 && sExt.save_phase != 0) {
        sExt.faulted = 1;
        return BB2_SAVE_STEP_NG;
    }
    if (sExt.save_phase == 0) {
        if (*ctx->state == 2 && *ctx->pass == 0) {
            if (!prepare_ext_write(ctx)) {
                sExt.faulted = 1;
                return BB2_SAVE_STEP_NG;
            }
            /* Fall through into phase 1 */
        } else {
            return ctx->stock_save_step(ctx->sv, pass_ended);
        }
    }

    if (sExt.save_phase == 1u) {
        uint32_t target_base = dexext_slot_base(sExt.target_slot);
        if (sExt.write_offset < sExt.write_end) {
            uint32_t chunk = sExt.write_end - sExt.write_offset;
            if (chunk > sizeof(sFlashScratch)) chunk = sizeof(sFlashScratch);
            const uint8_t *hdr_bytes = (const uint8_t *)&sPendingHdr;
            for (uint32_t i = 0; i < chunk; ++i) {
                uint32_t pos = sExt.write_offset + i;
                if (pos < DEXEXT_HEADER_SIZE) {
                    sFlashScratch[i] = hdr_bytes[pos];
                } else if (pos < DEXEXT_HEADER_SIZE + sExt.payload_size) {
                    sFlashScratch[i] = read_virtual_byte(pos - DEXEXT_HEADER_SIZE);
                } else {
                    sFlashScratch[i] = 0xFFu;
                }
            }
            if (!ctx->flash_write(target_base + sExt.write_offset, sFlashScratch, chunk)) {
                sExt.faulted = 1;
                sExt.save_phase = 0;
                return BB2_SAVE_STEP_NG;
            }
            sExt.write_offset += chunk;
            return BB2_SAVE_STEP_CONTINUE;
        }
        /* Finish Phase 1: commit + verify B2DEXEXT, prepare B2DEXNAV */
        if (!ctx->flash_write(target_base + DEXEXT_COMMIT_OFFSET, kB2DexCommit, 16)) {
            sExt.faulted = 1;
            sExt.save_phase = 0;
            return BB2_SAVE_STEP_NG;
        }
        uint8_t check_sha[32];
        B2DexExtHeader readback;
        if (!compute_main_save_sha256(ctx, check_sha, false) ||
            !validate_dexext_slot(ctx, sExt.target_slot, &readback, check_sha, sPendingHdr.save_count) ||
            memcmp(&readback, &sPendingHdr, sizeof(B2DexExtHeader)) != 0) {
            sExt.faulted = 1;
            sExt.save_phase = 0;
            return BB2_SAVE_STEP_NG;
        }

        memset(&sPendingNavHdr, 0, sizeof(sPendingNavHdr));
        memcpy(sPendingNavHdr.magic, kB2DexNavMagic, 8);
        sPendingNavHdr.version = 2u;
        sPendingNavHdr.header_size = DEXNAV_HEADER_SIZE;
        sPendingNavHdr.payload_size = BB2_DEXNAV_PAYLOAD_SIZE;
        sPendingNavHdr.save_count = sPendingHdr.save_count;
        sPendingNavHdr.ext_generation = sPendingHdr.ext_generation;

        Bb2Sha256Ctx sha;
        bb2_sha256_init(&sha);
        bb2_sha256_update(&sha, &sPendingNavHdr, sizeof(sPendingNavHdr));
        bb2_sha256_update(&sha, sDexNavBuf, BB2_DEXNAV_PAYLOAD_SIZE);
        bb2_sha256_final(&sha, sPendingNavHdr.slot_sha256);

        uint8_t zero16[16];
        memset(zero16, 0, sizeof(zero16));
        if (!ctx->flash_write(dexnav_slot_base(sExt.target_slot) + DEXNAV_COMMIT_OFFSET, zero16, 16)) {
            sExt.faulted = 1;
            sExt.save_phase = 0;
            return BB2_SAVE_STEP_NG;
        }
        sExt.write_offset = 0;
        sExt.save_phase = 3u;
        return BB2_SAVE_STEP_CONTINUE;
    }

    if (sExt.save_phase == 3u) {
        uint32_t nav_base = dexnav_slot_base(sExt.target_slot);
        if (sExt.write_offset < DEXNAV_COMMIT_OFFSET) {
            uint32_t chunk = DEXNAV_COMMIT_OFFSET - sExt.write_offset;
            if (chunk > sizeof(sFlashScratch)) chunk = sizeof(sFlashScratch);
            const uint8_t *hdr_bytes = (const uint8_t *)&sPendingNavHdr;
            for (uint32_t i = 0; i < chunk; ++i) {
                uint32_t pos = sExt.write_offset + i;
                if (pos < DEXNAV_HEADER_SIZE) {
                    sFlashScratch[i] = hdr_bytes[pos];
                } else if (pos < DEXNAV_HEADER_SIZE + BB2_DEXNAV_PAYLOAD_SIZE) {
                    sFlashScratch[i] = sDexNavBuf[pos - DEXNAV_HEADER_SIZE];
                } else {
                    sFlashScratch[i] = 0xFFu;
                }
            }
            if (!ctx->flash_write(nav_base + sExt.write_offset, sFlashScratch, chunk)) {
                sExt.faulted = 1;
                sExt.save_phase = 0;
                return BB2_SAVE_STEP_NG;
            }
            sExt.write_offset += chunk;
            return BB2_SAVE_STEP_CONTINUE;
        }
        if (!ctx->flash_write(nav_base + DEXNAV_COMMIT_OFFSET, kB2NavCommit, 16) ||
            !validate_dexnav_slot(ctx, sExt.target_slot, &sPendingHdr, false)) {
            sExt.faulted = 1;
            sExt.save_phase = 0;
            return BB2_SAVE_STEP_NG;
        }
        sExt.save_phase = 2u;
        /* Fall through into phase 2 */
    }

    /* Phase 2: stock main save (Copy 0 + Copy 1) */
    if (*ctx->pass == 0 && (*ctx->state == 2 || *ctx->state == 7)) {
        uint8_t check_sha[32];
        if (!compute_main_save_sha256(ctx, check_sha, false) ||
            memcmp(check_sha, sPendingHdr.main_save_sha256, 32) != 0) {
            sExt.faulted = 1;
            sExt.save_phase = 0;
            return BB2_SAVE_STEP_NG;
        }
    }
    uint32_t ret = ctx->stock_save_step(ctx->sv, pass_ended);
    if (ret == BB2_SAVE_STEP_NG) {
        sExt.faulted = 1;
        sExt.save_phase = 0;
        return BB2_SAVE_STEP_NG;
    }
    if (ret == BB2_SAVE_STEP_OK) {
        sExt.active_slot = sExt.target_slot;
        sActiveHdr = sPendingHdr;
        sExt.save_phase = 0;
        sExt.state_mode = 1u;
    }
    return ret;
}

void bb2_on_new_game(void)
{
    /* Preserve sExt.sv and sExt.main_data (bound at load), but wipe all loaded
     * extended Pokédex species/forms, DexNav search levels, TLV mirrors, and
     * TM/HM cache so starting a New Game over an existing save never leaks
     * old B2DEXEXT / B2DEXNAV state into the new playthrough. */
    sExt.load_generation++;
    sTmCachedBag = NULL;
    sTmCachedGen = 0;
    memset(sTmVirtualPocket, 0, sizeof(sTmVirtualPocket));
    init_fresh_ext_state();
#if !defined(BB2_HOST_TEST)
    bb2_col_sync_themes_from_cfg(NULL);
#endif
}

void bb2_on_save_erase(bool (*flash_read)(uint32_t, void *, uint32_t),
                       bool (*flash_write)(uint32_t, const void *, uint32_t))
{
    uint8_t ff_buf[0x100];
    memset(ff_buf, 0xFF, sizeof(ff_buf));
    for (uint32_t addr = 0; addr < BB2_FLASH_SIZE; addr += sizeof(sFlashScratch)) {
        if (!flash_read(addr, sFlashScratch, sizeof(sFlashScratch))) {
            break;
        }
        if (!buf_is_all(sFlashScratch, sizeof(sFlashScratch), 0xFFu)) {
            if (!flash_write(addr, ff_buf, sizeof(ff_buf))) {
                break;
            }
        }
    }
    bb2_on_new_game();
    sExt.state_mode = 0;
}

/* ============================================================================
 * Box Block 89 Callbacks (Boxes 24..39 Metadata)
 * ============================================================================ */

unsigned int bb2_box_extra_main_get_size(void)
{
    return sizeof(Bb2BoxExtraMainSave); /* 0x290 */
}

void bb2_box_extra_main_init(void *block)
{
    Bb2BoxExtraMainSave *extra = (Bb2BoxExtraMainSave *)block;
    memset(extra, 0, sizeof(*extra));
    for (uint32_t i = 0; i < 16u; ++i) {
        uint32_t box_num = i + 25u;
        extra->names[i][0] = 0x0042u; /* 'B' */
        extra->names[i][1] = 0x004Fu; /* 'O' */
        extra->names[i][2] = 0x0058u; /* 'X' */
        extra->names[i][3] = 0x0020u; /* ' ' */
        extra->names[i][4] = (uint16_t)(0x0030u + (box_num / 10u));
        extra->names[i][5] = (uint16_t)(0x0030u + (box_num % 10u));
        extra->names[i][6] = 0xFFFFu;
        extra->wallpapers[i] = (uint8_t)((i + 24u) & 0x0Fu);
    }
}

/* ============================================================================
 * EventWork Extended Flags & Works (Domain B Area 9)
 * ============================================================================ */

void bb2_event_work_init_ext(void)
{
    memset(sEvntBuf, 0, sizeof(sEvntBuf));
    memset(sRgnfBuf, 0, sizeof(sRgnfBuf));
    memset(sRgnvBuf, 0, sizeof(sRgnvBuf));
    memset(sHvarBuf, 0, sizeof(sHvarBuf));
    memset(sDexNavBuf, 0, sizeof(sDexNavBuf));
}

uint8_t *bb2_event_work_get_flag_byte(uint16_t flag)
{
    if (flag >= 0x3000u && flag <= 0x33FFu) {
        return &sEvntBuf[(flag - 0x3000u) >> 3];
    }
    if (flag >= 0x3400u && flag <= 0x3FFFu) {
        return &sRgnfBuf[(flag - 0x3400u) >> 3];
    }
    if (flag >= 0x4400u && flag <= 0x45FFu) {
        return &sRgnvBuf[0x200u + ((flag - 0x4400u) >> 3)];
    }
    return NULL;
}

uint16_t *bb2_event_work_get_work_ptr(uint16_t work)
{
    if (work >= 0x5000u && work <= 0x507Fu) {
        return (uint16_t *)(sEvntBuf + 0x80u) + (work - 0x5000u);
    }
    if (work >= 0x5080u && work <= 0x50BFu) {
        return (uint16_t *)sHvarBuf + (work - 0x5080u);
    }
    if (work >= 0x5100u && work <= 0x51FFu) {
        return (uint16_t *)sRgnvBuf + (work - 0x5100u);
    }
    return NULL;
}

uint16_t bb2_get_level_cap_override(void)
{
    return rd16(sEvntBuf + 0x82u); /* work 0x5001 (0x0220bd22) */
}

uint16_t bb2_get_alt_style(void)
{
    return rd16(sEvntBuf + 0x84u); /* work 0x5002 (0x0220bd24) */
}

void bb2_set_alt_style(uint16_t style)
{
    wr16(sEvntBuf + 0x84u, style);
}

uint8_t *bb2_get_fusion_slot(int slot)
{
    if (slot == 0) return sFusnBuf;
    if (slot == 1) return sFusnBuf + 0x8Cu;
    return NULL;
}

uint8_t *bb2_get_dexnav_buf(void)
{
    return sDexNavBuf;
}

uint32_t bb2_get_load_generation(void)
{
    return sExt.load_generation;
}

/* ============================================================================
 * Extended Items / TM-HM / Bag Virtual Pocket (Domain B Area 7 & D Area 1)
 * ============================================================================ */

int32_t bb2_item_ext_dense_index(uint32_t item_id)
{
    if (item_id == 534u) return 0;
    if (item_id == 535u) return 1;
    if (item_id < 639u || item_id > BB2_ITEM_LAST) {
        return -1;
    }
    const uint8_t *skip = bb2_al4_ptr(AL4_EXT_ITEM_SKIP, AL4_EXT_ITEM_SKIP_NUM * 2u);
    if (skip == NULL) {
        return -1;
    }
    int32_t idx = (int32_t)(item_id - 637u);
    for (uint32_t i = 0; i < AL4_EXT_ITEM_SKIP_NUM; ++i) {
        uint16_t entry = rd16(skip + i * 2u);
        if (entry == item_id) {
            return -1;
        }
        if (entry < item_id) {
            idx--;
        }
    }
    return idx;
}

uint8_t bb2_item_ext_pocket(uint32_t item_id)
{
    int32_t idx = bb2_item_ext_dense_index(item_id);
    if (idx < 0 || (uint32_t)idx >= AL4_EXT_ITEM_POCKETS_NUM) {
        return 6u; /* BAG_POCKET_INVALID */
    }
    const uint8_t *pockets = bb2_al4_ptr(AL4_EXT_ITEM_POCKETS, AL4_EXT_ITEM_POCKETS_NUM);
    return pockets != NULL ? pockets[idx] : 6u;
}

const uint8_t *bb2_extra_tmhm_table(uint32_t *out_count)
{
    return get_extra_tmhm_table(out_count);
}

int bb2_extra_tmhm_find_index(uint16_t item_id)
{
    if (item_id < 0x400u || item_id > BB2_ITEM_LAST) {
        return -1;
    }
    uint32_t tbl_cnt = 0;
    const uint8_t *tbl = get_extra_tmhm_table(&tbl_cnt);
    if (tbl == NULL) {
        return -1;
    }
    for (uint32_t i = 0; i < tbl_cnt; ++i) {
        if (rd16(tbl + i * 8u) == item_id) {
            return (int)i;
        }
    }
    return -1;
}

uint16_t bb2_extra_tmhm_move_id(uint16_t item_id)
{
    int idx = bb2_extra_tmhm_find_index(item_id);
    if (idx < 0) return 0;
    const uint8_t *tbl = get_extra_tmhm_table(NULL);
    return rd16(tbl + (uint32_t)idx * 8u + 2u);
}

bool bb2_extra_tmhm_is_hm(uint16_t item_id)
{
    int idx = bb2_extra_tmhm_find_index(item_id);
    if (idx < 0) return false;
    const uint8_t *tbl = get_extra_tmhm_table(NULL);
    return (rd16(tbl + (uint32_t)idx * 8u + 4u) & 0x8000u) != 0u;
}

uint8_t bb2_extra_tmhm_bit_index(uint16_t item_id)
{
    int idx = bb2_extra_tmhm_find_index(item_id);
    if (idx < 0) return 0xFFu;
    const uint8_t *tbl = get_extra_tmhm_table(NULL);
    return (uint8_t)rd16(tbl + (uint32_t)idx * 8u + 6u);
}

uint16_t bb2_extra_tmhm_num_flags(uint16_t item_id)
{
    int idx = bb2_extra_tmhm_find_index(item_id);
    if (idx < 0) return 0;
    const uint8_t *tbl = get_extra_tmhm_table(NULL);
    return rd16(tbl + (uint32_t)idx * 8u + 4u);
}

bool bb2_extra_move_is_hm(uint16_t move_id)
{
    uint32_t tbl_cnt = 0;
    const uint8_t *tbl = get_extra_tmhm_table(&tbl_cnt);
    if (tbl == NULL) return false;
    for (uint32_t i = 0; i < tbl_cnt; ++i) {
        if ((rd16(tbl + i * 8u + 4u) & 0x8000u) != 0u && rd16(tbl + i * 8u + 2u) == move_id) {
            return true;
        }
    }
    return false;
}

static bool is_active_main_bag(const void *bag)
{
    return bag != NULL && sExt.main_data != NULL &&
           ((const uint8_t *)bag == sExt.main_data + STOCK_BAG_OFFSET);
}

static void rebuild_tmhm_cache(void *bag)
{
    memset(sTmVirtualPocket, 0, sizeof(sTmVirtualPocket));
    uint32_t dst = 0;
    const uint8_t *stock_tms = (const uint8_t *)bag + STOCK_BAG_TMS_OFFSET;
    for (uint32_t i = 0; i < STOCK_BAG_TMS_CAP && dst < BB2_TMHM_POCKET_CAP; ++i) {
        uint16_t id = rd16(stock_tms + i * 4u + 0u);
        uint16_t qty = rd16(stock_tms + i * 4u + 2u);
        if (id != 0) {
            sTmVirtualPocket[dst].id = id;
            sTmVirtualPocket[dst].count = qty;
            dst++;
        }
    }
    uint32_t tbl_cnt = 0;
    const uint8_t *tbl = get_extra_tmhm_table(&tbl_cnt);
    if (tbl != NULL) {
        for (uint32_t i = 0; i < tbl_cnt && dst < BB2_TMHM_POCKET_CAP; ++i) {
            uint16_t id = rd16(tbl + i * 8u);
            if (id >= 0x400u && id < 0x500u) {
                uint32_t bit = id - 0x400u;
                if ((sTmhmBuf[bit >> 3] >> (bit & 7u)) & 1u) {
                    sTmVirtualPocket[dst].id = id;
                    sTmVirtualPocket[dst].count = 1u;
                    dst++;
                }
            }
        }
    }
    sTmCachedBag = bag;
    sTmCachedGen = sExt.load_generation;
}

void bb2_bag_init_ext(void *bag)
{
    if (is_active_main_bag(bag)) {
        memset(sTmhmBuf, 0, sizeof(sTmhmBuf));
        rebuild_tmhm_cache(bag);
    }
}

bool bb2_bag_get_tmhm_virtual_pocket(void *bag, Bb2BagItem **out_items, uint32_t *out_cap)
{
    if (!is_active_main_bag(bag)) {
        return false;
    }
    if (sTmCachedBag != bag || sTmCachedGen != sExt.load_generation) {
        rebuild_tmhm_cache(bag);
    }
    *out_items = sTmVirtualPocket;
    *out_cap = BB2_TMHM_POCKET_CAP;
    return true;
}

bool bb2_bag_is_ext_free_space(uint16_t item_id)
{
    if (item_id >= 0x400u && item_id <= 0x4FFu) {
        uint32_t bit = item_id - 0x400u;
        return ((sTmhmBuf[0x20u + (bit >> 3)] >> (bit & 7u)) & 1u) != 0;
    }
    if (item_id >= 0x27Fu && item_id <= 0x3FFu) {
        uint32_t off = find_tlv_chunk(0, sExt.payload_size);
        if (off == 0) {
            return false;
        }
        const uint8_t *body = tail_ptr(off) + 8;
        return ((body[item_id >> 3] >> (item_id & 7u)) & 1u) != 0;
    }
    return false;
}

void bb2_bag_set_ext_free_space(uint16_t item_id, bool in_free_space)
{
    if (item_id >= 0x400u && item_id <= 0x4FFu) {
        uint32_t bit = item_id - 0x400u;
        if (in_free_space) {
            sTmhmBuf[0x20u + (bit >> 3)] |= (uint8_t)(1u << (bit & 7u));
        } else {
            sTmhmBuf[0x20u + (bit >> 3)] &= (uint8_t)~(1u << (bit & 7u));
        }
        return;
    }
    if (item_id >= 0x27Fu && item_id <= 0x3FFu) {
        uint32_t off = find_tlv_chunk(0, sExt.payload_size);
        if (off == 0) {
            if (!in_free_space) {
                return;
            }
            off = ensure_tlv_chunk(0);
            if (off == 0) {
                return;
            }
        }
        uint8_t *body = tail_ptr(off) + 8;
        if (in_free_space) {
            body[item_id >> 3] |= (uint8_t)(1u << (item_id & 7u));
        } else {
            body[item_id >> 3] &= (uint8_t)~(1u << (item_id & 7u));
        }
    }
}

/* ============================================================================
 * Extended Pokédex Accessors (Domain B Area 8)
 * ============================================================================ */

bool bb2_dex_is_ext_species(uint16_t species)
{
    return species >= BB2_EXT_SPECIES_FIRST && species <= BB2_EXT_SPECIES_LAST;
}

uint16_t bb2_dex_natdex_to_species(uint16_t nat_id)
{
    return nat_id >= 650u ? (uint16_t)(nat_id + 60u) : nat_id;
}

uint16_t bb2_dex_get_ext_form_count(uint16_t species)
{
    uint16_t cnt = 0;
    const uint8_t *tbl = bb2_al4_ptr(AL4_EXT_FORM_COUNTS, AL4_EXT_FORM_COUNT_NUM * 4u);
    if (tbl != NULL) {
        for (uint32_t i = 0; i < AL4_EXT_FORM_COUNT_NUM; ++i) {
            if (rd16(tbl + i * 4u) == species) {
                cnt = rd16(tbl + i * 4u + 2u);
                break;
            }
        }
    }
#if !defined(BB2_HOST_TEST)
    {
        extern uint16_t bb2_mega_dex_min_form_count(uint16_t sp);
        uint16_t mega_cnt = bb2_mega_dex_min_form_count(species);
        if (mega_cnt > cnt) {
            cnt = mega_cnt;
        }
    }
#endif
    return cnt;
}

uint16_t bb2_dex_get_stock_form_count(uint16_t species)
{
    const uint8_t *tbl = bb2_al4_ptr(AL4_STOCK_FORM_TABLE, AL4_STOCK_FORM_NUM * 6u);
    if (tbl == NULL) return 0;
    for (uint32_t i = 0; i < AL4_STOCK_FORM_NUM; ++i) {
        if (rd16(tbl + i * 6u) == species) {
            return rd16(tbl + i * 6u + 4u);
        }
    }
    return 0;
}

bool bb2_dex_is_allowed_ext_form(uint16_t species, uint32_t form)
{
    uint16_t max_forms = bb2_dex_get_ext_form_count(species);
    if (max_forms == 0 || form >= max_forms) {
        return false;
    }
    if (form == 0 || form < bb2_dex_get_stock_form_count(species)) {
        return true;
    }
#if !defined(BB2_HOST_TEST)
    {
        extern int bb2_mega_dex_find_slot(uint16_t sp, uint16_t fm);
        extern bool bb2_mega_dex_bank_ready(void);
        if (bb2_mega_dex_bank_ready() && bb2_mega_dex_find_slot(species, (uint16_t)form) >= 0) {
            return true;
        }
    }
#endif
    const uint8_t *tbl = bb2_al4_ptr(AL4_FORM_ASSET_TABLE, AL4_FORM_ASSET_NUM * 14u);
    if (tbl != NULL) {
        for (uint32_t i = 0; i < AL4_FORM_ASSET_NUM; ++i) {
            if (rd16(tbl + i * 14u) == species && rd16(tbl + i * 14u + 2u) == form) {
                return true;
            }
        }
    }
    return false;
}

bool bb2_dex_ext_get_bit(uint16_t species, uint32_t section)
{
    if (sExt.state_mode == 0 || sExt.faulted || species > DEX_SPECIES_MAX_EXT || section >= 9u) {
        return false;
    }
    const uint8_t *sec = sPacked + PACK_OFF_DEX_BITS + section * 0x9Au;
    return ((sec[species >> 3] >> (species & 7u)) & 1u) != 0;
}

void bb2_dex_ext_set_bit(uint16_t species, uint32_t section, bool val)
{
    if (sExt.state_mode == 0 || sExt.faulted || species > DEX_SPECIES_MAX_EXT || section >= 9u) {
        return;
    }
    if (sExt.save_phase != 0) {
        sExt.faulted = 1;
        return;
    }
    uint8_t *sec = sPacked + PACK_OFF_DEX_BITS + section * 0x9Au;
    if (val) {
        sec[species >> 3] |= (uint8_t)(1u << (species & 7u));
    } else {
        sec[species >> 3] &= (uint8_t)~(1u << (species & 7u));
    }
}

uint16_t bb2_dex_ext_get_displayed_form(uint16_t species)
{
    if (sExt.state_mode == 0 || sExt.faulted || species > DEX_SPECIES_MAX_EXT) {
        return 0xFFFFu;
    }
    return rd16(sPacked + PACK_OFF_DISP_FORM + species * 2u);
}

void bb2_dex_ext_set_displayed_form(uint16_t species, uint16_t form)
{
    if (sExt.state_mode == 0 || sExt.faulted || species > DEX_SPECIES_MAX_EXT) {
        return;
    }
    wr16(sPacked + PACK_OFF_DISP_FORM + species * 2u, form);
}

bool bb2_dex_ext_has_seen_form(uint16_t species, uint32_t form, bool shiny)
{
    if (sExt.state_mode == 0 || sExt.faulted || form >= 32u) {
        return false;
    }
    const DexFormEntry *e = find_form_entry(species);
    if (e == NULL || form >= e->form_count) {
        return false;
    }
    uint32_t mask = shiny ? e->seen_shiny : e->seen_normal;
    return ((mask >> form) & 1u) != 0;
}

void bb2_dex_ext_set_displayed_form_flags(uint16_t species, uint32_t form, bool shiny)
{
    if (sExt.state_mode == 0 || sExt.faulted || form >= 32u) {
        return;
    }
    DexFormEntry *e = find_form_entry(species);
    if (e == NULL || form >= e->form_count) {
        return;
    }
    e->displayed_normal = shiny ? 0u : (1u << form);
    e->displayed_shiny = shiny ? (1u << form) : 0u;
    wr16(sPacked + PACK_OFF_DISP_FORM + species * 2u, (uint16_t)form);
}

bool bb2_dex_ext_is_displayed_form_shiny(uint16_t species)
{
    if (sExt.state_mode == 0 || sExt.faulted) {
        return false;
    }
    const DexFormEntry *e = find_form_entry(species);
    return e != NULL && e->displayed_shiny != 0;
}

void bb2_dex_ext_mark_form_seen(uint16_t species, uint32_t form_count, uint32_t form, bool shiny)
{
    if (sExt.state_mode == 0 || sExt.faulted || form_count == 0 || form_count > 32u || form >= form_count) {
        return;
    }
    DexFormEntry *e = find_form_entry(species);
    if (e == NULL) {
        uint32_t bit = 1u << form;
        if (insert_or_update_form_entry(species, (uint16_t)form_count,
                                        shiny ? 0u : bit, shiny ? bit : 0u,
                                        shiny ? 0u : bit, shiny ? bit : 0u)) {
            wr16(sPacked + PACK_OFF_DISP_FORM + species * 2u, (uint16_t)form);
        }
        return;
    }
    if (form_count > e->form_count) {
        e->form_count = (uint16_t)form_count;
    }
    bool first_seen = (e->seen_normal == 0 && e->seen_shiny == 0);
    if (shiny) {
        e->seen_shiny |= (1u << form);
    } else {
        e->seen_normal |= (1u << form);
    }
    if (first_seen || (e->displayed_normal == 0 && e->displayed_shiny == 0)) {
        e->displayed_normal = shiny ? 0u : (1u << form);
        e->displayed_shiny = shiny ? (1u << form) : 0u;
        wr16(sPacked + PACK_OFF_DISP_FORM + species * 2u, (uint16_t)form);
    }
}

void bb2_dex_ext_set_displayed_sex_shiny(uint16_t species, uint32_t sex, uint32_t rare)
{
    for (uint32_t sec = 5u; sec <= 8u; ++sec) {
        bb2_dex_ext_set_bit(species, sec, false);
    }
    uint32_t target_sec = 5u + (((rare == 1u) ? 2u : 0u) | ((sex == 1u) ? 1u : 0u));
    bb2_dex_ext_set_bit(species, target_sec, true);
}

/* ============================================================================
 * Read-Only Extended Save Accessors (LiveSync Bridge)
 * ============================================================================ */

const uint8_t *bb2_ext_get_dex_section(uint32_t section, uint16_t *out_len)
{
    if (section >= 5u) {
        if (out_len != NULL) *out_len = 0;
        return NULL;
    }
    if (out_len != NULL) {
        *out_len = 0x9Au;
    }
    return sPacked + PACK_OFF_DEX_BITS + section * 0x9Au;
}

uint32_t bb2_ext_get_form_entries(uint16_t *out_species, uint32_t *out_normal,
                                  uint32_t *out_shiny, uint32_t max_entries)
{
    uint32_t fc = get_form_count();
    const DexFormEntry *arr = (const DexFormEntry *)(sPacked + PACK_OFF_FORMS_AND_TLV);
    uint32_t count = fc < max_entries ? fc : max_entries;

    for (uint32_t i = 0; i < count; ++i) {
        if (out_species != NULL) out_species[i] = arr[i].species;
        if (out_normal != NULL) out_normal[i] = arr[i].seen_normal;
        if (out_shiny != NULL) out_shiny[i] = arr[i].seen_shiny;
    }
    return count;
}

const uint8_t *bb2_ext_get_tmhm_buf(uint8_t *out_len)
{
    if (out_len != NULL) *out_len = 0x20u;
    return sTmhmBuf;
}

const uint8_t *bb2_ext_get_evnt_buf(uint16_t *out_len)
{
    if (out_len != NULL) *out_len = (uint16_t)sizeof(sEvntBuf);
    return sEvntBuf;
}

const uint8_t *bb2_ext_get_rgnf_buf(uint16_t *out_len)
{
    if (out_len != NULL) *out_len = (uint16_t)sizeof(sRgnfBuf);
    return sRgnfBuf;
}

const uint8_t *bb2_ext_get_rgnv_buf(uint16_t *out_len)
{
    if (out_len != NULL) *out_len = (uint16_t)sizeof(sRgnvBuf);
    return sRgnvBuf;
}

const uint8_t *bb2_ext_get_hvar_buf(uint16_t *out_len)
{
    if (out_len != NULL) *out_len = (uint16_t)sizeof(sHvarBuf);
    return sHvarBuf;
}
