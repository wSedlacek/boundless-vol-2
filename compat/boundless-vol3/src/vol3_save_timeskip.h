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
 *                        (0x130000..0x130FFF: Act I Pokédex Snapshot, 0x131000..0x131FFF: Act II Pokédex Snapshot,
 *                         0x132000..0x132FFF: Act I Bag Snapshot)
 *   0x140000..0x17FFFF : V3PC Full Legacy PC Vault Slot B (256 KiB)
 *   0x180000..0x1FFFFF : Rosa during memories (digest at 0x1FFFE0)
 */
#define VOL3_SAVE_TOTAL_BYTES       0x200000u
#define VOL3_SAVE_FORMAT_VERSION    3u

#define VOL3_FLASH_SLOT_A_OFFSET    0x0FC000u
#define VOL3_FLASH_SLOT_B_OFFSET    0x0FE000u
#define VOL3_FLASH_SLOT_SIZE        0x002000u
#define VOL3_POKETCH_OFFSET         0x000C00u
#define VOL3_FRONTIER_DATA_OFFSET   0x000BC0u
#define VOL3_FLASH_COMMIT_OFFSET    0x001FF0u
#define VOL3_FLASH_COMMIT_SIZE      16u

#define VOL3_VAULT_SLOT_A_OFFSET    0x100000u
#define VOL3_VAULT_SLOT_B_OFFSET    0x140000u
#define VOL3_VAULT_SLOT_SIZE        0x040000u
#define VOL3_VAULT_COMMIT_OFFSET    0x03FFF0u
#define VOL3_VAULT_HEADER_SIZE      64u

/* Separate Act I & Act II Pokédex snapshots in Vault Slot A's unused headroom (0x128200..0x13FFEF). */
#define VOL3_DEX_SLOT_ACT1          0u
#define VOL3_DEX_SLOT_ACT2          1u
#define VOL3_DEX_SLOT_COUNT         2u
#define VOL3_DEX_SLOT_ACT1_OFFSET   0x130000u
#define VOL3_DEX_SLOT_ACT2_OFFSET   0x131000u
#define VOL3_DEX_SNAPSHOT_SLOT_SIZE 0x001000u
#define VOL3_DEX_HEADER_SIZE        64u
#define VOL3_DEX_MAX_PAYLOAD_SIZE   (VOL3_DEX_SNAPSHOT_SLOT_SIZE - VOL3_DEX_HEADER_SIZE)
#define VOL3_STOCK_DEX_BYTES        0x04DCu

/* Act I Bag snapshot in Vault Slot A headroom (0x132000..0x132FFF, 4 KiB). */
#define VOL3_BAG_SNAPSHOT_ACT1_OFFSET 0x132000u
#define VOL3_BAG_SNAPSHOT_SLOT_SIZE   0x001000u
#define VOL3_BAG_MAX_PAYLOAD_SIZE     (VOL3_BAG_SNAPSHOT_SLOT_SIZE - VOL3_DEX_HEADER_SIZE)

/* Bit flags stored in Vol3SaveState.dex_snapshot_flags. */
#define VOL3_DEX_FLAG_ACT1_SAVED        (1u << 0)
#define VOL3_DEX_FLAG_ACT2_SAVED        (1u << 1)
#define VOL3_DEX_FLAG_HILBERT_ACTIVE    (1u << 2)
#define VOL3_DEX_FLAG_ACT1_BAG_SAVED    (1u << 3)
#define VOL3_DEX_FLAG_ACT1_BAG_CLAIMED  (1u << 4)

