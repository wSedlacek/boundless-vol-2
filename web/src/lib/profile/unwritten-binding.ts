import { Sha256 } from '../sha256';

export const campaignSlots = [0xf_c0_00, 0xf_e0_00] as const;

// offsetof(UnwrittenSaveState, sha256). The 16-byte commit binds this state to B2DEXEXT.
export function campaignMarker(bytes: Uint8Array, off: number, slot: number) {
  const digest = new Sha256().update(bytes.subarray(off, off + 2948)).digestBytes();
  if (!digest.every((b, i) => bytes[off + 2948 + i] === b)) {
    return null;
  }
  const hash = new Sha256().update(bytes.subarray(slot + 84, slot + 116)).update(digest);
  const size = sinnohSize(bytes, off);
  if (size) {
    const start = off + (size === 5168 ? 0xb_c0 : 0xc_00);
    hash.update(bytes.subarray(start, start + size));
  }
  return hash.digestBytes().subarray(0, 16);
}

function sinnohSize(bytes: Uint8Array, off: number) {
  if (bytes[off + 567] !== 0x50) {
    return 0;
  }
  if (bytes[off + 566] === 0x5c) {
    return 5168;
  }
  if (bytes[off + 566] === 0x5b) {
    return 5072;
  }
  if (bytes[off + 566] === 0x5a) {
    return 2656;
  }
  if (bytes[off + 566] === 0x59) {
    return 2188;
  }
  if (bytes[off + 566] === 0x58) {
    return 772;
  }
  return bytes[off + 566] === 0x57 ? 168 : 0;
}

export function matchesCampaign(bytes: Uint8Array, off: number, slot: number) {
  const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const marker = campaignMarker(bytes, off, slot);
  if (!marker || v.getUint32(off, true) !== 0x52_57_4e_55 || v.getUint16(off + 4, true) !== 3) {
    return false;
  }
  const commit = bytes.subarray(off + 0x1f_f0, off + 0x20_00);
  const generation = v.getBigUint64(off + 8, true);
  return (
    marker.every((b, i) => commit[i] === b) ||
    (!sinnohSize(bytes, off) &&
      generation !== 0n &&
      generation === v.getBigUint64(slot + 28, true) &&
      new TextDecoder().decode(commit) === 'UNWR-COMMIT-v1!!')
  );
}
