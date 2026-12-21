// Streaming SHA-256 (FIPS 180-4)  -  zero dependencies, constant ~1 KB RAM for 500+ MB files.

const K = new Uint32Array([
  0x42_8a_2f_98, 0x71_37_44_91, 0xb5_c0_fb_cf, 0xe9_b5_db_a5, 0x39_56_c2_5b, 0x59_f1_11_f1, 0x92_3f_82_a4,
  0xab_1c_5e_d5, 0xd8_07_aa_98, 0x12_83_5b_01, 0x24_31_85_be, 0x55_0c_7d_c3, 0x72_be_5d_74, 0x80_de_b1_fe,
  0x9b_dc_06_a7, 0xc1_9b_f1_74, 0xe4_9b_69_c1, 0xef_be_47_86, 0x0f_c1_9d_c6, 0x24_0c_a1_cc, 0x2d_e9_2c_6f,
  0x4a_74_84_aa, 0x5c_b0_a9_dc, 0x76_f9_88_da, 0x98_3e_51_52, 0xa8_31_c6_6d, 0xb0_03_27_c8, 0xbf_59_7f_c7,
  0xc6_e0_0b_f3, 0xd5_a7_91_47, 0x06_ca_63_51, 0x14_29_29_67, 0x27_b7_0a_85, 0x2e_1b_21_38, 0x4d_2c_6d_fc,
  0x53_38_0d_13, 0x65_0a_73_54, 0x76_6a_0a_bb, 0x81_c2_c9_2e, 0x92_72_2c_85, 0xa2_bf_e8_a1, 0xa8_1a_66_4b,
  0xc2_4b_8b_70, 0xc7_6c_51_a3, 0xd1_92_e8_19, 0xd6_99_06_24, 0xf4_0e_35_85, 0x10_6a_a0_70, 0x19_a4_c1_16,
  0x1e_37_6c_08, 0x27_48_77_4c, 0x34_b0_bc_b5, 0x39_1c_0c_b3, 0x4e_d8_aa_4a, 0x5b_9c_ca_4f, 0x68_2e_6f_f3,
  0x74_8f_82_ee, 0x78_a5_63_6f, 0x84_c8_78_14, 0x8c_c7_02_08, 0x90_be_ff_fa, 0xa4_50_6c_eb, 0xbe_f9_a3_f7,
  0xc6_71_78_f2,
]);

export class Sha256 {
  private h0 = 0x6a_09_e6_67;
  private h1 = 0xbb_67_ae_85;
  private h2 = 0x3c_6e_f3_72;
  private h3 = 0xa5_4f_f5_3a;
  private h4 = 0x51_0e_52_7f;
  private h5 = 0x9b_05_68_8c;
  private h6 = 0x1f_83_d9_ab;
  private h7 = 0x5b_e0_cd_19;

  private readonly block = new Uint8Array(64);
  private readonly w = new Uint32Array(64);
  private blockLen = 0;
  private bytesLow = 0;
  private bytesHigh = 0;

  update(data: Uint8Array): this {
    const len = data.length;

    if (len === 0) {
      return this;
    }

    // 64-bit byte counter (handles >4 GB cleanly)
    const prevLow = this.bytesLow;
    this.bytesLow = (this.bytesLow + len) >>> 0;

    if (this.bytesLow < prevLow) {
      this.bytesHigh = (this.bytesHigh + 1) >>> 0;
    }

    const extraHigh = Math.floor(len / 0x1_00_00_00_00);

    if (extraHigh > 0) {
      this.bytesHigh = (this.bytesHigh + extraHigh) >>> 0;
    }

    let offset = 0;

    if (this.blockLen > 0) {
      const need = 64 - this.blockLen;

      if (len < need) {
        this.block.set(data, this.blockLen);
        this.blockLen += len;

        return this;
      }

      this.block.set(data.subarray(0, need), this.blockLen);
      this.compress(this.block, 0);
      this.blockLen = 0;
      offset = need;
    }

    while (offset + 64 <= len) {
      this.compress(data, offset);
      offset += 64;
    }

    if (offset < len) {
      this.block.set(data.subarray(offset), 0);
      this.blockLen = len - offset;
    }

    return this;
  }

