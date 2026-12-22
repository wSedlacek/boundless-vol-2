#include "vol3_save_timeskip.h"
#include "bb2_sha256.h"

#include <stddef.h>
#include <string.h>

#ifndef NULL
#define NULL ((void *)0)
#endif

_Static_assert(sizeof(Vol3SaveState) <= VOL3_FLASH_COMMIT_OFFSET,
               "Vol3SaveState must fit inside 8 KiB native Vol. 3 flash slot");
_Static_assert(sizeof(Vol3VaultHeader) == VOL3_VAULT_HEADER_SIZE,
               "Vol3VaultHeader must be exactly 64 bytes");
_Static_assert((VOL3_VAULT_HEADER_SIZE + (VOL3_VAULT_MAX_MONS * VOL3_BOX_MON_RAW_BYTES)) <= VOL3_VAULT_COMMIT_OFFSET,
               "Full 40-box + 6-party vault must fit inside 256 KiB V3PC flash slot");

static const uint8_t kVol3CommitMarker[VOL3_FLASH_COMMIT_SIZE] = {
    'V', 'O', 'L', '3', '-', 'C', 'O', 'M', 'M', 'I', 'T', '-', 'v', '3', '!', '!'
};

static const uint8_t kVol3VaultCommitMarker[VOL3_FLASH_COMMIT_SIZE] = {
    'V', '3', 'P', 'C', '-', 'C', 'O', 'M', 'M', 'I', 'T', '-', 'v', '1', '!', '!'
};

/* Cross-era linked static encounter flags (exact parity with data/vol3/statics.json). */
typedef struct {
    uint8_t  bit;
    uint16_t species_id;
    uint16_t bw1_flag;
    uint16_t bw2_flag;
    uint8_t  bw1_min_badges;
    uint8_t  bw1_requires_clear;
    uint8_t  require_static; /* 1 for non-legendaries (Volcarona, Musharna) that also appear wild */
} Vol3LinkedStatic;

