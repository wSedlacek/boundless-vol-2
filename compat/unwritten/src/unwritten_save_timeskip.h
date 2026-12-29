#ifndef UNWRITTEN_SAVE_TIMESKIP_H
#define UNWRITTEN_SAVE_TIMESKIP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "unwritten_bw1_offsets.h"

#ifdef __cplusplus
extern "C" {
#endif

#define UNWRITTEN_LEGACY_BOX_MAX_MONS    6u
#define UNWRITTEN_PARTY_MON_RAW_BYTES    236u
#define UNWRITTEN_BOX_MON_RAW_BYTES      136u
#define UNWRITTEN_VAULT_MAX_MONS         1208u /* All 40 BW1 PC Boxes (1200) + 6 party + 2 Day Care */
#define UNWRITTEN_PLAYER_NAME_MAX        16u
#define UNWRITTEN_BW1_MEGA_STONE_MAX     16u

/*
 * Native 2 MiB Unwritten Save Format (sdmc:/3ds/pokebw-3ds/unwritten/save.sav).
 * Distinct from Vol. 2's 1 MiB save format. Zero sidecar files.
 *   0x000000..0x0FB2FF : Boundless main/backup saves + B2DEXEXT + B2DEXNAV
 *   0x0FC000..0x0FDFFF : UNWR Metadata Slot A (8 KiB, SHA-256 + commit marker)
 *   0x0FE000..0x0FFFFF : UNWR Metadata Slot B (8 KiB, SHA-256 + commit marker)
 *   0x100000..0x13FFFF : UWPC Full Legacy PC Vault Slot A (256 KiB, up to 1208 BoxPkm)
 *                        (0x130000..0x130FFF: Act I Pokédex Snapshot, 0x131000..0x131FFF: Act II Pokédex Snapshot,
 *                         0x132000..0x132FFF: Act I Bag Snapshot)
 *   0x140000..0x17FFFF : UWPC Full Legacy PC Vault Slot B (256 KiB)
 *   0x180000..0x1FFFFF : Rosa during memories (digest at 0x1FFFE0)
 */
#define UNWRITTEN_SAVE_TOTAL_BYTES       0x200000u
#define UNWRITTEN_SAVE_FORMAT_VERSION    3u

#define UNWRITTEN_FLASH_SLOT_A_OFFSET    0x0FC000u
#define UNWRITTEN_FLASH_SLOT_B_OFFSET    0x0FE000u
#define UNWRITTEN_FLASH_SLOT_SIZE        0x002000u
#define UNWRITTEN_POKETCH_OFFSET         0x000C00u
#define UNWRITTEN_FRONTIER_DATA_OFFSET   0x000BC0u
#define UNWRITTEN_FLASH_COMMIT_OFFSET    0x001FF0u
#define UNWRITTEN_FLASH_COMMIT_SIZE      16u

#define UNWRITTEN_VAULT_SLOT_A_OFFSET    0x100000u
#define UNWRITTEN_VAULT_SLOT_B_OFFSET    0x140000u
#define UNWRITTEN_VAULT_SLOT_SIZE        0x040000u
#define UNWRITTEN_VAULT_COMMIT_OFFSET    0x03FFF0u
#define UNWRITTEN_VAULT_HEADER_SIZE      64u

/* Separate Act I & Act II Pokédex snapshots in Vault Slot A's unused headroom (0x128200..0x13FFEF). */
#define UNWRITTEN_DEX_SLOT_ACT1          0u
#define UNWRITTEN_DEX_SLOT_ACT2          1u
#define UNWRITTEN_DEX_SLOT_COUNT         2u
#define UNWRITTEN_DEX_SLOT_ACT1_OFFSET   0x130000u
#define UNWRITTEN_DEX_SLOT_ACT2_OFFSET   0x131000u
#define UNWRITTEN_DEX_SNAPSHOT_SLOT_SIZE 0x001000u
#define UNWRITTEN_DEX_HEADER_SIZE        64u
#define UNWRITTEN_DEX_MAX_PAYLOAD_SIZE   (UNWRITTEN_DEX_SNAPSHOT_SLOT_SIZE - UNWRITTEN_DEX_HEADER_SIZE)
#define UNWRITTEN_STOCK_DEX_BYTES        0x04DCu

/* Act I Bag snapshot in Vault Slot A headroom (0x132000..0x132FFF, 4 KiB). */
#define UNWRITTEN_BAG_SNAPSHOT_ACT1_OFFSET 0x132000u
#define UNWRITTEN_BAG_SNAPSHOT_SLOT_SIZE   0x001000u
#define UNWRITTEN_BAG_MAX_PAYLOAD_SIZE     (UNWRITTEN_BAG_SNAPSHOT_SLOT_SIZE - UNWRITTEN_DEX_HEADER_SIZE)

/* Bit flags stored in UnwrittenSaveState.dex_snapshot_flags. */
#define UNWRITTEN_DEX_FLAG_ACT1_SAVED        (1u << 0)
#define UNWRITTEN_DEX_FLAG_ACT2_SAVED        (1u << 1)
#define UNWRITTEN_DEX_FLAG_HILBERT_ACTIVE    (1u << 2)
#define UNWRITTEN_DEX_FLAG_ACT1_BAG_SAVED    (1u << 3)
#define UNWRITTEN_DEX_FLAG_ACT1_BAG_CLAIMED  (1u << 4)

/* Header progression bit flags stored in UnwrittenSaveState.header_flags (zero ABI change). */
#define UNWRITTEN_HDR_FLAG_BW1_E4_CLEARED    (1u << 0)
#define UNWRITTEN_HDR_FLAG_BW1_LIBERTY_PASS  (1u << 1)
#define UNWRITTEN_HDR_FLAG_E4_SHAUNTAL       (1u << 2)
#define UNWRITTEN_HDR_FLAG_E4_GRIMSLEY       (1u << 3)
#define UNWRITTEN_HDR_FLAG_E4_MARSHAL        (1u << 4)
#define UNWRITTEN_HDR_FLAG_E4_CAITLIN        (1u << 5)
#define UNWRITTEN_HDR_FLAG_KANTO_BEFORE_SINNOH (1u << 6)
#define UNWRITTEN_HDR_FLAG_PARTNER (1u << 8)
#define UNWRITTEN_HDR_FLAG_HILBERT (1u << 9)
/* Trainer 834's defeat flag. 0x0AFA only hides Red until midnight. */
#define UNWRITTEN_RED_DEFEATED 0x3211u
#define UNWRITTEN_HDR_FLAG_IRIS_CLEARED (1u << 7)
/* Act II dragon version (Black 2 / Black Kyurem vs. White 2 / White Kyurem) in header_flags bits 10..11.
 * Order 1 derives from Act I's 0x41F0 choice; Order 2 rolls a 50/50 coin flip at game creation. */
#define UNWRITTEN_HDR_ACT2_DRAGON_SHIFT      10u
#define UNWRITTEN_HDR_ACT2_DRAGON_MASK       (0x3u << UNWRITTEN_HDR_ACT2_DRAGON_SHIFT)

/* The active accent lives in Config. Zero in older saves selects the partner's gender default. */
#define UNWRITTEN_HDR_PARTNER_ACCENT_SHIFT 12u
#define UNWRITTEN_HDR_PARTNER_ACCENT_MASK  (0xFu << UNWRITTEN_HDR_PARTNER_ACCENT_SHIFT)

enum UnwrittenAct2DragonVersion {
    UNWRITTEN_ACT2_DRAGON_UNSET  = 0,
    UNWRITTEN_ACT2_DRAGON_BLACK2 = 1, /* Black Kyurem / Zekrom (matches Act I Truth) */
    UNWRITTEN_ACT2_DRAGON_WHITE2 = 2  /* White Kyurem / Reshiram (matches Act I Ideals) */
};

enum UnwrittenScene {
    UNWRITTEN_SCENE_NONE,
    UNWRITTEN_SCENE_TWO_YEARS_LATER,
    UNWRITTEN_SCENE_MEMORIES,
    UNWRITTEN_SCENE_RETURN,
    UNWRITTEN_SCENE_MEETING,
    UNWRITTEN_SCENE_ACT3_WAKE
};

enum UnwrittenCampaignStage {
    UNWRITTEN_STAGE_ACT1 = 0,
    UNWRITTEN_STAGE_ACT2 = 1,
    UNWRITTEN_STAGE_ACT2_FRACTURED = 2,
    UNWRITTEN_STAGE_ACT3_JOHTO = 3,
    UNWRITTEN_STAGE_ACT3_HILBERT_FOUND = 4,
    UNWRITTEN_STAGE_RETURN1_CLEARED = 5,
    UNWRITTEN_STAGE_TRUE_ENDING = 6
};

enum UnwrittenEnding {
    UNWRITTEN_ENDING_NONE = 0,
    UNWRITTEN_ENDING_HILBERT = 1,
    UNWRITTEN_ENDING_ROSA = 2,
    UNWRITTEN_ENDING_BOTH = 3
};

uint8_t unwritten_ending_for_answer(uint8_t answer);
uint8_t unwritten_ending(void);

enum UnwrittenIdeologyChoice {
    UNWRITTEN_IDEOLOGY_UNSET = 0,
    UNWRITTEN_IDEOLOGY_TRUTH = 1,
    UNWRITTEN_IDEOLOGY_IDEALS = 2,
    UNWRITTEN_IDEOLOGY_NEGATED = 3
};

void unwritten_save_after_iris(void);
bool unwritten_save_take_reunion(void);
bool unwritten_checkpoint_campaign(void *data, uint32_t size, bool restore);
bool unwritten_checkpoint_snapshot_rosa(void *data, uint32_t size);
void unwritten_checkpoint_reset_ext_for_bw1(void);
uint32_t unwritten_checkpoint_extra_size(void);
bool unwritten_rosa_checkpoint(void *data, uint32_t size, void *extra, uint32_t extra_size, bool restore);
bool unwritten_rosa_checkpoint_verify(uint32_t size, uint32_t extra_size);
bool unwritten_rosa_checkpoint_read_slice(uint32_t offset, void *dst, uint32_t len);

#define UNWRITTEN_HDR_FLAG_E4_ALL_MASK       (UNWRITTEN_HDR_FLAG_E4_SHAUNTAL | UNWRITTEN_HDR_FLAG_E4_GRIMSLEY | \
                                         UNWRITTEN_HDR_FLAG_E4_MARSHAL | UNWRITTEN_HDR_FLAG_E4_CAITLIN)