  private compress(buf: Uint8Array, off: number): void {
    const { w } = this;

    for (let i = 0; i < 16; i++) {
      const p = off + i * 4;
      w[i] = ((buf[p] ?? 0) << 24) | ((buf[p + 1] ?? 0) << 16) | ((buf[p + 2] ?? 0) << 8) | (buf[p + 3] ?? 0);
    }

    for (let i = 16; i < 64; i++) {
      const w15 = w[i - 15] ?? 0;
      const s0 = ((w15 >>> 7) | (w15 << 25)) ^ ((w15 >>> 18) | (w15 << 14)) ^ (w15 >>> 3);
      const w2 = w[i - 2] ?? 0;
      const s1 = ((w2 >>> 17) | (w2 << 15)) ^ ((w2 >>> 19) | (w2 << 13)) ^ (w2 >>> 10);
      w[i] = ((w[i - 16] ?? 0) + s0 + (w[i - 7] ?? 0) + s1) >>> 0;
    }

    let a = this.h0;
    let b = this.h1;
    let c = this.h2;
    let d = this.h3;
    let e = this.h4;
    let f = this.h5;
    let g = this.h6;
    let h = this.h7;

    for (let i = 0; i < 64; i++) {
      const S1 = ((e >>> 6) | (e << 26)) ^ ((e >>> 11) | (e << 21)) ^ ((e >>> 25) | (e << 7));
      const ch = (e & f) ^ (~e & g);
      const temp1 = (h + S1 + ch + (K[i] ?? 0) + (w[i] ?? 0)) >>> 0;
      const S0 = ((a >>> 2) | (a << 30)) ^ ((a >>> 13) | (a << 19)) ^ ((a >>> 22) | (a << 10));
      const maj = (a & b) ^ (a & c) ^ (b & c);
      const temp2 = (S0 + maj) >>> 0;

      h = g;
      g = f;
      f = e;
      e = (d + temp1) >>> 0;
      d = c;
      c = b;
      b = a;
      a = (temp1 + temp2) >>> 0;
    }

    this.h0 = (this.h0 + a) >>> 0;
    this.h1 = (this.h1 + b) >>> 0;
    this.h2 = (this.h2 + c) >>> 0;
    this.h3 = (this.h3 + d) >>> 0;
    this.h4 = (this.h4 + e) >>> 0;
    this.h5 = (this.h5 + f) >>> 0;
    this.h6 = (this.h6 + g) >>> 0;
    this.h7 = (this.h7 + h) >>> 0;
  }

  private digestWords(): number[] {
    const pad = new Uint8Array(this.blockLen < 56 ? 64 : 128);
    pad.set(this.block.subarray(0, this.blockLen), 0);
    pad[this.blockLen] = 0x80;

    // Total length in bits = bytes * 8
    const bitsHigh = ((this.bytesHigh << 3) | (this.bytesLow >>> 29)) >>> 0;
    const bitsLow = (this.bytesLow << 3) >>> 0;
    const view = new DataView(pad.buffer);
    view.setUint32(pad.length - 8, bitsHigh, false);
    view.setUint32(pad.length - 4, bitsLow, false);

    this.compress(pad, 0);

    if (pad.length === 128) {
      this.compress(pad, 64);
    }

    return [this.h0, this.h1, this.h2, this.h3, this.h4, this.h5, this.h6, this.h7];
  }

  digestBytes(): Uint8Array {
    const result = new Uint8Array(32);
    const view = new DataView(result.buffer);
    this.digestWords().forEach((word, i) => view.setUint32(i * 4, word, false));
    return result;
  }

  digestHex(): string {
    return this.digestWords()
      .map((n) => n.toString(16).padStart(8, '0'))
      .join('');
  }
}