static const Vol3LinkedStatic kLinkedStatics[] = {
    /* Vanilla BW1 native static events (bits 0..7) */
    {  0u,  638u, 0x0289u, 0x0322u, 0u, 0u, 0u }, /* Cobalion   (BW1 Mistralton Cave <-> BW2 Route 13) */
    {  1u,  639u, 0x028Au, 0x032Au, 0u, 0u, 0u }, /* Terrakion  (BW1 Trial Chamber   <-> BW2 Route 22) */
    {  2u,  640u, 0x028Bu, 0x0321u, 0u, 0u, 0u }, /* Virizion   (BW1 Rumination Fld  <-> BW2 Route 11) */
    {  3u,  637u, 0x032Au, 0x03A0u, 0u, 0u, 1u }, /* Volcarona  (BW1 Relic Castle    <-> BW2 Relic Castle) */
    {  4u,  494u, 0x030Bu, 0x30DAu, 0u, 0u, 0u }, /* Victini    (BW1 Liberty Garden  <-> BW2 Liberty Garden) */
    {  5u,  646u, 0x0321u, 0x0375u, 0u, 0u, 0u }, /* Kyurem     (BW1 Giant Chasm     <-> BW2 Giant Chasm) */
    {  6u,  518u, 0x02ECu, 0x313Eu, 0u, 0u, 1u }, /* Musharna   (BW1 Dreamyard B1F   <-> BW2 Dreamyard B1F) */
    {  7u,  645u, 0x02EEu, 0x30E0u, 0u, 0u, 0u }, /* Landorus   (BW1 Abundant Shrine <-> BW2 Abundant Shrine) */
    /* Act I BW1 Main-Story spread static shrines (bits 8..13, unlocked by BW1 badge count) */
    {  8u,  961u, 0x0B08u, 0x317Du, 4u, 0u, 0u }, /* Tapu Lele  (BW1 Lostlorn Forest <-> BW2 Lostlorn) */
    {  9u,  144u, 0x0B09u, 0x3109u, 5u, 0u, 0u }, /* Articuno   (BW1 Cold Storage    <-> BW2 Giant Chasm) */
    { 10u,  145u, 0x0B0Au, 0x30E3u, 6u, 0u, 0u }, /* Zapdos     (BW1 Chargestone B2F <-> BW2 Chargestone) */
    { 11u,  959u, 0x0B0Bu, 0x3181u, 6u, 0u, 0u }, /* Spectrier  (BW1 Celestial 1F    <-> BW2 Celestial) */
    { 12u,  647u, 0x0B0Cu, 0x30DBu, 7u, 0u, 0u }, /* Keldeo     (BW1 Moor of Icirrus <-> BW2 Pledge Grove) */
    { 13u, 1051u, 0x0B0Du, 0x3173u, 8u, 0u, 0u }, /* Ogerpon    (BW1 Route 10        <-> BW2 Victory Road) */
    /* Act I BW1 Postgame spread static shrines (bits 14..31, unlocked after BW1 HoF clear) */
    { 14u, 1012u, 0x0B0Eu, 0x317Eu, 8u, 1u, 0u }, /* Tapu Koko  (BW1 Relic Castle 1F <-> BW2 Relic Castle) */
    { 15u, 1015u, 0x0B0Fu, 0x3185u, 8u, 1u, 0u }, /* Ting-Lu    (BW1 Desert Resort   <-> BW2 Desert Resort) */
    { 16u,  251u, 0x0B10u, 0x3150u, 8u, 1u, 0u }, /* Celebi     (BW1 Pinwheel Inner  <-> BW2 Pinwheel) */
    { 17u, 1032u, 0x0B11u, 0x319Au, 8u, 1u, 0u }, /* Zeraora    (BW1 Wellspring B1F  <-> BW2 Pinwheel) */
    { 18u, 1070u, 0x0B12u, 0x317Fu, 8u, 1u, 0u }, /* Regieleki  (BW1 Chargestone B1F <-> BW2 Chargestone B2F) */
    { 19u,  972u, 0x0B13u, 0x3180u, 8u, 1u, 0u }, /* Glastrier  (BW1 Twist Mtn Low   <-> BW2 Twist Mtn) */
    { 20u, 1014u, 0x0B14u, 0x3184u, 8u, 1u, 0u }, /* Wo-Chien   (BW1 Moor of Icirrus <-> BW2 Moor of Icirrus) */
    { 21u, 1071u, 0x0B15u, 0x3158u, 8u, 1u, 0u }, /* Regidrago  (BW1 Dragonspiral 3F <-> BW2 Dragonspiral 3F) */
    { 22u,  385u, 0x0B16u, 0x3177u, 8u, 1u, 0u }, /* Jirachi    (BW1 Celestial Roof  <-> BW2 Celestial Roof) */
    { 23u,  648u, 0x0B17u, 0x317Au, 8u, 1u, 0u }, /* Meloetta   (BW1 Village Bridge  <-> BW2 Nacrene City) */
    { 24u,  967u, 0x0B18u, 0x31A0u, 8u, 1u, 0u }, /* Diancie    (BW1 Challengers 1F  <-> BW2 Victory Road) */
    { 25u,  971u, 0x0B19u, 0x3183u, 8u, 1u, 0u }, /* Marshadow  (BW1 Challengers B1F <-> BW2 Village Bridge) */
    { 26u,  649u, 0x0B1Au, 0x30EEu, 8u, 1u, 0u }, /* Genesect   (BW1 P2 Laboratory   <-> BW2 P2 Laboratory) */
    { 27u,  641u, 0x0B1Bu, 0x30DEu, 8u, 1u, 0u }, /* Tornadus   (BW1 Route 7         <-> BW2 Twist Mtn) */
    { 28u,  642u, 0x0B1Cu, 0x30DFu, 8u, 1u, 0u }, /* Thundurus  (BW1 Route 8         <-> BW2 Route 8) */
    { 29u,  969u, 0x0B1Du, 0x317Bu, 8u, 1u, 0u }, /* Tapu Bulu  (BW1 Abundant Shrine <-> BW2 Abundant Shrine) */
    { 30u, 1030u, 0x0B1Eu, 0x318Bu, 8u, 1u, 0u }, /* Enamorus   (BW1 Route 14        <-> BW2 Route 14) */
    { 31u,  966u, 0x0B1Fu, 0x317Cu, 8u, 1u, 0u }, /* Tapu Fini  (BW1 Abyssal 1F      <-> BW2 Abyssal 3F) */
    /* Act I Climax Tao Dragon guarded against BW2 Dragonspiral Lv 100 Light Stone respawn (post-0x01E0) */
    { 32u,  643u, 0x0294u, 0x0000u, 0u, 0u, 0u }, /* Reshiram   (BW1 N's Castle      <-> BW2 Dragonspiral Lv 100) */
};

static Vol3SaveState sVol3Save;
static bool sReunion;
static bool sVol3SaveReady = false;
static Vol3FlashReadFn sFlashRead = NULL;
static Vol3FlashWriteFn sFlashWrite = NULL;

/* Streaming vault write/read state (no big RAM buffers). */
static uint32_t sVaultWriteSlotBase = 0u;
static uint16_t sVaultWriteCount = 0u;
static uint64_t sVaultWriteGen = 0u;
static Bb2Sha256Ctx sVaultWriteSha;
static bool sVaultWriteActive = false;

static uint32_t sVaultReadSlotBase = 0u;
static uint16_t sVaultReadCount = 0u;

static void vol3_compute_sha256(const Vol3SaveState *st, uint8_t out[32])
{
    Bb2Sha256Ctx ctx;
    bb2_sha256_init(&ctx);
    bb2_sha256_update(&ctx, st, offsetof(Vol3SaveState, sha256));
    bb2_sha256_final(&ctx, out);
}

static bool vol3_validate_state(const Vol3SaveState *st)
{
    if (st == NULL) {
        return false;
    }
    if (st->magic[0] != 'V' || st->magic[1] != '3' ||
        st->magic[2] != 'B' || st->magic[3] != 'W' ||
        st->version != VOL3_SAVE_FORMAT_VERSION) {
        return false;
    }
    uint8_t digest[32];
    vol3_compute_sha256(st, digest);
    return memcmp(digest, st->sha256, 32u) == 0;
}