/* Slots of a stock Bag: 310 items, 83 Key Items, 109 TMs, 48 medicine and 64 Berries */
#define UNWRITTEN_BAG_SLOT_COUNT 614u

enum UnwrittenEscapePhase {
    UNWRITTEN_ESCAPE_BEFORE,
    UNWRITTEN_ESCAPE_ACTIVE, /* Hilbert alone in the Power Plant; Rosa's things are parked */
    UNWRITTEN_ESCAPE_JOINED
};

/* Act III from Dragon's Den on. Stage 3 covers chapters 0..5 and stage 4 the rest. */
enum UnwrittenAct3Chapter {
    UNWRITTEN_ACT3_CH_START = 0,
    UNWRITTEN_ACT3_CH_SIEGE = 1,        /* N and Hilbert left Dragon's Den for Ilex */
    UNWRITTEN_ACT3_CH_KIDNAPPED = 2,    /* The shrine went dark; seek Ho-Oh */
    UNWRITTEN_ACT3_CH_HO_OH = 3,        /* Ho-Oh caught; run east to Kanto */
    UNWRITTEN_ACT3_CH_KANTO = 4,        /* Through the blockade; Viridian Gym shelter */
    UNWRITTEN_ACT3_CH_ESCAPE = 5,       /* Hilbert's breakout */
    UNWRITTEN_ACT3_CH_JOINED = 6,       /* Together in the Power Plant */
    UNWRITTEN_ACT3_CH_SAFFRON = 7,      /* Power Plant cleared */
    UNWRITTEN_ACT3_CH_SILPH_DONE = 8,   /* Both Giovannis beaten */
    UNWRITTEN_ACT3_CH_SHRINE_LIT = 9    /* Returns #1 and #2 open */
};

