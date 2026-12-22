import { Sha256 } from '../sha256';

export const campaignSlots = [0xf_c0_00, 0xf_e0_00] as const;

// offsetof(Vol3SaveState, sha256). The 16-byte commit binds this state to B2DEXEXT.
export function campaignMarker(bytes: Uint8Array, off: number, slot: number) {
  const digest = new Sha256().update(bytes.subarray(off, off + 2948)).digestBytes();
  if (!digest.every((b, i) => bytes[off + 2948 + i] === b)) {
    return null;
  }
  return new Sha256()
    .update(bytes.subarray(slot + 84, slot + 116))
    .update(digest)
    .digestBytes()
    .subarray(0, 16);
}

export function matchesCampaign(bytes: Uint8Array, off: number, slot: number) {
  const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const marker = campaignMarker(bytes, off, slot);
  if (!marker || v.getUint32(off, true) !== 0x57_42_33_56 || v.getUint16(off + 4, true) !== 3) {
    return false;
  }
  const commit = bytes.subarray(off + 0x1f_f0, off + 0x20_00);
  const generation = v.getBigUint64(off + 8, true);
  return (
    marker.every((b, i) => commit[i] === b) ||
    (generation !== 0n &&
      generation === v.getBigUint64(slot + 28, true) &&
      new TextDecoder().decode(commit) === 'VOL3-COMMIT-v3!!')
  );
}