void vol3_save_reset_all(void)
{
    sReunion = false;
    memset(&sVol3Save, 0, sizeof(sVol3Save));
    sVol3Save.magic[0] = 'V';
    sVol3Save.magic[1] = '3';
    sVol3Save.magic[2] = 'B';
    sVol3Save.magic[3] = 'W';
    sVol3Save.version = VOL3_SAVE_FORMAT_VERSION;
    sVol3Save.active_era = VOL3_ERA_BW2;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
    sVol3SaveReady = true;
}

void vol3_save_start_campaign(void)
{
    /* The previous slots stay valid until the first successful save. */
    uint32_t generation = sVol3Save.generation;
    uint32_t vault_generation = sVol3Save.vault_generation;
    vol3_save_reset_all();
    sVol3Save.generation = generation;
    sVol3Save.vault_generation = vault_generation;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

void vol3_save_init(void)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
}

void vol3_save_set_flash_io(Vol3FlashReadFn rd, Vol3FlashWriteFn wr)
{
    sFlashRead = rd;
    sFlashWrite = wr;
}

Vol3FlashReadFn vol3_save_get_flash_read(void)
{
    return sFlashRead;
}

Vol3FlashWriteFn vol3_save_get_flash_write(void)
{
    return sFlashWrite;
}

bool vol3_save_deserialize(const uint8_t *buf, size_t len)
{
    if (buf == NULL || len != sizeof(Vol3SaveState)) {
        return false;
    }
    Vol3SaveState tmp;
    memcpy(&tmp, buf, sizeof(tmp));
    if (!vol3_validate_state(&tmp)) {
        return false;
    }
    sVol3Save = tmp;
    sVol3SaveReady = true;
    return true;
}

size_t vol3_save_serialize(uint8_t *out_buf, size_t max_len)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (out_buf == NULL || max_len < sizeof(Vol3SaveState)) {
        return 0u;
    }
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
    memcpy(out_buf, &sVol3Save, sizeof(Vol3SaveState));
    return sizeof(Vol3SaveState);
}

/* B2DEXEXT's slot digest covers its generation, the main save and extension.
 * Bind the existing 16-byte commit field without moving any v3 save fields. */
static void campaign_commit(const Vol3SaveState *st, const uint8_t binding[32], uint8_t *out)
{
    Bb2Sha256Ctx ctx;
    uint8_t digest[32];
    bb2_sha256_init(&ctx);
    bb2_sha256_update(&ctx, binding, 32);
    bb2_sha256_update(&ctx, st->sha256, 32);
    bb2_sha256_final(&ctx, digest);
    memcpy(out, digest, VOL3_FLASH_COMMIT_SIZE);
}

static bool vol3_read_flash_slot(Vol3FlashReadFn read, uint32_t base, Vol3SaveState *st,
                                 const uint8_t binding[32], uint64_t legacy_generation)
{
    uint8_t commit[VOL3_FLASH_COMMIT_SIZE], expected[VOL3_FLASH_COMMIT_SIZE];
    if (!read(base + VOL3_FLASH_COMMIT_OFFSET, commit, sizeof(commit)) ||
        !read(base, st, sizeof(*st)) || !vol3_validate_state(st)) return false;
    campaign_commit(st, binding, expected);
    if (memcmp(commit, expected, sizeof(commit)) == 0) return true;
    return legacy_generation != 0 && st->generation == legacy_generation &&
           memcmp(commit, kVol3CommitMarker, sizeof(commit)) == 0;
}

bool vol3_save_load_from_flash(Vol3FlashReadFn read, const uint8_t binding[32], uint64_t generation)
{
    if (!read || !binding) return false;
    Vol3SaveState a, b;
    bool okA = vol3_read_flash_slot(read, VOL3_FLASH_SLOT_A_OFFSET, &a, binding, generation);
    bool okB = vol3_read_flash_slot(read, VOL3_FLASH_SLOT_B_OFFSET, &b, binding, generation);
    if (!okA && !okB) return false;
    sVol3Save = okB && (!okA || b.generation > a.generation) ? b : a;
    sVol3SaveReady = true;
    return true;
}

bool vol3_save_write_to_flash(Vol3FlashWriteFn write, const uint8_t binding[32])
{
    if (!write || !sFlashRead || !binding || !sVol3SaveReady || sVol3Save.generation == UINT64_MAX)
        return false;
    Vol3SaveState next = sVol3Save;
    next.generation++;
    vol3_compute_sha256(&next, next.sha256);
    uint32_t base = (next.generation & 1u) ? VOL3_FLASH_SLOT_B_OFFSET : VOL3_FLASH_SLOT_A_OFFSET;
    uint8_t marker[VOL3_FLASH_COMMIT_SIZE];
    memset(marker, 0xFF, sizeof(marker));
    if (!write(base + VOL3_FLASH_COMMIT_OFFSET, marker, sizeof(marker)) ||
        !write(base, &next, sizeof(next))) return false;
    campaign_commit(&next, binding, marker);
    if (!write(base + VOL3_FLASH_COMMIT_OFFSET, marker, sizeof(marker))) return false;
    Vol3SaveState check;
    if (!vol3_read_flash_slot(sFlashRead, base, &check, binding, 0) ||
        memcmp(&check, &next, sizeof(next))) return false;
    sVol3Save = next;
    return true;
}