/* Header progression bit flags stored in Vol3SaveState.header_flags (zero ABI change). */
#define VOL3_HDR_FLAG_BW1_E4_CLEARED    (1u << 0)
#define VOL3_HDR_FLAG_BW1_LIBERTY_PASS  (1u << 1)
#define VOL3_HDR_FLAG_E4_SHAUNTAL       (1u << 2)
#define VOL3_HDR_FLAG_E4_GRIMSLEY       (1u << 3)
#define VOL3_HDR_FLAG_E4_MARSHAL        (1u << 4)
#define VOL3_HDR_FLAG_E4_CAITLIN        (1u << 5)
#define VOL3_HDR_FLAG_KANTO_BEFORE_SINNOH (1u << 6)
#define VOL3_HDR_FLAG_PARTNER (1u << 8)
#define VOL3_HDR_FLAG_HILBERT (1u << 9)
/* Trainer 834's defeat flag. 0x0AFA only hides Red until midnight. */
#define VOL3_RED_DEFEATED 0x3211u
#define VOL3_HDR_FLAG_IRIS_CLEARED (1u << 7)
/* Act II dragon version (Black 2 / Black Kyurem vs. White 2 / White Kyurem) in header_flags bits 10..11.
 * Order 1 derives from Act I's 0x41F0 choice; Order 2 rolls a 50/50 coin flip at game creation. */
#define VOL3_HDR_ACT2_DRAGON_SHIFT      10u
#define VOL3_HDR_ACT2_DRAGON_MASK       (0x3u << VOL3_HDR_ACT2_DRAGON_SHIFT)

/* The active accent lives in Config. Zero in older saves selects the partner's gender default. */
#define VOL3_HDR_PARTNER_ACCENT_SHIFT 12u
#define VOL3_HDR_PARTNER_ACCENT_MASK  (0xFu << VOL3_HDR_PARTNER_ACCENT_SHIFT)

enum Vol3Act2DragonVersion {
    VOL3_ACT2_DRAGON_UNSET  = 0,
    VOL3_ACT2_DRAGON_BLACK2 = 1, /* Black Kyurem / Zekrom (matches Act I Truth) */
    VOL3_ACT2_DRAGON_WHITE2 = 2  /* White Kyurem / Reshiram (matches Act I Ideals) */
};

enum Vol3Scene {
    VOL3_SCENE_NONE,
    VOL3_SCENE_TWO_YEARS_LATER,
    VOL3_SCENE_MEMORIES,
    VOL3_SCENE_RETURN,
    VOL3_SCENE_MEETING,
    VOL3_SCENE_ACT3_WAKE
};

enum Vol3CampaignStage {
    VOL3_STAGE_ACT1 = 0,
    VOL3_STAGE_ACT2 = 1,
    VOL3_STAGE_ACT2_FRACTURED = 2,
    VOL3_STAGE_ACT3_JOHTO = 3,
    VOL3_STAGE_ACT3_HILBERT_FOUND = 4,
    VOL3_STAGE_RETURN1_CLEARED = 5,
    VOL3_STAGE_TRUE_ENDING = 6
};

enum Vol3Ending {
    VOL3_ENDING_NONE = 0,
    VOL3_ENDING_HILBERT = 1,
    VOL3_ENDING_ROSA = 2,
    VOL3_ENDING_BOTH = 3
};

uint8_t vol3_ending_for_answer(uint8_t answer);
uint8_t vol3_ending(void);

enum Vol3IdeologyChoice {
    VOL3_IDEOLOGY_UNSET = 0,
    VOL3_IDEOLOGY_TRUTH = 1,
    VOL3_IDEOLOGY_IDEALS = 2,
    VOL3_IDEOLOGY_NEGATED = 3
};

void vol3_save_after_iris(void);
bool vol3_save_take_reunion(void);
bool vol3_checkpoint_campaign(void *data, uint32_t size, bool restore);
bool vol3_checkpoint_snapshot_rosa(void *data, uint32_t size);
void vol3_checkpoint_reset_ext_for_bw1(void);
uint32_t vol3_checkpoint_extra_size(void);
bool vol3_rosa_checkpoint(void *data, uint32_t size, void *extra, uint32_t extra_size, bool restore);
bool vol3_rosa_checkpoint_verify(uint32_t size, uint32_t extra_size);
bool vol3_rosa_checkpoint_read_slice(uint32_t offset, void *dst, uint32_t len);

#define VOL3_HDR_FLAG_E4_ALL_MASK       (VOL3_HDR_FLAG_E4_SHAUNTAL | VOL3_HDR_FLAG_E4_GRIMSLEY | \
                                         VOL3_HDR_FLAG_E4_MARSHAL | VOL3_HDR_FLAG_E4_CAITLIN)

