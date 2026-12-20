import { trainerStages } from './level-caps-data';
import { liveOpponents } from './live-opponents';
import { decodeImage, withObjectUrl } from './image-effects';
import { saveSnapshot, listSnapshots, readSnapshot, deleteSnapshot } from './save-vault';
import { t } from './i18n';
import { scrollBehavior } from './guide-motion';
import { profileChecks, profileTabs, confirmation } from './profile-controls.svelte';
import { Effect, Fiber } from 'effect';
import { deviceJson, deviceSave, deviceCommand } from './requests';
import { teamCard, teamOverlay, shinyCounter } from './profile-popups.js';
import { closeNativeDialog, isNativeDialogOpen, openNativeDialog } from './native-dialog';
// Trainer Profile, 3DS C-Gear LiveSync, Save Reader, Team Coverage, 40-Box PC,
// Gen 5 Damage Calculator, Shiny Hunt Tracker & Companion Suite engine.
// Source of truth inside web/src/lib/  -  loaded lazily when Trainer Profile / LiveSync is opened.
import {
  cloudWsForToken,
  describeLiveSyncConnection,
  extractCloudToken,
  extractMdnsHost,
  httpBaseFromWsUrl,
  isLanTlsHost,
  isLoopbackWsUrl,
  isRfc1918Ipv4,
  lanDiscoverUrl,
  parseLiveSyncQrPayload,
  resolveLiveSyncWsUrl,
  selectDiscoveredLanDevice,
} from './livesync-url';
import {
  CALC_ITEMS,
  G5_NAT_DISP,
  NATURE_LIST,
  TYPE_CHART,
  calculateDamage,
  compareSpeeds,
  computeAllRawStats,
  computeEffectiveSpeed,
  findNatureId,
  getNatureMultipliers,
  mapItemNameToCalcKey,
  rankGen5SwitchIn,
} from './damage-calc';
import { buildSingleBoxGrid, countPerfectIvs, filterAndSortBoxMons, flattenBoxes, sumIvs } from './box-utils';
import { compareTrainerGuideRanks, trainerGuideRankMap } from './trainer-guide-order';
import { initProfileEnhancements } from './profile-enhancements';
import {
  readHallOfFameCount,
  evaluateUnovaRematch,
  readShadowSnapshot,
  advanceShadowTracker,
  readCustomBoxNames,
  evaluateSpecialRules,
} from './save-flags';

const TRAINER_GUIDE_RANKS = trainerGuideRankMap(
  typeof __TRAINER_GUIDE_ORDER__ === 'undefined' ? [] : __TRAINER_GUIDE_ORDER__,
);

let _jsQrPromise = null;
function __loadJsQr() {
  if (typeof window.jsQR === 'function') {
    return Promise.resolve();
  }
  if (!_jsQrPromise) {
    _jsQrPromise = import('jsqr').then((m) => {
      window.jsQR = m.default || m;
    });
  }
  return _jsQrPromise;
}

let _initialized = false;
export function initProfileEngine(deps) {
  if (_initialized) {
    return;
  }
  _initialized = true;
  const {
    PF_DATA,
    DEX,
    DEX_BY_I,
    DEX_BY_NAME,
    DEX_BY_DEXNUM,
    MON_IMG,
    ITEM_ICONS = {},
    MOVES,
    ITEMS_DB,
    ABILITIES_DB,
    TYPES,
    TCOL,
    TYPE_EFF,
    TRK,
    saveTrk,
    updateTrackerBtn,
    syncTrkRoot,
    syncTrkKey,
    syncBadgeBars,
    esc,
    tpill,
    catImg,
    getTrainers,
    getTrainerMons,
    getScaledMon,
    getShinyImg,
    openDexModal,
    openTrainerModal,
    openItemModal,
    setGuideView,
    scrollToAnchor,
    showGuideToast,
    setDifficulty,
    setStarter,
    trkKeyForTid,
  } = deps;
  /**
   * Minified by jsDelivr using Terser v5.39.0.
   * Original file: /npm/jsqr@1.4.0/dist/jsQR.js
   *
   * Do NOT use SRI with dynamically generated files! More information: https://www.jsdelivr.com/using-sri-with-dynamic-files
   */

  // =========================================================================
  // Boundless Black 2 Redux  -  Profile, 3DS C-Gear LiveSync, Save Reader,
  // Team Coverage, 40-Box PC Inspector, Gen 5 Damage Calc & Companion Suite
  // =========================================================================
  (function () {
    'use strict';

    const PF_STORE_KEY = 'bb2_redux_profile_v1';
    const SH_STORE_KEY = 'bb2_redux_shinyhunt_v1';
    const LS_HOST_KEY = 'bb2_redux_livesync_host';
    const UNOVA_BADGES = [
      ['Basic', 'Cheren', 'boss-cheren'],
      ['Toxic', 'Roxie', 'boss-roxie'],
      ['Insect', 'Burgh', 'boss-burgh'],
      ['Bolt', 'Elesa', 'boss-elesa'],
      ['Quake', 'Clay', 'boss-clay'],
      ['Jet', 'Skyla', 'boss-skyla'],
      ['Legend', 'Drayden', 'boss-drayden'],
      ['Wave', 'Marlon', 'boss-marlon'],
    ];
    const JOHTO_BADGES = [
      ['Zephyr', 'Falkner', 'boss-falkner'],
      ['Hive', 'Bugsy', 'boss-bugsy'],
      ['Plain', 'Whitney', 'boss-whitney'],
      ['Fog', 'Morty', 'boss-morty'],
      ['Storm', 'Chuck', 'boss-chuck'],
      ['Mineral', 'Jasmine', 'boss-jasmine'],
      ['Glacier', 'Pryce', 'boss-pryce'],
      ['Rising', 'Clair', 'boss-clair'],
    ];
    const GEN_RANGES = [
      ['Gen 1 · Kanto', 1, 151],
      ['Gen 2 · Johto', 152, 251],
      ['Gen 3 · Hoenn', 252, 386],
      ['Gen 4 · Sinnoh', 387, 493],
      ['Gen 5 · Unova', 494, 649],
      ['Gen 6 · Kalos', 650, 721],
      ['Gen 7 · Alola', 722, 809],
      ['Gen 8 · Galar/Hisui', 810, 905],
      ['Gen 9 · Paldea', 906, 1025],
    ];

    // Fast Dex lookup indexes
    const DEX_BY_SF = new Map();
    const DEX_BASE_BY_ID = new Map();
    const ALT_FORM_CATS = { alolan: [], galarian: [], hisuian: [], paldean: [], mega: [], gmax: [], other: [] };
    for (const p of DEX) {
      DEX_BY_SF.set(`${p.d}-${p.f}`, p);
      if (p.f === 0 && !DEX_BASE_BY_ID.has(p.d)) {
        DEX_BASE_BY_ID.set(p.d, p);
      }
      if (p.f > 0) {
        const nm = p.n || '';
        if (p.m) {
          if (/Mega G|G-Max|Gigantamax/i.test(nm)) {
            ALT_FORM_CATS.gmax.push(p);
          } else {
            ALT_FORM_CATS.mega.push(p);
          }
        } else if (/Alolan/i.test(nm)) {
          ALT_FORM_CATS.alolan.push(p);
        } else if (/Galarian/i.test(nm)) {
          ALT_FORM_CATS.galarian.push(p);
        } else if (/Hisuian/i.test(nm)) {
          ALT_FORM_CATS.hisuian.push(p);
        } else if (/Paldean/i.test(nm)) {
          ALT_FORM_CATS.paldean.push(p);
        } else {
          ALT_FORM_CATS.other.push(p);
        }
      }
    }
    const KNOWN_SPECIES = new Set(DEX_BASE_BY_ID.keys());

    function dexLookup(speciesId, formIdx) {
      return DEX_BY_SF.get(`${speciesId}-${formIdx || 0}`) || DEX_BASE_BY_ID.get(speciesId) || null;
    }

    // Persistent Profile State
    const PF = {
      source: null,
      trainer: null,
      tid: null,
      sid: null,
      gender: 0,
      playSeconds: 0,
      money: null,
      difficulty: null,
      starter: null,
      zoneId: null,
      season: null,
      unovaBadgeMask: 0,
      johtoBadgeMask: 0,
      firstLeague: false,
      johtoLeague: false,
      caughtIds: [],
      seenIds: [],
      shinySpeciesIds: [],
      ownedForms: [], // ['species-form', ...]
      ownedItemIds: [], // bag + party held + pc held
      trainerWins: [],
      activeFlags: [], // ROM event flags (std + ext + regional + regionalExtra)
      workVars: {}, // ROM EventWork vars { varId: val } across all 4 banks
      grottoVisitedMask: 0, // 20-bit bitmask of visited/examined Hidden Grottos (0..19)
      completedTradeIds: [], // completed trade IDs (0..11 Yancy, 12..23 Curtis, 24..34 overworld)
      visitedZones: [], // visited ROM zone IDs
      party: [],
      boxes: {}, // {boxIdx: {name, mons: [...]}}
      boxesTotal: 40,
      manualParty: [],
      journal: [],
      lastRawSaveB64: null,
    };
    let _lastRawSaveBytes = null;
    let _activeBattle = null;
    let _lsSessionSynced = 0;
    const LS_AF_KEY = 'bb2_redux_ls_autofollow_v1';
    let _lsAutoFollow = (() => {
      try {
        const v = localStorage.getItem(LS_AF_KEY);
        return v === null ? true : v === '1';
      } catch {
        return true;
      }
    })();

    function loadPfState() {
      try {
        const s = localStorage.getItem(PF_STORE_KEY);
        if (s) {
          const parsed = JSON.parse(s);
          if (parsed && typeof parsed === 'object') {
            Object.assign(PF, parsed);
            if (PF.source !== 'save' && PF.source !== 'livesync') PF.source = null;
          }
        }
      } catch {}
    }
    function savePfState() {
      try {
        const slim = Object.assign({}, PF, { lastRawSaveB64: null });
        localStorage.setItem(PF_STORE_KEY, JSON.stringify(slim));
      } catch {}
    }
    loadPfState();

    function addJournal(icon, text) {
      const now = new Date();
      const ts = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
      PF.journal.unshift({ ts, icon, text });
      if (PF.journal.length > 80) {
        PF.journal.length = 80;
      }
      savePfState();
      pfRenderJournal();
    }

    // =========================================================================
    // 1. Boundless Black 2 Local Save File Reader (.sav / .dsv / .srm)
    // =========================================================================
    const PK5_PERMS = [];
    (function genPerm(pre, rest) {
      if (rest.length === 0) {
        PK5_PERMS.push(pre);
        return;
      }
      for (let i = 0; i < rest.length; i++) {
        genPerm(
          [...pre, rest[i]],
          rest.filter((_, j) => j !== i),
        );
      }
    })([], [0, 1, 2, 3]);

    function crc16(a, start, size) {
      let c = 0xff_ff;
      for (let i = start; i < start + size; i++) {
        c ^= a[i] << 8;
        for (let j = 0; j < 8; j++) {
          c = ((c << 1) ^ (c & 0x80_00 ? 0x10_21 : 0)) & 0xff_ff;
        }
      }
      return c;
    }
    function readAscii(a, o, n) {
      let s = '';
      for (let i = 0; i < n; i++) {
        s += String.fromCharCode(a[o + i]);
      }
      return s;
    }
    function readU16Str(dv, o, maxChars) {
      let s = '';
      for (let i = 0; i < maxChars; i++) {
        const c = dv.getUint16(o + i * 2, true);
        if (!c || c === 0xff_ff) {
          break;
        }
        s += String.fromCharCode(c);
      }
      return s;
    }
    function normBb2InternalSpecies(raw) {
      const r = Number(raw || 0);
      if (r >= 1 && r <= 649) {
        return r;
      }
      if (r >= 710 && r <= 1085 && Array.isArray(PF_DATA.sidToNat)) {
        return Number(PF_DATA.sidToNat[r - 710] || 0);
      }
      return 0;
    }
    function normWireSpecies(raw) {
      const r = Number(raw || 0);
      if (r >= 1 && r <= 1025) {
        return r;
      }
      if (r >= 1026 && r <= 1085 && Array.isArray(PF_DATA.sidToNat)) {
        return Number(PF_DATA.sidToNat[r - 710] || 0);
      }
      return 0;
    }
    function trainerIdFromFlag(fid) {
      if (fid >= 1521 && fid <= 2336) {
        return fid - 1520;
      } // Tid 1..816 (std)
      if (fid >= 0x32_00 && fid <= 0x32_b6) {
        return fid - 0x2e_cf;
      } // Tid 817..999 (EVNT)
      if (fid >= 0x44_00 && fid <= 0x45_ff) {
        return fid - 0x40_18;
      } // Tid 1000..1511 (RGNV+0x200 Johto)
      return 0;
    }
    function decodePk5(v, o, isParty) {
      const pid = v.getUint32(o, true);
      const checksum = v.getUint16(o + 6, true);
      if (!pid && !checksum) {
        return null;
      }
      if (v.getUint16(o + 4, true) !== 0) {
        return null;
      }
      let seed = checksum;
      let sum = 0;
      const raw = new Uint8Array(128);
      const r = new DataView(raw.buffer);
      for (let i = 0; i < 128; i += 2) {
        seed = (Math.imul(seed, 0x41_c6_4e_6d) + 0x60_73) >>> 0;
        const w = v.getUint16(o + 8 + i, true) ^ (seed >>> 16);
        sum = (sum + w) & 0xff_ff;
        r.setUint16(i, w, true);
      }
      if (sum !== checksum) {
        return null;
      }
      const order = PK5_PERMS[((pid >>> 13) & 31) % 24];
      const plain = new Uint8Array(128);
      for (let i = 0; i < 4; i++) {
        plain.set(raw.subarray(i * 32, i * 32 + 32), order[i] * 32);
      }
      const d = new DataView(plain.buffer);
      const species = normBb2InternalSpecies(d.getUint16(0, true));
      if (!species) {
        return null;
      }
      const ivWord = d.getUint32(0x30, true);
      const egg = Boolean(ivWord & 0x40_00_00_00);
      const shinyXor = d.getUint16(4, true) ^ d.getUint16(6, true) ^ (pid >>> 16) ^ (pid & 0xff_ff);
      const hasB2A = plain[0x3c] === 0x42 && plain[0x3d] === 0x32 && plain[0x3e] === 0x41;
      const ability = hasB2A ? (plain[0x3f] << 8) | plain[0x0d] : plain[0x0d];
      const form = plain[0x38] >>> 3;
      const nature = plain[0x39];
      const exp = d.getUint32(0x08, true);
      const evs = [plain[0x10], plain[0x11], plain[0x12], plain[0x14], plain[0x15], plain[0x13]];
      const ivs = [
        ivWord & 31,
        (ivWord >>> 5) & 31,
        (ivWord >>> 10) & 31,
        (ivWord >>> 20) & 31,
        (ivWord >>> 25) & 31,
        (ivWord >>> 15) & 31,
      ];
      const moves = [
        d.getUint16(0x20, true),
        d.getUint16(0x22, true),
        d.getUint16(0x24, true),
        d.getUint16(0x26, true),
      ].filter(Boolean);
      const pp = [plain[0x28], plain[0x29], plain[0x2a], plain[0x2b]].slice(0, moves.length);
      const ppUps = [plain[0x2c], plain[0x2d], plain[0x2e], plain[0x2f]].slice(0, moves.length);
      const hiddenAbility = Boolean(plain[0x3a] & 1);
      const gByte = plain[0x38];
      const gender = gByte & 4 ? null : gByte & 2 ? 1 : 0;
      const friendship = plain[0x0c];
      const pokerus = plain[0x7a];
      const otGender = plain[0x7c] >>> 7;
      const metLevel = plain[0x7c] & 0x7f;
      const metDate = plain[0x73] ? [2000 + plain[0x73], plain[0x74], plain[0x75]] : null;
      const isNick = Boolean(ivWord >>> 31);
      const nickname = isNick ? readU16Str(d, 0x40, 11) : '';
      const otName = readU16Str(d, 0x60, 8);
      const heldItem = d.getUint16(2, true);
      const metLocation = d.getUint16(0x78, true);
      const ball = plain[0x7b];
      let hp = 0;
      let level = 0;
      let maxHp = 0;
      if (isParty) {
        let bseed = pid;
        const braw = new Uint8Array(84);
        const br = new DataView(braw.buffer);
        for (let i = 0; i < 84; i += 2) {
          bseed = (Math.imul(bseed, 0x41_c6_4e_6d) + 0x60_73) >>> 0;
          br.setUint16(i, v.getUint16(o + 136 + i, true) ^ (bseed >>> 16), true);
        }
        level = braw[4];
        hp = br.getUint16(6, true);
        maxHp = br.getUint16(8, true);
      } else {
        // Approximate level from exp using medium-fast curve when stored in PC
        level = Math.max(1, Math.min(100, Math.round(Math.cbrt(Math.max(1, exp)))));
      }
      return {
        species,
        form,
        level,
        exp,
        shiny: shinyXor < 8,
        egg,
        heldItem,
        ability,
        hiddenAbility,
        nature,
        gender,
        friendship,
        pokerus,
        otGender,
        metLevel,
        metDate,
        ivs,
        evs,
        moves,
        pp,
        ppUps,
        hp,
        maxHp,
        nickname,
        otName,
        metLocation,
        ball,
        pid: pid.toString(16).padStart(8, '0'),
      };
    }

    function parseBb2Save(buf) {
      const a = buf instanceof Uint8Array ? buf : new Uint8Array(buf);
      const RAW = 0x10_00_00;
      if (a.length !== RAW && !(a.length === RAW + 122 && readAscii(a, a.length - 16, 16) === '|-DESMUME SAVE-|')) {
        throw new Error(t('error.saveSize'));
      }
      const v = new DataView(a.buffer, a.byteOffset, a.byteLength);
      const u16 = (o) => v.getUint16(o, true);
      const u32 = (o) => v.getUint32(o, true);
      // Find latest valid B2DEXEXT slot (0x80000 or 0xA0000)
      const slots = [];
      for (const o of [0x8_00_00, 0xa_00_00]) {
        if (readAscii(a, o, 8) !== 'B2DEXEXT' || u16(o + 8) !== 1 || u16(o + 10) !== 0x80 || u32(o + 16) !== 4096) {
          continue;
        }
        const length = u32(o + 12);
        if (length < 5 * 512 || length > 0x2_00_00 - 0x80) {
          continue;
        }
        const caught = [];
        const seen = [];
        const shinyDex = [];
        for (let rawId = 1; rawId <= 1085; rawId++) {
          const id = normBb2InternalSpecies(rawId);
          if (!id) {
            continue;
          }
          const off = o + 0x80 + (rawId >>> 3);
          const mask = 1 << (rawId & 7);
          const c = Boolean(a[off] & mask);
          const sm = Boolean(a[off + 0x2_00] & mask);
          const sf = Boolean(a[off + 0x4_00] & mask);
          const ssm = Boolean(a[off + 0x6_00] & mask);
          const ssf = Boolean(a[off + 0x8_00] & mask);
          if (c) {
            caught.push(id);
          }
          if (c || sm || sf || ssm || ssf) {
            seen.push(id);
          }
          if (ssm || ssf) {
            shinyDex.push(id);
          }
        }
        slots.push({ offset: o, length, seq: u32(o + 20), caught, seen, shinyDex });
      }
      if (slots.length === 0) {
        throw new Error(t('error.dexBlock'));
      }
      slots.sort((x, y) => (y.seq - x.seq) | 0);
      const slot = slots[0];

      // Pick latest valid standard save bank (main 0, vanilla backup 0x26000, or Boundless 1 MiB backup 0xC5000)
      const latestBank = (blkOff, blkSz) => {
        const ok = [0, 0x2_60_00, 0xc_50_00].filter(
          (b) => b + blkOff + blkSz + 4 <= a.length && crc16(a, b + blkOff, blkSz) === u16(b + blkOff + blkSz + 2),
        );
        if (ok.length === 0) {
          return -1;
        }
        let best = ok[0];
        for (const b of ok.slice(1)) {
          if (((u16(b + blkOff + blkSz) - u16(best + blkOff + blkSz)) << 16) >> 16 > 0) {
            best = b;
          }
        }
        return best;
      };

      const pBank = latestBank(0x1_94_00, 0xb0);
      let gender = 0;
      let money = null;
      let playSeconds = 0;
      let sid = 0;
      let tid = 0;
      let trainer = 'Trainer';
      let unovaBadgeMask = 0;
      if (pBank >= 0) {
        const po = pBank + 0x1_94_00;
        trainer = readU16Str(v, po + 4, 8) || 'Trainer';
        tid = u16(po + 0x14);
        sid = u16(po + 0x16);
        gender = a[po + 0x21] <= 1 ? a[po + 0x21] : 0;
        playSeconds = u16(po + 0x24) * 3600 + a[po + 0x26] * 60 + a[po + 0x27];
        if (crc16(a, pBank + 0x2_11_00, 0xf0) === u16(pBank + 0x2_11_f2)) {
          money = u32(pBank + 0x2_11_00);
          unovaBadgeMask = a[pBank + 0x2_11_04];
        }
      }

      // Current zone
      const posBank = latestBank(0x1_95_00, 0xa8);
      const zoneId = posBank >= 0 ? u16(posBank + 0x1_95_04) : null;

      // EventWork (Unova trainer wins + Hall of Fame + Starter var + ALL standard flags 0..3063 & works 0x4020..0x41AE!)
      const evBank = latestBank(0x1_ff_00, 0x4_e0);
      let firstLeague = false;
      let grottoVisitedMask = 0;
      let starter = null;
      const trainerWins = new Set();
      const activeFlags = new Set();
      const workVars = {};
      const completedTradeIds = new Set();
      if (evBank >= 0) {
        const wkBase = evBank + 0x1_ff_00;
        for (let wi = 0x20; wi <= 0x1_ae; wi++) {
          const wv = u16(wkBase + wi * 2);
          if (wv) {
            workVars[0x40_00 + wi] = wv;
          }
        }
        const flBase = evBank + 0x2_02_5e;
        firstLeague = Boolean(a[flBase + (0x9_60 >>> 3)] & (1 << (0x9_60 & 7)));
        for (let bitIdx = 1; bitIdx < 3064; bitIdx++) {
          if (a[flBase + (bitIdx >>> 3)] & (1 << (bitIdx & 7))) {
            activeFlags.add(bitIdx);
            const trId = trainerIdFromFlag(bitIdx);
            if (trId) {
              trainerWins.add(trId);
            }
            if (bitIdx >= 2640 && bitIdx <= 2659) {
              grottoVisitedMask |= 1 << (bitIdx - 2640);
            }
          }
        }
        const stVal = u16(wkBase + 2 * (0x40_3d - 0x40_00));
        if (stVal === 0) {
          starter = 'snivy';
        } else if (stVal === 1) {
          starter = 'tepig';
        } else if (stVal === 2) {
          starter = 'oshawott';
        }
      }

      // Extended BB2 TLV blocks inside B2DEXEXT slot (EVNT / TMHM / RGNF / RGNV / HVAR + DexFormEntry)
      let johtoBadgeMask = 0;
      let johtoLeague = false;
      const ownedItems = new Set();
      const shinySet = new Set(slot.shinyDex);
      const formsSet = new Set();
      const sStart = slot.offset + 0x80;
      const sEnd = sStart + slot.length;
      // Parse DexFormEntry table at voff 0x44DC (u32 count + count * 20B)
      if (sStart + 0x44_e0 <= sEnd) {
        const fCnt = Math.min(512, u32(sStart + 0x44_dc));
        for (let fi = 0; fi < fCnt && sStart + 0x44_e0 + (fi + 1) * 20 <= sEnd; fi++) {
          const fo = sStart + 0x44_e0 + fi * 20;
          const fSp = normBb2InternalSpecies(u16(fo));
          const seenNm = u32(fo + 4);
          const seenSh = u32(fo + 8);
          const mask = seenNm | seenSh;
          if (fSp && mask) {
            for (let b = 0; b < 32; b++) {
              if (mask & (1 << b)) {
                formsSet.add(fSp + '-' + b);
              }
            }
            if (seenSh) {
              shinySet.add(fSp);
            }
          }
        }
      }
      const matchTag = (o, tag, sz) =>
        o >= sStart && o + 8 + sz <= sEnd && readAscii(a, o, 4) === tag && (u16(o + 6) === sz || u32(o + 4) === sz);
      let foundEvnt = false;
      let foundHvar = false;
      let foundRgnf = false;
      let foundRgnv = false;
      let foundTmhm = false;
      for (let p = sStart + 0x44_e0; p + 8 <= sEnd; p++) {
        const ch0 = a[p];
        if (!foundEvnt && ch0 === 0x45 && matchTag(p, 'EVNT', 0x1_80)) {
          foundEvnt = true;
          const ev = p + 8;
          for (let bit = 0; bit < 128 * 8; bit++) {
            if (a[ev + (bit >>> 3)] & (1 << (bit & 7))) {
              const fid = 0x30_00 + bit;
              activeFlags.add(fid);
              const trId = trainerIdFromFlag(fid);
              if (trId) {
                trainerWins.add(trId);
              }
            }
          }
          for (let wi = 0; wi < 128; wi++) {
            const wv = u16(ev + 0x80 + wi * 2);
            if (wv) {
              workVars[0x50_00 + wi] = wv;
            }
          }
        } else if (!foundTmhm && ch0 === 0x54 && matchTag(p, 'TMHM', 0x40)) {
          foundTmhm = true;
          for (let id = 1024; id <= 1122; id++) {
            const bIdx = id - 1024;
            if (a[p + 8 + (bIdx >>> 3)] & (1 << (bIdx & 7))) {
              ownedItems.add(id);
            }
          }
        } else if (!foundRgnf && ch0 === 0x52 && matchTag(p, 'RGNF', 0x1_80)) {
          foundRgnf = true;
          for (let bit = 0; bit < 0x1_80 * 8; bit++) {
            if (a[p + 8 + (bit >>> 3)] & (1 << (bit & 7))) {
              activeFlags.add(0x34_00 + bit);
            }
          }
          for (let i = 0; i < 8; i++) {
            const bit = 0x3f_62 + i - 0x34_00;
            if (a[p + 8 + (bit >>> 3)] & (1 << (bit & 7))) {
              johtoBadgeMask |= 1 << i;
            }
          }
          const jlBit = 0x35_2b - 0x34_00;
          johtoLeague = Boolean(a[p + 8 + (jlBit >>> 3)] & (1 << (jlBit & 7)));
        } else if (!foundRgnv && ch0 === 0x52 && matchTag(p, 'RGNV', 0x2_40)) {
          foundRgnv = true;
          const rv = p + 8;
          for (let wi = 0; wi < 256; wi++) {
            const wv = u16(rv + wi * 2);
            if (wv) {
              workVars[0x51_00 + wi] = wv;
            }
          }
          // +0x200..+0x23F: flags 0x4400..0x45FF (bit b = Johto/Boundless trainer tid = 1000 + b!)
          for (let bit = 0; bit < 64 * 8; bit++) {
            if (a[rv + 0x2_00 + (bit >>> 3)] & (1 << (bit & 7))) {
              const fid = 0x44_00 + bit;
              activeFlags.add(fid);
              const trId = trainerIdFromFlag(fid);
              if (trId) {
                trainerWins.add(trId);
              }
            }
          }
        } else if (!foundHvar && ch0 === 0x48 && matchTag(p, 'HVAR', 0x80)) {
          foundHvar = true;
          const hv = p + 8;
          for (let wi = 0; wi < 64; wi++) {
            const wv = u16(hv + wi * 2);
            if (wv) {
              workVars[0x50_80 + wi] = wv;
            }
          }
        }
        if (foundEvnt && foundTmhm && foundRgnf && foundRgnv && foundHvar) {
          break;
        }
      }

      // MISC (Block 66: HollowRivalSave Xtransceiver + HiddenHollow hollows[20] + active hollowNumber)
      const miscBank = latestBank(0x2_3b_00, 0xfc);
      if (miscBank >= 0) {
        const mo = miscBank + 0x2_3b_00;
        const xHasSpecies = Boolean(a[mo + 0xc5] & 2);
        const xCounter = workVars[0x41_89] || 0;
        const xBase = gender === 1 ? 12 : 0;
        const xDoneCnt = xCounter === 0 && xHasSpecies ? 12 : Math.min(12, xCounter);
        for (let xi = 0; xi < xDoneCnt; xi++) {
          completedTradeIds.add(xBase + xi);
        }
        const activeHollow = a[mo + 0xf4];
        if (zoneId === 600 && activeHollow < 20) {
          grottoVisitedMask |= 1 << activeHollow;
        }
      }
      // TRADED_POKEMON (Block 65: 4x 0x20B slots, +0x1A bit 0 = traded)
      const trdBank = latestBank(0x2_3a_00, 0x80);
      if (trdBank >= 0) {
        const to = trdBank + 0x2_3a_00;
        const slotMap = [[24, 25], [24, 25], [29], [30]];
        for (let si = 0; si < 4; si++) {
          if (a[to + si * 0x20 + 0x1a] & 1) {
            slotMap[si].forEach((ti) => completedTradeIds.add(ti));
          }
        }
      }

      // Bag items (Gen 5 B2W2 inventory block 0x18400, size 0x9ec, CRC at +0x9ee)
      const bagBank = latestBank(0x1_84_00, 0x9_ec);
      if (bagBank >= 0) {
        const bo = bagBank + 0x1_84_00;
        for (let off = 0; off < 0x9_ec; off += 4) {
          const iid = u16(bo + off);
          const qty = u16(bo + off + 2);
          if (iid > 0 && iid < 1536 && qty > 0 && qty <= 999) {
            ownedItems.add(iid);
          }
        }
      }

      // Party (6 mons) + 40 PC Boxes (24 standard + 16 extended B2DEXNAV)
      const party = [];
      const boxes = {};
      const recordMon = (m) => {
        if (!m || m.egg) {
          return;
        }
        if (m.heldItem > 0) {
          ownedItems.add(m.heldItem);
        }
        if (m.shiny) {
          shinySet.add(m.species);
        }
        if (m.form > 0) {
          formsSet.add(m.species + '-' + m.form);
        }
      };
      const ptBank = latestBank(0x1_8e_00, 0x5_34);
      if (ptBank >= 0) {
        const pCnt = Math.min(6, a[ptBank + 0x1_8e_04]);
        for (let i = 0; i < pCnt; i++) {
          const m = decodePk5(v, ptBank + 0x1_8e_08 + i * 220, true);
          if (m) {
            m.slot = i;
            party.push(m);
            recordMon(m);
          }
        }
      }
      const readBoxAt = (boxOff, bIdx) => {
        if (crc16(a, boxOff, 0xf_f0) !== u16(boxOff + 0xf_f2)) {
          return;
        }
        const mons = [];
        for (let s = 0; s < 30; s++) {
          const m = decodePk5(v, boxOff + s * 136, false);
          if (m) {
            m.slot = s;
            mons.push(m);
            recordMon(m);
          }
        }
        boxes[bIdx] = { name: `Box ${bIdx + 1}`, mons };
      };
      if (pBank >= 0) {
        for (let i = 0; i < 24; i++) {
          readBoxAt(pBank + 0x4_00 + i * 0x10_00, i);
        }
      }
      if (readAscii(a, 0xc_00_00, 8) === 'B2DEXNAV' && u16(0xc_00_08) === 2) {
        for (let i = 0; i < 16; i++) {
          readBoxAt(0xe_af_00 + i * 0x10_00, 24 + i);
        }
      }

      // Check Mega/G-Max stone ownership -> alternate forms
      for (const iid of ownedItems) {
        const ms = PF_DATA.megaStones[String(iid)];
        if (ms) {
          formsSet.add(ms[0] + '-' + ms[1]);
        }
      }

      // Apply CRC-validated custom player PC box names (blocks 0 & 89, Gen 5 gender glyphs)
      const customBoxNames = readCustomBoxNames(a, slot.seq);
      if (customBoxNames) {
        for (let bi = 0; bi < 40; bi++) {
          if (boxes[bi]) {
            boxes[bi].name = customBoxNames[bi];
          }
        }
      }

      // Hall of Fame count (0x74000/0x75800) + Unova E4 Rematch + Shadow Triad + Trainers' School
      const hallCount = readHallOfFameCount(a);
      const rematchStatus = evaluateUnovaRematch({
        firstLeague,
        johtoLeague,
        hasRegionalBlock: foundRgnf,
        hallCount,
        zoneId,
        activeFlags,
      });
      const shadowSnapshot = readShadowSnapshot(a);
      const shadowIdentity = trainer ? JSON.stringify([trainer, tid, sid, gender]) : null;
      const shadowPpUp = activeFlags.has(0x05_2b);
      const schoolComplete = activeFlags.has(0x30_90);

      return {
        source: 'save',
        trainer,
        tid,
        sid,
        gender,
        playSeconds,
        money,
        difficulty: null,
        starter,
        zoneId,
        season: null,
        unovaBadgeMask,
        johtoBadgeMask,
        firstLeague,
        johtoLeague,
        hallCount,
        rematchStatus,
        shadowSnapshot,
        shadowIdentity,
        shadowPpUp,
        schoolComplete,
        sequence: slot.seq,
        caughtIds: slot.caught,
        seenIds: slot.seen,
        shinySpeciesIds: [...shinySet].sort((x, y) => x - y),
        ownedForms: [...formsSet],
        ownedItemIds: [...ownedItems],
        trainerWins: [...trainerWins],
        activeFlags: [...activeFlags],
        workVars,
        grottoVisitedMask,
        completedTradeIds: [...completedTradeIds],
        party,
        boxes,
        boxesTotal: 40,
      };
    }

    // =========================================================================
    // 2. Deep Guide Auto-Checkoff & Auto-Scroll Engine (LiveSync + Save Sync)
    // =========================================================================
    function pfToast(msg, kind) {
      if (typeof showGuideToast === 'function') {
        showGuideToast(msg, kind || 'ok');
      }
    }
    function pfSyncMapPinVisuals() {
      document.querySelectorAll('.atlas-pin[data-mp]').forEach((el) => {
        const k = `mp:${el.dataset.mp}`;
        el.classList.toggle('collected', Boolean(TRK[k]));
      });
    }
    function pfCommitTrkUpdates(addedKeys) {
      if (!addedKeys || addedKeys.length === 0) {
        return;
      }
      _lsSessionSynced += addedKeys.length;
      if (typeof saveTrk === 'function') {
        saveTrk();
      }
      syncTrkRoot(document);
      if (typeof updateTrackerBtn === 'function') {
        updateTrackerBtn();
      }
      pfUpdateLiveBar();
    }
    function pfMarkTrk(key, label, newlyAdded, newlyLabels) {
      if (!key || TRK[key]) {
        return false;
      }
      TRK[key] = 1;
      newlyAdded.push(key);
      if (label && newlyLabels && !newlyLabels.includes(label)) {
        newlyLabels.push(label);
      }
      return true;
    }
    function pfMarkPairList(pairs, newlyAdded, newlyLabels) {
      if (!Array.isArray(pairs)) {
        return 0;
      }
      let n = 0;
      for (const pair of pairs) {
        if (pair?.[0] && pfMarkTrk(pair[0], pair[1], newlyAdded, newlyLabels)) {
          n++;
        }
      }
      return n;
    }
    function pfEvalWorkVar(varId, val, newlyAdded, newlyLabels) {
      const sync = PF_DATA.sync || {};
      const rules = (sync.varToTrk || {})[String(varId)];
      if (!Array.isArray(rules)) {
        return 0;
      }
      let n = 0;
      const numVal = Number(val || 0);
      for (const rule of rules) {
        if (rule && numVal >= Number(rule[0]) && pfMarkTrk(rule[1], rule[2], newlyAdded, newlyLabels)) {
          n++;
        }
      }
      return n;
    }
    function pfMarkStarterChosen(starterVal, newlyAdded, newlyLabels) {
      if (!starterVal || starterVal === 'none') {
        return;
      }
      const sync = PF_DATA.sync || {};
      pfMarkPairList(sync.starterTrk || [], newlyAdded, newlyLabels);
      if (['snivy', 'tepig', 'oshawott'].includes(starterVal)) {
        const card = document.querySelector('.gift-choice-card[data-choice-group="unova-starter"]');
        if (
          card &&
          typeof applyGiftChoice === 'function' &&
          (typeof GIFT_CHOICES === 'undefined' || GIFT_CHOICES['unova-starter'] !== starterVal)
        ) {
          applyGiftChoice(card, starterVal, true);
        }
      }
    }

    function pfSyncChapterObjectives(newlyAdded, newlyLabels) {
      const uMask = PF.unovaBadgeMask || 0;
      const uCnt = popcount(uMask);
      const vis = new Set(PF.visitedZones || []);
      if (PF.zoneId != null) {
        vis.add(Number(PF.zoneId));
      }
      const wins = new Set(PF.trainerWins || []);
      const hasB = (slug) => Boolean(TRK['boss:' + slug]);
      const hasZ = (...zids) => zids.some((z) => vis.has(z));
      const rules = [
        ['obj:ch-1:0', 'Ch. 1 Starter & Route 19', Boolean(PF.starter || hasB('hugh-1') || uMask & 1)],
        ['obj:ch-1:1', 'Ch. 1 Floccesy Ranch & Route 20', Boolean(hasZ(445, 446) || hasB('hugh-2') || uMask & 1)],
        ['obj:ch-1:2', 'Ch. 1 Basic Badge (Cheren)', Boolean(uMask & 1 || hasB('cheren'))],
        ['obj:ch-2:0', 'Ch. 2 Virbank City Arrival', Boolean(hasZ(448) || uMask & 2)],
        ['obj:ch-2:1', 'Ch. 2 Virbank Complex', Boolean(hasZ(456, 457) || uMask & 2)],
        ['obj:ch-2:2', 'Ch. 2 Toxic Badge (Roxie)', Boolean(uMask & 2 || hasB('roxie'))],
        ['obj:ch-3:0', 'Ch. 3 Castelia Sewers', Boolean(hasZ(501) || uMask & 4)],
        ['obj:ch-3:1', 'Ch. 3 Relic Passage', Boolean(hasZ(510, 511, 512) || uMask & 4)],
        ['obj:ch-3:2', 'Ch. 3 Insect Badge (Burgh)', Boolean(uMask & 4 || hasB('burgh'))],
        ['obj:ch-4:0', 'Ch. 4 Route 4 & Desert Resort', Boolean(wins.has(593) || hasZ(327, 328, 223) || uMask & 8)],
        ['obj:ch-4:1', 'Ch. 4 Nimbasa City', Boolean(hasZ(76, 77) || uMask & 8)],
        ['obj:ch-4:2', 'Ch. 4 Bolt Badge (Elesa)', Boolean(uMask & 8 || hasB('elesa'))],
        ['obj:ch-5:0', 'Ch. 5 Route 5 & Lostlorn Forest', Boolean(hasZ(329, 385) || uMask & 16)],
        ['obj:ch-5:1', 'Ch. 5 Driftveil & Rival Hugh', Boolean(hasB('hugh-3') || uMask & 16)],
        ['obj:ch-5:2', 'Ch. 5 Quake Badge (Clay)', Boolean(uMask & 16 || hasB('clay'))],
        ['obj:ch-6:0', 'Ch. 6 Chargestone Cave', Boolean(hasZ(197, 198, 199) || uMask & 32)],
        ['obj:ch-6:1', 'Ch. 6 Mistralton City', Boolean(hasZ(114) || uMask & 32)],
        ['obj:ch-6:2', 'Ch. 6 Jet Badge (Skyla)', Boolean(uMask & 32 || hasB('skyla'))],
        ['obj:ch-7:0', 'Ch. 7 Reversal Mountain & Undella', Boolean(hasZ(527, 528, 130, 355, 357) || uMask & 64)],
        ['obj:ch-7:1', 'Ch. 7 Opelucid City', Boolean(hasZ(139) || uMask & 64)],
        ['obj:ch-7:2', 'Ch. 7 Legend Badge (Drayden)', Boolean(uMask & 64 || hasB('drayden'))],
        ['obj:ch-8:0', 'Ch. 8 Seaside Cave', Boolean(hasZ(541, 542) || uMask & 128)],
        ['obj:ch-8:1', 'Ch. 8 Wave Badge (Marlon)', Boolean(uMask & 128 || hasB('marlon'))],
        ['obj:ch-8:2', 'Ch. 8 Plasma Frigate', Boolean(hasB('colress') || PF.firstLeague)],
        ['obj:ch-9:0', 'Ch. 9 Colress & Ghetsis', Boolean(hasB('ghetsis') || PF.firstLeague)],
        ['obj:ch-9:1', 'Ch. 9 Pokémon League', Boolean(hasZ(147) || PF.firstLeague)],
        [
          'obj:ch-9:2',
          'Ch. 9 Unova Champion Iris',
          Boolean(PF.firstLeague || hasB('iris') || (uCnt >= 8 && hasB('iris'))),
        ],
      ];
      for (const [k, lbl, ok] of rules) {
        if (ok) {
          pfMarkTrk(k, lbl, newlyAdded, newlyLabels);
        }
      }
    }

    function pfSyncStoryEventsFromProgress(newlyAdded, newlyLabels) {
      const sync = PF_DATA.sync || {};
      const evMeta = sync.evMeta || [];
      const uMask = PF.unovaBadgeMask || 0;
      const jMask = PF.johtoBadgeMask || 0;
      for (const row of evMeta) {
        const [trk, realZid, chNum, title] = row;
        if (TRK[trk]) {
          continue;
        }
        // Unova Ch. 1..8 cleared when that chapter's Gym Badge is earned; Ch. 9 cleared when Unova League beaten
        let done = false;
        if (chNum >= 1 && chNum <= 8 && uMask & (1 << (chNum - 1))) {
          done = true;
        } else if (chNum === 9 && PF.firstLeague) {
          done = true;
        } else if (chNum === 11 && (jMask & 0x07) === 0x07) {
          done = true;
        } else if (chNum === 12 && (jMask & 0xff) === 0xff) {
          done = true;
        } else if (chNum === 13 && PF.johtoLeague) {
          done = true;
        }
        if (done) {
          pfMarkTrk(trk, title, newlyAdded, newlyLabels);
        }
      }
    }

    function pfSyncAutoFollowUi() {
      profileChecks['ls-autofollow-cb'] = Boolean(_lsAutoFollow);
      const btn = document.querySelector('#ls-af-btn');
      if (btn) {
        btn.classList.toggle('ls-af-on', Boolean(_lsAutoFollow));
        btn.setAttribute('aria-pressed', String(_lsAutoFollow));
        btn.querySelector('.follow-label').textContent = _lsAutoFollow ? 'Auto-Follow: ON' : 'Auto-Follow: OFF';
      }
    }
    window.lsSetAutoFollow = function lsSetAutoFollow(on) {
      _lsAutoFollow = Boolean(on);
      try {
        localStorage.setItem(LS_AF_KEY, _lsAutoFollow ? '1' : '0');
      } catch {}
      pfSyncAutoFollowUi();
    };
    window.lsToggleAutoFollow = function lsToggleAutoFollow() {
      window.lsSetAutoFollow(!_lsAutoFollow);
      pfToast(_lsAutoFollow ? 'Auto-Follow ON  -  battles & zones will auto-scroll' : 'Auto-Follow OFF', 'info');
    };

    function pfScrollToGuideAnchor(anchorId, flashClass, extraElId) {
      if (!anchorId) {
        return false;
      }
      const clean = String(anchorId).replace(/^#/, '');
      const curView = document.documentElement.dataset.view || 'guide';
      if (curView !== 'guide') {
        scrollToAnchor(clean, { behavior: scrollBehavior(), flashClass: flashClass || 'ls-battle-hi' });
        setTimeout(() => {
          const t = document.getElementById(extraElId || clean) || document.querySelector(`#${clean}`);
          if (t && flashClass) {
            t.classList.remove(flashClass);
            void t.offsetWidth;
            t.classList.add(flashClass);
            setTimeout(() => {
              t.classList.remove(flashClass);
            }, 1900);
          }
        }, 260);
        return true;
      }
      const ok = scrollToAnchor(clean, { behavior: scrollBehavior(), flashClass: flashClass || 'ls-battle-hi' });
      if (extraElId && extraElId !== clean) {
        setTimeout(() => {
          const sub = document.querySelector(`#${extraElId}`);
          if (sub && flashClass) {
            sub.classList.remove(flashClass);
            void sub.offsetWidth;
            sub.classList.add(flashClass);
            setTimeout(() => {
              sub.classList.remove(flashClass);
            }, 1900);
          }
        }, 120);
      }
      return ok;
    }

    function pfScrollToActiveBattle(battleMsg, force) {
      if (!battleMsg) {
        return false;
      }
      if (!force && !_lsAutoFollow) {
        return false;
      }
      const sync = PF_DATA.sync || {};
      if (battleMsg.kind === 'trainer' && Array.isArray(battleMsg.trainers) && battleMsg.trainers[0]) {
        const tid = Number(battleMsg.trainers[0]);
        const bossInfo = (sync.tidToBoss || {})[String(tid)];
        const tr = getTrainers()[String(tid)];
        const name = bossInfo?.[1] || tr?.n || `Trainer #${tid}`;
        const zoneAnchor = battleMsg.zoneId == null ? '' : PF_DATA.zones[String(battleMsg.zoneId)]?.[1] || '';
        const targetAnchor = bossInfo?.[2] || tr?.a || (tr?.z ? `zone-${tr.z}` : zoneAnchor);
        if (targetAnchor) {
          pfScrollToGuideAnchor(targetAnchor, 'ls-battle-hi', `tr-${tid}`);
          pfToast(`Battle vs ${name}  -  scrolled to guide!`, 'info');
          return true;
        }
        if (tr) {
          openTrainerModal(tid);
          pfToast(`Battle vs ${name}  -  opened battle scout!`, 'info');
          return true;
        }
      } else if (battleMsg.kind === 'wild' && Array.isArray(battleMsg.opponents) && battleMsg.opponents[0]) {
        const opp = battleMsg.opponents[0];
        const dexMon = dexLookup(opp.species, opp.form || 0);
        const zid = battleMsg.zoneId == null ? PF.zoneId : battleMsg.zoneId;
        const zInfo = zid == null ? null : PF_DATA.zones[String(zid)];
        if ((document.documentElement.dataset.view || 'guide') === 'guide' && dexMon) {
          const zEl = zInfo?.[1] ? document.getElementById(zInfo[1]) : null;
          const chip = zEl ? zEl.querySelector(`[data-dex="${dexMon.i}"]`) : null;
          if (chip) {
            chip.classList.remove('ls-wild-hi');
            void chip.offsetWidth;
            chip.classList.add('ls-wild-hi');
            setTimeout(() => {
              chip.classList.remove('ls-wild-hi');
            }, 2200);
          }
        }
      }
      return false;
    }

    function applySyncedProfile(next, label, opts) {
      const o = opts || {};
      const prevCaught = new Set(PF.caughtIds || []);
      const prevShiny = new Set(PF.shinySpeciesIds || []);
      const prevBadges = (PF.unovaBadgeMask || 0) | ((PF.johtoBadgeMask || 0) << 8);
      const visSet = new Set(PF.visitedZones || []);
      if (next.zoneId != null) {
        visSet.add(Number(next.zoneId));
      }
      if (PF.zoneId != null) {
        visSet.add(Number(PF.zoneId));
      }
      const flagSet = new Set(next.activeFlags || PF.activeFlags || []);
      const mergedVars = Object.assign({}, PF.workVars || {}, next.workVars || {});
      const mergedGrottoMask = ((PF.grottoVisitedMask || 0) | (next.grottoVisitedMask || 0)) >>> 0;
      const tradeSet = new Set([...(PF.completedTradeIds || []), ...(next.completedTradeIds || [])]);

      Object.assign(PF, {
        source: next.source || PF.source,
        trainer: next.trainer || PF.trainer,
        tid: next.tid == null ? PF.tid : next.tid,
        sid: next.sid == null ? PF.sid : next.sid,
        gender: next.gender == null ? PF.gender : next.gender,
        playSeconds: next.playSeconds == null ? PF.playSeconds : next.playSeconds,
        money: next.money == null ? PF.money : next.money,
        difficulty: next.difficulty || PF.difficulty,
        starter: next.starter || PF.starter,
        zoneId: next.zoneId == null ? PF.zoneId : next.zoneId,
        season: next.season == null ? PF.season : next.season,
        unovaBadgeMask: next.unovaBadgeMask == null ? PF.unovaBadgeMask : next.unovaBadgeMask,
        johtoBadgeMask: next.johtoBadgeMask == null ? PF.johtoBadgeMask : next.johtoBadgeMask,
        firstLeague: next.firstLeague == null ? PF.firstLeague : !!next.firstLeague,
        johtoLeague: next.johtoLeague == null ? PF.johtoLeague : !!next.johtoLeague,
        caughtIds: next.caughtIds || PF.caughtIds,
        seenIds: next.seenIds || PF.seenIds,
        shinySpeciesIds: next.shinySpeciesIds || PF.shinySpeciesIds,
        ownedForms: next.ownedForms || PF.ownedForms,
        ownedItemIds: next.ownedItemIds || PF.ownedItemIds,
        trainerWins: next.trainerWins || PF.trainerWins,
        activeFlags: [...flagSet],
        workVars: mergedVars,
        grottoVisitedMask: mergedGrottoMask,
        completedTradeIds: [...tradeSet],
        visitedZones: [...visSet],
        party: next.party || PF.party,
        boxes: next.boxes && Object.keys(next.boxes).length > 0 ? next.boxes : PF.boxes,
        boxesTotal: next.boxesTotal || PF.boxesTotal || 40,
        hallCount: next.hallCount == null ? PF.hallCount : next.hallCount,
        rematchStatus: next.rematchStatus || PF.rematchStatus || null,
        schoolComplete: next.schoolComplete == null ? !!PF.schoolComplete : !!next.schoolComplete,
      });

      // Advance persistent Icirrus Shadow Triad 3-fight chain tracker
      if (next.shadowSnapshot || next.shadowPpUp) {
        PF.shadowTracker = advanceShadowTracker(
          {
            identity: next.shadowIdentity || null,
            snapshot: next.shadowSnapshot || null,
            sequence: next.sequence ?? null,
            playSeconds: PF.playSeconds ?? null,
            ppUpCollected: Boolean(next.shadowPpUp) || flagSet.has(0x05_2b),
          },
          PF.shadowTracker || null,
        );
      }

      // Session Diff Journal
      const newCatches = (PF.caughtIds || []).filter((id) => !prevCaught.has(id));
      const newShinies = (PF.shinySpeciesIds || []).filter((id) => !prevShiny.has(id));
      const curBadges = (PF.unovaBadgeMask || 0) | ((PF.johtoBadgeMask || 0) << 8);
      if (prevCaught.size > 0 && newCatches.length > 0) {
        const names = newCatches
          .slice(0, 5)
          .map((id) => DEX_BASE_BY_ID.get(id)?.n || `#${id}`)
          .join(', ');
        addJournal(
          '🎯',
          `+${newCatches.length} new Pokédex catch${newCatches.length > 1 ? 'es' : ''}: ${names}${newCatches.length > 5 ? '…' : ''}`,
        );
      } else if (label) {
        addJournal(next.source === 'livesync' ? '📡' : '💾', label);
      }
      if (prevShiny.size > 0 && newShinies.length > 0) {
        const names = newShinies.map((id) => DEX_BASE_BY_ID.get(id)?.n || `#${id}`).join(', ');
        addJournal('✨', `New Shiny registered: ${names}!`);
      }
      if (prevBadges !== curBadges && prevBadges !== 0) {
        addJournal(
          '🏅',
          `Gym Badges updated (${popcount(PF.unovaBadgeMask)} Unova · ${popcount(PF.johtoBadgeMask)} Johto)`,
        );
      }

      // Non-destructively sync ALL ROM-exact checklists: Dex, Shinies, Flags, Work Vars, Items/TMs, Grottos, Trades, Gifts, Secrets, Bosses, Events & Objectives!
      const sync = PF_DATA.sync || {};
      const newlyAdded = [];
      const newlyLabels = [];

      // 1. Caught species & trackable forms + Legendary / Static / Gift / Secret checklists
      for (const id of PF.caughtIds || []) {
        const b = DEX_BASE_BY_ID.get(id);
        if (b && !b.m && !b.nt) {
          pfMarkTrk('mon:' + b.i, b.n, newlyAdded, newlyLabels);
        }
        pfMarkPairList((sync.spToTrk || {})[String(id)], newlyAdded, newlyLabels);
      }
      for (const fk of PF.ownedForms || []) {
        const p = DEX_BY_SF.get(fk);
        if (p && !p.m && !p.nt) {
          pfMarkTrk('mon:' + p.i, p.n, newlyAdded, newlyLabels);
        }
        pfMarkPairList((sync.spToTrk || {})[fk], newlyAdded, newlyLabels);
      }
      for (const shId of PF.shinySpeciesIds || []) {
        pfMarkPairList((sync.shinyToTrk || {})[String(shId)], newlyAdded, newlyLabels);
      }

      // 2. Badges & League Champion clears -> Gym Leaders & Champions
      PF_DATA.unovaBadgeSlugs.forEach((slug, i) => {
        if (PF.unovaBadgeMask & (1 << i)) {
          pfMarkTrk('boss:' + slug, UNOVA_BADGES[i]?.[1] || slug, newlyAdded, newlyLabels);
        }
      });
      PF_DATA.johtoBadgeSlugs.forEach((slug, i) => {
        if (PF.johtoBadgeMask & (1 << i)) {
          pfMarkTrk('boss:' + slug, JOHTO_BADGES[i]?.[1] || slug, newlyAdded, newlyLabels);
        }
      });
      if (PF.firstLeague) {
        pfMarkTrk('boss:iris', 'Champion Iris', newlyAdded, newlyLabels);
      }
      if (PF.johtoLeague) {
        pfMarkTrk('boss:lance', 'Champion Lance', newlyAdded, newlyLabels);
      }

      // 3. Defeated Trainers -> Milestone Bosses, Rivals, Every Guide Trainer & Trainer-linked Story Events
      for (const tid of PF.trainerWins || []) {
        const bInfo = (sync.tidToBoss || {})[String(tid)];
        if (bInfo) {
          pfMarkTrk(`boss:${bInfo[0]}`, bInfo[1], newlyAdded, newlyLabels);
        } else {
          const tk = typeof window.trkKeyForTid === 'function' ? window.trkKeyForTid(tid) : `tr:${tid}`;
          const trRec = typeof getTrainers === 'function' ? getTrainers()[String(tid)] : null;
          pfMarkTrk(tk, trRec?.n || `Trainer #${tid}`, newlyAdded, newlyLabels);
        }
        pfMarkPairList((sync.tidToEv || {})[String(tid)], newlyAdded, newlyLabels);
      }

      // 4. ROM Event Flags -> Overworld Item Balls, Hidden Items, Gifts, Trades, Secrets, Static Encounters & Grottos
      for (const fl of flagSet) {
        pfMarkPairList((sync.flagToTrk || {})[String(fl)], newlyAdded, newlyLabels);
      }

      // 5. ROM Work Variables -> Var-backed Gifts (Cosmog, Poipole, Kubfu, Dratini) & Secrets (Tyranitar, Musharna)
      for (const [vid, val] of Object.entries(mergedVars)) {
        pfEvalWorkVar(vid, val, newlyAdded, newlyLabels);
      }

      // 5b. Extended Special Boss, Cameo, Evil-Team, Johto & BB2 Item/TM Flag/WorkVar Rules (~150 rules)
      const specEval = evaluateSpecialRules(flagSet, mergedVars);
      PF.specialMatchedIds = specEval.matchedIds;
      for (const [tk, lbl] of specEval.trkUpdates) {
        pfMarkTrk(tk, lbl, newlyAdded, newlyLabels);
      }

      // 6. Owned Bag / Extended TM / Held Items -> All 125 TMs, 324 Reference Key Items/Mega Stones & Unique Pickups
      for (const iid of PF.ownedItemIds || []) {
        pfMarkPairList((sync.itemToTrk || {})[String(iid)], newlyAdded, newlyLabels);
      }

      // 6b. Mega Stone / form auto-complete: stone owned + base species caught
      {
        const ownedSet = new Set(PF.ownedItemIds || []);
        const caughtNow = pfGetMergedCaughtSet();
        for (const [iidStr, ms] of Object.entries(PF_DATA.megaStones || {})) {
          if (!ms || ms[2]) {
            continue;
          } // Skip G-Max entries (no stone checklist row)
          if (!ownedSet.has(Number(iidStr)) || !caughtNow.has(ms[0])) {
            continue;
          }
          const slug = String(ms[3] || '')
            .toLowerCase()
            .replaceAll(/[^a-z0-9]/g, '');
          if (slug) {
            pfMarkTrk('ki_app:megastones:' + slug, ms[3], newlyAdded, newlyLabels);
          }
        }
      }

      // 7. All 20 Hidden Grottos (Appendix B gr:0..19 + Map G1/G2 pins)
      for (let gid = 0; gid < 20; gid++) {
        if (mergedGrottoMask & (1 << gid)) {
          pfMarkPairList((sync.grottoToTrk || {})[String(gid)], newlyAdded, newlyLabels);
        }
      }

      // 8. All 35 In-Game & Xtransceiver (Yancy/Curtis) Trades (trade:0..34)
      for (const trId of tradeSet) {
        pfMarkPairList((sync.tradeIdToTrk || {})[String(trId)], newlyAdded, newlyLabels);
      }

      // 9. Unova Starter Gift Card & Aspertia Map Pin
      if (PF.starter) {
        pfMarkStarterChosen(PF.starter, newlyAdded, newlyLabels);
      }

      // 10. Chapter Objectives & Story Events
      pfSyncChapterObjectives(newlyAdded, newlyLabels);
      pfSyncStoryEventsFromProgress(newlyAdded, newlyLabels);

      if (newlyAdded.length > 0) {
        pfCommitTrkUpdates(newlyAdded);
        if (!o.silent) {
          const preview = newlyLabels.slice(0, 3).join(', ');
          const more = newlyAdded.length > 3 ? ` (+${newlyAdded.length - 3} more)` : '';
          pfToast(`Synced ${newlyAdded.length} guide item${newlyAdded.length > 1 ? 's' : ''}: ${preview}${more}`, 'ok');
        }
      }
      if (
        PF.difficulty &&
        typeof setDifficulty === 'function' &&
        document.documentElement.dataset.diff !== PF.difficulty
      ) {
        setDifficulty(PF.difficulty);
      }
      if (PF.starter && typeof setStarter === 'function' && document.documentElement.dataset.starter !== PF.starter) {
        setStarter(PF.starter);
      }
      if (PF.season != null && PF.season >= 0 && PF.season <= 3 && typeof window.setGuideSeason === 'function') {
        window.setGuideSeason(PF.season);
      }

      savePfState();
      pfRenderAll();
      pfSyncTopDot();
      return newlyAdded.length;
    }

    function popcount(n) {
      let c = 0;
      let x = n | 0;
      while (x) {
        x &= x - 1;
        c++;
      }
      return c;
    }

    function parseHexBitmap(hex, startId, maxBits) {
      const out = [];
      if (!hex || typeof hex !== 'string') {
        return out;
      }
      const len = Math.min(hex.length >>> 1, Math.ceil(maxBits / 8));
      for (let bi = 0; bi < len; bi++) {
        const byte = Number.parseInt(hex.slice(bi * 2, bi * 2 + 2), 16);
        if (!byte) {
          continue;
        }
        for (let b = 0; b < 8; b++) {
          if (byte & (1 << b)) {
            const id = startId + bi * 8 + b;
            if (id <= startId + maxBits) {
              out.push(id);
            }
          }
        }
      }
      return out;
    }

    // =========================================================================
    // 3. 3DS C-Gear LiveSync WebSocket + HTTP Client (Direct LAN TLS / Cloud / LAN)
    // =========================================================================
    let _ws = null;
    let _wsConnSeq = 0;
    let _wsDiscovering = false;
    let _wsHost = '';
    let _wsIntentional = false;
    let _wsMode = 'lan';
    let _wsResolvedUrl = '';
    let _wsRetryMs = 1500;
    let _wsRetryTimer = null;

    function lsIsHttpsPage() {
      try {
        return location.protocol === 'https:';
      } catch {
        return false;
      }
    }
    function lsRelayBase() {
      return typeof ucBase === 'function' ? ucBase() : 'https://unova-link.arcanus-studio.workers.dev';
    }
    function lsResolveOpts() {
      return { isHttps: lsIsHttpsPage(), relayBaseUrl: lsRelayBase() };
    }
    function lsDefaultIdleMsg() {
      return lsIsHttpsPage()
        ? 'Ready · Tap Connect to find pokebw.local on Wi-Fi, scan QR, or enter IP / Cloud Token'
        : 'Ready · Ensure 3DS & browser are on the same Wi-Fi';
    }
    function lsCloudWsForToken(rawTok) {
      return cloudWsForToken(rawTok, lsRelayBase());
    }
    function lsExtractCloudToken(str) {
      return extractCloudToken(str);
    }
    function lsIsLoopbackWs(url) {
      return isLoopbackWsUrl(url);
    }
    function lsHttpBase() {
      const wsUrl = lsWsUrl();
      const fallback = _wsHost || document.querySelector('#ls-host-input')?.value || 'pokebw.local:8765';
      return httpBaseFromWsUrl(wsUrl, fallback);
    }
    function lsWsUrl(rawOverride) {
      if (rawOverride == null && _wsResolvedUrl) {
        return _wsResolvedUrl;
      }
      if (window.POKEBW_LIVESYNC_WS && !_wsHost && rawOverride == null) {
        return window.POKEBW_LIVESYNC_WS;
      }
      const raw = (
        rawOverride == null ? _wsHost || document.getElementById('ls-host-input')?.value || '' : rawOverride
      ).trim();
      return resolveLiveSyncWsUrl(raw, lsResolveOpts());
    }
    async function lsDiscoverLanDevice(preferredMdns) {
      try {
        const data = await Effect.runPromise(deviceJson(lanDiscoverUrl(preferredMdns || '', lsRelayBase()), 4000));
        return selectDiscoveredLanDevice(data, preferredMdns || '');
      } catch {
        return null;
      }
    }
    function lsSetUi(state, msg) {
      const pill = document.querySelector('#ls-status-pill');
      const btn = document.querySelector('#ls-connect-btn');
      const msgEl = document.querySelector('#ls-msg');
      const snapBtn = document.querySelector('#ls-snap-btn');
      const boxBtn = document.querySelector('#ls-boxes-btn');
      const dlBtn = document.querySelector('#ls-dl-sav-btn');
      const liveTools = document.querySelector('#pf-ls-live-tools');
      const lsCard = document.querySelector('#pf-ls-card');
      const liveBar = document.querySelector('#ls-live-bar');
      const isRetrying = state === 'error' && Boolean(_ws || _wsRetryTimer || _wsDiscovering);
      if (pill) {
        pill.className = `pf-pill ${
          state === 'live' ? 'is-ok' : state === 'connecting' ? 'is-warn' : state === 'error' ? 'is-err' : ''
        }`;
        pill.textContent =
          state === 'live'
            ? '● Live'
            : state === 'connecting'
              ? 'Connecting…'
              : state === 'error'
                ? isRetrying
                  ? 'Retrying…'
                  : 'Offline'
                : 'Offline';
      }
      const activeConn = state === 'live' || state === 'connecting' || isRetrying;
      if (btn) {
        btn.textContent = activeConn ? 'Disconnect' : 'Connect';
        btn.classList.toggle('is-disconnect', activeConn);
        btn.classList.toggle('pf-emerald', !activeConn);
      }
      if (msgEl && msg !== undefined) {
        msgEl.textContent = msg || lsDefaultIdleMsg();
      }
      const on = state === 'live';
      if (lsCard) {
        lsCard.dataset.lsState = state || 'idle';
        lsCard.classList.toggle('is-live', on);
        lsCard.classList.toggle('is-connecting', state === 'connecting' || isRetrying);
      }
      if (liveTools) {
        liveTools.hidden = !on;
      }
      if (snapBtn) {
        snapBtn.disabled = !on;
      }
      if (boxBtn) {
        boxBtn.disabled = !on;
      }
      if (dlBtn) {
        dlBtn.disabled = !on;
      }
      if (liveBar) {
        liveBar.hidden = !on;
      }
      document.body.classList.toggle('ls-bar-open', Boolean(on));
      pfSyncTopDot(isRetrying ? 'connecting' : state);
    }

    function lsHandleSnapshot(s) {
      if (!s || s.inGame === false) {
        lsSetUi('live', 'Connected to 3DS  -  waiting on title screen for save load…');
        return;
      }
      const caught = new Set();
      const seen = new Set();
      const shiny = new Set();
      const forms = new Set();
      const items = new Set();
      const dex = s.dex || {};
      if (dex.vanilla) {
        parseHexBitmap(dex.vanilla.caughtHex, 1, 649).forEach((id) => {
          caught.add(id);
          seen.add(id);
        });
        parseHexBitmap(dex.vanilla.seenMaleHex, 1, 649).forEach((id) => seen.add(id));
        parseHexBitmap(dex.vanilla.seenFemaleHex, 1, 649).forEach((id) => seen.add(id));
        parseHexBitmap(dex.vanilla.seenShinyMaleHex, 1, 649).forEach((id) => {
          seen.add(id);
          shiny.add(id);
        });
        parseHexBitmap(dex.vanilla.seenShinyFemaleHex, 1, 649).forEach((id) => {
          seen.add(id);
          shiny.add(id);
        });
      }
      if (dex.extended) {
        parseHexBitmap(dex.extended.caughtHex, 0, 1232).forEach((rawId) => {
          const id = normBb2InternalSpecies(rawId);
          if (id > 0) {
            caught.add(id);
            seen.add(id);
          }
        });
        parseHexBitmap(dex.extended.seenMaleHex, 0, 1232).forEach((rawId) => {
          const id = normBb2InternalSpecies(rawId);
          if (id > 0) {
            seen.add(id);
          }
        });
        parseHexBitmap(dex.extended.seenFemaleHex, 0, 1232).forEach((rawId) => {
          const id = normBb2InternalSpecies(rawId);
          if (id > 0) {
            seen.add(id);
          }
        });
        parseHexBitmap(dex.extended.seenShinyMaleHex, 0, 1232).forEach((rawId) => {
          const id = normBb2InternalSpecies(rawId);
          if (id > 0) {
            seen.add(id);
            shiny.add(id);
          }
        });
        parseHexBitmap(dex.extended.seenShinyFemaleHex, 0, 1232).forEach((rawId) => {
          const id = normBb2InternalSpecies(rawId);
          if (id > 0) {
            seen.add(id);
            shiny.add(id);
          }
        });
        for (const f of dex.extended.forms || []) {
          const fSp = normBb2InternalSpecies(f.species);
          if (!fSp) {
            continue;
          }
          const mask = (f.normalMask || 0) | (f.shinyMask || 0);
          for (let b = 0; b < 32; b++) {
            if (mask & (1 << b)) {
              forms.add(fSp + '-' + b);
            }
          }
          if (f.shinyMask) {
            shiny.add(fSp);
          }
        }
      }
      if (s.bag && typeof s.bag === 'object') {
        for (const [k, qty] of Object.entries(s.bag)) {
          if (Number(qty) > 0) {
            items.add(Number(k));
          }
        }
      }
      if (s.extraTmHex) {
        parseHexBitmap(s.extraTmHex, 1024, 128).forEach((id) => items.add(id));
      }
      const own = s.ownedSummary || {};
      (own.shinies || []).forEach((x) => {
        const sp = normWireSpecies(x.species);
        if (sp) {
          shiny.add(sp);
        }
      });
      (own.forms || []).forEach((x) => {
        const sp = normWireSpecies(x.species);
        if (sp && x.form > 0) {
          forms.add(sp + '-' + x.form);
        }
      });
      (own.pcHeldItems || []).forEach((iid) => {
        if (iid > 0) {
          items.add(iid);
        }
      });
      (s.party || []).forEach((m) => {
        const sp = normWireSpecies(m.species);
        if (sp) {
          m.species = sp;
        }
        if (m.heldItem > 0) {
          items.add(m.heldItem);
        }
        if (m.shiny && sp) {
          shiny.add(sp);
        }
        if (m.form > 0 && sp) {
          forms.add(sp + '-' + m.form);
        }
      });
      for (const iid of items) {
        const ms = PF_DATA.megaStones[String(iid)];
        if (ms) {
          forms.add(ms[0] + '-' + ms[1]);
        }
      }

      const trWins = new Set();
      const activeFlags = new Set();
      let grottoVisitedMask = 0;
      const addFlagBit = (fid) => {
        activeFlags.add(fid);
        const trId = trainerIdFromFlag(fid);
        if (trId) {
          trWins.add(trId);
        }
        if (fid >= 2640 && fid <= 2659) {
          grottoVisitedMask |= 1 << (fid - 2640);
        }
      };
      if (s.flags?.standardHex) {
        parseHexBitmap(s.flags.standardHex, 0, 3072).forEach(addFlagBit);
      }
      if (s.flags?.extHex) {
        parseHexBitmap(s.flags.extHex, 0x30_00, 1024).forEach(addFlagBit);
      }
      if (s.flags?.regionalHex) {
        parseHexBitmap(s.flags.regionalHex, 0x34_00, 3072).forEach(addFlagBit);
      }
      if (s.flags?.regionalExtraHex) {
        parseHexBitmap(s.flags.regionalExtraHex, 0x44_00, 512).forEach(addFlagBit);
      }

      // Parse EventWork vars (compact s.vars dict + fallback s.works u16 LE hex arrays)
      const workVars = {};
      const parseWorkHex = (hex, baseId) => {
        if (!hex || typeof hex !== 'string') {
          return;
        }
        const cnt = hex.length >>> 2;
        for (let i = 0; i < cnt; i++) {
          const lo = Number.parseInt(hex.slice(i * 4, i * 4 + 2), 16);
          const hi = Number.parseInt(hex.slice(i * 4 + 2, i * 4 + 4), 16);
          const val = lo | (hi << 8);
          if (val) {
            workVars[baseId + i] = val;
          }
        }
      };
      if (s.works) {
        parseWorkHex(s.works.standardHex, 0x40_00);
        parseWorkHex(s.works.extHex, 0x50_00);
        parseWorkHex(s.works.regionalHex, 0x51_00);
        parseWorkHex(s.works.highHex, 0x50_80);
      }
      if (s.vars && typeof s.vars === 'object') {
        for (const [k, v] of Object.entries(s.vars)) {
          workVars[Number(k)] = Number(v);
        }
      }

      // Hidden Grottos (s.grottos.visitedMask + currentGrottoId)
      if (s.grottos && typeof s.grottos === 'object') {
        if (s.grottos.visitedMask != null) {
          grottoVisitedMask |= Number(s.grottos.visitedMask) >>> 0;
        }
        if (s.grottos.currentGrottoId != null && s.grottos.currentGrottoId >= 0 && s.grottos.currentGrottoId < 20) {
          grottoVisitedMask |= 1 << Number(s.grottos.currentGrottoId);
        }
      }

      // In-Game & Xtransceiver Trades (s.trades)
      const completedTradeIds = new Set();
      if (s.trades && typeof s.trades === 'object') {
        const xm = Number(s.trades.xtransceiverCompletedMask || 0) >>> 0;
        for (let b = 0; b < 24; b++) {
          if (xm & (1 << b)) {
            completedTradeIds.add(b);
          }
        }
        const fm = Number(s.trades.fieldTradedMask || 0) >>> 0;
        const fMap = [[24, 25], [24, 25], [29], [30]];
        for (let b = 0; b < 4; b++) {
          if (fm & (1 << b)) {
            fMap[b].forEach((ti) => completedTradeIds.add(ti));
          }
        }
      }

      const boxes = Object.assign({}, PF.boxes);
      if (s.boxesMeta && Array.isArray(s.boxesMeta.names)) {
        s.boxesMeta.names.forEach((bn, bi) => {
          if (!boxes[bi]) {
            boxes[bi] = { name: bn || 'Box ' + (bi + 1), mons: [] };
          } else if (bn) {
            boxes[bi].name = bn;
          }
        });
      }

      _activeBattle = s.activeBattle || s.battle || null;
      applySyncedProfile(
        {
          source: 'livesync',
          trainer: s.trainer?.name || 'Trainer',
          tid: s.trainer?.tid ?? 0,
          sid: s.trainer?.sid ?? 0,
          gender: s.trainer?.gender ?? 0,
          playSeconds: s.trainer?.playSeconds ?? 0,
          difficulty: s.difficulty || null,
          starter: s.starter || null,
          zoneId: s.zoneId == null ? null : s.zoneId,
          season: s.season == null ? null : s.season,
          unovaBadgeMask: s.badges?.unovaMask ?? 0,
          johtoBadgeMask: s.badges?.johtoMask ?? 0,
          firstLeague: Boolean(s.badges?.firstLeague),
          johtoLeague: Boolean(s.badges?.johtoLeague),
          caughtIds: [...caught].sort((a, b) => a - b),
          seenIds: [...seen].sort((a, b) => a - b),
          shinySpeciesIds: [...shiny].sort((a, b) => a - b),
          ownedForms: [...forms],
          ownedItemIds: [...items],
          trainerWins: [...trWins],
          activeFlags: [...activeFlags],
          workVars,
          grottoVisitedMask,
          completedTradeIds: [...completedTradeIds],
          party: s.party || [],
          boxes,
          boxesTotal: s.boxesMeta?.total || 40,
        },
        `Synced live 3DS snapshot (${s.trainer?.name || 'Trainer'})`,
      );
      pfUpdateLiveBar();
      if (_activeBattle && _lsAutoFollow) {
        pfScrollToActiveBattle(_activeBattle, false);
      }
    }

    function lsHandleMessage(ev) {
      let msg;
      try {
        msg = JSON.parse(ev.data);
      } catch {
        return;
      }
      if (!msg?.type) {
        return;
      }
      const sync = PF_DATA.sync || {};
      switch (msg.type) {
        case 'hello': {
          const prefix =
            _wsMode === 'lan-tls' ? 'Direct LAN TLS · ' : _wsMode === 'cloud' ? 'Cloud Mirror · ' : 'Connected to ';
          lsSetUi(
            'live',
            `${prefix}${msg.hostname || '3DS'} (${msg.game || 'boundless-b2'}, ${msg.boxCount || 40} boxes)`,
          );
          break;
        }
        case 'snapshot': {
          lsHandleSnapshot(msg);
          break;
        }
        case 'zone_changed': {
          PF.zoneId = msg.zoneId;
          const vis = new Set(PF.visitedZones || []);
          if (msg.zoneId != null) {
            vis.add(Number(msg.zoneId));
          }
          PF.visitedZones = [...vis];
          const newlyAdded = [];
          const newlyLabels = [];
          pfSyncChapterObjectives(newlyAdded, newlyLabels);
          if (newlyAdded.length > 0) {
            pfCommitTrkUpdates(newlyAdded);
            pfToast(`Objective reached: ${newlyLabels[0]}`, 'ok');
          }
          savePfState();
          pfUpdateLiveBar();
          pfRenderHeaderCard();
          addJournal('📍', `Entered ${pfZoneName(msg.zoneId)}`);
          if (_lsAutoFollow && (document.documentElement.dataset.view || 'guide') === 'guide') {
            pfJumpLiveZone();
          }
          break;
        }
        case 'difficulty_changed': {
          PF.difficulty = msg.difficulty;
          if (typeof setDifficulty === 'function') {
            setDifficulty(msg.difficulty);
          }
          savePfState();
          pfRenderHeaderCard();
          addJournal('🎚', `Difficulty changed to ${msg.difficulty}`);
          break;
        }
        case 'starter_chosen': {
          PF.starter = msg.starter;
          if (typeof setStarter === 'function') {
            setStarter(msg.starter);
          }
          const newlyAdded = [];
          const newlyLabels = [];
          pfMarkStarterChosen(msg.starter, newlyAdded, newlyLabels);
          pfSyncChapterObjectives(newlyAdded, newlyLabels);
          if (newlyAdded.length > 0) {
            pfCommitTrkUpdates(newlyAdded);
            pfToast(`Starter chosen: ${msg.starter}  -  gift & objective checked!`, 'ok');
          }
          savePfState();
          pfRenderHeaderCard();
          addJournal('🌱', `Starter chosen: ${msg.starter}`);
          break;
        }
        case 'badge_earned': {
          if (msg.unovaMask != null) {
            PF.unovaBadgeMask = msg.unovaMask;
          }
          if (msg.johtoMask != null) {
            PF.johtoBadgeMask = msg.johtoMask;
          }
          const badgeIdx = Math.max(0, Number(msg.badge || 1) - 1);
          const bList = String(msg.region || '').toLowerCase() === 'johto' ? JOHTO_BADGES : UNOVA_BADGES;
          const bName = bList[badgeIdx]?.[0] || `#${msg.badge || ''}`;
          applySyncedProfile(PF, `Earned ${bName} Badge!`, { silent: true });
          pfToast(`Earned ${bName} Badge  -  Gym & chapter milestones checked!`, 'ok');
          break;
        }
        case 'flag_changed': {
          const fid = Number(msg.flagId || 0);
          if (fid > 0 && msg.value) {
            const fls = new Set(PF.activeFlags || []);
            fls.add(fid);
            PF.activeFlags = [...fls];
            const newlyAdded = [];
            const newlyLabels = [];
            pfMarkPairList((sync.flagToTrk || {})[String(fid)], newlyAdded, newlyLabels);
            if (fid >= 2640 && fid <= 2659) {
              const gid = fid - 2640;
              PF.grottoVisitedMask = ((PF.grottoVisitedMask || 0) | (1 << gid)) >>> 0;
              pfMarkPairList((sync.grottoToTrk || {})[String(gid)], newlyAdded, newlyLabels);
            }
            const tid = trainerIdFromFlag(fid);
            if (tid > 0) {
              const tw = new Set(PF.trainerWins || []);
              tw.add(tid);
              PF.trainerWins = [...tw];
              const bInfo = (sync.tidToBoss || {})[String(tid)];
              if (bInfo) {
                pfMarkTrk(`boss:${bInfo[0]}`, bInfo[1], newlyAdded, newlyLabels);
              } else {
                const tk = typeof window.trkKeyForTid === 'function' ? window.trkKeyForTid(tid) : `tr:${tid}`;
                const trRec = typeof getTrainers === 'function' ? getTrainers()[String(tid)] : null;
                pfMarkTrk(tk, trRec?.n || `Trainer #${tid}`, newlyAdded, newlyLabels);
              }
              pfMarkPairList((sync.tidToEv || {})[String(tid)], newlyAdded, newlyLabels);
            }
            if (fid === 2400) {
              PF.firstLeague = true;
              pfMarkTrk('boss:iris', 'Champion Iris', newlyAdded, newlyLabels);
            }
            if (fid === 0x35_2b) {
              PF.johtoLeague = true;
              pfMarkTrk('boss:lance', 'Champion Lance', newlyAdded, newlyLabels);
            }
            pfSyncChapterObjectives(newlyAdded, newlyLabels);
            pfSyncStoryEventsFromProgress(newlyAdded, newlyLabels);
            savePfState();
            if (newlyAdded.length > 0) {
              pfCommitTrkUpdates(newlyAdded);
              pfRenderKpis();
              const lbl = newlyLabels[0] || newlyAdded[0];
              addJournal('✓', `Auto-checked: ${lbl}`);
              pfToast(`Auto-checked: ${lbl}`, 'ok');
            }
          }
          break;
        }
        case 'work_changed':
        case 'var_changed': {
          const vid = Number(msg.varId == null ? msg.workId || 0 : msg.varId);
          const val = Number(msg.value || 0);
          if (vid > 0) {
            PF.workVars = Object.assign({}, PF.workVars || {}, { [vid]: val });
            const newlyAdded = [];
            const newlyLabels = [];
            pfEvalWorkVar(vid, val, newlyAdded, newlyLabels);
            // Xtransceiver Yancy/Curtis counter (0x4189)
            if (vid === 0x41_89) {
              const xBase = PF.gender === 1 ? 12 : 0;
              const prev = Number(msg.oldValue == null ? 0 : msg.oldValue);
              const doneIdx = val > 0 ? val - 1 : prev === 11 ? 11 : -1;
              if (doneIdx >= 0 && doneIdx < 12) {
                const tId = xBase + doneIdx;
                const ts = new Set(PF.completedTradeIds || []);
                ts.add(tId);
                PF.completedTradeIds = [...ts];
                pfMarkPairList((sync.tradeIdToTrk || {})[String(tId)], newlyAdded, newlyLabels);
              }
            }
            savePfState();
            if (newlyAdded.length > 0) {
              pfCommitTrkUpdates(newlyAdded);
              pfRenderKpis();
              const lbl = newlyLabels[0] || newlyAdded[0];
              addJournal('✓', `Auto-checked: ${lbl}`);
              pfToast(`Auto-checked: ${lbl}`, 'ok');
            }
          }
          break;
        }
        case 'grotto_visited': {
          const gid = Number(msg.grottoId);
          const mask = msg.visitedMask == null ? (gid >= 0 && gid < 20 ? 1 << gid : 0) : Number(msg.visitedMask) >>> 0;
          PF.grottoVisitedMask = ((PF.grottoVisitedMask || 0) | mask) >>> 0;
          const newlyAdded = [];
          const newlyLabels = [];
          for (let g = 0; g < 20; g++) {
            if (PF.grottoVisitedMask & (1 << g)) {
              pfMarkPairList((sync.grottoToTrk || {})[String(g)], newlyAdded, newlyLabels);
            }
          }
          savePfState();
          if (newlyAdded.length > 0) {
            pfCommitTrkUpdates(newlyAdded);
            pfRenderKpis();
            const lbl = newlyLabels[0] || `Hidden Grotto #${gid}`;
            addJournal('🌿', `Visited ${lbl}  -  checked off!`);
            pfToast(`${lbl}  -  checked off!`, 'ok');
          }
          break;
        }
        case 'npc_trade_completed': {
          const tid = Number(msg.tradeId);
          const newlyAdded = [];
          const newlyLabels = [];
          if (Number.isFinite(tid) && tid >= 0) {
            const ts = new Set(PF.completedTradeIds || []);
            ts.add(tid);
            PF.completedTradeIds = [...ts];
            pfMarkPairList((sync.tradeIdToTrk || {})[String(tid)], newlyAdded, newlyLabels);
          }
          const sp = normWireSpecies(msg.species);
          if (sp > 0) {
            const c = new Set(PF.caughtIds || []);
            const sn = new Set(PF.seenIds || []);
            c.add(sp);
            sn.add(sp);
            PF.caughtIds = [...c].sort((a, b) => a - b);
            PF.seenIds = [...sn].sort((a, b) => a - b);
            const b = DEX_BASE_BY_ID.get(sp);
            if (b && !b.m && !b.nt) {
              pfMarkTrk('mon:' + b.i, b.n, newlyAdded, newlyLabels);
            }
            pfMarkPairList((sync.spToTrk || {})[String(sp)], newlyAdded, newlyLabels);
          }
          savePfState();
          if (newlyAdded.length > 0) {
            pfCommitTrkUpdates(newlyAdded);
            pfRenderKpis();
            const lbl = newlyLabels[0] || `Trade #${tid}`;
            addJournal('⇄', `Completed ${lbl}  -  checked off!`);
            pfToast(`${lbl}  -  checked off!`, 'ok');
          }
          break;
        }
        case 'script_started': {
          // Optional cutscene/story-event tracking: if zone has a non-trainer story event, highlight/sync gracefully
          if (msg.zoneId != null && PF.zoneId !== msg.zoneId) {
            PF.zoneId = msg.zoneId;
            pfUpdateLiveBar();
          }
          break;
        }
        case 'party_changed': {
          PF.party = msg.party || [];
          savePfState();
          pfRenderParty();
          break;
        }
        case 'box_data':
        case 'box_changed': {
          if (msg.box != null) {
            PF.boxes[msg.box] = { name: msg.name || 'Box ' + (msg.box + 1), mons: msg.mons || [] };
            savePfState();
            pfRenderBoxes();
          }
          break;
        }
        case 'battle_start': {
          _activeBattle = msg;
          pfUpdateLiveBar();
          if (msg.kind === 'wild' && Array.isArray(msg.opponents)) {
            shOnLiveWildEncounter(msg.opponents);
            pfScrollToActiveBattle(msg, false);
          } else if (msg.kind === 'trainer' && Array.isArray(msg.trainers) && msg.trainers[0]) {
            const tid = msg.trainers[0];
            const bInfo = (sync.tidToBoss || {})[String(tid)];
            const tn = bInfo?.[1] || getTrainers()[String(tid)]?.n || 'Trainer #' + tid;
            addJournal('⚔', `Battle started vs ${tn}`);
            pfScrollToActiveBattle(msg, false);
          }
          break;
        }
        case 'battle_end': {
          if (msg.kind === 'trainer' && msg.result === 'win' && Array.isArray(msg.trainers)) {
            const s = new Set(PF.trainerWins || []);
            const newlyAdded = [];
            const newlyLabels = [];
            msg.trainers.forEach((t) => {
              if (t > 0) {
                s.add(t);
                const bInfo = (sync.tidToBoss || {})[String(t)];
                if (bInfo) {
                  pfMarkTrk('boss:' + bInfo[0], bInfo[1], newlyAdded, newlyLabels);
                } else {
                  const tk = typeof window.trkKeyForTid === 'function' ? window.trkKeyForTid(t) : 'tr:' + t;
                  const trRec = typeof getTrainers === 'function' ? getTrainers()[String(t)] : null;
                  pfMarkTrk(tk, trRec?.n || 'Trainer #' + t, newlyAdded, newlyLabels);
                }
                pfMarkPairList((sync.tidToEv || {})[String(t)], newlyAdded, newlyLabels);
              }
            });
            PF.trainerWins = [...s];
            pfSyncChapterObjectives(newlyAdded, newlyLabels);
            savePfState();
            if (newlyAdded.length) {
              pfCommitTrkUpdates(newlyAdded);
              const lbl = newlyLabels[0] || 'Boss';
              addJournal('🏆', `Defeated ${lbl}  -  checked off!`);
              pfToast(`Defeated ${lbl}  -  checked off!`, 'ok');
            }
            pfRenderKpis();
          }
          _activeBattle = null;
          pfUpdateLiveBar();
          break;
        }
        case 'pokemon_caught':
        case 'pokemon_received':
        case 'egg_received':
        case 'egg_hatched': {
          const mon = msg.pokemon || msg;
          const sid = normWireSpecies(mon.species);
          const fmIdx = Number(mon.form || 0);
          const isSh = Boolean(mon.shiny);
          if (sid > 0) {
            const mName = dexLookup(sid, fmIdx)?.n || `#${sid}`;
            if (msg.type === 'egg_received') {
              const newlyAdded = [];
              const newlyLabels = [];
              pfMarkPairList((sync.spToTrk || {})[String(sid)], newlyAdded, newlyLabels);
              if (newlyAdded.length > 0) {
                pfCommitTrkUpdates(newlyAdded);
                pfToast(`Received ${mName} Egg  -  checked off!`, 'ok');
              }
              addJournal('🥚', `Received ${mName} Egg`);
              break;
            }
            const c = new Set(PF.caughtIds || []);
            const sn = new Set(PF.seenIds || []);
            const sh = new Set(PF.shinySpeciesIds || []);
            const fm = new Set(PF.ownedForms || []);
            c.add(sid);
            sn.add(sid);
            if (isSh) {
              sh.add(sid);
            }
            if (fmIdx > 0) {
              fm.add(sid + '-' + fmIdx);
            }
            const verb = msg.type === 'pokemon_caught' ? 'Caught' : msg.type === 'egg_hatched' ? 'Hatched' : 'Received';
            applySyncedProfile(
              {
                caughtIds: [...c].sort((a, b) => a - b),
                seenIds: [...sn].sort((a, b) => a - b),
                shinySpeciesIds: [...sh].sort((a, b) => a - b),
                ownedForms: [...fm],
              },
              `${isSh ? '✨ SHINY ' : ''}${verb} ${mName}${mon.level ? ` (Lv ${mon.level})` : ''}`,
              { silent: true },
            );
            pfToast(`${isSh ? 'SHINY ' : ''}${verb} ${mName}  -  Pokédex updated!`, 'ok');
            if (isSh) {
              shOnLiveShinyCaught(sid);
            }
          }
          break;
        }
        case 'pokemon_evolved': {
          const toSp = normWireSpecies(msg.toSpecies);
          const fromSp = normWireSpecies(msg.fromSpecies);
          if (toSp) {
            const c = new Set(PF.caughtIds || []);
            const sn = new Set(PF.seenIds || []);
            c.add(toSp);
            sn.add(toSp);
            const toNm = dexLookup(toSp, 0)?.n || `#${toSp}`;
            applySyncedProfile(
              { caughtIds: [...c], seenIds: [...sn] },
              `Evolved ${dexLookup(fromSp, 0)?.n || ''} → ${toNm}`,
              { silent: true },
            );
            pfToast(`Evolved into ${toNm}  -  Pokédex updated!`, 'ok');
          }
          break;
        }
        case 'item_obtained': {
          if (msg.itemId > 0) {
            const its = new Set(PF.ownedItemIds || []);
            its.add(msg.itemId);
            PF.ownedItemIds = [...its];
            const ms = PF_DATA.megaStones[String(msg.itemId)];
            if (ms) {
              const fm = new Set(PF.ownedForms || []);
              fm.add(ms[0] + '-' + ms[1]);
              PF.ownedForms = [...fm];
            }
            const newlyAdded = [];
            const newlyLabels = [];
            pfMarkPairList((sync.itemToTrk || {})[String(msg.itemId)], newlyAdded, newlyLabels);
            const zId = msg.zoneId != null ? msg.zoneId : PF.zoneId;
            if (zId != null) {
              const zPairs = (sync.zoneItemToTrk || {})[zId + ':' + msg.itemId] || [];
              // Check first unchecked mp: pin for this (zone, item), plus all linked ki: entries in this zone
              let checkedMp = false;
              for (const pair of zPairs) {
                if (!pair?.[0] || TRK[pair[0]]) {
                  continue;
                }
                if (pair[0].startsWith('mp:')) {
                  if (!checkedMp) {
                    pfMarkTrk(pair[0], pair[1], newlyAdded, newlyLabels);
                    checkedMp = true;
                  }
                } else {
                  pfMarkTrk(pair[0], pair[1], newlyAdded, newlyLabels);
                }
              }
            }
            const inm = PF_DATA.itemsById[String(msg.itemId)]?.[0] || 'Item #' + msg.itemId;
            if (newlyAdded.length) {
              pfCommitTrkUpdates(newlyAdded);
              pfToast(`Picked up ${inm}  -  checked off!`, 'ok');
            }
            savePfState();
            pfRenderAll();
            addJournal('🎒', `Obtained ${inm}${msg.delta > 1 ? ' ×' + msg.delta : ''}`);
          }
          break;
        }
        case 'world_state_changed': {
          if (msg.season != null) {
            const nextS = Number(msg.season);
            if (Number.isFinite(nextS) && nextS >= 0 && nextS <= 3) {
              const changed = PF.season !== nextS;
              PF.season = nextS;
              savePfState();
              if (typeof window.setGuideSeason === 'function') {
                window.setGuideSeason(nextS);
              }
              pfRenderZoneRecs();
              pfUpdateLiveBar();
              pfRenderHeaderCard();
              if (changed) {
                const sLbl = SEASON_LABELS[nextS] || 'Season ' + nextS;
                addJournal(sLbl.split(' ')[0], `Season switched to ${sLbl.split(' ').slice(1).join(' ')}`);
                pfToast(`${sLbl}  -  seasonal encounters & teams updated`, 'ok');
              }
            }
          }
          break;
        }
        case 'save_loaded': {
          addJournal('💾', '3DS save loaded  -  refreshing snapshot');
          break;
        }
      }
    }

    function lsOpenWebSocket(url, seq, displayHint) {
      if (seq !== _wsConnSeq || _wsIntentional) {
        return;
      }
      const conn = describeLiveSyncConnection(url);
      const isLanTls = conn.mode === 'lan-tls';
      const isCloud = conn.mode === 'cloud';
      const shortLbl =
        isLanTls && displayHint && displayHint !== conn.label ? `${displayHint} · ${conn.label}` : conn.label;
      _wsResolvedUrl = url;
      _wsMode = conn.mode;
      lsSetUi(
        'connecting',
        isLanTls
          ? `Connecting directly over LAN TLS (${shortLbl})…`
          : isCloud
            ? 'Connecting via Cloud Mirror (' + shortLbl + ')…'
            : 'Connecting to ' + url + '…',
      );
      let sock;
      try {
        sock = new WebSocket(url);
      } catch (error) {
        lsSetUi(
          'error',
          'WebSocket blocked or invalid URL (' + error.message + '). Enter pokebw.local, a 3DS LAN IP, or Cloud Token.',
        );
        return;
      }
      _ws = sock;
      sock.onopen = () => {
        if (seq !== _wsConnSeq) {
          try {
            sock.close();
          } catch {}
          return;
        }
        _wsRetryMs = 1500;
        _wsMode = conn.mode;
        lsSetUi(
          'live',
          isLanTls
            ? `Direct LAN TLS · ${shortLbl}`
            : isCloud
              ? 'Live via Cloud Mirror · ' + shortLbl
              : 'Connected to ' + url,
        );
        try {
          sock.send(JSON.stringify({ type: 'request_snapshot' }));
        } catch {}
        if (!isCloud && typeof ucDiscoverFromLiveSync === 'function') {
          ucDiscoverFromLiveSync();
        }
      };
      sock.onmessage = lsHandleMessage;
      sock.onerror = () => {
        if (seq !== _wsConnSeq || _wsIntentional) {
          return;
        }
        lsSetUi(
          'error',
          isLanTls
            ? `Could not reach 3DS at ${
                conn.lanHost || conn.label
              }. Check same Wi-Fi, LiveSync ON, DNS rebind, or Cloud Token.`
            : isCloud
              ? 'Could not reach Cloud Mirror (' + shortLbl + '). Check 3DS Wi-Fi & C-Gear ONLINE.'
              : 'Could not reach ' + url + '. Make sure C-Gear is ON and both devices are on the same Wi-Fi.',
        );
      };
      sock.onclose = () => {
        if (seq !== _wsConnSeq) {
          return;
        }
        _ws = null;
        _activeBattle = null;
        pfUpdateLiveBar();
        if (_wsIntentional) {
          _wsResolvedUrl = '';
          lsSetUi('off', 'Disconnected.');
        } else {
          const waitSec = Math.round(_wsRetryMs / 1000);
          _wsRetryTimer = setTimeout(() => {
            lsConnect(_wsHost);
          }, _wsRetryMs);
          _wsRetryMs = Math.min(12_000, Math.round(_wsRetryMs * 1.5));
          lsSetUi('error', `Connection closed  -  retrying in ${waitSec}s…`);
        }
      };
    }

    function lsConnect(hostOverride) {
      const seq = ++_wsConnSeq;
      if (hostOverride != null && String(hostOverride).trim() !== '') {
        _wsHost = String(hostOverride).trim();
        const inp = document.querySelector('#ls-host-input');
        if (inp) {
          const cloudM = /\/livesync\/([a-z0-9_-]+)\/?$/i.exec(_wsHost);
          if (
            cloudM &&
            _wsHost.toLowerCase().includes(
              ucBase()
                .replace(/^https?:\/\//i, '')
                .toLowerCase(),
            )
          ) {
            inp.value = cloudM[1];
          } else if (/^ws:\/\//i.test(_wsHost)) {
            inp.value = _wsHost.replace(/^ws:\/\//i, '').replace(/\/ws$/i, '');
          } else {
            inp.value = _wsHost;
          }
        }
      } else {
        _wsHost = (document.querySelector('#ls-host-input')?.value || '').trim();
        if (!_wsHost && !lsIsHttpsPage()) {
          _wsHost = 'pokebw.local:8765';
        }
      }
      if (_wsHost) {
        try {
          localStorage.setItem(LS_HOST_KEY, _wsHost);
        } catch {}
      }
      _wsIntentional = false;
      _wsDiscovering = false;
      _wsResolvedUrl = '';
      if (_wsRetryTimer) {
        clearTimeout(_wsRetryTimer);
        _wsRetryTimer = null;
      }
      if (_ws) {
        try {
          _ws.close();
        } catch {}
        _ws = null;
      }

      // On HTTPS, resolve pokebw.local / *.local or blank input via same-WAN-IP LAN auto-discovery
      const mdnsHost = extractMdnsHost(_wsHost);
      if (lsIsHttpsPage() && (!_wsHost || mdnsHost)) {
        _wsDiscovering = true;
        lsSetUi('connecting', mdnsHost ? `Discovering ${mdnsHost} on your Wi-Fi…` : 'Discovering 3DS on your Wi-Fi…');
        lsDiscoverLanDevice(mdnsHost).then((dev) => {
          if (seq !== _wsConnSeq || _wsIntentional) {
            return;
          }
          _wsDiscovering = false;
          if (!dev?.wssUrl) {
            lsSetUi(
              'error',
              'No 3DS found on this Wi-Fi. Turn LiveSync ON on your 3DS, scan the QR, or enter its IP / Cloud Token.',
            );
            return;
          }
          if (!_wsHost) {
            _wsHost = dev.mdns || dev.ip;
            const inp = document.querySelector('#ls-host-input');
            if (inp) {
              inp.value = _wsHost;
            }
            try {
              localStorage.setItem(LS_HOST_KEY, _wsHost);
            } catch {}
          }
          lsOpenWebSocket(dev.wssUrl, seq, dev.mdns || mdnsHost || '');
        });
        return;
      }

      const url = lsWsUrl(_wsHost);
      if (!url) {
        lsSetUi('error', 'Enter pokebw.local, your 3DS LAN IP (e.g. 192.168.1.x), or Cloud Token (pokebw-…).');
        return;
      }
      if (lsIsHttpsPage() && /^ws:\/\//i.test(url) && !lsIsLoopbackWs(url)) {
        lsSetUi('error', 'HTTPS blocks ws://  -  enter pokebw.local, your 3DS LAN IP, a wss:// URL, or a Cloud Token.');
        return;
      }
      lsOpenWebSocket(url, seq, '');
    }

    async function lsPassiveAutoDiscover(preferredMdns, savedHost) {
      if (!lsIsHttpsPage()) {
        return;
      }
      if (_ws || _wsDiscovering || _wsIntentional || _wsRetryTimer) {
        return;
      }
      const dev = await lsDiscoverLanDevice(preferredMdns || '');
      if (!dev?.wssUrl) {
        return;
      }
      if (_ws || _wsDiscovering || _wsIntentional || _wsRetryTimer) {
        return;
      }
      // Probe /api/v1/health directly over LAN TLS before auto-connecting so sleeping 3DSes
      // Or routers blocking private-IP DNS never trigger false error banners on page load.
      try {
        const health = await Effect.runPromise(deviceJson(`${httpBaseFromWsUrl(dev.wssUrl)}/api/v1/health`, 2500));
        if (health?.ok !== true) {
          return;
        }
      } catch {
        return;
      }
      if (_ws || _wsDiscovering || _wsIntentional || _wsRetryTimer) {
        return;
      }
      const seq = ++_wsConnSeq;
      _wsHost = extractMdnsHost(savedHost) ? savedHost : dev.mdns || dev.ip;
      const inp = document.querySelector('#ls-host-input');
      if (inp) {
        inp.value = _wsHost;
      }
      try {
        localStorage.setItem(LS_HOST_KEY, _wsHost);
      } catch {}
      lsOpenWebSocket(dev.wssUrl, seq, dev.mdns || '');
    }

    window.lsToggleConnect = function lsToggleConnect() {
      if (_ws || _wsRetryTimer || _wsDiscovering) {
        _wsConnSeq++;
        _wsDiscovering = false;
        _wsResolvedUrl = '';
        _wsIntentional = true;
        if (_wsRetryTimer) {
          clearTimeout(_wsRetryTimer);
          _wsRetryTimer = null;
        }
        if (_ws) {
          try {
            _ws.close();
          } catch {}
          _ws = null;
        }
        _activeBattle = null;
        pfUpdateLiveBar();
        lsSetUi('off', 'Disconnected.');
      } else {
        lsConnect();
      }
    };
    window.lsRequestSnapshot = function lsRequestSnapshot() {
      if (_ws?.readyState === 1) {
        _ws.send(JSON.stringify({ type: 'request_snapshot' }));
      }
    };
    window.lsFetchBoxes = function lsFetchBoxes() {
      if (_ws?.readyState === 1) {
        _ws.send(JSON.stringify({ type: 'get_boxes' }));
        addJournal('📦', 'Requested all 40 PC boxes from 3DS…');
      }
    };
    window.lsDownload3dsSave = async function lsDownload3dsSave() {
      if (_wsMode === 'cloud') {
        lsSetUi(
          'live',
          'Save backup requires Direct LAN  -  enter your 3DS LAN IP (e.g. 192.168.1.x) instead of Cloud Token.',
        );
        return;
      }
      try {
        const buf = new Uint8Array(await Effect.runPromise(deviceSave(`${lsHttpBase()}/api/v1/save`)));
        _lastRawSaveBytes = buf;
        await pfSaveBackupBytes(buf, `${PF.trainer || '3DS'}_livesync.sav`);
        const a = document.createElement('a');
        a.href = URL.createObjectURL(new Blob([buf], { type: 'application/octet-stream' }));
        a.download = `boundless-b2-${(PF.trainer || 'trainer').replaceAll(/[^a-z0-9_-]/gi, '')}-${new Date().toISOString().slice(0, 10)}.sav`;
        a.click();
        setTimeout(() => {
          URL.revokeObjectURL(a.href);
        }, 5000);
        addJournal('💾', 'Downloaded wireless 3DS .sav backup & archived to Backup Vault');
      } catch (error) {
        lsSetUi('live', 'Save download failed: ' + error.message);
      }
    };

    // =========================================================================
    // 3b. 3DS LiveSync QR Code Scanner (Live Camera + iOS HTTP Photo Capture)
    // =========================================================================
    let _qrActive = false;
    let _qrCanvas = null;
    let _qrCtx = null;
    let _qrDetector = null;
    let _qrFacing = 'environment';
    let _qrRaf = null;
    let _qrStream = null;

    function lsParseQrPayload(raw) {
      return parseLiveSyncQrPayload(raw, lsResolveOpts());
    }

    function lsQrSetStatus(msg, cls) {
      const el = document.querySelector('#ls-qr-status');
      if (!el) {
        return;
      }
      el.className = `qr-status${cls ? ' ' + cls : ''}`;
      el.textContent = msg;
    }

    function lsQrStopCamera() {
      _qrActive = false;
      if (_qrRaf) {
        clearTimeout(_qrRaf);
        _qrRaf = null;
      }
      if (_qrStream) {
        try {
          _qrStream.getTracks().forEach((t) => t.stop());
        } catch {}
        _qrStream = null;
      }
      const vid = document.querySelector('#ls-qr-video');
      if (vid) {
        try {
          vid.pause();
        } catch {}
        vid.srcObject = null;
      }
      const wrap = document.querySelector('#ls-qr-video-wrap');
      const bar = document.querySelector('#ls-qr-cam-bar');
      if (wrap) {
        wrap.hidden = true;
      }
      if (bar) {
        bar.hidden = true;
      }
    }

    function lsQrOnDecoded(rawText) {
      const host = lsParseQrPayload(rawText);
      if (!host) {
        lsQrSetStatus(`Scanned QR did not contain a 3DS LiveSync address: "${String(rawText).slice(0, 64)}"`, 'is-err');
        return false;
      }
      const conn = describeLiveSyncConnection(lsWsUrl(host));
      const displayTarget =
        conn.mode === 'lan-tls'
          ? `Direct LAN TLS (${conn.label})`
          : conn.mode === 'cloud'
            ? 'Cloud Mirror (' + conn.label + ')'
            : host;
      lsQrSetStatus(`Found 3DS LiveSync: ${displayTarget}  -  connecting…`, 'is-ok');
      lsCloseQrScanner();
      lsConnect(host);
      if (typeof showGuideToast === 'function') {
        showGuideToast(`QR scanned  -  connecting via ${displayTarget}`);
      }
      return true;
    }

    function lsDecodeCanvas(canvas, ctx) {
      if (typeof window.jsQR !== 'function') {
        return '';
      }
      const w = canvas.width;
      const h = canvas.height;
      if (!w || !h) {
        return '';
      }
      const imgData = ctx.getImageData(0, 0, w, h);
      const hit = window.jsQR(imgData.data, w, h, { inversionAttempts: 'attemptBoth' });
      return hit?.data ? hit.data : '';
    }

    async function lsDecodeQrBitmap(src, srcW, srcH) {
      await __loadJsQr();
      // 1. Hardware BarcodeDetector if available
      if ('BarcodeDetector' in window) {
        try {
          if (!_qrDetector) {
            _qrDetector = new window.BarcodeDetector({ formats: ['qr_code'] });
          }
          const dets = await _qrDetector.detect(src);
          if (dets && dets.length > 0 && dets[0].rawValue) {
            return dets[0].rawValue;
          }
        } catch {}
      }
      if (!_qrCanvas) {
        _qrCanvas = document.createElement('canvas');
        _qrCtx = _qrCanvas.getContext('2d', { willReadFrequently: true });
      }
      // 2. Multi-scale + center & bottom-right crop passes via embedded jsQR (matches 3DS C-Gear QR placement)
      const attempts = [
        { sx: 0, sy: 0, sw: srcW, sh: srcH, maxDim: 960 },
        {
          sx: Math.round(srcW * 0.16),
          sy: Math.round(srcH * 0.16),
          sw: Math.round(srcW * 0.68),
          sh: Math.round(srcH * 0.68),
          maxDim: 960,
        },
        {
          sx: Math.round(srcW * 0.35),
          sy: Math.round(srcH * 0.25),
          sw: Math.round(srcW * 0.65),
          sh: Math.round(srcH * 0.75),
          maxDim: 960,
        },
        { sx: 0, sy: 0, sw: srcW, sh: srcH, maxDim: 1600 },
      ];
      for (const a of attempts) {
        if (a.sw < 32 || a.sh < 32) {
          continue;
        }
        const scale = Math.min(1, a.maxDim / Math.max(a.sw, a.sh));
        const dw = Math.max(32, Math.round(a.sw * scale));
        const dh = Math.max(32, Math.round(a.sh * scale));
        _qrCanvas.width = dw;
        _qrCanvas.height = dh;
        _qrCtx.drawImage(src, a.sx, a.sy, a.sw, a.sh, 0, 0, dw, dh);
        const raw = lsDecodeCanvas(_qrCanvas, _qrCtx);
        if (raw) {
          return raw;
        }
      }
      return '';
    }

    async function lsDecodeQrImageFile(file) {
      if (!file) {
        return '';
      }
      if (typeof createImageBitmap === 'function') {
        try {
          const bmp = await createImageBitmap(file);
          try {
            const out = await lsDecodeQrBitmap(bmp, bmp.width, bmp.height);
            if (out) {
              return out;
            }
          } finally {
            if (typeof bmp.close === 'function') {
              bmp.close();
            }
          }
        } catch {}
      }
      return Effect.runPromise(
        withObjectUrl(file, (url) =>
          Effect.flatMap(decodeImage(url), (img) =>
            Effect.tryPromise(() =>
              lsDecodeQrBitmap(img, img.naturalWidth || img.width, img.naturalHeight || img.height),
            ),
          ),
        ).pipe(Effect.orElseSucceed(() => '')),
      );
    }

    async function lsQrTick() {
      if (!_qrActive) {
        return;
      }
      const vid = document.querySelector('#ls-qr-video');
      if (vid && vid.readyState >= 2 && vid.videoWidth > 0) {
        try {
          if ('BarcodeDetector' in window) {
            if (!_qrDetector) {
              _qrDetector = new window.BarcodeDetector({ formats: ['qr_code'] });
            }
            const dets = await _qrDetector.detect(vid);
            if (dets && dets.length > 0 && dets[0].rawValue && lsQrOnDecoded(dets[0].rawValue)) {
              return;
            }
          }
          if (!_qrCanvas) {
            _qrCanvas = document.createElement('canvas');
            _qrCtx = _qrCanvas.getContext('2d', { willReadFrequently: true });
          }
          const scale = Math.min(1, 800 / Math.max(vid.videoWidth, vid.videoHeight));
          const dw = Math.max(64, Math.round(vid.videoWidth * scale));
          const dh = Math.max(64, Math.round(vid.videoHeight * scale));
          _qrCanvas.width = dw;
          _qrCanvas.height = dh;
          _qrCtx.drawImage(vid, 0, 0, dw, dh);
          const raw = lsDecodeCanvas(_qrCanvas, _qrCtx);
          if (raw && lsQrOnDecoded(raw)) {
            return;
          }
        } catch {}
      }
      if (_qrActive) {
        _qrRaf = setTimeout(lsQrTick, 150);
      }
    }

    async function lsQrStartCamera() {
      lsQrStopCamera();
      if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') {
        lsQrSetStatus(
          'Live viewfinder requires HTTPS/localhost. Tap "📸 Snap QR Photo" below to open your phone camera directly and scan the 3DS QR code.',
        );
        return;
      }
      __loadJsQr().catch(() => {});
      lsQrSetStatus('Starting camera…');
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: _qrFacing }, width: { ideal: 1280 }, height: { ideal: 720 } },
          audio: false,
        });
        _qrStream = stream;
        const vid = document.querySelector('#ls-qr-video');
        const wrap = document.querySelector('#ls-qr-video-wrap');
        const bar = document.querySelector('#ls-qr-cam-bar');
        if (vid) {
          vid.srcObject = stream;
          await vid.play();
        }
        if (wrap) {
          wrap.hidden = false;
        }
        if (bar) {
          bar.hidden = false;
        }
        _qrActive = true;
        lsQrSetStatus('Point at the 3DS C-Gear ONLINE QR code  -  scanning automatically…');
        lsQrTick();
      } catch (error) {
        lsQrStopCamera();
        lsQrSetStatus(
          'Camera unavailable (' +
            (error?.name ? error.name : 'blocked') +
            '). Tap "📸 Snap QR Photo" or "🖼 Pick QR Image" below instead.',
          'is-err',
        );
      }
    }

    window.lsOpenQrScanner = function lsOpenQrScanner() {
      const modal = document.querySelector('#ls-qr-modal');
      if (!modal) {
        return;
      }
      openNativeDialog(modal);
      lsQrStartCamera();
    };

    window.lsCloseQrScanner = function lsCloseQrScanner() {
      lsQrStopCamera();
      closeNativeDialog(document.querySelector('#ls-qr-modal'));
    };

    window.lsQrSwitchCamera = function lsQrSwitchCamera() {
      _qrFacing = _qrFacing === 'environment' ? 'user' : 'environment';
      lsQrStartCamera();
    };

    window.lsHandleQrFile = async function lsHandleQrFile(input) {
      const file = input?.files?.[0];
      if (input) {
        input.value = '';
      }
      if (!file) {
        return;
      }
      lsQrSetStatus('Decoding QR code from photo…');
      try {
        const raw = await lsDecodeQrImageFile(file);
        if (!raw) {
          lsQrSetStatus(
            'No QR code detected in that photo. Try moving closer so the 3DS QR fills the frame and avoid glare.',
            'is-err',
          );
          return;
        }
        lsQrOnDecoded(raw);
      } catch (error) {
        lsQrSetStatus('Failed to read image: ' + (error?.message ? error.message : String(error)), 'is-err');
      }
    };

    ['uc-profile-modal', 'ls-qr-modal', 'uc-cfg-modal'].forEach((id) => {
      const dlg = document.querySelector(`#${id}`);
      if (!dlg) {
        return;
      }
      const guardQrScroll = (e) => {
        if (!isNativeDialogOpen(dlg)) {
          return;
        }
        if (e.target?.closest?.('.qr-modal-hdr')) {
          if (e.cancelable) {
            e.preventDefault();
          }
          return;
        }
        const body = e.target?.closest?.('.qr-modal-body');
        if (!body || body.scrollHeight <= body.clientHeight + 1) {
          if (e.cancelable) {
            e.preventDefault();
          }
        }
      };
      dlg.addEventListener('wheel', guardQrScroll, { passive: false });
      dlg.addEventListener('touchmove', guardQrScroll, { passive: false });
    });

    // =========================================================================
    // 3c. Unova Connect Cloud Client (Leaderboards, Cloud Saves, Gifts, GTS)
    // =========================================================================
    const UC_STORE_KEY = 'bb2_redux_unova_connect_v1';
    const UC_DEFAULT_URL = 'https://unova-link.arcanus-studio.workers.dev';
    const UC = (() => {
      const def = { baseUrl: UC_DEFAULT_URL, backupToken: '', profileId: '', profileToken: '' };
      try {
        const saved = JSON.parse(localStorage.getItem(UC_STORE_KEY) || '{}');
        return Object.assign(def, saved || {});
      } catch {
        return def;
      }
    })();
    let _ucSubTab = 'lb';
    let _ucLoaded = { lb: false, saves: false, gifts: false, gts: false };
    let _ucGiftsCache = [];
    let _ucGtsCache = [];

    function ucSaveCfg() {
      try {
        localStorage.setItem(UC_STORE_KEY, JSON.stringify(UC));
      } catch {}
      ucSyncCfgUi();
    }
    function ucBase() {
      return (UC.baseUrl || UC_DEFAULT_URL).trim().replace(/\/+$/, '');
    }
    function ucSyncCfgUi() {
      const lbl = document.querySelector('#uc-relay-lbl');
      if (lbl) {
        lbl.textContent = ucBase().replace(/^https?:\/\//i, '');
      }
      const uIn = document.querySelector('#uc-url-input');
      if (uIn && document.activeElement !== uIn) {
        uIn.value = ucBase();
      }
      const tp = document.querySelector('#uc-cs-tok-pill');
      if (tp) {
        tp.className = `pf-pill ${UC.backupToken ? 'is-ok' : ''}`;
        tp.textContent = UC.backupToken ? `🔑 Key ${UC.backupToken.slice(0, 6)}…` : 'No Sync Key Yet';
      }
    }
    function ucFetch(path, opts) {
      return Effect.runPromise(deviceCommand(ucBase() + path, opts));
    }
    function ucBytesToB64(bytes) {
      let bin = '';
      const chunk = 0x80_00;
      for (let i = 0; i < bytes.length; i += chunk) {
        bin += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
      }
      return btoa(bin);
    }
    function ucB64ToBytes(b64) {
      const bin = atob(b64);
      const out = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) {
        out[i] = bin.charCodeAt(i);
      }
      return out;
    }
    function ucMonSpr(speciesId, formIdx, shiny) {
      const p = dexLookup(speciesId, formIdx || 0);
      if (!p) {
        return '';
      }
      return (shiny && typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || MON_IMG[p.s] || '';
    }
    function ucTimeAgo(ms) {
      if (!ms) {
        return '';
      }
      const diff = Math.max(0, Math.floor((Date.now() - ms) / 1000));
      if (diff < 60) {
        return 'just now';
      }
      if (diff < 3600) {
        return Math.floor(diff / 60) + 'm ago';
      }
      if (diff < 86_400) {
        return Math.floor(diff / 3600) + 'h ago';
      }
      return `${Math.floor(diff / 86_400)}d ago`;
    }
    function ucFmtPlayTime(sec) {
      if (!sec) {
        return '0h';
      }
      const h = Math.floor(sec / 3600);
      const m = Math.floor((sec % 3600) / 60);
      return `${h}h ${String(m).padStart(2, '0')}m`;
    }

    async function ucDiscoverFromLiveSync() {
      try {
        const d = await Effect.runPromise(deviceJson(`${lsHttpBase()}/api/v1/cloud/relay`, 15_000));
        if (d?.httpUrl && /^https?:\/\//i.test(d.httpUrl) && d.httpUrl.replace(/\/+$/, '') !== ucBase()) {
          UC.baseUrl = d.httpUrl.replace(/\/+$/, '');
          ucSaveCfg();
        }
      } catch {}
    }

    async function ucCheckHealth() {
      const pill = document.querySelector('#uc-health-pill');
      const hero = document.querySelector('#uc-hero');
      const t0 = performance.now();
      try {
        const d = await ucFetch('/health');
        const ms = Math.max(1, Math.round(performance.now() - t0));
        if (pill) {
          pill.classList.remove('is-err');
          pill.classList.add('is-ok');
          pill.innerHTML = `<span class="uc-dot w-1.5 h-1.5 rounded-[50%] shrink-0 bg-current inline-block"></span>Online · ${ms}ms`;
        }
        if (hero) {
          hero.classList.add('is-online');
        }
        return d;
      } catch {
        if (pill) {
          pill.classList.remove('is-ok');
          pill.classList.add('is-err');
          pill.innerHTML =
            '<span class="uc-dot w-1.5 h-1.5 rounded-[50%] shrink-0 bg-current inline-block"></span>Offline';
        }
        if (hero) {
          hero.classList.remove('is-online');
        }
        return null;
      }
    }

    window.ucToggleSettings = function ucToggleSettings() {
      const modal = document.querySelector('#uc-cfg-modal');
      if (!modal) {
        return;
      }
      if (isNativeDialogOpen(modal)) {
        closeNativeDialog(modal);
        return;
      }
      ucSyncCfgUi();
      openNativeDialog(modal);
      document.querySelector('#uc-synckey-input')?.focus({ preventScroll: true });
    };
    window.ucCloseSettings = function ucCloseSettings() {
      closeNativeDialog(document.querySelector('#uc-cfg-modal'));
    };
    window.ucSaveUrl = function ucSaveUrl() {
      const inp = document.querySelector('#uc-url-input');
      const v = (inp?.value || '').trim().replace(/\/+$/, '');
      if (!v || !/^https?:\/\//i.test(v)) {
        if (typeof showGuideToast === 'function') {
          showGuideToast('Enter a valid https:// or http:// Unova Connect URL');
        }
        return;
      }
      UC.baseUrl = v;
      ucSaveCfg();
      _ucLoaded = { lb: false, saves: false, gifts: false, gts: false };
      ucCheckHealth();
      ucRefreshActive();
      ucCloseSettings();
      if (typeof showGuideToast === 'function') {
        showGuideToast('Unova Connect server updated');
      }
    };
    window.ucCopySyncKey = async function ucCopySyncKey() {
      if (!UC.backupToken && !UC.profileToken) {
        if (typeof showGuideToast === 'function') {
          showGuideToast('Upload a Cloud Save or Publish your Profile first to generate a Sync Key');
        }
        return;
      }
      const key = `UC1:${btoa(JSON.stringify({ b: UC.backupToken || '', p: UC.profileId || '', t: UC.profileToken || '' }))}`;
      try {
        await navigator.clipboard.writeText(key);
        if (typeof showGuideToast === 'function') {
          showGuideToast('Sync Key copied to clipboard');
        }
      } catch {
        const inp = document.querySelector('#uc-synckey-input');
        if (inp) {
          inp.value = key;
          inp.select();
        }
        if (typeof showGuideToast === 'function') {
          showGuideToast('Sync Key placed in box  -  copy it from there');
        }
      }
    };
    window.ucApplySyncKey = function ucApplySyncKey() {
      const inp = document.querySelector('#uc-synckey-input');
      const raw = (inp?.value || '').trim();
      if (!raw) {
        return;
      }
      try {
        if (raw.startsWith('UC1:')) {
          const obj = JSON.parse(atob(raw.slice(4)));
          if (obj.b) {
            UC.backupToken = String(obj.b);
          }
          if (obj.p) {
            UC.profileId = String(obj.p);
          }
          if (obj.t) {
            UC.profileToken = String(obj.t);
          }
        } else {
          UC.backupToken = raw;
        }
        ucSaveCfg();
        if (inp) {
          inp.value = '';
        }
        ucCloseSettings();
        if (typeof showGuideToast === 'function') {
          showGuideToast('Sync Key linked  -  loading your Cloud Saves…');
        }
        ucLoadCloudSaves();
      } catch {
        if (typeof showGuideToast === 'function') {
          showGuideToast('Invalid Sync Key format');
        }
      }
    };

    window.ucSetSubTab = function ucSetSubTab(tab) {
      _ucSubTab = tab;
      profileTabs.connect = tab;
      let act = null;
      document.querySelectorAll('.uc-stab').forEach((b) => {
        const on = b.dataset.uctab === tab;
        b.classList.toggle('active', on);
        if (on) {
          act = b;
        }
      });
      if (act && window.innerWidth <= 720 && typeof act.scrollIntoView === 'function') {
        try {
          act.scrollIntoView({ behavior: scrollBehavior(), inline: 'center', block: 'nearest' });
        } catch {}
      }
      document.querySelectorAll('.uc-pane').forEach((p) => p.classList.toggle('active', p.dataset.ucpane === tab));
      if (tab === 'lb') {
        ucLoadLeaderboard();
      } else if (tab === 'saves') {
        ucLoadCloudSaves();
      } else if (tab === 'gifts') {
        ucLoadGifts();
      } else if (tab === 'gts') {
        ucLoadGts();
      }
    };
    window.ucRefreshActive = function ucRefreshActive() {
      ucCheckHealth();
      if (_ucSubTab === 'lb') {
        ucLoadLeaderboard();
      } else if (_ucSubTab === 'saves') {
        ucLoadCloudSaves();
      } else if (_ucSubTab === 'gifts') {
        ucLoadGifts();
      } else if (_ucSubTab === 'gts') {
        ucLoadGts();
      }
    };

    // --- 1. Leaderboards & Profiles ---
    function ucBuildLocalProfilePayload() {
      const caught = pfEffectiveCaught();
      const uB = popcount(PF.unovaBadgeMask || 0);
      const jB = popcount(PF.johtoBadgeMask || 0);
      const shinies = new Set([
        ...(PF.shinyIds || []),
        ...(PF.party || []).filter((m) => m.shiny).map((m) => m.species),
        ...(PF.boxes || [])
          .flat()
          .filter((m) => m?.shiny)
          .map((m) => m.species),
      ]);
      const altOwned = new Set(PF.ownedForms || []);
      const legCnt = (PF_DATA.special?.legend || []).filter((id) => caught.has(id)).length;
      const zonesDone = (PF_DATA.zoneDex || []).filter((z) => {
        const all = z[3].flat();
        return all.length > 0 && all.every((id) => caught.has(id));
      }).length;
      const team = pfActiveParty()
        .slice(0, 6)
        .map((m) => ({
          species: m.species,
          form: m.form || 0,
          shiny: Boolean(m.shiny),
          level: m.level || 50,
        }));
      const diff = PF.difficulty || document.documentElement.dataset.diff || 'normal';
      const diffCap = diff.charAt(0).toUpperCase() + diff.slice(1);
      const starter = PF.starter || (typeof localStorage !== 'undefined' && localStorage.getItem('bb2_starter')) || '';
      const starterCap = starter ? starter.charAt(0).toUpperCase() + starter.slice(1) : '';
      const defId = UC.profileId || (PF.tid == null ? '' : `tid-${PF.tid}-${PF.sid || 0}`);
      return {
        id: defId || undefined,
        game: 'boundless-b2',
        public: true,
        profile: {
          trainerName: PF.trainer || 'Boundless Trainer',
          trainerId: PF.tid || 0,
          badges: uB + jB,
          unovaBadges: uB,
          johtoBadges: jB,
          dexCaught: caught.size,
          dexSeen: Math.max(caught.size, (PF.seenIds || []).length),
          shinies: shinies.size,
          altForms: altOwned.size,
          legendaries: legCnt,
          trainersDefeated: (PF.trainerWins || []).length,
          itemsCollected: (PF.bagItems || []).length,
          zonesCompleted: zonesDone,
          playTimeSeconds: PF.playSeconds || 0,
          difficulty: diffCap,
          starter: starterCap,
          team,
        },
      };
    }

    window.ucLoadLeaderboard = async function ucLoadLeaderboard() {
      const listEl = document.querySelector('#uc-lb-list');
      if (!listEl) {
        return;
      }
      const sort = document.querySelector('#uc-lb-sort')?.value || 'dexCaught';
      const game = document.querySelector('#uc-lb-game')?.value || 'boundless-b2';
      listEl.innerHTML = '<div class="loading-preview uc-empty">Loading leaderboard…</div>';
      try {
        const d = await ucFetch(
          `/api/v1/leaderboards?game=${encodeURIComponent(game)}&sort=${encodeURIComponent(sort)}&limit=50`,
        );
        _ucLoaded.lb = true;
        const entries = d.entries || [];
        if (entries.length === 0) {
          listEl.innerHTML =
            '<div class="uc-empty">No profiles published yet for this board. Tap <b>☁ Publish My Profile</b> above to claim #1!</div>';
          return;
        }
        const sortMeta = {
          dexCaught: (e) => [e.dexCaught || 0, 'Dex Caught'],
          shinies: (e) => [e.shinies || 0, 'Shinies'],
          badges: (e) => [`${e.badges || 0}/16`, 'Badges'],
          altForms: (e) => [e.altForms || 0, 'Alt Forms'],
          legendaries: (e) => [e.legendaries || 0, 'Legends'],
          trainers: (e) => [e.trainersDefeated || 0, 'Trainers'],
          items: (e) => [e.itemsCollected || 0, 'Items'],
          zones: (e) => [e.zonesCompleted || 0, 'Zones'],
          playTime: (e) => [ucFmtPlayTime(e.playTimeSeconds), 'Play Time'],
          recent: (e) => [ucTimeAgo(e.updatedMs), 'Updated'],
        };
        const metricFn = sortMeta[sort] || sortMeta.dexCaught;
        listEl.innerHTML = entries
          .map((e) => {
            const rk = e.rank || 0;
            const rkCls = rk === 1 ? 'r1' : rk === 2 ? 'r2' : rk === 3 ? 'r3' : '';
            const rkTxt = rk === 1 ? '🥇' : rk === 2 ? '🥈' : rk === 3 ? '🥉' : `#${rk}`;
            const [val, lbl] = metricFn(e);
            const isMe = UC.profileId && e.id === UC.profileId;
            const teamHtml = (e.team || [])
              .slice(0, 6)
              .map((m) => {
                const sp = dexLookup(m.species, m.form || 0);
                const spr = ucMonSpr(m.species, m.form || 0, m.shiny);
                return spr
                  ? `<img src="${spr}" alt="${esc(sp?.n || '')}" title="${esc(`${(m.shiny ? '✨ ' : '') + (sp?.n || '')} Lv ${m.level || '?'}`)}">`
                  : '';
              })
              .join('');
            return (
              `<div class="uc-lb-row${isMe ? ' is-me' : ''}" onclick="ucInspectProfile('${esc(e.id)}')">` +
              `<div class="uc-rank ${rkCls}">${rkTxt}</div>` +
              `<div class="uc-lb-main flex-1 min-w-0">` +
              `<div class="uc-lb-nm">${esc(e.trainerName || 'Trainer')}${isMe ? ' <span class="pf-pill is-ok">You</span>' : ''}${e.difficulty ? ` <span class="pf-pill">${esc(e.difficulty)}</span>` : ''}${e.starter ? ` <span class="pf-pill">${esc(e.starter)}</span>` : ''}</div>` +
              `<div class="uc-lb-meta text-[11.5px] [color:var(--muted,_#64748b)] mt-0.5">🏅 ${e.badges || 0}/16 · 📖 ${e.dexCaught || 0} Dex · ✨ ${e.shinies || 0} Shiny · ⏱ ${ucFmtPlayTime(e.playTimeSeconds)}${e.updatedMs ? ' · ' + ucTimeAgo(e.updatedMs) : ''}</div>` +
              `</div>${
                teamHtml ? `<div class="uc-lb-team flex items-center gap-0.5 shrink-0">${teamHtml}</div>` : ''
              }<div class="uc-lb-score text-right shrink-0"><b>${esc(String(val))}</b><span>${esc(lbl)}</span></div>` +
              `</div>`
            );
          })
          .join('');
      } catch (error) {
        listEl.innerHTML = `<div class="uc-empty">Could not load leaderboards: ${esc(error.message)}</div>`;
      }
    };

    window.ucPublishProfile = async function ucPublishProfile() {
      const btn = document.querySelector('#uc-pub-btn');
      if (btn) {
        btn.disabled = true;
        btn.textContent = 'Publishing…';
      }
      try {
        const payload = ucBuildLocalProfilePayload();
        const hdrs = { 'Content-Type': 'application/json' };
        if (UC.profileToken) {
          hdrs['X-Profile-Token'] = UC.profileToken;
        }
        const d = await ucFetch('/api/v1/profile/publish', {
          method: 'POST',
          headers: hdrs,
          body: JSON.stringify(payload),
        });
        if (d.id) {
          UC.profileId = d.id;
        }
        if (d.token) {
          UC.profileToken = d.token;
        }
        ucSaveCfg();
        if (typeof showGuideToast === 'function') {
          showGuideToast('Profile published to Unova Connect!');
        }
        await ucLoadLeaderboard();
      } catch (error) {
        if (typeof showGuideToast === 'function') {
          showGuideToast('Publish failed: ' + error.message);
        }
      } finally {
        if (btn) {
          btn.disabled = false;
          btn.textContent = '☁ Publish My Profile';
        }
      }
    };

    window.ucInspectProfile = async function ucInspectProfile(id) {
      const modal = document.querySelector('#uc-profile-modal');
      const body = document.querySelector('#uc-pm-body');
      const ttl = document.querySelector('#uc-pm-title');
      if (!modal || !body) {
        return;
      }
      if (ttl) ttl.textContent = 'Trainer Profile';
      body.innerHTML = '<div class="loading-preview uc-empty">Loading profile…</div>';
      openNativeDialog(modal);
      try {
        const d = await ucFetch(`/api/v1/profile/${encodeURIComponent(id)}`);
        const pr = d.profile || {};
        if (ttl) {
          ttl.textContent = '👤 ' + (pr.trainerName || d.id);
        }
        const team = (pr.team || pr.party || []).slice(0, 6);
        const teamHtml = team
          .map((m) => {
            const p = dexLookup(m.species, m.form || 0);
            const spr = ucMonSpr(m.species, m.form || 0, m.shiny);
            if (!p) {
              return '';
            }
            return (
              `<div class="uc-gts-side cursor-pointer!" data-dex="${p.i}" onclick="ucCloseProfileModal()">` +
              `<img src="${spr}" alt="${esc(p.n)}">` +
              `<div class="min-w-0"><div class="font-black text-[12.5px]">${m.shiny ? '✨ ' : ''}${esc(p.n)}</div>` +
              `<div class="pf-muted text-[11px]!">Lv ${m.level || '?'}</div></div></div>`
            );
          })
          .join('');
        body.innerHTML =
          `<div class="pf-row mb-2.5!">` +
          `<span class="pf-pill is-ok">${esc(d.game || 'boundless-b2')}</span>${
            pr.difficulty ? `<span class="pf-pill">${esc(pr.difficulty)}</span>` : ''
          }${pr.starter ? `<span class="pf-pill">Starter: ${esc(pr.starter)}</span>` : ''}${
            pr.trainerId ? `<span class="pf-pill">TID ${String(pr.trainerId).padStart(5, '0')}</span>` : ''
          }</div>` +
          `<div class="pf-grid-4 grid-cols-2! gap-2! mb-2.5!">` +
          `<div class="pf-kpi [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] rounded-[10px] py-[9px] px-[11px]"><div class="pf-kpi-lbl">Pokédex Caught</div><div class="pf-kpi-val text-[18px] font-black [margin:1px_0_2px] tabular-nums">${pr.dexCaught || 0}</div><div class="pf-kpi-sub">${pr.dexSeen || 0} seen · ${pr.altForms || 0} alt forms</div></div>` +
          `<div class="pf-kpi [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] rounded-[10px] py-[9px] px-[11px]"><div class="pf-kpi-lbl">Gym Badges</div><div class="pf-kpi-val text-[18px] font-black [margin:1px_0_2px] tabular-nums">${pr.badges || 0} / 16</div><div class="pf-kpi-sub">${pr.unovaBadges || 0} Unova · ${pr.johtoBadges || 0} Johto</div></div>` +
          `<div class="pf-kpi [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] rounded-[10px] py-[9px] px-[11px]"><div class="pf-kpi-lbl">Shinies &amp; Legends</div><div class="pf-kpi-val text-[18px] font-black [margin:1px_0_2px] tabular-nums">✨ ${pr.shinies || 0}</div><div class="pf-kpi-sub">${pr.legendaries || 0} legendaries</div></div>` +
          `<div class="pf-kpi [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] rounded-[10px] py-[9px] px-[11px]"><div class="pf-kpi-lbl">Progress</div><div class="pf-kpi-val text-[18px] font-black [margin:1px_0_2px] tabular-nums">${ucFmtPlayTime(pr.playTimeSeconds)}</div><div class="pf-kpi-sub">${pr.trainersDefeated || 0} trainers · ${pr.zonesCompleted || 0} zones</div></div>` +
          `</div>${
            teamHtml
              ? `<div class="text-[11px] font-extrabold uppercase text-muted-foreground mb-1.5">Team (${team.length})</div><div class="grid grid-cols-2 gap-[7px]">${teamHtml}</div>`
              : ''
          }`;
      } catch (error) {
        body.innerHTML = `<div class="uc-empty">Could not load profile: ${esc(error.message)}</div>`;
      }
    };
    window.ucCloseProfileModal = function ucCloseProfileModal() {
      closeNativeDialog(document.querySelector('#uc-profile-modal'));
    };

    // --- 2. Cloud Saves (1 MiB .sav) ---
    window.ucLoadCloudSaves = async function ucLoadCloudSaves() {
      ucSyncCfgUi();
      const listEl = document.querySelector('#uc-cs-list');
      if (!listEl) {
        return;
      }
      if (!UC.backupToken) {
        listEl.innerHTML =
          '<div class="uc-empty">No Cloud Sync Key yet. Upload your save above to create one, or open <b>⚙ Sync Key</b> to paste your key from another device.</div>';
        return;
      }
      listEl.innerHTML = '<div class="loading-preview uc-empty">Loading your Cloud Saves…</div>';
      try {
        const d = await ucFetch('/api/v1/cloudsaves?game=boundless-b2', {
          headers: { 'X-Backup-Token': UC.backupToken },
        });
        _ucLoaded.saves = true;
        const backups = d.backups || [];
        if (backups.length === 0) {
          listEl.innerHTML =
            '<div class="uc-empty">No Cloud Saves stored under this Sync Key yet. Upload a save above to back it up!</div>';
          return;
        }
        listEl.innerHTML = backups
          .map((b) => {
            const m = b.meta || {};
            const kb =
              b.size >= 1_048_576
                ? `${(b.size / 1_048_576).toFixed(2)} MiB`
                : `${Math.round((b.size || 0) / 1024)} KiB`;
            return (
              `<div class="uc-cs-card flex items-center justify-between gap-3 flex-wrap py-3 px-[13px] rounded-[12px] [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)]">` +
              `<div class="min-w-0 flex-1">` +
              `<div class="font-black text-[13.5px]">${esc(b.label || b.id)}</div>` +
              `<div class="pf-muted text-[11.5px]! mt-0.5!">` +
              (m.trainerName ? `${esc(m.trainerName)} · ` : '') +
              (m.badges == null ? '' : `🏅 ${m.badges}/16 · `) +
              (m.dexCaught == null ? '' : `📖 ${m.dexCaught} Dex · `) +
              `${kb}${b.updatedMs ? ` · ${ucTimeAgo(b.updatedMs)}` : ''}` +
              `</div></div>` +
              `<div class="pf-row">` +
              `<button type="button" class="pf-btn pf-emerald" onclick="ucLoadCloudSaveIntoGuide('${esc(b.id)}')">⚡ Load in Guide</button>` +
              `<button type="button" class="pf-btn" onclick="ucDownloadCloudSaveFile('${esc(b.id)}')">⬇ .sav</button>` +
              `<button type="button" class="pf-btn pf-danger" onclick="ucDeleteCloudSave('${esc(b.id)}')">🗑</button>` +
              `</div></div>`
            );
          })
          .join('');
      } catch (error) {
        listEl.innerHTML = `<div class="uc-empty">Could not list Cloud Saves: ${esc(error.message)}</div>`;
      }
    };

    async function ucUploadSaveBytes(bytes, defaultLabel) {
      const msgEl = document.querySelector('#uc-cs-msg');
      if (bytes.length > 1_048_576) {
        if (msgEl) {
          msgEl.textContent = 'Save exceeds 1 MiB limit (' + bytes.length + ' bytes).';
        }
        return;
      }
      const labelIn = document.querySelector('#uc-cs-label');
      const label = (labelIn?.value || '').trim() || defaultLabel || `Save ${new Date().toLocaleDateString()}`;
      if (msgEl) {
        msgEl.textContent = 'Uploading ' + Math.round(bytes.length / 1024) + ' KiB to Unova Connect…';
      }
      try {
        const hdrs = { 'Content-Type': 'application/json' };
        if (UC.backupToken) {
          hdrs['X-Backup-Token'] = UC.backupToken;
        }
        const caught = pfEffectiveCaught();
        const body = {
          game: 'boundless-b2',
          label,
          dataB64: ucBytesToB64(bytes),
          meta: {
            trainerName: PF.trainer || '',
            trainerId: PF.tid || 0,
            badges: popcount(PF.unovaBadgeMask || 0) + popcount(PF.johtoBadgeMask || 0),
            dexCaught: caught.size,
            playTimeSeconds: PF.playSeconds || 0,
          },
        };
        const d = await ucFetch('/api/v1/cloudsaves', { method: 'POST', headers: hdrs, body: JSON.stringify(body) });
        if (d.token) {
          UC.backupToken = d.token;
        }
        ucSaveCfg();
        if (labelIn) {
          labelIn.value = '';
        }
        if (msgEl) {
          msgEl.textContent = `Uploaded "${d.label || label}" (${Math.round((d.size || bytes.length) / 1024)} KiB) to Unova Connect!`;
        }
        if (typeof showGuideToast === 'function') {
          showGuideToast('Cloud Save uploaded!');
        }
        await ucLoadCloudSaves();
      } catch (error) {
        if (msgEl) {
          msgEl.textContent = 'Upload failed: ' + error.message;
        }
      }
    }

    window.ucUploadCurrentSave = async function ucUploadCurrentSave() {
      if (!_lastRawSaveBytes || _lastRawSaveBytes.length === 0) {
        if (typeof showGuideToast === 'function') {
          showGuideToast('Import a .sav file or download a 3DS backup first, or tap "Upload .sav File"');
        }
        return;
      }
      await ucUploadSaveBytes(
        _lastRawSaveBytes,
        `${PF.trainer || 'Trainer'} (${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })})`,
      );
    };
    window.ucUploadSaveFile = async function ucUploadSaveFile(input) {
      const f = input?.files?.[0];
      if (input) {
        input.value = '';
      }
      if (!f) {
        return;
      }
      const bytes = new Uint8Array(await f.arrayBuffer());
      await pfImportSaveBytes(bytes, f.name);
      await ucUploadSaveBytes(bytes, f.name.replace(/\.(sav|dsv|srm)$/i, ''));
    };
    window.ucLoadCloudSaveIntoGuide = async function ucLoadCloudSaveIntoGuide(id) {
      if (!UC.backupToken) {
        return;
      }
      try {
        const d = await ucFetch(`/api/v1/cloudsaves/${encodeURIComponent(id)}`, {
          headers: { 'X-Backup-Token': UC.backupToken },
        });
        if (!d.dataB64) {
          throw new Error(t('error.emptySave'));
        }
        const bytes = ucB64ToBytes(d.dataB64);
        await pfImportSaveBytes(bytes, `${d.label || id}.sav`);
        if (typeof showGuideToast === 'function') {
          showGuideToast('Loaded Cloud Save "' + (d.label || id) + '" into guide!');
        }
      } catch (error) {
        if (typeof showGuideToast === 'function') {
          showGuideToast('Load failed: ' + error.message);
        }
      }
    };
    window.ucDownloadCloudSaveFile = async function ucDownloadCloudSaveFile(id) {
      if (!UC.backupToken) {
        return;
      }
      try {
        const d = await ucFetch(`/api/v1/cloudsaves/${encodeURIComponent(id)}`, {
          headers: { 'X-Backup-Token': UC.backupToken },
        });
        if (!d.dataB64) {
          throw new Error(t('error.emptySave'));
        }
        const bytes = ucB64ToBytes(d.dataB64);
        const a = document.createElement('a');
        a.href = URL.createObjectURL(new Blob([bytes], { type: 'application/octet-stream' }));
        a.download = `${(d.label || id).replaceAll(/[^a-z0-9._-]+/gi, '_')}.sav`;
        a.click();
        setTimeout(() => {
          URL.revokeObjectURL(a.href);
        }, 5000);
      } catch (error) {
        if (typeof showGuideToast === 'function') {
          showGuideToast('Download failed: ' + error.message);
        }
      }
    };
    window.ucDeleteCloudSave = async function ucDeleteCloudSave(id) {
      if (!UC.backupToken) {
        return;
      }
      try {
        await ucFetch(`/api/v1/cloudsaves/${encodeURIComponent(id)}`, {
          method: 'DELETE',
          headers: { 'X-Backup-Token': UC.backupToken },
        });
        if (typeof showGuideToast === 'function') {
          showGuideToast('Deleted Cloud Save');
        }
        await ucLoadCloudSaves();
      } catch (error) {
        if (typeof showGuideToast === 'function') {
          showGuideToast('Delete failed: ' + error.message);
        }
      }
    };

    // --- 3. Mystery Gift Calendar (67 Live Wonder Cards) ---
    function ucResolveGiftAbility(p, abilityType) {
      const abs = p?.ab || [];
      const clean = (s) => (s && s !== '--' ? s : '');
      if (abilityType === 2 && clean(abs[2])) {
        return { name: abs[2], isHa: true };
      }
      if (abilityType === 1 && clean(abs[1])) {
        return { name: abs[1], isHa: false };
      }
      return { name: clean(abs[0]) || clean(abs[1]) || clean(abs[2]) || '', isHa: false };
    }
    window.ucOpenGiftDetails = function ucOpenGiftDetails(giftId) {
      const g = _ucGiftsCache.find((x) => String(x.id) === String(giftId));
      if (!g) {
        return;
      }
      const p = g.species ? dexLookup(g.species, g.form || 0) : null;
      const itemInfo = g.item ? PF_DATA.itemsById[String(g.item)] : null;
      if (!p) {
        if (itemInfo && typeof openItemModal === 'function') {
          openItemModal(itemInfo[1]);
        }
        return;
      }
      const ab = ucResolveGiftAbility(p, g.abilityType);
      const ballInfo = g.ball ? PF_DATA.itemsById[String(g.ball)] : null;
      const mvIds = (g.moves || []).filter((m) => m > 0 && MOVES[m]).slice(0, 4);
      const st = g.status || (g.active ? 'active' : 'upcoming');
      const dateTxt = g.startsAt && g.endsAt ? `${g.startsAt} → ${g.endsAt}` : g.startsAt || 'Always Active';
      openDexModal(p.i, '', undefined, {
        kind: 'gift',
        tr: g.title || 'Mystery Gift',
        title: g.title || 'Mystery Gift',
        eventName: g.eventName || 'Special Distribution',
        lv: g.level || 1,
        ab: ab.name,
        isHa: ab.isHa,
        it: itemInfo ? itemInfo[0] : '',
        itKey: itemInfo ? itemInfo[1] : '',
        ball: ballInfo ? ballInfo[0] : '',
        ballKey: ballInfo ? ballInfo[1] : '',
        otName: g.otName || '',
        trainerId: g.trainerId || 0,
        mvs: mvIds,
        bs: (p.st || []).slice(0, 6),
        sh: g.shiny ? 1 : 0,
        perfectIvs: Boolean(g.perfectIvs),
        isEgg: Boolean(g.isEgg),
        status: st,
        dateTxt,
        text: (g.text || '').replaceAll(/\s+/g, ' ').trim(),
      });
    };
    window.ucSetGiftFilter = function ucSetGiftFilter(f) {
      profileTabs.gifts = f;
      ucRenderGifts();
    };
    window.ucLoadGifts = async function ucLoadGifts() {
      const grid = document.querySelector('#uc-gift-grid');
      if (grid && _ucGiftsCache.length === 0) {
        grid.innerHTML = '<div class="loading-preview uc-empty">Loading Mystery Gift calendar…</div>';
      }
      try {
        const d = await ucFetch('/api/v1/gifts?game=boundless-b2&schedule=all');
        _ucLoaded.gifts = true;
        _ucGiftsCache = d.gifts || [];
        const badge = document.querySelector('#uc-gifts-cnt');
        if (badge) {
          const act =
            d.activeCount == null
              ? _ucGiftsCache.filter((g) => g.active || g.status === 'active').length
              : d.activeCount;
          badge.textContent = `${act} LIVE`;
          badge.hidden = act <= 0;
        }
        ucRenderGifts();
      } catch (error) {
        if (grid) {
          grid.innerHTML = `<div class="uc-empty">Could not load Mystery Gifts: ${esc(error.message)}</div>`;
        }
      }
    };
    window.ucRenderGifts = function ucRenderGifts() {
      const grid = document.querySelector('#uc-gift-grid');
      if (!grid) {
        return;
      }
      const q = (document.querySelector('#uc-gift-q')?.value || '').trim().toLowerCase();
      const order = { active: 0, upcoming: 1, ended: 2 };
      const stLbls = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
      const rows = _ucGiftsCache
        .filter((g) => {
          const st = g.status || (g.active ? 'active' : 'upcoming');
          if (profileTabs.gifts !== 'all' && st !== profileTabs.gifts) {
            return false;
          }
          if (q) {
            const sp = g.species ? dexLookup(g.species, g.form || 0) : null;
            const it = g.item ? PF_DATA.itemsById[String(g.item)]?.[0] : '';
            const ab = sp ? ucResolveGiftAbility(sp, g.abilityType).name : '';
            const mvs = (g.moves || []).map((m) => MOVES[m]?.[0] || '').join(' ');
            const hay =
              `${g.title || ''} ${g.eventName || ''} ${g.text || ''} ${sp?.n || ''} ${ab} ${it || ''} ${mvs} ${g.otName || ''}`.toLowerCase();
            if (!hay.includes(q)) {
              return false;
            }
          }
          return true;
        })
        .sort((a, b) => {
          const sa = order[a.status || (a.active ? 'active' : 'upcoming')] ?? 1;
          const sb = order[b.status || (b.active ? 'active' : 'upcoming')] ?? 1;
          if (sa !== sb) {
            return sa - sb;
          }
          return (a.startsAtMs || 0) - (b.startsAtMs || 0);
        });
      if (rows.length === 0) {
        grid.innerHTML = '<div class="uc-empty col-span-full!">No Mystery Gifts match this filter.</div>';
        return;
      }
      grid.innerHTML = rows
        .map((g) => {
          const st = g.status || (g.active ? 'active' : 'upcoming');
          const isLive = st === 'active';
          const isEnded = st === 'ended';
          const p = g.species ? dexLookup(g.species, g.form || 0) : null;
          const spr = g.species ? ucMonSpr(g.species, g.form || 0, g.shiny) : '';
          const itemInfo = g.item ? PF_DATA.itemsById[String(g.item)] : null;
          const ballInfo = g.ball ? PF_DATA.itemsById[String(g.ball)] : null;
          const dateTxt = g.startsAt && g.endsAt ? `${g.startsAt} → ${g.endsAt}` : g.startsAt || 'Always Active';
          const stPill = isLive
            ? '<span class="pf-pill is-ok"><span class="uc-dot w-1.5 h-1.5 rounded-[50%] shrink-0 bg-current inline-block"></span>LIVE</span>'
            : isEnded
              ? '<span class="pf-pill">Ended</span>'
              : '<span class="pf-pill is-warn"><svg class="ui-ic" aria-hidden="true"><use href="#ic-calendar"/></svg>Upcoming</span>';
          const descTxt = (
            g.text ||
            'Claim from the Deliveryman inside any Pokémon Center via Mystery Gift → Receive via Nintendo WFC.'
          )
            .replaceAll(/\s+/g, ' ')
            .trim();
          const evFoot = `${g.eventName || 'Special Distribution'} · ${dateTxt}`;

          if (!p) {
            const itKey = itemInfo ? itemInfo[1] : '';
            const itIcUrl = itKey ? ITEM_ICONS[itKey] : '';
            const itDesc =
              (itKey && ITEMS_DB[itKey]?.[3]) ||
              'Claim from the Deliveryman in any Pokémon Center via Mystery Gift → Receive via Nintendo WFC.';
            return (
              `<article class="dex-card uc-gift-card is-item-gift${isLive ? ' is-live' : isEnded ? ' is-ended' : ''}" data-gift-id="${esc(String(g.id))}" role="button" tabindex="0">` +
              `<div class="dex-card-hdr">` +
              `<div class="dex-nm"><span class="uc-gift-sp-nm whitespace-nowrap overflow-hidden text-ellipsis min-w-0" title="${esc(g.title || 'Mystery Gift')}">${esc(g.title || 'Mystery Gift')}</span></div>` +
              `<div class="dex-card-hdr-r">${stPill}</div>` +
              `</div>` +
              `<div class="dex-card-body">` +
              `<div class="dex-spr uc-gift-item-spr">${itIcUrl ? `<img src="${itIcUrl}" alt="${esc(itemInfo[0])}" loading="lazy">` : `<svg class="ui-ic ui-ic-gold uc-gift-spr-ic" aria-hidden="true"><use href="#ic-gift"/></svg>`}</div>` +
              `<div class="uc-gift-info flex-1 min-w-0">` +
              `<div class="dex-cat">Special Item Distribution</div>` +
              `<div class="dex-abs">${itemInfo ? `<b class="clk-inline" data-item-link="${esc(itKey)}">${esc(itemInfo[0])}</b>` : '<b>Mystery Gift Item</b>'} · <span>Deliveryman</span></div>` +
              `<div class="dex-desc-snip" title="${esc(descTxt)}">${esc(descTxt)}</div>` +
              `</div>` +
              `</div>` +
              `<div class="mv-list uc-gift-mvs is-item-only">` +
              `<div class="uc-gift-item-banner flex-1 flex items-center gap-2 py-[7px] px-2.5 rounded-[7px] bg-slate-50 [border:1px_dashed_#cbd5e1] text-[11px] text-slate-600 leading-[1.35]"><span class="uc-gift-item-eff" title="${esc(itDesc)}">${esc(itDesc)}</span></div>` +
              `</div>` +
              `<div class="dex-card-foot">` +
              `<span class="uc-gift-ev min-w-0 overflow-hidden text-ellipsis whitespace-nowrap" title="${esc(evFoot)}">${esc(evFoot)}</span>${
                itemInfo ? `<span class="dex-card-cta">Item →</span>` : `<span class="pf-muted">WFC Event</span>`
              }</div>` +
              `</article>`
            );
          }

          const ab = ucResolveGiftAbility(p, g.abilityType);
          const abKey = ab.name ? ab.name.toLowerCase().replaceAll(/[^a-z0-9]/g, '') : '';
          const abHtml = ab.name
            ? `<b class="clk-inline${ab.isHa ? ' uc-gift-ha' : ''}" data-ab-link="${esc(abKey)}">${ab.isHa ? 'HA: ' : ''}${esc(ab.name)}</b>`
            : '';
          const itKey = itemInfo ? itemInfo[1] : '';
          const itIc =
            itKey && ITEM_ICONS[itKey]
              ? `<img class="uc-gift-inline-ic w-3.5 h-3.5 object-contain [image-rendering:pixelated] shrink-0 align-middle" src="${ITEM_ICONS[itKey]}" alt="">`
              : '';
          const itemHtml = itemInfo
            ? `<span class="clk-inline uc-gift-item" data-item-link="${esc(itKey)}">${itIc}${esc(itemInfo[0])}</span>`
            : '';
          const ballKey = ballInfo ? ballInfo[1] : '';
          const ballIc =
            ballKey && ITEM_ICONS[ballKey]
              ? `<img class="uc-gift-inline-ic w-3.5 h-3.5 object-contain [image-rendering:pixelated] shrink-0 align-middle" src="${ITEM_ICONS[ballKey]}" alt="" title="${esc(ballInfo[0])}">`
              : '';
          const otHtml = g.otName
            ? `<span class="uc-gift-ot">${ballIc}OT: ${esc(g.otName)}</span>`
            : ballInfo
              ? `<span class="uc-gift-ot">${ballIc}${esc(ballInfo[0])}</span>`
              : '';
          const loadoutBits = [abHtml, itemHtml, otHtml]
            .filter(Boolean)
            .join('<span class="uc-gift-sep opacity-45">·</span>');

          const statsHtml = `<div class="dex-mini-stats">${stLbls.map((lb, si) => `<div class="dex-ms"><span>${lb}</span><b>${p.st[si]}</b></div>`).join('')}</div>`;
          const mvIds = (g.moves || []).filter((m) => m > 0 && MOVES[m]).slice(0, 4);
          const mvRowsHtml = mvIds
            .map((mid) => {
              const mv = MOVES[mid];
              const isVar = mv[3] === 1;
              const bp = mv[3] > 1 ? String(mv[3]) : isVar ? 'Var' : ' - ';
              const bpCls = isVar ? ' is-var' : mv[3] <= 0 ? ' is-dash' : '';
              const isStab = mv[2] !== 0 && (p.t || []).includes(mv[1]);
              const stabTag = isStab ? '<span class="mcb-stab" title="1.5× Same-Type Attack Bonus">STAB</span>' : '';
              return (
                `<div class="mv-row clk-row uc-gift-mv" data-move-link="${mid}" role="button" tabindex="0" title="Click for full move details">` +
                `${tpill(mv[1])}` +
                `<span class="mv-nm"><span class="uc-mv-txt whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(mv[0])}</span>${stabTag}</span>` +
                `${catImg(mv[2])}` +
                `<span class="mv-bp${bpCls}">${bp}</span>` +
                `</div>`
              );
            })
            .join('');
          const typeBadges = (p.t || []).map(tpill).join('');

          return (
            `<article class="dex-card uc-gift-card${g.shiny ? ' shiny-card' : ''}${isLive ? ' is-live' : isEnded ? ' is-ended' : ''}" data-gift-id="${esc(String(g.id))}" role="button" tabindex="0">` +
            `<div class="dex-card-hdr">` +
            `<div class="dex-nm">` +
            `<span class="dex-num">#${String(p.d).padStart(3, '0')}</span>` +
            `<span class="uc-gift-sp-nm whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(p.n)}</span>${
              g.level ? `<span class="mon-lv">Lv ${g.level}</span>` : ''
            }${
              g.shiny
                ? `<span class="shiny-boss-tag" title="Guaranteed Shiny!"><svg class="ui-ic" aria-hidden="true"><use href="#ic-sparkle"/></svg>SHINY</span>`
                : ''
            }${
              g.perfectIvs
                ? `<span class="uc-gift-iv-tag bg-[#dcfce7] text-[#15803d] [border:1px_solid_#86efac]" title="Guaranteed 6×31 IVs">6×31</span>`
                : ''
            }${
              g.isEgg
                ? `<span class="uc-gift-egg-tag"><svg class="ui-ic" aria-hidden="true"><use href="#ic-egg"/></svg>EGG</span>`
                : ''
            }</div>` +
            `<div class="dex-card-hdr-r">` +
            `<div class="dex-card-types">${typeBadges}</div>${stPill}</div>` +
            `</div>` +
            `<div class="dex-card-body">` +
            `<img class="dex-spr${g.shiny ? ' shiny-on' : ''}" src="${spr}" alt="${esc(p.n)}${g.shiny ? ' (Shiny)' : ''}" width="68" height="68" loading="lazy" decoding="async">` +
            `<div class="uc-gift-info flex-1 min-w-0">` +
            `<div class="dex-cat uc-gift-ev-ttl" title="${esc(g.title || 'Mystery Gift')}">${esc(g.title || 'Mystery Gift')}</div>` +
            `<div class="dex-abs uc-gift-loadout">${loadoutBits || '<span class="pf-muted">Special Distribution</span>'}</div>${
              statsHtml
            }<div class="dex-desc-snip" title="${esc(descTxt)}">${esc(descTxt)}</div>` +
            `</div>` +
            `</div>` +
            `<div class="mv-list uc-gift-mvs">${mvRowsHtml}</div>` +
            `<div class="dex-card-foot">` +
            `<span class="uc-gift-ev min-w-0 overflow-hidden text-ellipsis whitespace-nowrap" title="${esc(evFoot)}">BST <b>${p.st[6]}</b> · ${esc(evFoot)}</span>` +
            `<span class="dex-card-cta">Details →</span>` +
            `</div>` +
            `</article>`
          );
        })
        .join('');
    };

    // --- 4. GTS Browser ---
    window.ucLoadGts = async function ucLoadGts() {
      const grid = document.querySelector('#uc-gts-grid');
      if (grid) {
        grid.innerHTML = '<div class="loading-preview uc-empty col-span-full!">Loading live GTS listings…</div>';
      }
      try {
        const openOnly = profileChecks['uc-gts-open'] ? '&openOnly=1' : '';
        const d = await ucFetch(`/api/v1/dpw/gts/listings?game=boundless-b2${openOnly}`);
        _ucLoaded.gts = true;
        _ucGtsCache = d.listings || [];
        const badge = document.querySelector('#uc-gts-cnt');
        if (badge) {
          badge.textContent = String(_ucGtsCache.length);
          badge.hidden = _ucGtsCache.length === 0;
        }
        ucRenderGts();
      } catch (error) {
        if (grid) {
          grid.innerHTML = `<div class="uc-empty col-span-full!">Could not load GTS listings: ${esc(error.message)}</div>`;
        }
      }
    };
    window.ucRenderGts = function ucRenderGts() {
      const grid = document.querySelector('#uc-gts-grid');
      if (!grid) {
        return;
      }
      const oq = (document.querySelector('#uc-gts-offer-q')?.value || '').trim().toLowerCase();
      const wq = (document.querySelector('#uc-gts-want-q')?.value || '').trim().toLowerCase();
      const gSym = (g) => (g === 1 ? '♂' : g === 2 ? '♀' : '');
      const rows = _ucGtsCache.filter((r) => {
        const op = dexLookup(r.species, r.form || 0);
        const wp = r.wantSpecies ? dexLookup(r.wantSpecies, 0) : null;
        if (oq && !`${op?.n || ''} ${r.trainerName || ''}`.toLowerCase().includes(oq)) {
          return false;
        }
        if (wq && !(wp?.n || '').toLowerCase().includes(wq)) {
          return false;
        }
        return true;
      });
      if (rows.length === 0) {
        grid.innerHTML =
          '<div class="uc-empty col-span-full!">No active GTS listings found right now. Deposit a Pokémon at any Pokémon Center GTS desk on 3DS to appear here live!</div>';
        return;
      }
      grid.innerHTML = rows
        .map((r) => {
          const op = dexLookup(r.species, r.form || 0);
          const wp = r.wantSpecies ? dexLookup(r.wantSpecies, 0) : null;
          const oSpr = ucMonSpr(r.species, r.form || 0, r.shiny);
          const wSpr = r.wantSpecies ? ucMonSpr(r.wantSpecies, 0, false) : '';
          const itInfo = r.heldItem ? PF_DATA.itemsById[String(r.heldItem)] : null;
          const abNm = r.ability ? PF_DATA.abilities[r.ability] || '' : '';
          const wantLv = !r.wantMinLv && !r.wantMaxLv ? 'Any Lv' : `Lv ${r.wantMinLv || 1}–${r.wantMaxLv || 100}`;
          return (
            `<div class="uc-gts-card rounded-[13px] py-3 px-[13px] flex flex-col gap-[9px] [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] min-w-0">` +
            `<div class="uc-gts-pair grid grid-cols-[minmax(0,_1fr)_auto_minmax(0,_1fr)] gap-2 items-center">` +
            `<div class="uc-gts-side cursor-pointer!"${op ? ` data-dex="${op.i}"` : ''}>${
              oSpr ? `<img src="${oSpr}" alt="${esc(op?.n || '')}">` : ''
            }<div class="min-w-0"><div class="font-black text-[12.5px]">${r.shiny ? '✨ ' : ''}${esc(op?.n || '#' + r.species)} ${gSym(r.gender)}</div>` +
            `<div class="pf-muted text-[11px]!">Lv ${r.level || '?'}${abNm ? ' · ' + esc(abNm) : ''}</div>${
              itInfo
                ? `<div class="pf-muted text-[10.5px]!">🎒 <span class="clk-inline" data-item-link="${esc(itInfo[1])}">${esc(itInfo[0])}</span></div>`
                : ''
            }</div></div>` +
            `<div class="uc-gts-arr text-[14px] font-black text-[#6366f1] text-center">⇄<div class="text-[9.5px] uppercase">Wants</div></div>` +
            `<div class="uc-gts-side cursor-pointer!"${wp ? ` data-dex="${wp.i}"` : ''}>${
              wSpr ? `<img src="${wSpr}" alt="${esc(wp?.n || '')}">` : ''
            }<div class="min-w-0"><div class="font-black text-[12.5px]">${esc(wp?.n || '#' + r.wantSpecies)} ${gSym(r.wantGender) || 'Any'}</div>` +
            `<div class="pf-muted text-[11px]!">${esc(wantLv)}</div></div></div>` +
            `</div>` +
            `<div class="pf-row justify-between! text-[11px]!">` +
            `<span class="pf-muted">Trainer: <b>${esc(r.trainerName || 'Unknown')}</b>${r.otTid ? ' · TID ' + String(r.otTid).padStart(5, '0') : ''}</span>` +
            `<span class="pf-muted">${r.postedMs ? ucTimeAgo(r.postedMs) : ''}</span>` +
            `</div></div>`
          );
        })
        .join('');
    };

    const SEASON_LABELS = ['🌸 Spring', '☀ Summer', '🍂 Autumn', '❄ Winter'];
    function pfZoneName(zid) {
      if (zid == null) {
        return ' - ';
      }
      const z = PF_DATA.zones[String(zid)];
      return z ? z[0] : 'Unknown Area';
    }
    function liveBattleRoster(battle) {
      if (!battle) return [];
      const mons = getTrainerMons();
      const keys = (battle.trainers || []).flatMap((tid) => getTrainers()[tid]?.k || []);
      const reported = battle.opponents?.length ? battle.opponents : keys.map(() => null);
      if (battle.kind === 'wild' && reported.length === 1) return []; // Battle button opens it.
      const available = new Set(keys);
      return reported.slice(0, 6).flatMap((opp, index) => {
        const key = keys[index];
        const mon = opp ? dexLookup(opp.species, opp.form) : DEX_BY_I[mons[key]?.i];
        if (!mon) return [];
        const matches = (k) => available.has(k) && mons[k]?.i === mon.i;
        const slotKey = matches(key) ? key : keys.find(matches);
        if (slotKey) available.delete(slotKey);
        return [
          {
            slot: index + 1,
            name: mon.n,
            sprite: MON_IMG[mon.s],
            level: opp?.level || (slotKey && getScaledMon(mons[slotKey]).lv),
            open: () => openDexModal(mon.i, slotKey),
          },
        ];
      });
    }

    function pfUpdateLiveBar() {
      liveOpponents.set(liveBattleRoster(_activeBattle));

      const locEl = document.querySelector('#ls-live-loc');
      const seasonEl = document.querySelector('#ls-season-pill');
      const bBtn = document.querySelector('#ls-battle-btn');
      const tbBtn = document.querySelector('#tb-live-battle');
      const tbTxt = document.querySelector('#tb-lb-txt');
      const sPill = document.querySelector('#ls-synced-pill');
      const zoneName = PF.zoneId != null ? pfZoneName(PF.zoneId) : 'Connected';
      if (locEl) locEl.textContent = PF.zoneId != null ? '📍 ' + zoneName : zoneName;
      const compactZone = document.getElementById('ls-zone-name');
      if (compactZone) {
        compactZone.textContent = zoneName.replace(/ \(.+\)$/, '');
        compactZone.parentElement.title = 'Jump to ' + zoneName;
      }
      if (seasonEl) {
        const sLbl = PF.season != null && SEASON_LABELS[PF.season] ? SEASON_LABELS[PF.season] : '';
        if (sLbl) {
          seasonEl.textContent = sLbl;
          seasonEl.hidden = false;
        } else {
          seasonEl.hidden = true;
        }
      }
      if (sPill) {
        if (_lsSessionSynced > 0) {
          sPill.innerHTML = `<svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-check"/></svg> ${
            _lsSessionSynced
          }<span class="synced-label"> synced</span>`;
          sPill.title = _lsSessionSynced + ' synced';
          sPill.hidden = false;
        } else {
          sPill.hidden = true;
        }
      }
      pfSyncAutoFollowUi();
      let battleLabel = '';
      let battleTitle = '';
      let isShiny = false;
      let isWild = false;
      if (_activeBattle?.kind === 'trainer' && _activeBattle.trainers?.[0]) {
        const tid = Number(_activeBattle.trainers[0]);
        const bInfo = (PF_DATA.sync?.tidToBoss || {})[String(tid)];
        const tr = getTrainers()[String(tid)];
        const tName = bInfo?.[1] || (tr ? tr.n : `Trainer #${tid}`);
        battleLabel = `⚔ ${tName}`;
        battleTitle = `Open battle modal: ${tName}`;
      } else if (
        _activeBattle?.kind === 'wild' &&
        Array.isArray(_activeBattle.opponents) &&
        _activeBattle.opponents[0]
      ) {
        const opp = _activeBattle.opponents.find((o) => o?.shiny) || _activeBattle.opponents[0];
        const dm = dexLookup(opp.species, opp.form || 0);
        const mName = dm ? dm.n : `#${opp.species}`;
        const extra = _activeBattle.opponents.length > 1 ? ` +${_activeBattle.opponents.length - 1}` : '';
        const lvTxt = opp.level ? ` Lv ${opp.level}` : '';
        isWild = true;
        isShiny = Boolean(opp.shiny);
        battleLabel = (isShiny ? '✨ ' : '🌿 ') + mName + extra + lvTxt;
        battleTitle = `Open Pokédex modal: ${mName}`;
      }
      if (bBtn) {
        if (battleLabel) {
          bBtn.textContent = battleLabel;
          bBtn.title = battleTitle;
          bBtn.classList.toggle('is-wild', isWild);
          bBtn.classList.toggle('is-shiny', isShiny);
          bBtn.hidden = false;
        } else {
          bBtn.classList.remove('is-wild', 'is-shiny');
          bBtn.hidden = true;
        }
      }
      if (tbBtn) {
        if (battleLabel) {
          if (tbTxt) {
            tbTxt.textContent = battleLabel;
          }
          tbBtn.title = battleTitle;
          tbBtn.classList.toggle('is-wild', isWild);
          tbBtn.classList.toggle('is-shiny', isShiny);
          tbBtn.hidden = false;
        } else {
          tbBtn.classList.remove('is-wild', 'is-shiny');
          tbBtn.hidden = true;
        }
      }
    }
    window.pfJumpLiveZone = function pfJumpLiveZone() {
      if (PF.zoneId == null) {
        return;
      }
      const z = PF_DATA.zones[String(PF.zoneId)];
      if (z?.[1]) {
        pfScrollToGuideAnchor(z[1], 'ls-battle-hi');
      } else {
        setGuideView('guide');
      }
    };
    window.pfOpenLiveBattleModal = function pfOpenLiveBattleModal() {
      if (!_activeBattle) {
        return;
      }
      if (_activeBattle.kind === 'trainer' && _activeBattle.trainers?.[0]) {
        const tid = Number(_activeBattle.trainers[0]);
        if (typeof openTrainerModal === 'function' && getTrainers()[String(tid)]) {
          openTrainerModal(tid);
        } else {
          pfScrollToActiveBattle(_activeBattle, true);
        }
      } else if (
        _activeBattle.kind === 'wild' &&
        Array.isArray(_activeBattle.opponents) &&
        _activeBattle.opponents[0]
      ) {
        const opp = _activeBattle.opponents.find((o) => o?.shiny) || _activeBattle.opponents[0];
        const dm = dexLookup(opp.species, opp.form || 0);
        if (dm && typeof openDexModal === 'function') {
          openDexModal(dm.i);
        }
      }
    };
    window.pfOpenLiveBattle = window.pfOpenLiveBattleModal;

    // =========================================================================
    // 4. Local File Import + File System Access API Auto-Sync
    // =========================================================================
    /** @type {FileSystemFileHandle | null} */
    let _fileHandle = null;
    let _filePollFiber = null;
    let _lastFileMtime = 0;
    let _lastRawSaveName = '';

    async function pfImportSaveBytes(bytes, fileName) {
      const msgEl = document.querySelector('#sav-msg');
      const pill = document.querySelector('#sav-status-pill');
      try {
        const parsed = parseBb2Save(bytes);
        _lastRawSaveBytes = bytes;
        _lastRawSaveName = fileName || 'bb2-save.sav';
        applySyncedProfile(parsed, `Imported ${fileName} (${parsed.trainer}, ${parsed.caughtIds.length} caught)`);
        if (pill) {
          pill.className = 'pf-pill is-ok';
          pill.textContent = fileName;
        }
        if (msgEl) {
          msgEl.textContent = `Loaded ${parsed.trainer} (ID ${parsed.tid}) · ${parsed.caughtIds.length} caught · ${popcount(parsed.unovaBadgeMask) + popcount(parsed.johtoBadgeMask)} badges · ${Object.values(parsed.boxes).reduce((a, b) => a + b.mons.length, 0)} PC Pokémon.`;
        }
        await pfSaveBackupBytes(bytes, fileName);
      } catch (error) {
        if (pill) {
          pill.className = 'pf-pill is-err';
          pill.textContent = 'Import Error';
        }
        if (msgEl) {
          msgEl.textContent = error.message || String(error);
        }
      }
    }

    window.pfHandleSaveInput = async function pfHandleSaveInput(inp) {
      const f = inp?.files?.[0];
      if (!f) {
        return;
      }
      const buf = new Uint8Array(await f.arrayBuffer());
      await pfImportSaveBytes(buf, f.name);
      inp.value = '';
    };

    window.pfToggleFileAutoSync = async function pfToggleFileAutoSync() {
      const btn = document.querySelector('#pf-autosync-btn');
      const msgEl = document.querySelector('#sav-msg');
      if (_filePollFiber) {
        Effect.runFork(Fiber.interrupt(_filePollFiber));
        _filePollFiber = null;
        _fileHandle = null;
        if (btn) {
          btn.innerHTML =
            '<svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-trade"/></svg><span>Auto-Sync</span>';
        }
        if (msgEl) {
          msgEl.textContent = 'File Auto-Sync paused.';
        }
        return;
      }
      if (typeof window.showOpenFilePicker !== 'function') {
        if (btn) {
          btn.hidden = true;
        }
        return;
      }
      try {
        const [h] = await window.showOpenFilePicker({
          types: [
            {
              description: 'Boundless Black 2 Saves',
              accept: { 'application/octet-stream': ['.sav', '.dsv', '.srm'] },
            },
          ],
          multiple: false,
        });
        _fileHandle = h;
        const pollOnce = async () => {
          if (_fileHandle !== h) {
            return;
          }
          const f = await _fileHandle.getFile();
          if (_fileHandle === h && f.lastModified !== _lastFileMtime) {
            const bytes = new Uint8Array(await f.arrayBuffer());
            if (_fileHandle !== h) {
              return;
            }
            await pfImportSaveBytes(bytes, f.name);
            if (_fileHandle === h) {
              _lastFileMtime = f.lastModified;
            }
          }
        };
        _lastFileMtime = 0;
        await pollOnce();
        // Slow reads must finish before the next poll can start.
        _filePollFiber = Effect.runFork(
          Effect.forever(
            Effect.gen(function* pollSave() {
              yield* Effect.sleep('3 seconds');
              yield* Effect.ignore(Effect.tryPromise(pollOnce));
            }),
          ),
        );
        if (btn) {
          btn.textContent = '⏹ Stop Auto-Sync';
        }
      } catch (error) {
        if (error.name !== 'AbortError' && msgEl) {
          msgEl.textContent = 'Auto-Sync error: ' + error.message;
        }
      }
    };

    function pfResetSyncedData(opts) {
      const hadSynced =
        PF.source != null ||
        PF.trainer != null ||
        PF.tid != null ||
        (PF.caughtIds && PF.caughtIds.length) ||
        (PF.seenIds && PF.seenIds.length) ||
        (PF.shinySpeciesIds && PF.shinySpeciesIds.length) ||
        (PF.ownedForms && PF.ownedForms.length) ||
        (PF.ownedItemIds && PF.ownedItemIds.length) ||
        (PF.trainerWins && PF.trainerWins.length) ||
        PF.unovaBadgeMask ||
        PF.johtoBadgeMask ||
        PF.firstLeague ||
        PF.johtoLeague;
      if (opts?.onlyIfSynced && !hadSynced) {
        return;
      }
      PF.source = null;
      PF.trainer = null;
      PF.tid = null;
      PF.sid = null;
      PF.money = null;
      PF.playSeconds = 0;
      PF.difficulty = null;
      PF.starter = null;
      PF.zoneId = null;
      PF.season = null;
      PF.caughtIds = [];
      PF.seenIds = [];
      PF.shinySpeciesIds = [];
      PF.ownedForms = [];
      PF.ownedItemIds = [];
      PF.trainerWins = [];
      PF.activeFlags = [];
      PF.workVars = {};
      PF.grottoVisitedMask = 0;
      PF.completedTradeIds = [];
      PF.visitedZones = [];
      PF.party = [];
      PF.boxes = {};
      PF.unovaBadgeMask = 0;
      PF.johtoBadgeMask = 0;
      PF.firstLeague = false;
      PF.johtoLeague = false;
      if (
        opts?.silent &&
        (!PF.manualParty || PF.manualParty.length === 0) &&
        (!PF.journal || PF.journal.length === 0)
      ) {
        try {
          localStorage.removeItem(PF_STORE_KEY);
        } catch {}
      } else {
        savePfState();
      }
      pfRenderAll();
      pfSyncTopDot();
    }

    window.pfClearSyncedData = function pfClearSyncedData() {
      confirmation.current = {
        title: 'Clear imported data?',
        message: 'Clear imported save / LiveSync data from Profile? Your guide progress will stay intact.',
        action: 'Clear data',
        accept: pfResetSyncedData,
      };
    };

    // =========================================================================
    // 5. Profile Dashboard Renderers (Trainer Card, KPIs, Badges, Gen, Alt-Forms)
    // =========================================================================
    function pfGetMergedCaughtSet() {
      const s = new Set(PF.caughtIds || []);
      for (const p of DEX) {
        if (p.f === 0 && TRK[`mon:${p.i}`]) {
          s.add(p.d);
        }
      }
      return s;
    }

    function pfSyncTopDot(lsState) {
      const dot = document.querySelector('#tb-sync-dot');
      if (!dot) {
        return;
      }
      dot.className = 'tb-sync-dot';
      if (lsState === 'live' || _ws?.readyState === 1) {
        dot.classList.add('is-live');
      } else if (lsState === 'connecting') {
        dot.classList.add('is-connecting');
      } else if (PF.source === 'save' || PF.source === 'livesync') {
        dot.classList.add('is-sav');
      }
    }

    function pfRenderHeaderCard() {
      document.documentElement.toggleAttribute('data-has-trainer', Boolean(PF.source));
      const fmtTime = (s) => {
        if (!s) {
          return ' - ';
        }
        const h = Math.floor(s / 3600);
        const m = Math.floor((s % 3600) / 60);
        return `${h}h ${String(m).padStart(2, '0')}m`;
      };
      const set = (id, v) => {
        const el = document.querySelector(`#${id}`);
        if (el) {
          el.textContent = v;
        }
      };
      set('pf-tc-ava', PF.gender === 1 ? '🎀' : '🧢');
      set('pf-tc-name', (PF.source && PF.trainer) || 'Trainer Profile');
      set('pf-kv-tid', PF.tid == null ? ' - ' : String(PF.tid).padStart(5, '0'));
      set('pf-kv-time', fmtTime(PF.playSeconds));
      set('pf-kv-money', PF.money == null ? ' - ' : '₽' + PF.money.toLocaleString());
      const curDiff = PF.difficulty || document.documentElement.dataset.diff || 'normal';
      const curSt = PF.starter || document.documentElement.dataset.starter || 'none';
      set(
        'pf-kv-mode',
        curDiff.charAt(0).toUpperCase() +
          curDiff.slice(1) +
          (curSt === 'none' ? '' : ' · ' + curSt.charAt(0).toUpperCase() + curSt.slice(1)),
      );
      set('pf-kv-loc', pfZoneName(PF.zoneId));
      document.querySelector('#pf-star-u')?.classList.toggle('on', Boolean(PF.firstLeague));
      document.querySelector('#pf-star-j')?.classList.toggle('on', Boolean(PF.johtoLeague));
      const pill = document.querySelector('#pf-source-pill');
      if (pill) {
        pill.hidden = !PF.source;
        pill.className = `pf-pill ${PF.source === 'livesync' ? 'is-ok' : PF.source === 'save' ? 'is-warn' : ''}`;
        pill.textContent =
          PF.source === 'livesync' ? '📡 3DS LiveSync' : PF.source === 'save' ? '💾 Save Imported' : '';
      }
      const clr = document.querySelector('#pf-clear-sync-btn');
      if (clr) {
        clr.hidden = !PF.source;
      }
      const sub = document.querySelector('#pf-tc-sub');
      if (sub) {
        sub.textContent =
          PF.source === 'livesync'
            ? 'Live connected to 3DS C-Gear · Pokédex, Party, Boxes, Badges & Location sync automatically'
            : PF.source === 'save'
              ? 'Imported from your Boundless Black 2 save file'
              : '';
      }
    }

    function pfGetProgressBreakdown() {
      const caught = pfGetMergedCaughtSet();
      const seen = new Set([...(PF.seenIds || []), ...caught]);
      const shinies = new Set(PF.shinySpeciesIds || []);
      const forms = new Set(PF.ownedForms || []);
      const altCatDefs = [
        ['Alolan', ALT_FORM_CATS.alolan],
        ['Galarian', ALT_FORM_CATS.galarian],
        ['Hisuian', ALT_FORM_CATS.hisuian],
        ['Paldean', ALT_FORM_CATS.paldean],
        ['Mega Stones', ALT_FORM_CATS.mega],
        ['G-Max Stones', ALT_FORM_CATS.gmax],
        ['Other Forms', ALT_FORM_CATS.other],
      ];
      let altFormsCount = 0;
      let altFormsTotal = 0;
      const altCats = altCatDefs.map(([lbl, arr]) => {
        const list = arr || [];
        const got = list.filter((p) => forms.has(`${p.d}-${p.f}`) || Boolean(TRK['mon:' + p.i])).length;
        altFormsCount += got;
        altFormsTotal += list.length;
        return { lbl, got, tot: list.length };
      });
      const gens = GEN_RANGES.map(([lbl, lo, hi]) => {
        const tot = hi - lo + 1;
        let got = 0;
        for (let id = lo; id <= hi; id++) {
          if (caught.has(id)) {
            got++;
          }
        }
        return { lbl, got, tot };
      });
      const special = [
        ['Legendaries', PF_DATA.special.legend, 'is-gold'],
        ['Mythicals', PF_DATA.special.mythical, 'is-purple'],
        ['Ultra Beasts', PF_DATA.special.ub, 'is-blue'],
        ['Paradox', PF_DATA.special.paradox, 'is-green'],
      ].map(([lbl, ids, cls]) => ({
        lbl,
        got: (ids || []).filter((id) => caught.has(id)).length,
        tot: (ids || []).length,
        cls,
      }));
      const zonesDone = PF_DATA.zoneDex.filter((z) => {
        const allSp = new Set(z[3].flat());
        return allSp.size > 0 && [...allSp].every((id) => caught.has(id));
      }).length;
      const defeatedTrKeys = new Set();
      const _tkFn = typeof window.trkKeyForTid === 'function' ? window.trkKeyForTid : (t) => `tr:${t}`;
      for (const tid of PF.trainerWins || []) {
        defeatedTrKeys.add(_tkFn(tid));
      }
      if (typeof TRK === 'object' && TRK) {
        Object.keys(TRK).forEach((k) => {
          if (TRK[k] && (k.startsWith('tr:') || k.startsWith('boss:'))) {
            defeatedTrKeys.add(k);
          }
        });
      }
      return {
        source: PF.source,
        trainer: PF.trainer || '',
        caughtCount: caught.size,
        seenCount: seen.size,
        shinyCount: shinies.size,
        shinyTotal: 1025,
        altFormsCount,
        altFormsTotal,
        unovaBadgeMask: PF.unovaBadgeMask || 0,
        johtoBadgeMask: PF.johtoBadgeMask || 0,
        trainersDone: defeatedTrKeys.size,
        trainersTotal: PF_DATA.totalTrainers || 1139,
        uniqueItemsOwned: (PF.ownedItemIds || []).length,
        zonesDone,
        zonesTotal: PF_DATA.zoneDex.length,
        gens,
        special,
        altCats,
      };
    }

    function pfRenderKpis() {
      if (typeof updateTrackerBtn === 'function') {
        updateTrackerBtn();
      }
      const gm = document.querySelector('#guide-modal');
      if (
        gm &&
        gm.classList.contains('is-open') &&
        gm.dataset.mtype === 'tracker' &&
        typeof openTrackerModal === 'function'
      ) {
        openTrackerModal(true);
      }
    }

    // =========================================================================
    // =========================================================================
    // 5B. Reusable Searchable Combobox Engine (Species / Moves / Boss Roster)
    // =========================================================================
    const _COMBO_SPECIES = DEX.map((p) => ({
      val: String(p.i),
      label: p.n,
      num: `#${String(p.d).padStart(3, '0')}`,
      spr: MON_IMG[p.s] || '',
      types: p.t || [],
      search:
        `${p.n} #${p.d} ${String(p.d).padStart(3, '0')} ${(p.t || []).map((ti) => TYPES[ti] || '').join(' ')}`.toLowerCase(),
    }));

    const _COMBO_MOVES = Object.entries(MOVES)
      .filter(([, mv]) => mv && mv[3] > 0)
      .map(([mid, mv]) => ({
        val: String(mid),
        label: mv[0],
        type: mv[1],
        cat: mv[2],
        bp: mv[3],
        search: `${mv[0]} ${TYPES[mv[1]] || ''} ${mv[2] === 1 ? 'physical' : 'special'}`.toLowerCase(),
      }))
      .sort((a, b) => a.label.localeCompare(b.label));

    let _comboBossCache = null;
    let bossDifficulty;
    function _getComboBosses() {
      const diff = document.documentElement.dataset.diff || 'normal';
      if (_comboBossCache && bossDifficulty === diff) {
        return _comboBossCache;
      }
      const rawMap = typeof getTrainerMons === 'function' ? getTrainerMons() || {} : {};
      const list = [];
      for (const [k, raw] of Object.entries(rawMap)) {
        if (raw?.i == null) {
          continue;
        }
        const p = DEX_BY_I[raw.i];
        if (!p) {
          continue;
        }
        const trNm = raw.tr || k.split(':')[0] || 'Trainer';
        const stages = trainerStages(Number(raw.tid), diff);
        for (const stage of stages.length ? stages : [null]) {
          const scaled = getScaledMon(raw, diff, stage?.id);
          list.push({
            val: stage ? k + '@' + stage.id : k,
            label: `${trNm} — ${p.n}${stage ? ' · ' + stage.label : ''}`,
            sub: `Lv ${scaled.lv || '?'}${scaled.it ? ' · ' + scaled.it : ''}`,
            spr: MON_IMG[p.s] || '',
            types: p.t || [],
            search: `${trNm} ${p.n} ${scaled.it || ''} ${raw.ab || ''} ${raw.md || ''}`.toLowerCase(),
          });
        }
      }
      bossDifficulty = diff;
      _comboBossCache = list;
      return list;
    }

    let _activeComboClose = null;
    document.addEventListener('mousedown', (e) => {
      if (_activeComboClose && !(e.target instanceof Element && e.target.closest('.pf-combo'))) {
        _activeComboClose();
      }
    });

    function pfMountCombo(host, opts) {
      if (!host) {
        return null;
      }
      const mode = opts.mode || 'species';
      const placeholder = opts.placeholder || host.dataset.placeholder || 'Search…';
      const clearOnSelect = Boolean(opts.clearOnSelect);
      const allowEmpty = Boolean(opts.allowEmpty);
      let curVal = opts.value == null ? '' : String(opts.value);

      const getItems = () => (mode === 'move' ? _COMBO_MOVES : mode === 'boss' ? _getComboBosses() : _COMBO_SPECIES);
      const findItem = (v) => getItems().find((it) => it.val === String(v)) || null;

      host.classList.add('pf-combo');
      host.innerHTML =
        `<div class="pf-combo-ctrl flex items-center gap-[5px] h-7 min-h-7 py-0 px-[7px] rounded-[7px] [border:1px_solid_#cbd5e1] bg-white box-border [transition:border-color_.14s,_box-shadow_.14s]">` +
        `<span class="pf-combo-lead" aria-hidden="true"></span>` +
        `<input type="text" class="pf-combo-inp" placeholder="${esc(placeholder)}" autocomplete="off" spellcheck="false" role="combobox" aria-expanded="false" aria-autocomplete="list">${
          allowEmpty
            ? `<button type="button" class="pf-combo-clr" title="Clear" aria-label="Clear selection" hidden>×</button>`
            : ''
        }<span class="pf-combo-chev text-[9px] text-slate-400 shrink-0 pointer-events-none" aria-hidden="true">▾</span>` +
        `</div>` +
        `<div class="pf-combo-pop" role="listbox" hidden></div>`;

      const lead = host.querySelector('.pf-combo-lead');
      const inp = host.querySelector('.pf-combo-inp');
      const clrBtn = host.querySelector('.pf-combo-clr');
      const pop = host.querySelector('.pf-combo-pop');

      let isOpen = false;
      let hiIdx = 0;
      let filtered = [];

      const syncDisplay = () => {
        const it = findItem(curVal);
        if (it && !clearOnSelect) {
          inp.value = mode === 'species' ? `${it.num} ${it.label}` : it.label;
          if (mode === 'species' || mode === 'boss') {
            lead.innerHTML = it.spr
              ? `<img class="pf-combo-spr w-5 h-5 object-contain [image-rendering:pixelated] block" src="${it.spr}" alt="">`
              : '';
          } else {
            lead.innerHTML = tpill(it.type);
          }
          lead.hidden = !lead.innerHTML;
        } else {
          inp.value = '';
          lead.innerHTML = `<svg class="ui-ic" aria-hidden="true"><use href="#ic-search"/></svg>`;
          lead.hidden = false;
        }
        if (clrBtn) {
          clrBtn.hidden = !curVal || clearOnSelect;
        }
      };

      const close = () => {
        if (!isOpen) {
          return;
        }
        isOpen = false;
        pop.hidden = true;
        inp.setAttribute('aria-expanded', 'false');
        if (_activeComboClose === close) {
          _activeComboClose = null;
        }
        syncDisplay();
      };

      const renderList = (query) => {
        const q = (query || '').trim().toLowerCase();
        const all = getItems();
        if (q) {
          const starts = [];
          const contains = [];
          for (let i = 0; i < all.length; i++) {
            const it = all[i];
            if (it.label.toLowerCase().startsWith(q) || it.num?.includes(q)) {
              starts.push(it);
            } else if (it.search.includes(q)) {
              contains.push(it);
            }
            if (starts.length + contains.length >= 60) {
              break;
            }
          }
          filtered = starts.concat(contains).slice(0, 42);
        } else {
          filtered = all.slice(0, 42);
        }
        hiIdx = 0;
        if (filtered.length === 0) {
          pop.innerHTML = `<div class="pf-combo-empty p-2.5 text-center text-[11px] text-slate-500">No matches for “${esc(query)}”</div>`;
          return;
        }
        pop.innerHTML = filtered
          .map((it, idx) => {
            const activeCls = (idx === hiIdx ? ' is-hi' : '') + (it.val === curVal ? ' is-sel' : '');
            if (mode === 'move') {
              return (
                `<button type="button" class="pf-combo-opt${activeCls}" data-cidx="${idx}" role="option">` +
                `${tpill(it.type)}<span class="pf-combo-nm flex-auto min-w-0 overflow-hidden text-ellipsis whitespace-nowrap flex flex-col">${esc(it.label)}</span>` +
                `<span class="pf-combo-meta inline-flex items-center gap-[5px] shrink-0 text-[10.5px] tabular-nums">${catImg(it.cat)}<b>${it.bp}</b></span>` +
                `</button>`
              );
            }
            if (mode === 'boss') {
              return (
                `<button type="button" class="pf-combo-opt${activeCls}" data-cidx="${idx}" role="option">${
                  it.spr
                    ? `<img class="pf-combo-opt-spr w-6 h-6 object-contain [image-rendering:pixelated] shrink-0" src="${it.spr}" alt="" loading="lazy">`
                    : ''
                }<span class="pf-combo-nm flex-auto min-w-0 overflow-hidden text-ellipsis whitespace-nowrap flex flex-col"><b>${esc(it.label)}</b><small>${esc(it.sub)}</small></span>` +
                `</button>`
              );
            }
            return (
              `<button type="button" class="pf-combo-opt${activeCls}" data-cidx="${idx}" role="option">${
                it.spr
                  ? `<img class="pf-combo-opt-spr w-6 h-6 object-contain [image-rendering:pixelated] shrink-0" src="${it.spr}" alt="" loading="lazy">`
                  : ''
              }<span class="pf-combo-num">${it.num}</span>` +
              `<span class="pf-combo-nm flex-auto min-w-0 overflow-hidden text-ellipsis whitespace-nowrap flex flex-col">${esc(it.label)}</span>` +
              `<span class="pf-combo-types inline-flex gap-[3px] shrink-0">${(it.types || []).map(tpill).join('')}</span>` +
              `</button>`
            );
          })
          .join('');
      };

      const open = (initialQ) => {
        if (_activeComboClose && _activeComboClose !== close) {
          _activeComboClose();
        }
        isOpen = true;
        _activeComboClose = close;
        renderList(initialQ ?? '');
        pop.hidden = false;
        inp.setAttribute('aria-expanded', 'true');
      };

      const choose = (it) => {
        if (!it) {
          return;
        }
        curVal = clearOnSelect ? '' : it.val;
        close();
        opts.onSelect?.(it.val, it);
      };

      inp.addEventListener('focus', () => {
        if (!isOpen) {
          inp.value = '';
          open('');
        }
      });
      inp.addEventListener('click', () => {
        if (!isOpen) {
          inp.value = '';
          open('');
        }
      });
      inp.addEventListener('input', () => {
        if (isOpen) {
          renderList(inp.value);
        } else {
          open(inp.value);
        }
      });
      inp.addEventListener('keydown', (e) => {
        if (!isOpen && (e.key === 'ArrowDown' || e.key === 'Enter')) {
          e.preventDefault();
          open('');
          return;
        }
        if (!isOpen) {
          return;
        }
        if (e.key === 'Escape') {
          e.preventDefault();
          close();
          inp.blur();
          return;
        }
        if (e.key === 'ArrowDown') {
          e.preventDefault();
          if (filtered.length > 0) {
            hiIdx = (hiIdx + 1) % filtered.length;
            pop.querySelectorAll('.pf-combo-opt').forEach((el, i) => el.classList.toggle('is-hi', i === hiIdx));
            pop.querySelector('.pf-combo-opt.is-hi')?.scrollIntoView({ block: 'nearest' });
          }
        } else if (e.key === 'ArrowUp') {
          e.preventDefault();
          if (filtered.length > 0) {
            hiIdx = (hiIdx - 1 + filtered.length) % filtered.length;
            pop.querySelectorAll('.pf-combo-opt').forEach((el, i) => el.classList.toggle('is-hi', i === hiIdx));
            pop.querySelector('.pf-combo-opt.is-hi')?.scrollIntoView({ block: 'nearest' });
          }
        } else if (e.key === 'Enter') {
          e.preventDefault();
          if (filtered[hiIdx]) {
            choose(filtered[hiIdx]);
          }
        }
      });

      pop.addEventListener('mousedown', (e) => {
        const btn = e.target instanceof Element ? e.target.closest('.pf-combo-opt') : null;
        if (!btn) {
          return;
        }
        e.preventDefault();
        const idx = Number(btn.dataset.cidx);
        if (filtered[idx]) {
          choose(filtered[idx]);
        }
      });

      if (clrBtn) {
        clrBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          curVal = '';
          close();
          opts.onSelect?.('', null);
        });
      }

      syncDisplay();
      return {
        setValue(v) {
          curVal = v == null ? '' : String(v);
          syncDisplay();
        },
        focus() {
          inp.focus();
        },
        close,
      };
    }

    // =========================================================================
    // 6. Active Party Viewer + Team Planner + Interactive 18-Type Coverage Matrix
    // =========================================================================
    let _teamViewMode = 'auto'; // 'auto' | 'synced' | 'planner'
    let _covSelectedType = -1;
    let _plannerCombo = null;

    function pfActiveParty() {
      if (PF.party && PF.party.length > 0) {
        return PF.party;
      }
      return PF.manualParty || [];
    }

    function pfDisplayedTeam() {
      const hasSynced = Boolean(PF.party && PF.party.length);
      if (_teamViewMode === 'planner') {
        return { team: PF.manualParty || [], isPlanner: true, hasSynced };
      }
      if (_teamViewMode === 'synced') {
        return { team: PF.party || [], isPlanner: false, hasSynced };
      }
      return hasSynced
        ? { team: PF.party, isPlanner: false, hasSynced: true }
        : { team: PF.manualParty || [], isPlanner: true, hasSynced: false };
    }

    window.pfSetTeamMode = function pfSetTeamMode(mode) {
      _teamViewMode = mode === 'planner' ? 'planner' : 'synced';
      pfRenderParty();
    };

    window.pfCopySyncedToPlanner = function pfCopySyncedToPlanner() {
      if (!(PF.party && PF.party.length > 0)) {
        pfToast('No synced party loaded yet to clone.', 'warn');
        return;
      }
      PF.manualParty = PF.party.slice(0, 6).map((m) => ({
        species: m.species,
        form: m.form || 0,
        level: m.level || 50,
        shiny: Boolean(m.shiny),
        nickname: m.nickname || '',
        heldItem: m.heldItem || 0,
        ability: m.ability == null ? null : m.ability,
        nature: m.nature == null ? 0 : m.nature,
        ivs: Array.isArray(m.ivs) ? m.ivs.slice(0, 6) : [31, 31, 31, 31, 31, 31],
        evs: Array.isArray(m.evs) ? m.evs.slice(0, 6) : [0, 0, 0, 0, 0, 0],
        moves: Array.isArray(m.moves) ? m.moves.slice(0, 4) : [],
      }));
      _teamViewMode = 'planner';
      savePfState();
      pfRenderParty();
      pfToast(`Cloned ${PF.manualParty.length} synced Pokémon into Team Planner!`);
    };

    window.pfSelectCovType = function pfSelectCovType(ti) {
      _covSelectedType = _covSelectedType === ti || ti < 0 ? -1 : ti;
      pfRenderParty();
    };

    window.pfUpdatePlannerLevel = function pfUpdatePlannerLevel(idx, lv) {
      if (!PF.manualParty?.[idx]) {
        return;
      }
      PF.manualParty[idx].level = Math.max(1, Math.min(100, Number(lv) || 50));
      savePfState();
      pfRenderParty();
    };

    function pfComputePartyStats(m, p) {
      const lv = m.level || 50;
      const natId = m.nature == null ? 0 : Number(m.nature);
      const natNm = NATURE_LIST[natId] || 'Hardy';
      const pRaw = Math.floor(natId / 5);
      const mRaw = natId % 5;
      const pi = pRaw === mRaw ? -1 : G5_NAT_DISP[pRaw];
      const mi = pRaw === mRaw ? -1 : G5_NAT_DISP[mRaw];
      const ivs = Array.isArray(m.ivs) && m.ivs.length === 6 ? m.ivs : [31, 31, 31, 31, 31, 31];
      const evs = Array.isArray(m.evs) && m.evs.length === 6 ? m.evs : [0, 0, 0, 0, 0, 0];
      const bs = (p.st || [50, 50, 50, 50, 50, 50]).slice(0, 6);
      const stats = bs.map((b, i) => {
        if (i === 0) {
          if (m.maxHp > 0) {
            return m.maxHp;
          }
          if (b === 1) {
            return 1;
          }
          return Math.floor(((2 * b + ivs[0] + Math.floor(evs[0] / 4)) * lv) / 100) + lv + 10;
        }
        const raw = Math.floor(((2 * b + ivs[i] + Math.floor(evs[i] / 4)) * lv) / 100) + 5;
        if (i === pi) {
          return Math.floor(raw * 1.1);
        }
        if (i === mi) {
          return Math.floor(raw * 0.9);
        }
        return raw;
      });
      return { lv, natNm, pi, mi, ivs, evs, bs, stats };
    }

    function pfBuildCustomMonPayload(m, p, label) {
      const itemInfo = m.heldItem ? PF_DATA.itemsById[String(m.heldItem)] : null;
      const abNm = (m.ability != null && PF_DATA.abilities[m.ability]) || p.ab?.[0] || '';
      const mvIds = (m.moves || []).filter((mid) => mid > 0 && MOVES[mid]).slice(0, 4);
      const sp = pfComputePartyStats(m, p);
      return {
        kind: 'party',
        tr: label,
        nick: m.nickname || '',
        lv: sp.lv,
        ab: abNm,
        it: itemInfo ? itemInfo[0] : '',
        itKey: itemInfo ? itemInfo[1] : '',
        mvs: mvIds,
        st: sp.stats,
        bs: sp.bs,
        nat: sp.natNm,
        pi: sp.pi,
        mi: sp.mi,
        iv: sp.ivs,
        ev: sp.evs,
        sh: m.shiny ? 1 : 0,
      };
    }

    window.pfOpenPartyMonDetails = function pfOpenPartyMonDetails(idx) {
      const { team, isPlanner } = pfDisplayedTeam();
      const m = team[idx];
      if (!m) {
        return;
      }
      const p = dexLookup(m.species, m.form);
      if (!p) {
        return;
      }
      const label = isPlanner ? 'Team Planner' : PF.trainer ? `${PF.trainer}'s Party` : 'Active Party';
      const payload = pfBuildCustomMonPayload(m, p, label);
      payload.partyIdx = idx;
      openDexModal(p.i, '', undefined, payload);
    };

    function pfRenderParty() {
      const grid = document.querySelector('#pf-party-grid');
      const covGrid = document.querySelector('#pf-cov-grid');
      const covSum = document.querySelector('#pf-cov-summary');
      const covCallout = document.querySelector('#pf-cov-callout');
      const covClearBtn = document.querySelector('#pf-cov-clear-btn');
      const kpiBar = document.querySelector('#pf-team-kpis');
      if (!grid) {
        return;
      }

      const { team, isPlanner, hasSynced } = pfDisplayedTeam();
      const syncedCnt = (PF.party || []).length;
      const planCnt = (PF.manualParty || []).length;

      const scEl = document.querySelector('#pf-tm-synced-cnt');
      const pcEl = document.querySelector('#pf-tm-plan-cnt');
      if (scEl) {
        scEl.textContent = String(syncedCnt);
      }
      if (pcEl) {
        pcEl.textContent = String(planCnt);
      }

      profileTabs.party = isPlanner ? 'planner' : 'synced';
      document.querySelectorAll('#pf-team-mode-bar .pf-seg-btn').forEach((btn) => {
        const want = isPlanner ? 'planner' : 'synced';
        btn.classList.toggle('active', btn.dataset.tmode === want);
      });
      const cloneBtn = document.querySelector('#pf-copy-to-plan-btn');
      if (cloneBtn) {
        cloneBtn.hidden = !hasSynced;
      }
      const comboWrap = document.querySelector('#pf-manual-add-combo');
      if (comboWrap) {
        comboWrap.hidden = !isPlanner && hasSynced;
      }

      // Team summary KPI strip
      if (kpiBar) {
        if (team.length === 0) {
          kpiBar.hidden = true;
        } else {
          let bstSum = 0;
          let lvSum = 0;
          let maxSpe = 0;
          let maxSpeNm = '';
          let totalWeak3 = 0;
          for (const m of team) {
            const p = dexLookup(m.species, m.form);
            if (!p) {
              continue;
            }
            const sp = pfComputePartyStats(m, p);
            lvSum += sp.lv;
            bstSum += p.st?.[6] || 0;
            if (sp.stats[5] > maxSpe) {
              maxSpe = sp.stats[5];
              maxSpeNm = m.nickname || p.n;
            }
          }
          let seTypes = 0;
          for (let ti = 0; ti < TYPES.length; ti++) {
            let off = 0;
            let r = 0;
            let w = 0;
            for (const m of team) {
              const p = dexLookup(m.species, m.form);
              if (!p) {
                continue;
              }
              let dm = TYPE_CHART[ti][p.t[0]];
              if (p.t.length > 1) {
                dm *= TYPE_CHART[ti][p.t[1]];
              }
              if (dm >= 2) {
                w++;
              } else if (dm <= 0.5) {
                r++;
              }
              const mvs = m.moves && m.moves.length > 0 ? m.moves : [];
              let hit = false;
              for (const mid of mvs) {
                const mv = MOVES[mid];
                if (mv && mv[2] !== 0 && TYPE_CHART[mv[1]][ti] >= 2) {
                  hit = true;
                }
              }
              if (mvs.length === 0) {
                for (const st of p.t) {
                  if (TYPE_CHART[st][ti] >= 2) hit = true;
                }
              }
              if (hit) {
                off++;
              }
            }
            if (off > 0) {
              seTypes++;
            }
            if (team.length >= 2 && w >= 2 && r === 0) {
              totalWeak3++;
            }
          }
          kpiBar.hidden = false;
          kpiBar.innerHTML =
            `<span class="pf-stat-chip"><b>${isPlanner ? 'Team Planner' : 'Live Synced'}</b></span>` +
            `<span class="pf-stat-chip">Avg <b>Lv ${Math.round(lvSum / team.length)}</b></span>` +
            `<span class="pf-stat-chip">Avg BST <b>${Math.round(bstSum / team.length)}</b></span>` +
            `<span class="pf-stat-chip">Fastest <b>${esc(maxSpeNm)} (${maxSpe})</b></span>` +
            `<span class="pf-stat-chip${totalWeak3 ? ' is-warn' : ' is-ok'}">SE <b>${seTypes}/18</b>${totalWeak3 ? ` · ${totalWeak3} threat${totalWeak3 > 1 ? 's' : ''}` : ' · Balanced'}</span>`;
        }
      }

      const stLbls = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
      if (team.length === 0) {
        if (!isPlanner && !hasSynced) {
          grid.innerHTML =
            `<div class="pf-empty-pro col-span-full!">` +
            `<div class="pf-empty-ico w-9.5 h-9.5 rounded-[10px] inline-flex items-center justify-center bg-white [border:1px_solid_#e2e8f0] mb-0.5"><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bolt"/></svg></div>` +
            `<b>No Synced Party Loaded Yet</b>` +
            `<span>Connect 3DS LiveSync or import a save file, or switch to <b>Team Planner</b> to build a custom 6-slot squad.</span>` +
            `<div class="pf-row"><button type="button" class="pf-btn pf-btn-sm" onclick="setGuideView('profile','profile')">Go to Trainer Profile →</button>` +
            `<button type="button" class="pf-btn pf-btn-sm pf-primary" onclick="pfSetTeamMode('planner')">Open Team Planner</button></div>` +
            `</div>`;
        } else {
          grid.innerHTML = Array.from(
            { length: 6 },
            (_, i) =>
              `<button type="button" class="pf-pmon-empty" onclick="pfFocusPlannerAdder()">` +
              `<span class="pf-pmon-empty-slot text-[10px] font-extrabold uppercase tracking-[.06em] opacity-75">Slot ${i + 1}</span>` +
              `<span class="pf-pmon-empty-cta">+ Add Pokémon</span>` +
              `</button>`,
          ).join('');
        }
      } else {
        const cards = team.map((m, idx) => {
          const p = dexLookup(m.species, m.form);
          if (!p) {
            return '';
          }
          const spr =
            (m.shiny && typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || MON_IMG[p.s] || '';
          const itemInfo = m.heldItem ? PF_DATA.itemsById[String(m.heldItem)] : null;
          const abNm = (m.ability != null && PF_DATA.abilities[m.ability]) || p.ab?.[0] || '';
          const abKey = abNm ? abNm.toLowerCase().replaceAll(/[^a-z0-9]/g, '') : '';
          const itKey = itemInfo ? itemInfo[1] : '';
          const itIc =
            itKey && ITEM_ICONS[itKey]
              ? `<img class="uc-gift-inline-ic w-3.5 h-3.5 object-contain [image-rendering:pixelated] shrink-0 align-middle" src="${ITEM_ICONS[itKey]}" alt="">`
              : '';
          const sp = pfComputePartyStats(m, p);
          const hpPct = m.maxHp > 0 ? Math.max(0, Math.min(100, Math.round((m.hp / m.maxHp) * 100))) : 100;
          const hpCol = hpPct > 50 ? '#22c55e' : hpPct > 20 ? '#eab308' : '#ef4444';
          const evTot = sp.evs.reduce((a, b) => a + b, 0);
          const all31 = sp.ivs.every((v) => v === 31);
          const ivSum = all31 ? '6×31 IV' : `IV ${sp.ivs.join('/')}`;
          const evSum = evTot > 0 ? ` · ${evTot} EV` : '';

          // Interactive type filter highlight badge
          let covRingCls = '';
          let covBadgeHtml = '';
          if (_covSelectedType >= 0) {
            let defM = TYPE_CHART[_covSelectedType][p.t[0]];
            if (p.t.length > 1) {
              defM *= TYPE_CHART[_covSelectedType][p.t[1]];
            }
            const mvs = m.moves && m.moves.length > 0 ? m.moves : [];
            let hitSe = mvs.some((mid) => {
              const mv = MOVES[mid];
              return mv && mv[2] !== 0 && TYPE_CHART[mv[1]][_covSelectedType] >= 2;
            });
            if (mvs.length === 0) {
              hitSe = p.t.some((st) => TYPE_CHART[st][_covSelectedType] >= 2);
            }
            const badges = [];
            if (defM === 0) {
              covRingCls = ' is-cov-res';
              badges.push('<span class="pf-cov-tag is-imm">IMMUNE</span>');
            } else if (defM >= 4) {
              covRingCls = ' is-cov-weak';
              badges.push('<span class="pf-cov-tag is-weak">4× WEAK</span>');
            } else if (defM >= 2) {
              covRingCls = ' is-cov-weak';
              badges.push('<span class="pf-cov-tag is-weak">2× WEAK</span>');
            } else if (defM <= 0.5) {
              covRingCls = ' is-cov-res';
              badges.push(`<span class="pf-cov-tag is-res">${defM === 0.25 ? '¼×' : '½×'} RES</span>`);
            }
            if (hitSe) {
              if (!covRingCls) {
                covRingCls = ' is-cov-off';
              }
              badges.push('<span class="pf-cov-tag is-off">⚔ HITS SE</span>');
            }
            if (badges.length > 0) {
              covBadgeHtml = `<div class="pf-pmon-covbar flex items-center gap-[5px] py-1 px-2.5 [border-bottom:1px_solid_var(--border,_#e2e8f0)] [background:rgba(15,23,42,.03)]">${badges.join('')}</div>`;
            } else {
              covRingCls = ' is-cov-dim';
            }
          }

          const msCells = stLbls
            .map((lb, si) => {
              const cls = si === sp.pi ? ' ms-plus' : si === sp.mi ? ' ms-minus' : '';
              const arr = si === sp.pi ? '▲' : si === sp.mi ? '▼' : '';
              const sub =
                sp.evs[si] > 0
                  ? `<span class="ms-ev">+${sp.evs[si]}</span>`
                  : `<span class="ms-bs">B${sp.bs[si]}</span>`;
              return (
                `<div class="ms-cell${cls}" title="${lb}: ${sp.stats[si]} (Base ${sp.bs[si]}, IV ${sp.ivs[si]}, EV ${sp.evs[si]})">` +
                `<span class="ms-lbl">${lb}${arr}</span><span class="ms-val">${sp.stats[si]}</span>${sub}</div>`
              );
            })
            .join('');
          const mvHtml = (m.moves || [])
            .filter((mid) => mid > 0 && MOVES[mid])
            .slice(0, 4)
            .map((mid, mi) => {
              const mv = MOVES[mid];
              const isVar = mv[3] === 1;
              const bp = mv[3] > 1 ? String(mv[3]) : isVar ? 'Var' : ' - ';
              const bpCls = isVar ? ' is-var' : mv[3] <= 0 ? ' is-dash' : '';
              const isStab = mv[2] !== 0 && (p.t || []).includes(mv[1]);
              const stabTag = isStab ? '<span class="mcb-stab" title="1.5× Same-Type Attack Bonus">STAB</span>' : '';
              const ppTip = m.pp?.[mi] != null ? ` · ${m.pp[mi]} PP left` : '';
              return (
                `<div class="mv-row clk-row pf-pmon-mv" data-move-link="${mid}" role="button" tabindex="0" title="${esc(mv[0])}${ppTip}  -  Click for full move details">` +
                `${tpill(mv[1])}` +
                `<span class="mv-nm"><span class="uc-mv-txt whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(mv[0])}</span>${stabTag}</span>` +
                `${catImg(mv[2])}` +
                `<span class="mv-bp${bpCls}">${bp}</span>` +
                `</div>`
              );
            })
            .join('');
          const dispNm = m.nickname || p.n;
          const abHtml = abNm ? `<b class="clk-inline" data-ab-link="${esc(abKey)}">${esc(abNm)}</b>` : '<b> - </b>';
          const itHtml = itemInfo
            ? `<span class="clk-inline uc-gift-item" data-item-link="${esc(itKey)}">${itIc}${esc(itemInfo[0])}</span>`
            : '<span class="pf-muted">No Item</span>';
          const lvHtml = isPlanner
            ? `<input type="number" class="pf-pmon-lv-inp" min="1" max="100" value="${sp.lv}" onclick="event.stopPropagation()" onchange="event.stopPropagation();pfUpdatePlannerLevel(${idx},this.value)" title="Edit planner level" aria-label="Level">`
            : `<span class="mon-lv">Lv ${sp.lv}</span>`;
          return (
            `<article class="dex-card pf-pmon${m.shiny ? ' shiny-card' : ''}${covRingCls}" data-party-idx="${idx}" role="button" tabindex="0">${
              covBadgeHtml
            }<div class="dex-card-hdr">` +
            `<div class="dex-nm">` +
            `<span class="dex-num">#${String(p.d).padStart(3, '0')}</span>` +
            `<span class="uc-gift-sp-nm whitespace-nowrap overflow-hidden text-ellipsis min-w-0" title="${esc(dispNm)}">${esc(dispNm)}</span>${
              lvHtml
            }${
              m.shiny
                ? `<span class="shiny-boss-tag" title="Shiny Pokémon"><svg class="ui-ic" aria-hidden="true"><use href="#ic-sparkle"/></svg>SHINY</span>`
                : ''
            }</div>` +
            `<div class="dex-card-hdr-r"><div class="dex-card-types">${(p.t || []).map(tpill).join('')}</div></div>` +
            `</div>` +
            `<div class="dex-card-body">` +
            `<img class="dex-spr${m.shiny ? ' shiny-on' : ''}" src="${spr}" alt="${esc(p.n)}${m.shiny ? ' (Shiny)' : ''}" width="68" height="68" decoding="async">` +
            `<div class="pf-pmon-info flex-1 min-w-0 flex flex-col gap-[5px]">` +
            `<div class="dex-abs uc-gift-loadout">${abHtml}<span class="uc-gift-sep opacity-45">·</span>${itHtml}</div>${
              m.maxHp > 0
                ? `<div class="pf-pmon-hpwrap"><div class="pf-pmon-hpbar flex-1 h-[5px] rounded-full [background:rgba(148,163,184,.25)] overflow-hidden"><div class="pf-pmon-hpfill" style="width:${hpPct}%;background:${hpCol}"></div></div><span class="pf-pmon-hptxt text-[9.5px] font-extrabold text-slate-500 whitespace-nowrap tabular-nums">HP ${m.hp}/${m.maxHp}</span></div>`
                : ''
            }<div class="mon-stats pf-pmon-stats">` +
            `<div class="ms-hdr"><span class="ms-hdr-l" title="${esc(sp.natNm + ' Nature · ' + ivSum + evSum)}"><b>${esc(sp.natNm)}</b> · ${esc(ivSum)}${esc(evSum)}</span><span class="ms-bst">BST ${p.st[6]}</span></div>` +
            `<div class="ms-grid">${msCells}</div>` +
            `</div>` +
            `</div>` +
            `</div>` +
            `<div class="mv-list pf-pmon-mvs">${mvHtml || '<div class="pf-muted text-[11px]! py-1 px-1.5!">No moves recorded.</div>'}</div>` +
            `<div class="dex-card-foot pf-pmon-foot">` +
            `<div class="pf-pmon-acts inline-flex items-center gap-[5px]">` +
            `<button type="button" class="pf-pmon-act" onclick="event.stopPropagation();calcLoadTeamMon(${idx},'a',${isPlanner})" title="Load as Damage Calc Attacker"><svg class="ui-ic ui-ic-rose" aria-hidden="true"><use href="#ic-swords"/></svg>Atk</button>` +
            `<button type="button" class="pf-pmon-act" onclick="event.stopPropagation();calcLoadTeamMon(${idx},'b',${isPlanner})" title="Load as Damage Calc Defender"><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-shield"/></svg>Def</button>${
              isPlanner
                ? `<button type="button" class="pf-pmon-act is-del" onclick="event.stopPropagation();pfRemoveManualPartyMon(${idx})" title="Remove from Team Planner">✕</button>`
                : ''
            }</div>` +
            `<span class="dex-card-cta">Details →</span>` +
            `</div>` +
            `</article>`
          );
        });
        if (isPlanner && team.length < 6) {
          for (let i = team.length; i < 6; i++) {
            cards.push(
              `<button type="button" class="pf-pmon-empty" onclick="pfFocusPlannerAdder()">` +
                `<span class="pf-pmon-empty-slot text-[10px] font-extrabold uppercase tracking-[.06em] opacity-75">Slot ${i + 1}</span>` +
                `<span class="pf-pmon-empty-cta">+ Add Pokémon</span>` +
                `</button>`,
            );
          }
        }
        grid.innerHTML = cards.join('');
      }

      // 18-Type Defensive Weakness & Offensive Coverage Matrix (Interactive!)
      if (covGrid) {
        const weakAlerts = [];
        const uncoveredTypes = [];
        let seCount = 0;
        covGrid.innerHTML = TYPES.map((tnm, ti) => {
          let immune = 0;
          let offSe = 0;
          let resist = 0;
          let weak = 0;
          for (const m of team) {
            const p = dexLookup(m.species, m.form);
            if (!p) {
              continue;
            }
            let defMult = TYPE_CHART[ti][p.t[0]];
            if (p.t.length > 1) {
              defMult *= TYPE_CHART[ti][p.t[1]];
            }
            if (defMult === 0) {
              immune++;
            } else if (defMult >= 2) {
              weak++;
            } else if (defMult <= 0.5) {
              resist++;
            }
            const mvs = m.moves && m.moves.length > 0 ? m.moves : [];
            let hitSe = false;
            for (const mid of mvs) {
              const mv = MOVES[mid];
              if (mv && mv[2] !== 0 && TYPE_CHART[mv[1]][ti] >= 2) {
                hitSe = true;
              }
            }
            if (mvs.length === 0) {
              for (const st of p.t) {
                if (TYPE_CHART[st][ti] >= 2) {
                  hitSe = true;
                }
              }
            }
            if (hitSe) {
              offSe++;
            }
          }
          if (offSe > 0) {
            seCount++;
          } else if (team.length > 0) {
            uncoveredTypes.push({ ti, tnm });
          }
          const defRes = resist + immune;
          const danger = team.length >= 2 && ((weak >= 3 && defRes === 0) || (weak >= 2 && defRes === 0));
          if (danger) {
            weakAlerts.push({ ti, tnm, weak });
          }
          const safe = team.length >= 2 && defRes >= 2 && weak <= 1;
          const selected = _covSelectedType === ti;
          return (
            `<button type="button" class="pf-cov-cell${danger ? ' is-danger' : safe ? ' is-safe' : ''}${selected ? ' is-selected' : ''}" onclick="pfSelectCovType(${ti})" title="Click to highlight party members vs ${esc(tnm)}">` +
            `<div class="pf-cov-top flex items-center justify-between gap-1">${tpill(ti)}<span class="pf-cov-off${offSe > 0 ? ' has-se' : ''}">${offSe > 0 ? `⚔ ${offSe}` : ' - '}</span></div>` +
            `<div class="pf-cov-nums flex justify-between mt-1 font-extrabold tabular-nums">` +
            `<span class="pf-cov-w${weak >= 2 ? ' is-hi' : ''}">W ${weak}</span>` +
            `<span class="pf-cov-r${defRes >= 2 ? ' is-hi' : ''}">${immune > 0 ? `I${immune}·` : ''}R ${resist}</span>` +
            `</div>` +
            `</button>`
          );
        }).join('');

        if (covClearBtn) {
          covClearBtn.hidden = _covSelectedType < 0;
        }
        if (covSum) {
          covSum.textContent =
            team.length > 0
              ? `${seCount}/18 Types Covered Offensively${
                  weakAlerts.length
                    ? ` · ${weakAlerts.length} Unresisted Threat${weakAlerts.length > 1 ? 's' : ''}`
                    : ' · Balanced Defense'
                }`
              : 'Add or sync Pokémon to analyze';
          covSum.className = `pf-pill${team.length ? (weakAlerts.length ? ' is-warn' : ' is-ok') : ''}`;
        }
        if (covCallout) {
          if (team.length === 0) {
            covCallout.hidden = true;
          } else {
            const parts = [];
            if (_covSelectedType >= 0) {
              parts.push(
                `<span class="pf-cov-focus font-bold text-blue-700">Inspecting <b>${esc(TYPES[_covSelectedType])}</b> matchup on party cards above  -  click type again to clear</span>`,
              );
            }
            if (weakAlerts.length > 0) {
              parts.push(
                `<div class="pf-cov-strip"><span class="pf-cov-strip-lbl is-warn">Shared Weaknesses (0 Resists):</span>${weakAlerts.map((w) => `<button type="button" class="pf-cov-chip" onclick="pfSelectCovType(${w.ti})">${tpill(w.ti)} <b>${w.weak}×</b></button>`).join('')}</div>`,
              );
            }
            if (uncoveredTypes.length > 0 && uncoveredTypes.length <= 10) {
              parts.push(
                `<div class="pf-cov-strip"><span class="pf-cov-strip-lbl">No Super-Effective Move vs:</span>${uncoveredTypes.map((u) => `<button type="button" class="pf-cov-chip" onclick="pfSelectCovType(${u.ti})">${tpill(u.ti)}</button>`).join('')}</div>`,
              );
            }
            covCallout.hidden = parts.length === 0;
            covCallout.innerHTML = parts.join('');
          }
        }
      }
    }

    window.pfFocusPlannerAdder = function pfFocusPlannerAdder() {
      _teamViewMode = 'planner';
      pfRenderParty();
      _plannerCombo?.focus();
    };

    window.pfAddManualPartyByIdx = function pfAddManualPartyByIdx(pidx) {
      const p = DEX_BY_I[Number(pidx)];
      if (!p) {
        return;
      }
      if (!PF.manualParty) {
        PF.manualParty = [];
      }
      if (PF.manualParty.length >= 6) {
        pfToast('Team Planner already has 6 Pokémon  -  remove one first.', 'warn');
        return;
      }
      const topMoves = (p.ls || []).slice(-4).map((x) => x[1]);
      PF.manualParty.push({
        species: p.d,
        form: p.f,
        level: 50,
        shiny: false,
        heldItem: 0,
        ability: null,
        nature: 0,
        ivs: [31, 31, 31, 31, 31, 31],
        evs: [0, 0, 0, 0, 0, 0],
        moves: topMoves,
      });
      _teamViewMode = 'planner';
      savePfState();
      pfRenderParty();
      pfToast(`Added ${p.n} to Team Planner.`);
    };
    window.pfAddManualPartyMon = function pfAddManualPartyMon() {
      _plannerCombo?.focus();
    };
    window.pfRemoveManualPartyMon = function pfRemoveManualPartyMon(idx) {
      if (!PF.manualParty) {
        return;
      }
      PF.manualParty.splice(idx, 1);
      savePfState();
      pfRenderParty();
    };

    window.pfOpenObsOverlay = function pfOpenObsOverlay() {
      const { team } = pfDisplayedTeam();
      const w = window.open('', 'bb2_obs_overlay', 'width=860,height=190');
      if (!w) {
        pfToast('Allow pop-ups to open the OBS Stream Overlay window.', 'warn');
        return;
      }
      const cards = team
        .map((m) => {
          const p = dexLookup(m.species, m.form);
          if (!p) {
            return '';
          }
          const spr = (m.shiny && typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || '';
          const hpPct = m.maxHp > 0 ? Math.round((m.hp / m.maxHp) * 100) : 100;
          return teamCard(spr, esc(m.nickname || p.n), m, hpPct);
        })
        .join('');
      w.document.open();
      w.document.write(teamOverlay(cards));
      w.document.close();
    };

    // =========================================================================
    // 7. 40-Box PC Storage Inspector (Split Inspector, 6×5 Layout, Filters & Pager)
    // =========================================================================
    const BOX_PAGE_SIZE = 60;
    let _boxPage = 0;
    let _boxSelected = null; // { box: number, slot: number } | null
    let _boxMapOpen = false;

    function _resolveBoxMonMeta(m) {
      const p = dexLookup(m.species, m.form);
      const itNm = m.heldItem ? PF_DATA.itemsById[String(m.heldItem)]?.[0] || '' : '';
      const abNm = (m.ability != null && PF_DATA.abilities[m.ability]) || p?.ab?.[0] || '';
      const mvNms = (m.moves || []).map((mid) => MOVES[mid]?.[0] || '').filter(Boolean);
      return { name: p?.n || `#${m.species}`, types: p?.t || [], itemName: itNm, abilityName: abNm, moveNames: mvNms };
    }

    function _findStoredMon(boxIdx, slotIdx) {
      const b = PF.boxes[boxIdx];
      const m = b?.mons?.find((x) => Number(x.slot) === Number(slotIdx));
      if (!m) {
        return null;
      }
      return Object.assign({ _box: boxIdx, _bname: b.name || `Box ${boxIdx + 1}` }, m);
    }

    function pfRenderBoxInspector() {
      const panel = document.querySelector('#pf-box-inspector');
      if (!panel) {
        return;
      }
      if (!_boxSelected) {
        panel.innerHTML =
          `<div class="pf-insp-empty flex flex-col items-center text-center gap-[5px] py-6 px-3 text-slate-500">` +
          `<div class="pf-empty-ico w-9.5 h-9.5 rounded-[10px] inline-flex items-center justify-center bg-white [border:1px_solid_#e2e8f0] mb-0.5"><svg class="ui-ic ui-ic-amber" aria-hidden="true"><use href="#ic-box"/></svg></div>` +
          `<b>Select a Stored Pokémon</b>` +
          `<span>Click any Pokémon in the grid to inspect its IVs, EVs, nature, moveset, and send it straight to the Damage Calc or Team Planner.</span>` +
          `</div>`;
        return;
      }
      const m = _findStoredMon(_boxSelected.box, _boxSelected.slot);
      if (!m) {
        _boxSelected = null;
        pfRenderBoxInspector();
        return;
      }
      const p = dexLookup(m.species, m.form);
      if (!p) {
        return;
      }
      const spr =
        (m.shiny && typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || MON_IMG[p.s] || '';
      const itemInfo = m.heldItem ? PF_DATA.itemsById[String(m.heldItem)] : null;
      const itKey = itemInfo ? itemInfo[1] : '';
      const itIc =
        itKey && ITEM_ICONS[itKey]
          ? `<img class="uc-gift-inline-ic w-3.5 h-3.5 object-contain [image-rendering:pixelated] shrink-0 align-middle" src="${ITEM_ICONS[itKey]}" alt="">`
          : '';
      const abNm = (m.ability != null && PF_DATA.abilities[m.ability]) || p.ab?.[0] || ' - ';
      const abKey = abNm === ' - ' ? '' : abNm.toLowerCase().replaceAll(/[^a-z0-9]/g, '');
      const sp = pfComputePartyStats(m, p);
      const natMeta = getNatureMultipliers(m.nature || 0);
      const perfCount = countPerfectIvs(sp.ivs);
      const ivTotal = sumIvs(sp.ivs);
      const evTotal = sp.evs.reduce((a, b) => a + b, 0);
      const stLbls = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
      const statRows = stLbls
        .map((lb, si) => {
          const cls = si === sp.pi ? ' is-plus' : si === sp.mi ? ' is-minus' : '';
          const ivCls = sp.ivs[si] === 31 ? ' is-31' : sp.ivs[si] === 0 ? ' is-0' : '';
          return (
            `<div class="pf-insp-stat${cls}">` +
            `<span class="pf-insp-slbl text-[8px] font-extrabold text-slate-500">${lb}${si === sp.pi ? '▲' : si === sp.mi ? '▼' : ''}</span>` +
            `<b class="pf-insp-sval text-[11.5px] font-black tabular-nums leading-[1.2]">${sp.stats[si]}</b>` +
            `<span class="pf-insp-siv${ivCls}">IV ${sp.ivs[si]}</span>` +
            `<span class="pf-insp-sev text-[8px] font-extrabold text-blue-600">${sp.evs[si] > 0 ? `+${sp.evs[si]}` : '·'}</span>` +
            `</div>`
          );
        })
        .join('');
      const mvHtml = (m.moves || [])
        .filter((mid) => mid > 0 && MOVES[mid])
        .slice(0, 4)
        .map((mid) => {
          const mv = MOVES[mid];
          const bp = mv[3] > 1 ? String(mv[3]) : mv[3] === 1 ? 'Var' : ' - ';
          return (
            `<div class="mv-row clk-row pf-pmon-mv" data-move-link="${mid}" role="button" tabindex="0">` +
            `${tpill(mv[1])}<span class="mv-nm"><span class="uc-mv-txt whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(mv[0])}</span></span>${catImg(mv[2])}<span class="mv-bp">${bp}</span>` +
            `</div>`
          );
        })
        .join('');

      const genderGlyph =
        m.gender === 'M'
          ? ' <span class="text-[#38bdf8]" title="Male">♂</span>'
          : m.gender === 'F'
            ? ' <span class="text-[#f472b6]" title="Female">♀</span>'
            : '';
      const haTag = m.hiddenAbility ? ' <small title="Hidden Ability">(HA)</small>' : '';

      panel.innerHTML =
        `<div class="pf-insp-head flex items-center gap-[9px]">` +
        `<img class="pf-insp-spr${m.shiny ? ' is-shiny' : ''}" src="${spr}" alt="${esc(p.n)}">` +
        `<div class="pf-insp-id min-w-0 flex-1 flex flex-col gap-px">` +
        `<div class="pf-insp-loc">${esc(m._bname)} · Slot ${(m.slot || 0) + 1}</div>` +
        `<div class="pf-insp-name text-[14px] font-black text-slate-900 flex items-center gap-[5px] flex-wrap leading-[1.15]">${m.egg ? `Egg (${esc(p.n)})` : esc(m.nickname || p.n)}${genderGlyph} ${m.shiny ? '<span class="shiny-boss-tag"><svg class="ui-ic" aria-hidden="true"><use href="#ic-sparkle"/></svg>SHINY</span>' : ''}</div>` +
        `<div class="pf-insp-sub text-[11px] text-slate-500">#${String(p.d).padStart(3, '0')} ${esc(p.n)} · <b>Lv ${sp.lv}</b>${m.friendship == null ? '' : ` · ♥${m.friendship}`}</div>` +
        `<div class="pf-insp-types">${(p.t || []).map(tpill).join('')}</div>` +
        `</div>` +
        `</div>` +
        `<div class="pf-insp-kv-grid grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-[5px]">` +
        `<div class="pf-insp-kv"><span>Nature</span><b>${esc(sp.natNm)}</b><small>${esc(natMeta.label)}</small></div>` +
        `<div class="pf-insp-kv"><span>Ability</span><b class="clk-inline" data-ab-link="${esc(abKey)}">${esc(abNm)}</b>${haTag}</div>` +
        `<div class="pf-insp-kv"><span>Held Item</span>${itemInfo ? `<b class="clk-inline uc-gift-item" data-item-link="${esc(itKey)}">${itIc}${esc(itemInfo[0])}</b>` : '<b class="pf-muted">None</b>'}</div>` +
        `<div class="pf-insp-kv"><span>IVs / EVs</span><b>${perfCount === 6 ? '6×31' : `${ivTotal}/186 (${perfCount}×31)`}</b><small>${evTotal} EV</small></div>` +
        `</div>` +
        `<div class="pf-insp-stats grid grid-cols-[repeat(6,_minmax(0,_1fr))] gap-[3px]">${statRows}</div>` +
        `<div class="pf-insp-mvs flex flex-col gap-0.5">${mvHtml || '<div class="pf-muted text-[11px]!">No moves recorded.</div>'}</div>` +
        `<div class="pf-insp-acts grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-[5px] pt-1.5 [border-top:1px_solid_#e2e8f0]">` +
        `<button type="button" class="pf-btn pf-btn-sm pf-primary" onclick="pfSendBoxMonToCalc(${m._box},${m.slot},'a')"><svg class="ui-ic" aria-hidden="true"><use href="#ic-swords"/></svg> → Attacker</button>` +
        `<button type="button" class="pf-btn pf-btn-sm" onclick="pfSendBoxMonToCalc(${m._box},${m.slot},'b')"><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-shield"/></svg> → Defender</button>` +
        `<button type="button" class="pf-btn pf-btn-sm" onclick="pfAddBoxMonToPlanner(${m._box},${m.slot})">+ Planner</button>` +
        `<button type="button" class="pf-btn pf-btn-sm" onclick="pfOpenStoredMonModal(${m._box},${m.slot})">Full Sheet →</button>` +
        `</div>`;
    }

    window.pfSelectBoxMon = function pfSelectBoxMon(boxIdx, slotIdx) {
      _boxSelected = { box: Number(boxIdx), slot: Number(slotIdx) };
      document.querySelectorAll('#pf-box-grid .pf-box-slot').forEach((el) => {
        const on = Number(el.dataset.box) === _boxSelected.box && Number(el.dataset.slot) === _boxSelected.slot;
        el.classList.toggle('is-selected', on);
      });
      pfRenderBoxInspector();
    };

    window.pfSendBoxMonToCalc = function pfSendBoxMonToCalc(boxIdx, slotIdx, side) {
      const m = _findStoredMon(boxIdx, slotIdx);
      if (!m) {
        return;
      }
      calcLoadMonObjTo(side || 'a', m, `${m._bname} Slot ${(m.slot || 0) + 1}`);
      setProfileTab('calc');
      pfToast(
        `Loaded ${m.nickname || dexLookup(m.species, m.form)?.n || 'Pokémon'} into Damage Calc (${side === 'b' ? 'Defender' : 'Attacker'}).`,
      );
    };

    window.pfAddBoxMonToPlanner = function pfAddBoxMonToPlanner(boxIdx, slotIdx) {
      const m = _findStoredMon(boxIdx, slotIdx);
      if (!m) {
        return;
      }
      if (!PF.manualParty) {
        PF.manualParty = [];
      }
      if (PF.manualParty.length >= 6) {
        pfToast('Team Planner already has 6 Pokémon.', 'warn');
        return;
      }
      PF.manualParty.push({
        species: m.species,
        form: m.form || 0,
        level: m.level || 50,
        shiny: Boolean(m.shiny),
        nickname: m.nickname || '',
        heldItem: m.heldItem || 0,
        ability: m.ability ?? null,
        nature: m.nature || 0,
        ivs: Array.isArray(m.ivs) ? m.ivs.slice(0, 6) : [31, 31, 31, 31, 31, 31],
        evs: Array.isArray(m.evs) ? m.evs.slice(0, 6) : [0, 0, 0, 0, 0, 0],
        moves: Array.isArray(m.moves) ? m.moves.slice(0, 4) : [],
      });
      savePfState();
      pfRenderParty();
      pfToast(`Added ${m.nickname || dexLookup(m.species, m.form)?.n || 'Pokémon'} to Team Planner!`);
    };

    window.pfOnBoxSelectChange = function pfOnBoxSelectChange() {
      _boxPage = 0;
      pfRenderBoxes();
    };

    window.pfStepBox = function pfStepBox(delta) {
      const sel = document.querySelector('#pf-box-sel');
      if (!sel) {
        return;
      }
      const totalBoxes = PF.boxesTotal || 40;
      let next = sel.value === 'all' ? (delta > 0 ? 0 : totalBoxes - 1) : Number(sel.value) + delta;
      if (next < 0) {
        next = totalBoxes - 1;
      }
      if (next >= totalBoxes) {
        next = 0;
      }
      sel.value = String(next);
      _boxPage = 0;
      pfRenderBoxes();
    };

    window.pfJumpToBox = function pfJumpToBox(boxIdx) {
      const sel = document.querySelector('#pf-box-sel');
      if (sel) {
        sel.value = String(boxIdx);
      }
      _boxPage = 0;
      pfRenderBoxes();
    };

    window.pfToggleBoxMap = function pfToggleBoxMap() {
      _boxMapOpen = !_boxMapOpen;
      const mapEl = document.querySelector('#pf-box-map');
      const btn = document.querySelector('#pf-box-map-btn');
      if (mapEl) {
        mapEl.hidden = !_boxMapOpen;
      }
      if (btn) {
        btn.classList.toggle('is-active', _boxMapOpen);
        btn.setAttribute('aria-expanded', _boxMapOpen ? 'true' : 'false');
      }
      if (_boxMapOpen) {
        pfRenderBoxes();
      }
    };

    window.pfSetBoxPage = function pfSetBoxPage(pg) {
      _boxPage = Math.max(0, Number(pg) || 0);
      pfRenderBoxes();
    };

    window.pfResetBoxFilters = function pfResetBoxFilters() {
      const q = document.querySelector('#pf-box-q');
      const tp = document.querySelector('#pf-box-type');
      const iv = document.querySelector('#pf-box-iv');
      const so = document.querySelector('#pf-box-sort');

      if (q) {
        q.value = '';
      }
      if (tp) {
        tp.value = '-1';
      }
      if (iv) {
        iv.value = '0';
      }
      if (so) {
        so.value = 'box';
      }
      profileChecks['pf-box-shiny'] = false;
      profileChecks['pf-box-item'] = false;
      profileChecks['pf-box-hideeggs'] = false;
      _boxPage = 0;
      pfRenderBoxes();
    };

    window.pfRenderBoxes = function pfRenderBoxes(resetPage) {
      const sel = document.querySelector('#pf-box-sel');
      const grid = document.querySelector('#pf-box-grid');
      const sum = document.querySelector('#pf-box-summary');
      const kpisEl = document.querySelector('#pf-box-kpis');
      const mapEl = document.querySelector('#pf-box-map');
      const pagerEl = document.querySelector('#pf-box-pager');
      const resetBtn = document.querySelector('#pf-box-reset-btn');
      if (!sel || !grid) {
        return;
      }
      if (resetPage) {
        _boxPage = 0;
      }

      const totalBoxes = PF.boxesTotal || 40;
      const { allMons, stats } = flattenBoxes(PF.boxes, totalBoxes);

      if (sum) {
        sum.textContent = `${stats.totalStored.toLocaleString()} Stored · ${stats.occupiedBoxes}/${totalBoxes} Boxes`;
      }

      // Populate Box Selector cleanly preserving current selection
      const prevVal = sel.value || 'all';
      const opts = [`<option value="all">All Boxes (${stats.totalStored})</option>`];
      for (let bi = 0; bi < totalBoxes; bi++) {
        const b = PF.boxes[bi];
        const cnt = stats.perBoxCounts[bi] || 0;
        const bnm = b?.name || `Box ${bi + 1}`;
        opts.push(`<option value="${bi}">${esc(bnm)} (${cnt}/30)</option>`);
      }
      sel.innerHTML = opts.join('');
      sel.value = [...sel.options].some((opt) => opt.value === prevVal) ? prevVal : 'all';

      // Compact Inline Summary Ribbon (zero vertical bloat)
      if (kpisEl) {
        kpisEl.hidden = !stats.totalStored;
        if (stats.totalStored) {
          kpisEl.innerHTML =
            `<span class="pf-stat-chip"><b>${stats.totalStored.toLocaleString()}</b> / ${(totalBoxes * 30).toLocaleString()} stored</span>` +
            `<span class="pf-stat-chip"><b>${stats.occupiedBoxes}</b>/${totalBoxes} boxes</span>` +
            `<span class="pf-stat-chip is-gold">★ <b>${stats.shinies}</b> shinies</span>` +
            `<span class="pf-stat-chip"><b>${stats.holdingItem}</b> held items</span>` +
            `<span class="pf-stat-chip"><b>${stats.eggs}</b> eggs</span>`;
        }
      }

      // Visual 40-Box Jump Map
      if (mapEl && _boxMapOpen) {
        mapEl.hidden = false;
        mapEl.innerHTML =
          `<button type="button" class="pf-bmap-tile${sel.value === 'all' ? ' active' : ''}" onclick="pfJumpToBox('all')">` +
          `<b>All</b><span>${stats.totalStored}</span>` +
          `</button>${Array.from({ length: totalBoxes }, (_, bi) => {
            const b = PF.boxes[bi];
            const cnt = stats.perBoxCounts[bi] || 0;
            const hasShiny = !!b?.mons?.some((m) => m.shiny);
            const pct = Math.round((cnt / 30) * 100);
            const on = sel.value === String(bi);
            return (
              `<button type="button" class="pf-bmap-tile${on ? ' active' : ''}${cnt === 0 ? ' is-empty' : ''}${hasShiny ? ' has-shiny' : ''}" onclick="pfJumpToBox(${bi})" title="${esc(b?.name || 'Box ' + (bi + 1))}: ${cnt}/30">` +
              `<b>B${bi + 1}</b><span>${cnt}/30</span><i class="pf-bmap-bar block w-full h-[2.5px] rounded-full bg-slate-200 overflow-hidden mt-0.5"><i style="width:${pct}%"></i></i>` +
              `</button>`
            );
          }).join('')}`;
      }

      const q = (document.querySelector('#pf-box-q')?.value || '').trim();
      const typeIdx = Number(document.querySelector('#pf-box-type')?.value ?? -1);
      const minPerfectIvs = Number(document.querySelector('#pf-box-iv')?.value ?? 0);
      const sort = document.querySelector('#pf-box-sort')?.value || 'box';
      const shinyOnly = profileChecks['pf-box-shiny'];
      const itemOnly = profileChecks['pf-box-item'];
      const hideEggs = profileChecks['pf-box-hideeggs'];
      const hasFilter = Boolean(
        q || typeIdx >= 0 || minPerfectIvs > 0 || shinyOnly || itemOnly || hideEggs || sort !== 'box',
      );
      if (resetBtn) {
        resetBtn.hidden = !hasFilter;
      }

      if (allMons.length === 0) {
        if (pagerEl) {
          pagerEl.hidden = true;
        }
        grid.classList.remove('is-single-box');
        grid.innerHTML =
          `<div class="pf-empty-pro col-span-full!">` +
          `<div class="pf-empty-ico w-9.5 h-9.5 rounded-[10px] inline-flex items-center justify-center bg-white [border:1px_solid_#e2e8f0] mb-0.5"><svg class="ui-ic ui-ic-amber" aria-hidden="true"><use href="#ic-box"/></svg></div>` +
          `<b>No PC Boxes Loaded Yet</b>` +
          `<span>Import a local <code>.sav</code> / <code>.dsv</code> / <code>.srm</code> file or tap <b>40 Boxes</b> while connected to 3DS LiveSync.</span>` +
          `<button type="button" class="pf-btn pf-btn-sm" onclick="setGuideView('profile','profile')">Go to Trainer Profile →</button>` +
          `</div>`;
        _boxSelected = null;
        pfRenderBoxInspector();
        return;
      }

      const list = filterAndSortBoxMons(
        allMons,
        {
          boxFilter: sel.value,
          query: q,
          typeIdx,
          shinyOnly,
          itemOnly,
          eggFilter: hideEggs ? 'hide' : 'all',
          minPerfectIvs,
          sort,
        },
        _resolveBoxMonMeta,
      );

      // Auto-select first matching mon if nothing selected yet
      if (!_boxSelected && list.length > 0) {
        _boxSelected = { box: list[0]._box, slot: list[0].slot };
      }

      const renderSlotTile = (m) => {
        const p = dexLookup(m.species, m.form);
        if (!p) {
          return '';
        }
        const spr =
          (m.shiny && typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || MON_IMG[p.s] || '';
        const itemInfo = m.heldItem ? PF_DATA.itemsById[String(m.heldItem)] : null;
        const itKey = itemInfo ? itemInfo[1] : '';
        const itBadge =
          itKey && ITEM_ICONS[itKey]
            ? `<img class="pf-box-it-ic" src="${ITEM_ICONS[itKey]}" alt="" title="${esc(itemInfo[0])}">`
            : itemInfo
              ? '<span class="pf-box-it-dot w-[5px] h-[5px] rounded-[50%] bg-sky-500" title="' +
                esc(itemInfo[0]) +
                '"></span>'
              : '';
        const isSel = _boxSelected && _boxSelected.box === m._box && _boxSelected.slot === m.slot;
        const perf = countPerfectIvs(m.ivs);
        return (
          `<button type="button" class="pf-box-slot${m.shiny ? ' is-shiny' : ''}${isSel ? ' is-selected' : ''}" data-box="${m._box}" data-slot="${m.slot}" onclick="pfSelectBoxMon(${m._box},${m.slot})" ondblclick="pfOpenStoredMonModal(${m._box},${m.slot})" title="${esc(p.n)} · ${esc(m._bname)} Slot ${(m.slot || 0) + 1}${itemInfo ? ` · @ ${itemInfo[0]}` : ''}">` +
          `<span class="pf-box-badges absolute top-[3px] right-1 inline-flex items-center gap-0.5">${m.shiny ? '<span class="pf-box-sh" aria-hidden="true">★</span>' : ''}${perf >= 5 ? `<span class="pf-box-ivb text-[8px] font-black py-0 px-[3px] rounded-[3px] [background:rgba(16,185,129,.16)] text-emerald-700">${perf}V</span>` : ''}${itBadge}</span>` +
          `<img class="pf-box-spr" src="${spr}" alt="${esc(p.n)}" loading="lazy">` +
          `<div class="pf-box-nm text-[10.5px] font-extrabold whitespace-nowrap overflow-hidden text-ellipsis">${m.egg ? 'Egg' : esc(m.nickname || p.n)}</div>` +
          `<div class="pf-box-sub text-[9px]">${sel.value === 'all' ? `${esc(m._bname)} · ` : ''}Lv ${m.level || '?'}</div>` +
          `</button>`
        );
      };

      // Single Box authentic 6×5 (30-slot) layout when viewing one box without active filter/custom sort
      if (sel.value !== 'all' && !hasFilter) {
        const boxIdx = Number(sel.value);
        const slots = buildSingleBoxGrid(allMons, boxIdx);
        grid.classList.add('is-single-box');
        if (pagerEl) {
          pagerEl.hidden = true;
        }
        grid.innerHTML = slots
          .map((m, si) => {
            if (!m) {
              return `<div class="pf-box-slot is-empty" aria-hidden="true"><span>${si + 1}</span></div>`;
            }
            return renderSlotTile(m);
          })
          .join('');
        pfRenderBoxInspector();
        return;
      }

      grid.classList.remove('is-single-box');
      if (list.length === 0) {
        if (pagerEl) {
          pagerEl.hidden = true;
        }
        grid.innerHTML = `<div class="pf-empty-pro col-span-full!"><b>No matching Pokémon</b><span>Try clearing one of your active filters or switching back to All Boxes.</span><button type="button" class="pf-btn pf-btn-sm" onclick="pfResetBoxFilters()">Reset Filters</button></div>`;
        pfRenderBoxInspector();
        return;
      }

      const totalPages = Math.max(1, Math.ceil(list.length / BOX_PAGE_SIZE));
      if (_boxPage >= totalPages) {
        _boxPage = totalPages - 1;
      }
      const start = _boxPage * BOX_PAGE_SIZE;
      const slice = list.slice(start, start + BOX_PAGE_SIZE);
      grid.innerHTML = slice.map(renderSlotTile).join('');

      if (pagerEl) {
        if (list.length > BOX_PAGE_SIZE) {
          pagerEl.hidden = false;
          pagerEl.innerHTML =
            `<span class="pf-muted">Showing <b>${start + 1}–${Math.min(start + BOX_PAGE_SIZE, list.length)}</b> of <b>${list.length.toLocaleString()}</b> matches</span>` +
            `<div class="pf-row">` +
            `<button type="button" class="pf-btn pf-btn-sm" ${_boxPage <= 0 ? 'disabled' : ''} onclick="pfSetBoxPage(${_boxPage - 1})">‹ Prev</button>` +
            `<span class="pf-pill">Page ${_boxPage + 1} / ${totalPages}</span>` +
            `<button type="button" class="pf-btn pf-btn-sm" ${_boxPage >= totalPages - 1 ? 'disabled' : ''} onclick="pfSetBoxPage(${_boxPage + 1})">Next ›</button>` +
            `</div>`;
        } else {
          pagerEl.hidden = true;
        }
      }
      pfRenderBoxInspector();
    };

    window.pfOpenStoredMonModal = function pfOpenStoredMonModal(boxIdx, slotIdx) {
      const m = _findStoredMon(boxIdx, slotIdx);
      if (!m) {
        return;
      }
      const p = dexLookup(m.species, m.form);
      if (!p) {
        return;
      }
      const payload = pfBuildCustomMonPayload(m, p, `${m._bname} · Slot ${(m.slot || 0) + 1}`);
      openDexModal(p.i, '', undefined, payload);
    };

    // =========================================================================
    // 8. Built-in Redux Gen 5 Battle Damage Calculator (Showdown-Grade Workbench)
    // =========================================================================
    const CALC_COMMON_ABILITIES = [
      'Adaptability',
      'Aerilate',
      'Analytic',
      'Chlorophyll',
      'Dry Skin',
      'Earth Eater',
      'Filter',
      'Flash Fire',
      'Fur Coat',
      'Galvanize',
      'Gorilla Tactics',
      'Guts',
      'Heatproof',
      'Huge Power',
      'Hustle',
      'Ice Scales',
      'Iron Fist',
      'Levitate',
      'Lightning Rod',
      'Marvel Scale',
      'Mega Launcher',
      'Mold Breaker',
      'Motor Drive',
      'Multiscale',
      'Pixilate',
      'Prism Armor',
      'Pure Power',
      'Quick Feet',
      'Reckless',
      'Refrigerate',
      'Sand Force',
      'Sand Rush',
      'Sap Sipper',
      'Scrappy',
      'Shadow Shield',
      'Sheer Force',
      'Slush Rush',
      'Sniper',
      'Solar Power',
      'Solid Rock',
      'Storm Drain',
      'Strong Jaw',
      'Swift Swim',
      'Technician',
      'Teravolt',
      'Thick Fat',
      'Tinted Lens',
      'Tough Claws',
      'Turboblaze',
      'Volt Absorb',
      'Water Absorb',
      'Wonder Guard',
    ];

    function _defaultMovesFor(p) {
      const mvs = (p?.ls || [])
        .map((x) => x[1])
        .filter((mid) => MOVES[mid] && MOVES[mid][3] > 0)
        .slice(-4);
      return mvs.length > 0 ? mvs : [33];
    }

    function _makeCalcSide(pidx, isOffense) {
      const p = DEX_BY_I[pidx] || DEX[0];
      const mvs = _defaultMovesFor(p);
      const ab = (p?.ab || []).find((a) => a && a !== '--') || '';
      const isSpec = p?.st && p.st[3] > p.st[1];
      return {
        pidx: p?.i || 1,
        lv: 50,
        nat: 0,
        item: '',
        ab,
        status: '',
        ivs: [31, 31, 31, 31, 31, 31],
        evs: isOffense ? (isSpec ? [0, 0, 0, 252, 0, 252] : [0, 252, 0, 0, 0, 252]) : [0, 0, 0, 0, 0, 0],
        stages: [0, 0, 0, 0, 0, 0],
        moveId: mvs[0] || 33,
        moves: mvs,
        hpPct: 100,
        sourceLabel: '',
      };
    }

    const _defCalcA = DEX_BASE_BY_ID.get(445)?.i || DEX[0]?.i || 1;
    const _defCalcB = DEX_BASE_BY_ID.get(612)?.i || DEX[3]?.i || 4;
    const CALC = {
      a: _makeCalcSide(_defCalcA, true),
      b: _makeCalcSide(_defCalcB, false),
      activeSide: 'a', // 'a' = Attacker -> Defender, 'b' = Defender Counter -> Attacker
    };
    let _lastCalcSummary = '';

    function _calcSpec(p) {
      return {
        id: p.d,
        name: p.n,
        types: p.t || [0],
        baseStats: (p.st || [50, 50, 50, 50, 50, 50]).slice(0, 6),
        abilities: p.ab || [],
      };
    }

    function _calcReadField() {
      return {
        weather: document.querySelector('#calc-weather')?.value || '',
        terrain: document.querySelector('#calc-terrain')?.value || '',
        crit: profileChecks['calc-crit'],
        reflect: profileChecks['calc-reflect'],
        lightScreen: profileChecks['calc-lightscreen'],
        spread: profileChecks['calc-doubles'],
        helpingHand: profileChecks['calc-helpinghand'],
        gravity: profileChecks['calc-gravity'],
        trickRoom: profileChecks['calc-tr'],
        stealthRock: profileChecks['calc-sr'],
        tailwindA: profileChecks['calc-twa'],
        tailwindB: profileChecks['calc-twb'],
      };
    }

    function _findMegaAlternates(p) {
      if (!p || !DEX_BY_DEXNUM) {
        return [];
      }
      const list = DEX_BY_DEXNUM[p.d] || [];
      return list.filter(
        (x) => x && x.i !== p.i && (x.m || /Mega|Primal|G-Max|Gigantamax/i.test(x.n || '') || x.f === 0),
      );
    }

    let _calcEnemyLabel = '';
    let _calcEnemyTeam = [];
    let _calcActiveEnemyIdx = 0;

    function calcRenderAiSwitchIn() {
      const panel = document.querySelector('#calc-ai-panel');
      const toggleBtn = document.querySelector('#calc-ai-toggle');
      if (toggleBtn) {
        const alive = _calcEnemyTeam.filter((x) => !x.fainted).length;
        toggleBtn.innerHTML = `<svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-target"/></svg> Switch estimate${_calcEnemyTeam.length > 0 ? ` (${alive}/${_calcEnemyTeam.length})` : ''}`;
      }
      if (!panel) {
        return;
      }
      if (_calcEnemyTeam.length === 0) {
        panel.innerHTML = `<div class="calc-ai-empty text-[11.5px] [color:var(--muted,_#64748b)] py-1 px-0.5">Load any Story Boss, Gym Leader, Elite Four, or Battle Facility trainer via <b>Load Boss…</b> (or Reference → Battle Facilities) to rank the <b>Gen 5 B2W2 Post-KO Switch estimate</b> order.</div>`;
        return;
      }
      const field = _calcReadField();
      const pa = DEX_BY_I[CALC.a.pidx] || DEX[0];
      const ranked = rankGen5SwitchIn(
        _calcSpec(pa),
        CALC.a,
        _calcEnemyTeam.map((s, idx) => {
          const sp = DEX_BY_I[s.pidx] || DEX[0];
          const mvs = (s.moves || []).map(_calcMoveInfo).filter(Boolean);
          return {
            mon: _calcSpec(sp),
            side: {
              pidx: s.pidx,
              lv: s.lv || 50,
              nat: s.nat || 0,
              item: mapItemNameToCalcKey(s.item),
              ab: s.ability || '',
              status: '',
              ivs: s.ivs?.length === 6 ? s.ivs : [31, 31, 31, 31, 31, 31],
              evs: s.evs?.length === 6 ? s.evs : [0, 0, 0, 0, 0, 0],
              stages: [0, 0, 0, 0, 0, 0],
              moveId: s.moves?.[0] || 33,
              moves: s.moves || [33],
              hpPct: 100,
            },
            moves: mvs,
            pidx: s.pidx,
            fainted: Boolean(s.fainted),
            active: idx === _calcActiveEnemyIdx,
          };
        }),
        field,
      );
      const nextPick = ranked.find((r) => !r.fainted && !r.active);
      const rows = ranked
        .map((r, ri) => {
          const p = DEX_BY_I[r.pidx];
          const spr = p ? MON_IMG[p.s] || '' : '';
          const isNext = nextPick && nextPick.slotIndex === r.slotIndex;
          const badge = r.fainted
            ? '<span class="pf-pill">KO</span>'
            : r.active
              ? '<span class="pf-pill is-warn">Active</span>'
              : isNext
                ? '<span class="pf-pill is-err">★ Next In</span>'
                : `<span class="pf-pill">#${ri + 1}</span>`;
          const speTag = r.speedTie ? 'Tie' : r.enemyFaster ? `Faster (${r.enemySpe})` : `Slower (${r.enemySpe})`;
          return (
            `<div class="calc-ai-row${isNext ? ' is-next' : ''}${r.fainted ? ' is-fainted' : ''}">` +
            `<img src="${spr}" alt="" width="34" height="34">` +
            `<div class="calc-ai-info flex-1 min-w-0">` +
            `<div class="calc-ai-nm"><b>${esc(r.name)}</b> <span class="pf-muted">Lv ${r.level}</span> ${badge}</div>` +
            `<div class="calc-ai-sub text-[10.5px] [color:var(--muted,_#64748b)] whitespace-nowrap overflow-hidden text-ellipsis mt-px">AI <b>${r.aiScore}</b> · <b>${esc(r.bestMoveName)}</b> (${r.bestMoveEff}× · ${r.loPct}–${r.hiPct}% · ${esc(r.koVerdict)}) · ${speTag}</div>` +
            `</div>` +
            `<div class="pf-row shrink-0! gap-1!">` +
            `<button type="button" class="pf-btn pf-btn-sm" onclick="calcSelectEnemySlot(${r.slotIndex})">Target</button>` +
            `<button type="button" class="pf-btn pf-btn-sm${r.fainted ? '' : ' pf-danger'}" onclick="calcToggleEnemyKo(${r.slotIndex})">${r.fainted ? 'Revive' : 'KO'}</button>` +
            `</div>` +
            `</div>`
          );
        })
        .join('');
      panel.innerHTML =
        `<div class="calc-ai-hdr">` +
        `<span><b>${esc(_calcEnemyLabel)}</b> · ${_calcEnemyTeam.filter((x) => !x.fainted).length}/${_calcEnemyTeam.length} alive · Approximate switch ranking by power and typing</span>` +
        `<button type="button" class="pf-btn pf-btn-sm" onclick="calcResetEnemyKos()">Reset KOs</button>` +
        `</div>` +
        `<div class="calc-ai-list grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-1.5">${rows}</div>`;
    }

    function calcLoadEnemyTeam(label, slots, selectIdx) {
      _calcEnemyLabel = label || 'Enemy Roster';
      _calcEnemyTeam = (slots || []).map((s) => Object.assign({ fainted: false }, s));
      _calcActiveEnemyIdx = Math.max(0, Math.min(_calcEnemyTeam.length - 1, selectIdx || 0));
      const s = _calcEnemyTeam[_calcActiveEnemyIdx];
      if (s) {
        const p = DEX_BY_I[s.pidx] || DEX[0];
        const mvs = (s.moves || []).filter((mid) => MOVES[mid] && MOVES[mid][3] > 0);
        CALC.b = {
          pidx: p.i,
          lv: s.lv || 50,
          nat: s.nat || 0,
          item: mapItemNameToCalcKey(s.item),
          ab: s.ability || (p.ab || []).find((a) => a && a !== '--') || '',
          status: '',
          ivs: s.ivs?.length === 6 ? s.ivs.slice(0, 6) : [31, 31, 31, 31, 31, 31],
          evs: s.evs?.length === 6 ? s.evs.slice(0, 6) : [0, 0, 0, 0, 0, 0],
          stages: [0, 0, 0, 0, 0, 0],
          moves: mvs.length > 0 ? mvs.slice(0, 4) : _defaultMovesFor(p),
          moveId: mvs[0] || _defaultMovesFor(p)[0] || 33,
          hpPct: 100,
          sourceLabel: _calcEnemyLabel,
        };
      }
      const pt = pfActiveParty();
      if (pt.length > 0 && !CALC.a.sourceLabel) {
        calcLoadPartyTo('a', 0);
      }
      const drawer = document.querySelector('#calc-ai-drawer');
      const toggleBtn = document.querySelector('#calc-ai-toggle');
      if (drawer && _calcEnemyTeam.length > 1) {
        drawer.hidden = false;
        if (toggleBtn) {
          toggleBtn.setAttribute('aria-expanded', 'true');
        }
      }
      calcRenderBoth();
    }

    window.calcToggleAiDrawer = function calcToggleAiDrawer() {
      const drawer = document.querySelector('#calc-ai-drawer');
      const btn = document.querySelector('#calc-ai-toggle');
      if (!drawer) {
        return;
      }
      const open = drawer.hidden;
      drawer.hidden = !open;
      if (btn) {
        btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      }
      if (open) {
        calcRenderAiSwitchIn();
      }
    };
    window.calcSelectEnemySlot = function calcSelectEnemySlot(idx) {
      const s = _calcEnemyTeam[idx];
      if (!s) {
        return;
      }
      _calcActiveEnemyIdx = idx;
      const p = DEX_BY_I[s.pidx] || DEX[0];
      const mvs = (s.moves || []).filter((mid) => MOVES[mid] && MOVES[mid][3] > 0);
      CALC.b = {
        pidx: p.i,
        lv: s.lv || 50,
        nat: s.nat || 0,
        item: mapItemNameToCalcKey(s.item),
        ab: s.ability || (p.ab || []).find((a) => a && a !== '--') || '',
        status: '',
        ivs: s.ivs?.length === 6 ? s.ivs.slice(0, 6) : [31, 31, 31, 31, 31, 31],
        evs: s.evs?.length === 6 ? s.evs.slice(0, 6) : [0, 0, 0, 0, 0, 0],
        stages: [0, 0, 0, 0, 0, 0],
        moves: mvs.length > 0 ? mvs.slice(0, 4) : _defaultMovesFor(p),
        moveId: mvs[0] || _defaultMovesFor(p)[0] || 33,
        hpPct: 100,
        sourceLabel: _calcEnemyLabel,
      };
      calcRenderBoth();
    };
    window.calcToggleEnemyKo = function calcToggleEnemyKo(idx) {
      if (!_calcEnemyTeam[idx]) {
        return;
      }
      _calcEnemyTeam[idx].fainted = !_calcEnemyTeam[idx].fainted;
      calcRenderAiSwitchIn();
    };

    const _calcLogLines = [];
    let _calcLogLast = '';
    function calcAppendFightLog(atkKey, pa, pb, mInfo, res, field) {
      const el = document.querySelector('#calc-fight-log');
      if (!el) {
        return;
      }
      const mods = [];
      if (!res.isStatus && !res.immune) {
        mods.push(`${res.eff}× type`);
        if (res.stab) {
          mods.push(res.stabMult + '× STAB');
        }
        (res.modifiers || []).forEach((m) => mods.push(m));
      }
      const dmg = res.immune
        ? 'immune'
        : res.isStatus
          ? 'status'
          : `${res.loPct}–${res.hiPct}% (${res.lo}–${res.hi} HP)`;
      const line = `${pa.n} ${mInfo.name} → ${pb.n}: ${dmg} · ${res.koVerdict}${mods.length > 0 ? ` · ${mods.join(', ')}` : ''}`;
      if (line === _calcLogLast) {
        return;
      }
      _calcLogLast = line;
      _calcLogLines.push(line);
      while (_calcLogLines.length > 12) {
        _calcLogLines.shift();
      }
      calcRenderFightLog();
    }
    function calcRenderFightLog() {
      const el = document.querySelector('#calc-fight-log');
      if (!el) {
        return;
      }
      el.innerHTML =
        _calcLogLines.length > 0
          ? [..._calcLogLines]
              .reverse()
              .map(
                (l) =>
                  `<div class="calc-log-line py-1 px-2 rounded-[6px] [background:rgba(148,163,184,.12)]">${esc(l)}</div>`,
              )
              .join('')
          : '<div class="pf-muted">No calculations logged yet.</div>';
    }
    window.calcClearFightLog = function calcClearFightLog() {
      _calcLogLines.length = 0;
      _calcLogLast = '';
      calcRenderFightLog();
    };
    window.calcResetEnemyKos = function calcResetEnemyKos() {
      _calcEnemyTeam.forEach((x) => {
        x.fainted = false;
      });
      calcRenderAiSwitchIn();
    };

    function _calcMoveInfo(mid) {
      const mv = MOVES[mid];
      if (!mv) {
        return null;
      }
      return { id: Number(mid), name: mv[0], type: mv[1], cat: mv[2], bp: mv[3] || 0 };
    }

    function calcRenderSide(sideKey) {
      const box = document.getElementById(`calc-side-${sideKey}`);
      if (!box) {
        return;
      }
      const st = CALC[sideKey];
      const otherKey = sideKey === 'a' ? 'b' : 'a';
      const otherSt = CALC[otherKey];
      const p = DEX_BY_I[st.pidx] || DEX[0];
      const po = DEX_BY_I[otherSt.pidx] || DEX[0];
      if (!p) {
        return;
      }
      if (!st.moves || st.moves.length === 0) {
        st.moves = _defaultMovesFor(p);
      }
      if (!st.moveId || !MOVES[st.moveId]) {
        st.moveId = st.moves[0] || 33;
      }

      const spr = MON_IMG[p.s] || '';
      const isA = sideKey === 'a';
      const field = _calcReadField();
      const mySpec = _calcSpec(p);
      const oppSpec = _calcSpec(po);
      const rawStats = computeAllRawStats(mySpec, st);
      const effSpe = computeEffectiveSpeed(mySpec, st, field.weather, isA ? field.tailwindA : field.tailwindB);
      const nm = getNatureMultipliers(st.nat);
      const evSum = st.evs.reduce((a, b) => a + (Number(b) || 0), 0);

      // Quick-load Party options
      const team = pfActiveParty();
      const partyOpts = team
        .map((m, i) => {
          const mp = dexLookup(m.species, m.form);
          return `<option value="${i}">${esc(m.nickname || mp?.n || `#${m.species}`)} (Lv ${m.level || 50})</option>`;
        })
        .join('');

      // Ability options: species abilities first, then common battle abilities
      const spAbs = (p.ab || []).filter((a, i, arr) => a && a !== '--' && arr.indexOf(a) === i);
      const extraAbs = CALC_COMMON_ABILITIES.filter((a) => !spAbs.includes(a));
      if (st.ab && !spAbs.includes(st.ab) && !extraAbs.includes(st.ab)) {
        spAbs.unshift(st.ab);
      }
      const abOpts =
        `<option value=""> -  None  - </option>` +
        `<optgroup label="${esc(p.n)} Abilities">${spAbs.map((a) => `<option value="${esc(a)}"${a === st.ab ? ' selected' : ''}>${esc(a)}</option>`).join('')}</optgroup>` +
        `<optgroup label="Other Battle Abilities">${extraAbs.map((a) => `<option value="${esc(a)}"${a === st.ab ? ' selected' : ''}>${esc(a)}</option>`).join('')}</optgroup>`;

      const natOpts = NATURE_LIST.map((n, ni) => {
        const m = getNatureMultipliers(ni);
        const tag = m.plus >= 0 ? ` (${m.label})` : '';
        return `<option value="${ni}"${ni === st.nat ? ' selected' : ''}>${n}${tag}</option>`;
      }).join('');

      // Live 4-move matrix with damage preview
      const mvBtnsHtml = st.moves
        .slice(0, 4)
        .map((mid) => {
          const mInfo = _calcMoveInfo(mid);
          if (!mInfo) {
            return '';
          }
          const res = calculateDamage(mySpec, st, oppSpec, otherSt, mInfo, field);
          const isSelected = CALC.activeSide === sideKey && Number(st.moveId) === Number(mid);
          const pctTxt = res.immune ? '0%' : res.isStatus ? 'Status' : `${res.loPct}–${res.hiPct}%`;
          const tierCls =
            res.koTier === 'ohko' ? ' is-ohko' : res.koTier === '2hko' ? ' is-2hko' : res.immune ? ' is-imm' : '';
          return (
            `<button type="button" class="calc-mv-btn${isSelected ? ' active' : ''}${tierCls}" data-mv-id="${mid}" onclick="calcSelectMove('${sideKey}',${mid})" title="${esc(res.summary)}">` +
            `<span class="calc-mv-l inline-flex items-center gap-1 min-w-0">${tpill(mInfo.type)}<span class="calc-mv-nm overflow-hidden text-ellipsis whitespace-nowrap">${esc(mInfo.name)}</span></span>` +
            `<span class="calc-mv-r"><span class="calc-mv-pct">${pctTxt}</span></span>` +
            `</button>`
          );
        })
        .join('');

      const stNames = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
      const statRowsHtml = stNames
        .map((sn, si) => {
          const natCls = si === nm.plus ? ' is-plus' : si === nm.minus ? ' is-minus' : '';
          const natMark = si === nm.plus ? '▲' : si === nm.minus ? '▼' : '';
          const stageCell =
            si === 0
              ? `<span class="calc-st-dash text-center text-[10px] text-slate-400"> - </span>`
              : `<select class="calc-st-sel" onchange="CALC_SET_ARR('${sideKey}','stages',${si},Number(this.value))" aria-label="${sn} stage">${[-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6].map((v) => `<option value="${v}"${v === (st.stages[si] || 0) ? ' selected' : ''}>${v > 0 ? `+${v}` : v}</option>`).join('')}</select>`;
          return (
            `<div class="calc-st-row${natCls}">` +
            `<span class="calc-st-lbl">${sn}${natMark}</span>` +
            `<span class="calc-st-val text-[11px] font-black text-center tabular-nums">${rawStats[si]}</span>` +
            `<input type="number" class="calc-st-inp" min="0" max="252" step="4" value="${st.evs[si] || 0}" onchange="CALC_SET_ARR('${sideKey}','evs',${si},Number(this.value))" aria-label="${sn} EV">` +
            `<input type="number" class="calc-st-inp" min="0" max="31" value="${st.ivs[si] ?? 31}" onchange="CALC_SET_ARR('${sideKey}','ivs',${si},Number(this.value))" aria-label="${sn} IV">${
              stageCell
            }</div>`
          );
        })
        .join('');

      const megas = _findMegaAlternates(p);
      const megaBtnHtml =
        megas.length > 0
          ? megas
              .slice(0, 1)
              .map(
                (m) =>
                  `<button type="button" class="calc-mega-pill" onclick="calcSetMon('${sideKey}',${m.i})" title="Switch to ${esc(m.n)}">${m.m ? '◆ Mega' : '↩ Base'}</button>`,
              )
              .join('')
          : '';

      box.className = `calc-side${CALC.activeSide === sideKey ? ' is-attacking' : ''}`;
      box.innerHTML =
        `<div class="calc-side-head flex items-center gap-2">` +
        `<img class="calc-side-spr" src="${spr}" alt="${esc(p.n)}">` +
        `<div class="calc-side-id flex-1 min-w-0 flex flex-col gap-1">` +
        `<div class="calc-side-role-row">` +
        `<span class="calc-role-tag ${isA ? 'is-atk' : 'is-def'}">${isA ? 'ATK' : 'DEF'}</span>` +
        `<div class="calc-species-combo flex-1 min-w-0" id="calc-sp-combo-${sideKey}"></div>` +
        `<span class="calc-spe-chip" title="Effective Speed (with Scarf / Weather / Tailwind / Paralysis / Stage)">Spe <b>${effSpe}</b></span>` +
        `</div>` +
        `<div class="calc-side-subrow flex items-center justify-between gap-1.5">` +
        `<div class="calc-side-types">${p.t.map(tpill).join('')}<span class="pf-muted">BST ${p.st[6]}</span>${megaBtnHtml}</div>` +
        `<div class="calc-quickload flex items-center gap-1 flex-1 min-w-0 justify-end">${
          partyOpts
            ? `<select class="pf-select calc-ql-sel" onchange="if(this.value!=='')calcLoadPartyTo('${sideKey}',Number(this.value));this.value=''" aria-label="Load from Party"><option value="">Party…</option>${partyOpts}</select>`
            : ''
        }<div class="calc-boss-combo flex-[1_1_110px] max-w-[175px]" id="calc-boss-combo-${sideKey}" data-placeholder="Load Boss…"></div>` +
        `</div>` +
        `</div>` +
        `</div>` +
        `</div>` +
        `<div class="calc-mv-sec flex flex-col gap-1">` +
        `<div class="calc-mv-hdr">` +
        `<span class="calc-sec-lbl text-[9.5px] font-extrabold uppercase tracking-[.05em] text-slate-500 whitespace-nowrap">${isA ? 'Moves' : 'Counter Moves'}</span>` +
        `<div class="calc-mv-add" id="calc-mv-combo-${sideKey}" data-placeholder="Swap or test move…"></div>` +
        `</div>` +
        `<div class="calc-mv-btns grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-[5px] mt-1.5">${mvBtnsHtml}</div>` +
        `</div>` +
        `<div class="calc-build-grid grid grid-cols-[54px_54px_minmax(0,_1fr)] gap-[5px]">` +
        `<div class="calc-field is-sm"><label>Lv</label><input type="number" class="pf-input" min="1" max="100" value="${st.lv}" onchange="CALC_SET('${sideKey}','lv',Math.max(1,Math.min(100,Number(this.value)||50)))"></div>` +
        `<div class="calc-field is-sm"><label>HP%</label><input type="number" class="pf-input" min="1" max="100" value="${st.hpPct ?? 100}" onchange="CALC_SET('${sideKey}','hpPct',Math.max(1,Math.min(100,Number(this.value)||100)))"></div>` +
        `<div class="calc-field is-wide"><label>Nature</label><select class="pf-select" onchange="CALC_SET('${sideKey}','nat',Number(this.value))">${natOpts}</select></div>` +
        `<div class="calc-field is-med"><label>Ability</label><select class="pf-select" onchange="CALC_SET('${sideKey}','ab',this.value)">${abOpts}</select></div>` +
        `<div class="calc-field is-med"><label>Held Item</label><select class="pf-select" onchange="CALC_SET('${sideKey}','item',this.value)">${(() => {
          const hasStd = CALC_ITEMS.some(([k]) => k === st.item);
          let extra = '';
          if (st.item && !hasStd) {
            let lbl = st.item;
            if (st.item.startsWith('typeboost:')) {
              const tn = TYPES[Number(st.item.slice('typeboost:'.length))] || 'Type';
              lbl = `${tn} Boost (1.2×)`;
            } else if (st.item.startsWith('gem:')) {
              const tn = TYPES[Number(st.item.slice('gem:'.length))] || 'Type';
              lbl = `${tn} Gem (1.3×)`;
            } else if (st.item.startsWith('resistberry:')) {
              const tn = TYPES[Number(st.item.slice('resistberry:'.length))] || 'Type';
              lbl = `${tn} Resist Berry (0.5×)`;
            }
            extra = `<option value="${esc(st.item)}" selected>${esc(lbl)}</option>`;
          }
          return (
            extra +
            CALC_ITEMS.map(([k, l]) => `<option value="${k}"${k === st.item ? ' selected' : ''}>${l}</option>`).join('')
          );
        })()}</select></div>` +
        `<div class="calc-field is-st"><label>Status</label><select class="pf-select" onchange="CALC_SET('${sideKey}','status',this.value)"><option value=""${st.status === '' ? ' selected' : ''}>OK</option><option value="brn"${st.status === 'brn' ? ' selected' : ''}>BRN</option><option value="par"${st.status === 'par' ? ' selected' : ''}>PAR</option><option value="psn"${st.status === 'psn' ? ' selected' : ''}>PSN</option></select></div>` +
        `</div>` +
        `<div class="calc-stats-box py-[7px] px-2 rounded-[8px] bg-slate-50 [border:1px_solid_#e2e8f0] flex flex-col gap-1">` +
        `<div class="calc-stats-hdr flex items-center justify-between gap-1.5 text-[9.5px] font-extrabold text-slate-500">` +
        `<span class="calc-ev-sum${evSum > 510 ? ' is-over' : ''}">EVs <b>${evSum}</b>/510</span>` +
        `<div class="calc-ev-presets flex gap-[3px] flex-wrap">` +
        `<button type="button" class="calc-preset-btn" onclick="calcApplyEvPreset('${sideKey}','atk')" title="4 HP / 252 Atk / 252 Spe">Atk</button>` +
        `<button type="button" class="calc-preset-btn" onclick="calcApplyEvPreset('${sideKey}','spa')" title="4 HP / 252 SpA / 252 Spe">SpA</button>` +
        `<button type="button" class="calc-preset-btn" onclick="calcApplyEvPreset('${sideKey}','pbulk')" title="252 HP / 252 Def / 4 SpD">Def</button>` +
        `<button type="button" class="calc-preset-btn" onclick="calcApplyEvPreset('${sideKey}','sbulk')" title="252 HP / 4 Def / 252 SpD">SpD</button>` +
        `<button type="button" class="calc-preset-btn" onclick="calcApplyEvPreset('${sideKey}','zero')" title="Clear all EVs">0</button>` +
        `</div>` +
        `</div>` +
        `<div class="calc-st-cols text-[8.5px] font-extrabold uppercase tracking-[.05em] text-slate-400 text-center"><span>Stat</span><span>Val</span><span>EV</span><span>IV</span><span>Stg</span></div>` +
        `<div class="calc-st-grid flex flex-col gap-[2.5px]">${statRowsHtml}</div>` +
        `</div>`;

      // Mount Searchable Comboboxes inside the side
      pfMountCombo(document.getElementById(`calc-sp-combo-${sideKey}`), {
        mode: 'species',
        value: String(p.i),
        placeholder: 'Search species or form…',
        onSelect: (val) => {
          if (val) {
            calcSetMon(sideKey, val);
          }
        },
      });
      pfMountCombo(document.getElementById(`calc-boss-combo-${sideKey}`), {
        mode: 'boss',
        clearOnSelect: true,
        placeholder: 'Load Boss…',
        onSelect: (trKey) => {
          if (trKey) {
            calcLoadTrainerMonToSide(trKey, sideKey);
          }
        },
      });
      pfMountCombo(document.getElementById(`calc-mv-combo-${sideKey}`), {
        mode: 'move',
        clearOnSelect: true,
        placeholder: 'Swap or test move…',
        onSelect: (mid) => {
          if (!mid) {
            return;
          }
          const mNum = Number(mid);
          const curIdx = st.moves.indexOf(st.moveId);
          if (!st.moves.includes(mNum)) {
            if (st.moves.length < 4) {
              st.moves.push(mNum);
            } else {
              st.moves[curIdx >= 0 ? curIdx : 0] = mNum;
            }
          }
          st.moveId = mNum;
          CALC.activeSide = sideKey;
          calcRenderBoth();
        },
      });
    }

    function calcRenderBoth() {
      calcRenderSide('a');
      calcRenderSide('b');
      calcRun();
    }

    window.calcSelectMove = function calcSelectMove(side, moveId) {
      CALC[side].moveId = Number(moveId);
      CALC.activeSide = side;
      calcRenderBoth();
    };

    window.CALC_SET = function CALC_SET(side, key, val) {
      CALC[side][key] = val;
      calcRenderBoth();
    };

    window.CALC_SET_ARR = function CALC_SET_ARR(side, arrKey, idx, val) {
      const cap = arrKey === 'evs' ? 252 : arrKey === 'ivs' ? 31 : 6;
      const min = arrKey === 'stages' ? -6 : 0;
      CALC[side][arrKey][idx] = Math.max(min, Math.min(cap, Number(val) || 0));
      calcRenderBoth();
    };

    window.calcApplyEvPreset = function calcApplyEvPreset(side, preset) {
      const map = {
        atk: [4, 252, 0, 0, 0, 252],
        spa: [4, 0, 0, 252, 0, 252],
        pbulk: [252, 0, 252, 0, 4, 0],
        sbulk: [252, 0, 4, 0, 252, 0],
        zero: [0, 0, 0, 0, 0, 0],
      };
      if (map[preset]) {
        CALC[side].evs = [...map[preset]];
        calcRenderBoth();
      }
    };

    window.calcSetMon = function calcSetMon(side, pidx) {
      const p = DEX_BY_I[Number(pidx)];
      if (!p) {
        return;
      }
      CALC[side].pidx = p.i;
      CALC[side].moves = _defaultMovesFor(p);
      CALC[side].moveId = CALC[side].moves[0] || 33;
      CALC[side].ab = (p.ab || []).find((a) => a && a !== '--') || '';
      CALC[side].sourceLabel = '';
      calcRenderBoth();
    };

    window.calcSwapSides = function calcSwapSides() {
      const ta = JSON.parse(JSON.stringify(CALC.a));
      const tb = JSON.parse(JSON.stringify(CALC.b));
      CALC.a = tb;
      CALC.b = ta;
      CALC.activeSide = CALC.activeSide === 'a' ? 'b' : 'a';
      calcRenderBoth();
    };

    function calcLoadMonObjTo(side, m, srcLabel) {
      if (!m) {
        return;
      }
      const p = dexLookup(m.species, m.form);
      if (!p) {
        return;
      }
      const itemInfo = m.heldItem ? PF_DATA.itemsById[String(m.heldItem)] : null;
      const abNm =
        (m.ability != null && PF_DATA.abilities[m.ability]) || (p.ab || []).find((a) => a && a !== '--') || '';
      const mvs = (m.moves || []).filter((mid) => MOVES[mid] && MOVES[mid][3] > 0);
      CALC[side] = {
        pidx: p.i,
        lv: m.level || 50,
        nat: m.nature == null ? 0 : Number(m.nature),
        item: itemInfo ? mapItemNameToCalcKey(itemInfo[0]) : '',
        ab: abNm,
        status: '',
        ivs: Array.isArray(m.ivs) && m.ivs.length === 6 ? m.ivs.slice(0, 6) : [31, 31, 31, 31, 31, 31],
        evs: Array.isArray(m.evs) && m.evs.length === 6 ? m.evs.slice(0, 6) : [0, 0, 0, 0, 0, 0],
        stages: [0, 0, 0, 0, 0, 0],
        moves: mvs.length > 0 ? mvs.slice(0, 4) : _defaultMovesFor(p),
        moveId: mvs[0] || _defaultMovesFor(p)[0] || 33,
        hpPct: m.maxHp > 0 && m.hp > 0 ? Math.max(1, Math.min(100, Math.round((m.hp / m.maxHp) * 100))) : 100,
        sourceLabel: srcLabel || '',
      };
      calcRenderBoth();
    }

    window.calcLoadPartyTo = function calcLoadPartyTo(side, slotIdx) {
      const m = pfActiveParty()[slotIdx];
      if (!m) {
        return;
      }
      calcLoadMonObjTo(side, m, `Party Slot ${slotIdx + 1}`);
    };

    window.calcLoadTeamMon = function calcLoadTeamMon(slotIdx, side, fromPlanner) {
      const list = fromPlanner ? PF.manualParty || [] : pfActiveParty();
      const m = list[slotIdx];
      if (!m) {
        return;
      }
      setGuideView('profile', 'calc');
      CALC.activeSide = side === 'b' ? 'a' : 'a';
      calcLoadMonObjTo(side || 'a', m, fromPlanner ? `Planner Slot ${slotIdx + 1}` : `Party Slot ${slotIdx + 1}`);
    };

    window.calcLoadPartySlot = function calcLoadPartySlot(slotIdx) {
      setGuideView('profile', 'calc');
      CALC.activeSide = 'a';
      calcLoadPartyTo('a', slotIdx);
    };

    function calcLoadTrainerMonToSide(trMonKey, sideKey) {
      const [key, stage] = trMonKey.split('@');
      const raw = getTrainerMons()[key];
      if (!raw) {
        return;
      }
      // When loading into Defender (side b) and trainer has a full roster, also populate Switch estimate!
      if (sideKey === 'b' && raw.tid != null) {
        const allMons = getTrainerMons();
        const roster = Object.values(allMons).filter((m) => m && Number(m.tid) === Number(raw.tid));
        if (roster.length > 1) {
          const slots = roster.map((r) => {
            const tm = typeof getScaledMon === 'function' ? getScaledMon(r, undefined, stage) : r;
            const p = DEX_BY_I[tm.i] || DEX[0];
            return {
              pidx: p.i,
              name: p.n,
              lv: tm.lv || 50,
              nat: findNatureId(tm.nat),
              ability: tm.ab || (p.ab || []).find((a) => a && a !== '--') || '',
              item: tm.it || '',
              ivs: Array.isArray(tm.iv) && tm.iv.length === 6 ? tm.iv.slice(0, 6) : [31, 31, 31, 31, 31, 31],
              evs: Array.isArray(tm.ev) && tm.ev.length === 6 ? tm.ev.slice(0, 6) : [0, 0, 0, 0, 0, 0],
              moves: (tm.mvs || []).filter((mid) => MOVES[mid] && MOVES[mid][3] > 0),
              fainted: false,
            };
          });
          const selIdx = Math.max(
            0,
            roster.findIndex((r) => r.i === raw.i),
          );
          calcLoadEnemyTeam(raw.tr || 'Trainer', slots, selIdx);
          return;
        }
      }
      const tm = typeof getScaledMon === 'function' ? getScaledMon(raw, undefined, stage) : raw;
      const p = DEX_BY_I[tm.i];
      if (!p) {
        return;
      }
      const mvs = (tm.mvs || []).filter((mid) => MOVES[mid] && MOVES[mid][3] > 0);
      CALC[sideKey] = {
        pidx: tm.i,
        lv: tm.lv || 50,
        nat: findNatureId(tm.nat),
        item: mapItemNameToCalcKey(tm.it),
        ab: tm.ab || (p.ab || []).find((a) => a && a !== '--') || '',
        status: '',
        ivs: Array.isArray(tm.iv) && tm.iv.length === 6 ? tm.iv.slice(0, 6) : [31, 31, 31, 31, 31, 31],
        evs: Array.isArray(tm.ev) && tm.ev.length === 6 ? tm.ev.slice(0, 6) : [0, 0, 0, 0, 0, 0],
        stages: [0, 0, 0, 0, 0, 0],
        moves: mvs.length > 0 ? mvs.slice(0, 4) : _defaultMovesFor(p),
        moveId: mvs[0] || _defaultMovesFor(p)[0] || 33,
        hpPct: 100,
        sourceLabel: tm.tr || 'Trainer',
      };
      calcRenderBoth();
    }

    window.calcLoadTrainerMon = function calcLoadTrainerMon(trMonKey, side) {
      const targetSide = side === 'a' ? 'a' : 'b';
      calcLoadTrainerMonToSide(trMonKey, targetSide);
      const pt = pfActiveParty();
      if (targetSide === 'b' && pt.length > 0) {
        calcLoadPartyTo('a', 0);
      }
      CALC.activeSide = 'a';
      closeGuideModal();
      setGuideView('profile', 'calc');
      calcRenderBoth();
    };

    window.calcCopySummary = function calcCopySummary() {
      if (!_lastCalcSummary) {
        return;
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard
          .writeText(_lastCalcSummary)
          .then(() => {
            pfToast('Copied damage calculation to clipboard!');
          })
          .catch(() => {
            pfToast('Copy failed.', 'warn');
          });
      } else {
        pfToast(_lastCalcSummary);
      }
    };

    window.calcToggleRolls = function calcToggleRolls() {
      const drawer = document.querySelector('#calc-rolls-drawer');
      const btn = document.querySelector('#calc-rolls-toggle');
      if (!drawer) {
        return;
      }
      const open = drawer.hidden;
      drawer.hidden = !open;
      if (btn) {
        btn.setAttribute('aria-expanded', open ? 'true' : 'false');
        btn.textContent = open ? '16 Rolls ▴' : '16 Rolls ▾';
      }
    };

    window.calcResetField = function calcResetField() {
      const w = document.querySelector('#calc-weather');
      const t = document.querySelector('#calc-terrain');
      if (w) {
        w.value = '';
      }
      if (t) {
        t.value = '';
      }
      [
        'calc-crit',
        'calc-reflect',
        'calc-lightscreen',
        'calc-doubles',
        'calc-helpinghand',
        'calc-gravity',
        'calc-tr',
        'calc-sr',
        'calc-twa',
        'calc-twb',
      ].forEach((id) => {
        profileChecks[id] = false;
      });
      calcRenderBoth();
    };

    window.calcRun = function calcRun() {
      const mainEl = document.querySelector('#calc-res-main');
      const rollsEl = document.querySelector('#calc-res-rolls');
      const dirEl = document.querySelector('#calc-res-dir');
      const koEl = document.querySelector('#calc-ko-badge');
      const bannerEl = document.querySelector('#calc-res-banner');
      const hpRemMax = document.querySelector('#calc-hp-rem-max');
      const hpRemMin = document.querySelector('#calc-hp-rem-min');
      const hpLbl = document.querySelector('#calc-hp-lbl');
      const hpRemTxt = document.querySelector('#calc-hp-rem-txt');
      const modRow = document.querySelector('#calc-mod-row');
      const spePill = document.querySelector('#calc-speed-pill');
      if (!mainEl) {
        return;
      }

      const atkKey = CALC.activeSide === 'b' ? 'b' : 'a';
      const defKey = atkKey === 'a' ? 'b' : 'a';
      const atkSt = CALC[atkKey];
      const defSt = CALC[defKey];
      const pa = DEX_BY_I[atkSt.pidx];
      const pb = DEX_BY_I[defSt.pidx];
      const mInfo = _calcMoveInfo(atkSt.moveId);
      if (!pa || !pb || !mInfo) {
        return;
      }

      const field = _calcReadField();
      const specA = _calcSpec(DEX_BY_I[CALC.a.pidx] || pa);
      const specB = _calcSpec(DEX_BY_I[CALC.b.pidx] || pb);
      const res = calculateDamage(_calcSpec(pa), atkSt, _calcSpec(pb), defSt, mInfo, field);
      const speCmp = compareSpeeds(specA, CALC.a, specB, CALC.b, field);

      _lastCalcSummary = `${res.summary} | Rolls: (${res.rolls.join(', ')})`;
      calcAppendFightLog(atkKey, pa, pb, mInfo, res, field);

      if (spePill) {
        const aNm = DEX_BY_I[CALC.a.pidx]?.n || 'Attacker';
        const bNm = DEX_BY_I[CALC.b.pidx]?.n || 'Defender';
        if (speCmp.faster === 'tie') {
          spePill.textContent = `Speed Tie (${speCmp.speA} Spe)`;
          spePill.className = 'pf-pill is-warn';
        } else if (speCmp.faster === 'a') {
          spePill.textContent = `${aNm} (${speCmp.speA}) outspeeds ${bNm} (${speCmp.speB})`;
          spePill.className = 'pf-pill is-ok';
        } else {
          spePill.textContent = `${bNm} (${speCmp.speB}) outspeeds ${aNm} (${speCmp.speA})`;
          spePill.className = 'pf-pill is-err';
        }
      }

      if (dirEl) {
        dirEl.textContent =
          atkKey === 'a'
            ? `Attacker → Defender · ${mInfo.name} (${TYPES[mInfo.type]} · ${mInfo.cat === 1 ? 'Physical' : 'Special'} · ${mInfo.bp} BP)`
            : `Defender Counter → Attacker · ${mInfo.name} (${TYPES[mInfo.type]} · ${mInfo.cat === 1 ? 'Physical' : 'Special'} · ${mInfo.bp} BP)`;
      }

      mainEl.textContent =
        res.immune || res.isStatus ? res.summary : `${res.lo}–${res.hi} HP (${res.loPct}%–${res.hiPct}%)`;

      if (koEl) {
        koEl.textContent = res.koVerdict;
        koEl.className = `calc-ko-badge is-${res.koTier}`;
      }
      if (bannerEl) {
        bannerEl.dataset.tier = res.koTier;
      }

      if (hpRemMax && hpRemMin) {
        const col = res.remMinPct > 50 ? '#10b981' : res.remMinPct > 20 ? '#f59e0b' : '#ef4444';
        hpRemMax.style.width = `${res.remMaxPct}%`;
        hpRemMin.style.width = `${res.remMinPct}%`;
        hpRemMin.style.background = col;
      }
      if (hpLbl) {
        hpLbl.textContent = `${pb.n} HP: ${res.curHp} / ${res.maxHp}`;
      }
      if (hpRemTxt) {
        hpRemTxt.textContent =
          res.immune || res.isStatus
            ? `Remaining: ${Math.round((res.curHp / res.maxHp) * 100)}%`
            : `Remaining: ${res.remMinPct}% – ${res.remMaxPct}%`;
      }

      if (modRow) {
        const chips = [];
        if (!res.isStatus) {
          chips.push(
            `<span class="calc-mod-chip${res.eff >= 2 ? ' is-se' : res.eff < 1 ? ' is-res' : ''}">${res.eff}× Type</span>`,
          );
          if (res.stab) {
            chips.push(`<span class="calc-mod-chip is-stab">${res.stabMult}× STAB</span>`);
          }
          res.modifiers.forEach((mod) => chips.push(`<span class="calc-mod-chip">${esc(mod)}</span>`));
        }
        modRow.innerHTML = chips.join('');
      }
      if (rollsEl) {
        rollsEl.innerHTML =
          res.rolls.length > 0
            ? res.rolls.map((r) => `<span class="calc-roll-n${r >= res.curHp ? ' is-ko' : ''}">${r}</span>`).join('')
            : '<span class="pf-muted">No damage rolls for this move.</span>';
      }

      // Live-sync all 8 move preview percentages & both speed badges when field toggles change
      [
        ['a', 'b'],
        ['b', 'a'],
      ].forEach(([sk, ok]) => {
        const sideEl = document.getElementById(`calc-side-${sk}`);
        if (!sideEl) {
          return;
        }
        const sMon = DEX_BY_I[CALC[sk].pidx];
        const oMon = DEX_BY_I[CALC[ok].pidx];
        if (!sMon || !oMon) {
          return;
        }
        const sSpec = _calcSpec(sMon);
        const oSpec = _calcSpec(oMon);
        const speEl = sideEl.querySelector('.calc-spe-chip b');
        if (speEl) {
          speEl.textContent = String(
            computeEffectiveSpeed(sSpec, CALC[sk], field.weather, sk === 'a' ? field.tailwindA : field.tailwindB),
          );
        }
        sideEl.querySelectorAll('.calc-mv-btn[data-mv-id]').forEach((btn) => {
          const mi = _calcMoveInfo(Number(btn.dataset.mvId));
          if (!mi) {
            return;
          }
          const r = calculateDamage(sSpec, CALC[sk], oSpec, CALC[ok], mi, field);
          const pEl = btn.querySelector('.calc-mv-pct');
          if (pEl) {
            pEl.textContent = r.immune ? '0%' : r.isStatus ? 'Status' : `${r.loPct}–${r.hiPct}%`;
          }
          btn.classList.toggle('is-ohko', r.koTier === 'ohko');
          btn.classList.toggle('is-2hko', r.koTier === '2hko');
          btn.classList.toggle('is-imm', Boolean(r.immune));
          btn.title = r.summary;
        });
      });
      calcRenderAiSwitchIn();
    };

    // =========================================================================
    // 9. Shiny Hunt Tracker + Inline Editor + Session Timer + Floating Counter
    // =========================================================================
    const SH_ODDS = [
      [512, 171],
      [512, 171],
      [455.4, 164.3],
      [409.9, 158],
      [372.7, 152.1],
      [341.7, 146.7],
      [256.4, 128.4],
      [293, 137],
      [228, 120.9],
      [158, 98],
    ];
    const SH_METHOD_NAMES = [
      'Wild / Grass',
      'DexNav 0–4',
      'DexNav 5–9',
      'DexNav 10–24',
      'DexNav 25–49',
      'DexNav 50–99',
      'DexNav 50+ Chain 50+',
      'DexNav 100+',
      'DexNav 100+ Chain 50+',
      'DexNav 100+ Chain 100+',
    ];
    const SH = { targetPidx: DEX[0]?.i || 1, count: 0, method: 0, charm: false, history: [], elapsedSec: 0 };
    try {
      const s = localStorage.getItem(SH_STORE_KEY);
      if (s) {
        Object.assign(SH, JSON.parse(s));
      }
    } catch {}
    let _shTimerId = null;
    let _shTargetCombo = null;
    function saveSh() {
      try {
        localStorage.setItem(SH_STORE_KEY, JSON.stringify(SH));
      } catch {}
    }

    function _fmtShTime(sec) {
      const s = Math.max(0, Math.floor(sec || 0));
      const h = Math.floor(s / 3600);
      const m = Math.floor((s % 3600) / 60);
      const r = s % 60;
      return h > 0 ? `${h}h ${String(m).padStart(2, '0')}m` : `${m}:${String(r).padStart(2, '0')}`;
    }

    function shRender() {
      const p = DEX_BY_I[SH.targetPidx] || DEX[0];
      if (!p) {
        return;
      }
      const spr = (typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || MON_IMG[p.s] || '';
      const imgEl = document.querySelector('#sh-spr');
      const nmEl = document.querySelector('#sh-name');
      const cEl = document.querySelector('#sh-count');
      const oEl = document.querySelector('#sh-odds-line');
      if (imgEl) {
        imgEl.src = spr;
      }
      if (nmEl) {
        nmEl.textContent = `#${String(p.d).padStart(3, '0')} ${p.n}`;
      }
      if (cEl && cEl.tagName !== 'INPUT') {
        cEl.textContent = SH.count.toLocaleString();
      }
      const pair = SH_ODDS[SH.method] || SH_ODDS[0];
      const denom = SH.charm ? pair[1] : pair[0];
      const prob = 1 - (1 - 1 / denom) ** SH.count;
      const enc95 = Math.round(Math.log(0.05) / Math.log(1 - 1 / denom));

      const kOdds = document.querySelector('#sh-kpi-odds');
      const kCum = document.querySelector('#sh-kpi-cum');
      const k95 = document.querySelector('#sh-kpi-95');
      const kPace = document.querySelector('#sh-kpi-pace');
      if (kOdds) {
        kOdds.textContent = `1 / ${Math.round(denom).toLocaleString()}`;
      }
      if (kCum) {
        kCum.textContent = `${(prob * 100).toFixed(1)}%`;
      }
      if (k95) {
        k95.textContent = enc95.toLocaleString();
      }
      if (kPace) {
        if (SH.elapsedSec > 0) {
          const perHr = SH.count > 0 && SH.elapsedSec >= 10 ? Math.round((SH.count / SH.elapsedSec) * 3600) : 0;
          kPace.textContent = perHr > 0 ? `${perHr}/hr · ${_fmtShTime(SH.elapsedSec)}` : _fmtShTime(SH.elapsedSec);
        } else {
          kPace.textContent = 'Timer Off';
        }
      }

      // Visual Odds Progress Bar & Luck Pill
      const ratio = denom > 0 ? SH.count / denom : 0;
      const barFill = document.querySelector('#sh-prog-fill');
      const pLeft = document.querySelector('#sh-prog-left');
      const pRight = document.querySelector('#sh-prog-right');
      const luckPill = document.querySelector('#sh-luck-pill');
      if (barFill) {
        barFill.style.width = `${Math.min(100, Math.round(ratio * 100))}%`;
        barFill.className = `sh-prog-fill${ratio >= 1.5 ? ' is-over' : ratio >= 1 ? ' is-at' : ''}`;
      }
      if (pLeft) {
        pLeft.textContent = `${Math.round(ratio * 100)}% of expected odds (${ratio.toFixed(2)}×)`;
      }
      if (pRight) {
        pRight.textContent = `1× odds: ${Math.round(denom).toLocaleString()}`;
      }
      if (luckPill) {
        if (SH.count === 0) {
          luckPill.textContent = 'Ready';
          luckPill.className = 'pf-pill';
        } else if (ratio < 1) {
          luckPill.textContent = 'Under Odds';
          luckPill.className = 'pf-pill is-ok';
        } else if (ratio < 2) {
          luckPill.textContent = 'Over Odds';
          luckPill.className = 'pf-pill is-warn';
        } else {
          luckPill.textContent = `${ratio.toFixed(1)}× Over Odds`;
          luckPill.className = 'pf-pill is-err';
        }
      }

      if (oEl) {
        oEl.innerHTML = `Odds: <b>1 / ${Math.round(denom)}</b> · Cumulative chance after ${SH.count}: <b>${(prob * 100).toFixed(1)}%</b> · 95% threshold: <b>${enc95.toLocaleString()}</b>`;
      }

      const tLbl = document.querySelector('#sh-timer-lbl');
      if (tLbl) {
        tLbl.textContent = _shTimerId
          ? `Pause (${_fmtShTime(SH.elapsedSec)})`
          : SH.elapsedSec > 0
            ? `Resume (${_fmtShTime(SH.elapsedSec)})`
            : 'Start Timer';
      }

      const hEl = document.querySelector('#sh-history');
      if (hEl) {
        hEl.innerHTML =
          SH.history.length > 0
            ? SH.history
                .map((h, idx) => {
                  const hp = h.pidx ? DEX_BY_I[h.pidx] : null;
                  const hSpr = hp ? (typeof getShinyImg === 'function' ? getShinyImg(hp.s) : MON_IMG[hp.s]) || '' : '';
                  return (
                    `<div class="pf-journal-item sh-log-item">` +
                    `<span class="sh-log-l inline-flex items-center gap-2 min-w-0">${hSpr ? `<img class="sh-log-spr" src="${hSpr}" alt="">` : '✨'}<span><b>${esc(h.name)}</b> · <b>${Number(h.count || 0).toLocaleString()}</b> enc${h.method ? ` <small class="pf-muted">(${esc(h.method)})</small>` : ''}</span></span>` +
                    `<span class="pf-row"><span class="pf-muted">${esc(h.date)}</span><button type="button" class="pf-btn pf-btn-sm pf-danger" onclick="shDeleteHistory(${idx})" title="Remove log entry" aria-label="Remove log entry">✕</button></span>` +
                    `</div>`
                  );
                })
                .join('')
            : '<div class="pf-empty">No completed hunts logged yet. Mark a hunt Caught to build your Shiny Trophy Log.</div>';
      }
      if (window._shFloatUpdate) {
        window._shFloatUpdate();
      }
    }

    window.shSelectTarget = function shSelectTarget(v) {
      SH.targetPidx = Number(v);
      saveSh();
      shRender();
    };
    window.shUpdateOdds = function shUpdateOdds() {
      SH.method = Number(document.querySelector('#sh-method-sel')?.value || 0);
      SH.charm = profileChecks['sh-charm-cb'];
      saveSh();
      shRender();
    };
    window.shStep = function shStep(delta) {
      SH.count = Math.max(0, (SH.count || 0) + delta);
      saveSh();
      shRender();
    };
    window.shPromptEditCount = function shPromptEditCount() {
      const btn = document.querySelector('#sh-count');
      if (!btn || btn.tagName === 'INPUT') {
        return;
      }
      const inp = document.createElement('input');
      inp.type = 'number';
      inp.min = '0';
      inp.max = '999999';
      inp.id = 'sh-count';
      inp.className = 'sh-counter-inp';
      inp.value = String(SH.count || 0);
      const commit = () => {
        const next = Math.max(0, Math.min(999_999, Math.floor(Number(inp.value) || 0)));
        SH.count = next;
        saveSh();
        const restored = document.createElement('button');
        restored.type = 'button';
        restored.id = 'sh-count';
        restored.className = 'sh-counter';
        restored.title = 'Click to set encounter count directly';
        restored.setAttribute('onclick', 'shPromptEditCount()');
        restored.textContent = SH.count.toLocaleString();
        inp.replaceWith(restored);
        shRender();
      };
      inp.addEventListener('blur', commit);
      inp.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
          e.preventDefault();
          inp.blur();
        } else if (e.key === 'Escape') {
          inp.value = String(SH.count || 0);
          inp.blur();
        }
      });
      btn.replaceWith(inp);
      inp.focus();
      inp.select();
    };
    window.shToggleTimer = function shToggleTimer() {
      if (_shTimerId) {
        clearInterval(_shTimerId);
        _shTimerId = null;
        saveSh();
        shRender();
      } else {
        _shTimerId = setInterval(() => {
          SH.elapsedSec = (SH.elapsedSec || 0) + 1;
          if (SH.elapsedSec % 10 === 0) {
            saveSh();
          }
          shRender();
        }, 1000);
        shRender();
      }
    };
    window.shReset = function shReset() {
      if (!SH.count) {
        resetHunt();
        return;
      }
      confirmation.current = {
        title: 'Reset hunt?',
        message: 'Reset current encounter count and timer to 0?',
        action: 'Reset',
        accept: resetHunt,
      };
    };
    function resetHunt() {
      if (_shTimerId) {
        clearInterval(_shTimerId);
        _shTimerId = null;
      }
      SH.count = 0;
      SH.elapsedSec = 0;
      saveSh();
      shRender();
      pfToast('Shiny hunt counter reset.');
    }
    window.shDeleteHistory = function shDeleteHistory(idx) {
      if (!SH.history?.[idx]) {
        return;
      }
      SH.history.splice(idx, 1);
      saveSh();
      shRender();
    };
    window.shMarkCaught = function shMarkCaught() {
      const p = DEX_BY_I[SH.targetPidx] || DEX[0];
      const mName = SH_METHOD_NAMES[SH.method] || 'Wild';
      SH.history.unshift({
        pidx: p ? p.i : 0,
        name: p ? p.n : 'Pokémon',
        count: SH.count,
        method: mName + (SH.charm ? ' + Charm' : ''),
        date: new Date().toLocaleDateString(),
      });
      if (p) {
        const sh = new Set(PF.shinySpeciesIds || []);
        sh.add(p.d);
        PF.shinySpeciesIds = [...sh];
        savePfState();
        pfRenderKpis();
        addJournal('✨', `Shiny Hunt complete: ${p.n} in ${SH.count.toLocaleString()} encounters!`);
        pfToast(`Logged Shiny ${p.n} (${SH.count.toLocaleString()} encounters)!`);
      }
      if (_shTimerId) {
        clearInterval(_shTimerId);
        _shTimerId = null;
      }
      SH.count = 0;
      SH.elapsedSec = 0;
      saveSh();
      shRender();
      globalThis.dispatchEvent(new Event('guide:milestone'));
    };
    function shOnLiveWildEncounter(opps) {
      if (!profileChecks['sh-autols-cb']) {
        return;
      }
      const p = DEX_BY_I[SH.targetPidx];
      if (!p) {
        return;
      }
      if (opps.some((o) => o.species === p.d)) {
        shStep(1);
      }
    }
    function shOnLiveShinyCaught(speciesId) {
      const p = DEX_BY_I[SH.targetPidx];
      if (p && p.d === speciesId && SH.count > 0) {
        shMarkCaught();
      }
    }
    window.shOpenFloating = async function shOpenFloating() {
      const renderWin = (win) => {
        win.document.open();
        win.document.write(shinyCounter());
        win.document.close();
        window._shFloatUpdate = () => {
          if (win.closed) {
            window._shFloatUpdate = null;
            return;
          }
          const p = DEX_BY_I[SH.targetPidx] || DEX[0];
          const im = win.document.querySelector('#i');
          const nm = win.document.getElementById('n');
          const ct = win.document.querySelector('#c');
          if (im && p) {
            im.src = (typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || '';
          }
          if (nm && p) {
            nm.textContent = p.n;
          }
          if (ct) {
            ct.textContent = SH.count.toLocaleString();
          }
        };
        window._shFloatUpdate();
      };
      if (window.documentPictureInPicture && typeof window.documentPictureInPicture.requestWindow === 'function') {
        try {
          const pip = await window.documentPictureInPicture.requestWindow({ width: 240, height: 220 });
          renderWin(pip);
          return;
        } catch {}
      }
      const pop = window.open('', 'bb2_shiny_counter', 'width=250,height=230');
      if (pop) {
        renderWin(pop);
      } else {
        pfToast('Allow pop-ups to open the floating Shiny Counter.', 'warn');
      }
    };

    document.addEventListener('keydown', (e) => {
      if (document.documentElement.dataset.view !== 'profile') {
        return;
      }
      if (!document.querySelector('.pf-pane[data-pfpane="shiny"].active')) {
        return;
      }
      if (e.target && /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) {
        return;
      }
      if (e.code === 'Space' || e.key === '+') {
        e.preventDefault();
        shStep(1);
      } else if (e.key === 'Backspace' || e.key === '-') {
        e.preventDefault();
        shStep(-1);
      }
    });

    // =========================================================================
    // 10. Companion Tools: Zone Recommender, Comparator, Journal, Backups, Memory Link, PNG Card
    // =========================================================================
    let _zrecShowAll = false;

    const _cmpPicks = [DEX[0]?.i || 1, DEX[3]?.i || 4, DEX[6]?.i || 7];
    const _cmpCombos = [null, null, null];

    let _zrecMode = 'missing';
    window.pfToggleZoneRecsAll = function pfToggleZoneRecsAll() {
      _zrecShowAll = !_zrecShowAll;
      pfRenderZoneRecs();
    };
    window.pfSetZoneMode = function pfSetZoneMode(m) {
      _zrecMode = m === 'all' ? 'all' : 'missing';
      profileTabs.zones = _zrecMode;
      pfRenderZoneRecs();
    };
    window.pfRenderZoneRecs = function pfRenderZoneRecs() {
      const el = document.querySelector('#pf-zrec-list');
      if (!el) {
        return;
      }
      const sIdx = Number(document.querySelector('#zrec-season')?.value ?? -1);
      const q = (document.querySelector('#zrec-q')?.value || '').trim().toLowerCase();
      const hideDone = profileChecks['zrec-hide-done'];
      const mode = _zrecMode;
      document.querySelectorAll('.pf-zmode').forEach((b) => b.classList.toggle('active', b.dataset.zmode === mode));
      const hideWrap = document.querySelector('#zrec-hide-wrap');
      if (hideWrap) {
        hideWrap.hidden = mode !== 'all';
      }
      const caught = pfGetMergedCaughtSet();
      const all = PF_DATA.zoneDex
        .map(([eid, name, anc, sArr]) => {
          const pool = sIdx < 0 ? new Set(sArr.flat()) : new Set(sArr[sIdx] || []);
          const missing = [...pool].filter((id) => !caught.has(id));
          return { eid, name, anc, total: pool.size, caughtCnt: pool.size - missing.length, missing };
        })
        .filter((z) => z.total > 0);

      const doneZones = all.filter((z) => z.missing.length === 0).length;
      const uniq = new Set();
      const uniqCaught = new Set();
      all.forEach((z) => {
        /* Species union */
      });
      PF_DATA.zoneDex.forEach(([, , , sArr]) => {
        (sIdx < 0 ? sArr.flat() : sArr[sIdx] || []).forEach((id) => {
          uniq.add(id);
          if (caught.has(id)) {
            uniqCaught.add(id);
          }
        });
      });
      const statsEl = document.querySelector('#pf-zrec-stats');
      if (statsEl) {
        const hasSave = Boolean(PF.caughtIds && PF.caughtIds.length) || caught.size > 0;
        statsEl.innerHTML =
          `<div class="pf-zx-stat"><b>${doneZones}<small>/${all.length}</small></b><span>zones</span></div>` +
          `<div class="pf-zx-stat"><b>${hasSave ? uniqCaught.size : '-'}<small>/${uniq.size}</small></b><span>species</span></div>` +
          `<div class="pf-zx-stat"><b>${uniq.size > 0 ? Math.round((uniqCaught.size / uniq.size) * 100) : 0}%</b><span>complete</span></div>`;
      }

      const matches = (z) =>
        !q ||
        z.name.toLowerCase().includes(q) ||
        (mode === 'missing'
          ? z.missing.some((id) => (DEX_BASE_BY_ID.get(id)?.n || '').toLowerCase().includes(q))
          : false);

      if (mode === 'all') {
        let rows = all.filter(matches);
        if (hideDone) {
          rows = rows.filter((z) => z.missing.length > 0);
        }
        rows.sort(
          (a, b) =>
            (a.missing.length === 0) - (b.missing.length === 0) ||
            b.missing.length - a.missing.length ||
            a.name.localeCompare(b.name),
        );
        if (rows.length === 0) {
          el.innerHTML = '<div class="pf-empty">No zones match.</div>';
          return;
        }
        const cap = _zrecShowAll ? rows.length : Math.min(40, rows.length);
        el.innerHTML =
          rows
            .slice(0, cap)
            .map((z) => {
              const pct = Math.round((z.caughtCnt / z.total) * 100);
              const done = z.missing.length === 0;
              return (
                `<div class="pf-zrec-row${done ? ' is-complete' : ''}" onclick="scrollToAnchor('${esc(z.anc)}')">` +
                `<div class="pf-zrec-main flex items-center gap-[9px] min-w-0 flex-1"><div class="pf-zrec-info min-w-0 flex-1">` +
                `<div class="pf-zrec-name">${esc(z.name)}</div>` +
                `<div class="pf-zrec-sub text-[11.5px] [color:var(--muted,_#64748b)] whitespace-nowrap overflow-hidden text-ellipsis mt-0.5">${z.caughtCnt}/${z.total} caught${
                  done
                    ? ''
                    : ` · ${esc(
                        z.missing
                          .slice(0, 3)
                          .map((id) => DEX_BASE_BY_ID.get(id)?.n || '#' + id)
                          .join(', '),
                      )}${z.missing.length > 3 ? '…' : ''}`
                }</div>` +
                `<div class="pf-zrec-bar h-[3px] rounded-full [background:rgba(148,163,184,.22)] mt-1 overflow-hidden"><i style="width:${pct}%"></i></div></div></div>` +
                `<div class="pf-zrec-right"><span class="pf-pill ${done ? 'is-ok' : 'is-warn'}">${done ? '✓ Done' : `${pct}%`}</span><span class="pf-zrec-chev inline-flex items-center text-[15px] leading-[1] [color:var(--muted,_#94a3b8)] font-bold" aria-hidden="true">›</span></div></div>`
              );
            })
            .join('') +
          (rows.length > 40
            ? `<button type="button" class="pf-zrec-more" onclick="pfToggleZoneRecsAll()">${_zrecShowAll ? 'Show fewer ▴' : `Show all ${rows.length} zones ▾`}</button>`
            : '');
        return;
      }

      const ranked = all
        .filter((z) => z.missing.length > 0 && matches(z))
        .sort((a, b) => b.missing.length - a.missing.length);
      if (ranked.length === 0) {
        el.innerHTML = q
          ? `<div class="pf-empty">No zones with missing Pokémon match “${esc(q)}”.</div>`
          : '<div class="pf-empty">🎉 Every wild-catchable Pokémon in all 219 zones is already caught!</div>';
        return;
      }
      const maxCap = Math.min(40, ranked.length);
      const shown = _zrecShowAll ? ranked.slice(0, maxCap) : ranked.slice(0, 6);
      const rowsHtml = shown
        .map((z, idx) => {
          const sample = z.missing
            .slice(0, 4)
            .map((id) => DEX_BASE_BY_ID.get(id)?.n || `#${id}`)
            .join(', ');
          const pct = z.total > 0 ? Math.round((z.caughtCnt / z.total) * 100) : 0;
          return (
            `<div class="pf-zrec-row" onclick="scrollToAnchor('${esc(z.anc)}')">` +
            `<div class="pf-zrec-main flex items-center gap-[9px] min-w-0 flex-1">` +
            `<span class="pf-zrec-rank">${idx + 1}</span>` +
            `<div class="pf-zrec-info min-w-0 flex-1">` +
            `<div class="pf-zrec-name">${esc(z.name)}</div>` +
            `<div class="pf-zrec-sub text-[11.5px] [color:var(--muted,_#64748b)] whitespace-nowrap overflow-hidden text-ellipsis mt-0.5">${esc(sample)}${z.missing.length > 4 ? '…' : ''}</div>` +
            `<div class="pf-zrec-bar h-[3px] rounded-full [background:rgba(148,163,184,.22)] mt-1 overflow-hidden"><i style="width:${pct}%"></i></div>` +
            `</div>` +
            `</div>` +
            `<div class="pf-zrec-right"><span class="pf-pill is-ok">+${z.missing.length} new</span><span class="pf-zrec-chev inline-flex items-center text-[15px] leading-[1] [color:var(--muted,_#94a3b8)] font-bold" aria-hidden="true">›</span></div>` +
            `</div>`
          );
        })
        .join('');
      const moreBtn =
        maxCap > 6
          ? `<button type="button" class="pf-zrec-more" onclick="pfToggleZoneRecsAll()">${_zrecShowAll ? 'Show top 6 ▴' : `Show top ${maxCap} zones ▾`}</button>`
          : '';
      el.innerHTML = rowsHtml + moreBtn;
    };

    // ---- Trainer Battle Pokédex ----
    let _trdexShowAll = false;
    window.pfToggleTrainerDexAll = function pfToggleTrainerDexAll() {
      _trdexShowAll = !_trdexShowAll;
      pfRenderTrainerDex();
    };
    window.pfOpenTrainerDexRow = function pfOpenTrainerDexRow(tid) {
      const bi = (PF_DATA.sync?.tidToBoss || {})[String(tid)];
      if (typeof openTrainerModal === 'function' && getTrainers()[String(tid)]) {
        openTrainerModal(tid);
        return;
      }
      const anc = bi?.[2] || getTrainers()[String(tid)]?.a;
      if (anc && typeof scrollToAnchor === 'function') {
        scrollToAnchor(anc);
      }
    };
    window.pfRenderTrainerDex = function pfRenderTrainerDex() {
      const el = document.querySelector('#pf-trdex-list');
      if (!el) {
        return;
      }
      const q = (document.querySelector('#trdex-q')?.value || '').trim().toLowerCase();
      const hideDef = profileChecks['trdex-hide-done'];
      const tier = profileTabs.trainers;
      const trainers = getTrainers() || {};
      const tidToBoss = PF_DATA.sync?.tidToBoss || {};
      const wins = new Set((PF.trainerWins || []).map(Number));
      const keyFor = (tid) => (typeof window.trkKeyForTid === 'function' ? window.trkKeyForTid(tid) : `tr:${tid}`);
      const rows = [];
      let bossDone = 0;
      let bossTotal = 0;
      let defeated = 0;
      for (const [tidStr, tr] of Object.entries(trainers)) {
        const tid = Number(tidStr);
        const bi = tidToBoss[tidStr];
        const key = bi ? `boss:${bi[0]}` : keyFor(tid);
        const done = wins.has(tid) || Boolean(TRK[key]) || Boolean(TRK[keyFor(tid)]);
        if (done) {
          defeated++;
        }
        if (bi) {
          bossTotal++;
          if (done) {
            bossDone++;
          }
        }
        rows.push({
          tid,
          name: bi?.[1] || tr?.n || `Trainer #${tid}`,
          boss: Boolean(bi),
          done,
          loc: tr.loc || '',
          loadouts: tr.loadouts,
          tough: tr.tough,
          lesson: tr.lesson,
          tier: tr.tough?.tier || (tr.lesson ? 'specialist' : bi ? 'boss' : 'regular'),
        });
      }
      const total = PF_DATA.totalTrainers || rows.length;
      const kpi = document.querySelector('#pf-trdex-kpis');
      if (kpi) {
        kpi.innerHTML =
          `<div class="pf-zx-stat"><b>${defeated}<small>/${total}</small></b><span>trainers</span></div>` +
          `<div class="pf-zx-stat"><b>${bossDone}<small>/${bossTotal}</small></b><span>bosses</span></div>` +
          `<div class="pf-zx-stat"><b>${total ? Math.round((defeated / total) * 100) : 0}%</b><span>complete</span></div>`;
      }
      let out = rows;
      if (q) {
        out = out.filter((r) =>
          [
            r.name,
            r.loc,
            r.loadouts,
            r.tough?.label,
            r.tough?.title,
            r.tough?.window,
            r.tough?.prize,
            r.tough?.plan,
            r.tough?.tip,
            r.tough?.access,
            r.tough?.rest,
            ...(r.tough?.responses ?? []),
            r.lesson,
          ].some((v) => v?.toLowerCase().includes(q)),
        );
      }
      if (hideDef) {
        out = out.filter((r) => !r.done);
      }
      if (tier !== 'all') {
        out = out.filter((r) => (tier === 'marked' ? r.tough : tier === 'boss' ? r.boss : r.tier === tier));
      }
      out.sort((a, b) => compareTrainerGuideRanks(a.tid, b.tid, TRAINER_GUIDE_RANKS));
      if (out.length === 0) {
        el.innerHTML = '<div class="pf-empty">No trainers match.</div>';
        return;
      }
      const cap = _trdexShowAll ? out.length : Math.min(60, out.length);
      el.innerHTML =
        out
          .slice(0, cap)
          .map(
            (r) =>
              `<div class="pf-zrec-row pf-trdex-row${r.done ? ' is-complete' : ''}" onclick="pfOpenTrainerDexRow(${r.tid})">` +
              `<div class="pf-zrec-main flex items-center gap-[9px] min-w-0 flex-1"><div class="pf-zrec-info min-w-0 flex-1">` +
              `<div class="flex items-center gap-1.5"><div class="pf-zrec-name min-w-0" title="${esc(r.name)}">${esc(r.name)}</div>` +
              (r.tough
                ? `<span class="tough-badge" title="${esc([r.tough.label, r.tough.title, r.tough.prize, r.tough.access].join(' · '))}">${r.tough.tier === 'miniboss' ? 'Miniboss' : 'Challenge'}</span>`
                : r.lesson
                  ? `<span class="lesson-badge" title="${esc(r.lesson)}">Specialist</span>`
                  : '') +
              `</div><div class="pf-zrec-sub flex gap-1 text-[11.5px] [color:var(--muted,_#64748b)] mt-0.5">` +
              `<span class="truncate" title="${esc(r.loc || '')}">${esc(r.loc || (r.boss ? 'Boss / Rival' : 'Trainer'))}</span>` +
              `<span class="shrink-0">· #${r.tid}</span></div></div></div>` +
              `<div class="pf-zrec-right"><span class="pf-pill ${r.done ? 'is-ok' : 'is-warn'}">${r.done ? '✓ Defeated' : 'Pending'}</span><span class="pf-zrec-chev inline-flex items-center text-[15px] leading-[1] [color:var(--muted,_#94a3b8)] font-bold" aria-hidden="true">›</span></div></div>`,
          )
          .join('') +
        (out.length > 60
          ? `<button type="button" class="pf-zrec-more" onclick="pfToggleTrainerDexAll()">${_trdexShowAll ? 'Show fewer ▴' : `Show all ${out.length} ▾`}</button>`
          : '');
    };

    window.pfSetJournalFilter = function pfSetJournalFilter(f) {
      profileTabs.journal = f || 'all';
      pfRenderJournal();
    };

    function pfRenderJournal() {
      const el = document.querySelector('#pf-journal-list');
      if (!el) {
        return;
      }
      let items = PF.journal || [];
      if (profileTabs.journal !== 'all') {
        items = items.filter((j) => {
          const txt = String(j.text || '').toLowerCase();
          if (profileTabs.journal === 'catch') {
            return /caught|shiny|dex|species|hunt/.test(txt);
          }
          if (profileTabs.journal === 'badge') {
            return /badge|gym|champion|cleared/.test(txt);
          }
          if (profileTabs.journal === 'sync') {
            return /sync|save|import|backup|memory link|connect/.test(txt);
          }
          return true;
        });
      }
      el.innerHTML =
        items.length > 0
          ? items
              .map(
                (j) =>
                  `<div class="pf-journal-item"><span>${j.icon} ${esc(j.text)}</span><span class="pf-muted">${esc(j.ts)}</span></div>`,
              )
              .join('')
          : `<div class="pf-empty">${PF.journal.length > 0 ? 'No journal entries in this category.' : 'No session events yet. Connect 3DS LiveSync or import a save to log live catches, badges &amp; diffs.'}</div>`;
    }
    window.pfClearJournal = function pfClearJournal() {
      PF.journal = [];
      savePfState();
      pfRenderJournal();
    };

    window.pfSendCompareToCalc = function pfSendCompareToCalc() {
      const p0 = DEX_BY_I[_cmpPicks[0]];
      const p1 = DEX_BY_I[_cmpPicks[1]];
      if (!p0 || !p1) {
        pfToast('Select at least 2 Pokémon in the Comparator first.', 'warn');
        return;
      }
      calcSetMon('a', p0.i);
      calcSetMon('b', p1.i);
      CALC.activeSide = 'a';
      setProfileTab('calc');
      pfToast(`Loaded ${p0.n} vs ${p1.n} into Damage Calculator!`);
    };

    window.pfRenderCompare = function pfRenderCompare() {
      const grid = document.querySelector('#pf-cmp-grid');
      if (!grid) {
        return;
      }
      const picks = _cmpPicks.map((id) => DEX_BY_I[id]).filter(Boolean);
      const snames = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
      if (picks.length === 0) {
        grid.innerHTML =
          '<div class="pf-empty col-span-full!">Pick up to 3 Pokémon above to compare base stats, abilities, and type matchups side-by-side.</div>';
        return;
      }
      const maxStats = [0, 1, 2, 3, 4, 5, 6].map((si) => Math.max(...picks.map((p) => p.st[si] || 0)));
      grid.innerHTML = picks
        .map((p) => {
          const spr = MON_IMG[p.s] || '';
          const weakIdx = [];
          const resIdx = [];
          for (let ti = 0; ti < TYPES.length; ti++) {
            let m = TYPE_CHART[ti][p.t[0]];
            if (p.t.length > 1) {
              m *= TYPE_CHART[ti][p.t[1]];
            }
            if (m >= 2) {
              weakIdx.push(ti);
            } else if (m <= 0.5) {
              resIdx.push(ti);
            }
          }
          const statBars = snames
            .map((sn, si) => {
              const val = p.st[si] || 0;
              const isWin = picks.length > 1 && val === maxStats[si];
              const pct = Math.min(100, Math.round((val / 200) * 100));
              return (
                `<div class="pf-cmp-srow${isWin ? ' is-win' : ''}">` +
                `<span class="pf-cmp-slbl font-extrabold text-slate-500">${sn}</span>` +
                `<b class="pf-cmp-sval">${val}</b>` +
                `<span class="pf-cmp-sbar h-[5px] rounded-full [background:rgba(148,163,184,.2)] overflow-hidden"><i style="width:${pct}%"></i></span>` +
                `</div>`
              );
            })
            .join('');
          const bstWin = picks.length > 1 && p.st[6] === maxStats[6];
          return (
            `<article class="dex-card pf-cmp-card" data-dex="${p.i}" role="button" tabindex="0">` +
            `<div class="dex-card-hdr">` +
            `<div class="dex-nm"><span class="dex-num">#${String(p.d).padStart(3, '0')}</span><span class="uc-gift-sp-nm whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(p.n)}</span></div>` +
            `<div class="dex-card-hdr-r"><div class="dex-card-types">${p.t.map(tpill).join('')}</div></div>` +
            `</div>` +
            `<div class="dex-card-body">` +
            `<img class="dex-spr" src="${spr}" alt="${esc(p.n)}" width="68" height="68" decoding="async">` +
            `<div class="flex-1 min-w-0">` +
            `<div class="dex-cat">${esc(p.ct || 'Pokémon')}</div>` +
            `<div class="dex-abs">${(p.ab || [])
              .filter((a, i) => a && a !== '--' && (i !== 1 || a !== p.ab[0]))
              .map(
                (a, i) =>
                  `<b class="clk-inline${i === 2 ? ' uc-gift-ha' : ''}" data-ab-link="${esc(a.toLowerCase().replaceAll(/[^a-z0-9]/g, ''))}">${i === 2 ? 'HA: ' : ''}${esc(a)}</b>`,
              )
              .join(' · ')}</div>` +
            `<div class="pf-cmp-bst${bstWin ? ' is-win' : ''}">BST <b>${p.st[6]}</b> · ${weakIdx.length} Weak · ${resIdx.length} Res/Imm</div>` +
            `</div>` +
            `</div>` +
            `<div class="pf-cmp-bars flex flex-col gap-1 [padding:7px_11px_4px]">${statBars}</div>` +
            `<div class="pf-cmp-weak-row flex items-center gap-1.5 [padding:4px_11px_7px]"><span class="pf-cmp-wlbl">Weak:</span><div class="pf-cmp-wchips flex flex-wrap gap-[3px]">${weakIdx.length > 0 ? weakIdx.map(tpill).join('') : '<span class="pf-muted">None</span>'}</div></div>` +
            `<div class="dex-card-foot">` +
            `<span class="pf-muted">Click card for full Pokédex sheet</span>` +
            `<span class="dex-card-cta">Details →</span>` +
            `</div>` +
            `</article>`
          );
        })
        .join('');
    };

    // Local Save Backups Vault (IndexedDB, up to 20 snapshots)
    async function pfSaveBackupBytes(bytes, label) {
      const saved = await Effect.runPromise(
        Effect.isSuccess(
          saveSnapshot({
            label,
            trainer: PF.trainer || 'Trainer',
            badges: popcount(PF.unovaBadgeMask) + popcount(PF.johtoBadgeMask),
            data: bytes,
          }),
        ),
      );
      if (saved) void pfRenderBackups();
      return saved;
    }
    async function pfRenderBackups() {
      const el = document.querySelector('#pf-backups-list');
      if (!el) {
        return;
      }
      try {
        const items = await Effect.runPromise(listSnapshots);
        if (items.length === 0) {
          el.innerHTML =
            '<div class="pf-empty">No backups yet. Importing a save or downloading a wireless 3DS backup archives a copy here automatically.</div>';
          return;
        }
        el.innerHTML = items
          .map(
            (it) =>
              `<div class="pf-journal-item"><span><b>${esc(it.trainer)}</b> · ${it.badges}/16 Badges · <span class="pf-muted">${new Date(it.ts).toLocaleString()}</span></span>` +
              `<span class="pf-row">` +
              `<button type="button" class="pf-btn pf-btn-sm" onclick="pfLoadBackup(${it.id})" title="Load this snapshot into the viewer">Load</button>` +
              `<button type="button" class="pf-btn pf-btn-sm" onclick="pfDownloadBackup(${it.id})" title="Download .sav file">⬇</button>` +
              `<button type="button" class="pf-btn pf-btn-sm pf-danger" onclick="pfDeleteBackup(${it.id})" title="Delete snapshot">✕</button>` +
              `</span></div>`,
          )
          .join('');
      } catch {
        el.innerHTML = '<div class="pf-empty">IndexedDB unavailable in this browser context.</div>';
      }
    }
    window.pfBackupCurrentSave = async function pfBackupCurrentSave() {
      if (!_lastRawSaveBytes) {
        pfToast('Import a .sav file or run a wireless 3DS backup first.', 'warn');
        return;
      }
      if (!(await pfSaveBackupBytes(_lastRawSaveBytes, `${PF.trainer || 'trainer'}.sav`))) {
        pfToast(t('error.indexedDb'), 'warn');
        return;
      }
      pfToast('Saved local snapshot to Save Backup Vault!');
    };
    window.pfLoadBackup = async function pfLoadBackup(id) {
      try {
        const it = await Effect.runPromise(readSnapshot(id));
        if (!it?.data) {
          return;
        }
        const bytes = it.data instanceof Uint8Array ? it.data : new Uint8Array(it.data);
        await pfImportSaveBytes(bytes, it.label || 'vault-backup.sav');
        pfToast(`Restored ${it.trainer || 'Trainer'} snapshot into viewer!`);
      } catch {
        pfToast('Could not load backup snapshot.', 'warn');
      }
    };
    window.pfDownloadBackup = async function pfDownloadBackup(id) {
      const it = await Effect.runPromise(readSnapshot(id).pipe(Effect.orElseSucceed(() => null)));
      if (!it?.data) {
        pfToast(t('error.indexedDb'), 'warn');
        return;
      }
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([it.data], { type: 'application/octet-stream' }));
      a.download = it.label || 'bb2-backup.sav';
      a.click();
      setTimeout(() => {
        URL.revokeObjectURL(a.href);
      }, 5000);
    };
    window.pfDeleteBackup = async function pfDeleteBackup(id) {
      if (!(await Effect.runPromise(Effect.isSuccess(deleteSnapshot(id))))) {
        pfToast(t('error.indexedDb'), 'warn');
        return;
      }
      void pfRenderBackups();
      pfToast('Removed backup snapshot.');
    };

    // Memory Link Activator (direct 1-click unlock without requiring a .sav, plus optional local .sav/.dsv patcher @ 0x7F000)
    let _mlBytes = null;
    let _mlName = 'save.sav';
    function pfSyncMemoryLinkUi() {
      const pill = document.querySelector('#ml-status-pill');
      const msg = document.querySelector('#ml-msg');
      const uBtn = document.querySelector('#ml-unlock-btn');
      const dlBtn = document.querySelector('#ml-apply-btn');
      if (PF.memoryLink) {
        if (pill) {
          pill.className = 'pf-pill is-ok';
          pill.textContent = 'Unlocked';
        }
        if (uBtn) {
          uBtn.className = 'pf-btn pf-emerald';
          uBtn.innerHTML = '<svg class="ui-ic" aria-hidden="true"><use href="#ic-check"/></svg> Memory Link Unlocked';
        }
        if (msg && !msg.textContent.trim()) {
          msg.textContent =
            'Memory Link is unlocked for your profile (N’s Pokémon, flashback scenes & Cheren/Bianca extras enabled).';
        }
      } else {
        if (pill) {
          pill.className = 'pf-pill';
          pill.textContent = 'Ready';
        }
        if (uBtn) {
          uBtn.className = 'pf-btn pf-emerald';
          uBtn.innerHTML = '<svg class="ui-ic" aria-hidden="true"><use href="#ic-link"/></svg> Unlock Memory Link';
        }
      }
      if (dlBtn) {
        dlBtn.hidden = !_mlBytes;
      }
    }
    window.pfUnlockMemoryLinkDirect = function pfUnlockMemoryLinkDirect() {
      const msg = document.querySelector('#ml-msg');
      const pill = document.querySelector('#ml-status-pill');
      const dlBtn = document.querySelector('#ml-apply-btn');
      const wasUnlocked = Boolean(PF.memoryLink);
      PF.memoryLink = true;
      savePfState();
      let sentWireless = false;
      if (_ws?.readyState === 1) {
        try {
          _ws.send(JSON.stringify({ type: 'unlock_memory_link' }));
          sentWireless = true;
        } catch {}
      }
      let stagedSave = false;
      if (
        !_mlBytes &&
        _lastRawSaveBytes &&
        (_lastRawSaveBytes.length === 0x10_00_00 || _lastRawSaveBytes.length === 0x10_00_00 + 122)
      ) {
        const dv = new DataView(_lastRawSaveBytes.buffer, _lastRawSaveBytes.byteOffset, _lastRawSaveBytes.byteLength);
        const alreadyOnSave =
          _lastRawSaveBytes[0x7_f0_00] !== 0 &&
          _lastRawSaveBytes[0x7_f0_00] !== 0xff &&
          crc16(_lastRawSaveBytes, 0x7_f0_00, 0x1c) === dv.getUint16(0x7_f0_1e, true);
        if (!alreadyOnSave) {
          _mlBytes = new Uint8Array(_lastRawSaveBytes);
          _mlName = `${(PF.trainer || 'boundless_b2').replaceAll(/[^a-z0-9_-]/gi, '') || 'save'}_memorylink.sav`;
          stagedSave = true;
        }
      }
      if (pill) {
        pill.className = 'pf-pill is-ok';
        pill.textContent = 'Unlocked';
      }
      if (msg) {
        if (sentWireless) {
          msg.textContent = 'Memory Link unlocked and sent to your connected 3DS via LiveSync!';
        } else if (stagedSave) {
          msg.textContent =
            'Memory Link unlocked! Your loaded save is also ready  -  click Download Patched Copy if you want a patched .sav.';
        } else {
          msg.textContent =
            'Memory Link unlocked  -  N’s Pokémon, flashback scenes & Cheren/Bianca extras are active. No save upload needed.';
        }
      }
      if (dlBtn) {
        dlBtn.hidden = !_mlBytes;
        dlBtn.disabled = !_mlBytes;
      }
      pfSyncMemoryLinkUi();
      if (!wasUnlocked || sentWireless) {
        addJournal(
          '<svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-link"/></svg>',
          sentWireless ? 'Unlocked Memory Link wirelessly on 3DS' : 'Unlocked Unova Memory Link',
        );
      }
      if (typeof showGuideToast === 'function') {
        showGuideToast(sentWireless ? 'Memory Link unlocked on 3DS!' : 'Memory Link unlocked!');
      }
    };
    window.pfInspectMemoryLink = async function pfInspectMemoryLink(inp) {
      const f = inp?.files?.[0];
      if (!f) {
        return;
      }
      const msg = document.querySelector('#ml-msg');
      const pill = document.querySelector('#ml-status-pill');
      const btn = document.querySelector('#ml-apply-btn');
      const bytes = new Uint8Array(await f.arrayBuffer());
      inp.value = '';
      if (bytes.length !== 0x10_00_00 && bytes.length !== 0x10_00_00 + 122) {
        if (pill) {
          pill.className = 'pf-pill is-err';
          pill.textContent = 'Unsupported';
        }
        if (msg) {
          msg.textContent = 'Use a 1 MiB Boundless Black 2 .sav or DeSmuME .dsv file.';
        }
        if (btn) {
          btn.hidden = true;
          btn.disabled = true;
        }
        return;
      }
      // Check Gen 5 Memory Link block at 0x7F000 (size 0x20, CRC at +0x1E)
      const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
      const hasMl =
        bytes[0x7_f0_00] !== 0 &&
        bytes[0x7_f0_00] !== 0xff &&
        crc16(bytes, 0x7_f0_00, 0x1c) === dv.getUint16(0x7_f0_1e, true);
      if (hasMl) {
        PF.memoryLink = true;
        savePfState();
        _mlBytes = null;
        if (pill) {
          pill.className = 'pf-pill is-ok';
          pill.textContent = 'Already Active';
        }
        if (msg) {
          msg.textContent = 'Memory Link is already active on this save file  -  no modification needed!';
        }
        if (btn) {
          btn.hidden = true;
          btn.disabled = true;
        }
        pfSyncMemoryLinkUi();
        return;
      }
      _mlBytes = bytes;
      _mlName = f.name.replace(/(\.[^.]+)$/, '_memorylink$1');
      if (pill) {
        pill.className = 'pf-pill is-warn';
        pill.textContent = 'Ready to Patch';
      }
      if (msg) {
        msg.textContent =
          'Save loaded. Click Download Patched Copy to export a Memory Link-enabled copy (original stays untouched).';
      }
      if (btn) {
        btn.hidden = false;
        btn.disabled = false;
      }
    };
    window.pfDownloadMemoryLinkCopy = function pfDownloadMemoryLinkCopy() {
      if (!_mlBytes) {
        return;
      }
      const out = new Uint8Array(_mlBytes);
      const dv = new DataView(out.buffer);
      // Activate standard B2W2 Memory Link unlocked flags block at 0x7F000 + update CRC-16
      out.fill(0, 0x7_f0_00, 0x7_f0_20);
      out[0x7_f0_00] = 0x01; // Linked flag
      out[0x7_f0_01] = 0xff; // All flashback scenes & N's Pokémon enabled
      out[0x7_f0_02] = 0xff;
      dv.setUint16(0x7_f0_1e, crc16(out, 0x7_f0_00, 0x1c), true);
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([out], { type: 'application/octet-stream' }));
      a.download = _mlName;
      a.click();
      setTimeout(() => {
        URL.revokeObjectURL(a.href);
      }, 5000);
      PF.memoryLink = true;
      savePfState();
      pfSyncMemoryLinkUi();
      addJournal(
        '<svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-link"/></svg>',
        `Generated Memory Link patched save copy: ${_mlName}`,
      );
    };

    // Shareable Trainer Card PNG Export
    window.pfExportTrainerCardPng = async function pfExportTrainerCardPng() {
      const c = document.createElement('canvas');
      c.width = 920;
      c.height = 480;
      const g = c.getContext('2d');
      const grd = g.createLinearGradient(0, 0, 920, 480);
      grd.addColorStop(0, '#0f172a');
      grd.addColorStop(0.55, '#1e293b');
      grd.addColorStop(1, '#1e3a5f');
      g.fillStyle = grd;
      g.fillRect(0, 0, 920, 480);
      g.strokeStyle = '#38bdf8';
      g.lineWidth = 4;
      g.strokeRect(10, 10, 900, 460);
      g.fillStyle = '#fbbf24';
      g.font = 'bold 14px system-ui';
      g.fillText('POKÉMON BOUNDLESS BLACK 2 REDUX · TRAINER CARD', 34, 44);
      g.fillStyle = '#f8fafc';
      g.font = '900 34px system-ui';
      g.fillText(PF.trainer || 'Redux Trainer', 34, 88);
      const caught = pfGetMergedCaughtSet();
      const uB = popcount(PF.unovaBadgeMask);
      const jB = popcount(PF.johtoBadgeMask);
      const curDiff = (PF.difficulty || document.documentElement.dataset.diff || 'normal').toUpperCase();
      g.fillStyle = '#94a3b8';
      g.font = 'bold 16px system-ui';
      g.fillText(
        `ID: ${PF.tid == null ? ' - ' : String(PF.tid).padStart(5, '0')}   ·   MODE: ${curDiff}   ·   BADGES: ${uB + jB}/16 (${uB}U / ${jB}J)`,
        34,
        120,
      );
      g.fillStyle = '#38bdf8';
      g.font = '900 22px system-ui';
      g.fillText(
        `Pokédex: ${caught.size} / 1,025     Shinies: ${(PF.shinySpeciesIds || []).length}     Forms: ${(PF.ownedForms || []).length}`,
        34,
        162,
      );

      const team = pfActiveParty().slice(0, 6);
      for (let i = 0; i < team.length; i++) {
        const m = team[i];
        const p = dexLookup(m.species, m.form);
        if (!p) {
          continue;
        }
        const x = 34 + i * 144;
        const y = 200;
        g.fillStyle = 'rgba(255,255,255,0.08)';
        g.fillRect(x, y, 132, 180);
        g.strokeStyle = 'rgba(148,163,184,0.35)';
        g.lineWidth = 1.5;
        g.strokeRect(x, y, 132, 180);
        const spr = (m.shiny && typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || '';
        const im = spr ? await Effect.runPromise(decodeImage(spr).pipe(Effect.orElseSucceed(() => null))) : null;
        if (im) {
          g.imageSmoothingEnabled = false;
          g.drawImage(im, x + 22, y + 14, 88, 88);
        }
        g.fillStyle = '#f8fafc';
        g.font = 'bold 14px system-ui';
        g.fillText((m.shiny ? '★ ' : '') + (m.nickname || p.n).slice(0, 13), x + 10, y + 132);
        g.fillStyle = '#94a3b8';
        g.font = '13px system-ui';
        g.fillText(`Lv ${m.level || 50}`, x + 10, y + 156);
      }
      g.fillStyle = '#64748b';
      g.font = '12px system-ui';
      g.fillText('Generated locally by Boundless Black 2 Redux Official Strategy Guide', 34, 444);
      const a = document.createElement('a');
      a.href = c.toDataURL('image/png');
      a.download = `bb2-trainer-card-${(PF.trainer || 'trainer').replaceAll(/[^a-z0-9_-]/gi, '')}.png`;
      a.click();
    };

    // Reference Parity helpers (Wild Held Items filter + 25-Nature Matrix click)
    window.filterWildHeld = function filterWildHeld(q) {
      const s = (q || '').trim().toLowerCase();
      document.querySelectorAll('#wh-tbody tr').forEach((tr) => {
        tr.hidden = Boolean(s && !(tr.dataset.whq || '').includes(s));
      });
    };
    window.selectNatureCell = function selectNatureCell(td, name, eff) {
      document.querySelectorAll('.nat-tbl td.active').forEach((x) => {
        x.classList.remove('active');
      });
      td.classList.add('active');
      const out = document.querySelector('#nat-readout');
      if (out) {
        out.innerHTML = `<b>${esc(name)}</b>  -  ${esc(eff)}`;
      }
    };

    // Navigation belongs to the guide router. Only refresh the selected tool here.
    window.refreshToolPage = function refreshToolPage(resolved) {
      if (resolved === 'unova') {
        ucSyncCfgUi();
        ucCheckHealth();
        ucSetSubTab(_ucSubTab);
        if (!_ucLoaded.gifts) {
          ucLoadGifts();
        }
        if (!_ucLoaded.gts) {
          ucLoadGts();
        }
      } else if (resolved === 'team') {
        pfRenderParty();
      } else if (resolved === 'boxes') {
        pfRenderBoxes();
        if (_enh) {
          _enh.renderLivingDexPanel();
        }
      } else if (resolved === 'calc') {
        calcRenderBoth();
      } else if (resolved === 'shiny') {
        shRender();
        if (_enh) {
          _enh.renderShinyPro();
        }
      } else if (resolved === 'zones') {
        pfRenderZoneRecs();
      } else if (resolved === 'trainers') {
        pfRenderTrainerDex();
      } else if (resolved === 'journal') {
        pfRenderJournal();
      } else if (resolved === 'compare') {
        pfRenderCompare();
      } else if (resolved === 'vault') {
        pfRenderBackups();
        pfSyncMemoryLinkUi();
      } else if (resolved === 'sync') {
        pfRenderHeaderCard();
      } else if (resolved === 'profile') {
        pfRenderHeaderCard();
        if (_enh) {
          _enh.renderDashboard();
        }
      } else if (resolved === 'completion') {
        // Completion deep-link opens the shared tracker modal  -  only while this route is current.
        const onCompletion =
          typeof location !== 'undefined' &&
          (location.pathname === '/tools/completion' || location.pathname.endsWith('/tools/completion'));
        if (onCompletion && typeof openTrackerModal === 'function') {
          openTrackerModal();
        }
      }
    };

    let _enh = null;

    function pfRenderAll() {
      pfRenderHeaderCard();
      pfRenderKpis();
      pfRenderParty();
      pfRenderBoxes();
      pfRenderZoneRecs();
      if (typeof window.pfRenderTrainerDex === 'function') {
        window.pfRenderTrainerDex();
      }
      pfRenderJournal();
      if (_enh) {
        _enh.renderDashboard();
        _enh.renderLivingDexPanel();
        _enh.notifyTopbarSummary();
      }
    }
    window.pfRenderAll = pfRenderAll;

    function initProfileSuite() {
      // Populate Box Type filter
      const boxTypeSel = document.querySelector('#pf-box-type');
      if (boxTypeSel) {
        boxTypeSel.innerHTML = `<option value="-1">All Types</option>${TYPES.map(
          (t, ti) => `<option value="${ti}">${esc(t)}</option>`,
        ).join('')}`;
      }

      // Mount Searchable Comboboxes (Team Planner, Shiny Target, Comparator ×3)
      const plannerHost = document.querySelector('#pf-manual-add-combo');
      if (plannerHost) {
        _plannerCombo = pfMountCombo(plannerHost, {
          mode: 'species',
          clearOnSelect: true,
          placeholder: 'Add Pokémon to Planner…',
          onSelect: (pidx) => {
            if (pidx) {
              pfAddManualPartyByIdx(pidx);
            }
          },
        });
      }
      const shHost = document.querySelector('#sh-target-combo');
      if (shHost) {
        _shTargetCombo = pfMountCombo(shHost, {
          mode: 'species',
          value: String(SH.targetPidx),
          placeholder: 'Search Shiny target Pokémon…',
          onSelect: (pidx) => {
            if (pidx) {
              shSelectTarget(pidx);
            }
          },
        });
      }
      const mSel = document.querySelector('#sh-method-sel');
      if (mSel) {
        mSel.value = String(SH.method || 0);
      }

      profileChecks['sh-charm-cb'] = Boolean(SH.charm);

      [0, 1, 2].forEach((ci, idx) => {
        const host = document.getElementById(`cmp-combo-${ci}`);
        if (host) {
          const defIdx = DEX[idx * 3]?.i || DEX[0]?.i || 1;
          _cmpPicks[ci] = ci === 2 ? 0 : defIdx;
          _cmpCombos[ci] = pfMountCombo(host, {
            mode: 'species',
            value: _cmpPicks[ci] ? String(_cmpPicks[ci]) : '',
            allowEmpty: ci === 2,
            placeholder: ci === 2 ? 'Slot 3 Pokémon (optional)…' : `Slot ${ci + 1} Pokémon…`,
            onSelect: (pidx) => {
              _cmpPicks[ci] = pidx ? Number(pidx) : 0;
              pfRenderCompare();
            },
          });
        }
      });

      // Only reveal File Auto-Sync button on browsers supporting File System Access API (Chrome/Edge)
      const autoSyncBtn = document.querySelector('#pf-autosync-btn');
      if (autoSyncBtn) {
        autoSyncBtn.hidden = typeof window.showOpenFilePicker !== 'function';
      }

      // Drag & Drop for Save File Import (zero child-boundary flicker + cross-file routing)
      const _wireSaveDrop = (el, onFile) => {
        if (!el) {
          return;
        }
        el.addEventListener('dragenter', (e) => {
          e.preventDefault();
          el.classList.add('drag');
        });
        el.addEventListener('dragover', (e) => {
          e.preventDefault();
          if (e.dataTransfer) {
            e.dataTransfer.dropEffect = 'copy';
          }
          el.classList.add('drag');
        });
        el.addEventListener('dragleave', (e) => {
          if (e.relatedTarget instanceof Node && el.contains(e.relatedTarget)) {
            return;
          }
          el.classList.remove('drag');
        });
        el.addEventListener('drop', async (e) => {
          e.preventDefault();
          e.stopPropagation();
          el.classList.remove('drag');
          const files = e.dataTransfer?.files ? [...e.dataTransfer.files] : [];
          if (files.length === 0) {
            return;
          }
          const saveFile = files.find((f) => /\.(sav|dsv|srm)$/i.test(f.name || ''));
          const otherFiles = files.filter((f) => f !== saveFile);
          if (saveFile) {
            await onFile(saveFile);
            if (otherFiles.length > 0 && typeof window.__bb2HandleDroppedFiles === 'function') {
              window.__bb2HandleDroppedFiles(otherFiles);
            }
            return;
          }
          if (
            files.some((f) => /\.(nds|dsi|srl|vcdiff|xdelta|delta|patch|gz)$/i.test(f.name || '')) &&
            typeof window.__bb2HandleDroppedFiles === 'function'
          ) {
            window.__bb2HandleDroppedFiles(files);
            return;
          }
          await onFile(files[0]);
        });
      };

      const dz = document.querySelector('#pf-dropzone');
      _wireSaveDrop(dz, async (f) => {
        await pfImportSaveBytes(new Uint8Array(await f.arrayBuffer()), f.name);
      });

      const csDrop = document.querySelector('.uc-cs-upload');
      _wireSaveDrop(csDrop, async (f) => {
        const bytes = new Uint8Array(await f.arrayBuffer());
        await pfImportSaveBytes(bytes, f.name);
        await ucUploadSaveBytes(bytes, f.name.replace(/\.(sav|dsv|srm)$/i, ''));
      });

      const mlFileIn = document.querySelector('#ml-file-in');
      const mlCard = mlFileIn ? mlFileIn.closest('.pf-card') : null;
      _wireSaveDrop(mlCard, async (f) => {
        if (typeof window.pfInspectMemoryLink === 'function') {
          await window.pfInspectMemoryLink({ files: [f], value: '' });
        }
      });

      // Restore saved LiveSync host & auto-connect if injected by 3DS, URL params, or same-Wi-Fi LAN discovery
      const savedHost = (() => {
        try {
          return localStorage.getItem(LS_HOST_KEY) || '';
        } catch {
          return '';
        }
      })();
      const inp = document.querySelector('#ls-host-input');
      const msgEl = document.querySelector('#ls-msg');
      if (msgEl) {
        msgEl.textContent = lsDefaultIdleMsg();
      }
      if (inp) {
        if (savedHost) {
          inp.value = savedHost;
        } else if (lsIsHttpsPage()) {
          inp.value = 'pokebw.local';
        }
      }
      const spLs = new URLSearchParams(location.search);
      const hashStr = location.hash || '';
      const hLanTls = /(?:lanWssUrl|lanWss|wss)=([^&]+)/i.exec(hashStr);
      const hCloud = /(?:cloudWs|cloud|token)=([^&]+)/i.exec(hashStr);
      const hLan = /(?:livesync|sync|host)=([^&]+)/i.exec(hashStr);
      const qsLanTls =
        spLs.get('lanWssUrl') ||
        spLs.get('lanWss') ||
        spLs.get('wss') ||
        (hLanTls ? decodeURIComponent(hLanTls[1]) : '');
      const qsCloud =
        spLs.get('cloudWs') || spLs.get('cloud') || spLs.get('token') || (hCloud ? decodeURIComponent(hCloud[1]) : '');
      const qsLan =
        spLs.get('livesync') || spLs.get('sync') || spLs.get('host') || (hLan ? decodeURIComponent(hLan[1]) : '');
      const qsLs = lsIsHttpsPage() ? qsLanTls || qsCloud || qsLan : qsLan || qsLanTls || qsCloud;
      if (window.POKEBW_LIVESYNC_WS) {
        lsConnect(window.POKEBW_LIVESYNC_WS);
      } else if (qsLs) {
        const parsed = lsParseQrPayload(qsLs) || qsLs;
        lsConnect(parsed);
      } else if (lsIsHttpsPage()) {
        const savedMdns = extractMdnsHost(savedHost);
        const savedCleanHost = savedHost
          .replace(/^[a-z]+:\/\//i, '')
          .replace(/\/.*$/, '')
          .replace(/:\d+$/, '');
        const allowPassiveDiscover =
          !savedHost || Boolean(savedMdns) || isRfc1918Ipv4(savedCleanHost) || isLanTlsHost(savedCleanHost);
        if (allowPassiveDiscover) {
          lsPassiveAutoDiscover(savedMdns || 'pokebw.local', savedHost || 'pokebw.local');
        }
      }

      if (PF.season != null && PF.season >= 0 && PF.season <= 3 && typeof window.setGuideSeason === 'function') {
        window.setGuideSeason(PF.season);
      }
      pfSyncAutoFollowUi();
      pfUpdateLiveBar();
      ucSyncCfgUi();
      _enh = initProfileEnhancements({
        getPF: () => PF,
        getSH: () => SH,
        saveSH: saveSh,
        shStep: (d) => window.shStep(d),
        shRender,
        getLastSaveBytes: () => _lastRawSaveBytes,
        getLastSaveName: () => _lastRawSaveName,
        getActiveParty: pfActiveParty,
        getMergedCaughtSet: pfGetMergedCaughtSet,
        dexLookup,
        normSid: normBb2InternalSpecies,
        PF_DATA,
        DEX,
        DEX_BY_I,
        DEX_BY_DEXNUM,
        MOVES,
        TYPES,
        TYPE_EFF: TYPE_CHART,
        MON_IMG,
        getShinyImg: (s) => (typeof getShinyImg === 'function' ? getShinyImg(s) : MON_IMG[s]) || '',
        getTrainers,
        getTrainerMons,
        TRK,
        esc,
        tpill,
        openDexModal,
        pfToast,
        onLoadEnemyTeam: (label, slots) => {
          calcLoadEnemyTeam(label, slots, 0);
        },
      });
      pfRenderAll();
      shRender();
      if (_enh) {
        _enh.renderShinyPro();
      }
      pfRenderCompare();
      pfRenderBackups();
      pfSyncMemoryLinkUi();
      pfSyncTopDot();
    }

    initProfileSuite();

    window.BB2Profile = {
      getState: () => PF,
      getProgressBreakdown: pfGetProgressBreakdown,
      clearSyncedData: pfResetSyncedData,
      parseSave: parseBb2Save,
      importSaveBytes: pfImportSaveBytes,
      connectLiveSync: lsConnect,
      discoverLan: lsDiscoverLanDevice,
      resolveWsUrl: (raw) => lsWsUrl(raw),
      handleLiveMsg: (msg) => {
        lsHandleMessage({ data: typeof msg === 'string' ? msg : JSON.stringify(msg) });
      },
      openLiveBattleModal: window.pfOpenLiveBattleModal,
      setSeason: (s) => (typeof window.setGuideSeason === 'function' ? window.setGuideSeason(s) : false),
      parseQrPayload: lsParseQrPayload,
      decodeQrImageFile: lsDecodeQrImageFile,
      unovaConnect: {
        getConfig: () => UC,
        checkHealth: ucCheckHealth,
        loadLeaderboard: ucLoadLeaderboard,
        loadCloudSaves: ucLoadCloudSaves,
        loadGifts: ucLoadGifts,
        loadGts: ucLoadGts,
        setSubTab: window.ucSetSubTab,
      },
      setTab: window.setProfileTab,
    };
  })();
}