bool vol3_save_erase_from_flash(Vol3FlashWriteFn flash_write)
{
    vol3_save_reset_all();
    if (flash_write == NULL) {
        return false;
    }
    uint8_t ff[256];
    memset(ff, 0xFF, sizeof(ff));
    for (uint32_t off = 0u; off < (VOL3_FLASH_SLOT_SIZE * 2u); off += (uint32_t)sizeof(ff)) {
        if (!flash_write(VOL3_FLASH_SLOT_A_OFFSET + off, ff, (uint32_t)sizeof(ff))) {
            return false;
        }
    }
    if (!flash_write(VOL3_SAVE_TOTAL_BYTES - 32u, ff, 32u)) return false;
    /* Invalidate both V3PC Full PC Vault slots (headers & commit markers). */
    (void)flash_write(VOL3_VAULT_SLOT_A_OFFSET, ff, VOL3_VAULT_HEADER_SIZE);
    (void)flash_write(VOL3_VAULT_SLOT_A_OFFSET + VOL3_VAULT_COMMIT_OFFSET, ff, VOL3_FLASH_COMMIT_SIZE);
    (void)flash_write(VOL3_VAULT_SLOT_B_OFFSET, ff, VOL3_VAULT_HEADER_SIZE);
    (void)flash_write(VOL3_VAULT_SLOT_B_OFFSET + VOL3_VAULT_COMMIT_OFFSET, ff, VOL3_FLASH_COMMIT_SIZE);
    return true;
}

/* ============================================================================
 * Native Dual-Bank Full BW1 PC + Party Vault (0x100000..0x17FFFF)
 * ============================================================================ */

bool vol3_vault_write_begin(Vol3FlashWriteFn flash_write)
{
    if (flash_write == NULL) {
        return false;
    }
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVaultWriteGen = sVol3Save.vault_generation + 1u;
    sVaultWriteSlotBase = ((sVaultWriteGen & 1u) != 0u)
                              ? VOL3_VAULT_SLOT_B_OFFSET
                              : VOL3_VAULT_SLOT_A_OFFSET;
    sVaultWriteCount = 0u;
    bb2_sha256_init(&sVaultWriteSha);

    uint8_t blank[VOL3_FLASH_COMMIT_SIZE];
    memset(blank, 0xFF, sizeof(blank));
    if (!flash_write(sVaultWriteSlotBase + VOL3_VAULT_COMMIT_OFFSET, blank, VOL3_FLASH_COMMIT_SIZE)) {
        sVaultWriteActive = false;
        return false;
    }
    sVaultWriteActive = true;
    return true;
}

bool vol3_vault_write_mon(Vol3FlashWriteFn flash_write, const uint8_t box_mon_136[VOL3_BOX_MON_RAW_BYTES])
{
    if (!sVaultWriteActive || flash_write == NULL || box_mon_136 == NULL) {
        return false;
    }
    if (sVaultWriteCount >= VOL3_VAULT_MAX_MONS) {
        return false;
    }
    uint32_t addr = sVaultWriteSlotBase + VOL3_VAULT_HEADER_SIZE +
                    ((uint32_t)sVaultWriteCount * VOL3_BOX_MON_RAW_BYTES);
    if (!flash_write(addr, box_mon_136, VOL3_BOX_MON_RAW_BYTES)) {
        sVaultWriteActive = false;
        return false;
    }
    bb2_sha256_update(&sVaultWriteSha, box_mon_136, VOL3_BOX_MON_RAW_BYTES);
    sVaultWriteCount++;
    return true;
}

bool vol3_vault_write_commit(Vol3FlashWriteFn flash_write)
{
    if (!sVaultWriteActive || flash_write == NULL) {
        return false;
    }
    sVaultWriteActive = false;

    Vol3VaultHeader hdr;
    memset(&hdr, 0, sizeof(hdr));
    hdr.magic[0] = 'V';
    hdr.magic[1] = '3';
    hdr.magic[2] = 'P';
    hdr.magic[3] = 'C';
    hdr.version = 1u;
    hdr.mon_count = sVaultWriteCount;
    hdr.mon_size = VOL3_BOX_MON_RAW_BYTES;
    hdr.generation = sVaultWriteGen;
    bb2_sha256_final(&sVaultWriteSha, hdr.sha256);

    if (!flash_write(sVaultWriteSlotBase, &hdr, (uint32_t)sizeof(hdr))) {
        return false;
    }
    if (!flash_write(sVaultWriteSlotBase + VOL3_VAULT_COMMIT_OFFSET,
                     kVol3VaultCommitMarker, VOL3_FLASH_COMMIT_SIZE)) {
        return false;
    }
    sVol3Save.vault_generation = sVaultWriteGen;
    sVol3Save.vault_mon_count = sVaultWriteCount;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
    return true;
}