typedef struct {
    uint8_t  magic[4]; /* "V3RE"; older saves hold leftovers of the showcase party here */
    uint8_t  escape_phase;
    uint8_t  chapter;
    uint8_t  surplus_pending;
    uint8_t  reserved;
    uint32_t act1_cash;
    uint8_t  act1_ext_tms[32];                              /* Bit (item - 0x400): TMs stored outside BagSave */
    uint8_t  bag_claimed[(UNWRITTEN_BAG_SLOT_COUNT + 7u) / 8u];  /* Slots of the waiting snapshot already added */
    uint8_t  reserved2;
    uint16_t vault2_claimed;                                /* Rosa's Unova Pokémon already back in the boxes */
} UnwrittenReunionState;

typedef struct {
    uint8_t  magic[4];                                          /* "UNWR" */
    uint16_t version;                                           /* UNWRITTEN_SAVE_FORMAT_VERSION (3) */
    uint16_t header_flags;                                      /* 0 */
    uint64_t generation;                                        /* Monotonic dual-bank commit counter */
    uint8_t  active_era;                                        /* UNWRITTEN_ERA_BW2 or UNWRITTEN_ERA_BW1 */
    uint8_t  bw1_started;
    uint8_t  bw1_completed;
    uint8_t  bw2_intro_pending;                                 /* UnwrittenScene, persisted until scene exits */
    uint8_t  bw1_badges;                                        /* 8 isolated BW1 Gym badges */
    uint8_t  bw1_starter;                                       /* 0=Snivy, 1=Tepig, 2=Oshawott */
    uint8_t  bw1_gender;                                        /* 0=Hilbert, 1=Hilda */
    uint8_t  bw1_mega_ring_claimed;                             /* 1 after Relic Castle Ancient Key Stone */
    uint16_t bw1_player_name[UNWRITTEN_PLAYER_NAME_MAX];             /* UTF-16LE Gen 5 name */
    uint32_t memory_link_flags;                                 /* Unlocked Memory Link events */
    /* Occupies the 4-byte alignment gap before caught_statics (offset 60..63); preserves sha256 offset 2948. */
    uint8_t  campaign_stage;                                    /* UnwrittenCampaignStage (0..6) */
    uint8_t  bw1_ideology_choice;                               /* UnwrittenIdeologyChoice (0..3) */
    uint8_t  act2_fracture_vault_active;                        /* 1 while Rosa's Act II team is vaulted */
    uint8_t  dex_snapshot_flags;                                /* UNWRITTEN_DEX_FLAG_* bitmask */
    uint64_t caught_statics;                                    /* Cross-era deduplicated static bitmask */
    uint8_t  bw1_mega_stone_count;                              /* Vaulted BW1 Mega Stones (0..16) */
    uint8_t  vault_unlocked;                                    /* 1 once Hilbert's boxes are claimed */
    uint16_t vault_mon_count;                                   /* 0..1208 mons in UWPC flash vault */
    uint64_t vault_generation;                                  /* Monotonic UWPC vault commit counter */
    uint16_t bw1_mega_stones[UNWRITTEN_BW1_MEGA_STONE_MAX];          /* Item IDs earned in Act I */
    uint8_t  bw1_flags[UNWRITTEN_BW1_FLAG_COUNT / 8u];               /* 3072 isolated BW1 flags */
    uint16_t bw1_works[UNWRITTEN_BW1_WORK_COUNT];                    /* 512 isolated BW1 works */
    uint8_t  legacy_box_unlocked;                               /* Mirrors vault_unlocked */
    uint8_t  legacy_box_count;                                  /* 0..6 HoF party showcase mons */
    uint16_t vault_claimed_count;                               /* Incremental UWPC deposit progress (0..1208) */
    /* Full UWPC archives free the legacy party mirror for the inactive trainer and event state. */
    union {
        uint8_t legacy_box_mons[UNWRITTEN_LEGACY_BOX_MAX_MONS][UNWRITTEN_PARTY_MON_RAW_BYTES];
        struct {
            uint8_t partner[32];
            uint8_t other_events[1246];
            uint8_t return_cap;
            uint8_t union_pad;
            UnwrittenReunionState reunion;
        };
    };
    uint8_t  sha256[32];
} UnwrittenSaveState;

