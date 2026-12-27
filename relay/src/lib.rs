use serde::{Deserialize, Serialize};
use worker::*;

mod lan_tls;
mod reports;
pub use reports::BugReports;

const PROTOCOL_VERSION: u32 = 2;
const MAX_PEERS: usize = 8;
const CODE_ALPHABET: &[u8] = b"ABCDEFGHJKLMNPQRSTUVWXYZ23456789";

const LR_BIN_MAGIC: u8 = 0xB2;
const LR_BIN_POS_DELTA: u8 = 0x01;
const LR_BIN_PEER_POS_DELTA: u8 = 0x02;
const LR_BIN_WM_MP: u8 = 0x03;
const LR_BIN_IRC: u8 = 0x04;
const LR_BIN_DIRECT: u8 = 0x05;
const LR_BIN_ZONE_SNAPSHOT: u8 = 0x06;

const LR_BIN_JOIN: u8 = 0x10;
const LR_BIN_WELCOME: u8 = 0x11;
const LR_BIN_PEER_JOIN: u8 = 0x12;
const LR_BIN_PEER_LEAVE: u8 = 0x13;
const LR_BIN_ERROR: u8 = 0x14;
const LR_BIN_LEAVE: u8 = 0x15;
const LR_BIN_PING: u8 = 0x16;
const LR_BIN_PONG: u8 = 0x17;
const LR_BIN_PEER_META: u8 = 0x18;

const LR_BIN_WM_BEACON: u8 = 0x20;
const LR_BIN_WM_CONNECT: u8 = 0x21;
const LR_BIN_WM_CONNECT_ACK: u8 = 0x22;
const LR_BIN_WM_DISCONNECT: u8 = 0x23;

const LR_BIN_DWC_JOIN: u8 = 0x30;
const LR_BIN_DWC_MATCHED: u8 = 0x31;
const LR_BIN_DWC_PKT: u8 = 0x32;
const LR_BIN_DWC_PEER_LEFT: u8 = 0x33;

const LR_POS_FLAG_HAS_Y: u8 = 0x02;
const LR_POS_FLAG_FOL_OFFSET: u8 = 0x04;
const LR_POS_FLAG_FOL_MOVING: u8 = 0x08;
const LR_POS_FLAG_FOL_JUMPY: u8 = 0x10;
const LR_POS_FLAG_FOL_DIR_SHIFT: u8 = 5;
const LR_POS_FLAG_FOL_DIR_MASK: u8 = 0x60;

const LR_META_FLAG_FOLLOWER: u8 = 0x01;
const LR_META_FLAG_FOL_SHINY: u8 = 0x02;
const LR_META_FLAG_FOL_POSE: u8 = 0x04;
const LR_META_FLAG_FOL_MOVING: u8 = 0x08;
const LR_META_FLAG_FOL_JUMPY: u8 = 0x10;
const LR_META_FLAG_FOL_DIR_SHIFT: u8 = 5;
const LR_META_FLAG_FOL_DIR_MASK: u8 = 0x60;

#[inline]
fn put_fx24_le(out: &mut Vec<u8>, fx: i32) {
    let q = (fx >> 8) as u32;
    out.push((q & 0xFF) as u8);
    out.push(((q >> 8) & 0xFF) as u8);
    out.push(((q >> 16) & 0xFF) as u8);
}

#[inline]
fn get_fx24_le(b: &[u8]) -> i32 {
    let mut v = (b[0] as u32) | ((b[1] as u32) << 8) | ((b[2] as u32) << 16);
    if (v & 0x0080_0000) != 0 {
        v |= 0xFF00_0000;
    }
    (v << 8) as i32
}

#[inline]
fn put_fx16_off_le(out: &mut Vec<u8>, diff_fx: i32) {
    let q = (diff_fx >> 8).clamp(-32768, 32767) as i16;
    out.extend_from_slice(&q.to_le_bytes());
}

#[inline]
fn get_fx16_off_le(b: &[u8]) -> i32 {
    (i16::from_le_bytes([b[0], b[1]]) as i32) << 8
}