static bool vol3_validate_vault_slot(Vol3FlashReadFn flash_read, uint32_t base, Vol3VaultHeader *out_hdr)
{
    uint8_t commit[VOL3_FLASH_COMMIT_SIZE];
    if (!flash_read(base + VOL3_VAULT_COMMIT_OFFSET, commit, VOL3_FLASH_COMMIT_SIZE)) {
        return false;
    }
    if (memcmp(commit, kVol3VaultCommitMarker, VOL3_FLASH_COMMIT_SIZE) != 0) {
        return false;
    }
    if (!flash_read(base, out_hdr, (uint32_t)sizeof(Vol3VaultHeader))) {
        return false;
    }
    if (out_hdr->magic[0] != 'V' || out_hdr->magic[1] != '3' ||
        out_hdr->magic[2] != 'P' || out_hdr->magic[3] != 'C' ||
        out_hdr->version != 1u || out_hdr->mon_size != VOL3_BOX_MON_RAW_BYTES ||
        out_hdr->mon_count > VOL3_VAULT_MAX_MONS) {
        return false;
    }
    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    uint8_t tmp[VOL3_BOX_MON_RAW_BYTES];
    for (uint16_t i = 0u; i < out_hdr->mon_count; i++) {
        uint32_t addr = base + VOL3_VAULT_HEADER_SIZE + ((uint32_t)i * VOL3_BOX_MON_RAW_BYTES);
        if (!flash_read(addr, tmp, VOL3_BOX_MON_RAW_BYTES)) {
            return false;
        }
        bb2_sha256_update(&sha, tmp, VOL3_BOX_MON_RAW_BYTES);
    }
    uint8_t digest[32];
    bb2_sha256_final(&sha, digest);
    return memcmp(digest, out_hdr->sha256, 32u) == 0;
}

uint16_t vol3_vault_read_begin(Vol3FlashReadFn flash_read)
{
    sVaultReadSlotBase = 0u;
    sVaultReadCount = 0u;
    if (flash_read == NULL) {
        return 0u;
    }
    if (!sVol3SaveReady || !sVol3Save.vault_generation) return 0u;
    uint32_t base = (sVol3Save.vault_generation & 1u) ? VOL3_VAULT_SLOT_B_OFFSET : VOL3_VAULT_SLOT_A_OFFSET;
    Vol3VaultHeader hdr;
    if (!vol3_validate_vault_slot(flash_read, base, &hdr) ||
        hdr.generation != sVol3Save.vault_generation || hdr.mon_count != sVol3Save.vault_mon_count)
        return 0u;
    sVaultReadSlotBase = base;
    sVaultReadCount = hdr.mon_count;
    return sVaultReadCount;
}

bool vol3_vault_read_mon(Vol3FlashReadFn flash_read, uint16_t index, uint8_t out_box_mon_136[VOL3_BOX_MON_RAW_BYTES])
{
    if (flash_read == NULL || out_box_mon_136 == NULL ||
        sVaultReadSlotBase == 0u || index >= sVaultReadCount) {
        return false;
    }
    uint32_t addr = sVaultReadSlotBase + VOL3_VAULT_HEADER_SIZE +
                    ((uint32_t)index * VOL3_BOX_MON_RAW_BYTES);
    return flash_read(addr, out_box_mon_136, VOL3_BOX_MON_RAW_BYTES);
}

/* ============================================================================
 * Era, Timeskip, Statics & Mega Ring State
 * ============================================================================ */

uint8_t vol3_get_active_era(void)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    return sVol3Save.active_era;
}

void vol3_set_active_era(uint8_t era)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVol3Save.active_era = (era == VOL3_ERA_BW1) ? VOL3_ERA_BW1 : VOL3_ERA_BW2;
    if (sVol3Save.active_era == VOL3_ERA_BW1) {
        sVol3Save.bw1_started = 1u;
    }
}

bool vol3_is_bw1_era(void)
{
    return vol3_get_active_era() == VOL3_ERA_BW1;
}