/* Slots of a stock Bag: 310 items, 83 Key Items, 109 TMs, 48 medicine and 64 Berries */
#define VOL3_BAG_SLOT_COUNT 614u

enum Vol3EscapePhase {
    VOL3_ESCAPE_BEFORE,
    VOL3_ESCAPE_ACTIVE, /* Hilbert alone in the Power Plant; Rosa's things are parked */
    VOL3_ESCAPE_JOINED
};

/* Act III from Dragon's Den on. Stage 3 covers chapters 0..5 and stage 4 the rest. */
enum Vol3Act3Chapter {
    VOL3_ACT3_CH_START = 0,
    VOL3_ACT3_CH_SIEGE = 1,        /* N and Hilbert left Dragon's Den for Ilex */
    VOL3_ACT3_CH_KIDNAPPED = 2,    /* The shrine went dark; seek Ho-Oh */
    VOL3_ACT3_CH_HO_OH = 3,        /* Ho-Oh caught; run east to Kanto */
    VOL3_ACT3_CH_KANTO = 4,        /* Through the blockade; Viridian Gym shelter */
    VOL3_ACT3_CH_ESCAPE = 5,       /* Hilbert's breakout */
    VOL3_ACT3_CH_JOINED = 6,       /* Together in the Power Plant */
    VOL3_ACT3_CH_SAFFRON = 7,      /* Power Plant cleared */
    VOL3_ACT3_CH_SILPH_DONE = 8,   /* Both Giovannis beaten */
    VOL3_ACT3_CH_SHRINE_LIT = 9    /* Returns #1 and #2 open */
};

typedef struct {
    uint8_t  magic[4]; /* "V3RE"; older saves hold leftovers of the showcase party here */
    uint8_t  escape_phase;
    uint8_t  chapter;
    uint8_t  surplus_pending;
    uint8_t  reserved;
    uint32_t act1_cash;
    uint8_t  act1_ext_tms[32];                              /* Bit (item - 0x400): TMs stored outside BagSave */
    uint8_t  bag_claimed[(VOL3_BAG_SLOT_COUNT + 7u) / 8u];  /* Slots of the waiting snapshot already added */
    uint8_t  reserved2;
    uint16_t vault2_claimed;                                /* Rosa's Unova Pokémon already back in the boxes */
} Vol3ReunionState;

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
    /* Occupies the 4-byte alignment gap before caught_statics (offset 60..63); preserves sha256 offset 2948. */
    uint8_t  campaign_stage;                                    /* Vol3CampaignStage (0..6) */
    uint8_t  bw1_ideology_choice;                               /* Vol3IdeologyChoice (0..3) */
    uint8_t  act2_fracture_vault_active;                        /* 1 while Rosa's Act II team is vaulted */
    uint8_t  dex_snapshot_flags;                                /* VOL3_DEX_FLAG_* bitmask */
    uint64_t caught_statics;                                    /* Cross-era deduplicated static bitmask */
    uint8_t  bw1_mega_stone_count;                              /* Vaulted BW1 Mega Stones (0..16) */
    uint8_t  vault_unlocked;                                    /* 1 once Hilbert's boxes are claimed */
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
            uint8_t union_pad;
            Vol3ReunionState reunion;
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

typedef struct {
    uint8_t  magic[4];      /* "V3DX" */
    uint16_t version;       /* 1 */
    uint8_t  slot_id;       /* VOL3_DEX_SLOT_ACT1 or VOL3_DEX_SLOT_ACT2 */
    uint8_t  reserved_u8;
    uint32_t payload_size;  /* Snapshot byte count (0x4DC for stock PokemonDexSave) */
    uint32_t reserved_u32;
    uint8_t  sha256[32];    /* SHA-256 over payload_size bytes */
    uint8_t  pad[16];
} Vol3DexSnapshotHeader;

typedef bool (*Vol3FlashReadFn)(uint32_t addr, void *dst, uint32_t len);
typedef bool (*Vol3FlashWriteFn)(uint32_t addr, const void *src, uint32_t len);