typedef struct {
    uint8_t  magic[4];      /* "UWPC" */
    uint16_t version;       /* 1 */
    uint16_t mon_count;     /* 0..1208 */
    uint16_t mon_size;      /* 136 */
    uint16_t reserved_u16;
    uint32_t reserved_u32;
    uint64_t generation;
    uint8_t  sha256[32];    /* SHA-256 over mon_count * 136 payload bytes */
    uint8_t  pad[8];
} UnwrittenVaultHeader;

typedef struct {
    uint8_t  magic[4];      /* "UWDX" */
    uint16_t version;       /* 1 */
    uint8_t  slot_id;       /* UNWRITTEN_DEX_SLOT_ACT1 or UNWRITTEN_DEX_SLOT_ACT2 */
    uint8_t  reserved_u8;
    uint32_t payload_size;  /* Snapshot byte count (0x4DC for stock PokemonDexSave) */
    uint32_t reserved_u32;
    uint8_t  sha256[32];    /* SHA-256 over payload_size bytes */
    uint8_t  pad[16];
} UnwrittenDexSnapshotHeader;

typedef bool (*UnwrittenFlashReadFn)(uint32_t addr, void *dst, uint32_t len);
typedef bool (*UnwrittenFlashWriteFn)(uint32_t addr, const void *src, uint32_t len);