void vol3_save_after_iris(void)
{
    if (vol3_is_bw1_era() || (sVol3Save.header_flags & VOL3_HDR_FLAG_IRIS_CLEARED)) {
        return;
    }
    sVol3Save.header_flags |= VOL3_HDR_FLAG_IRIS_CLEARED;
    sVol3Save.bw2_intro_pending = sVol3Save.bw1_completed ? VOL3_SCENE_MEETING : VOL3_SCENE_MEMORIES;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

/* Keep the original Rosa digest address for existing saves. Verify
 * the entire checkpoint before replacing any live blocks. */
#define ROSA_BASE (VOL3_VAULT_SLOT_B_OFFSET + VOL3_VAULT_SLOT_SIZE)
#define ROSA_END VOL3_SAVE_TOTAL_BYTES

bool vol3_rosa_checkpoint(void *data, uint32_t size, void *extra, uint32_t extra_size, bool restore)
{
    uint8_t digest[32], expected[32], chunk[1024];
    const uint32_t capacity = ROSA_END - ROSA_BASE - sizeof(digest);
    if (!data || !extra || !size || size > capacity || extra_size > capacity - size ||
        !sFlashRead || (!restore && !sFlashWrite)) {
        return false;
    }
    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    bb2_sha256_update(&sha, &size, sizeof(size));
    if (!restore) {
        bb2_sha256_update(&sha, data, size);
        bb2_sha256_update(&sha, extra, extra_size);
        bb2_sha256_final(&sha, expected);
        if (!sFlashWrite(ROSA_BASE, data, size) || !sFlashWrite(ROSA_BASE + size, extra, extra_size) ||
            !sFlashWrite(ROSA_END - sizeof(expected), expected, sizeof(expected))) return false;
        bb2_sha256_init(&sha);
        bb2_sha256_update(&sha, &size, sizeof(size));
    }
    if (!sFlashRead(ROSA_END - sizeof(digest), digest, sizeof(digest))) return false;
    if (!restore && memcmp(expected, digest, sizeof(expected))) return false;
    memcpy(expected, digest, sizeof(expected));
    for (uint32_t pos = 0; pos < size + extra_size;) {
        uint32_t n = size + extra_size - pos;
        if (n > sizeof(chunk)) n = sizeof(chunk);
        if (!sFlashRead(ROSA_BASE + pos, chunk, n)) return false;
        bb2_sha256_update(&sha, chunk, n);
        pos += n;
    }
    bb2_sha256_final(&sha, digest);
    if (memcmp(digest, expected, sizeof(digest))) return false;
    return !restore || (sFlashRead(ROSA_BASE, data, size) && sFlashRead(ROSA_BASE + size, extra, extra_size));
}

bool vol3_save_is_bw2_intro_pending(void)
{
    if (!sVol3SaveReady) {
        return false;
    }
    return sVol3Save.bw2_intro_pending != 0u;
}

bool vol3_reunited(void)
{
    return sVol3SaveReady && sVol3Save.bw1_completed && !sVol3Save.bw2_intro_pending &&
           (sVol3Save.header_flags & VOL3_HDR_FLAG_IRIS_CLEARED);
}

bool vol3_playing_hilbert(void)
{
    return vol3_reunited() ? (sVol3Save.header_flags & VOL3_HDR_FLAG_HILBERT) != 0 : vol3_is_bw1_era();
}

void vol3_set_partner(const void *info)
{
    memcpy(sVol3Save.partner, info, sizeof(sVol3Save.partner));
    sVol3Save.header_flags |= VOL3_HDR_FLAG_PARTNER;
}

void vol3_swap_partner(void *info)
{
    uint8_t old[sizeof(sVol3Save.partner)];
    memcpy(old, info, sizeof(old));
    memcpy(info, sVol3Save.partner, sizeof(old));
    vol3_set_partner(old);
    sVol3Save.header_flags ^= VOL3_HDR_FLAG_HILBERT;
}

void vol3_store_events(const void *events)
{
    memcpy(sVol3Save.other_events, events, sizeof(sVol3Save.other_events));
}

/* Fly rebuilds actors and zone state. Keep the inactive script block in
 * V3BW so that only a normal save commits either side of a crossing. */
void vol3_cross_time(void *events, uint8_t cap)
{
    bool past = vol3_is_bw1_era();
    if (!past) sVol3Save.return_cap = cap;
    uint8_t *live = events;
    for (size_t i = 0; i < sizeof(sVol3Save.other_events); ++i) {
        uint8_t old = live[i];
        live[i] = sVol3Save.other_events[i];
        sVol3Save.other_events[i] = old;
    }
    vol3_set_active_era(past ? VOL3_ERA_BW2 : VOL3_ERA_BW1);
}

void vol3_save_reset_parked_daily(size_t flags, uint16_t first, uint16_t last, size_t respawn)
{
    for (uint16_t flag = first; flag <= last; ++flag)
        sVol3Save.other_events[flags + flag / 8u] &= (uint8_t)~(1u << (flag & 7u));
    sVol3Save.other_events[respawn] = 1u;
}

bool vol3_save_take_reunion(void)
{
    bool pending = sReunion;
    sReunion = false;
    return pending;
}

void vol3_save_clear_bw2_intro_pending(void)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sReunion = sVol3Save.bw2_intro_pending == VOL3_SCENE_RETURN ||
               sVol3Save.bw2_intro_pending == VOL3_SCENE_MEETING;
    sVol3Save.bw2_intro_pending = 0u;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

void vol3_static_on_flag_set(uint16_t flag, bool is_bw1_era)
{
    if (!sVol3SaveReady || !is_bw1_era) {
        return;
    }
    /* Only Vol. 3's dedicated BW1 shrine flags (0x0B08..0x0B1F, set strictly on BATTLE_RESULT_CAPTURE
     * in vol3_bw1_statics.c) may mark caught_statics via FlagSet. Vanilla NPC hide flags (bits 0..7, 32)
     * are initialized on Frame 1 by PlayerInitSetup and also toggled on KO/flee, so they are tracked
     * strictly on real capture via vol3_static_on_species_captured(). */
    uint16_t norm = flag;
    if (norm >= VOL3_BW1_FLAG_BASE && norm < (VOL3_BW1_FLAG_BASE + VOL3_BW1_FLAG_COUNT)) {
        norm = (uint16_t)(norm - VOL3_BW1_FLAG_BASE);
    }
    if (norm < 0x0B08u || norm > 0x0B1Fu) {
        return;
    }
    for (size_t i = 0u; i < (sizeof(kLinkedStatics) / sizeof(kLinkedStatics[0])); i++) {
        if (kLinkedStatics[i].bw1_flag == norm) {
            sVol3Save.caught_statics |= (1ull << kLinkedStatics[i].bit);
            return;
        }
    }
}

void vol3_static_on_species_captured(uint16_t species_id, uint8_t form, bool is_static_battle)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    /* Guard regional variants (e.g. Johto Galarian Articuno/Zapdos form=1) from suppressing Kanto form=0 statics. */
    if (species_id == 0u || form != 0u) {
        return;
    }
    for (size_t i = 0u; i < (sizeof(kLinkedStatics) / sizeof(kLinkedStatics[0])); i++) {
        if (kLinkedStatics[i].species_id == species_id) {
            if (kLinkedStatics[i].require_static != 0u && !is_static_battle) {
                return;
            }
            sVol3Save.caught_statics |= (1ull << kLinkedStatics[i].bit);
            return;
        }
    }
}