/* ============================================================================
 * Shared Room Types & Pure-Binary v2 Wire Codec
 * ============================================================================ */

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct FollowerState {
    pub species: u16,
    #[serde(default)]
    pub form: u8,
    #[serde(default)]
    pub shiny: bool,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub x: Option<i32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub y: Option<i32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub z: Option<i32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub dir: Option<u8>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub moving: Option<bool>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub jump_y: Option<i32>,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct PeerState {
    pub id: u8,
    pub game: String,
    pub group: String,
    pub name: String,
    pub gender: u8,
    pub model_id: u16,
    pub zone_id: u16,
    pub x: i32,
    pub y: i32,
    pub z: i32,
    pub dir: u8,
    pub draw_status: u16,
    #[serde(default)]
    pub ts16: u16,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub follower: Option<FollowerState>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub wm_beacon: Option<Vec<u8>>,
}

/* ============================================================================
 * Mystery Gift, GTS, and Wonder Trade Types
 * ============================================================================ */

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct GiftSpec {
    pub id: u16,
    pub game_group: String,
    /// "pokemon" or "item"
    pub kind: String,
    pub title: String,
    pub text: String,
    #[serde(default)]
    pub species: u16,
    #[serde(default)]
    pub form: u8,
    #[serde(default)]
    pub level: u8,
    #[serde(default)]
    pub shiny: bool,
    #[serde(default)]
    pub item: u16,
    #[serde(default)]
    pub ball: u8,
    #[serde(default)]
    pub ability_type: u8,
    #[serde(default)]
    pub moves: [u16; 4],
    #[serde(default)]
    pub ot_name: String,
    #[serde(default = "default_true")]
    pub once: bool,
    /// Optional raw 204-byte Gen 5 .pgf Wonder Card hex (408 hex chars)
    #[serde(default, skip_serializing_if = "String::is_empty")]
    pub pgf_hex: String,
    /// Optional 32-bit trainer ID (0 = default event TID)
    #[serde(default)]
    pub trainer_id: u32,
    /// Native Gen 5 Mystery Egg Wonder Card (hatches with player's OT/ID)
    #[serde(default)]
    pub is_egg: bool,
    /// Special golden particle Wonder Card reveal animation
    #[serde(default)]
    pub special: bool,
    /// Native Gen 5 sRibbonParams bitmask (0 = default Classic Ribbon)
    #[serde(default)]
    pub ribbon_mask: u16,
    /// Guarantee all 6 IVs = 31 (e.g., 6IV breeding Ditto)
    #[serde(default)]
    pub perfect_ivs: bool,
    /// Optional origin language (0 = receiver's language, 1 = JPN for Masuda Method, 2 = ENG, etc.)
    #[serde(default)]
    pub language: u8,
    /// Optional ISO-8601 UTC start window (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SSZ)
    #[serde(default, skip_serializing_if = "String::is_empty")]
    pub starts_at: String,
    /// Optional ISO-8601 UTC end window (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SSZ)
    #[serde(default, skip_serializing_if = "String::is_empty")]
    pub ends_at: String,
    /// Optional event/holiday name for companion web calendar views
    #[serde(default, skip_serializing_if = "String::is_empty")]
    pub event_name: String,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct BulkGiftsReq {
    gifts: Vec<GiftSpec>,
    #[serde(default)]
    replace_calendar: bool,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct DreamRadarMon {
    species: u16,
    #[serde(default)]
    form: u8,
    #[serde(default)]
    sex: u8,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct DreamRadarItem {
    item: u16,
    #[serde(default = "default_one_u16")]
    quantity: u16,
}

fn default_one_u8() -> u8 {
    1
}

fn default_one_u16() -> u16 {
    1
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct DreamRadarBatch {
    batch_id: String,
    #[serde(default = "default_all_group")]
    game_group: String,
    #[serde(default)]
    trainer_id: u32,
    #[serde(default)]
    label: String,
    #[serde(default)]
    legends: Vec<String>,
    #[serde(default)]
    pokemon: Vec<DreamRadarMon>,
    #[serde(default)]
    items: Vec<DreamRadarItem>,
    #[serde(default)]
    created_ms: u64,
    #[serde(default)]
    claimed_by: Vec<u32>,
}

fn default_all_group() -> String {
    "all".to_string()
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct DreamRadarQueueReq {
    #[serde(default)]
    game: String,
    #[serde(default)]
    trainer_id: u32,
    #[serde(default)]
    token: String,
    #[serde(default)]
    label: String,
    #[serde(default)]
    legends: Vec<String>,
    #[serde(default)]
    pokemon: Vec<DreamRadarMon>,
    #[serde(default)]
    items: Vec<DreamRadarItem>,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct DreamRadarAckReq {
    batch_id: String,
    #[serde(default)]
    trainer_id: u32,
}

fn default_true() -> bool {
    true
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct GtsListing {
    pub id: u32,
    pub game_group: String,
    pub depositor: String,
    pub trainer_name: String,
    pub species: u16,
    pub form: u8,
    pub level: u8,
    pub gender: u8,
    pub shiny: bool,
    pub want_species: u16,
    pub want_min_lv: u8,
    pub want_max_lv: u8,
    pub want_gender: u8,
    pub pkm_hex: String,
    pub status: String,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    pub traded_pkm_hex: String,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    pub trader_name: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
struct GtsDepositReq {
    game: String,
    depositor: String,
    trainer_name: String,
    species: u16,
    #[serde(default)]
    form: u8,
    #[serde(default = "default_lv1")]
    level: u8,
    #[serde(default)]
    gender: u8,
    #[serde(default)]
    shiny: bool,
    want_species: u16,
    #[serde(default)]
    want_min_lv: u8,
    #[serde(default = "default_lv100")]
    want_max_lv: u8,
    /// 0 = any, 1 = male, 2 = female
    #[serde(default)]
    want_gender: u8,
    pkm_hex: String,
}

fn default_lv1() -> u8 {
    1
}
fn default_lv100() -> u8 {
    100
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
struct GtsTradeReq {
    listing_id: u32,
    trainer_name: String,
    species: u16,
    #[serde(default = "default_lv1")]
    level: u8,
    #[serde(default)]
    gender: u8,
    pkm_hex: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
struct GtsOwnerReq {
    depositor: String,
    #[serde(default)]
    listing_id: u32,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct DpwGtsReq {
    #[serde(default)]
    game: String,
    page: String,
    pid: i32,
    #[serde(default)]
    payload_hex: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct DpwBtEntry {
    game_group: String,
    pid: i32,
    rank: u8,
    room: u8,
    wins: u8,
    #[serde(default)]
    created_ms: u64,
    team_hex: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct GdsReq {
    #[serde(default)]
    game: String,
    req_code: u16,
    pid: i32,
    #[serde(default)]
    payload_b64: String,
    #[serde(default)]
    payload_hex: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct GdsMusicalEntry {
    game_group: String,
    pid: i32,
    code: u64,
    species: u16,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    data_b64: String,
    #[serde(default)]
    created_ms: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct GdsVideoEntry {
    game_group: String,
    pid: i32,
    code: u64,
    favorites: u32,
    mode: u16,
    country: u8,
    area: u8,
    species: Vec<u16>,
    outline_b64: String,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    video_b64: String,
    #[serde(default)]
    created_ms: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct AvenueVisitorEntry {
    game_group: String,
    trainer_id: u32,
    name: String,
    visitor_b64: String,
    updated_seq: u32,
    #[serde(default)]
    created_ms: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct MemoryLinkProfile {
    gsid: String,
    #[serde(default)]
    trainer_name: String,
    #[serde(default)]
    trainer_id: u32,
    #[serde(default)]
    gender: u8,
    /// 21 = Black 1, 20 = White 1
    #[serde(default = "default_bw1_ver")]
    version: u8,
    #[serde(default)]
    starter: u8,
    #[serde(default = "default_mem_mask")]
    memories_mask: u16,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    edit_token: String,
    #[serde(default)]
    updated_ms: u64,
}

fn default_bw1_ver() -> u8 {
    21
}

fn default_mem_mask() -> u16 {
    0xFFFF
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct GameSyncRapReq {
    #[serde(default)]
    game: String,
    request_type: u32,
    #[serde(default)]
    profile_id: i32,
    #[serde(default)]
    target_id: u32,
    #[serde(default)]
    payload_b64: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct GameSyncQueuedMon {
    species: u16,
    #[serde(default)]
    move_id: u16,
    #[serde(default)]
    form: u8,
    #[serde(default)]
    sex: u8,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct GameSyncQueuedItem {
    item: u16,
    #[serde(default = "default_one_u8")]
    count: u8,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct GameSyncUserState {
    profile_id: i32,
    #[serde(default)]
    tucked_in: bool,
    #[serde(default)]
    cgear_skin_id: u8,
    #[serde(default)]
    pokedex_skin_id: u8,
    #[serde(default)]
    musical_id: u8,
    #[serde(default)]
    pokemon: Vec<GameSyncQueuedMon>,
    #[serde(default)]
    items: Vec<GameSyncQueuedItem>,
    #[serde(default)]
    updated_ms: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct GameSyncQueueReq {
    profile_id: i32,
    #[serde(default)]
    cgear_skin_id: u8,
    #[serde(default)]
    pokedex_skin_id: u8,
    #[serde(default)]
    musical_id: u8,
    #[serde(default)]
    pokemon: Vec<GameSyncQueuedMon>,
    #[serde(default)]
    items: Vec<GameSyncQueuedItem>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct GameSyncAssetUploadReq {
    kind: String, // "cgear" | "pokedex" | "musical"
    id: u32,
    data_b64: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct DreamRadarLockReq {
    trainer_id: u32,
    token: String,
    #[serde(default)]
    old_token: String,
}

const TTL_30_DAYS_MS: u64 = 30 * 24 * 60 * 60 * 1000;
const TTL_14_DAYS_MS: u64 = 14 * 24 * 60 * 60 * 1000;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct AvenuePublishReq {
    #[serde(default)]
    game: String,
    trainer_id: u32,
    #[serde(default)]
    name: String,
    visitor_b64: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct PwtUploadReq {
    #[serde(default)]
    game: String,
    pack_b64: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct ProfilePublishReq {
    #[serde(default)]
    id: String,
    #[serde(default)]
    game: String,
    #[serde(default)]
    token: String,
    #[serde(default = "default_true")]
    public: bool,
    profile: serde_json::Value,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct StoredProfile {
    id: String,
    game: String,
    updated_seq: u32,
    #[serde(default)]
    updated_ms: u64,
    #[serde(default = "default_true")]
    public: bool,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    edit_token: String,
    profile: serde_json::Value,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct LeaderboardTeamMon {
    species: u16,
    #[serde(default)]
    form: u8,
    #[serde(default)]
    shiny: bool,
    #[serde(default)]
    level: u8,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct LeaderboardEntry {
    id: String,
    game: String,
    game_group: String,
    trainer_name: String,
    #[serde(default)]
    trainer_id: u32,
    #[serde(default)]
    badges: u32,
    #[serde(default)]
    unova_badges: u32,
    #[serde(default)]
    johto_badges: u32,
    #[serde(default)]
    dex_caught: u32,
    #[serde(default)]
    dex_seen: u32,
    #[serde(default)]
    shinies: u32,
    #[serde(default)]
    alt_forms: u32,
    #[serde(default)]
    legendaries: u32,
    #[serde(default)]
    trainers_defeated: u32,
    #[serde(default)]
    items_collected: u32,
    #[serde(default)]
    zones_completed: u32,
    #[serde(default)]
    play_time_seconds: u64,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    difficulty: String,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    starter: String,
    #[serde(default)]
    team: Vec<LeaderboardTeamMon>,
    updated_seq: u32,
    updated_ms: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct BackupUploadReq {
    #[serde(default)]
    id: String,
    #[serde(default)]
    game: String,
    #[serde(default)]
    label: String,
    #[serde(default)]
    token: String,
    #[serde(default)]
    meta: serde_json::Value,
    data_b64: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct StoredBackup {
    id: String,
    game: String,
    label: String,
    token: String,
    size: usize,
    seq: u32,
    #[serde(default)]
    updated_ms: u64,
    #[serde(default)]
    meta: serde_json::Value,
    #[serde(default)]
    chunk_count: u32,
    #[serde(default)]
    data_b64: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct BackupIndexEntry {
    id: String,
    game: String,
    label: String,
    token: String,
    size: usize,
    seq: u32,
    updated_ms: u64,
    #[serde(default)]
    meta: serde_json::Value,
}

const MAX_CLOUD_SAVE_BYTES: usize = 1024 * 1024; // 1 MiB (Boundless Black 2 full .sav)
const BACKUP_CHUNK_B64_CHARS: usize = 256 * 1024;

const DPW_BT_PLAYER_SIZE: usize = 0xF0;
const DPW_BT_LEADER_SIZE: usize = 0x36;
const DPW_BT_ROOM_SIZE: usize = 0xA8C;
const PWT_FILE_SIZE: usize = 0xD8F4;
const GDS_MUSICAL_SEND_SIZE: usize = 0x230;
const GDS_VIDEO_OUTLINE_SIZE: usize = 0xC8;

fn b64_encode(bytes: &[u8]) -> String {
    const T: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut out = String::with_capacity(((bytes.len() + 2) / 3) * 4);
    let mut i = 0;
    while i < bytes.len() {
        let b0 = bytes[i] as u32;
        let b1 = if i + 1 < bytes.len() { bytes[i + 1] as u32 } else { 0 };
        let b2 = if i + 2 < bytes.len() { bytes[i + 2] as u32 } else { 0 };
        let n = (b0 << 16) | (b1 << 8) | b2;
        out.push(T[((n >> 18) & 63) as usize] as char);
        out.push(T[((n >> 12) & 63) as usize] as char);
        out.push(if i + 1 < bytes.len() { T[((n >> 6) & 63) as usize] as char } else { '=' });
        out.push(if i + 2 < bytes.len() { T[(n & 63) as usize] as char } else { '=' });
        i += 3;
    }
    out
}

fn b64_val(b: u8) -> Option<u32> {
    match b {
        b'A'..=b'Z' => Some((b - b'A') as u32),
        b'a'..=b'z' => Some((b - b'a' + 26) as u32),
        b'0'..=b'9' => Some((b - b'0' + 52) as u32),
        b'+' | b'-' => Some(62),
        b'/' | b'_' => Some(63),
        _ => None,
    }
}

fn b64_decode(s: &str) -> Option<Vec<u8>> {
    let mut vals = Vec::with_capacity(s.len());
    for b in s.bytes() {
        if b.is_ascii_whitespace() || b == b'=' {
            continue;
        }
        vals.push(b64_val(b)?);
    }
    let mut out = Vec::with_capacity((vals.len() * 3) / 4);
    let mut i = 0;
    while i + 1 < vals.len() {
        let a = vals[i];
        let b = vals[i + 1];
        out.push(((a << 2) | (b >> 4)) as u8);
        if i + 2 < vals.len() {
            let c = vals[i + 2];
            out.push((((b & 0xF) << 4) | (c >> 2)) as u8);
            if i + 3 < vals.len() {
                let d = vals[i + 3];
                out.push((((c & 0x3) << 6) | d) as u8);
            }
        }
        i += 4;
    }
    Some(out)
}

fn crc16_ccitt(data: &[u8]) -> u16 {
    let mut crc: u16 = 0xFFFF;
    for &b in data {
        crc ^= (b as u16) << 8;
        for _ in 0..8 {
            if (crc & 0x8000) != 0 {
                crc = (crc << 1) ^ 0x1021;
            } else {
                crc <<= 1;
            }
        }
    }
    crc
}

fn sanitize_slug(raw: &str) -> Option<String> {
    let s: String = raw
        .trim()
        .chars()
        .filter(|c| c.is_ascii_alphanumeric() || *c == '-' || *c == '_')
        .take(32)
        .collect();
    if s.len() >= 3 { Some(s) } else { None }
}

fn generate_slug(len: usize) -> Result<String> {
    let mut bytes = vec![0u8; len];
    getrandom::getrandom(&mut bytes).map_err(|e| Error::RustError(e.to_string()))?;
    Ok(bytes
        .iter()
        .map(|b| CODE_ALPHABET[(*b as usize) % CODE_ALPHABET.len()] as char)
        .collect())
}

fn make_fallback_bt_player(slot_idx: usize) -> [u8; DPW_BT_PLAYER_SIZE] {
    let mut buf = [0u8; DPW_BT_PLAYER_SIZE];
    let label = format!("UNOVA{}", slot_idx + 1);
    for (i, ch) in label.bytes().take(7).enumerate() {
        buf[i * 2] = ch;
        buf[i * 2 + 1] = 0;
    }
    let term_off = label.len().min(7) * 2;
    buf[term_off] = 0xFF;
    buf[term_off + 1] = 0xFF;
    buf[0x10] = 21;
    buf[0x11] = 2;
    buf[0x12] = 49;
    buf[0x13] = 1;
    let tid: u32 = 10001 + slot_idx as u32;
    buf[0x14..0x18].copy_from_slice(&tid.to_le_bytes());
    buf[0x34] = (slot_idx & 1) as u8;
    buf[0x35] = (slot_idx as u8) % 8;
    const TEAMS: [[(u16, [u16; 4]); 3]; 7] = [
        [(497, [437, 202, 235, 347]), (500, [394, 276, 457, 528]), (503, [56, 58, 404, 453])],
        [(635, [434, 399, 53, 57]), (637, [552, 405, 483, 202]), (612, [200, 89, 280, 349])],
        [(445, [200, 89, 157, 14]), (248, [444, 242, 89, 276]), (376, [309, 418, 89, 428])],
        [(530, [89, 157, 404, 14]), (598, [438, 360, 73, 182]), (609, [53, 247, 412, 94])],
        [(448, [370, 245, 418, 14]), (571, [539, 53, 411, 417]), (620, [136, 369, 252, 157])],
        [(149, [200, 245, 89, 349]), (212, [418, 450, 276, 14]), (121, [57, 85, 58, 94])],
        [(639, [370, 444, 404, 14]), (638, [370, 442, 521, 14]), (640, [437, 370, 444, 14])],
    ];
    let team = &TEAMS[slot_idx % TEAMS.len()];
    for (p_idx, &(species, moves)) in team.iter().enumerate() {
        let base = 0x38 + p_idx * 0x38;
        if base + 0x38 > DPW_BT_PLAYER_SIZE {
            break;
        }
        buf[base..base + 2].copy_from_slice(&species.to_le_bytes());
        buf[base + 2..base + 4].copy_from_slice(&234u16.to_le_bytes());
        for m in 0..4 {
            buf[base + 4 + m * 2..base + 6 + m * 2].copy_from_slice(&moves[m].to_le_bytes());
        }
        buf[base + 12..base + 16].copy_from_slice(&tid.to_le_bytes());
        let pid: u32 = 0x12345678u32.wrapping_add((slot_idx as u32) * 97 + (p_idx as u32) * 13);
        buf[base + 16..base + 20].copy_from_slice(&pid.to_le_bytes());
        let ivs: u32 = 0x3FFFFFFFu32;
        buf[base + 20..base + 24].copy_from_slice(&ivs.to_le_bytes());
        buf[base + 24] = 85;
        buf[base + 25] = 252;
        buf[base + 27] = 170;
        buf[base + 30] = 2;
        buf[base + 31] = 1;
        buf[base + 32] = 255;
        buf[base + 34] = 0xFF;
        buf[base + 35] = 0xFF;
    }
    buf
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct DpwGtsSlot {
    game_group: String,
    pid: i32,
    species: i16,
    gender: i8,
    level: i8,
    country: u8,
    is_trade: bool,
    #[serde(default)]
    posted_ms: u64,
    data_hex: String,
}

const DPW_TR_DATA_SIZE: usize = 296;

/// Decode Gen 5 UTF-16LE string terminated by 0xFFFF or 0x0000.
fn decode_gen5_utf16(bytes: &[u8]) -> String {
    let mut units = Vec::with_capacity(bytes.len() / 2);
    for ch in bytes.chunks_exact(2) {
        let u = u16::from_le_bytes([ch[0], ch[1]]);
        if u == 0xFFFF || u == 0x0000 {
            break;
        }
        units.push(u);
    }
    String::from_utf16_lossy(&units).trim().to_string()
}

/// Decrypt the 136-byte Gen 5 BoxPkm header at bytes[0..0x88] of Dpw_Tr_Data
/// to extract (form, shiny, held_item, ot_tid, ability).
fn decode_gen5_boxpkm_summary(raw: &[u8]) -> (u8, bool, u16, u16, u8) {
    if raw.len() < 0x88 {
        return (0, false, 0, 0, 0);
    }
    let pid = u32::from_le_bytes([raw[0], raw[1], raw[2], raw[3]]);
    let checksum = u16::from_le_bytes([raw[6], raw[7]]);
    let mut dec = [0u8; 128];
    let mut seed: u32 = checksum as u32;
    for i in 0..64 {
        seed = seed.wrapping_mul(0x41C64E6D).wrapping_add(0x6073);
        let word = u16::from_le_bytes([raw[8 + i * 2], raw[8 + i * 2 + 1]]) ^ ((seed >> 16) as u16);
        dec[i * 2] = (word & 0xFF) as u8;
        dec[i * 2 + 1] = (word >> 8) as u8;
    }
    // Gen 5 block shuffle order (indices of A, B, C, D in the 4x32-byte payload)
    const ORDER: [[usize; 4]; 24] = [
        [0,1,2,3], [0,1,3,2], [0,2,1,3], [0,3,1,2], [0,2,3,1], [0,3,2,1],
        [1,0,2,3], [1,0,3,2], [2,0,1,3], [3,0,1,2], [2,0,3,1], [3,0,2,1],
        [1,2,0,3], [1,3,0,2], [2,1,0,3], [3,1,0,2], [2,3,0,1], [3,2,0,1],
        [1,2,3,0], [1,3,2,0], [2,1,3,0], [3,1,2,0], [2,3,1,0], [3,2,1,0],
    ];
    let shift = (((pid >> 13) & 31) % 24) as usize;
    let inv = ORDER[shift];
    let blk_a_off = inv[0] * 32;
    let blk_b_off = inv[1] * 32;
    let blk_a = &dec[blk_a_off..blk_a_off + 32];
    let blk_b = &dec[blk_b_off..blk_b_off + 32];

    let held_item = u16::from_le_bytes([blk_a[2], blk_a[3]]);
    let tid = u16::from_le_bytes([blk_a[4], blk_a[5]]);
    let sid = u16::from_le_bytes([blk_a[6], blk_a[7]]);
    let ability = blk_a[13];
    // Block B offset 0x18 (raw 0x40 in unshuffled BoxPkm): bits 3..7 = form
    let form = (blk_b[0x18] >> 3) & 0x1F;
    let p_lo = (pid & 0xFFFF) as u16;
    let p_hi = (pid >> 16) as u16;
    let shiny = (tid ^ sid ^ p_lo ^ p_hi) < 8;
    (form, shiny, held_item, tid, ability)
}

fn json_u32_any(v: &serde_json::Value, keys: &[&str]) -> u32 {
    for k in keys {
        if let Some(n) = v.get(*k).and_then(|x| x.as_u64()) {
            return n.min(u32::MAX as u64) as u32;
        }
    }
    0
}

fn json_u64_any(v: &serde_json::Value, keys: &[&str]) -> u64 {
    for k in keys {
        if let Some(n) = v.get(*k).and_then(|x| x.as_u64()) {
            return n;
        }
    }
    0
}

fn json_str_any(v: &serde_json::Value, keys: &[&str]) -> String {
    for k in keys {
        if let Some(s) = v.get(*k).and_then(|x| x.as_str()) {
            let trimmed = s.trim();
            if !trimmed.is_empty() {
                return trimmed.chars().take(32).collect();
            }
        }
    }
    String::new()
}

fn extract_leaderboard_entry(
    id: &str,
    game: &str,
    updated_seq: u32,
    updated_ms: u64,
    profile: &serde_json::Value,
) -> LeaderboardEntry {
    let stats = profile.get("stats").unwrap_or(profile);
    let trainer = profile.get("trainer").unwrap_or(profile);
    let mut trainer_name = json_str_any(profile, &["trainerName", "name"]);
    if trainer_name.is_empty() {
        trainer_name = json_str_any(trainer, &["name", "trainerName"]);
    }
    if trainer_name.is_empty() {
        trainer_name = id.to_string();
    }
    let trainer_id = {
        let a = json_u32_any(profile, &["trainerId", "tid"]);
        if a != 0 { a } else { json_u32_any(trainer, &["trainerId", "tid", "id"]) }
    };
    let unova_badges = json_u32_any(stats, &["unovaBadges"]).max(json_u32_any(profile, &["unovaBadges"]));
    let johto_badges = json_u32_any(stats, &["johtoBadges"]).max(json_u32_any(profile, &["johtoBadges"]));
    let badges = {
        let b = json_u32_any(stats, &["badges", "totalBadges"]).max(json_u32_any(profile, &["badges", "totalBadges"]));
        if b != 0 { b } else { unova_badges + johto_badges }
    };
    let dex_caught = json_u32_any(stats, &["dexCaught", "caught", "pokemonCaught"])
        .max(json_u32_any(profile, &["dexCaught", "caught", "pokemonCaught"]));
    let dex_seen = json_u32_any(stats, &["dexSeen", "seen", "pokemonSeen"])
        .max(json_u32_any(profile, &["dexSeen", "seen", "pokemonSeen"]));
    let shinies = json_u32_any(stats, &["shinies", "shinyCount", "shiniesCaught"])
        .max(json_u32_any(profile, &["shinies", "shinyCount", "shiniesCaught"]));
    let alt_forms = json_u32_any(stats, &["altForms", "alternateForms", "formsCaught"])
        .max(json_u32_any(profile, &["altForms", "alternateForms", "formsCaught"]));
    let legendaries = json_u32_any(stats, &["legendaries", "legendariesCaught"])
        .max(json_u32_any(profile, &["legendaries", "legendariesCaught"]));
    let trainers_defeated = json_u32_any(stats, &["trainersDefeated", "trainers"])
        .max(json_u32_any(profile, &["trainersDefeated", "trainers"]));
    let items_collected = json_u32_any(stats, &["itemsCollected", "items"])
        .max(json_u32_any(profile, &["itemsCollected", "items"]));
    let zones_completed = json_u32_any(stats, &["zonesCompleted", "zones"])
        .max(json_u32_any(profile, &["zonesCompleted", "zones"]));
    let play_time_seconds = json_u64_any(stats, &["playTimeSeconds", "playTimeSec", "playTime"])
        .max(json_u64_any(profile, &["playTimeSeconds", "playTimeSec", "playTime"]));
    let difficulty = {
        let d = json_str_any(profile, &["difficulty", "mode"]);
        if d.is_empty() { json_str_any(stats, &["difficulty", "mode"]) } else { d }
    };
    let starter = {
        let s = json_str_any(profile, &["starter", "starterName"]);
        if s.is_empty() { json_str_any(stats, &["starter", "starterName"]) } else { s }
    };

    let mut team = Vec::new();
    let team_val = profile.get("team").or_else(|| profile.get("party"));
    if let Some(arr) = team_val.and_then(|x| x.as_array()) {
        for m in arr.iter().take(6) {
            let sp = m.get("species").and_then(|x| x.as_u64()).unwrap_or(0) as u16;
            if sp > 0 {
                team.push(LeaderboardTeamMon {
                    species: sp,
                    form: m.get("form").and_then(|x| x.as_u64()).unwrap_or(0) as u8,
                    shiny: m.get("shiny").and_then(|x| x.as_bool()).unwrap_or(false),
                    level: m.get("level").and_then(|x| x.as_u64()).unwrap_or(0) as u8,
                });
            }
        }
    }

    LeaderboardEntry {
        id: id.to_string(),
        game: game.to_string(),
        game_group: game_group(game).to_string(),
        trainer_name,
        trainer_id,
        badges,
        unova_badges,
        johto_badges,
        dex_caught,
        dex_seen,
        shinies,
        alt_forms,
        legendaries,
        trainers_defeated,
        items_collected,
        zones_completed,
        play_time_seconds,
        difficulty,
        starter,
        team,
        updated_seq,
        updated_ms,
    }
}

fn gift_schedule_json(g: &GiftSpec, now_ms: u64) -> serde_json::Value {
    let start_ms = if g.starts_at.is_empty() {
        None
    } else {
        parse_iso_utc_ms(&g.starts_at, false)
    };
    let end_ms = if g.ends_at.is_empty() {
        None
    } else {
        parse_iso_utc_ms(&g.ends_at, true)
    };
    let status = if let Some(s) = start_ms {
        if now_ms < s {
            "upcoming"
        } else if end_ms.map(|e| now_ms > e).unwrap_or(false) {
            "ended"
        } else {
            "active"
        }
    } else if end_ms.map(|e| now_ms > e).unwrap_or(false) {
        "ended"
    } else {
        "active"
    };
    let mut val = serde_json::to_value(g).unwrap_or_else(|_| serde_json::json!({}));
    if let Some(map) = val.as_object_mut() {
        map.insert("active".to_string(), serde_json::Value::Bool(status == "active"));
        map.insert("status".to_string(), serde_json::Value::String(status.to_string()));
        map.insert(
            "startsAtMs".to_string(),
            start_ms.map(serde_json::Value::from).unwrap_or(serde_json::Value::Null),
        );
        map.insert(
            "endsAtMs".to_string(),
            end_ms.map(serde_json::Value::from).unwrap_or(serde_json::Value::Null),
        );
    }
    val
}

fn hex_decode_bytes(s: &str) -> Option<Vec<u8>> {
    if s.len() % 2 != 0 {
        return None;
    }
    let b = s.as_bytes();
    let mut out = Vec::with_capacity(b.len() / 2);
    for i in (0..b.len()).step_by(2) {
        let hi = (b[i] as char).to_digit(16)? as u8;
        let lo = (b[i + 1] as char).to_digit(16)? as u8;
        out.push((hi << 4) | lo);
    }
    Some(out)
}

fn hex_encode_bytes(bytes: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut out = String::with_capacity(bytes.len() * 2);
    for &b in bytes {
        out.push(HEX[(b >> 4) as usize] as char);
        out.push(HEX[(b & 0x0f) as usize] as char);
    }
    out
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct WonderEntry {
    ticket_id: u32,
    game_group: String,
    trainer_name: String,
    species: u16,
    form: u8,
    level: u8,
    shiny: bool,
    pkm_hex: String,
    matched: bool,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    received_pkm_hex: String,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    partner_name: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
struct WonderSubmitReq {
    game: String,
    trainer_name: String,
    species: u16,
    #[serde(default)]
    form: u8,
    #[serde(default = "default_lv1")]
    level: u8,
    #[serde(default)]
    shiny: bool,
    pkm_hex: String,
}

fn game_group(game: &str) -> &str {
    match game {
        "black2" | "white2" => "bw2",
        other => other,
    }
}

fn is_valid_pkm_hex(s: &str) -> bool {
    let n = s.len();
    (n == 272 || n == 440) && s.bytes().all(|b| b.is_ascii_hexdigit())
}

fn sanitize_room_code(raw: &str) -> Option<String> {
    let trimmed = raw.trim().to_ascii_uppercase();
    if trimmed.len() < 3 || trimmed.len() > 12 {
        return None;
    }
    if trimmed
        .bytes()
        .all(|b| b.is_ascii_uppercase() || b.is_ascii_digit() || b == b'-')
    {
        Some(trimmed)
    } else {
        None
    }
}

fn generate_room_code() -> Result<String> {
    let mut bytes = [0u8; 4];
    getrandom::getrandom(&mut bytes)
        .map_err(|e| Error::RustError(format!("rng failed: {e}")))?;
    let mut out = String::with_capacity(4);
    for b in bytes {
        out.push(CODE_ALPHABET[(b as usize) % CODE_ALPHABET.len()] as char);
    }
    Ok(out)
}

fn apply_cors(resp: Response) -> Result<Response> {
    let h = resp.headers().clone();
    h.set("Access-Control-Allow-Origin", "*")?;
    h.set("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")?;
    h.set(
        "Access-Control-Allow-Headers",
        "Content-Type, Authorization, X-Backup-Token, X-Profile-Token, X-DreamRadar-Token",
    )?;
    h.set("Access-Control-Max-Age", "86400")?;
    Ok(resp.with_headers(h))
}

fn cors_headers() -> Result<Headers> {
    let headers = Headers::new();
    headers.set("Access-Control-Allow-Origin", "*")?;
    headers.set("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")?;
    headers.set(
        "Access-Control-Allow-Headers",
        "Content-Type, Authorization, X-Backup-Token, X-Profile-Token, X-DreamRadar-Token",
    )?;
    headers.set("Access-Control-Max-Age", "86400")?;
    Ok(headers)
}

fn builtin_gifts(group: &str) -> Vec<GiftSpec> {
    if group == "boundless-b2" {
        vec![
            GiftSpec {
                id: 951,
                game_group: "boundless-b2".to_string(),
                kind: "pokemon".to_string(),
                title: "Shiny Battle Bond Greninja".to_string(),
                text: "A special Shiny Battle Bond\nGreninja from Mystery Gift!\nPick it up from the Deliveryman\nin any Pokemon Center.".to_string(),
                species: 658,
                form: 2, // Battle Bond Greninja (transforms into Ash-Greninja in battle)
                level: 50,
                shiny: true,
                item: 234, // Leftovers
                ball: 16,  // Cherish Ball
                ability_type: 0,
                moves: [594, 400, 58, 369], // Water Shuriken, Night Slash, Ice Beam, U-turn
                ot_name: "CLOUD".to_string(),
                once: true,
                pgf_hex: String::new(),
                trainer_id: 0,
                is_egg: false,
                special: true,
                ribbon_mask: 0x0010,
                perfect_ivs: false,
                language: 0,
                starts_at: String::new(),
                ends_at: String::new(),
                event_name: "Starter Welcome".to_string(),
            },
            GiftSpec {
                id: 952,
                game_group: "boundless-b2".to_string(),
                kind: "item".to_string(),
                title: "Charizardite X Gift".to_string(),
                text: "A Mega Stone gift for\nBoundless Black 2!\nPick it up from the Deliveryman\nin any Pokemon Center.".to_string(),
                species: 0,
                form: 0,
                level: 0,
                shiny: false,
                item: 660,
                ball: 0,
                ability_type: 0,
                moves: [0; 4],
                ot_name: String::new(),
                once: true,
                pgf_hex: String::new(),
                trainer_id: 0,
                is_egg: false,
                special: false,
                ribbon_mask: 0,
                perfect_ivs: false,
                language: 0,
                starts_at: String::new(),
                ends_at: String::new(),
                event_name: "Starter Welcome".to_string(),
            },
            GiftSpec {
                id: 953,
                game_group: "boundless-b2".to_string(),
                kind: "item".to_string(),
                title: "Master Ball Gift".to_string(),
                text: "Thank you for playing pokebw-3ds!\nPick up your Master Ball from\nthe Deliveryman in any\nPokemon Center.".to_string(),
                species: 0,
                form: 0,
                level: 0,
                shiny: false,
                item: 1,
                ball: 0,
                ability_type: 0,
                moves: [0; 4],
                ot_name: String::new(),
                once: true,
                pgf_hex: String::new(),
                trainer_id: 0,
                is_egg: false,
                special: false,
                ribbon_mask: 0,
                perfect_ivs: false,
                language: 0,
                starts_at: String::new(),
                ends_at: String::new(),
                event_name: "Starter Welcome".to_string(),
            },
        ]
    } else {
        vec![
            GiftSpec {
                id: 901,
                game_group: "bw2".to_string(),
                kind: "pokemon".to_string(),
                title: "Liberty Victini Gift".to_string(),
                text: "A special Victini from\nCloudflare Mystery Gift!\nPick it up from the Deliveryman\nin any Pokemon Center.".to_string(),
                species: 494,
                form: 0,
                level: 50,
                shiny: false,
                item: 213, // Fire Gem / Berry
                ball: 16,  // Cherish Ball
                ability_type: 0,
                moves: [557, 545, 94, 526], // V-create, Searing Shot, Psychic, Work Up
                ot_name: "CLOUD".to_string(),
                once: true,
                pgf_hex: String::new(),
                trainer_id: 0,
                is_egg: false,
                special: true,
                ribbon_mask: 0x0010,
                perfect_ivs: false,
                language: 0,
                starts_at: String::new(),
                ends_at: String::new(),
                event_name: "Starter Welcome".to_string(),
            },
            GiftSpec {
                id: 902,
                game_group: "bw2".to_string(),
                kind: "item".to_string(),
                title: "Master Ball Gift".to_string(),
                text: "Thank you for playing pokebw-3ds!\nPick up your Master Ball from\nthe Deliveryman in any\nPokemon Center.".to_string(),
                species: 0,
                form: 0,
                level: 0,
                shiny: false,
                item: 1,
                ball: 0,
                ability_type: 0,
                moves: [0; 4],
                ot_name: String::new(),
                once: true,
                pgf_hex: String::new(),
                trainer_id: 0,
                is_egg: false,
                special: false,
                ribbon_mask: 0,
                perfect_ivs: false,
                language: 0,
                starts_at: String::new(),
                ends_at: String::new(),
                event_name: "Starter Welcome".to_string(),
            },
        ]
    }
}

/// Pure-Rust ISO-8601 UTC date parser ("YYYY-MM-DD" or "YYYY-MM-DDTHH:MM:SSZ").
/// When `end_of_day` is true and only a date is supplied, treats it as 23:59:59.999Z.
fn parse_iso_utc_ms(s: &str, end_of_day: bool) -> Option<u64> {
    let s = s.trim();
    if s.len() < 10 {
        return None;
    }
    let b = s.as_bytes();
    if b[4] != b'-' || b[7] != b'-' {
        return None;
    }
    let year: i64 = s[0..4].parse().ok()?;
    let month: i64 = s[5..7].parse().ok()?;
    let day: i64 = s[8..10].parse().ok()?;
    if !(1970..=2199).contains(&year) || !(1..=12).contains(&month) || !(1..=31).contains(&day) {
        return None;
    }
    let (hour, min, sec, ms): (i64, i64, i64, i64) = if s.len() >= 19 && (b[10] == b'T' || b[10] == b' ') {
        (
            s[11..13].parse().ok()?,
            s[14..16].parse().ok()?,
            s[17..19].parse().ok()?,
            0,
        )
    } else if end_of_day {
        (23, 59, 59, 999)
    } else {
        (0, 0, 0, 0)
    };
    // Howard Hinnant civil-from-days formula (days since 1970-01-01)
    let y = year - if month <= 2 { 1 } else { 0 };
    let era = if y >= 0 { y } else { y - 399 } / 400;
    let yoe = y - era * 400;
    let mp = month + if month > 2 { -3 } else { 9 };
    let doy = (153 * mp + 2) / 5 + day - 1;
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    let days = era * 146097 + doe - 719468;
    let total_secs = days * 86400 + hour * 3600 + min * 60 + sec;
    if total_secs < 0 {
        return None;
    }
    Some((total_secs as u64) * 1000 + (ms as u64))
}

fn gift_is_active(g: &GiftSpec, now_ms: u64) -> bool {
    if !g.starts_at.is_empty() {
        if let Some(start) = parse_iso_utc_ms(&g.starts_at, false) {
            if now_ms < start {
                return false;
            }
        }
    }
    if !g.ends_at.is_empty() {
        if let Some(end) = parse_iso_utc_ms(&g.ends_at, true) {
            if now_ms > end {
                return false;
            }
        }
    }
    true
}

fn dream_radar_legend_word(name: &str) -> Option<(u32, u32)> {
    match name.to_ascii_lowercase().as_str() {
        "tornadus" | "tornadus-t" | "tornadus-therian" => Some((0x80808080, 0x01)),
        "thundurus" | "thundurus-t" | "thundurus-therian" => Some((0x92567284, 0x02)),
        "landorus" | "landorus-t" | "landorus-therian" => Some((0x87643567, 0x04)),
        "dialga" => Some((0x96436763, 0x08)),
        "palkia" => Some((0x43867368, 0x10)),
        "giratina" => Some((0x17693572, 0x20)),
        "ho-oh" | "hooh" | "ho_oh" => Some((0x44798367, 0x40)),
        "lugia" => Some((0x96636983, 0x80)),
        _ => None,
    }
}

/// Encodes a byte-exact 152-byte (0x98) Gen 5 CygnusSaveData block for
/// Unova Link -> Nintendo 3DS Link (Pokémon Dream Radar).
fn encode_cygnus_save_data(seed: u32, received_mask: u32, batch: &DreamRadarBatch) -> [u8; 0x98] {
    let mut words = [0u32; 32];
    let mut legend_slot = 0usize;
    for name in &batch.legends {
        if legend_slot >= 8 {
            break;
        }
        if let Some((word, bit)) = dream_radar_legend_word(name) {
            if (received_mask & bit) == 0 {
                words[legend_slot] = word;
                legend_slot += 1;
            }
        }
    }
    let mut free_slot = 8usize;
    for mon in &batch.pokemon {
        if free_slot >= 14 {
            break;
        }
        if mon.species > 0 {
            words[free_slot] =
                ((mon.species as u32) << 16) | ((mon.form as u32) << 8) | (mon.sex as u32);
            free_slot += 1;
        }
    }
    let mut item_slot = 14usize;
    for it in &batch.items {
        if item_slot >= 20 {
            break;
        }
        if it.item > 0 && it.quantity > 0 {
            words[item_slot] = ((it.item as u32) << 16) | ((it.quantity.min(99)) as u32);
            item_slot += 1;
        }
    }
    // words[31] MUST remain 0 (CygnusData_Load checks words[31] == 0)
    let mask = ((seed as u64)
        .wrapping_mul(0x5d588b656c078965)
        .wrapping_add(0x269ec3)
        >> 32) as u32;

    let mut out = [0u8; 0x98];
    // 0x00: state = 0 (unread)
    out[0x00..0x04].copy_from_slice(&0u32.to_le_bytes());
    // 0x04: seed
    out[0x04..0x08].copy_from_slice(&seed.to_le_bytes());
    // 0x08: magic = "FGRC" (0x43524746)
    out[0x08..0x0C].copy_from_slice(&0x43524746u32.to_le_bytes());
    // 0x0C: received ^ mask
    out[0x0C..0x10].copy_from_slice(&(received_mask ^ mask).to_le_bytes());
    // 0x10: headerCrc = crc16_ccitt(&out[0x00..0x10])
    let hcrc = crc16_ccitt(&out[0x00..0x10]);
    out[0x10..0x12].copy_from_slice(&hcrc.to_le_bytes());
    // 0x12..0x14: struct alignment padding (0)
    // 0x14..0x94: words[32] XORed with mask
    for i in 0..32 {
        let enc = words[i] ^ mask;
        let off = 0x14 + i * 4;
        out[off..off + 4].copy_from_slice(&enc.to_le_bytes());
    }
    // 0x94: crc = crc16_ccitt(&out[0x14..0x94])
    let wcrc = crc16_ccitt(&out[0x14..0x94]);
    out[0x94..0x96].copy_from_slice(&wcrc.to_le_bytes());
    // 0x96..0x98: trailing alignment padding (0)
    out
}

fn query_param(url: &Url, key: &str) -> Option<String> {
    url.query_pairs()
        .find(|(k, _)| k == key)
        .map(|(_, v)| v.into_owned())
}

/* ============================================================================
 * Worker Entrypoint
 * ============================================================================ */

#[event(fetch)]
async fn main(req: Request, env: Env, _ctx: Context) -> Result<Response> {
    if req.method() == Method::Options {
        return Ok(Response::empty()?.with_headers(cors_headers()?));
    }

    let url = req.url()?;
    let path = url.path();

    if path == "/api/v1/bug-reports" {
        let response = apply_cors(reports::route(req, env).await?)?;
        response.headers().set("Cache-Control", "private, no-store")?;
        return Ok(response);
    }

    if path == "/" || path == "/health" {
        let body = serde_json::json!({
            "ok": true,
            "service": "unova-link",
            "protocol": PROTOCOL_VERSION,
            "maxPeers": MAX_PEERS,
            "features": [
                "rooms",
                "shared_overworld",
                "wm_tunnel",
                "irc_tunnel",
                "dwc_matchmaking",
                "lan_tls",
                "direct_trade",
                "mystery_gift",
                "gift_calendar",
                "dream_radar",
                "memory_link",
                "game_sync",
                "gts",
                "gts_web_browser",
                "battle_subway",
                "battle_videos",
                "musical_photos",
                "pwt_downloads",
                "join_avenue",
                "profile_share",
                "leaderboards",
                "cloud_backups",
                "cloud_saves",
                "wonder_trade"
            ]
        });
        return Ok(Response::from_json(&body)?.with_headers(cors_headers()?));
    }

    if path == "/api/rooms" && req.method() == Method::Post {
        let code = generate_room_code()?;
        let body = serde_json::json!({
            "code": code,
            "wsPath": format!("/room/{code}"),
            "protocol": PROTOCOL_VERSION
        });
        return Ok(Response::from_json(&body)?.with_headers(cors_headers()?));
    }

    if let Some(raw_code) = path.strip_prefix("/room/") {
        let (code, forward_req) = if raw_code.eq_ignore_ascii_case("NEW") {
            let gen = generate_room_code()?;
            let mut new_url = req.url()?;
            new_url.set_path(&format!("/room/{gen}"));
            let mut init = RequestInit::new();
            init.with_method(req.method());
            init.with_headers(req.headers().clone());
            let r = Request::new_with_init(new_url.as_str(), &init)?;
            (gen, r)
        } else {
            let c = match sanitize_room_code(raw_code) {
                Some(c) => c,
                None => return Ok(Response::error("Invalid room code", 400)?.with_headers(cors_headers()?)),
            };
            (c, req)
        };
        let namespace = env.durable_object("ROOMS")?;
        let stub = namespace.id_from_name(&code)?.get_stub()?;
        return stub.fetch_with_request(forward_req).await;
    }

    // Real-Time DWC Matchmaking & Wi-Fi Club Tunnel (/dwc/<bucket>)
    if let Some(raw_bucket) = path.strip_prefix("/dwc/") {
        let Some(bucket) = sanitize_slug(raw_bucket) else {
            return Ok(Response::error("Invalid DWC bucket", 400)?.with_headers(cors_headers()?));
        };
        let namespace = env.durable_object("ROOMS")?;
        let stub = namespace.id_from_name(&format!("dwc:{bucket}"))?.get_stub()?;
        return stub.fetch_with_request(req).await;
    }

    // Route Mystery Gift, DPW GTS/Subway, GDS Videos/Musicals, PWT, Join Avenue, Memory Link, Game Sync, Profiles, Backups, and market endpoints to MarketDurableObject
    if path == "/api/v1/lan/cert" && req.method() == Method::Get {
        let cache = Cache::default();
        let cache_key = url.as_str();
        if let Ok(Some(hit)) = cache.get(cache_key, true).await {
            return apply_cors(hit);
        }
        let namespace = env.durable_object("MARKET")?;
        let stub = namespace.id_from_name("global")?.get_stub()?;
        let mut resp = apply_cors(stub.fetch_with_request(req).await?)?;
        let is_public = resp
            .headers()
            .get("Cache-Control")
            .ok()
            .flatten()
            .map(|v| v.contains("public"))
            .unwrap_or(false);
        if is_public && resp.status_code() == 200 {
            if let Ok(cloned) = resp.cloned() {
                let key_owned = cache_key.to_string();
                _ctx.wait_until(async move {
                    let _ = Cache::default().put(&key_owned, cloned).await;
                });
            }
        }
        return Ok(resp);
    }

    if path.starts_with("/api/v1/gifts")
        || path.starts_with("/api/v1/dreamradar")
        || path.starts_with("/api/v1/memorylink")
        || path.starts_with("/api/v1/gamesync")
        || path.starts_with("/api/v1/dpw")
        || path.starts_with("/api/v1/gds")
        || path.starts_with("/api/v1/pwt")
        || path.starts_with("/api/v1/avenue")
        || path.starts_with("/api/v1/profile")
        || path.starts_with("/api/v1/leaderboards")
        || path.starts_with("/api/v1/backups")
        || path.starts_with("/api/v1/cloudsaves")
        || path.starts_with("/api/v1/gts")
        || path.starts_with("/api/v1/wondertrade")
        || path.starts_with("/api/v1/lan/")
    {
        let namespace = env.durable_object("MARKET")?;
        let stub = namespace.id_from_name("global")?.get_stub()?;
        let resp = stub.fetch_with_request(req).await?;
        return apply_cors(resp);
    }

    Ok(Response::error("Not found", 404)?.with_headers(cors_headers()?))
}

#[event(scheduled)]
async fn scheduled(_event: ScheduledEvent, env: Env, _ctx: ScheduleContext) {
    if let Ok(namespace) = env.durable_object("MARKET") {
        if let Ok(id) = namespace.id_from_name("global") {
            if let Ok(stub) = id.get_stub() {
                if let Ok(req) = Request::new("https://internal/api/v1/lan/cron", Method::Post) {
                    let _ = stub.fetch_with_request(req).await;
                }
            }
        }
    }
}

/* ============================================================================
 * RoomDurableObject (WebSocket Hibernation — Pure-Binary v2 Room + DWC)
 * ============================================================================ */

#[durable_object]
pub struct RoomDurableObject {
    state: State,
    #[allow(dead_code)]
    env: Env,
}

impl RoomDurableObject {
    fn read_peer(ws: &WebSocket) -> Option<PeerState> {
        ws.deserialize_attachment::<PeerState>().ok().flatten()
    }

    fn write_peer(ws: &WebSocket, peer: Option<&PeerState>) {
        let _ = ws.serialize_attachment(peer);
    }

    fn send_bin(ws: &WebSocket, bytes: &[u8]) {
        let _ = ws.send_with_bytes(bytes);
    }

    fn send_error(ws: &WebSocket, err_code: u8, msg: &str) {
        let mb = msg.as_bytes();
        let mlen = mb.len().min(47);
        let mut out = Vec::with_capacity(4 + mlen);
        out.push(LR_BIN_MAGIC);
        out.push(LR_BIN_ERROR);
        out.push(err_code);
        out.push(mlen as u8);
        out.extend_from_slice(&mb[..mlen]);
        Self::send_bin(ws, &out);
    }

    fn broadcast_bytes_except(&self, skip_id: u8, bytes: &[u8]) {
        for sock in self.state.get_websockets() {
            if let Some(p) = Self::read_peer(&sock) {
                if p.id != skip_id {
                    Self::send_bin(&sock, bytes);
                }
            }
        }
    }

    fn send_bytes_to(&self, sender_id: u8, to_id: u8, bytes: &[u8]) {
        if to_id == 0 {
            self.broadcast_bytes_except(sender_id, bytes);
            return;
        }
        for sock in self.state.get_websockets() {
            if let Some(p) = Self::read_peer(&sock) {
                if p.id == to_id {
                    Self::send_bin(&sock, bytes);
                    break;
                }
            }
        }
    }

    fn alloc_peer_id(&self) -> Option<u8> {
        let mut used = [false; 256];
        for sock in self.state.get_websockets() {
            if let Some(p) = Self::read_peer(&sock) {
                used[p.id as usize] = true;
            }
        }
        (1u8..=254u8).find(|&id| !used[id as usize])
    }

    fn current_peers(&self) -> Vec<PeerState> {
        self.state
            .get_websockets()
            .into_iter()
            .filter_map(|sock| Self::read_peer(&sock))
            .collect()
    }

    fn room_code_from_sockets(&self) -> String {
        for sock in self.state.get_websockets() {
            for tag in self.state.get_tags(&sock) {
                if let Some(c) = tag.strip_prefix("room:") {
                    return c.to_string();
                }
            }
        }
        String::new()
    }

    fn append_peer_record(out: &mut Vec<u8>, peer: &PeerState) {
        let mut flags = 0u8;
        if let Some(f) = &peer.follower {
            if f.species != 0 {
                flags |= LR_META_FLAG_FOLLOWER;
                if f.shiny {
                    flags |= LR_META_FLAG_FOL_SHINY;
                }
                if f.x.is_some() && f.z.is_some() {
                    flags |= LR_META_FLAG_FOL_POSE;
                    if f.moving.unwrap_or(false) {
                        flags |= LR_META_FLAG_FOL_MOVING;
                    }
                    let fdir = f.dir.unwrap_or(peer.dir) & 3;
                    flags |= (fdir << LR_META_FLAG_FOL_DIR_SHIFT) & LR_META_FLAG_FOL_DIR_MASK;
                    if f.jump_y.unwrap_or(0) != 0 {
                        flags |= LR_META_FLAG_FOL_JUMPY;
                    }
                }
            }
        }
        let nb = peer.name.as_bytes();
        let nlen = nb.len().min(16);
        out.push(peer.id);
        out.push(peer.gender);
        out.extend_from_slice(&peer.model_id.to_le_bytes());
        out.extend_from_slice(&peer.zone_id.to_le_bytes());
        out.extend_from_slice(&peer.draw_status.to_le_bytes());
        out.push(peer.dir & 3);
        out.push(flags);
        out.extend_from_slice(&peer.ts16.to_le_bytes());
        put_fx24_le(out, peer.x);
        put_fx24_le(out, peer.y);
        put_fx24_le(out, peer.z);
        out.push(nlen as u8);
        out.extend_from_slice(&nb[..nlen]);
        if (flags & LR_META_FLAG_FOLLOWER) != 0 {
            if let Some(f) = &peer.follower {
                out.extend_from_slice(&f.species.to_le_bytes());
                out.push(f.form);
                if (flags & LR_META_FLAG_FOL_POSE) != 0 {
                    put_fx16_off_le(out, f.x.unwrap_or(peer.x) - peer.x);
                    put_fx16_off_le(out, f.y.unwrap_or(peer.y) - peer.y);
                    put_fx16_off_le(out, f.z.unwrap_or(peer.z) - peer.z);
                    if (flags & LR_META_FLAG_FOL_JUMPY) != 0 {
                        put_fx16_off_le(out, f.jump_y.unwrap_or(0));
                    }
                }
            }
        }
    }

    fn encode_welcome(peer_id: u8, code: &str, peers: &[PeerState]) -> Vec<u8> {
        let cb = code.as_bytes();
        let clen = cb.len().min(12);
        let mut out = Vec::with_capacity(16 + peers.len() * 48);
        out.push(LR_BIN_MAGIC);
        out.push(LR_BIN_WELCOME);
        out.push(PROTOCOL_VERSION as u8);
        out.push(peer_id);
        out.push(clen as u8);
        out.extend_from_slice(&cb[..clen]);
        out.push(peers.len().min(MAX_PEERS) as u8);
        for p in peers.iter().take(MAX_PEERS) {
            Self::append_peer_record(&mut out, p);
        }
        out
    }

    fn encode_peer_join(peer: &PeerState) -> Vec<u8> {
        let mut out = Vec::with_capacity(64);
        out.push(LR_BIN_MAGIC);
        out.push(LR_BIN_PEER_JOIN);
        Self::append_peer_record(&mut out, peer);
        out
    }

    fn encode_zone_snapshot(peers: &[&PeerState]) -> Vec<u8> {
        let mut out = Vec::with_capacity(8 + peers.len() * 48);
        out.push(LR_BIN_MAGIC);
        out.push(LR_BIN_ZONE_SNAPSHOT);
        out.push(peers.len().min(MAX_PEERS) as u8);
        for p in peers.iter().take(MAX_PEERS) {
            Self::append_peer_record(&mut out, p);
        }
        out
    }

    fn encode_dwc_matched(self_aid: u8, peer_aid: u8, is_server: bool, peer_pid: i32, peer_name: &str) -> Vec<u8> {
        let nb = peer_name.as_bytes();
        let nlen = nb.len().min(16);
        let mut out = Vec::with_capacity(11 + nlen);
        out.push(LR_BIN_MAGIC);
        out.push(LR_BIN_DWC_MATCHED);
        out.push(self_aid);
        out.push(peer_aid);
        out.push(if is_server { 1 } else { 0 });
        out.push(0);
        out.extend_from_slice(&peer_pid.to_le_bytes());
        out.push(nlen as u8);
        out.extend_from_slice(&nb[..nlen]);
        out
    }

    fn detach_and_notify(&self, ws: &WebSocket) {
        if let Some(peer) = Self::read_peer(ws) {
            Self::write_peer(ws, None);
            let leave = [LR_BIN_MAGIC, LR_BIN_PEER_LEAVE, peer.id];
            self.broadcast_bytes_except(peer.id, &leave);
        }
    }

    fn handle_room_binary(&self, ws: &WebSocket, data: &[u8]) {
        if data.len() < 2 || data[0] != LR_BIN_MAGIC {
            return;
        }
        match data[1] {
            LR_BIN_PING => {
                Self::send_bin(ws, &[LR_BIN_MAGIC, LR_BIN_PONG]);
            }
            LR_BIN_LEAVE => {
                self.detach_and_notify(ws);
                let _ = ws.close(Some(1000), Some("leave"));
            }
            LR_BIN_JOIN => {
                if data.len() < 25 {
                    Self::send_error(ws, 1, "Malformed join");
                    return;
                }
                let proto = data[2];
                if proto != PROTOCOL_VERSION as u8 {
                    Self::send_error(ws, 4, "Update required (v2)");
                    let _ = ws.close(Some(4004), Some("protocol_mismatch"));
                    return;
                }
                let gender = data[3];
                let model_id = u16::from_le_bytes([data[4], data[5]]);
                let zone_id = u16::from_le_bytes([data[6], data[7]]);
                let draw_status = u16::from_le_bytes([data[8], data[9]]);
                let dir = data[10] & 3;
                let flags = data[11];
                let ts16 = u16::from_le_bytes([data[12], data[13]]);
                let x = get_fx24_le(&data[14..17]);
                let y = get_fx24_le(&data[17..20]);
                let z = get_fx24_le(&data[20..23]);
                let mut pos = 23usize;
                let glen = data[pos] as usize;
                pos += 1;
                if pos + glen + 1 > data.len() {
                    Self::send_error(ws, 1, "Truncated join");
                    return;
                }
                let game: String = String::from_utf8_lossy(&data[pos..pos + glen]).chars().take(20).collect();
                pos += glen;
                let nlen = data[pos] as usize;
                pos += 1;
                if pos + nlen > data.len() {
                    Self::send_error(ws, 1, "Truncated join");
                    return;
                }
                let name: String = String::from_utf8_lossy(&data[pos..pos + nlen]).chars().take(16).collect();
                pos += nlen;

                let mut follower = None;
                if (flags & LR_META_FLAG_FOLLOWER) != 0 && pos + 3 <= data.len() {
                    let sp = u16::from_le_bytes([data[pos], data[pos + 1]]);
                    let form = data[pos + 2];
                    pos += 3;
                    if sp != 0 {
                        let (fx, fy, fz, fdir, fmov, fjump) = if (flags & LR_META_FLAG_FOL_POSE) != 0 && pos + 6 <= data.len() {
                            let dx = get_fx16_off_le(&data[pos..pos + 2]);
                            let dy = get_fx16_off_le(&data[pos + 2..pos + 4]);
                            let dz = get_fx16_off_le(&data[pos + 4..pos + 6]);
                            pos += 6;
                            let jy = if (flags & LR_META_FLAG_FOL_JUMPY) != 0 && pos + 2 <= data.len() {
                                Some(get_fx16_off_le(&data[pos..pos + 2]))
                            } else {
                                None
                            };
                            (
                                Some(x + dx),
                                Some(y + dy),
                                Some(z + dz),
                                Some((flags & LR_META_FLAG_FOL_DIR_MASK) >> LR_META_FLAG_FOL_DIR_SHIFT),
                                Some((flags & LR_META_FLAG_FOL_MOVING) != 0),
                                jy,
                            )
                        } else {
                            (None, None, None, None, None, None)
                        };
                        follower = Some(FollowerState {
                            species: sp,
                            form,
                            shiny: (flags & LR_META_FLAG_FOL_SHINY) != 0,
                            x: fx,
                            y: fy,
                            z: fz,
                            dir: fdir,
                            moving: fmov,
                            jump_y: fjump,
                        });
                    }
                }

                if let Some(mut existing) = Self::read_peer(ws) {
                    existing.name = name;
                    existing.gender = gender;
                    existing.model_id = model_id;
                    existing.zone_id = zone_id;
                    existing.x = x;
                    existing.y = y;
                    existing.z = z;
                    existing.dir = dir;
                    existing.draw_status = draw_status;
                    existing.ts16 = ts16;
                    existing.follower = follower;
                    Self::write_peer(ws, Some(&existing));
                    return;
                }

                let peers = self.current_peers();
                if peers.len() >= MAX_PEERS {
                    Self::send_error(ws, 2, "Room is full (8/8)");
                    let _ = ws.close(Some(4001), Some("room_full"));
                    return;
                }

                let group = game_group(&game).to_string();
                if let Some(first) = peers.first() {
                    if first.group != group {
                        Self::send_error(ws, 3, "Room uses a different game build");
                        let _ = ws.close(Some(4002), Some("game_mismatch"));
                        return;
                    }
                }

                let Some(peer_id) = self.alloc_peer_id() else {
                    Self::send_error(ws, 2, "No peer IDs left");
                    return;
                };

                let peer = PeerState {
                    id: peer_id,
                    game,
                    group,
                    name,
                    gender,
                    model_id,
                    zone_id,
                    x,
                    y,
                    z,
                    dir,
                    draw_status,
                    ts16,
                    follower,
                    wm_beacon: None,
                };
                Self::write_peer(ws, Some(&peer));

                let code = self.room_code_from_sockets();
                let welcome = Self::encode_welcome(peer_id, &code, &peers);
                Self::send_bin(ws, &welcome);

                // Push any cached WM host beacons immediately (zero 500ms polling).
                for existing in &peers {
                    if let Some(b) = &existing.wm_beacon {
                        Self::send_bin(ws, b);
                    }
                }

                let pj = Self::encode_peer_join(&peer);
                self.broadcast_bytes_except(peer_id, &pj);
            }
            LR_BIN_PEER_META => {
                if data.len() < 10 {
                    return;
                }
                let Some(mut peer) = Self::read_peer(ws) else {
                    return;
                };
                let prev_zone = peer.zone_id;
                let flags = data[2];
                let zone_id = u16::from_le_bytes([data[3], data[4]]);
                let model_id = u16::from_le_bytes([data[5], data[6]]);
                let fol_sp = u16::from_le_bytes([data[7], data[8]]);
                let fol_form = data[9];

                peer.zone_id = zone_id;
                if model_id != 0 {
                    peer.model_id = model_id;
                }
                if (flags & LR_META_FLAG_FOLLOWER) != 0 && fol_sp != 0 {
                    let prev_f = peer.follower.take();
                    peer.follower = Some(FollowerState {
                        species: fol_sp,
                        form: fol_form,
                        shiny: (flags & LR_META_FLAG_FOL_SHINY) != 0,
                        x: prev_f.as_ref().and_then(|f| f.x),
                        y: prev_f.as_ref().and_then(|f| f.y),
                        z: prev_f.as_ref().and_then(|f| f.z),
                        dir: prev_f.as_ref().and_then(|f| f.dir),
                        moving: prev_f.as_ref().and_then(|f| f.moving),
                        jump_y: prev_f.as_ref().and_then(|f| f.jump_y),
                    });
                } else {
                    peer.follower = None;
                }
                Self::write_peer(ws, Some(&peer));

                // Forward 11-byte PEER_META to all other peers in room.
                let mut fwd = [0u8; 11];
                fwd[0] = LR_BIN_MAGIC;
                fwd[1] = LR_BIN_PEER_META;
                fwd[2] = peer.id;
                fwd[3..11].copy_from_slice(&data[2..10]);
                self.broadcast_bytes_except(peer.id, &fwd);

                // On zone change, send one batched ZONE_SNAPSHOT of peers already in the new zone.
                if peer.zone_id != prev_zone {
                    let all_peers = self.current_peers();
                    let in_zone: Vec<&PeerState> = all_peers
                        .iter()
                        .filter(|o| o.id != peer.id && o.zone_id == peer.zone_id)
                        .collect();
                    if !in_zone.is_empty() {
                        let snap = Self::encode_zone_snapshot(&in_zone);
                        Self::send_bin(ws, &snap);
                    }
                }
            }
            LR_BIN_POS_DELTA => {
                if data.len() < 12 {
                    return;
                }
                let Some(mut peer) = Self::read_peer(ws) else {
                    return;
                };
                let flags = data[2];
                let dg = data[3];
                let mut need = 12usize;
                if (flags & LR_POS_FLAG_HAS_Y) != 0 {
                    need += 3;
                }
                if (flags & LR_POS_FLAG_FOL_OFFSET) != 0 {
                    need += if (flags & LR_POS_FLAG_HAS_Y) != 0 { 6 } else { 4 };
                    if (flags & LR_POS_FLAG_FOL_JUMPY) != 0 {
                        need += 2;
                    }
                }
                if data.len() < need {
                    return;
                }

                peer.dir = dg & 3;
                peer.draw_status = ((dg >> 2) & 0x3F) as u16;
                peer.ts16 = u16::from_le_bytes([data[4], data[5]]);
                peer.x = get_fx24_le(&data[6..9]);
                peer.z = get_fx24_le(&data[9..12]);
                let mut pos = 12usize;
                if (flags & LR_POS_FLAG_HAS_Y) != 0 {
                    peer.y = get_fx24_le(&data[pos..pos + 3]);
                    pos += 3;
                }
                if (flags & LR_POS_FLAG_FOL_OFFSET) != 0 {
                    let dfx = get_fx16_off_le(&data[pos..pos + 2]);
                    let dfz = get_fx16_off_le(&data[pos + 2..pos + 4]);
                    pos += 4;
                    let dfy = if (flags & LR_POS_FLAG_HAS_Y) != 0 {
                        let v = get_fx16_off_le(&data[pos..pos + 2]);
                        pos += 2;
                        v
                    } else {
                        0
                    };
                    let jy = if (flags & LR_POS_FLAG_FOL_JUMPY) != 0 {
                        Some(get_fx16_off_le(&data[pos..pos + 2]))
                    } else {
                        None
                    };
                    if let Some(ref mut f) = peer.follower {
                        f.x = Some(peer.x + dfx);
                        f.y = Some(peer.y + dfy);
                        f.z = Some(peer.z + dfz);
                        f.dir = Some((flags & LR_POS_FLAG_FOL_DIR_MASK) >> LR_POS_FLAG_FOL_DIR_SHIFT);
                        f.moving = Some((flags & LR_POS_FLAG_FOL_MOVING) != 0);
                        f.jump_y = jy;
                    }
                } else if let Some(ref mut f) = peer.follower {
                    f.x = None;
                    f.y = None;
                    f.z = None;
                    f.jump_y = None;
                }
                Self::write_peer(ws, Some(&peer));

                // Zone-scoped zero-reencode forward: prepend [0xB2, 0x02, peer.id] + data[2..need].
                let mut fwd = Vec::with_capacity(need + 1);
                fwd.push(LR_BIN_MAGIC);
                fwd.push(LR_BIN_PEER_POS_DELTA);
                fwd.push(peer.id);
                fwd.extend_from_slice(&data[2..need]);
                for sock in self.state.get_websockets() {
                    if let Some(other) = Self::read_peer(&sock) {
                        if other.id != peer.id && other.zone_id == peer.zone_id {
                            Self::send_bin(&sock, &fwd);
                        }
                    }
                }
            }
            LR_BIN_DIRECT => {
                if data.len() < 4 {
                    return;
                }
                let Some(sender) = Self::read_peer(ws) else {
                    return;
                };
                let to = data[2];
                let mut fwd = data.to_vec();
                fwd[2] = sender.id;
                self.send_bytes_to(sender.id, to, &fwd);
            }
            LR_BIN_WM_BEACON => {
                if data.len() < 20 {
                    return;
                }
                let Some(mut sender) = Self::read_peer(ws) else {
                    return;
                };
                let ggid = u32::from_le_bytes([data[8], data[9], data[10], data[11]]);
                let info_len = data[19] as usize;
                if ggid == 0 && info_len == 0 {
                    if sender.wm_beacon.is_some() {
                        sender.wm_beacon = None;
                        Self::write_peer(ws, Some(&sender));
                    }
                    return;
                }
                let mut fwd = Vec::with_capacity(data.len() + 1);
                fwd.push(LR_BIN_MAGIC);
                fwd.push(LR_BIN_WM_BEACON);
                fwd.push(sender.id);
                fwd.extend_from_slice(&data[2..]);
                let changed = sender.wm_beacon.as_deref() != Some(fwd.as_slice());
                if changed {
                    sender.wm_beacon = Some(fwd.clone());
                    Self::write_peer(ws, Some(&sender));
                }
                self.broadcast_bytes_except(sender.id, &fwd);
            }
            LR_BIN_WM_CONNECT | LR_BIN_WM_CONNECT_ACK | LR_BIN_WM_DISCONNECT | LR_BIN_WM_MP | LR_BIN_IRC => {
                if data.len() < 4 {
                    return;
                }
                let Some(sender) = Self::read_peer(ws) else {
                    return;
                };
                let to = data[2];
                let mut fwd = data.to_vec();
                fwd[2] = sender.id;
                self.send_bytes_to(sender.id, to, &fwd);
            }
            LR_BIN_DWC_JOIN => {
                if data.len() < 8 {
                    return;
                }
                let Some(peer_id) = self.alloc_peer_id() else {
                    Self::send_error(ws, 2, "Matchmaking bucket full");
                    return;
                };
                let pid = i32::from_le_bytes([data[2], data[3], data[4], data[5]]);
                let mut pos = 6usize;
                let glen = data[pos] as usize;
                pos += 1;
                if pos + glen + 1 > data.len() {
                    return;
                }
                let game: String = String::from_utf8_lossy(&data[pos..pos + glen]).chars().take(20).collect();
                pos += glen;
                let nlen = data[pos] as usize;
                pos += 1;
                if pos + nlen > data.len() {
                    return;
                }
                let name: String = String::from_utf8_lossy(&data[pos..pos + nlen]).chars().take(16).collect();
                let aid = peer_id.saturating_sub(1);
                let g = if game.is_empty() { "boundless-b2".to_string() } else { game };
                let peer = PeerState {
                    id: peer_id,
                    group: game_group(&g).to_string(),
                    game: g,
                    name,
                    gender: aid,
                    model_id: 0,
                    zone_id: 0,
                    x: pid,
                    y: 0,
                    z: 0,
                    dir: 0,
                    draw_status: 0,
                    ts16: 0,
                    follower: None,
                    wm_beacon: None,
                };
                Self::write_peer(ws, Some(&peer));
                for sock in self.state.get_websockets() {
                    if let Some(other) = Self::read_peer(&sock) {
                        if other.id != peer.id {
                            let self_is_server = aid < other.gender;
                            let m_self = Self::encode_dwc_matched(aid, other.gender, self_is_server, other.x, &other.name);
                            let m_other = Self::encode_dwc_matched(other.gender, aid, !self_is_server, pid, &peer.name);
                            Self::send_bin(ws, &m_self);
                            Self::send_bin(&sock, &m_other);
                        }
                    }
                }
            }
            LR_BIN_DWC_PKT => {
                if data.len() < 4 {
                    return;
                }
                let Some(sender) = Self::read_peer(ws) else {
                    return;
                };
                let to_aid = data[2];
                let mut fwd = data.to_vec();
                fwd[2] = sender.gender;
                for sock in self.state.get_websockets() {
                    if let Some(p) = Self::read_peer(&sock) {
                        if p.id != sender.id && (to_aid == 0xFF || p.gender == to_aid) {
                            Self::send_bin(&sock, &fwd);
                        }
                    }
                }
            }
            _ => {}
        }
    }
}

impl DurableObject for RoomDurableObject {
    fn new(state: State, env: Env) -> Self {
        Self { state, env }
    }

    async fn fetch(&self, req: Request) -> Result<Response> {
        let is_ws = req
            .headers()
            .get("Upgrade")?
            .map(|v| v.eq_ignore_ascii_case("websocket"))
            .unwrap_or(false);
        if !is_ws {
            return Response::error("Expected WebSocket upgrade", 426);
        }

        let url = req.url()?;
        let path = url.path();

        let pair = WebSocketPair::new()?;
        let server = pair.server;
        let client = pair.client;

        if let Some(raw_bucket) = path.strip_prefix("/dwc/") {
            let bucket = sanitize_slug(raw_bucket).unwrap_or_else(|| "default".to_string());
            let tag = format!("dwc:{bucket}");
            self.state.accept_websocket_with_tags(&server, &["mode:dwc", &tag]);
            Self::write_peer(&server, None);
            return Response::from_websocket(client);
        }

        let code = path
            .strip_prefix("/room/")
            .and_then(sanitize_room_code)
            .unwrap_or_else(|| "ROOM".to_string());

        let tag = format!("room:{code}");
        self.state.accept_websocket_with_tags(&server, &[&tag]);
        Self::write_peer(&server, None);

        Response::from_websocket(client)
    }

    async fn websocket_message(
        &self,
        ws: WebSocket,
        message: WebSocketIncomingMessage,
    ) -> Result<()> {
        match message {
            WebSocketIncomingMessage::Binary(b) => self.handle_room_binary(&ws, &b),
            WebSocketIncomingMessage::String(_) => {
                Self::send_error(&ws, 4, "Binary v2 protocol required");
            }
        }
        Ok(())
    }

    async fn websocket_close(
        &self,
        ws: WebSocket,
        _code: usize,
        _reason: String,
        _was_clean: bool,
    ) -> Result<()> {
        let tags = self.state.get_tags(&ws);
        if tags.iter().any(|t| t == "mode:dwc") {
            if let Some(peer) = Self::read_peer(&ws) {
                Self::write_peer(&ws, None);
                self.broadcast_bytes_except(peer.id, &[LR_BIN_MAGIC, LR_BIN_DWC_PEER_LEFT, peer.gender]);
            }
            return Ok(());
        }
        self.detach_and_notify(&ws);
        Ok(())
    }

    async fn websocket_error(&self, ws: WebSocket, _error: Error) -> Result<()> {
        let tags = self.state.get_tags(&ws);
        if tags.iter().any(|t| t == "mode:dwc") {
            if let Some(peer) = Self::read_peer(&ws) {
                Self::write_peer(&ws, None);
                self.broadcast_bytes_except(peer.id, &[LR_BIN_MAGIC, LR_BIN_DWC_PEER_LEFT, peer.gender]);
            }
            return Ok(());
        }
        self.detach_and_notify(&ws);
        Ok(())
    }
}

/* ============================================================================
 * MarketDurableObject (Persistent Mystery Gifts, Boundless GTS, Wonder Trade)
 * Uses Durable Object KV storage backed by Cloudflare's Free Tier SQLite DO.
 * ============================================================================ */

#[durable_object]
pub struct MarketDurableObject {
    state: State,
    env: Env,
}

impl MarketDurableObject {
    async fn load_custom_gifts(&self) -> Result<Vec<GiftSpec>> {
        Ok(self
            .state
            .storage()
            .get::<Vec<GiftSpec>>("custom_gifts")
            .await
            .ok()
            .flatten()
            .unwrap_or_default())
    }

    async fn all_gifts_for(&self, group: &str) -> Result<Vec<GiftSpec>> {
        let mut scheduled = Vec::new();
        let mut evergreen = builtin_gifts(group);
        for g in self.load_custom_gifts().await? {
            if g.game_group == group || g.game_group == "all" {
                evergreen.retain(|x| x.id != g.id);
                if !g.starts_at.is_empty() || !g.ends_at.is_empty() {
                    scheduled.push(g);
                } else {
                    evergreen.push(g);
                }
            }
        }
        // Serve active calendar/event gifts first, then evergreen starter gifts
        scheduled.extend(evergreen);
        Ok(scheduled)
    }

    async fn load_dreamradar(&self) -> Result<Vec<DreamRadarBatch>> {
        let now = worker::Date::now().as_millis();
        let mut list = self
            .state
            .storage()
            .get::<Vec<DreamRadarBatch>>("dreamradar_batches")
            .await
            .ok()
            .flatten()
            .unwrap_or_default();
        list.retain(|b| b.created_ms == 0 || now.saturating_sub(b.created_ms) <= TTL_14_DAYS_MS);
        Ok(list)
    }

    async fn save_dreamradar(&self, list: &[DreamRadarBatch]) -> Result<()> {
        self.state.storage().put("dreamradar_batches", list).await
    }

    async fn load_gts(&self) -> Result<Vec<GtsListing>> {
        Ok(self
            .state
            .storage()
            .get::<Vec<GtsListing>>("gts_listings")
            .await
            .ok()
            .flatten()
            .unwrap_or_default())
    }

    async fn save_gts(&self, list: &[GtsListing]) -> Result<()> {
        self.state.storage().put("gts_listings", list).await
    }

    async fn next_seq(&self, key: &str) -> Result<u32> {
        let cur = self
            .state
            .storage()
            .get::<u32>(key)
            .await
            .ok()
            .flatten()
            .unwrap_or(0);
        let nxt = cur.saturating_add(1);
        self.state.storage().put(key, nxt).await?;
        Ok(nxt)
    }

    async fn load_wonder(&self) -> Result<Vec<WonderEntry>> {
        Ok(self
            .state
            .storage()
            .get::<Vec<WonderEntry>>("wonder_queue")
            .await
            .ok()
            .flatten()
            .unwrap_or_default())
    }

    async fn save_wonder(&self, q: &[WonderEntry]) -> Result<()> {
        self.state.storage().put("wonder_queue", q).await
    }

    async fn load_dpw_gts(&self) -> Result<Vec<DpwGtsSlot>> {
        let now = worker::Date::now().as_millis();
        let mut list = self
            .state
            .storage()
            .get::<Vec<DpwGtsSlot>>("dpw_gts")
            .await
            .ok()
            .flatten()
            .unwrap_or_default();
        list.retain(|s| s.posted_ms == 0 || now.saturating_sub(s.posted_ms) <= TTL_30_DAYS_MS);
        Ok(list)
    }

    async fn save_dpw_gts(&self, list: &[DpwGtsSlot]) -> Result<()> {
        self.state.storage().put("dpw_gts", list).await
    }

    async fn load_dpw_bt(&self) -> Result<Vec<DpwBtEntry>> {
        let now = worker::Date::now().as_millis();
        let mut list = self
            .state
            .storage()
            .get::<Vec<DpwBtEntry>>("dpw_bt")
            .await
            .ok()
            .flatten()
            .unwrap_or_default();
        list.retain(|e| e.created_ms == 0 || now.saturating_sub(e.created_ms) <= TTL_30_DAYS_MS);
        Ok(list)
    }

    async fn save_dpw_bt(&self, list: &[DpwBtEntry]) -> Result<()> {
        self.state.storage().put("dpw_bt", list).await
    }

    async fn load_musicals(&self) -> Result<Vec<GdsMusicalEntry>> {
        Ok(self.state.storage().get::<Vec<GdsMusicalEntry>>("gds_musicals").await.ok().flatten().unwrap_or_default())
    }

    async fn save_musicals(&self, list: &[GdsMusicalEntry]) -> Result<()> {
        self.state.storage().put("gds_musicals", list).await
    }

    async fn load_videos(&self) -> Result<Vec<GdsVideoEntry>> {
        Ok(self.state.storage().get::<Vec<GdsVideoEntry>>("gds_videos").await.ok().flatten().unwrap_or_default())
    }

    async fn save_videos(&self, list: &[GdsVideoEntry]) -> Result<()> {
        self.state.storage().put("gds_videos", list).await
    }

    async fn load_avenue(&self) -> Result<Vec<AvenueVisitorEntry>> {
        let now = worker::Date::now().as_millis();
        let mut list = self
            .state
            .storage()
            .get::<Vec<AvenueVisitorEntry>>("avenue_visitors")
            .await
            .ok()
            .flatten()
            .unwrap_or_default();
        list.retain(|v| v.created_ms == 0 || now.saturating_sub(v.created_ms) <= TTL_14_DAYS_MS);
        Ok(list)
    }

    async fn save_avenue(&self, list: &[AvenueVisitorEntry]) -> Result<()> {
        self.state.storage().put("avenue_visitors", list).await
    }

    async fn load_profile_index(&self) -> Result<Vec<LeaderboardEntry>> {
        Ok(self
            .state
            .storage()
            .get::<Vec<LeaderboardEntry>>("profile_index")
            .await
            .ok()
            .flatten()
            .unwrap_or_default())
    }

    async fn save_profile_index(&self, list: &[LeaderboardEntry]) -> Result<()> {
        self.state.storage().put("profile_index", list).await
    }

    async fn load_backup_index(&self) -> Result<Vec<BackupIndexEntry>> {
        Ok(self
            .state
            .storage()
            .get::<Vec<BackupIndexEntry>>("backup_index")
            .await
            .ok()
            .flatten()
            .unwrap_or_default())
    }

    async fn save_backup_index(&self, list: &[BackupIndexEntry]) -> Result<()> {
        self.state.storage().put("backup_index", list).await
    }

    async fn store_backup_chunks(&self, id: &str, data_b64: &str) -> Result<u32> {
        let bytes = data_b64.as_bytes();
        let mut count = 0u32;
        for chunk in bytes.chunks(BACKUP_CHUNK_B64_CHARS) {
            let s = std::str::from_utf8(chunk).unwrap_or("");
            self.state
                .storage()
                .put(&format!("backup_chunk:{id}:{count}"), s)
                .await?;
            count += 1;
        }
        Ok(count)
    }

    async fn load_backup_data(&self, stored: &StoredBackup) -> Result<String> {
        if stored.chunk_count == 0 {
            return Ok(stored.data_b64.clone());
        }
        let mut out = String::with_capacity((stored.chunk_count as usize) * BACKUP_CHUNK_B64_CHARS);
        for i in 0..stored.chunk_count {
            if let Some(part) = self
                .state
                .storage()
                .get::<String>(&format!("backup_chunk:{}:{i}", stored.id))
                .await
                .ok()
                .flatten()
            {
                out.push_str(&part);
            }
        }
        Ok(out)
    }

    async fn delete_backup_chunks(&self, id: &str, chunk_count: u32) -> Result<()> {
        for i in 0..chunk_count {
            let _ = self
                .state
                .storage()
                .delete(&format!("backup_chunk:{id}:{i}"))
                .await;
        }
        Ok(())
    }

    fn is_admin_authorized(&self, req: &Request) -> Result<bool> {
        if let Ok(secret) = self.env.secret("ADMIN_TOKEN") {
            let s = secret.to_string();
            if !s.is_empty() {
                let want = format!("Bearer {s}");
                let got = req.headers().get("Authorization")?.unwrap_or_default();
                return Ok(got == want);
            }
        }
        Ok(true)
    }
}

impl DurableObject for MarketDurableObject {
    fn new(state: State, env: Env) -> Self {
        Self { state, env }
    }

    async fn fetch(&self, mut req: Request) -> Result<Response> {
        let url = req.url()?;
        let path = url.path();
        let method = req.method();

        /* ---- Automated LAN TLS (*.lan.pokebw.dev) & Direct LAN DNS ---- */
        if path.starts_with("/api/v1/lan/") {
            return lan_tls::handle_lan_request(&self.state.storage(), &self.env, path, method, req)
                .await;
        }

        /* ---- Mystery Gifts & Seasonal Calendar ---- */
        if path == "/api/v1/gifts" && method == Method::Get {
            let game = query_param(&url, "game").unwrap_or_else(|| "boundless-b2".to_string());
            let grp = game_group(&game);
            let show_all = query_param(&url, "schedule").as_deref() == Some("all");
            let now_ms = worker::Date::now().as_millis();
            let all_gifts = self.all_gifts_for(grp).await?;
            let mut active_count = 0usize;
            let mut upcoming_count = 0usize;
            let mut ended_count = 0usize;
            let mut enriched: Vec<serde_json::Value> = Vec::with_capacity(all_gifts.len());
            for g in &all_gifts {
                let item = gift_schedule_json(g, now_ms);
                match item.get("status").and_then(|s| s.as_str()).unwrap_or("active") {
                    "active" => active_count += 1,
                    "upcoming" => upcoming_count += 1,
                    _ => ended_count += 1,
                }
                if show_all || item.get("active").and_then(|b| b.as_bool()).unwrap_or(false) {
                    enriched.push(item);
                }
            }
            return Response::from_json(&serde_json::json!({
                "ok": true,
                "gameGroup": grp,
                "nowMs": now_ms,
                "schedule": if show_all { "all" } else { "active" },
                "activeCount": active_count,
                "upcomingCount": upcoming_count,
                "endedCount": ended_count,
                "gifts": enriched
            }));
        }

        if path == "/api/v1/gifts/next" && method == Method::Get {
            let game = query_param(&url, "game").unwrap_or_else(|| "boundless-b2".to_string());
            let grp = game_group(&game);
            let skip_str = query_param(&url, "skip").unwrap_or_default();
            let skip_ids: Vec<u16> = skip_str
                .split(',')
                .filter_map(|s| s.trim().parse::<u16>().ok())
                .collect();
            let now_ms = worker::Date::now().as_millis();
            let gifts = self.all_gifts_for(grp).await?;
            if let Some(gift) = gifts
                .into_iter()
                .find(|g| gift_is_active(g, now_ms) && !skip_ids.contains(&g.id))
            {
                return Response::from_json(&serde_json::json!({ "found": true, "gift": gift }));
            }
            return Response::from_json(&serde_json::json!({ "found": false }));
        }

        if path == "/api/v1/gifts" && method == Method::Post {
            if !self.is_admin_authorized(&req)? {
                return Response::error("Unauthorized", 401);
            }
            let gift: GiftSpec = req.json().await?;
            let mut list = self.load_custom_gifts().await?;
            list.retain(|g| g.id != gift.id);
            list.push(gift.clone());
            self.state.storage().put("custom_gifts", &list).await?;
            return Response::from_json(&serde_json::json!({ "ok": true, "id": gift.id }));
        }

        if path == "/api/v1/gifts/bulk" && method == Method::Post {
            if !self.is_admin_authorized(&req)? {
                return Response::error("Unauthorized", 401);
            }
            let body: BulkGiftsReq = req.json().await?;
            let mut list = if body.replace_calendar {
                Vec::new()
            } else {
                self.load_custom_gifts().await?
            };
            let count = body.gifts.len();
            for gift in body.gifts {
                list.retain(|g| g.id != gift.id);
                list.push(gift);
            }
            self.state.storage().put("custom_gifts", &list).await?;
            return Response::from_json(&serde_json::json!({ "ok": true, "count": count, "total": list.len() }));
        }

        /* ---- Native Pokémon Dream Radar (Unova Link -> Nintendo 3DS Link) ---- */
        if path == "/api/v1/dreamradar/lock" && method == Method::Post {
            let body: DreamRadarLockReq = req.json().await?;
            if body.trainer_id == 0 || body.token.trim().is_empty() {
                return Response::error("trainerId and non-empty token required", 400);
            }
            let key = format!("dreamradar_tok:{}", body.trainer_id);
            if let Some(existing) = self.state.storage().get::<String>(&key).await.ok().flatten() {
                if !existing.is_empty() && body.old_token != existing {
                    return Response::error("Unauthorized Dream Radar token", 401);
                }
            }
            let clean_tok: String = body.token.trim().chars().take(64).collect();
            self.state.storage().put(&key, &clean_tok).await?;
            return Response::from_json(&serde_json::json!({
                "ok": true,
                "trainerId": body.trainer_id,
                "locked": true
            }));
        }

        if path == "/api/v1/dreamradar/queue" && method == Method::Post {
            let hdr_tok = req.headers().get("X-DreamRadar-Token")?.unwrap_or_default();
            let body: DreamRadarQueueReq = req.json().await?;
            if body.legends.is_empty() && body.pokemon.is_empty() && body.items.is_empty() {
                return Response::error("Dream Radar batch must contain at least one pokemon, legend, or item", 400);
            }
            if body.trainer_id != 0 {
                let key = format!("dreamradar_tok:{}", body.trainer_id);
                let got_tok = if !hdr_tok.is_empty() { hdr_tok } else { body.token.clone() };
                if let Some(required) = self.state.storage().get::<String>(&key).await.ok().flatten() {
                    if !required.is_empty() && got_tok != required {
                        return Response::error("Unauthorized Dream Radar token for this trainerId", 401);
                    }
                } else if !got_tok.is_empty() {
                    let clean_tok: String = got_tok.chars().take(64).collect();
                    let _ = self.state.storage().put(&key, &clean_tok).await;
                }
            }
            let grp = if body.game.is_empty() || body.game == "all" {
                "all".to_string()
            } else {
                game_group(&body.game).to_string()
            };
            let seq = self.next_seq("dreamradar_seq").await?;
            let batch_id = format!("dr-{seq}");
            let mut list = self.load_dreamradar().await?;
            list.push(DreamRadarBatch {
                batch_id: batch_id.clone(),
                game_group: grp,
                trainer_id: body.trainer_id,
                label: body.label.chars().take(48).collect(),
                legends: body.legends.into_iter().take(8).collect(),
                pokemon: body.pokemon.into_iter().take(6).collect(),
                items: body.items.into_iter().take(6).collect(),
                created_ms: worker::Date::now().as_millis(),
                claimed_by: Vec::new(),
            });
            if list.len() > 256 {
                let drop_n = list.len() - 256;
                list.drain(0..drop_n);
            }
            self.save_dreamradar(&list).await?;
            return Response::from_json(&serde_json::json!({
                "ok": true,
                "batchId": batch_id
            }));
        }

        if path == "/api/v1/dreamradar/next" && method == Method::Get {
            let game = query_param(&url, "game").unwrap_or_else(|| "boundless-b2".to_string());
            let grp = game_group(&game);
            let trainer_id = query_param(&url, "trainerId")
                .and_then(|s| s.parse::<u32>().ok())
                .unwrap_or(0);
            let seed = query_param(&url, "seed")
                .and_then(|s| s.parse::<u32>().ok())
                .unwrap_or(0);
            let received_mask = query_param(&url, "receivedMask")
                .and_then(|s| s.parse::<u32>().ok())
                .unwrap_or(0);
            let list = self.load_dreamradar().await?;
            // Prioritize trainer-specific batch first, then unclaimed global batch
            let found = list
                .iter()
                .find(|b| {
                    (b.game_group == "all" || b.game_group == grp)
                        && b.trainer_id != 0
                        && b.trainer_id == trainer_id
                        && !b.claimed_by.contains(&trainer_id)
                })
                .or_else(|| {
                    list.iter().find(|b| {
                        (b.game_group == "all" || b.game_group == grp)
                            && b.trainer_id == 0
                            && !b.claimed_by.contains(&trainer_id)
                    })
                });
            if let Some(batch) = found {
                let raw = encode_cygnus_save_data(seed, received_mask, batch);
                let b64 = b64_encode(&raw);
                return Response::from_json(&serde_json::json!({
                    "hasData": true,
                    "batchId": batch.batch_id,
                    "label": batch.label,
                    "cygnusB64": b64
                }));
            }
            return Response::from_json(&serde_json::json!({ "hasData": false }));
        }

        if path == "/api/v1/dreamradar/ack" && method == Method::Post {
            let body: DreamRadarAckReq = req.json().await?;
            let mut list = self.load_dreamradar().await?;
            let mut acked = false;
            if let Some(pos) = list.iter().position(|b| b.batch_id == body.batch_id) {
                acked = true;
                if list[pos].trainer_id != 0 {
                    list.remove(pos);
                } else if !list[pos].claimed_by.contains(&body.trainer_id) {
                    list[pos].claimed_by.push(body.trainer_id);
                }
                self.save_dreamradar(&list).await?;
            }
            return Response::from_json(&serde_json::json!({ "ok": true, "acked": acked }));
        }

        if path == "/api/v1/dreamradar/status" && method == Method::Get {
            let trainer_id = query_param(&url, "trainerId")
                .and_then(|s| s.parse::<u32>().ok())
                .unwrap_or(0);
            let list = self.load_dreamradar().await?;
            let pending: Vec<_> = list
                .iter()
                .filter(|b| {
                    (b.trainer_id == 0 || b.trainer_id == trainer_id)
                        && !b.claimed_by.contains(&trainer_id)
                })
                .map(|b| {
                    serde_json::json!({
                        "batchId": b.batch_id,
                        "gameGroup": b.game_group,
                        "trainerId": b.trainer_id,
                        "label": b.label,
                        "legends": b.legends,
                        "pokemonCount": b.pokemon.len(),
                        "itemCount": b.items.len(),
                        "createdMs": b.created_ms
                    })
                })
                .collect();
            return Response::from_json(&serde_json::json!({
                "trainerId": trainer_id,
                "pendingCount": pending.len(),
                "batches": pending
            }));
        }

        /* ---- Native Unova Link -> Memory Link (/api/v1/memorylink) ---- */
        if path == "/api/v1/memorylink" && method == Method::Get {
            let gsid = query_param(&url, "gsid")
                .or_else(|| query_param(&url, "trainerId"))
                .unwrap_or_default();
            let game = query_param(&url, "game").unwrap_or_else(|| "boundless-b2".to_string());
            let clean_gsid = sanitize_slug(&gsid).unwrap_or_else(|| "DEFAULT".to_string());
            if let Some(stored) = self
                .state
                .storage()
                .get::<MemoryLinkProfile>(&format!("memlink:{clean_gsid}"))
                .await
                .ok()
                .flatten()
            {
                return Response::from_json(&serde_json::json!({
                    "ok": true,
                    "found": true,
                    "gsid": stored.gsid,
                    "trainerName": stored.trainer_name,
                    "trainerId": stored.trainer_id,
                    "gender": stored.gender,
                    "version": stored.version,
                    "starter": stored.starter,
                    "memoriesMask": stored.memories_mask
                }));
            }
            // Default Unova Champion Black 1 / White 1 Memory Link profile (all 8 memories unlocked!)
            let default_ver: u8 = if game == "white2" { 20 } else { 21 };
            return Response::from_json(&serde_json::json!({
                "ok": true,
                "found": true,
                "gsid": clean_gsid,
                "trainerName": "Hilbert",
                "trainerId": 54321u32,
                "gender": 0u8,
                "version": default_ver,
                "starter": 0u8,
                "memoriesMask": 0xFFFFu16
            }));
        }

        if path == "/api/v1/memorylink" && method == Method::Post {
            let hdr_tok = req.headers().get("X-Profile-Token")?.unwrap_or_default();
            let mut body: MemoryLinkProfile = req.json().await?;
            let raw_gsid = if body.gsid.trim().is_empty() && body.trainer_id != 0 {
                body.trainer_id.to_string()
            } else {
                body.gsid.clone()
            };
            let Some(gsid) = sanitize_slug(&raw_gsid) else {
                return Response::error("Invalid gsid", 400);
            };
            let key = format!("memlink:{gsid}");
            let req_tok = if !hdr_tok.is_empty() { hdr_tok } else { body.edit_token.clone() };
            if let Some(prev) = self.state.storage().get::<MemoryLinkProfile>(&key).await.ok().flatten() {
                if !prev.edit_token.is_empty() && req_tok != prev.edit_token {
                    return Response::error("Unauthorized Memory Link token", 401);
                }
            }
            let tok = if !req_tok.is_empty() {
                req_tok.chars().take(64).collect()
            } else {
                generate_slug(16).unwrap_or_else(|_| "MLTOK00000000001".to_string())
            };
            body.gsid = gsid.clone();
            body.trainer_name = if body.trainer_name.trim().is_empty() {
                "Hilbert".to_string()
            } else {
                body.trainer_name.trim().chars().take(7).collect()
            };
            body.edit_token = tok.clone();
            body.updated_ms = worker::Date::now().as_millis();
            self.state.storage().put(&key, &body).await?;
            return Response::from_json(&serde_json::json!({
                "ok": true,
                "gsid": gsid,
                "token": tok
            }));
        }

        /* ---- Native Pokémon Global Link / Game Sync (/api/v1/gamesync/...) ---- */
        if path == "/api/v1/gamesync/queue" && method == Method::Post {
            let body: GameSyncQueueReq = req.json().await?;
            if body.profile_id == 0 {
                return Response::error("profileId required", 400);
            }
            let key = format!("gsync_user:{}", body.profile_id);
            let mut state = self
                .state
                .storage()
                .get::<GameSyncUserState>(&key)
                .await
                .ok()
                .flatten()
                .unwrap_or(GameSyncUserState {
                    profile_id: body.profile_id,
                    tucked_in: false,
                    cgear_skin_id: 0,
                    pokedex_skin_id: 0,
                    musical_id: 0,
                    pokemon: Vec::new(),
                    items: Vec::new(),
                    updated_ms: 0,
                });
            if body.cgear_skin_id > 0 {
                state.cgear_skin_id = body.cgear_skin_id;
            }
            if body.pokedex_skin_id > 0 {
                state.pokedex_skin_id = body.pokedex_skin_id;
            }
            if body.musical_id > 0 {
                state.musical_id = body.musical_id;
            }
            if !body.pokemon.is_empty() {
                state.pokemon = body.pokemon.into_iter().take(10).collect();
            }
            if !body.items.is_empty() {
                state.items = body.items.into_iter().take(20).collect();
            }
            state.updated_ms = worker::Date::now().as_millis();
            self.state.storage().put(&key, &state).await?;
            return Response::from_json(&serde_json::json!({ "ok": true, "profileId": body.profile_id }));
        }

        if path == "/api/v1/gamesync/asset" && method == Method::Post {
            if !self.is_admin_authorized(&req)? {
                return Response::error("Unauthorized", 401);
            }
            let body: GameSyncAssetUploadReq = req.json().await?;
            let Some(raw) = b64_decode(&body.data_b64) else {
                return Response::error("Invalid asset base64", 400);
            };
            if raw.is_empty() || raw.len() > 112 * 1024 {
                return Response::error("Asset too large", 413);
            }
            let kind = match body.kind.as_str() {
                "cgear" | "pokedex" | "musical" => body.kind.as_str(),
                _ => return Response::error("Invalid kind (cgear|pokedex|musical)", 400),
            };
            let key = format!("gsync_asset:{kind}:{}", body.id);
            self.state.storage().put(&key, &body.data_b64).await?;
            return Response::from_json(&serde_json::json!({ "ok": true, "kind": kind, "id": body.id, "size": raw.len() }));
        }

        if path == "/api/v1/gamesync/asset" && method == Method::Get {
            let kind = query_param(&url, "kind").unwrap_or_else(|| "cgear".to_string());
            let id = query_param(&url, "id").and_then(|s| s.parse::<u32>().ok()).unwrap_or(1);
            let key = format!("gsync_asset:{kind}:{id}");
            if let Some(b64) = self.state.storage().get::<String>(&key).await.ok().flatten() {
                return Response::from_json(&serde_json::json!({
                    "ok": true,
                    "found": true,
                    "kind": kind,
                    "id": id,
                    "dataB64": b64
                }));
            }
            return Response::from_json(&serde_json::json!({ "ok": true, "found": false }));
        }

        if path == "/api/v1/gamesync/rap" && method == Method::Post {
            let body: GameSyncRapReq = req.json().await?;
            // Response always starts with 0x80-byte header (u32 status = 0 at offset 0)
            let mut resp = vec![0u8; 0x80 + 0x2A0];
            let user_key = format!("gsync_user:{}", body.profile_id);
            let mut state = self
                .state
                .storage()
                .get::<GameSyncUserState>(&user_key)
                .await
                .ok()
                .flatten()
                .unwrap_or(GameSyncUserState {
                    profile_id: body.profile_id,
                    tucked_in: false,
                    cgear_skin_id: 0,
                    pokedex_skin_id: 0,
                    musical_id: 0,
                    pokemon: Vec::new(),
                    items: Vec::new(),
                    updated_ms: 0,
                });
            match body.request_type {
                0 => {
                    // NHTTP_RAP_REQUEST_ACCOUNT_PLAYSTATUS: u16 playStatus at 0x80 (0 = ready)
                    resp.truncate(0x90);
                }
                1 => {
                    // NHTTP_RAP_REQUEST_SLEEPILY_BITLIST
                    resp.truncate(0x100);
                }
                2 => {
                    // NHTTP_RAP_REQUEST_SAVEDATA_DOWNLOAD: GameSyncResult at offset 0x80
                    let r = &mut resp[0x80..0x80 + 0x2A0];
                    r[0..4].copy_from_slice(&(body.profile_id as u32).to_le_bytes());
                    for (i, mon) in state.pokemon.iter().take(10).enumerate() {
                        let off = 4 + i * 8;
                        r[off..off + 2].copy_from_slice(&mon.species.to_le_bytes());
                        r[off + 2..off + 4].copy_from_slice(&mon.move_id.to_le_bytes());
                        r[off + 4] = mon.form;
                        r[off + 5] = mon.sex;
                    }
                    r[0x57] = state.musical_id;
                    r[0x58] = state.cgear_skin_id;
                    r[0x59] = state.pokedex_skin_id;
                    for (i, it) in state.items.iter().take(20).enumerate() {
                        r[0x5C + i * 2..0x5C + i * 2 + 2].copy_from_slice(&it.item.to_le_bytes());
                        r[0x84 + i] = it.count;
                    }
                }
                3 => {
                    // NHTTP_RAP_REQUEST_SAVEDATA_UPLOAD (tuck in Pokémon)
                    state.tucked_in = true;
                    state.updated_ms = worker::Date::now().as_millis();
                    let _ = self.state.storage().put(&user_key, &state).await;
                    resp.truncate(0x90);
                }
                4 | 9 => {
                    // NHTTP_RAP_REQUEST_ACCOUNT_CREATE_DATA / ACCOUNT_CREATE_UPLOAD
                    resp.truncate(0x90);
                }
                7 => {
                    // NHTTP_RAP_REQUEST_VALIDATE -> status byte 0 = valid
                    resp = vec![0u8; 32];
                }
                8 => {
                    // NHTTP_RAP_REQUEST_SAVEDATA_DOWNLOAD_FINISH
                    state.tucked_in = false;
                    state.pokemon.clear();
                    state.items.clear();
                    state.cgear_skin_id = 0;
                    state.pokedex_skin_id = 0;
                    state.musical_id = 0;
                    state.updated_ms = worker::Date::now().as_millis();
                    let _ = self.state.storage().put(&user_key, &state).await;
                    resp.truncate(0x90);
                }
                _ => {
                    resp.truncate(0x90);
                }
            }
            return Response::from_json(&serde_json::json!({
                "ok": true,
                "httpStatus": 200,
                "dataB64": b64_encode(&resp)
            }));
        }
        if path == "/api/v1/dpw/gts" && method == Method::Post {
            let body: DpwGtsReq = req.json().await?;
            let grp = game_group(if body.game.is_empty() { "boundless-b2" } else { &body.game }).to_string();
            let payload = hex_decode_bytes(&body.payload_hex).unwrap_or_default();

            let resp_hex: String = match body.page.as_str() {
                "/web/worldexchange/info.asp"
                | "/web/battletower/info.asp"
                | "/web/worldexchange/post_finish.asp"
                | "/web/worldexchange/exchange_finish.asp" => "0100".to_string(),
                "/web/common/setProfile.asp" => "0000000000000000".to_string(),
                "/web/worldexchange/post.asp" => {
                    if payload.len() < DPW_TR_DATA_SIZE {
                        "0300".to_string()
                    } else {
                        let mut slots = self.load_dpw_gts().await?;
                        if slots.iter().any(|s| s.game_group == grp && s.pid == body.pid) {
                            "0200".to_string()
                        } else {
                            let mut rec = payload[..DPW_TR_DATA_SIZE].to_vec();
                            rec[0x108..0x10C].copy_from_slice(&body.pid.to_le_bytes());
                            rec[0x123] = 0;
                            let species = i16::from_le_bytes([rec[0xEC], rec[0xED]]);
                            let gender = rec[0xEE] as i8;
                            let level = rec[0xEF] as i8;
                            let country = rec[0x120];
                            slots.push(DpwGtsSlot {
                                game_group: grp,
                                pid: body.pid,
                                species,
                                gender,
                                level,
                                country,
                                is_trade: false,
                                posted_ms: worker::Date::now().as_millis(),
                                data_hex: hex_encode_bytes(&rec),
                            });
                            self.save_dpw_gts(&slots).await?;
                            "0100".to_string()
                        }
                    }
                }
                "/web/worldexchange/get.asp" => {
                    let slots = self.load_dpw_gts().await?;
                    if let Some(s) = slots.iter().find(|s| s.game_group == grp && s.pid == body.pid) {
                        s.data_hex.clone()
                    } else {
                        "0500".to_string()
                    }
                }
                "/web/worldexchange/result.asp" => {
                    let slots = self.load_dpw_gts().await?;
                    if let Some(s) = slots.iter().find(|s| s.game_group == grp && s.pid == body.pid) {
                        if s.is_trade {
                            s.data_hex.clone()
                        } else {
                            "0400".to_string()
                        }
                    } else {
                        "0500".to_string()
                    }
                }
                "/web/worldexchange/return.asp" => {
                    let mut slots = self.load_dpw_gts().await?;
                    if let Some(pos) = slots.iter().position(|s| s.game_group == grp && s.pid == body.pid) {
                        if slots[pos].is_trade {
                            "0500".to_string()
                        } else {
                            slots.remove(pos);
                            self.save_dpw_gts(&slots).await?;
                            "0100".to_string()
                        }
                    } else {
                        "0300".to_string()
                    }
                }
                "/web/worldexchange/delete.asp" => {
                    let mut slots = self.load_dpw_gts().await?;
                    let before = slots.len();
                    slots.retain(|s| !(s.game_group == grp && s.pid == body.pid));
                    if slots.len() != before {
                        self.save_dpw_gts(&slots).await?;
                    }
                    "0100".to_string()
                }
                "/web/worldexchange/search.asp" => {
                    if payload.len() < 7 {
                        "0100".to_string()
                    } else {
                        let species = i16::from_le_bytes([payload[0], payload[1]]);
                        let gender = payload[2] as i8;
                        let min_lv = payload[3] as i8;
                        let max_lv = payload[4] as i8;
                        let max_num = (payload[6] as usize).clamp(1, 7);
                        let country = if payload.len() >= 8 { payload[7] } else { 0 };
                        let slots = self.load_dpw_gts().await?;
                        let mut out = String::from("0100");
                        let mut count = 0usize;
                        for s in slots.iter().rev() {
                            if count >= max_num {
                                break;
                            }
                            if s.game_group != grp || s.is_trade || s.pid == body.pid {
                                continue;
                            }
                            if species != 0 && s.species != species {
                                continue;
                            }
                            if gender != 0 && s.gender != gender {
                                continue;
                            }
                            if min_lv != 0 && s.level < min_lv {
                                continue;
                            }
                            if max_lv != 0 && s.level > max_lv {
                                continue;
                            }
                            if country != 0 && s.country != country {
                                continue;
                            }
                            out.push_str(&s.data_hex);
                            count += 1;
                        }
                        out
                    }
                }
                "/web/worldexchange/exchange.asp" => {
                    if payload.len() < DPW_TR_DATA_SIZE + 4 {
                        "0200".to_string()
                    } else {
                        let target_pid = i32::from_le_bytes([
                            payload[0x128],
                            payload[0x129],
                            payload[0x12A],
                            payload[0x12B],
                        ]);
                        let mut slots = self.load_dpw_gts().await?;
                        if let Some(slot) = slots
                            .iter_mut()
                            .find(|s| s.game_group == grp && s.pid == target_pid && !s.is_trade)
                        {
                            let target_hex = slot.data_hex.clone();
                            let mut incoming = payload[..DPW_TR_DATA_SIZE].to_vec();
                            incoming[0x108..0x10C].copy_from_slice(&body.pid.to_le_bytes());
                            incoming[0x123] = 1;
                            slot.is_trade = true;
                            slot.data_hex = hex_encode_bytes(&incoming);
                            self.save_dpw_gts(&slots).await?;
                            target_hex
                        } else {
                            "0200".to_string()
                        }
                    }
                }
                "/web/battletower/roomnum.asp" => "0a00".to_string(),
                "/web/battletower/upload.asp" => {
                    if payload.len() < DPW_BT_PLAYER_SIZE + 3 {
                        "0200".to_string()
                    } else {
                        let rank = payload[DPW_BT_PLAYER_SIZE];
                        let room = payload[DPW_BT_PLAYER_SIZE + 1];
                        let wins = payload[DPW_BT_PLAYER_SIZE + 2];
                        let team_hex = hex_encode_bytes(&payload[..DPW_BT_PLAYER_SIZE]);
                        let mut list = self.load_dpw_bt().await?;
                        list.retain(|e| !(e.game_group == grp && e.pid == body.pid && e.rank == rank && e.room == room));
                        list.push(DpwBtEntry {
                            game_group: grp,
                            pid: body.pid,
                            rank,
                            room,
                            wins,
                            created_ms: worker::Date::now().as_millis(),
                            team_hex,
                        });
                        if list.len() > 140 {
                            let drop = list.len() - 140;
                            list.drain(0..drop);
                        }
                        self.save_dpw_bt(&list).await?;
                        "0100".to_string()
                    }
                }
                "/web/battletower/download.asp" => {
                    let rank = payload.first().copied().unwrap_or(0);
                    let room = payload.get(1).copied().unwrap_or(0);
                    let list = self.load_dpw_bt().await?;
                    let mut out = vec![0u8; DPW_BT_ROOM_SIZE];
                    let mut picked: Vec<&DpwBtEntry> = list
                        .iter()
                        .rev()
                        .filter(|e| e.game_group == grp && e.rank == rank && e.room == room)
                        .take(7)
                        .collect();
                    if picked.len() < 7 {
                        for e in list.iter().rev() {
                            if picked.len() >= 7 {
                                break;
                            }
                            if e.game_group == grp && !picked.iter().any(|p| p.pid == e.pid && p.rank == e.rank && p.room == e.room) {
                                picked.push(e);
                            }
                        }
                    }
                    for slot in 0..7 {
                        let off = slot * DPW_BT_PLAYER_SIZE;
                        if let Some(entry) = picked.get(slot) {
                            if let Some(raw) = hex_decode_bytes(&entry.team_hex) {
                                if raw.len() == DPW_BT_PLAYER_SIZE {
                                    out[off..off + DPW_BT_PLAYER_SIZE].copy_from_slice(&raw);
                                    continue;
                                }
                            }
                        }
                        let fb = make_fallback_bt_player(slot);
                        out[off..off + DPW_BT_PLAYER_SIZE].copy_from_slice(&fb);
                    }
                    // Populate up to 30 room leaders from highest-win players
                    let leaders_base = 7 * DPW_BT_PLAYER_SIZE;
                    for (idx, entry) in picked.iter().take(30).enumerate() {
                        if let Some(raw) = hex_decode_bytes(&entry.team_hex) {
                            if raw.len() == DPW_BT_PLAYER_SIZE {
                                let loff = leaders_base + idx * DPW_BT_LEADER_SIZE;
                                out[loff..loff + 16].copy_from_slice(&raw[0..16]); // name
                                out[loff + 16..loff + 24].copy_from_slice(&raw[16..24]); // version/lang/country/local/id
                                out[loff + 24..loff + 32].copy_from_slice(&raw[40..48]); // leaderMessage
                                out[loff + 32] = raw[0x34]; // gender
                            }
                        }
                    }
                    hex_encode_bytes(&out)
                }
                _ => "0100".to_string(),
            };

            return Response::from_json(&serde_json::json!({ "ok": true, "dataHex": resp_hex }));
        }

        /* ---- Web GTS Browser (read-only decoded view of native 296-byte GTS slots) ---- */
        if path == "/api/v1/dpw/gts/listings" && method == Method::Get {
            let game = query_param(&url, "game").unwrap_or_else(|| "boundless-b2".to_string());
            let grp = game_group(&game);
            let filter_sp = query_param(&url, "species").and_then(|s| s.parse::<i16>().ok()).unwrap_or(0);
            let filter_want = query_param(&url, "wantSpecies").and_then(|s| s.parse::<i16>().ok()).unwrap_or(0);
            let filter_pid = query_param(&url, "pid").and_then(|s| s.parse::<i32>().ok());
            let open_only = query_param(&url, "openOnly").as_deref() == Some("1")
                || query_param(&url, "openOnly").as_deref() == Some("true");
            let slots = self.load_dpw_gts().await?;
            let listings: Vec<serde_json::Value> = slots
                .iter()
                .rev()
                .filter_map(|s| {
                    if s.game_group != grp {
                        return None;
                    }
                    if filter_sp != 0 && s.species != filter_sp {
                        return None;
                    }
                    if filter_pid.is_some() && filter_pid != Some(s.pid) {
                        return None;
                    }
                    if open_only && s.is_trade {
                        return None;
                    }
                    let raw = hex_decode_bytes(&s.data_hex).unwrap_or_default();
                    let (want_sp, want_g, want_min, want_max) = if raw.len() >= 0xF6 {
                        (
                            i16::from_le_bytes([raw[0xF0], raw[0xF1]]),
                            raw[0xF2] as i8,
                            raw[0xF3] as i8,
                            raw[0xF4] as i8,
                        )
                    } else {
                        (0, 0, 0, 0)
                    };
                    if filter_want != 0 && want_sp != filter_want {
                        return None;
                    }
                    let (form, shiny, held_item, ot_tid, ability) = decode_gen5_boxpkm_summary(&raw);
                    let trainer_name = if raw.len() >= 0x120 {
                        decode_gen5_utf16(&raw[0x110..0x120])
                    } else {
                        String::new()
                    };
                    let subregion = raw.get(0x121).copied().unwrap_or(0);
                    let trainer_gender = raw.get(0x122).copied().unwrap_or(0);
                    let version = raw.get(0x124).copied().unwrap_or(0);
                    let language = raw.get(0x125).copied().unwrap_or(0);
                    Some(serde_json::json!({
                        "pid": s.pid,
                        "species": s.species,
                        "form": form,
                        "gender": s.gender,
                        "level": s.level,
                        "shiny": shiny,
                        "heldItem": held_item,
                        "ability": ability,
                        "otTid": ot_tid,
                        "trainerName": trainer_name,
                        "trainerGender": trainer_gender,
                        "wantSpecies": want_sp,
                        "wantGender": want_g,
                        "wantMinLv": want_min,
                        "wantMaxLv": want_max,
                        "country": s.country,
                        "subregion": subregion,
                        "version": version,
                        "language": language,
                        "isTrade": s.is_trade,
                        "postedMs": s.posted_ms
                    }))
                })
                .collect();
            return Response::from_json(&serde_json::json!({
                "ok": true,
                "gameGroup": grp,
                "count": listings.len(),
                "listings": listings
            }));
        }

        /* ---- Native Gen 5 Global Data Server (GDS: Battle Videos & Musical Photos) ---- */
        if path == "/api/v1/gds" && method == Method::Post {
            let body: GdsReq = req.json().await?;
            let grp = game_group(if body.game.is_empty() { "boundless-b2" } else { &body.game }).to_string();
            let payload = if !body.payload_b64.is_empty() {
                b64_decode(&body.payload_b64).unwrap_or_default()
            } else {
                hex_decode_bytes(&body.payload_hex).unwrap_or_default()
            };

            let mut resp: Vec<u8> = Vec::new();
            resp.extend_from_slice(&body.req_code.to_le_bytes());
            resp.extend_from_slice(&0u16.to_le_bytes()); // Result = 0 (success)

            match body.req_code {
                21000 => {
                    // POKE_NET_GDS_REQCODE_MUSICALSHOT_REGIST
                    if payload.len() < GDS_MUSICAL_SEND_SIZE {
                        resp[2..4].copy_from_slice(&1u16.to_le_bytes());
                    } else {
                        let seq = self.next_seq("gds_code_seq").await? as u64;
                        let code: u64 = 10_0000_0000_00u64 + seq;
                        let species = u16::from_le_bytes([payload[0x84], payload[0x85]]);
                        let mut list = self.load_musicals().await?;
                        let blob_b64 = b64_encode(&payload[..GDS_MUSICAL_SEND_SIZE]);
                        self.state.storage().put(&format!("gds_musical:{code}"), &blob_b64).await?;
                        list.push(GdsMusicalEntry {
                            game_group: grp,
                            pid: body.pid,
                            code,
                            species,
                            data_b64: String::new(),
                            created_ms: worker::Date::now().as_millis(),
                        });
                        if list.len() > 60 {
                            let drop_n = list.len() - 60;
                            for old in list.drain(0..drop_n) {
                                let _ = self.state.storage().delete(&format!("gds_musical:{}", old.code)).await;
                            }
                        }
                        self.save_musicals(&list).await?;
                        resp.extend_from_slice(&code.to_le_bytes());
                    }
                }
                21001 => {
                    // POKE_NET_GDS_REQCODE_MUSICALSHOT_GET
                    let want_sp = if payload.len() >= 12 {
                        i64::from_le_bytes(payload[4..12].try_into().unwrap_or([0; 8])) as u16
                    } else {
                        0
                    };
                    let list = self.load_musicals().await?;
                    let hits: Vec<GdsMusicalEntry> = list
                        .into_iter()
                        .rev()
                        .filter(|m| m.game_group == grp && (want_sp == 0 || m.species == want_sp))
                        .take(5)
                        .collect();
                    resp.extend_from_slice(&(hits.len() as i32).to_le_bytes());
                    resp.extend_from_slice(&0u32.to_le_bytes()); // ARM 8-byte alignment pad
                    for m in hits {
                        resp.extend_from_slice(&m.pid.to_le_bytes());
                        resp.extend_from_slice(&0u32.to_le_bytes());
                        resp.extend_from_slice(&m.code.to_le_bytes());
                        let blob_b64 = if !m.data_b64.is_empty() {
                            m.data_b64
                        } else {
                            self.state
                                .storage()
                                .get::<String>(&format!("gds_musical:{}", m.code))
                                .await
                                .ok()
                                .flatten()
                                .unwrap_or_default()
                        };
                        let mut raw = b64_decode(&blob_b64).unwrap_or_default();
                        raw.resize(GDS_MUSICAL_SEND_SIZE, 0);
                        resp.extend_from_slice(&raw);
                    }
                }
                22000 => {
                    // POKE_NET_GDS_REQCODE_BATTLEDATA_REGIST
                    if payload.len() < GDS_VIDEO_OUTLINE_SIZE + 0x104 {
                        resp[2..4].copy_from_slice(&1u16.to_le_bytes());
                    } else {
                        let seq = self.next_seq("gds_code_seq").await? as u64;
                        let code: u64 = 50_0000_0000_00u64 + seq;
                        // Request is BattleRecVideo followed by s32 SignSize + u8 Sign[0x100]
                        let video_len = payload.len() - 0x104;
                        let mut video = payload[..video_len].to_vec();
                        // Stamp server-assigned dataNumber into BattleRecHeader (offset 0x80 + 0x38 = 0xB8)
                        if video.len() >= GDS_VIDEO_OUTLINE_SIZE {
                            video[0xB8..0xC0].copy_from_slice(&code.to_le_bytes());
                        }
                        let mut species = Vec::new();
                        for i in 0..12 {
                            let sp = u16::from_le_bytes([video[0x80 + i * 2], video[0x80 + i * 2 + 1]]);
                            if sp != 0 {
                                species.push(sp);
                            }
                        }
                        let mode = u16::from_le_bytes([video[0x80 + 38], video[0x80 + 39]]);
                        let country = video[0x17];
                        let area = video[0x18];
                        let video_b64 = b64_encode(&video);
                        self.state.storage().put(&format!("gds_video:{code}"), &video_b64).await?;
                        let mut list = self.load_videos().await?;
                        list.push(GdsVideoEntry {
                            game_group: grp,
                            pid: body.pid,
                            code,
                            favorites: 0,
                            mode,
                            country,
                            area,
                            species,
                            outline_b64: b64_encode(&video[..GDS_VIDEO_OUTLINE_SIZE]),
                            video_b64: String::new(),
                            created_ms: worker::Date::now().as_millis(),
                        });
                        if list.len() > 80 {
                            let drop_n = list.len() - 80;
                            for old in list.drain(0..drop_n) {
                                let _ = self.state.storage().delete(&format!("gds_video:{}", old.code)).await;
                            }
                        }
                        self.save_videos(&list).await?;
                        resp.extend_from_slice(&code.to_le_bytes());
                    }
                }
                22001 => {
                    // POKE_NET_GDS_REQCODE_BATTLEDATA_SEARCH
                    let search_type = if payload.len() >= 2 {
                        u16::from_le_bytes([payload[0], payload[1]])
                    } else {
                        1
                    };
                    let (want_sp, want_mode, want_mask, want_country, want_area) = if payload.len() >= 12 {
                        (
                            u16::from_le_bytes([payload[4], payload[5]]),
                            u16::from_le_bytes([payload[6], payload[7]]),
                            u16::from_le_bytes([payload[8], payload[9]]),
                            payload[10],
                            payload[11],
                        )
                    } else {
                        (0, 0, 0, 0xFF, 0xFF)
                    };
                    let mut list = self.load_videos().await?;
                    let mut hits: Vec<GdsVideoEntry> = list
                        .drain(..)
                        .filter(|v| {
                            if v.game_group != grp {
                                return false;
                            }
                            if search_type == 0 {
                                if want_sp != 0 && !v.species.contains(&want_sp) {
                                    return false;
                                }
                                if want_mask != 0 && (v.mode & want_mask) != (want_mode & want_mask) {
                                    return false;
                                }
                                if want_country != 0xFF && v.country != want_country {
                                    return false;
                                }
                                if want_area != 0xFF && v.area != want_area {
                                    return false;
                                }
                            }
                            true
                        })
                        .collect();
                    if search_type == 2 {
                        hits.sort_by(|a, b| b.favorites.cmp(&a.favorites).then(b.code.cmp(&a.code)));
                    } else {
                        hits.reverse();
                    }
                    hits.truncate(30);
                    resp.extend_from_slice(&(hits.len() as i32).to_le_bytes());
                    resp.extend_from_slice(&0u32.to_le_bytes());
                    for v in hits {
                        resp.extend_from_slice(&v.pid.to_le_bytes());
                        resp.extend_from_slice(&0u32.to_le_bytes());
                        resp.extend_from_slice(&v.code.to_le_bytes());
                        let mut outline = b64_decode(&v.outline_b64).unwrap_or_default();
                        outline.resize(GDS_VIDEO_OUTLINE_SIZE, 0);
                        resp.extend_from_slice(&outline);
                    }
                }
                22002 => {
                    // POKE_NET_GDS_REQCODE_BATTLEDATA_GET
                    let code = if payload.len() >= 8 {
                        u64::from_le_bytes(payload[0..8].try_into().unwrap_or([0; 8]))
                    } else {
                        0
                    };
                    let list = self.load_videos().await?;
                    if let Some(v) = list.iter().find(|v| v.code == code) {
                        resp.extend_from_slice(&v.pid.to_le_bytes());
                        resp.extend_from_slice(&0u32.to_le_bytes());
                        resp.extend_from_slice(&v.code.to_le_bytes());
                        let blob_b64 = if !v.video_b64.is_empty() {
                            v.video_b64.clone()
                        } else {
                            self.state
                                .storage()
                                .get::<String>(&format!("gds_video:{code}"))
                                .await
                                .ok()
                                .flatten()
                                .unwrap_or_default()
                        };
                        let raw = b64_decode(&blob_b64).unwrap_or_default();
                        resp.extend_from_slice(&raw);
                    } else {
                        resp[2..4].copy_from_slice(&2u16.to_le_bytes());
                    }
                }
                22003 => {
                    // POKE_NET_GDS_REQCODE_BATTLEDATA_FAVORITE
                    let code = if payload.len() >= 8 {
                        u64::from_le_bytes(payload[0..8].try_into().unwrap_or([0; 8]))
                    } else {
                        0
                    };
                    let mut list = self.load_videos().await?;
                    if let Some(v) = list.iter_mut().find(|v| v.code == code) {
                        v.favorites = v.favorites.saturating_add(1);
                        self.save_videos(&list).await?;
                    }
                }
                _ => {
                    resp[2..4].copy_from_slice(&1u16.to_le_bytes());
                }
            }
            return Response::from_json(&serde_json::json!({
                "ok": true,
                "dataB64": b64_encode(&resp)
            }));
        }

        if path == "/api/v1/gds/videos" && method == Method::Get {
            let game = query_param(&url, "game").unwrap_or_else(|| "boundless-b2".to_string());
            let grp = game_group(&game);
            let list = self.load_videos().await?;
            let out: Vec<serde_json::Value> = list
                .iter()
                .rev()
                .filter(|v| v.game_group == grp)
                .map(|v| {
                    serde_json::json!({
                        "code": v.code.to_string(),
                        "pid": v.pid,
                        "favorites": v.favorites,
                        "mode": v.mode,
                        "species": v.species,
                        "country": v.country
                    })
                })
                .collect();
            return Response::from_json(&serde_json::json!({ "gameGroup": grp, "videos": out }));
        }

        /* ---- Native PWT Download Tournaments ---- */
        if path == "/api/v1/pwt/pack" && method == Method::Get {
            let game = query_param(&url, "game").unwrap_or_else(|| "boundless-b2".to_string());
            let grp = game_group(&game);
            let key = format!("pwt_pack:{grp}");
            if let Some(b64) = self.state.storage().get::<String>(&key).await.ok().flatten() {
                return Response::from_json(&serde_json::json!({
                    "found": true,
                    "gameGroup": grp,
                    "dataB64": b64
                }));
            }
            return Response::from_json(&serde_json::json!({ "found": false, "gameGroup": grp }));
        }

        if path == "/api/v1/pwt" && method == Method::Post {
            if !self.is_admin_authorized(&req)? {
                return Response::error("Unauthorized", 401);
            }
            let body: PwtUploadReq = req.json().await?;
            let grp = game_group(if body.game.is_empty() { "boundless-b2" } else { &body.game });
            let Some(mut raw) = b64_decode(&body.pack_b64) else {
                return Response::error("Invalid base64", 400);
            };
            if raw.len() > PWT_FILE_SIZE || raw.is_empty() {
                return Response::error("Invalid PWT pack size", 400);
            }
            raw.resize(PWT_FILE_SIZE, 0);
            let crc = crc16_ccitt(&raw[..PWT_FILE_SIZE - 4]) as u32;
            raw[PWT_FILE_SIZE - 4..PWT_FILE_SIZE].copy_from_slice(&crc.to_le_bytes());
            let key = format!("pwt_pack:{grp}");
            self.state.storage().put(&key, b64_encode(&raw)).await?;
            return Response::from_json(&serde_json::json!({ "ok": true, "gameGroup": grp, "size": PWT_FILE_SIZE }));
        }

        /* ---- Join Avenue Daily Visitor Exchange ---- */
        if path == "/api/v1/avenue/publish" && method == Method::Post {
            let body: AvenuePublishReq = req.json().await?;
            let grp = game_group(if body.game.is_empty() { "boundless-b2" } else { &body.game }).to_string();
            let Some(raw) = b64_decode(&body.visitor_b64) else {
                return Response::error("Invalid visitor base64", 400);
            };
            if raw.len() < 32 || raw.len() > 1024 {
                return Response::error("Invalid visitor size", 400);
            }
            let seq = self.next_seq("avenue_seq").await?;
            let mut list = self.load_avenue().await?;
            list.retain(|v| !(v.game_group == grp && v.trainer_id == body.trainer_id));
            list.push(AvenueVisitorEntry {
                game_group: grp,
                trainer_id: body.trainer_id,
                name: body.name.chars().take(16).collect(),
                visitor_b64: body.visitor_b64,
                updated_seq: seq,
                created_ms: worker::Date::now().as_millis(),
            });
            if list.len() > 64 {
                let drop = list.len() - 64;
                list.drain(0..drop);
            }
            self.save_avenue(&list).await?;
            return Response::from_json(&serde_json::json!({ "ok": true, "seq": seq }));
        }

        if path == "/api/v1/avenue/visitors" && method == Method::Get {
            let game = query_param(&url, "game").unwrap_or_else(|| "boundless-b2".to_string());
            let grp = game_group(&game);
            let exclude_tid = query_param(&url, "exclude").and_then(|s| s.parse::<u32>().ok()).unwrap_or(0);
            let limit = query_param(&url, "limit")
                .and_then(|s| s.parse::<usize>().ok())
                .unwrap_or(4)
                .min(8);
            let list = self.load_avenue().await?;
            let visitors: Vec<serde_json::Value> = list
                .iter()
                .rev()
                .filter(|v| v.game_group == grp && (exclude_tid == 0 || v.trainer_id != exclude_tid))
                .take(limit)
                .map(|v| {
                    serde_json::json!({
                        "trainerId": v.trainer_id,
                        "name": v.name,
                        "visitorB64": v.visitor_b64
                    })
                })
                .collect();
            return Response::from_json(&serde_json::json!({
                "gameGroup": grp,
                "count": visitors.len(),
                "visitors": visitors
            }));
        }

        /* ---- Shareable Strategy Guide Profile ---- */
        /* ---- Shareable Trainer Profiles & Community Leaderboards ---- */
        if (path == "/api/v1/leaderboards" || path == "/api/v1/profiles") && method == Method::Get {
            let game = query_param(&url, "game").unwrap_or_else(|| "boundless-b2".to_string());
            let grp = if game == "all" { "all" } else { game_group(&game) };
            let sort = query_param(&url, "sort").unwrap_or_else(|| "dexCaught".to_string());
            let limit = query_param(&url, "limit")
                .and_then(|s| s.parse::<usize>().ok())
                .unwrap_or(50)
                .clamp(1, 200);
            let mut entries: Vec<LeaderboardEntry> = self
                .load_profile_index()
                .await?
                .into_iter()
                .filter(|e| grp == "all" || e.game_group == grp)
                .collect();
            match sort.as_str() {
                "shinies" => entries.sort_by(|a, b| b.shinies.cmp(&a.shinies).then(b.dex_caught.cmp(&a.dex_caught))),
                "altForms" => entries.sort_by(|a, b| b.alt_forms.cmp(&a.alt_forms).then(b.dex_caught.cmp(&a.dex_caught))),
                "badges" => entries.sort_by(|a, b| b.badges.cmp(&a.badges).then(b.dex_caught.cmp(&a.dex_caught))),
                "dexSeen" => entries.sort_by(|a, b| b.dex_seen.cmp(&a.dex_seen).then(b.dex_caught.cmp(&a.dex_caught))),
                "legendaries" => entries.sort_by(|a, b| b.legendaries.cmp(&a.legendaries).then(b.dex_caught.cmp(&a.dex_caught))),
                "trainers" => entries.sort_by(|a, b| b.trainers_defeated.cmp(&a.trainers_defeated).then(b.dex_caught.cmp(&a.dex_caught))),
                "items" => entries.sort_by(|a, b| b.items_collected.cmp(&a.items_collected).then(b.dex_caught.cmp(&a.dex_caught))),
                "zones" => entries.sort_by(|a, b| b.zones_completed.cmp(&a.zones_completed).then(b.dex_caught.cmp(&a.dex_caught))),
                "playTime" => entries.sort_by(|a, b| b.play_time_seconds.cmp(&a.play_time_seconds)),
                "recent" => entries.sort_by(|a, b| b.updated_ms.cmp(&a.updated_ms).then(b.updated_seq.cmp(&a.updated_seq))),
                _ => entries.sort_by(|a, b| b.dex_caught.cmp(&a.dex_caught).then(b.badges.cmp(&a.badges)).then(b.shinies.cmp(&a.shinies))),
            }
            let total = entries.len();
            let ranked: Vec<serde_json::Value> = entries
                .into_iter()
                .take(limit)
                .enumerate()
                .map(|(idx, e)| {
                    let mut v = serde_json::to_value(&e).unwrap_or_else(|_| serde_json::json!({}));
                    if let Some(m) = v.as_object_mut() {
                        m.insert("rank".to_string(), serde_json::Value::from((idx + 1) as u32));
                    }
                    v
                })
                .collect();
            return Response::from_json(&serde_json::json!({
                "ok": true,
                "gameGroup": grp,
                "sort": sort,
                "total": total,
                "nowMs": worker::Date::now().as_millis(),
                "entries": ranked
            }));
        }

        if path == "/api/v1/profile/publish" && method == Method::Post {
            let hdr_tok = req.headers().get("X-Profile-Token")?.unwrap_or_default();
            let body: ProfilePublishReq = req.json().await?;
            let raw_json = serde_json::to_string(&body.profile).unwrap_or_default();
            if raw_json.len() > 96 * 1024 {
                return Response::error("Profile too large", 413);
            }
            let id = sanitize_slug(&body.id).unwrap_or_else(|| generate_slug(8).unwrap_or_else(|_| "UNOVA001".to_string()));
            let req_tok = if !hdr_tok.is_empty() { hdr_tok } else { body.token.clone() };
            let existing = self
                .state
                .storage()
                .get::<StoredProfile>(&format!("profile:{id}"))
                .await
                .ok()
                .flatten();
            if let Some(ref prev) = existing {
                if !prev.edit_token.is_empty() && req_tok != prev.edit_token {
                    return Response::error("Unauthorized profile token", 401);
                }
            }
            let edit_token = if let Some(ref prev) = existing {
                if !prev.edit_token.is_empty() {
                    prev.edit_token.clone()
                } else if !req_tok.is_empty() {
                    req_tok.chars().take(64).collect()
                } else {
                    generate_slug(16).unwrap_or_else(|_| "PTOK000000000001".to_string())
                }
            } else if !req_tok.is_empty() {
                req_tok.chars().take(64).collect()
            } else {
                generate_slug(16).unwrap_or_else(|_| "PTOK000000000001".to_string())
            };
            let seq = self.next_seq("profile_seq").await?;
            let now_ms = worker::Date::now().as_millis();
            let game = if body.game.is_empty() { "boundless-b2".to_string() } else { body.game };
            let stored = StoredProfile {
                id: id.clone(),
                game: game.clone(),
                updated_seq: seq,
                updated_ms: now_ms,
                public: body.public,
                edit_token: edit_token.clone(),
                profile: body.profile.clone(),
            };
            self.state.storage().put(&format!("profile:{id}"), &stored).await?;

            let mut idx = self.load_profile_index().await?;
            idx.retain(|e| e.id != id);
            if body.public {
                idx.push(extract_leaderboard_entry(&id, &game, seq, now_ms, &body.profile));
                if idx.len() > 250 {
                    idx.sort_by(|a, b| b.updated_ms.cmp(&a.updated_ms));
                    idx.truncate(250);
                }
            }
            self.save_profile_index(&idx).await?;

            return Response::from_json(&serde_json::json!({
                "ok": true,
                "id": id,
                "token": edit_token,
                "public": body.public,
                "url": format!("/api/v1/profile/{id}"),
                "updatedSeq": seq,
                "updatedMs": now_ms
            }));
        }

        if let Some(raw_id) = path.strip_prefix("/api/v1/profile/") {
            if method == Method::Get {
                let Some(id) = sanitize_slug(raw_id) else {
                    return Response::error("Invalid profile id", 400);
                };
                if let Some(stored) = self.state.storage().get::<StoredProfile>(&format!("profile:{id}")).await.ok().flatten() {
                    return Response::from_json(&serde_json::json!({
                        "ok": true,
                        "id": stored.id,
                        "game": stored.game,
                        "public": stored.public,
                        "updatedSeq": stored.updated_seq,
                        "updatedMs": stored.updated_ms,
                        "profile": stored.profile
                    }));
                }
                return Response::error("Profile not found", 404);
            }
            if method == Method::Delete {
                let Some(id) = sanitize_slug(raw_id) else {
                    return Response::error("Invalid profile id", 400);
                };
                let Some(stored) = self.state.storage().get::<StoredProfile>(&format!("profile:{id}")).await.ok().flatten() else {
                    return Response::error("Profile not found", 404);
                };
                let got_tok = req
                    .headers()
                    .get("X-Profile-Token")?
                    .or_else(|| query_param(&url, "token"))
                    .unwrap_or_default();
                if !stored.edit_token.is_empty() && got_tok != stored.edit_token {
                    return Response::error("Unauthorized profile token", 401);
                }
                let _ = self.state.storage().delete(&format!("profile:{id}")).await;
                let mut idx = self.load_profile_index().await?;
                idx.retain(|e| e.id != id);
                self.save_profile_index(&idx).await?;
                return Response::from_json(&serde_json::json!({ "ok": true, "deleted": true, "id": id }));
            }
        }

        /* ---- Cloud Save Backups (1 MiB Boundless-ready, /backups & /cloudsaves aliases) ---- */
        if (path == "/api/v1/backups" || path == "/api/v1/cloudsaves") && method == Method::Get {
            let got_tok = req
                .headers()
                .get("X-Backup-Token")?
                .or_else(|| query_param(&url, "token"))
                .unwrap_or_default();
            if got_tok.is_empty() {
                return Response::error("Missing X-Backup-Token or token query param", 401);
            }
            let filter_game = query_param(&url, "game").unwrap_or_default();
            let filter_grp = if filter_game.is_empty() || filter_game == "all" {
                None
            } else {
                Some(game_group(&filter_game))
            };
            let idx = self.load_backup_index().await?;
            let saves: Vec<serde_json::Value> = idx
                .into_iter()
                .rev()
                .filter(|b| {
                    b.token == got_tok
                        && filter_grp.map(|g| game_group(&b.game) == g).unwrap_or(true)
                })
                .map(|b| {
                    serde_json::json!({
                        "id": b.id,
                        "game": b.game,
                        "label": b.label,
                        "size": b.size,
                        "seq": b.seq,
                        "updatedMs": b.updated_ms,
                        "meta": b.meta
                    })
                })
                .collect();
            return Response::from_json(&serde_json::json!({
                "ok": true,
                "count": saves.len(),
                "backups": saves
            }));
        }

        if (path == "/api/v1/backups/upload" || path == "/api/v1/cloudsaves" || path == "/api/v1/cloudsaves/upload")
            && method == Method::Post
        {
            let hdr_tok = req.headers().get("X-Backup-Token")?.unwrap_or_default();
            let body: BackupUploadReq = req.json().await?;
            let Some(raw) = b64_decode(&body.data_b64) else {
                return Response::error("Invalid backup base64", 400);
            };
            if raw.is_empty() || raw.len() > MAX_CLOUD_SAVE_BYTES {
                return Response::error("Backup size out of bounds (max 1024 KiB)", 413);
            }
            let id = sanitize_slug(&body.id).unwrap_or_else(|| generate_slug(10).unwrap_or_else(|_| "SAVE000001".to_string()));
            let req_tok = if !hdr_tok.is_empty() { hdr_tok } else { body.token.clone() };
            let existing = self
                .state
                .storage()
                .get::<StoredBackup>(&format!("backup:{id}"))
                .await
                .ok()
                .flatten();
            if let Some(ref prev) = existing {
                if !prev.token.is_empty() && req_tok != prev.token {
                    return Response::error("Unauthorized backup token", 401);
                }
                if prev.chunk_count > 0 {
                    let _ = self.delete_backup_chunks(&id, prev.chunk_count).await;
                }
            }
            let token = if !req_tok.is_empty() {
                req_tok.chars().take(64).collect()
            } else {
                generate_slug(16).unwrap_or_else(|_| "TOKEN00000000001".to_string())
            };
            let seq = self.next_seq("backup_seq").await?;
            let now_ms = worker::Date::now().as_millis();
            let game = if body.game.is_empty() { "boundless-b2".to_string() } else { body.game };
            let label: String = body.label.chars().take(48).collect();
            let chunk_count = self.store_backup_chunks(&id, &body.data_b64).await?;
            let stored = StoredBackup {
                id: id.clone(),
                game: game.clone(),
                label: label.clone(),
                token: token.clone(),
                size: raw.len(),
                seq,
                updated_ms: now_ms,
                meta: body.meta.clone(),
                chunk_count,
                data_b64: String::new(),
            };
            self.state.storage().put(&format!("backup:{id}"), &stored).await?;

            let mut idx = self.load_backup_index().await?;
            idx.retain(|b| b.id != id);
            idx.push(BackupIndexEntry {
                id: id.clone(),
                game: game.clone(),
                label: label.clone(),
                token: token.clone(),
                size: raw.len(),
                seq,
                updated_ms: now_ms,
                meta: body.meta.clone(),
            });
            self.save_backup_index(&idx).await?;

            return Response::from_json(&serde_json::json!({
                "ok": true,
                "id": id,
                "token": token,
                "game": game,
                "label": label,
                "size": raw.len(),
                "seq": seq,
                "updatedMs": now_ms,
                "meta": body.meta
            }));
        }

        if let Some(raw_id) = path
            .strip_prefix("/api/v1/backups/")
            .or_else(|| path.strip_prefix("/api/v1/cloudsaves/"))
        {
            if method == Method::Get {
                let Some(id) = sanitize_slug(raw_id) else {
                    return Response::error("Invalid backup id", 400);
                };
                let Some(stored) = self.state.storage().get::<StoredBackup>(&format!("backup:{id}")).await.ok().flatten() else {
                    return Response::error("Backup not found", 404);
                };
                let got_tok = req
                    .headers()
                    .get("X-Backup-Token")?
                    .or_else(|| query_param(&url, "token"))
                    .unwrap_or_default();
                if !stored.token.is_empty() && got_tok != stored.token {
                    return Response::error("Unauthorized backup token", 401);
                }
                let data_b64 = self.load_backup_data(&stored).await?;
                return Response::from_json(&serde_json::json!({
                    "ok": true,
                    "id": stored.id,
                    "game": stored.game,
                    "label": stored.label,
                    "size": stored.size,
                    "seq": stored.seq,
                    "updatedMs": stored.updated_ms,
                    "meta": stored.meta,
                    "dataB64": data_b64
                }));
            }
            if method == Method::Delete {
                let Some(id) = sanitize_slug(raw_id) else {
                    return Response::error("Invalid backup id", 400);
                };
                let Some(stored) = self.state.storage().get::<StoredBackup>(&format!("backup:{id}")).await.ok().flatten() else {
                    return Response::error("Backup not found", 404);
                };
                let got_tok = req
                    .headers()
                    .get("X-Backup-Token")?
                    .or_else(|| query_param(&url, "token"))
                    .unwrap_or_default();
                if !stored.token.is_empty() && got_tok != stored.token {
                    return Response::error("Unauthorized backup token", 401);
                }
                if stored.chunk_count > 0 {
                    let _ = self.delete_backup_chunks(&id, stored.chunk_count).await;
                }
                let _ = self.state.storage().delete(&format!("backup:{id}")).await;
                let mut idx = self.load_backup_index().await?;
                idx.retain(|b| b.id != id);
                self.save_backup_index(&idx).await?;
                return Response::from_json(&serde_json::json!({
                    "ok": true,
                    "deleted": true,
                    "id": id
                }));
            }
        }

        /* ---- GTS (Global Trade Station) ---- */
        if path == "/api/v1/gts/search" && method == Method::Get {
            let game = query_param(&url, "game").unwrap_or_else(|| "boundless-b2".to_string());
            let grp = game_group(&game);
            let filter_sp = query_param(&url, "species").and_then(|s| s.parse::<u16>().ok()).unwrap_or(0);
            let exclude_dep = query_param(&url, "exclude").unwrap_or_default();
            let limit = query_param(&url, "limit")
                .and_then(|s| s.parse::<usize>().ok())
                .unwrap_or(12)
                .min(24);
            let list = self.load_gts().await?;
            let hits: Vec<serde_json::Value> = list
                .into_iter()
                .filter(|x| {
                    x.status == "open"
                        && x.game_group == grp
                        && (filter_sp == 0 || x.species == filter_sp)
                        && (exclude_dep.is_empty() || x.depositor != exclude_dep)
                })
                .rev()
                .take(limit)
                .map(|x| {
                    serde_json::json!({
                        "id": x.id,
                        "trainerName": x.trainer_name,
                        "species": x.species,
                        "form": x.form,
                        "level": x.level,
                        "gender": x.gender,
                        "shiny": x.shiny,
                        "wantSpecies": x.want_species,
                        "wantMinLv": x.want_min_lv,
                        "wantMaxLv": x.want_max_lv,
                        "wantGender": x.want_gender
                    })
                })
                .collect();
            return Response::from_json(&serde_json::json!({ "listings": hits }));
        }

        if path == "/api/v1/gts/deposit" && method == Method::Post {
            let body: GtsDepositReq = req.json().await?;
            if !is_valid_pkm_hex(&body.pkm_hex) || body.species == 0 || body.want_species == 0 {
                return Response::error("Invalid deposit payload", 400);
            }
            let grp = game_group(&body.game).to_string();
            let mut list = self.load_gts().await?;
            if list.iter().any(|x| x.depositor == body.depositor && x.status == "open") {
                return Response::error("Already have an open GTS listing", 409);
            }
            let id = self.next_seq("gts_seq").await?;
            list.push(GtsListing {
                id,
                game_group: grp,
                depositor: body.depositor,
                trainer_name: body.trainer_name.chars().take(16).collect(),
                species: body.species,
                form: body.form,
                level: body.level,
                gender: body.gender,
                shiny: body.shiny,
                want_species: body.want_species,
                want_min_lv: body.want_min_lv,
                want_max_lv: body.want_max_lv,
                want_gender: body.want_gender,
                pkm_hex: body.pkm_hex,
                status: "open".to_string(),
                traded_pkm_hex: String::new(),
                trader_name: String::new(),
            });
            self.save_gts(&list).await?;
            return Response::from_json(&serde_json::json!({ "ok": true, "listingId": id }));
        }

        if path == "/api/v1/gts/trade" && method == Method::Post {
            let body: GtsTradeReq = req.json().await?;
            if !is_valid_pkm_hex(&body.pkm_hex) {
                return Response::error("Invalid pkmHex", 400);
            }
            let mut list = self.load_gts().await?;
            let Some(item) = list.iter_mut().find(|x| x.id == body.listing_id && x.status == "open") else {
                return Response::error("Listing unavailable", 404);
            };
            if item.want_species != body.species {
                return Response::error("Species does not match request", 400);
            }
            if body.level < item.want_min_lv || (item.want_max_lv > 0 && body.level > item.want_max_lv) {
                return Response::error("Level does not match request", 400);
            }
            if item.want_gender != 0 && ((item.want_gender == 1 && body.gender != 0) || (item.want_gender == 2 && body.gender != 1)) {
                return Response::error("Gender does not match request", 400);
            }
            let received = item.pkm_hex.clone();
            let orig_trainer = item.trainer_name.clone();
            item.status = "traded".to_string();
            item.traded_pkm_hex = body.pkm_hex;
            item.trader_name = body.trainer_name.chars().take(16).collect();
            self.save_gts(&list).await?;
            return Response::from_json(&serde_json::json!({
                "ok": true,
                "receivedPkmHex": received,
                "traderName": orig_trainer
            }));
        }

        if path == "/api/v1/gts/check" && method == Method::Post {
            let body: GtsOwnerReq = req.json().await?;
            let mut list = self.load_gts().await?;
            if let Some(idx) = list.iter().position(|x| {
                x.depositor == body.depositor && (body.listing_id == 0 || x.id == body.listing_id)
            }) {
                if list[idx].status == "traded" {
                    let entry = list.remove(idx);
                    self.save_gts(&list).await?;
                    return Response::from_json(&serde_json::json!({
                        "status": "traded",
                        "listingId": entry.id,
                        "receivedPkmHex": entry.traded_pkm_hex,
                        "traderName": entry.trader_name
                    }));
                }
                return Response::from_json(&serde_json::json!({
                    "status": "open",
                    "listingId": list[idx].id,
                    "species": list[idx].species,
                    "wantSpecies": list[idx].want_species
                }));
            }
            return Response::from_json(&serde_json::json!({ "status": "none" }));
        }

        if path == "/api/v1/gts/withdraw" && method == Method::Post {
            let body: GtsOwnerReq = req.json().await?;
            let mut list = self.load_gts().await?;
            let Some(idx) = list.iter().position(|x| {
                x.depositor == body.depositor && (body.listing_id == 0 || x.id == body.listing_id)
            }) else {
                return Response::error("No listing found", 404);
            };
            let entry = list.remove(idx);
            self.save_gts(&list).await?;
            let hex = if entry.status == "traded" {
                entry.traded_pkm_hex
            } else {
                entry.pkm_hex
            };
            return Response::from_json(&serde_json::json!({
                "ok": true,
                "wasTraded": entry.status == "traded",
                "pkmHex": hex
            }));
        }

        /* ---- Wonder Trade / Surprise Trade ---- */
        if path == "/api/v1/wondertrade/submit" && method == Method::Post {
            let body: WonderSubmitReq = req.json().await?;
            if !is_valid_pkm_hex(&body.pkm_hex) || body.species == 0 {
                return Response::error("Invalid wondertrade payload", 400);
            }
            let grp = game_group(&body.game).to_string();
            let mut q = self.load_wonder().await?;
            if let Some(pos) = q.iter().position(|e| !e.matched && e.game_group == grp) {
                let partner_hex = q[pos].pkm_hex.clone();
                let partner_name = q[pos].trainer_name.clone();
                q[pos].matched = true;
                q[pos].received_pkm_hex = body.pkm_hex;
                q[pos].partner_name = body.trainer_name.chars().take(16).collect();
                self.save_wonder(&q).await?;
                return Response::from_json(&serde_json::json!({
                    "matched": true,
                    "receivedPkmHex": partner_hex,
                    "partnerName": partner_name
                }));
            }
            let ticket_id = self.next_seq("wonder_seq").await?;
            q.push(WonderEntry {
                ticket_id,
                game_group: grp,
                trainer_name: body.trainer_name.chars().take(16).collect(),
                species: body.species,
                form: body.form,
                level: body.level,
                shiny: body.shiny,
                pkm_hex: body.pkm_hex,
                matched: false,
                received_pkm_hex: String::new(),
                partner_name: String::new(),
            });
            self.save_wonder(&q).await?;
            return Response::from_json(&serde_json::json!({
                "matched": false,
                "ticketId": ticket_id
            }));
        }

        if path == "/api/v1/wondertrade/status" && method == Method::Get {
            let ticket = query_param(&url, "ticket")
                .and_then(|s| s.parse::<u32>().ok())
                .unwrap_or(0);
            let mut q = self.load_wonder().await?;
            if let Some(pos) = q.iter().position(|e| e.ticket_id == ticket) {
                if q[pos].matched {
                    let entry = q.remove(pos);
                    self.save_wonder(&q).await?;
                    return Response::from_json(&serde_json::json!({
                        "matched": true,
                        "receivedPkmHex": entry.received_pkm_hex,
                        "partnerName": entry.partner_name
                    }));
                }
                return Response::from_json(&serde_json::json!({ "matched": false, "ticketId": ticket }));
            }
            return Response::error("Ticket not found", 404);
        }

        Response::error("Not found", 404)
    }

    async fn alarm(&self) -> Result<Response> {
        match lan_tls::step_pending_order(&self.state.storage(), &self.env).await {
            Ok(v) => Response::from_json(&v),
            Err(e) => Response::from_json(&serde_json::json!({ "ok": false, "error": e.to_string() })),
        }
    }
}