void unwritten_save_init(void);
void unwritten_save_reset_all(void);
void unwritten_save_start_campaign(void);
void unwritten_save_set_flash_io(UnwrittenFlashReadFn rd, UnwrittenFlashWriteFn wr);
bool unwritten_save_deserialize(const uint8_t *buf, size_t len);
size_t unwritten_save_serialize(uint8_t *out_buf, size_t max_len);

/* Native dual-bank flash persistence inside 2 MiB save.sav (0x0FC000..0x17FFFF). */
typedef struct {
    uint32_t marks[12];
    uint8_t pixels[120]; /* Four 2-bit dots per byte, 24 by 20. */
} UnwrittenWatchData;

enum { REST_TOWER = 1, REST_FACTORY, REST_HALL, REST_CASTLE, REST_ARCADE };

typedef struct UnwrittenFrontierRest {
    uint8_t facility, mode, round, flags;
    uint16_t trainers[7];
    uint8_t slots[4], levels[4];
    uint16_t party_signature;
    uint32_t pid[4], ot[4];
    uint8_t payload[36];
} UnwrittenFrontierRest;

const UnwrittenFrontierRest *unwritten_frontier_rest(void);
void unwritten_frontier_store(const UnwrittenFrontierRest *rest);
void unwritten_frontier_mark_resumed(void);
void unwritten_frontier_retire(void);

typedef struct {
    uint16_t rooms[2];
    uint16_t best[2];
} UnwrittenTowerRecords;
UnwrittenTowerRecords unwritten_tower_records(void);
void unwritten_tower_store(const UnwrittenTowerRecords *records);

typedef struct {
    uint16_t rooms, best, trades;
} UnwrittenFactoryRecord;
UnwrittenFactoryRecord unwritten_factory_record(unsigned mode);
void unwritten_factory_store(unsigned mode, UnwrittenFactoryRecord record);

typedef struct {
    uint16_t rooms, best, points, upgrades;
} UnwrittenCastleRecord;
UnwrittenCastleRecord unwritten_castle_record(unsigned mode);
void unwritten_castle_store(unsigned mode, UnwrittenCastleRecord record);

typedef struct {
    uint16_t rooms, best;
    uint8_t prints, board;
} UnwrittenArcadeRecord;
UnwrittenArcadeRecord unwritten_arcade_record(unsigned mode);
void unwritten_arcade_store(unsigned mode, UnwrittenArcadeRecord record);

// NPC1 permanent receipts 30..31 track the trip, 32..127 hold six one-based Box positions.
#define UNWRITTEN_SINNOH_TRIP 30u
#define UNWRITTEN_SINNOH_REUNITED 31u
void unwritten_sinnoh_store_team(const uint16_t positions[6]);
uint16_t unwritten_sinnoh_team_position(unsigned member);
bool unwritten_sinnoh_npc_get(unsigned bit);
bool unwritten_sinnoh_npc_set(unsigned bit);
void unwritten_sinnoh_npc_new_day(void);

typedef struct {
    uint16_t species, wins;
    uint8_t ranks[17], prints;
    uint8_t best[1026];
    uint16_t extended[40][2];
} UnwrittenHallRecord;
UnwrittenHallRecord *unwritten_hall_record(unsigned mode);
uint16_t unwritten_hall_best(const UnwrittenHallRecord *record, unsigned species);
void unwritten_hall_note_win(UnwrittenHallRecord *record);

#define UNWRITTEN_THANKS_LENGTH 10
void unwritten_tablet_write(const uint16_t *name, unsigned length);
bool unwritten_tablet_read(uint16_t *name);


#define UNWRITTEN_POFFIN_CAPACITY 100
typedef struct {
    uint8_t flavor[5];
    uint8_t smoothness;
} UnwrittenPoffin;

typedef struct {
    uint8_t count, hall_visit, hall_gift, reserved;
    UnwrittenPoffin entries[UNWRITTEN_POFFIN_CAPACITY];
} UnwrittenPoffinCase;

UnwrittenPoffinCase *unwritten_poffin_case(void);

