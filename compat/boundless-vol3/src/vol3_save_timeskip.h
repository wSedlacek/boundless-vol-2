#ifndef VOL3_SAVE_TIMESKIP_H
#define VOL3_SAVE_TIMESKIP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "vol3_bw1_offsets.h"

#ifdef __cplusplus
extern "C" {
#endif

#define VOL3_LEGACY_BOX_MAX_MONS    6u
#define VOL3_PARTY_MON_RAW_BYTES    236u
#define VOL3_BOX_MON_RAW_BYTES      136u
#define VOL3_VAULT_MAX_MONS         1208u /* All 40 BW1 PC Boxes (1200) + 6 party + 2 Day Care */
#define VOL3_PLAYER_NAME_MAX        16u
#define VOL3_BW1_MEGA_STONE_MAX     16u

/*
 * Native 2 MiB Vol. 3 Save Format (sdmc:/3ds/pokebw-3ds/boundless-vol3/save.sav).
 * Distinct from Vol. 2's 1 MiB save format. Zero sidecar files.
 *   0x000000..0x0FB2FF : Boundless main/backup saves + B2DEXEXT + B2DEXNAV
 *   0x0FC000..0x0FDFFF : V3BW Metadata Slot A (8 KiB, SHA-256 + commit marker)
 *   0x0FE000..0x0FFFFF : V3BW Metadata Slot B (8 KiB, SHA-256 + commit marker)
 *   0x100000..0x13FFFF : V3PC Full Legacy PC Vault Slot A (256 KiB, up to 1208 BoxPkm)
 *   0x140000..0x17FFFF : V3PC Full Legacy PC Vault Slot B (256 KiB)
 *   0x180000..0x1FFFFF : Rosa during memories (digest at 0x1FFFE0)
 */
#define VOL3_SAVE_TOTAL_BYTES       0x200000u
#define VOL3_SAVE_FORMAT_VERSION    3u

#define VOL3_FLASH_SLOT_A_OFFSET    0x0FC000u
#define VOL3_FLASH_SLOT_B_OFFSET    0x0FE000u
#define VOL3_FLASH_SLOT_SIZE        0x002000u
#define VOL3_FLASH_COMMIT_OFFSET    0x001FF0u
#define VOL3_FLASH_COMMIT_SIZE      16u

#define VOL3_VAULT_SLOT_A_OFFSET    0x100000u
#define VOL3_VAULT_SLOT_B_OFFSET    0x140000u
#define VOL3_VAULT_SLOT_SIZE        0x040000u
#define VOL3_VAULT_COMMIT_OFFSET    0x03FFF0u
#define VOL3_VAULT_HEADER_SIZE      64u

/* Header progression bit flags stored in Vol3SaveState.header_flags (zero ABI change). */
#define VOL3_HDR_FLAG_BW1_E4_CLEARED    (1u << 0)
#define VOL3_HDR_FLAG_BW1_LIBERTY_PASS  (1u << 1)
#define VOL3_HDR_FLAG_E4_SHAUNTAL       (1u << 2)
#define VOL3_HDR_FLAG_E4_GRIMSLEY       (1u << 3)
#define VOL3_HDR_FLAG_E4_MARSHAL        (1u << 4)
#define VOL3_HDR_FLAG_E4_CAITLIN        (1u << 5)
#define VOL3_HDR_FLAG_PARTNER (1u << 8)
#define VOL3_HDR_FLAG_HILBERT (1u << 9)
/* Trainer 834's defeat flag. 0x0AFA only hides Red until midnight. */
#define VOL3_RED_DEFEATED 0x3211u
#define VOL3_HDR_FLAG_IRIS_CLEARED (1u << 7)

enum Vol3Scene {
    VOL3_SCENE_NONE,
    VOL3_SCENE_TWO_YEARS_LATER,
    VOL3_SCENE_MEMORIES,
    VOL3_SCENE_RETURN,
    VOL3_SCENE_MEETING
};

void vol3_save_after_iris(void);
bool vol3_save_take_reunion(void);
bool vol3_checkpoint_campaign(void *data, uint32_t size, bool restore);
bool vol3_rosa_checkpoint(void *data, uint32_t size, void *extra, uint32_t extra_size, bool restore);

#define VOL3_HDR_FLAG_E4_ALL_MASK       (VOL3_HDR_FLAG_E4_SHAUNTAL | VOL3_HDR_FLAG_E4_GRIMSLEY | \
                                         VOL3_HDR_FLAG_E4_MARSHAL | VOL3_HDR_FLAG_E4_CAITLIN)