bool vol3_static_is_flag_suppressed(uint16_t flag, bool is_bw1_era)
{
    if (!sVol3SaveReady) {
        return false;
    }
    uint16_t norm = flag;
    if (is_bw1_era && norm >= VOL3_BW1_FLAG_BASE && norm < (VOL3_BW1_FLAG_BASE + VOL3_BW1_FLAG_COUNT)) {
        norm = (uint16_t)(norm - VOL3_BW1_FLAG_BASE);
    }
    for (size_t i = 0u; i < (sizeof(kLinkedStatics) / sizeof(kLinkedStatics[0])); i++) {
        uint16_t target = is_bw1_era ? kLinkedStatics[i].bw1_flag : kLinkedStatics[i].bw2_flag;
        if (target != 0u && norm == target) {
            /* The automatic timeskip leaves eastern Unova shrines to Rosa. */
            if (!is_bw1_era && !kLinkedStatics[i].require_static && !kLinkedStatics[i].bw1_requires_clear) {
                return true;
            }
            if ((sVol3Save.caught_statics & (1ull << kLinkedStatics[i].bit)) != 0ull) {
                return true;
            }
            if (is_bw1_era) {
                if (kLinkedStatics[i].bw1_requires_clear != 0u) {
                    return true;
                }
                if (kLinkedStatics[i].bw1_min_badges != 0u && vol3_bw1_badge_count() < kLinkedStatics[i].bw1_min_badges) {
                    return true;
                }
            }
            return false;
        }
    }
    return false;
}

bool vol3_static_is_bit_caught(uint8_t bit)
{
    if (!sVol3SaveReady || bit >= 64u) {
        return false;
    }
    return (sVol3Save.caught_statics & (1ull << bit)) != 0ull;
}

uint64_t vol3_static_get_mask(void)
{
    if (!sVol3SaveReady) {
        return 0ull;
    }
    return sVol3Save.caught_statics;
}

bool vol3_save_is_bw1_mega_ring_claimed(void)
{
    if (!sVol3SaveReady) {
        return false;
    }
    return sVol3Save.bw1_mega_ring_claimed != 0u;
}

void vol3_save_mark_bw1_mega_ring_claimed(void)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVol3Save.bw1_mega_ring_claimed = 1u;
}

bool vol3_save_is_bw1_liberty_pass_claimed(void)
{
    return sVol3SaveReady && ((sVol3Save.header_flags & VOL3_HDR_FLAG_BW1_LIBERTY_PASS) != 0u);
}

void vol3_save_mark_bw1_liberty_pass_claimed(void)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVol3Save.header_flags |= VOL3_HDR_FLAG_BW1_LIBERTY_PASS;
}

bool vol3_save_is_bw1_e4_cleared(void)
{
    return sVol3SaveReady && ((sVol3Save.header_flags & VOL3_HDR_FLAG_BW1_E4_CLEARED) != 0u);
}

void vol3_save_mark_bw1_e4_member_defeated(uint16_t e4_bit)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVol3Save.header_flags |= e4_bit;
    if ((sVol3Save.header_flags & VOL3_HDR_FLAG_E4_ALL_MASK) == VOL3_HDR_FLAG_E4_ALL_MASK) {
        sVol3Save.header_flags |= VOL3_HDR_FLAG_BW1_E4_CLEARED;
    }
}

void vol3_save_mark_bw1_completed(uint8_t gender, uint8_t starter, const uint16_t *player_name_u16)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVol3Save.bw1_completed = 1u;
    sVol3Save.bw2_intro_pending = (sVol3Save.header_flags & VOL3_HDR_FLAG_IRIS_CLEARED)
        ? VOL3_SCENE_RETURN : VOL3_SCENE_TWO_YEARS_LATER;
    sVol3Save.bw1_gender = gender;
    sVol3Save.bw1_starter = starter;
    sVol3Save.memory_link_flags = 0xFFFFFFFFu;
    if (player_name_u16 != NULL) {
        memset(sVol3Save.bw1_player_name, 0, sizeof(sVol3Save.bw1_player_name));
        for (size_t i = 0u; i < VOL3_PLAYER_NAME_MAX - 1u; i++) {
            sVol3Save.bw1_player_name[i] = player_name_u16[i];
            if (player_name_u16[i] == 0xFFFFu || player_name_u16[i] == 0u) {
                break;
            }
        }
    }
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

uint16_t vol3_save_get_vault_claimed_count(void)
{
    return sVol3SaveReady ? sVol3Save.vault_claimed_count : 0u;
}

void vol3_save_set_vault_claimed_count(uint16_t count)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVol3Save.vault_claimed_count = count;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