void vol3_save_init(void);
void vol3_save_reset_all(void);
void vol3_save_start_campaign(void);
void vol3_save_set_flash_io(Vol3FlashReadFn rd, Vol3FlashWriteFn wr);
bool vol3_save_deserialize(const uint8_t *buf, size_t len);
size_t vol3_save_serialize(uint8_t *out_buf, size_t max_len);

/* Native dual-bank flash persistence inside 2 MiB save.sav (0x0FC000..0x17FFFF). */
typedef struct {
    uint32_t marks[12];
    uint8_t pixels[120]; /* Four 2-bit dots per byte, 24 by 20. */
} Vol3WatchData;

enum { REST_TOWER = 1, REST_FACTORY, REST_HALL, REST_CASTLE, REST_ARCADE };

typedef struct Vol3FrontierRest {
    uint8_t facility, mode, round, flags;
    uint16_t trainers[7];
    uint8_t slots[4], levels[4];
    uint16_t party_signature;
    uint32_t pid[4], ot[4];
    uint8_t payload[36];
} Vol3FrontierRest;

const Vol3FrontierRest *vol3_frontier_rest(void);
void vol3_frontier_store(const Vol3FrontierRest *rest);
void vol3_frontier_mark_resumed(void);
void vol3_frontier_retire(void);

typedef struct {
    uint16_t rooms[2];
    uint16_t best[2];
} Vol3TowerRecords;
Vol3TowerRecords vol3_tower_records(void);
void vol3_tower_store(const Vol3TowerRecords *records);

typedef struct {
    uint16_t rooms, best, trades;
} Vol3FactoryRecord;
Vol3FactoryRecord vol3_factory_record(unsigned mode);
void vol3_factory_store(unsigned mode, Vol3FactoryRecord record);

typedef struct {
    uint16_t rooms, best, points, upgrades;
} Vol3CastleRecord;
Vol3CastleRecord vol3_castle_record(unsigned mode);
void vol3_castle_store(unsigned mode, Vol3CastleRecord record);

typedef struct {
    uint16_t rooms, best;
    uint8_t prints, board;
} Vol3ArcadeRecord;
Vol3ArcadeRecord vol3_arcade_record(unsigned mode);
void vol3_arcade_store(unsigned mode, Vol3ArcadeRecord record);

// NPC1 permanent receipts 30..31 track the trip, 32..127 hold six one-based Box positions.
#define VOL3_SINNOH_TRIP 30u
#define VOL3_SINNOH_REUNITED 31u
void vol3_sinnoh_store_team(const uint16_t positions[6]);
uint16_t vol3_sinnoh_team_position(unsigned member);
bool vol3_sinnoh_npc_get(unsigned bit);
bool vol3_sinnoh_npc_set(unsigned bit);
void vol3_sinnoh_npc_new_day(void);

typedef struct {
    uint16_t species, wins;
    uint8_t ranks[17], prints;
    uint8_t best[1026];
    uint16_t extended[40][2];
} Vol3HallRecord;
Vol3HallRecord *vol3_hall_record(unsigned mode);
uint16_t vol3_hall_best(const Vol3HallRecord *record, unsigned species);
void vol3_hall_note_win(Vol3HallRecord *record);

#define VOL3_THANKS_LENGTH 10
void vol3_tablet_write(const uint16_t *name, unsigned length);
bool vol3_tablet_read(uint16_t *name);


#define VOL3_POFFIN_CAPACITY 100
typedef struct {
    uint8_t flavor[5];
    uint8_t smoothness;
} Vol3Poffin;

typedef struct {
    uint8_t count, hall_visit, hall_gift, reserved;
    Vol3Poffin entries[VOL3_POFFIN_CAPACITY];
} Vol3PoffinCase;

Vol3PoffinCase *vol3_poffin_case(void);

typedef struct {
    uint32_t minute;
    uint16_t growth;
    uint8_t item, stage, remaining, moisture, rating, cycles;
} Vol3BerryPlot;