typedef struct {
    uint8_t  magic[4];                                          /* "V3BW" */
    uint16_t version;                                           /* VOL3_SAVE_FORMAT_VERSION (3) */
    uint16_t header_flags;                                      /* 0 */
    uint64_t generation;                                        /* Monotonic dual-bank commit counter */
    uint8_t  active_era;                                        /* VOL3_ERA_BW2 or VOL3_ERA_BW1 */
    uint8_t  bw1_started;
    uint8_t  bw1_completed;
    uint8_t  bw2_intro_pending;                                 /* Vol3Scene, persisted until scene exits */
    uint8_t  bw1_badges;                                        /* 8 isolated BW1 Gym badges */
    uint8_t  bw1_starter;                                       /* 0=Snivy, 1=Tepig, 2=Oshawott */
    uint8_t  bw1_gender;                                        /* 0=Hilbert, 1=Hilda */
    uint8_t  bw1_mega_ring_claimed;                             /* 1 after Relic Castle Ancient Key Stone */
    uint16_t bw1_player_name[VOL3_PLAYER_NAME_MAX];             /* UTF-16LE Gen 5 name */
    uint32_t memory_link_flags;                                 /* Unlocked Memory Link events */
    uint64_t caught_statics;                                    /* Cross-era deduplicated static bitmask */
    uint8_t  bw1_mega_stone_count;                              /* Vaulted BW1 Mega Stones (0..16) */
    uint8_t  vault_unlocked;                                    /* 1 after BW2 Champion Iris Reunion */
    uint16_t vault_mon_count;                                   /* 0..1208 mons in V3PC flash vault */
    uint64_t vault_generation;                                  /* Monotonic V3PC vault commit counter */
    uint16_t bw1_mega_stones[VOL3_BW1_MEGA_STONE_MAX];          /* Item IDs earned in Act I */
    uint8_t  bw1_flags[VOL3_BW1_FLAG_COUNT / 8u];               /* 3072 isolated BW1 flags */
    uint16_t bw1_works[VOL3_BW1_WORK_COUNT];                    /* 512 isolated BW1 works */
    uint8_t  legacy_box_unlocked;                               /* Mirrors vault_unlocked */
    uint8_t  legacy_box_count;                                  /* 0..6 HoF party showcase mons */
    uint16_t vault_claimed_count;                               /* Incremental V3PC deposit progress (0..1208) */
    /* Full V3PC archives free the legacy party mirror for the inactive trainer and event state. */
    union {
        uint8_t legacy_box_mons[VOL3_LEGACY_BOX_MAX_MONS][VOL3_PARTY_MON_RAW_BYTES];
        struct {
            uint8_t partner[32];
            uint8_t other_events[1246];
            uint8_t return_cap;
        };
    };
    uint8_t  sha256[32];
} Vol3SaveState;

typedef struct {
    uint8_t  magic[4];      /* "V3PC" */
    uint16_t version;       /* 1 */
    uint16_t mon_count;     /* 0..1208 */
    uint16_t mon_size;      /* 136 */
    uint16_t reserved_u16;
    uint32_t reserved_u32;
    uint64_t generation;
    uint8_t  sha256[32];    /* SHA-256 over mon_count * 136 payload bytes */
    uint8_t  pad[8];
} Vol3VaultHeader;

typedef bool (*Vol3FlashReadFn)(uint32_t addr, void *dst, uint32_t len);
typedef bool (*Vol3FlashWriteFn)(uint32_t addr, const void *src, uint32_t len);

void vol3_save_init(void);
void vol3_save_reset_all(void);
void vol3_save_start_campaign(void);
void vol3_save_set_flash_io(Vol3FlashReadFn rd, Vol3FlashWriteFn wr);
bool vol3_save_deserialize(const uint8_t *buf, size_t len);
size_t vol3_save_serialize(uint8_t *out_buf, size_t max_len);