typedef struct {
    uint32_t minute;
    uint16_t growth;
    uint8_t item, stage, remaining, moisture, rating, cycles;
} UnwrittenBerryPlot;

enum { UNWRITTEN_MULCH_GROWTH = 1, UNWRITTEN_MULCH_DAMP, UNWRITTEN_MULCH_STABLE, UNWRITTEN_MULCH_GOOEY };
uint8_t unwritten_berry_duration(uint16_t growth, bool ripe);
#define UNWRITTEN_DAYCARE_BYTES 468u
void *unwritten_solaceon_daycare(void);
UnwrittenBerryPlot *unwritten_berry_plot(unsigned index, uint32_t minute);
uint16_t unwritten_berry_model(unsigned index, uint16_t original);
bool unwritten_save_load_from_flash(UnwrittenFlashReadFn flash_read, const uint8_t binding[32], uint64_t generation);
bool unwritten_save_write_to_flash(UnwrittenFlashWriteFn flash_write, const uint8_t binding[32]);
void unwritten_save_relocate_sinnoh(uint16_t story, uint16_t *const zones[], size_t count);
bool unwritten_save_erase_from_flash(UnwrittenFlashWriteFn flash_write);

/* Streaming Full BW1 PC + Party Vault I/O (zero large RAM buffers). */
bool unwritten_vault_write_begin(UnwrittenFlashWriteFn flash_write);
bool unwritten_vault_write_mon(UnwrittenFlashWriteFn flash_write, const uint8_t box_mon_136[UNWRITTEN_BOX_MON_RAW_BYTES]);
bool unwritten_vault_write_commit(UnwrittenFlashWriteFn flash_write);
uint16_t unwritten_vault_read_begin(UnwrittenFlashReadFn flash_read);
bool unwritten_vault_read_mon(UnwrittenFlashReadFn flash_read, uint16_t index, uint8_t out_box_mon_136[UNWRITTEN_BOX_MON_RAW_BYTES]);
UnwrittenFlashReadFn unwritten_save_get_flash_read(void);
UnwrittenFlashWriteFn unwritten_save_get_flash_write(void);

uint8_t unwritten_get_active_era(void);
void unwritten_set_active_era(uint8_t era);
bool unwritten_is_bw1_era(void);

/* Unwritten Story State Machine, Act I Truth/Ideals choice, and Option A cap helper. */
uint8_t unwritten_save_get_campaign_stage(void);
void unwritten_save_set_campaign_stage(uint8_t stage);
uint8_t unwritten_save_get_ideology_choice(void);
void unwritten_save_set_ideology_choice(uint8_t choice);
void unwritten_sync_bw1_ideology_from_work(uint16_t val);
bool unwritten_save_is_act2_fracture_vault_active(void);
void unwritten_save_set_act2_fracture_vault_active(bool active);
uint8_t unwritten_save_get_dex_snapshot_flags(void);
void unwritten_save_set_hilbert_dex_active(bool active);
uint8_t unwritten_save_get_act2_dragon_version(void);
void unwritten_save_set_act2_dragon_version(uint8_t version);
uint8_t unwritten_save_roll_act2_dragon_coinflip(uint32_t entropy);
bool unwritten_save_has_dragon_paradox(void);
void unwritten_save_set_pending_scene(uint8_t scene);
bool unwritten_save_is_act3_fresh_johto(void);
bool unwritten_save_is_true_ending(void);
uint16_t unwritten_save_get_story_action_result(void);
void unwritten_save_set_story_action_result(uint16_t result);
bool unwritten_can_cross_era_to_zone(uint16_t zone);
uint16_t unwritten_story_work_id_from_ptr(const uint16_t *ptr);
uint32_t unwritten_compute_act3_level_cap(uint8_t campaign_stage, uint8_t johto_badges,
                                     bool johto_vr_done, bool johto_hof_done, bool red_defeated);

/* Separate Act I & Act II Pokédex snapshots (0x130000..0x131FFF) and Act I Bag snapshot (0x132000..0x132FFF). */
bool unwritten_dex_snapshot_save(uint8_t slot_id, const void *dex_buf, uint32_t dex_size);
bool unwritten_dex_snapshot_load(uint8_t slot_id, void *dex_buf, uint32_t dex_size);
bool unwritten_dex_snapshot_exists(uint8_t slot_id);
bool unwritten_dex_merge_into(void *dst_dex_buf, const void *src_dex_buf, uint32_t dex_size);
bool unwritten_bag_snapshot_save(const void *bag_buf, uint32_t bag_size);
bool unwritten_commit_act1_archive(const void *dex, uint32_t dex_size, const void *bag, uint32_t bag_size);
bool unwritten_bag_snapshot_load(void *bag_buf, uint32_t bag_size);
bool unwritten_bag_snapshot_has_unclaimed(void);
void unwritten_bag_snapshot_mark_claimed(void);