void vol3_save_record_bw1_mega_stone(uint16_t item_id)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (item_id == 0u) {
        return;
    }
    for (uint8_t i = 0u; i < sVol3Save.bw1_mega_stone_count && i < VOL3_BW1_MEGA_STONE_MAX; i++) {
        if (sVol3Save.bw1_mega_stones[i] == item_id) {
            return;
        }
    }
    if (sVol3Save.bw1_mega_stone_count < VOL3_BW1_MEGA_STONE_MAX) {
        sVol3Save.bw1_mega_stones[sVol3Save.bw1_mega_stone_count++] = item_id;
    }
}

uint8_t vol3_save_get_bw1_mega_stone_count(void)
{
    if (!sVol3SaveReady) {
        return 0u;
    }
    return sVol3Save.bw1_mega_stone_count;
}

uint16_t vol3_save_get_bw1_mega_stone(uint8_t idx)
{
    if (!sVol3SaveReady || idx >= sVol3Save.bw1_mega_stone_count || idx >= VOL3_BW1_MEGA_STONE_MAX) {
        return 0u;
    }
    return sVol3Save.bw1_mega_stones[idx];
}

uint8_t *vol3_event_work_get_flag_byte(uint16_t flag, uint8_t *out_bit_shift)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (flag >= VOL3_BW1_FLAG_BASE && flag < (VOL3_BW1_FLAG_BASE + VOL3_BW1_FLAG_COUNT)) {
        uint16_t idx = (uint16_t)(flag - VOL3_BW1_FLAG_BASE);
        if (out_bit_shift != NULL) {
            *out_bit_shift = (uint8_t)(idx & 7u);
        }
        return &sVol3Save.bw1_flags[idx >> 3];
    }
    if (sVol3Save.active_era == VOL3_ERA_BW1 && flag >= 0x0064u && flag < VOL3_BW1_FLAG_COUNT) {
        if (out_bit_shift != NULL) {
            *out_bit_shift = (uint8_t)(flag & 7u);
        }
        return &sVol3Save.bw1_flags[flag >> 3];
    }
    return NULL;
}

uint16_t *vol3_event_work_get_work_ptr(uint16_t work)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (work >= VOL3_BW1_WORK_BASE && work < (VOL3_BW1_WORK_BASE + VOL3_BW1_WORK_COUNT)) {
        return &sVol3Save.bw1_works[work - VOL3_BW1_WORK_BASE];
    }
    if (sVol3Save.active_era == VOL3_ERA_BW1 && work >= 0x4020u && work < (0x4000u + VOL3_BW1_WORK_COUNT)) {
        return &sVol3Save.bw1_works[work - 0x4000u];
    }
    return NULL;
}

bool vol3_bw1_badge_get(uint8_t idx)
{
    if (!sVol3SaveReady || idx >= 8u) {
        return false;
    }
    return (sVol3Save.bw1_badges & (uint8_t)(1u << idx)) != 0u;
}

void vol3_bw1_badge_set(uint8_t idx)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (idx < 8u) {
        sVol3Save.bw1_badges |= (uint8_t)(1u << idx);
    }
}

uint8_t vol3_bw1_badge_count(void)
{
    if (!sVol3SaveReady) {
        return 0u;
    }
    uint8_t n = 0u;
    for (uint8_t i = 0u; i < 8u; i++) {
        if (sVol3Save.bw1_badges & (uint8_t)(1u << i)) {
            n++;
        }
    }
    return n;
}

const Vol3SaveState *vol3_save_get_state(void)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    return &sVol3Save;
}

void vol3_timeskip_archive_bw1_team(const uint8_t *raw_mons, uint8_t count,
                                    uint8_t gender, uint8_t starter,
                                    const uint16_t *player_name_u16)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (count > VOL3_LEGACY_BOX_MAX_MONS) {
        count = VOL3_LEGACY_BOX_MAX_MONS;
    }
    sVol3Save.legacy_box_count = count;
    if (raw_mons != NULL && count > 0u) {
        memcpy(sVol3Save.legacy_box_mons, raw_mons, (size_t)count * VOL3_PARTY_MON_RAW_BYTES);
    }
    sVol3Save.bw1_gender = gender;
    sVol3Save.bw1_starter = starter;
    memset(sVol3Save.bw1_player_name, 0, sizeof(sVol3Save.bw1_player_name));
    if (player_name_u16 != NULL) {
        for (size_t i = 0u; i < 8u; i++) {
            sVol3Save.bw1_player_name[i] = player_name_u16[i];
        }
    }
    sVol3Save.bw1_completed = 1u;
    sVol3Save.bw2_intro_pending = (sVol3Save.header_flags & VOL3_HDR_FLAG_IRIS_CLEARED)
        ? VOL3_SCENE_RETURN : VOL3_SCENE_TWO_YEARS_LATER;
    sVol3Save.memory_link_flags = 0xFFFFFFFFu;
    sVol3Save.active_era = VOL3_ERA_BW2;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

bool vol3_legacy_box_has_unclaimed_team(void)
{
    if (!sVol3SaveReady) {
        return false;
    }
    return sVol3Save.bw1_completed != 0u &&
           sVol3Save.vault_unlocked == 0u &&
           (sVol3Save.vault_mon_count > 0u || sVol3Save.legacy_box_count > 0u);
}

void vol3_legacy_box_mark_claimed(void)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVol3Save.vault_unlocked = 1u;
    sVol3Save.legacy_box_unlocked = 1u;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}