/* Native dual-bank flash persistence inside 2 MiB save.sav (0x0FC000..0x17FFFF). */
bool vol3_save_load_from_flash(Vol3FlashReadFn flash_read, const uint8_t binding[32], uint64_t generation);
bool vol3_save_write_to_flash(Vol3FlashWriteFn flash_write, const uint8_t binding[32]);
bool vol3_save_erase_from_flash(Vol3FlashWriteFn flash_write);

/* Streaming Full BW1 PC + Party Vault I/O (zero large RAM buffers). */
bool vol3_vault_write_begin(Vol3FlashWriteFn flash_write);
bool vol3_vault_write_mon(Vol3FlashWriteFn flash_write, const uint8_t box_mon_136[VOL3_BOX_MON_RAW_BYTES]);
bool vol3_vault_write_commit(Vol3FlashWriteFn flash_write);
uint16_t vol3_vault_read_begin(Vol3FlashReadFn flash_read);
bool vol3_vault_read_mon(Vol3FlashReadFn flash_read, uint16_t index, uint8_t out_box_mon_136[VOL3_BOX_MON_RAW_BYTES]);
Vol3FlashReadFn vol3_save_get_flash_read(void);
Vol3FlashWriteFn vol3_save_get_flash_write(void);

uint8_t vol3_get_active_era(void);
void vol3_set_active_era(uint8_t era);
bool vol3_is_bw1_era(void);

bool vol3_save_is_bw2_intro_pending(void);
void vol3_save_clear_bw2_intro_pending(void);

/* Cross-era static & legendary deduplication (matches data/vol3/statics.json). */
void vol3_static_on_flag_set(uint16_t flag, bool is_bw1_era);
void vol3_static_on_species_captured(uint16_t species_id, uint8_t form, bool is_static_battle);
bool vol3_static_is_flag_suppressed(uint16_t flag, bool is_bw1_era);
bool vol3_static_is_bit_caught(uint8_t bit);
uint64_t vol3_static_get_mask(void);

/* BW1 Ancient Key Stone, Liberty Pass, E4 progression & vaulted Mega Stone ledger. */
bool vol3_save_is_bw1_mega_ring_claimed(void);
void vol3_save_mark_bw1_mega_ring_claimed(void);
bool vol3_save_is_bw1_liberty_pass_claimed(void);
void vol3_save_mark_bw1_liberty_pass_claimed(void);
bool vol3_save_is_bw1_e4_cleared(void);
void vol3_save_mark_bw1_e4_member_defeated(uint16_t e4_bit);
void vol3_save_mark_bw1_completed(uint8_t gender, uint8_t starter, const uint16_t *player_name_u16);
uint16_t vol3_save_get_vault_claimed_count(void);
void vol3_save_set_vault_claimed_count(uint16_t count);
void vol3_save_record_bw1_mega_stone(uint16_t item_id);
uint8_t vol3_save_get_bw1_mega_stone_count(void);
uint16_t vol3_save_get_bw1_mega_stone(uint8_t idx);

/* Isolated EventWork routing for Vol. 3. */
uint8_t *vol3_event_work_get_flag_byte(uint16_t flag, uint8_t *out_bit_shift);
uint16_t *vol3_event_work_get_work_ptr(uint16_t work);

bool vol3_bw1_badge_get(uint8_t idx);
void vol3_bw1_badge_set(uint8_t idx);
uint8_t vol3_bw1_badge_count(void);

const Vol3SaveState *vol3_save_get_state(void);
bool vol3_reunited(void);
bool vol3_playing_hilbert(void);
void vol3_set_partner(const void *info);
void vol3_swap_partner(void *info);
void vol3_store_events(const void *events);
void vol3_cross_time(void *events, uint8_t cap);
void vol3_save_reset_parked_daily(size_t flags, uint16_t first, uint16_t last, size_t respawn);
bool vol3_map_is_past(void);
bool vol3_time_map_open(void);

void vol3_timeskip_archive_bw1_team(const uint8_t *raw_mons, uint8_t count,
                                    uint8_t gender, uint8_t starter,
                                    const uint16_t *player_name_u16);
bool vol3_legacy_box_has_unclaimed_team(void);
void vol3_legacy_box_mark_claimed(void);

#ifdef __cplusplus
}
#endif

#endif /* VOL3_SAVE_TIMESKIP_H */