bool unwritten_save_is_bw2_intro_pending(void);
void unwritten_save_clear_bw2_intro_pending(void);

/* Cross-era static & legendary deduplication (matches data/unwritten/statics.json). */
void unwritten_static_on_flag_set(uint16_t flag, bool is_bw1_era);
void unwritten_static_on_species_captured(uint16_t species_id, uint8_t form, bool is_static_battle);
bool unwritten_static_is_flag_suppressed(uint16_t flag, bool is_bw1_era);
bool unwritten_static_is_bit_caught(uint8_t bit);
uint64_t unwritten_static_get_mask(void);

/* BW1 Ancient Key Stone, Liberty Pass, E4 progression & vaulted Mega Stone ledger. */
bool unwritten_save_is_bw1_mega_ring_claimed(void);
void unwritten_save_mark_bw1_mega_ring_claimed(void);
bool unwritten_save_is_bw1_liberty_pass_claimed(void);
void unwritten_save_mark_bw1_liberty_pass_claimed(void);
bool unwritten_save_is_bw1_e4_cleared(void);
void unwritten_save_mark_bw1_e4_member_defeated(uint16_t e4_bit);
void unwritten_save_mark_bw1_completed(uint8_t gender, uint8_t starter, const uint16_t *player_name_u16);
uint16_t unwritten_save_get_vault_claimed_count(void);
void unwritten_save_set_vault_claimed_count(uint16_t count);
void unwritten_save_record_bw1_mega_stone(uint16_t item_id);
uint8_t unwritten_save_get_bw1_mega_stone_count(void);
uint16_t unwritten_save_get_bw1_mega_stone(uint8_t idx);

/* Isolated EventWork routing for Unwritten. */
uint8_t *unwritten_event_work_get_flag_byte(uint16_t flag, uint8_t *out_bit_shift);
uint16_t *unwritten_event_work_get_work_ptr(uint16_t work);

bool unwritten_bw1_badge_get(uint8_t idx);
void unwritten_bw1_badge_set(uint8_t idx);
uint8_t unwritten_bw1_badge_count(void);

const UnwrittenSaveState *unwritten_save_get_state(void);
bool unwritten_reunited(void);
/* Act III's second split. NULL-safe zeroes for saves that predate it. */
UnwrittenReunionState *unwritten_save_reunion(void);
void unwritten_save_reset_reunion(void);
bool unwritten_escape_active(void);
bool unwritten_partner_unlocked(void);
uint8_t unwritten_save_get_act3_chapter(void);
void unwritten_save_set_act3_chapter(uint8_t chapter);
uint32_t unwritten_save_park_base(void);
bool unwritten_can_switch_trainer_in_zone(uint16_t zone_id);
bool unwritten_can_switch_trainer(void);
bool unwritten_vault1_is_claimable(void);
bool unwritten_playing_hilbert(void);
bool unwritten_same_trainer_name(const uint16_t *a, const uint16_t *b);
uint32_t unwritten_distinct_trainer_id(uint32_t id, uint32_t other);
void unwritten_set_partner(const void *info, uint8_t accent);
uint8_t unwritten_swap_partner(void *info, uint8_t accent);
void unwritten_store_events(const void *events);
void unwritten_cross_time(void *events, uint8_t cap);
void unwritten_save_reset_parked_daily(size_t flags, uint16_t first, uint16_t last, size_t respawn);
bool unwritten_map_is_past(void);
bool unwritten_map_is_kanto(void);
bool unwritten_time_map_open(void);

void unwritten_timeskip_archive_bw1_team(const uint8_t *raw_mons, uint8_t count,
                                    uint8_t gender, uint8_t starter,
                                    const uint16_t *player_name_u16);
bool unwritten_legacy_box_has_unclaimed_team(void);
void unwritten_legacy_box_mark_claimed(void);

#ifdef __cplusplus
}
#endif

#endif /* UNWRITTEN_SAVE_TIMESKIP_H */