enum { VOL3_MULCH_GROWTH = 1, VOL3_MULCH_DAMP, VOL3_MULCH_STABLE, VOL3_MULCH_GOOEY };
uint8_t vol3_berry_duration(uint16_t growth, bool ripe);
#define VOL3_DAYCARE_BYTES 468u
void *vol3_solaceon_daycare(void);
Vol3BerryPlot *vol3_berry_plot(unsigned index, uint32_t minute);
uint16_t vol3_berry_model(unsigned index, uint16_t original);
bool vol3_save_load_from_flash(Vol3FlashReadFn flash_read, const uint8_t binding[32], uint64_t generation);
bool vol3_save_write_to_flash(Vol3FlashWriteFn flash_write, const uint8_t binding[32]);
void vol3_save_relocate_sinnoh(uint16_t story, uint16_t *const zones[], size_t count);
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

/* Vol. III Story State Machine, Act I Truth/Ideals choice, and Option A cap helper. */
uint8_t vol3_save_get_campaign_stage(void);
void vol3_save_set_campaign_stage(uint8_t stage);
uint8_t vol3_save_get_ideology_choice(void);
void vol3_save_set_ideology_choice(uint8_t choice);
void vol3_sync_bw1_ideology_from_work(uint16_t val);
bool vol3_save_is_act2_fracture_vault_active(void);
void vol3_save_set_act2_fracture_vault_active(bool active);
uint8_t vol3_save_get_dex_snapshot_flags(void);
void vol3_save_set_hilbert_dex_active(bool active);
uint8_t vol3_save_get_act2_dragon_version(void);
void vol3_save_set_act2_dragon_version(uint8_t version);
uint8_t vol3_save_roll_act2_dragon_coinflip(uint32_t entropy);
bool vol3_save_has_dragon_paradox(void);
void vol3_save_set_pending_scene(uint8_t scene);
bool vol3_save_is_act3_fresh_johto(void);
bool vol3_save_is_true_ending(void);
uint16_t vol3_save_get_story_action_result(void);
void vol3_save_set_story_action_result(uint16_t result);
bool vol3_can_cross_era_to_zone(uint16_t zone);
uint16_t vol3_story_work_id_from_ptr(const uint16_t *ptr);
uint32_t vol3_compute_act3_level_cap(uint8_t campaign_stage, uint8_t johto_badges,
                                     bool johto_vr_done, bool johto_hof_done, bool red_defeated);

/* Separate Act I & Act II Pokédex snapshots (0x130000..0x131FFF) and Act I Bag snapshot (0x132000..0x132FFF). */
bool vol3_dex_snapshot_save(uint8_t slot_id, const void *dex_buf, uint32_t dex_size);
bool vol3_dex_snapshot_load(uint8_t slot_id, void *dex_buf, uint32_t dex_size);
bool vol3_dex_snapshot_exists(uint8_t slot_id);
bool vol3_dex_merge_into(void *dst_dex_buf, const void *src_dex_buf, uint32_t dex_size);
bool vol3_bag_snapshot_save(const void *bag_buf, uint32_t bag_size);
bool vol3_bag_snapshot_load(void *bag_buf, uint32_t bag_size);
bool vol3_bag_snapshot_has_unclaimed(void);
void vol3_bag_snapshot_mark_claimed(void);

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
/* Act III's second split. NULL-safe zeroes for saves that predate it. */
Vol3ReunionState *vol3_save_reunion(void);
void vol3_save_reset_reunion(void);
bool vol3_escape_active(void);
bool vol3_partner_unlocked(void);
uint8_t vol3_save_get_act3_chapter(void);
void vol3_save_set_act3_chapter(uint8_t chapter);
uint32_t vol3_save_park_base(void);
bool vol3_can_switch_trainer_in_zone(uint16_t zone_id);
bool vol3_can_switch_trainer(void);
bool vol3_vault1_is_claimable(void);
bool vol3_playing_hilbert(void);
bool vol3_same_trainer_name(const uint16_t *a, const uint16_t *b);
uint32_t vol3_distinct_trainer_id(uint32_t id, uint32_t other);
void vol3_set_partner(const void *info, uint8_t accent);
uint8_t vol3_swap_partner(void *info, uint8_t accent);
void vol3_store_events(const void *events);
void vol3_cross_time(void *events, uint8_t cap);
void vol3_save_reset_parked_daily(size_t flags, uint16_t first, uint16_t last, size_t respawn);
bool vol3_map_is_past(void);
bool vol3_map_is_kanto(void);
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
